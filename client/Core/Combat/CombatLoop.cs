using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using Core.Config;

namespace Core.Combat;

/// <summary>
/// Fixed-step (20 ms) single-run combat loop (docs/design/combat-loop.md).
/// Every tunable comes from <see cref="CombatConfig"/>; randomness comes from the injected seed
/// so the same seed and inputs reproduce the same state hash.
/// Tick order: time -> spawn -> player move -> auto fire -> bullets -> enemy move -> contact -> result.
/// </summary>
public sealed class CombatLoop
{
    public const int TickMs = 20;

    private const float TickSeconds = TickMs / 1000f;
    private const float BulletHitRadiusPx = 12f;
    private const float MinDistance = 1e-4f;

    private readonly CombatConfig _cfg;
    private readonly Dictionary<string, EnemyConfig> _enemyById;
    private readonly List<string> _spawnRotation;
    private readonly PlayerState _player;
    private readonly List<EnemyState> _enemies = new();
    private readonly List<BulletState> _bullets = new();
    private readonly List<CombatEvent> _events = new();

    private DeterministicRng _rng;
    private long _elapsedMs;
    private int _kills;
    private RunResult _result = RunResult.Running;
    private int _weaponCooldownRemainingMs;
    private int _spawnTimerMs;
    private int _spawnIndex;

    public CombatLoop(CombatConfig cfg, int seed)
    {
        ArgumentNullException.ThrowIfNull(cfg);
        if (cfg.Map is null || cfg.Enemies is null || cfg.Weapon is null || cfg.Player is null || cfg.Run is null)
        {
            throw new ArgumentException("combat config is incomplete", nameof(cfg));
        }

        _cfg = cfg;
        _enemyById = new Dictionary<string, EnemyConfig>(StringComparer.Ordinal);
        _spawnRotation = new List<string>(cfg.Enemies.Count);
        foreach (var enemy in cfg.Enemies)
        {
            if (!_enemyById.TryAdd(enemy.Id, enemy))
            {
                throw new ArgumentException($"duplicate enemy id in combat config: {enemy.Id}", nameof(cfg));
            }

            // M0 loop only rotates regular enemies (enemy.a-enemy.c); boss entries are consumed by RoguelikeRun.
            if (enemy.Boss is null)
            {
                _spawnRotation.Add(enemy.Id);
            }
        }

        _rng = new DeterministicRng(seed);
        _player = new PlayerState
        {
            MaxHp = cfg.Player.MaxHp,
            Hp = cfg.Player.MaxHp,
            X = cfg.Map.Width / 2f,
            Y = cfg.Map.Height / 2f,
        };
    }

    public long ElapsedMs => _elapsedMs;

    public int Kills => _kills;

    public RunResult Result => _result;

    public bool IsFinished => _result != RunResult.Running;

    public PlayerState Player => _player;

    public IReadOnlyList<EnemyState> Enemies => _enemies;

    public IReadOnlyList<BulletState> Bullets => _bullets;

    /// <summary>Adds an enemy from config at an explicit position.</summary>
    public EnemyState SpawnEnemy(string id, float x, float y)
    {
        if (string.IsNullOrEmpty(id))
        {
            throw new ArgumentException("enemy id is required", nameof(id));
        }

        if (!_enemyById.TryGetValue(id, out var config))
        {
            throw new ArgumentException($"unknown enemy id: {id}", nameof(id));
        }

        var enemy = new EnemyState(config)
        {
            X = x,
            Y = y,
            KnockbackPx = _cfg.Weapon.Knockback,
        };
        _enemies.Add(enemy);
        return enemy;
    }

    /// <summary>Advances one 20 ms tick. Does nothing once the run has finished.</summary>
    public void Step(float moveX, float moveY)
    {
        if (IsFinished)
        {
            return;
        }

        _elapsedMs += TickMs;
        DecayTimers();
        UpdateSpawn();
        MovePlayer(moveX, moveY);
        TryFire();
        UpdateBullets();
        MoveEnemies();
        ResolveContact();
        EvaluateResult();
    }

    /// <summary>Returns events emitted since the previous call and clears the queue.</summary>
    public IReadOnlyList<CombatEvent> DrainEvents()
    {
        if (_events.Count == 0)
        {
            return Array.Empty<CombatEvent>();
        }

        var drained = _events.ToArray();
        _events.Clear();
        return drained;
    }

    /// <summary>Deterministic hash of the full mutable run state (for reproducibility checks).</summary>
    public string StateHash()
    {
        var ci = CultureInfo.InvariantCulture;
        var sb = new StringBuilder(256);
        sb.Append("elapsed=").Append(_elapsedMs.ToString(ci))
            .Append(";kills=").Append(_kills.ToString(ci))
            .Append(";result=").Append(((int)_result).ToString(ci))
            .Append(";cooldown=").Append(_weaponCooldownRemainingMs.ToString(ci))
            .Append(";spawnTimer=").Append(_spawnTimerMs.ToString(ci))
            .Append(";spawnIndex=").Append(_spawnIndex.ToString(ci))
            .Append(";rng=").Append(_rng.State.ToString(ci))
            .Append(";player=").Append(_player.Hp.ToString(ci))
            .Append(',').Append(FormatFloat(_player.X))
            .Append(',').Append(FormatFloat(_player.Y))
            .Append(";enemies=").Append(_enemies.Count.ToString(ci));
        foreach (var enemy in _enemies)
        {
            sb.Append('|').Append(enemy.Id)
                .Append(',').Append(enemy.Hp.ToString(ci))
                .Append(',').Append(FormatFloat(enemy.X))
                .Append(',').Append(FormatFloat(enemy.Y))
                .Append(',').Append(FormatFloat(enemy.HitFlashRemainingMs))
                .Append(',').Append(FormatFloat(enemy.ContactCooldownRemainingMs));
        }

        sb.Append(";bullets=").Append(_bullets.Count.ToString(ci));
        foreach (var bullet in _bullets)
        {
            sb.Append('|').Append(FormatFloat(bullet.X))
                .Append(',').Append(FormatFloat(bullet.Y))
                .Append(',').Append(FormatFloat(bullet.DirX))
                .Append(',').Append(FormatFloat(bullet.DirY));
        }

        byte[] hash = SHA256.HashData(Encoding.UTF8.GetBytes(sb.ToString()));
        return Convert.ToHexString(hash);
    }

    private static string FormatFloat(float value) => value.ToString("R", CultureInfo.InvariantCulture);

    private void DecayTimers()
    {
        if (_weaponCooldownRemainingMs > 0)
        {
            _weaponCooldownRemainingMs = Math.Max(0, _weaponCooldownRemainingMs - TickMs);
        }

        foreach (var enemy in _enemies)
        {
            if (enemy.HitFlashRemainingMs > 0f)
            {
                enemy.HitFlashRemainingMs = Math.Max(0f, enemy.HitFlashRemainingMs - TickMs);
            }

            if (enemy.ContactCooldownRemainingMs > 0f)
            {
                enemy.ContactCooldownRemainingMs = Math.Max(0f, enemy.ContactCooldownRemainingMs - TickMs);
            }
        }
    }

    private void UpdateSpawn()
    {
        int interval = _cfg.Run.SpawnIntervalMs;
        if (interval <= 0 || _spawnRotation.Count == 0)
        {
            return;
        }

        _spawnTimerMs += TickMs;
        while (_spawnTimerMs >= interval)
        {
            _spawnTimerMs -= interval;
            string id = _spawnRotation[_spawnIndex % _spawnRotation.Count];
            _spawnIndex++;
            var (x, y) = NextEdgePoint();
            SpawnEnemy(id, x, y);
        }
    }

    private (float X, float Y) NextEdgePoint()
    {
        float width = _cfg.Map.Width;
        float height = _cfg.Map.Height;
        uint side = _rng.NextUInt() % 4u;
        float t = _rng.NextFloat();
        return side switch
        {
            0u => (t * width, 0f),
            1u => (t * width, height),
            2u => (0f, t * height),
            _ => (width, t * height),
        };
    }

    private void MovePlayer(float moveX, float moveY)
    {
        float speed = _cfg.Player.MoveSpeed;
        float dx = moveX * speed * TickSeconds;
        float dy = moveY * speed * TickSeconds;
        _player.X = Math.Clamp(_player.X + dx, 0f, _cfg.Map.Width);
        _player.Y = Math.Clamp(_player.Y + dy, 0f, _cfg.Map.Height);
    }

    private void TryFire()
    {
        if (_weaponCooldownRemainingMs > 0)
        {
            return;
        }

        EnemyState? target = FindNearestAliveEnemy();
        if (target is null)
        {
            return;
        }

        float dx = target.X - _player.X;
        float dy = target.Y - _player.Y;
        float dist = MathF.Sqrt(dx * dx + dy * dy);
        float dirX = 1f;
        float dirY = 0f;
        if (dist > MinDistance)
        {
            dirX = dx / dist;
            dirY = dy / dist;
        }

        _bullets.Add(new BulletState
        {
            X = _player.X,
            Y = _player.Y,
            DirX = dirX,
            DirY = dirY,
        });
        _weaponCooldownRemainingMs = _cfg.Weapon.CooldownMs;
    }

    private EnemyState? FindNearestAliveEnemy()
    {
        EnemyState? best = null;
        float bestSquared = float.MaxValue;
        foreach (var enemy in _enemies)
        {
            if (enemy.IsDead)
            {
                continue;
            }

            float dx = enemy.X - _player.X;
            float dy = enemy.Y - _player.Y;
            float squared = dx * dx + dy * dy;
            if (squared < bestSquared)
            {
                bestSquared = squared;
                best = enemy;
            }
        }

        return best;
    }

    private void UpdateBullets()
    {
        float step = _cfg.Weapon.BulletSpeed * TickSeconds;
        for (int i = _bullets.Count - 1; i >= 0; i--)
        {
            var bullet = _bullets[i];
            float prevX = bullet.X;
            float prevY = bullet.Y;
            bullet.X = prevX + bullet.DirX * step;
            bullet.Y = prevY + bullet.DirY * step;

            int hitIndex = FindFirstHitEnemy(prevX, prevY, bullet.X, bullet.Y);
            if (hitIndex >= 0)
            {
                _bullets.RemoveAt(i);
                ApplyHit(bullet, _enemies[hitIndex]);
                continue;
            }

            if (bullet.X < 0f || bullet.X > _cfg.Map.Width || bullet.Y < 0f || bullet.Y > _cfg.Map.Height)
            {
                _bullets.RemoveAt(i);
            }
        }
    }

    private int FindFirstHitEnemy(float ax, float ay, float bx, float by)
    {
        for (int i = 0; i < _enemies.Count; i++)
        {
            var enemy = _enemies[i];
            if (enemy.IsDead)
            {
                continue;
            }

            if (DistancePointToSegment(enemy.X, enemy.Y, ax, ay, bx, by) <= BulletHitRadiusPx)
            {
                return i;
            }
        }

        return -1;
    }

    private void ApplyHit(BulletState bullet, EnemyState enemy)
    {
        int damage = _cfg.Weapon.Damage;
        HurtResult result = EnemyHurt.Apply(enemy, damage, bullet.DirX, bullet.DirY);
        if (!result.Applied)
        {
            return;
        }

        enemy.X = Math.Clamp(enemy.X, 0f, _cfg.Map.Width);
        enemy.Y = Math.Clamp(enemy.Y, 0f, _cfg.Map.Height);
        _events.Add(new EnemyDamaged(enemy.Id, damage, result.HpAfter));

        if (result.Died)
        {
            _kills++;
            _events.Add(new EnemyDied(enemy.Id));
            _enemies.Remove(enemy);
        }
    }

    private void MoveEnemies()
    {
        foreach (var enemy in _enemies)
        {
            float dx = _player.X - enemy.X;
            float dy = _player.Y - enemy.Y;
            float dist = MathF.Sqrt(dx * dx + dy * dy);
            if (dist <= MinDistance)
            {
                continue;
            }

            float step = MathF.Min(enemy.Speed * TickSeconds, dist);
            enemy.X += dx / dist * step;
            enemy.Y += dy / dist * step;
            enemy.X = Math.Clamp(enemy.X, 0f, _cfg.Map.Width);
            enemy.Y = Math.Clamp(enemy.Y, 0f, _cfg.Map.Height);
        }
    }

    private void ResolveContact()
    {
        float radius = _cfg.Player.ContactRadius;
        float radiusSquared = radius * radius;
        foreach (var enemy in _enemies)
        {
            if (enemy.ContactCooldownRemainingMs > 0f)
            {
                continue;
            }

            float dx = _player.X - enemy.X;
            float dy = _player.Y - enemy.Y;
            if (dx * dx + dy * dy > radiusSquared)
            {
                continue;
            }

            if (enemy.ContactDamage > 0)
            {
                _player.Hp = Math.Max(0, _player.Hp - enemy.ContactDamage);
            }

            enemy.ContactCooldownRemainingMs = enemy.ContactCooldownMs;
        }
    }

    private void EvaluateResult()
    {
        if (_player.Hp <= 0)
        {
            _result = RunResult.Lost;
        }
        else if (_kills >= _cfg.Run.KillTarget)
        {
            _result = RunResult.Won;
        }
        else if (_elapsedMs >= _cfg.Run.DurationMs)
        {
            _result = RunResult.Timeout;
        }
    }

    private static float DistancePointToSegment(float px, float py, float ax, float ay, float bx, float by)
    {
        float abx = bx - ax;
        float aby = by - ay;
        float lengthSquared = abx * abx + aby * aby;
        float t = lengthSquared > 0f
            ? Math.Clamp(((px - ax) * abx + (py - ay) * aby) / lengthSquared, 0f, 1f)
            : 0f;
        float cx = ax + abx * t;
        float cy = ay + aby * t;
        float dx = px - cx;
        float dy = py - cy;
        return MathF.Sqrt(dx * dx + dy * dy);
    }
}
