using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using Core.Combat;
using Core.Config;

namespace Core.Roguelike;

/// <summary>
/// One roguelike run (docs/design/roguelike-core.md): chapter / room progression, per-room combat
/// with the current weapon plus skill / buff modifiers, xp / level-up / three-choice skills,
/// ground buff points, gold / merchant / weapons, win / loss and restart.
/// Fixed 20 ms tick; every random draw comes from the seeded <see cref="DeterministicRng"/>.
/// </summary>
public sealed class RoguelikeRun
{
    public const int TickMs = 20;

    private const float TickSeconds = TickMs / 1000f;
    private const float BulletHitRadiusPx = 12f;
    private const float MinDistance = 1e-4f;

    private readonly RoguelikeConfig _config;
    private readonly CombatConfig _combat;
    private readonly Dictionary<string, RoguelikeRoomConfig> _roomsById;
    private readonly Dictionary<string, RoguelikeSkillConfig> _skillsById;
    private readonly Dictionary<string, RoguelikeBuffConfig> _buffsById;
    private readonly Dictionary<string, RoguelikeWeaponConfig> _weaponsById;
    private readonly Dictionary<string, RoguelikeEnemyRewardConfig> _rewardsById;
    private readonly Dictionary<string, EnemyConfig> _combatEnemiesById;

    private readonly PlayerState _player = new();
    private readonly List<EnemyState> _enemies = new();
    private readonly List<Projectile> _bullets = new();
    private readonly List<EnemyProjectile> _enemyBullets = new();
    private readonly List<RoguelikeEvent> _events = new();
    private readonly Dictionary<string, int> _skillStacks = new(StringComparer.Ordinal);
    private readonly Dictionary<string, int> _buffStacks = new(StringComparer.Ordinal);
    private readonly Queue<int> _pendingLevelUps = new();

    private DeterministicRng _rng;
    private int _seed;
    private long _elapsedMs;
    private int _kills;
    private RunOutcome _outcome = RunOutcome.Running;
    private int _chapterIndex;
    private int _roomIndex;
    private RoguelikeRoomConfig _room = null!;
    private bool _roomCleared;
    private bool _doorOpen;
    private bool _merchantOpen;
    private bool[] _buffPointPicked = Array.Empty<bool>();
    private int _level;
    private int _xp;
    private int _gold;
    private string _weaponId = string.Empty;
    private int _weaponLevel;
    private int _weaponCooldownRemainingMs;
    private int _spawnTimerMs;
    private int _spawnIndex;
    private int _spawnedCount;
    private PendingSkillChoice? _activeChoice;
    private RoomLayout _layout = null!;
    private NavGrid _nav = null!;
    private IReadOnlyList<RoomPoint> _lastSummonPoints = Array.Empty<RoomPoint>();

    public RoguelikeRun(RoguelikeConfig config, CombatConfig combat, int seed)
    {
        ArgumentNullException.ThrowIfNull(config);
        ArgumentNullException.ThrowIfNull(combat);
        if (combat.Map is null || combat.Player is null || combat.Enemies is null)
        {
            throw new ArgumentException("combat config is incomplete", nameof(combat));
        }

        config.ValidateAgainstCombat(combat);

        _config = config;
        _combat = combat;
        _roomsById = config.Rooms.ToDictionary(r => r.Id, StringComparer.Ordinal);
        _skillsById = config.Skills.ToDictionary(s => s.Id, StringComparer.Ordinal);
        _buffsById = config.Buffs.ToDictionary(b => b.Id, StringComparer.Ordinal);
        _weaponsById = config.Weapons.ToDictionary(w => w.Id, StringComparer.Ordinal);
        _rewardsById = config.EnemyRewards.ToDictionary(r => r.Id, StringComparer.Ordinal);
        _combatEnemiesById = combat.Enemies.ToDictionary(e => e.Id, StringComparer.Ordinal);

        ResetRun(seed, emitRestartEvent: false);
    }

    // ---------- run state ----------

    public int Seed => _seed;

    public long ElapsedMs => _elapsedMs;

    public int Kills => _kills;

    public RunOutcome Outcome => _outcome;

    public bool IsFinished => _outcome != RunOutcome.Running;

    public PlayerState Player => _player;

    public int Level => _level;

    public int Xp => _xp;

    public int XpToNextLevel =>
        _level >= _config.Run.MaxLevel
            ? 0
            : _config.Run.LevelUpBaseXp + (_level - 1) * _config.Run.LevelUpXpStep;

    public int Gold => _gold;

    public int ChapterIndex => _chapterIndex;

    public int RoomIndex => _roomIndex;

    public string CurrentChapterId => _config.Chapters[_chapterIndex].Id;

    public string CurrentRoomId => _room.Id;

    public RoguelikeRoomConfig CurrentRoom => _room;

    public bool RoomCleared => _roomCleared;

    public bool DoorOpen => _doorOpen;

    public bool MerchantOpen => _merchantOpen;

    public string CurrentWeaponId => _weaponId;

    public int WeaponLevel => _weaponLevel;

    public RoguelikeWeaponConfig CurrentWeapon => _weaponsById[_weaponId];

    public IReadOnlyList<EnemyState> Enemies => _enemies;

    public IReadOnlyList<Projectile> Bullets => _bullets;

    /// <summary>Enemy bullets produced by boss fan / ring attacks (RG-25); never mixed with player Bullets.</summary>
    public IReadOnlyList<EnemyProjectile> EnemyBullets => _enemyBullets;

    /// <summary>Deterministic obstacle layout of the current room (design 4.11.1): walls, buildings, cars.</summary>
    public RoomLayout Layout => _layout;

    /// <summary>Obstacles of the current room in fixed order (4 wall bands -> 6 buildings -> 6 cars -> 2 traffic lights).</summary>
    public IReadOnlyList<Obstacle> Obstacles => _layout.Obstacles;

    /// <summary>Landing points actually used by the most recent boss summon release (presentation markers).</summary>
    public IReadOnlyList<RoomPoint> LastSummonPoints => _lastSummonPoints;

    public IReadOnlyDictionary<string, int> SkillStacks => _skillStacks;

    public IReadOnlyDictionary<string, int> BuffStacks => _buffStacks;

    public PendingSkillChoice? CurrentChoice => _activeChoice;

    public int PendingChoiceCount => (_activeChoice is null ? 0 : 1) + _pendingLevelUps.Count;

    /// <summary>Time freezes while a skill choice or the merchant interface is open (RG-7, EX-3).</summary>
    public bool IsPaused => _activeChoice is not null || _merchantOpen;

    public int RemainingBuffPoints
    {
        get
        {
            int remaining = 0;
            foreach (bool picked in _buffPointPicked)
            {
                if (!picked)
                {
                    remaining++;
                }
            }

            return remaining;
        }
    }

    public int GetSkillStacks(string skillId) =>
        _skillStacks.TryGetValue(skillId, out int stacks) ? stacks : 0;

    public int GetBuffStacks(string buffId) =>
        _buffStacks.TryGetValue(buffId, out int stacks) ? stacks : 0;

    // ---------- derived player / weapon stats (design §4.4 / §4.6) ----------

    public int MaxHp => Math.Max(1, _combat.Player.MaxHp + SumEffect("maxHp"));

    public int Armor => SumEffect("armor");

    public int MoveSpeed => Math.Max(1, _combat.Player.MoveSpeed * (100 + SumEffect("moveSpeedPercent")) / 100);

    public int EffectiveDamage =>
        Math.Max(1, CurrentWeaponLevelStats().Damage * (100 + SumEffect("damagePercent")) / 100);

    public int EffectiveCooldownMs =>
        Math.Max(50, CurrentWeaponLevelStats().CooldownMs * 100 / (100 + SumEffect("fireRatePercent")));

    public int EffectivePellets => CurrentWeaponLevelStats().Pellets + SumEffect("projectileCount");

    public int EffectivePierce => SumEffect("pierce");

    public int EffectiveBulletSpeed => CurrentWeaponLevelStats().BulletSpeed;

    public int EffectiveKnockback => CurrentWeaponLevelStats().Knockback;

    public int EffectiveSpreadDeg => CurrentWeaponLevelStats().SpreadDeg;

    public int LifeOnKill => SumEffect("lifeOnKill");

    public int XpGainPercent => SumEffect("xpGainPercent");

    public int GoldGainPercent => SumEffect("goldGainPercent");

    // ---------- main loop ----------

    /// <summary>Advances one 20 ms tick. No-op once finished or while paused (skill choice / merchant).</summary>
    public void Step(float moveX, float moveY)
    {
        if (_outcome != RunOutcome.Running || IsPaused)
        {
            return;
        }

        _elapsedMs += TickMs;
        DecayTimers();
        UpdateSpawn();
        MovePlayer(moveX, moveY);
        PickupBuffPoints();
        UpdateEnemyBullets();
        TryFire();
        UpdateBullets();
        UpdateBoss();
        MoveEnemies();
        ResolveContact();
        UpdateBossSpawn();
        EvaluateRoomAndOutcome();
    }

    /// <summary>Returns events emitted since the previous call and clears the queue.</summary>
    public IReadOnlyList<RoguelikeEvent> DrainEvents()
    {
        if (_events.Count == 0)
        {
            return Array.Empty<RoguelikeEvent>();
        }

        var drained = _events.ToArray();
        _events.Clear();
        return drained;
    }

    /// <summary>Picks one of the currently offered skills; only valid while a choice is open.</summary>
    public bool ChooseSkill(string skillId)
    {
        if (_outcome != RunOutcome.Running || _activeChoice is null || string.IsNullOrEmpty(skillId))
        {
            return false;
        }

        if (!_activeChoice.SkillIds.Contains(skillId))
        {
            return false;
        }

        if (!_skillsById.TryGetValue(skillId, out var skill))
        {
            return false;
        }

        int stacks = GetSkillStacks(skillId);
        if (stacks >= skill.MaxStacks)
        {
            return false;
        }

        _skillStacks[skillId] = stacks + 1;
        if (skill.Effect == "maxHp")
        {
            HealBy(skill.Value);
        }

        _events.Add(new SkillChosenEvent(skillId, stacks + 1));
        _activeChoice = null;
        EnsureActiveChoice();
        return true;
    }

    // ---------- merchant ----------

    /// <summary>Opens the merchant interface (shop room + within merchant.interactRadius).</summary>
    public bool OpenMerchant()
    {
        if (_outcome != RunOutcome.Running)
        {
            return false;
        }

        if (_merchantOpen)
        {
            return true;
        }

        if (_room.Type != "shop")
        {
            return false;
        }

        if (Distance(_player.X, _player.Y, _config.Merchant.X, _config.Merchant.Y) > _config.Merchant.InteractRadius)
        {
            return false;
        }

        _merchantOpen = true;
        _events.Add(new MerchantOpenedEvent());
        return true;
    }

    public void CloseMerchant()
    {
        _merchantOpen = false;
    }

    /// <summary>RG-12: buys a stocked weapon different from the current one; replaces it at level 1.</summary>
    public bool BuyWeapon(string weaponId)
    {
        if (_outcome != RunOutcome.Running || !_merchantOpen || string.IsNullOrEmpty(weaponId))
        {
            return false;
        }

        if (!_weaponsById.TryGetValue(weaponId, out var weapon))
        {
            return false;
        }

        if (!_config.Merchant.Stock.Contains(weaponId))
        {
            return false;
        }

        if (string.Equals(weaponId, _weaponId, StringComparison.Ordinal))
        {
            return false;
        }

        if (_gold < weapon.Price)
        {
            return false;
        }

        _gold -= weapon.Price;
        _weaponId = weaponId;
        _weaponLevel = 1;
        _events.Add(new WeaponBoughtEvent(weaponId, weapon.Price));
        return true;
    }

    /// <summary>RG-13: upgrades the current weapon one level when not maxed and gold is enough.</summary>
    public bool UpgradeCurrentWeapon()
    {
        if (_outcome != RunOutcome.Running || !_merchantOpen)
        {
            return false;
        }

        if (!_weaponsById.TryGetValue(_weaponId, out var weapon))
        {
            return false;
        }

        if (_weaponLevel >= weapon.Levels.Count)
        {
            return false;
        }

        int costIndex = _weaponLevel - 1;
        if (costIndex < 0 || costIndex >= weapon.UpgradeCosts.Count)
        {
            return false;
        }

        int cost = weapon.UpgradeCosts[costIndex];
        if (_gold < cost)
        {
            return false;
        }

        _gold -= cost;
        _weaponLevel++;
        _events.Add(new WeaponUpgradedEvent(_weaponId, _weaponLevel, cost));
        return true;
    }

    // ---------- restart ----------

    /// <summary>RG-16: resets the whole run after a win or a loss; returns false while still running.</summary>
    public bool Restart(int? seed = null)
    {
        if (_outcome == RunOutcome.Running)
        {
            return false;
        }

        ResetRun(seed ?? _seed, emitRestartEvent: true);
        return true;
    }

    // ---------- deterministic state hash ----------

    public string StateHash()
    {
        return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(StateHashPayload())));
    }

    /// <summary>
    /// Canonical state string hashed by <see cref="StateHash"/>. Ends with the obstacle field
    /// <c>;obstacles=&lt;count&gt;:&lt;layoutHash8&gt;</c> (design 4.11.4).
    /// </summary>
    public string StateHashPayload()
    {
        var ci = CultureInfo.InvariantCulture;
        var sb = new StringBuilder(512);
        sb.Append("seed=").Append(_seed.ToString(ci))
            .Append(";elapsed=").Append(_elapsedMs.ToString(ci))
            .Append(";outcome=").Append(((int)_outcome).ToString(ci))
            .Append(";chapter=").Append(_chapterIndex.ToString(ci))
            .Append(";roomIndex=").Append(_roomIndex.ToString(ci))
            .Append(";room=").Append(_room.Id)
            .Append(";cleared=").Append(_roomCleared ? '1' : '0')
            .Append(";door=").Append(_doorOpen ? '1' : '0')
            .Append(";merchantOpen=").Append(_merchantOpen ? '1' : '0')
            .Append(";kills=").Append(_kills.ToString(ci))
            .Append(";level=").Append(_level.ToString(ci))
            .Append(";xp=").Append(_xp.ToString(ci))
            .Append(";gold=").Append(_gold.ToString(ci))
            .Append(";weapon=").Append(_weaponId)
            .Append('@').Append(_weaponLevel.ToString(ci))
            .Append(";cooldown=").Append(_weaponCooldownRemainingMs.ToString(ci))
            .Append(";spawnTimer=").Append(_spawnTimerMs.ToString(ci))
            .Append(";spawnIndex=").Append(_spawnIndex.ToString(ci))
            .Append(";spawned=").Append(_spawnedCount.ToString(ci))
            .Append(";rng=").Append(_rng.State.ToString(ci))
            .Append(";player=").Append(_player.Hp.ToString(ci))
            .Append(',').Append(_player.MaxHp.ToString(ci))
            .Append(',').Append(FormatFloat(_player.X))
            .Append(',').Append(FormatFloat(_player.Y));

        foreach (var skill in _config.Skills)
        {
            sb.Append(";s:").Append(skill.Id).Append('=').Append(GetSkillStacks(skill.Id).ToString(ci));
        }

        foreach (var buff in _config.Buffs)
        {
            sb.Append(";b:").Append(buff.Id).Append('=').Append(GetBuffStacks(buff.Id).ToString(ci));
        }

        sb.Append(";pending=").Append(PendingChoiceCount.ToString(ci));
        if (_activeChoice is not null)
        {
            sb.Append(':').Append(string.Join(",", _activeChoice.SkillIds));
        }

        sb.Append(";picked=");
        foreach (bool picked in _buffPointPicked)
        {
            sb.Append(picked ? '1' : '0');
        }

        sb.Append(";enemies=").Append(_enemies.Count.ToString(ci));
        foreach (var enemy in _enemies)
        {
            sb.Append('|').Append(enemy.Id)
                .Append(',').Append(enemy.Hp.ToString(ci))
                .Append(',').Append(FormatFloat(enemy.X))
                .Append(',').Append(FormatFloat(enemy.Y))
                .Append(',').Append(FormatFloat(enemy.HitFlashRemainingMs))
                .Append(',').Append(FormatFloat(enemy.ContactCooldownRemainingMs))
                .Append(',').Append(enemy.BossPhase.ToString(ci))
                .Append(',').Append(((int)enemy.BossState).ToString(ci))
                .Append(',').Append(enemy.BossAttackIndex.ToString(ci))
                .Append(',').Append(enemy.BossAttackStartedPhase.ToString(ci))
                .Append(',').Append(enemy.BossIntervalRemainingMs.ToString(ci))
                .Append(',').Append(enemy.BossTelegraphRemainingMs.ToString(ci))
                .Append(',').Append(enemy.BossDashRemainingMs.ToString(ci))
                .Append(',').Append(FormatFloat(enemy.BossLockDirX))
                .Append(',').Append(FormatFloat(enemy.BossLockDirY));
        }

        sb.Append(";bullets=").Append(_bullets.Count.ToString(ci));
        foreach (var bullet in _bullets)
        {
            sb.Append('|').Append(FormatFloat(bullet.X))
                .Append(',').Append(FormatFloat(bullet.Y))
                .Append(',').Append(FormatFloat(bullet.DirX))
                .Append(',').Append(FormatFloat(bullet.DirY))
                .Append(',').Append(bullet.Damage.ToString(ci))
                .Append(',').Append(bullet.PierceRemaining.ToString(ci));
        }

        sb.Append(";enemyBullets=").Append(_enemyBullets.Count.ToString(ci));
        foreach (var bullet in _enemyBullets)
        {
            sb.Append('|').Append(FormatFloat(bullet.X))
                .Append(',').Append(FormatFloat(bullet.Y))
                .Append(',').Append(FormatFloat(bullet.DirX))
                .Append(',').Append(FormatFloat(bullet.DirY))
                .Append(',').Append(bullet.Speed.ToString(ci))
                .Append(',').Append(bullet.Damage.ToString(ci));
        }

        sb.Append(";obstacles=").Append(_layout.Obstacles.Count.ToString(ci))
            .Append(':').Append(_layout.LayoutHash8);
        return sb.ToString();
    }

    // ---------- reset / room entry ----------

    private void ResetRun(int seed, bool emitRestartEvent)
    {
        _seed = seed;
        _rng = new DeterministicRng(seed);
        _elapsedMs = 0;
        _kills = 0;
        _outcome = RunOutcome.Running;
        _chapterIndex = 0;
        _roomIndex = 0;
        _level = 1;
        _xp = 0;
        _gold = _config.Run.StartingGold;
        _skillStacks.Clear();
        _buffStacks.Clear();
        _pendingLevelUps.Clear();
        _activeChoice = null;
        _weaponId = _config.Run.StartingWeaponId;
        _weaponLevel = 1;
        _weaponCooldownRemainingMs = 0;
        _spawnTimerMs = 0;
        _spawnIndex = 0;
        _spawnedCount = 0;
        _merchantOpen = false;
        _roomCleared = false;
        _doorOpen = false;
        _buffPointPicked = Array.Empty<bool>();
        _enemies.Clear();
        _bullets.Clear();
        _enemyBullets.Clear();
        _player.MaxHp = MaxHp;
        _player.Hp = _player.MaxHp;
        _player.X = _combat.Map.Width / 2f;
        _player.Y = _combat.Map.Height / 2f;

        if (emitRestartEvent)
        {
            _events.Add(new RunRestartedEvent(seed));
        }

        EnterRoom();
    }

    private void EnterRoom()
    {
        var chapter = _config.Chapters[_chapterIndex];
        _room = _roomsById[chapter.RoomIds[_roomIndex]];
        string theme = _chapterIndex == 0 ? RoomLayout.ThemeStreet : RoomLayout.ThemeSubway;
        _layout = RoomLayout.Create(_room.Id, theme, _config.Merchant.X, _config.Merchant.Y, _room.BuffPoints);
        // Derived pathfinding cache keyed by room + player cell + radius tier; dropped on room change / restart (4.11.5).
        _nav = new NavGrid(_room.Id, _layout);
        _lastSummonPoints = Array.Empty<RoomPoint>();
        _enemies.Clear();
        _bullets.Clear();
        _enemyBullets.Clear();
        _spawnedCount = 0;
        _spawnIndex = 0;
        _spawnTimerMs = 0;
        _weaponCooldownRemainingMs = 0;
        _buffPointPicked = new bool[_room.BuffPoints.Count];
        _roomCleared = _room.Type == "shop";
        _doorOpen = _room.Type == "shop";
        _player.X = _combat.Map.Width / 2f;
        _player.Y = _combat.Map.Height / 2f;
        _events.Add(new RoomEnteredEvent(chapter.Id, _room.Id, _room.Type));
    }

    private void AdvanceRoom()
    {
        int nextRoom = _roomIndex + 1;
        int nextChapter = _chapterIndex;
        if (nextRoom >= _config.Chapters[nextChapter].RoomIds.Count)
        {
            nextChapter++;
            nextRoom = 0;
        }

        if (nextChapter >= _config.Chapters.Count)
        {
            _outcome = RunOutcome.Won;
            _events.Add(new RunEndedEvent(_outcome));
            return;
        }

        _chapterIndex = nextChapter;
        _roomIndex = nextRoom;
        EnterRoom();
    }

    // ---------- tick steps ----------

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
        // Boss rooms ignore spawnIntervalMs / edge spawning / enemyPool rotation (RG-17).
        if (_room.Type == "boss" || _room.Type == "shop" || _spawnedCount >= _room.EnemyCount)
        {
            return;
        }

        int interval = _room.SpawnIntervalMs;
        if (interval <= 0 || _room.EnemyPool.Count == 0 || _layout.SpawnPoints.Count == 0)
        {
            return;
        }

        _spawnTimerMs += TickMs;
        while (_spawnTimerMs >= interval && _spawnedCount < _room.EnemyCount)
        {
            _spawnTimerMs -= interval;
            // Preset spawn points in order, cycling when enemyCount exceeds the point count; no RNG (4.11.3).
            int index = _spawnIndex;
            string id = _room.EnemyPool[index % _room.EnemyPool.Count];
            var point = _layout.SpawnPoints[index % _layout.SpawnPoints.Count];
            _spawnIndex++;
            SpawnEnemy(id, point.X, point.Y);
            _spawnedCount++;
        }
    }

    private EnemyState SpawnEnemy(string id, float x, float y, bool isSummon = false)
    {
        var baseCfg = _combatEnemiesById[id];
        var scaled = new EnemyConfig
        {
            Id = baseCfg.Id,
            MaxHp = Math.Max(1, baseCfg.MaxHp * _room.EnemyHpPercent / 100),
            HitFlashMs = baseCfg.HitFlashMs,
            Speed = Math.Max(1, baseCfg.Speed * _room.EnemySpeedPercent / 100),
            ContactDamage = Math.Max(0, baseCfg.ContactDamage * _room.EnemyDamagePercent / 100),
            ContactCooldownMs = baseCfg.ContactCooldownMs,
            Boss = baseCfg.Boss,
        };
        var enemy = new EnemyState(scaled)
        {
            X = x,
            Y = y,
            KnockbackPx = EffectiveKnockback,
            IsSummon = isSummon,
        };
        _enemies.Add(enemy);
        return enemy;
    }

    private void MovePlayer(float moveX, float moveY)
    {
        float speed = MoveSpeed;
        float dx = moveX * speed * TickSeconds;
        float dy = moveY * speed * TickSeconds;
        float x = _player.X;
        float y = _player.Y;
        _layout.MoveCircle(ref x, ref y, dx, dy, _combat.Player.ContactRadius);
        _player.X = Math.Clamp(x, 0f, _combat.Map.Width);
        _player.Y = Math.Clamp(y, 0f, _combat.Map.Height);
    }

    private void PickupBuffPoints()
    {
        if (_room.BuffPoints.Count == 0)
        {
            return;
        }

        int radius = _config.Run.BuffPickupRadius;
        float radiusSquared = (float)radius * radius;
        for (int i = 0; i < _room.BuffPoints.Count; i++)
        {
            if (_buffPointPicked[i])
            {
                continue;
            }

            var point = _room.BuffPoints[i];
            float dx = _player.X - point.X;
            float dy = _player.Y - point.Y;
            if (dx * dx + dy * dy > radiusSquared)
            {
                continue;
            }

            _buffPointPicked[i] = true;
            if (!_buffsById.TryGetValue(point.BuffId, out var buff))
            {
                continue;
            }

            int stacks = GetBuffStacks(buff.Id);
            bool applied = false;
            if (stacks < buff.MaxStacks)
            {
                _buffStacks[buff.Id] = stacks + 1;
                applied = true;
                if (buff.Effect == "maxHp")
                {
                    HealBy(buff.Value);
                }
            }

            _events.Add(new BuffPickedEvent(buff.Id, GetBuffStacks(buff.Id), applied));
        }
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

        int pellets = EffectivePellets;
        int spreadDeg = EffectiveSpreadDeg;
        int damage = EffectiveDamage;
        int pierce = EffectivePierce;
        int bulletSpeed = EffectiveBulletSpeed;
        for (int i = 0; i < pellets; i++)
        {
            float offsetDeg = 0f;
            if (pellets > 1 && spreadDeg > 0)
            {
                offsetDeg = -spreadDeg / 2f + spreadDeg * i / (float)(pellets - 1);
            }

            float rad = offsetDeg * (MathF.PI / 180f);
            float cos = MathF.Cos(rad);
            float sin = MathF.Sin(rad);
            float px = dirX * cos - dirY * sin;
            float py = dirX * sin + dirY * cos;
            _bullets.Add(new Projectile
            {
                X = _player.X,
                Y = _player.Y,
                DirX = px,
                DirY = py,
                Damage = damage,
                PierceRemaining = pierce,
                Speed = bulletSpeed,
            });
        }

        _weaponCooldownRemainingMs = EffectiveCooldownMs;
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
        float width = _combat.Map.Width;
        float height = _combat.Map.Height;
        for (int i = _bullets.Count - 1; i >= 0; i--)
        {
            var bullet = _bullets[i];
            float prevX = bullet.X;
            float prevY = bullet.Y;
            float step = bullet.Speed * TickSeconds;
            bullet.X = prevX + bullet.DirX * step;
            bullet.Y = prevY + bullet.DirY * step;

            int hitIndex = FindFirstHitEnemy(bullet, prevX, prevY, bullet.X, bullet.Y);
            if (hitIndex >= 0)
            {
                var enemy = _enemies[hitIndex];
                bullet.HitEnemies.Add(enemy);
                float beforeX = enemy.X;
                float beforeY = enemy.Y;
                HurtResult result = EnemyHurt.Apply(enemy, bullet.Damage, bullet.DirX, bullet.DirY);
                if (result.Applied)
                {
                    // EX-24: the knockback displacement is re-applied through the same circle move + push-out
                    // so the enemy stops outside any obstacle instead of ending inside it.
                    float ex = beforeX;
                    float ey = beforeY;
                    _layout.MoveCircle(ref ex, ref ey, enemy.X - beforeX, enemy.Y - beforeY, EnemyRadius(enemy));
                    enemy.X = Math.Clamp(ex, 0f, width);
                    enemy.Y = Math.Clamp(ey, 0f, height);
                    _events.Add(new EnemyDamagedEvent(enemy.Id, bullet.Damage, result.HpAfter));
                    if (result.Died)
                    {
                        OnEnemyKilled(enemy);
                        _enemies.RemoveAt(hitIndex);
                        if (enemy.IsBoss)
                        {
                            OnBossDeath(enemy);
                        }
                    }
                    else
                    {
                        TrySwitchBossPhase(enemy, result.HpAfter);
                    }
                }

                if (bullet.PierceRemaining > 0)
                {
                    bullet.PierceRemaining--;
                }
                else
                {
                    _bullets.RemoveAt(i);
                    continue;
                }
            }

            if (bullet.X < 0f || bullet.X > width || bullet.Y < 0f || bullet.Y > height)
            {
                _bullets.RemoveAt(i);
            }
        }
    }

    private int FindFirstHitEnemy(Projectile bullet, float ax, float ay, float bx, float by)
    {
        for (int i = 0; i < _enemies.Count; i++)
        {
            var enemy = _enemies[i];
            if (enemy.IsDead || bullet.HitEnemies.Contains(enemy))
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

    private void OnEnemyKilled(EnemyState enemy)
    {
        _kills++;
        if (!_rewardsById.TryGetValue(enemy.Id, out var reward))
        {
            return;
        }

        int xp = reward.Xp * (100 + XpGainPercent) / 100;
        int gold = reward.Gold * (100 + GoldGainPercent) / 100;
        _gold += gold;
        _events.Add(new EnemyKilledEvent(enemy.Id, xp, gold));

        int leech = LifeOnKill;
        if (leech > 0)
        {
            HealBy(leech);
        }

        AddXp(xp);
    }

    private void MoveEnemies()
    {
        if (!ReferenceEquals(_nav.Layout, _layout))
        {
            _nav = new NavGrid(_room.Id, _layout);
        }

        // The 48 px boss field is computed lazily, only while a boss is alive in its chase (Interval) state.
        bool needBossField = false;
        foreach (var enemy in _enemies)
        {
            if (enemy.IsBoss && enemy.BossState == BossAttackState.Interval)
            {
                needBossField = true;
                break;
            }
        }

        // Player cell change / room entry recomputes the cached distance field (4.11.5).
        _nav.UpdatePlayer(_player.X, _player.Y, needBossField);

        foreach (var enemy in _enemies)
        {
            // RG-22: a boss stops during telegraph; dash movement is driven by UpdateBoss.
            if (enemy.IsBoss && enemy.BossState != BossAttackState.Interval)
            {
                continue;
            }

            float radius = EnemyRadius(enemy);
            // Grid path steering replaces only the direction source; step and MoveCircle push-out stay the same.
            // When navigation is unreachable ResolveTarget falls back to the player body (straight chase + slide).
            _nav.ResolveTarget(enemy.X, enemy.Y, radius, _player.X, _player.Y, out float targetX, out float targetY);
            float x = enemy.X;
            float y = enemy.Y;
            _nav.StepChase(ref x, ref y, targetX, targetY, _player.X, _player.Y, radius, enemy.Speed * TickSeconds);
            enemy.X = x;
            enemy.Y = y;
        }
    }

    private static float EnemyRadius(EnemyState enemy) =>
        enemy.IsBoss ? RoomLayout.BossRadius : RoomLayout.RegularRadius;

    private void ResolveContact()
    {
        float radius = _combat.Player.ContactRadius;
        float radiusSquared = radius * radius;
        int armor = Armor;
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
                int damage = Math.Max(1, enemy.ContactDamage - armor);
                _player.Hp = Math.Max(0, _player.Hp - damage);
            }

            enemy.ContactCooldownRemainingMs = enemy.ContactCooldownMs;
        }
    }

    private void EvaluateRoomAndOutcome()
    {
        if (_player.Hp <= 0)
        {
            _outcome = RunOutcome.Lost;
            _events.Add(new RunEndedEvent(_outcome));
            return;
        }

        if (!_roomCleared && IsRoomCleared())
        {
            _roomCleared = true;
            _doorOpen = true;
            _events.Add(new RoomClearedEvent(_room.Id));
        }

        if (_doorOpen &&
            Distance(_player.X, _player.Y, _room.Exit.X, _room.Exit.Y) <= _config.Run.DoorRadius)
        {
            AdvanceRoom();
        }
    }

    private bool IsRoomCleared()
    {
        if (_room.Type == "shop")
        {
            return true;
        }

        return _spawnedCount >= _room.EnemyCount && _enemies.Count == 0;
    }

    // ---------- boss (docs/design/roguelike-core.md 4.10) ----------

    /// <summary>RG-17: the boss spawns on the first tick of a boss room at (floor(w/2), floor(h/4)).</summary>
    private void UpdateBossSpawn()
    {
        if (_room.Type != "boss" || _spawnedCount > 0 || _room.EnemyPool.Count == 0)
        {
            return;
        }

        int spawnX = (int)RoomLayout.BossEntryX;
        int spawnY = (int)RoomLayout.BossEntryY;
        var boss = SpawnEnemy(_room.EnemyPool[0], spawnX, spawnY);
        _spawnedCount = 1;
        _spawnIndex = 1;
        _events.Add(new BossEnteredEvent(boss.Id));
    }

    /// <summary>RG-23: interval wait -> telegraph -> release -> interval, in fixed array order.</summary>
    private void UpdateBoss()
    {
        int count = _enemies.Count;
        for (int i = 0; i < count; i++)
        {
            var enemy = _enemies[i];
            if (!enemy.IsBoss || enemy.IsDead)
            {
                continue;
            }

            switch (enemy.BossState)
            {
                case BossAttackState.Interval:
                    enemy.BossIntervalRemainingMs = Math.Max(0, enemy.BossIntervalRemainingMs - TickMs);
                    if (enemy.BossIntervalRemainingMs <= 0)
                    {
                        BeginTelegraph(enemy);
                    }

                    break;
                case BossAttackState.Telegraph:
                    enemy.BossTelegraphRemainingMs = Math.Max(0, enemy.BossTelegraphRemainingMs - TickMs);
                    if (enemy.BossTelegraphRemainingMs <= 0)
                    {
                        ReleaseTelegraph(enemy);
                    }

                    break;
                case BossAttackState.Dash:
                    UpdateDash(enemy);
                    break;
            }
        }
    }

    private static IReadOnlyList<BossAttackConfig> CurrentAttackSequence(EnemyState enemy)
    {
        var boss = enemy.Boss!;
        return enemy.BossPhase == 2 ? boss.Phase2Attacks : boss.Phase1Attacks;
    }

    private void BeginTelegraph(EnemyState enemy)
    {
        var sequence = CurrentAttackSequence(enemy);
        if (sequence.Count == 0)
        {
            return;
        }

        int index = Math.Clamp(enemy.BossAttackIndex, 0, sequence.Count - 1);
        var attack = sequence[index];
        enemy.BossAttackIndex = index;
        enemy.BossCurrentAttack = attack;
        enemy.BossAttackStartedPhase = enemy.BossPhase;
        enemy.BossState = BossAttackState.Telegraph;
        enemy.BossTelegraphRemainingMs = attack.TelegraphMs;
        enemy.BossDashRemainingMs = 0;

        if (attack.Type == "fan" || attack.Type == "dash")
        {
            float dx = _player.X - enemy.X;
            float dy = _player.Y - enemy.Y;
            float dist = MathF.Sqrt(dx * dx + dy * dy);
            if (dist > MinDistance)
            {
                enemy.BossLockDirX = dx / dist;
                enemy.BossLockDirY = dy / dist;
            }
            else
            {
                enemy.BossLockDirX = 1f;
                enemy.BossLockDirY = 0f;
            }
        }
        else
        {
            enemy.BossLockDirX = 0f;
            enemy.BossLockDirY = 0f;
        }
    }

    private void ReleaseTelegraph(EnemyState enemy)
    {
        var attack = enemy.BossCurrentAttack;
        if (attack is null)
        {
            FinishAttack(enemy);
            return;
        }

        switch (attack.Type)
        {
            case "fan":
                SpawnFanBullets(enemy, attack);
                FinishAttack(enemy);
                break;
            case "ring":
                SpawnRingBullets(enemy, attack);
                FinishAttack(enemy);
                break;
            case "dash":
                enemy.BossState = BossAttackState.Dash;
                enemy.BossTelegraphRemainingMs = 0;
                enemy.BossDashRemainingMs = attack.DashDurationMs ?? 0;
                break;
            case "summon":
                SpawnSummons(enemy, attack);
                FinishAttack(enemy);
                break;
            default:
                FinishAttack(enemy);
                break;
        }
    }

    /// <summary>EX-21 / EX-23: dash along the locked direction; stops at the map boundary or on the first
    /// obstacle (circle tangent to the body rect) and ends the dash immediately.</summary>
    private void UpdateDash(EnemyState enemy)
    {
        var attack = enemy.BossCurrentAttack;
        int dashSpeed = attack?.DashSpeed ?? 0;
        float step = dashSpeed * TickSeconds;
        float width = _combat.Map.Width;
        float height = _combat.Map.Height;
        float nx = enemy.X + enemy.BossLockDirX * step;
        float ny = enemy.Y + enemy.BossLockDirY * step;
        bool hitBoundary = nx < 0f || nx > width || ny < 0f || ny > height;
        float x = enemy.X;
        float y = enemy.Y;
        bool hitObstacle = _layout.MoveCircle(ref x, ref y, enemy.BossLockDirX * step, enemy.BossLockDirY * step, RoomLayout.BossRadius);
        enemy.X = Math.Clamp(x, 0f, width);
        enemy.Y = Math.Clamp(y, 0f, height);
        enemy.BossDashRemainingMs = Math.Max(0, enemy.BossDashRemainingMs - TickMs);
        if (hitBoundary || hitObstacle || enemy.BossDashRemainingMs <= 0)
        {
            FinishAttack(enemy);
        }
    }

    /// <summary>RG-24 / EX-17: after a phase switch mid-attack the sequence restarts at index 0.</summary>
    private void FinishAttack(EnemyState enemy)
    {
        var boss = enemy.Boss!;
        int nextIndex;
        if (enemy.BossAttackStartedPhase != enemy.BossPhase)
        {
            nextIndex = 0;
        }
        else
        {
            int count = CurrentAttackSequence(enemy).Count;
            nextIndex = count <= 0 ? 0 : (enemy.BossAttackIndex + 1) % count;
        }

        enemy.BossAttackIndex = nextIndex;
        enemy.BossAttackStartedPhase = enemy.BossPhase;
        enemy.BossCurrentAttack = null;
        enemy.BossState = BossAttackState.Interval;
        enemy.BossIntervalRemainingMs = boss.AttackIntervalMs;
        enemy.BossTelegraphRemainingMs = 0;
        enemy.BossDashRemainingMs = 0;
        enemy.BossLockDirX = 0f;
        enemy.BossLockDirY = 0f;
    }

    private void SpawnFanBullets(EnemyState enemy, BossAttackConfig attack)
    {
        int count = attack.Count ?? 0;
        float spreadDeg = attack.SpreadDeg ?? 0;
        int speed = attack.BulletSpeed ?? 0;
        int damage = attack.BulletDamage ?? 0;
        float dirX = enemy.BossLockDirX;
        float dirY = enemy.BossLockDirY;
        for (int i = 0; i < count; i++)
        {
            float offsetDeg = 0f;
            if (count > 1 && spreadDeg > 0f)
            {
                offsetDeg = -spreadDeg / 2f + spreadDeg * i / (count - 1);
            }

            float rad = offsetDeg * (MathF.PI / 180f);
            float cos = MathF.Cos(rad);
            float sin = MathF.Sin(rad);
            float px = dirX * cos - dirY * sin;
            float py = dirX * sin + dirY * cos;
            _enemyBullets.Add(new EnemyProjectile
            {
                X = enemy.X,
                Y = enemy.Y,
                DirX = px,
                DirY = py,
                Speed = speed,
                Damage = damage,
            });
        }
    }

    private void SpawnRingBullets(EnemyState enemy, BossAttackConfig attack)
    {
        int count = attack.Count ?? 0;
        int speed = attack.BulletSpeed ?? 0;
        int damage = attack.BulletDamage ?? 0;
        for (int i = 0; i < count; i++)
        {
            float rad = i * (2f * MathF.PI / count);
            _enemyBullets.Add(new EnemyProjectile
            {
                X = enemy.X,
                Y = enemy.Y,
                DirX = MathF.Cos(rad),
                DirY = MathF.Sin(rad),
                Speed = speed,
                Damage = damage,
            });
        }
    }

    /// <summary>
    /// EX-22: alternate left/right 48 px, 96 px, ... around the boss and search outward for the first legal
    /// landing point (radius 24 circle clear of every obstacle, not already taken by this cast); a summon
    /// with no legal point on either side is skipped (4.11.3).
    /// </summary>
    private void SpawnSummons(EnemyState enemy, BossAttackConfig attack)
    {
        int count = attack.SummonCount ?? 0;
        string id = attack.SummonEnemyId ?? string.Empty;
        var points = _layout.FindSummonPoints(enemy.X, enemy.Y, count);
        _lastSummonPoints = points;
        for (int i = 0; i < points.Count; i++)
        {
            SpawnEnemy(id, points[i].X, points[i].Y, isSummon: true);
        }
    }

    /// <summary>Landing points the current summon telegraph will use (empty unless the boss is telegraphing a summon).</summary>
    public IReadOnlyList<RoomPoint> PreviewSummonPoints(EnemyState enemy)
    {
        ArgumentNullException.ThrowIfNull(enemy);
        if (enemy.BossCurrentAttack is null || enemy.BossCurrentAttack.Type != "summon")
        {
            return Array.Empty<RoomPoint>();
        }

        return _layout.FindSummonPoints(enemy.X, enemy.Y, enemy.BossCurrentAttack.SummonCount ?? 0);
    }

    /// <summary>RG-20 / EX-18: phase 2 triggers on a surviving hit at or below the threshold; lethal hits skip it.</summary>
    private void TrySwitchBossPhase(EnemyState enemy, int hpAfter)
    {
        if (!enemy.IsBoss || enemy.BossPhase != 1 || hpAfter <= 0)
        {
            return;
        }

        int threshold = enemy.MaxHp * enemy.Boss!.Phase2HpPercent / 100;
        if (hpAfter > threshold)
        {
            return;
        }

        enemy.BossPhase = 2;
        _events.Add(new BossPhaseChangedEvent(enemy.Id, 2));
        if (enemy.BossState == BossAttackState.Interval)
        {
            enemy.BossAttackIndex = 0;
            enemy.BossAttackStartedPhase = 2;
        }
    }

    /// <summary>RG-18: when a boss dies its summons and enemy bullets vanish without rewards.</summary>
    private void OnBossDeath(EnemyState boss)
    {
        _events.Add(new BossKilledEvent(boss.Id));
        for (int i = _enemies.Count - 1; i >= 0; i--)
        {
            if (_enemies[i].IsSummon)
            {
                _enemies.RemoveAt(i);
            }
        }

        _enemyBullets.Clear();
    }

    /// <summary>RG-25 / RG-26: advance enemy bullets 20 ms; hit the player within player.contactRadius.</summary>
    private void UpdateEnemyBullets()
    {
        float radius = _combat.Player.ContactRadius;
        float radiusSquared = radius * radius;
        int armor = Armor;
        float width = _combat.Map.Width;
        float height = _combat.Map.Height;
        for (int i = _enemyBullets.Count - 1; i >= 0; i--)
        {
            var bullet = _enemyBullets[i];
            float step = bullet.Speed * TickSeconds;
            bullet.X += bullet.DirX * step;
            bullet.Y += bullet.DirY * step;

            float dx = _player.X - bullet.X;
            float dy = _player.Y - bullet.Y;
            if (dx * dx + dy * dy <= radiusSquared)
            {
                int damage = Math.Max(1, bullet.Damage - armor);
                _player.Hp = Math.Max(0, _player.Hp - damage);
                _enemyBullets.RemoveAt(i);
                continue;
            }

            if (bullet.X < 0f || bullet.X > width || bullet.Y < 0f || bullet.Y > height)
            {
                _enemyBullets.RemoveAt(i);
            }
        }
    }

    // ---------- xp / skills ----------

    private void AddXp(int amount)
    {
        if (_level >= _config.Run.MaxLevel)
        {
            return;
        }

        _xp += amount;
        while (_level < _config.Run.MaxLevel)
        {
            int threshold = _config.Run.LevelUpBaseXp + (_level - 1) * _config.Run.LevelUpXpStep;
            if (_xp < threshold)
            {
                break;
            }

            _xp -= threshold;
            _level++;
            _events.Add(new LevelUpEvent(_level));
            _pendingLevelUps.Enqueue(_level);
        }

        if (_level >= _config.Run.MaxLevel)
        {
            _xp = 0;
        }

        EnsureActiveChoice();
    }

    private void EnsureActiveChoice()
    {
        while (_activeChoice is null && _pendingLevelUps.Count > 0)
        {
            int level = _pendingLevelUps.Dequeue();
            var eligible = new List<string>();
            foreach (var skill in _config.Skills)
            {
                if (GetSkillStacks(skill.Id) < skill.MaxStacks)
                {
                    eligible.Add(skill.Id);
                }
            }

            int count = Math.Min(_config.Run.LevelUpChoiceCount, eligible.Count);
            if (count <= 0)
            {
                continue;
            }

            if (eligible.Count > count)
            {
                for (int i = 0; i < count; i++)
                {
                    int span = eligible.Count - i;
                    int pick = i + (int)(_rng.NextUInt() % (uint)span);
                    string tmp = eligible[i];
                    eligible[i] = eligible[pick];
                    eligible[pick] = tmp;
                }
            }

            var offered = eligible.GetRange(0, count).ToArray();
            _activeChoice = new PendingSkillChoice(level, offered);
            _events.Add(new SkillChoicesOfferedEvent(level, offered));
        }
    }

    private void HealBy(int amount)
    {
        _player.MaxHp = MaxHp;
        _player.Hp = Math.Min(_player.MaxHp, _player.Hp + amount);
    }

    private int SumEffect(string effect)
    {
        int total = 0;
        foreach (var skill in _config.Skills)
        {
            if (skill.Effect == effect)
            {
                int stacks = GetSkillStacks(skill.Id);
                if (stacks > 0)
                {
                    total += stacks * skill.Value;
                }
            }
        }

        foreach (var buff in _config.Buffs)
        {
            if (buff.Effect == effect)
            {
                int stacks = GetBuffStacks(buff.Id);
                if (stacks > 0)
                {
                    total += stacks * buff.Value;
                }
            }
        }

        return total;
    }

    private RoguelikeWeaponLevelConfig CurrentWeaponLevelStats()
    {
        var weapon = _weaponsById[_weaponId];
        int index = Math.Clamp(_weaponLevel, 1, weapon.Levels.Count) - 1;
        return weapon.Levels[index];
    }

    private static float Distance(float ax, float ay, float bx, float by)
    {
        float dx = ax - bx;
        float dy = ay - by;
        return MathF.Sqrt(dx * dx + dy * dy);
    }

    private static string FormatFloat(float value) => value.ToString("R", CultureInfo.InvariantCulture);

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
