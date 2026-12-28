using System.Globalization;
using System.IO;
using System.Text;
using Core.Combat;
using Core.Config;
using Godot;

/// <summary>
/// Godot-facing adapter around Core's <see cref="CombatLoop"/> (docs/design/combat-loop.md,
/// docs/design/enemy-hurt.md). Presentation (main.gd) never re-implements combat rules: it only
/// forwards player input, reads state for drawing, and asks this bridge to write the single
/// <c>run_end duration_ms= &lt;ms&gt;</c> line to client/Logs/run.log once per run.
/// All tunables come from shared/data/combat.json via <see cref="CombatConfig.Load"/>.
/// </summary>
[GlobalClass]
public partial class CombatBridge : RefCounted
{
    public const int DefaultSeed = 20261228;
    private const float MinDistance = 1e-4f;
    private const int MaxAutoplayTicks = 10_000_000;

    private CombatLoop? _loop;
    private int _mapWidth;
    private int _mapHeight;
    private int _contactRadius;
    private int _killTarget;
    private bool _logWritten;

    /// <summary>Loads combat.json (relative to the Godot project) and starts a run with <see cref="DefaultSeed"/>.</summary>
    public void Init() => InitWithSeed(DefaultSeed);

    /// <summary>Loads combat.json and starts a run with an explicit seed (same seed reproduces the run).</summary>
    public void InitWithSeed(int seed)
    {
        string clientDir = ProjectSettings.GlobalizePath("res://");
        string configPath = Path.GetFullPath(Path.Combine(clientDir, "..", "shared", "data", "combat.json"));
        CombatConfig cfg = CombatConfig.Load(configPath);
        _loop = new CombatLoop(cfg, seed);
        _mapWidth = cfg.Map.Width;
        _mapHeight = cfg.Map.Height;
        _contactRadius = cfg.Player.ContactRadius;
        _killTarget = cfg.Run.KillTarget;
        _logWritten = false;
    }

    /// <summary>Advances one 20 ms tick with a manual move input (unit vector components, -1..1).</summary>
    public void Step(float moveX, float moveY) => RequireLoop().Step(moveX, moveY);

    public bool IsFinished() => RequireLoop().IsFinished;

    public long ElapsedMs() => RequireLoop().ElapsedMs;

    public int Kills() => RequireLoop().Kills;

    public string RunResultName() => RequireLoop().Result.ToString();

    public float PlayerX() => RequireLoop().Player.X;

    public float PlayerY() => RequireLoop().Player.Y;

    public int PlayerHp() => RequireLoop().Player.Hp;

    public int PlayerMaxHp() => RequireLoop().Player.MaxHp;

    public int MapWidth() => _mapWidth;

    public int MapHeight() => _mapHeight;

    public int ContactRadius() => _contactRadius;

    public int KillTarget() => _killTarget;

    public int EnemyCount() => RequireLoop().Enemies.Count;

    public string EnemyId(int index) => RequireLoop().Enemies[index].Id;

    public float EnemyX(int index) => RequireLoop().Enemies[index].X;

    public float EnemyY(int index) => RequireLoop().Enemies[index].Y;

    public int EnemyHp(int index) => RequireLoop().Enemies[index].Hp;

    public int EnemyMaxHp(int index) => RequireLoop().Enemies[index].MaxHp;

    public bool EnemyFlashing(int index) => RequireLoop().Enemies[index].HitFlashRemainingMs > 0f;

    public int BulletCount() => RequireLoop().Bullets.Count;

    public float BulletX(int index) => RequireLoop().Bullets[index].X;

    public float BulletY(int index) => RequireLoop().Bullets[index].Y;

    /// <summary>
    /// Headless autoplay (combat-loop.md §2.2 step 3): advances the whole run synchronously,
    /// moving away from the nearest alive enemy along the opposite direction (no move when no enemy
    /// is alive), then writes the run_end log line. Returns the log line plus result/kills summary.
    /// </summary>
    public string RunAutoplayToEnd()
    {
        CombatLoop loop = RequireLoop();
        int guard = 0;
        while (!loop.IsFinished && guard++ < MaxAutoplayTicks)
        {
            (float moveX, float moveY) = ComputeAutoplayMove(loop);
            loop.Step(moveX, moveY);
        }

        string line = WriteRunLog();
        return line
            + " result= " + loop.Result.ToString()
            + " kills= " + loop.Kills.ToString(CultureInfo.InvariantCulture);
    }

    /// <summary>Appends <c>run_end duration_ms= &lt;ms&gt;</c> to client/Logs/run.log once per run and returns the line.</summary>
    public string WriteRunLog()
    {
        CombatLoop loop = RequireLoop();
        string line = "run_end duration_ms= " + loop.ElapsedMs.ToString(CultureInfo.InvariantCulture);
        if (!_logWritten)
        {
            string clientDir = ProjectSettings.GlobalizePath("res://");
            string logDir = Path.Combine(clientDir, "Logs");
            Directory.CreateDirectory(logDir);
            string logPath = Path.Combine(logDir, "run.log");
            File.AppendAllText(logPath, line + "\n", new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
            _logWritten = true;
        }

        return line;
    }

    private static (float MoveX, float MoveY) ComputeAutoplayMove(CombatLoop loop)
    {
        PlayerState player = loop.Player;
        EnemyState? nearest = null;
        float bestSquared = float.MaxValue;
        foreach (EnemyState enemy in loop.Enemies)
        {
            if (enemy.IsDead)
            {
                continue;
            }

            float dx = enemy.X - player.X;
            float dy = enemy.Y - player.Y;
            float squared = dx * dx + dy * dy;
            if (squared < bestSquared)
            {
                bestSquared = squared;
                nearest = enemy;
            }
        }

        if (nearest is null)
        {
            return (0f, 0f);
        }

        float distance = MathF.Sqrt(bestSquared);
        if (distance <= MinDistance)
        {
            return (0f, 0f);
        }

        return ((player.X - nearest.X) / distance, (player.Y - nearest.Y) / distance);
    }

    private CombatLoop RequireLoop() =>
        _loop ?? throw new InvalidOperationException("CombatBridge.InitWithSeed must be called before use");
}
