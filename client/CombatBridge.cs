using System.Globalization;
using System.IO;
using System.Text;
using Core.Combat;
using Core.Config;
using Core.Roguelike;
using Godot;

/// <summary>
/// Godot-facing adapter around Core's <see cref="RoguelikeRun"/> (docs/design/roguelike-core.md).
/// Presentation (main.gd) never re-implements the rules: it forwards player input, reads state for
/// drawing, and asks this bridge to run the headless autoplay smoke run.
/// All tunables come from shared/data/roguelike.json and shared/data/combat.json.
/// </summary>
[GlobalClass]
public partial class CombatBridge : RefCounted
{
    public const int DefaultSeed = 20261228;
    private const float MinDistance = 1e-4f;
    private const int MaxAutoplayTicks = 10_000_000;
    private const float WallMargin = 70f;
    private const float PropShadowPx = 8f; // prop canvas = collision body + 8 px right / bottom shadow (roguelike-assets.md 8.4)

    // Obstacle-aware autoplay navigation (IT-006): 4 px grid over the 960 x 540 map.
    private const float NavCellSize = 4f;
    private const int NavCols = 240;
    private const int NavRows = 135;
    private const float ArriveEpsilon = 0.05f;

    private RoguelikeConfig? _rogueConfig;
    private readonly Dictionary<string, int> _enemyHitFlashMs = new();
    private RoguelikeRun? _run;
    private readonly Dictionary<EnemyState, int> _enemyUids = new();
    private int _nextEnemyUid = 1;
    private int _mapWidth;
    private int _mapHeight;
    private int _contactRadius;
    private bool _logWritten;

    // Presentation-side counters driven by Core events.
    private int _roomsCleared;
    private int _levelUps;
    private int _skillsPicked;
    private int _buffsPicked;
    private int _merchantBuys;
    private int _bossEntered;
    private int _bossPhaseChanges;
    private int _bossKills;

    // Buff point bookkeeping: Core exposes only RemainingBuffPoints, so the bridge tracks which
    // ground points are still on the floor for drawing and for autoplay routing.
    private readonly List<string> _buffPointIds = new();
    private readonly List<float> _buffPointX = new();
    private readonly List<float> _buffPointY = new();
    private readonly List<bool> _buffPointPicked = new();
    private int _buffPointUnpicked;

    // Current room key (chapter:room) and per-room autoplay flags.
    private string _roomKey = string.Empty;
    private bool _autoplayMerchantDone;

    // Autoplay navigation cache (obstacle-aware pathing, cleared on room change).
    private string _navKey = string.Empty;
    private bool[] _navWalkable = Array.Empty<bool>();
    private string _navTargetKey = string.Empty;
    private int _navTargetCell = -1;
    private int[] _navDist = Array.Empty<int>();
    private int[] _navQueue = Array.Empty<int>();

    // ---------- init / step ----------

    /// <summary>Loads the configs (relative to the Godot project) and starts a run with <see cref="DefaultSeed"/>.</summary>
    public void Init() => InitWithSeed(DefaultSeed);

    /// <summary>Loads the configs and starts a run with an explicit seed (same seed reproduces the run).</summary>
    public void InitWithSeed(int seed)
    {
        string clientDir = ProjectSettings.GlobalizePath("res://");
        string dataDir = Path.GetFullPath(Path.Combine(clientDir, "..", "shared", "data"));
        CombatConfig combat = CombatConfig.Load(Path.Combine(dataDir, "combat.json"));
        RoguelikeConfig rogue = RoguelikeConfig.Load(Path.Combine(dataDir, "roguelike.json"));
        _rogueConfig = rogue;
        _enemyHitFlashMs.Clear();
        foreach (EnemyConfig enemy in combat.Enemies)
        {
            _enemyHitFlashMs[enemy.Id] = enemy.HitFlashMs;
        }

        _run = new RoguelikeRun(rogue, combat, seed);
        _mapWidth = combat.Map.Width;
        _mapHeight = combat.Map.Height;
        _contactRadius = combat.Player.ContactRadius;
        ResetPresentationState();
        _roomKey = string.Empty;
        SyncRoomState();
        DrainEvents(); // clears the initial RoomEntered event
    }

    /// <summary>Advances one 20 ms tick with a manual move input (unit vector components, -1..1).</summary>
    public void Step(float moveX, float moveY)
    {
        RoguelikeRun run = RequireRun();
        run.Step(moveX, moveY);
        SyncRoomState();
        DrainEvents();
    }

    // ---------- run state ----------

    public bool IsFinished() => RequireRun().IsFinished;

    public bool IsPaused() => RequireRun().IsPaused;

    public string OutcomeName() => RequireRun().Outcome.ToString();

    public string RunResultName() => OutcomeName();

    public long ElapsedMs() => RequireRun().ElapsedMs;

    public int Kills() => RequireRun().Kills;

    public float PlayerX() => RequireRun().Player.X;

    public float PlayerY() => RequireRun().Player.Y;

    public int PlayerHp() => RequireRun().Player.Hp;

    public int PlayerMaxHp() => RequireRun().Player.MaxHp;

    public int MapWidth() => _mapWidth;

    public int MapHeight() => _mapHeight;

    public int ContactRadius() => _contactRadius;

    public int Level() => RequireRun().Level;

    public int Xp() => RequireRun().Xp;

    public int XpToNextLevel() => RequireRun().XpToNextLevel;

    public int Gold() => RequireRun().Gold;

    public int ChapterIndex() => RequireRun().ChapterIndex;

    public int RoomIndex() => RequireRun().RoomIndex;

    public string ChapterName()
    {
        RoguelikeRun run = RequireRun();
        return _rogueConfig is null ? string.Empty : _rogueConfig.Chapters[run.ChapterIndex].Name;
    }

    public string RoomId() => RequireRun().CurrentRoomId;

    public string RoomType() => RequireRun().CurrentRoom.Type;

    public bool RoomCleared() => RequireRun().RoomCleared;

    public bool DoorOpen() => RequireRun().DoorOpen;

    public bool MerchantOpen() => RequireRun().MerchantOpen;

    public int ExitX() => RequireRun().CurrentRoom.Exit.X;

    public int ExitY() => RequireRun().CurrentRoom.Exit.Y;

    public int DoorRadius() => _rogueConfig is null ? 0 : _rogueConfig.Run.DoorRadius;

    public int MerchantX() => _rogueConfig is null ? 0 : _rogueConfig.Merchant.X;

    public int MerchantY() => _rogueConfig is null ? 0 : _rogueConfig.Merchant.Y;

    public int MerchantInteractRadius() => _rogueConfig is null ? 0 : _rogueConfig.Merchant.InteractRadius;

    /// <summary>True when the player stands inside the merchant interact radius of a shop room.</summary>
    public bool PlayerCanOpenMerchant()
    {
        RoguelikeRun run = RequireRun();
        if (run.IsFinished || run.CurrentRoom.Type != "shop" || _rogueConfig is null)
        {
            return false;
        }

        float dx = run.Player.X - _rogueConfig.Merchant.X;
        float dy = run.Player.Y - _rogueConfig.Merchant.Y;
        return dx * dx + dy * dy <= (float)_rogueConfig.Merchant.InteractRadius * _rogueConfig.Merchant.InteractRadius;
    }

    public int RoomsCleared() => _roomsCleared;

    public int LevelUps() => _levelUps;

    public int SkillsPicked() => _skillsPicked;

    public int BuffsPicked() => _buffsPicked;

    public int MerchantBuys() => _merchantBuys;

    // ---------- weapon / merchant ----------

    public string CurrentWeaponId() => RequireRun().CurrentWeaponId;

    public string CurrentWeaponName() => RequireRun().CurrentWeapon.Name;

    public int WeaponLevel() => RequireRun().WeaponLevel;

    public int WeaponMaxLevel() => RequireRun().CurrentWeapon.Levels.Count;

    public string WeaponIcon() => WeaponIconPath(RequireRun().CurrentWeaponId);

    /// <summary>Sprite hold style ("one" / "two") of a weapon; accepts ids with or without the "weapon." prefix. Unknown / empty ids default to "one".</summary>
    public string WeaponHold(string weaponId)
    {
        if (string.IsNullOrWhiteSpace(weaponId))
        {
            return "one";
        }

        string fullId = weaponId.StartsWith("weapon.", StringComparison.Ordinal) ? weaponId : "weapon." + weaponId;
        string hold = FindWeapon(fullId)?.Hold ?? string.Empty;
        return hold == "one" || hold == "two" ? hold : "one";
    }

    /// <summary>Gold needed for the next upgrade (RG-13), or -1 when the current weapon is max level.</summary>
    public int UpgradeCost()
    {
        RoguelikeRun run = RequireRun();
        RoguelikeWeaponConfig weapon = run.CurrentWeapon;
        if (run.WeaponLevel >= weapon.Levels.Count)
        {
            return -1;
        }

        int costIndex = run.WeaponLevel - 1;
        return costIndex >= 0 && costIndex < weapon.UpgradeCosts.Count ? weapon.UpgradeCosts[costIndex] : -1;
    }

    public int StockCount() => _rogueConfig is null ? 0 : _rogueConfig.Merchant.Stock.Count;

    public string StockId(int index)
    {
        if (_rogueConfig is null || index < 0 || index >= _rogueConfig.Merchant.Stock.Count)
        {
            return string.Empty;
        }

        return _rogueConfig.Merchant.Stock[index];
    }

    public string StockName(int index) => FindWeapon(StockId(index))?.Name ?? string.Empty;

    public int StockPrice(int index) => FindWeapon(StockId(index))?.Price ?? 0;

    /// <summary>Current level of the stocked weapon (read-only): run level when equipped, otherwise 1.</summary>
    public int StockLevel(int index)
    {
        string weaponId = StockId(index);
        if (string.IsNullOrEmpty(weaponId))
        {
            return 1;
        }

        RoguelikeRun run = RequireRun();
        return string.Equals(weaponId, run.CurrentWeaponId, StringComparison.Ordinal) ? run.WeaponLevel : 1;
    }

    /// <summary>Damage of the stocked weapon at <see cref="StockLevel"/> (read-only), from levels[].damage.</summary>
    public int StockDamage(int index)
    {
        RoguelikeWeaponConfig? weapon = FindWeapon(StockId(index));
        if (weapon is null)
        {
            return 0;
        }

        int levelIndex = StockLevel(index) - 1;
        if (levelIndex < 0 || levelIndex >= weapon.Levels.Count)
        {
            return 0;
        }

        return weapon.Levels[levelIndex].Damage;
    }

    public bool StockOwned(int index) => string.Equals(StockId(index), RequireRun().CurrentWeaponId, StringComparison.Ordinal);

    public string StockIcon(int index) => WeaponIconPath(StockId(index));

    public bool OpenShop()
    {
        bool opened = RequireRun().OpenMerchant();
        if (opened)
        {
            DrainEvents();
        }

        return opened;
    }

    public void CloseShop() => RequireRun().CloseMerchant();

    public bool BuyStock(int index)
    {
        string weaponId = StockId(index);
        if (string.IsNullOrEmpty(weaponId))
        {
            return false;
        }

        bool bought = RequireRun().BuyWeapon(weaponId);
        if (bought)
        {
            DrainEvents();
        }

        return bought;
    }

    public bool UpgradeWeapon()
    {
        bool upgraded = RequireRun().UpgradeCurrentWeapon();
        if (upgraded)
        {
            DrainEvents();
        }

        return upgraded;
    }

    // ---------- skill choice ----------

    public int ChoiceCount() => RequireRun().CurrentChoice?.SkillIds.Count ?? 0;

    public int ChoiceLevel() => RequireRun().CurrentChoice?.Level ?? 0;

    public string ChoiceSkillId(int index) => ChoiceIdAt(index);

    public string ChoiceSkillName(int index)
    {
        RoguelikeSkillConfig? skill = FindSkill(ChoiceIdAt(index));
        return skill?.Name ?? string.Empty;
    }

    public string ChoiceSkillDesc(int index) => FindSkill(ChoiceIdAt(index))?.Description ?? string.Empty;

    public string ChoiceSkillFamily(int index) => FindSkill(ChoiceIdAt(index))?.Family ?? string.Empty;

    public string ChoiceSkillIcon(int index) => SkillIconPath(ChoiceIdAt(index));

    public int ChoiceSkillStacks(int index) => RequireRun().GetSkillStacks(ChoiceIdAt(index));

    public int ChoiceSkillMaxStacks(int index) => FindSkill(ChoiceIdAt(index))?.MaxStacks ?? 0;

    public bool PickChoice(int index)
    {
        RoguelikeRun run = RequireRun();
        PendingSkillChoice? choice = run.CurrentChoice;
        if (choice is null || index < 0 || index >= choice.SkillIds.Count)
        {
            return false;
        }

        bool picked = run.ChooseSkill(choice.SkillIds[index]);
        if (picked)
        {
            DrainEvents();
        }

        return picked;
    }

    // ---------- buff points ----------

    public int BuffPointCount() => _buffPointPicked.Count;

    public string BuffPointId(int index) => index >= 0 && index < _buffPointIds.Count ? _buffPointIds[index] : string.Empty;

    public float BuffPointX(int index) => index >= 0 && index < _buffPointX.Count ? _buffPointX[index] : 0f;

    public float BuffPointY(int index) => index >= 0 && index < _buffPointY.Count ? _buffPointY[index] : 0f;

    public bool BuffPointPicked(int index) => index >= 0 && index < _buffPointPicked.Count && _buffPointPicked[index];

    public string BuffPointIcon(int index) => BuffIconPath(BuffPointId(index));

    // ---------- owned skills / buffs (HUD) ----------

    public int OwnedSkillCount() => CountOwnedSkills();

    public string OwnedSkillName(int displayIndex)
    {
        RoguelikeSkillConfig? skill = OwnedSkillAt(displayIndex);
        return skill?.Name ?? string.Empty;
    }

    public int OwnedSkillStacks(int displayIndex)
    {
        RoguelikeSkillConfig? skill = OwnedSkillAt(displayIndex);
        return skill is null ? 0 : RequireRun().GetSkillStacks(skill.Id);
    }

    public string OwnedSkillIcon(int displayIndex)
    {
        RoguelikeSkillConfig? skill = OwnedSkillAt(displayIndex);
        return skill is null ? string.Empty : SkillIconPath(skill.Id);
    }

    public int OwnedBuffCount() => CountOwnedBuffs();

    public string OwnedBuffName(int displayIndex)
    {
        RoguelikeBuffConfig? buff = OwnedBuffAt(displayIndex);
        return buff?.Name ?? string.Empty;
    }

    public int OwnedBuffStacks(int displayIndex)
    {
        RoguelikeBuffConfig? buff = OwnedBuffAt(displayIndex);
        return buff is null ? 0 : RequireRun().GetBuffStacks(buff.Id);
    }

    public string OwnedBuffIcon(int displayIndex)
    {
        RoguelikeBuffConfig? buff = OwnedBuffAt(displayIndex);
        return buff is null ? string.Empty : BuffIconPath(buff.Id);
    }

    // ---------- enemies / bullets ----------

    public int EnemyCount() => RequireRun().Enemies.Count;

    public string EnemyId(int index) => RequireRun().Enemies[index].Id;

    public float EnemyX(int index) => RequireRun().Enemies[index].X;

    public float EnemyY(int index) => RequireRun().Enemies[index].Y;

    public int EnemyHp(int index) => RequireRun().Enemies[index].Hp;

    public int EnemyMaxHp(int index) => RequireRun().Enemies[index].MaxHp;

    public bool EnemyFlashing(int index) => RequireRun().Enemies[index].HitFlashRemainingMs > 0f;

    // ---------- presentation-only read-only queries (IT-002) ----------

    /// <summary>Auto-aim horizontal direction (same rule as RoguelikeRun's nearest alive enemy; (1, 0) with no target). Read-only.</summary>
    public float AimDirX()
    {
        (float dirX, _) = ComputeAimDirection();
        return dirX;
    }

    /// <summary>Auto-aim vertical direction (same rule as RoguelikeRun's nearest alive enemy; (1, 0) with no target). Read-only.</summary>
    public float AimDirY()
    {
        (_, float dirY) = ComputeAimDirection();
        return dirY;
    }

    /// <summary>Remaining hit-flash milliseconds for the enemy at <paramref name="index"/> (read-only).</summary>
    public float EnemyHitFlashRemainingMs(int index) => RequireRun().Enemies[index].HitFlashRemainingMs;

    /// <summary>Configured hit-flash duration for the enemy at <paramref name="index" /> (0 = no white overlay). Read-only.</summary>
    public int EnemyHitFlashMs(int index)
    {
        string enemyId = RequireRun().Enemies[index].Id;
        return _enemyHitFlashMs.TryGetValue(enemyId, out int hitFlashMs) ? hitFlashMs : 0;
    }

    /// <summary>Stable per-instance uid assigned by the bridge (survives list index shifts as enemies die).</summary>
    public int EnemyUid(int index)
    {
        RoguelikeRun run = RequireRun();
        EnemyState enemy = run.Enemies[index];
        if (_enemyUids.Count > run.Enemies.Count + 16)
        {
            PruneEnemyUids(run);
        }

        if (!_enemyUids.TryGetValue(enemy, out int uid))
        {
            uid = _nextEnemyUid++;
            _enemyUids[enemy] = uid;
        }

        return uid;
    }

    private (float DirX, float DirY) ComputeAimDirection()
    {
        RoguelikeRun run = RequireRun();
        EnemyState? target = null;
        float bestSquared = float.MaxValue;
        foreach (EnemyState enemy in run.Enemies)
        {
            if (enemy.IsDead)
            {
                continue;
            }

            float dx = enemy.X - run.Player.X;
            float dy = enemy.Y - run.Player.Y;
            float squared = dx * dx + dy * dy;
            if (squared < bestSquared)
            {
                bestSquared = squared;
                target = enemy;
            }
        }

        if (target is null)
        {
            return (1f, 0f);
        }

        float tx = target.X - run.Player.X;
        float ty = target.Y - run.Player.Y;
        float dist = MathF.Sqrt(tx * tx + ty * ty);
        return dist > MinDistance ? (tx / dist, ty / dist) : (1f, 0f);
    }

    private void PruneEnemyUids(RoguelikeRun run)
    {
        var alive = new HashSet<EnemyState>();
        foreach (EnemyState enemy in run.Enemies)
        {
            alive.Add(enemy);
        }

        var stale = new List<EnemyState>();
        foreach (EnemyState key in _enemyUids.Keys)
        {
            if (!alive.Contains(key))
            {
                stale.Add(key);
            }
        }

        foreach (EnemyState key in stale)
        {
            _enemyUids.Remove(key);
        }
    }

    public int BulletCount() => RequireRun().Bullets.Count;

    public float BulletX(int index) => RequireRun().Bullets[index].X;

    public float BulletY(int index) => RequireRun().Bullets[index].Y;

    // ---------- boss read-only queries (IT-005, docs/design/roguelike-core.md 4.10) ----------

    /// <summary>Number of BossEntered events consumed since the last reset.</summary>
    public int BossEnteredCount() => _bossEntered;

    /// <summary>Number of BossPhaseChanged events consumed since the last reset.</summary>
    public int BossPhaseChangedCount() => _bossPhaseChanges;

    /// <summary>Number of BossKilled events consumed since the last reset.</summary>
    public int BossKilledCount() => _bossKills;

    /// <summary>Boss phase (1 or 2); 0 for regular enemies or an out-of-range index. Read-only.</summary>
    public int EnemyBossPhase(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? 0 : enemy.BossPhase;
    }

    /// <summary>Boss attack-cycle stage ("interval" / "telegraph" / "dash"); empty for non-boss. Read-only.</summary>
    public string EnemyBossAttackState(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        if (enemy is null || !enemy.IsBoss)
        {
            return string.Empty;
        }

        return enemy.BossState switch
        {
            BossAttackState.Telegraph => "telegraph",
            BossAttackState.Dash => "dash",
            _ => "interval",
        };
    }

    /// <summary>Current boss attack type (fan / ring / dash / summon); empty during interval or for non-boss. Read-only.</summary>
    public string EnemyBossAttackType(int index) => EnemyAt(index)?.BossCurrentAttack?.Type ?? string.Empty;

    public int EnemyBossTelegraphRemainingMs(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? 0 : enemy.BossTelegraphRemainingMs;
    }

    public int EnemyBossTelegraphTotalMs(int index) => EnemyAt(index)?.BossCurrentAttack?.TelegraphMs ?? 0;

    public int EnemyBossDashRemainingMs(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? 0 : enemy.BossDashRemainingMs;
    }

    public float EnemyBossLockDirX(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? 0f : enemy.BossLockDirX;
    }

    public float EnemyBossLockDirY(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? 0f : enemy.BossLockDirY;
    }

    public int EnemyBossAttackCount(int index) => EnemyAt(index)?.BossCurrentAttack?.Count ?? 0;

    public int EnemyBossAttackSpreadDeg(int index) => EnemyAt(index)?.BossCurrentAttack?.SpreadDeg ?? 0;

    public int EnemyBossAttackDashSpeed(int index) => EnemyAt(index)?.BossCurrentAttack?.DashSpeed ?? 0;

    public int EnemyBossAttackDashDurationMs(int index) => EnemyAt(index)?.BossCurrentAttack?.DashDurationMs ?? 0;

    public int EnemyBossAttackSummonCount(int index) => EnemyAt(index)?.BossCurrentAttack?.SummonCount ?? 0;

    public string EnemyBossAttackSummonEnemyId(int index) => EnemyAt(index)?.BossCurrentAttack?.SummonEnemyId ?? string.Empty;

    // ---------- obstacle layout / boss warning read-only queries (IT-006, docs/design/roguelike-core.md 4.11) ----------

    /// <summary>Obstacles of the current room layout (street 18 = 4 wall bands + 6 buildings + 6 cars + 2 traffic lights; subway 4 = wall bands).</summary>
    public int ObstacleCount() => RequireRun().Obstacles.Count;

    /// <summary>Obstacle kind: "wall" / "building" / "car" / "traffic_light"; empty when out of range.</summary>
    public string ObstacleKind(int index)
    {
        Obstacle? obstacle = ObstacleAt(index);
        if (obstacle is null)
        {
            return string.Empty;
        }

        return obstacle.Value.Kind switch
        {
            Core.Roguelike.ObstacleKind.Wall => "wall",
            Core.Roguelike.ObstacleKind.Building => "building",
            Core.Roguelike.ObstacleKind.Car => "car",
            Core.Roguelike.ObstacleKind.TrafficLight => "traffic_light",
            _ => string.Empty,
        };
    }

    /// <summary>Building / car type index 0..5 (prop texture index); wall band 0..3 (top / bottom / left / right).</summary>
    public int ObstacleTypeIndex(int index) => ObstacleAt(index)?.TypeIndex ?? 0;

    /// <summary>Car facing: 0 = right, 1 = left.</summary>
    public int ObstacleFacing(int index) => ObstacleAt(index)?.Facing ?? 0;

    /// <summary>Collision body rect from Core (integer map px), top-left origin.</summary>
    public int ObstacleX(int index) => ObstacleAt(index)?.X ?? 0;

    public int ObstacleY(int index) => ObstacleAt(index)?.Y ?? 0;

    public int ObstacleWidth(int index) => ObstacleAt(index)?.Width ?? 0;

    public int ObstacleHeight(int index) => ObstacleAt(index)?.Height ?? 0;

    // Drawing rect = Core body rect + the 8 px right / bottom shadow baked into the prop canvas (top-left anchor stays).
    public float ObstacleDrawX(int index) => ObstacleAt(index)?.X ?? 0;

    public float ObstacleDrawY(int index) => ObstacleAt(index)?.Y ?? 0;

    public float ObstacleDrawWidth(int index) => (ObstacleAt(index)?.Width ?? 0) + PropShadowPx;

    public float ObstacleDrawHeight(int index) => (ObstacleAt(index)?.Height ?? 0) + PropShadowPx;

    private Obstacle? ObstacleAt(int index)
    {
        RoguelikeRun run = RequireRun();
        return index >= 0 && index < run.Obstacles.Count ? run.Obstacles[index] : null;
    }

    // ---------- boss warning core data (IT-006, 4.10.7 / 4.11.2 / 4.11.3) ----------

    /// <summary>
    /// Boss dash warning corridor length along the locked direction: min(<paramref name="maxDistance"/>,
    /// distance to the map boundary, distance to the first obstacle body for the Boss radius) from Core.
    /// </summary>
    public float EnemyBossDashCorridorLength(int index, float maxDistance)
    {
        EnemyState? enemy = EnemyAt(index);
        if (enemy is null)
        {
            return 0f;
        }

        RoguelikeRun run = RequireRun();
        return run.Layout.ClearTravelDistance(enemy.X, enemy.Y, enemy.BossLockDirX, enemy.BossLockDirY, RoomLayout.BossRadius, maxDistance);
    }

    /// <summary>Number of legal landing points the current summon telegraph will use (Core PreviewSummonPoints; 0 unless summon).</summary>
    public int EnemyBossSummonPointCount(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? 0 : RequireRun().PreviewSummonPoints(enemy).Count;
    }

    public float EnemyBossSummonPointX(int index, int pointIndex)
    {
        IReadOnlyList<RoomPoint> points = SummonPreviewPoints(index);
        return pointIndex >= 0 && pointIndex < points.Count ? points[pointIndex].X : 0f;
    }

    public float EnemyBossSummonPointY(int index, int pointIndex)
    {
        IReadOnlyList<RoomPoint> points = SummonPreviewPoints(index);
        return pointIndex >= 0 && pointIndex < points.Count ? points[pointIndex].Y : 0f;
    }

    private IReadOnlyList<RoomPoint> SummonPreviewPoints(int index)
    {
        EnemyState? enemy = EnemyAt(index);
        return enemy is null ? Array.Empty<RoomPoint>() : RequireRun().PreviewSummonPoints(enemy);
    }

    // ---------- enemy bullets (IT-005, RG-25 / RG-26) ----------

    public int EnemyBulletCount() => RequireRun().EnemyBullets.Count;

    public float EnemyBulletX(int index) => RequireRun().EnemyBullets[index].X;

    public float EnemyBulletY(int index) => RequireRun().EnemyBullets[index].Y;

    public int EnemyBulletDamage(int index) => RequireRun().EnemyBullets[index].Damage;

    private EnemyState? EnemyAt(int index)
    {
        RoguelikeRun run = RequireRun();
        return index >= 0 && index < run.Enemies.Count ? run.Enemies[index] : null;
    }

    // ---------- restart ----------

    /// <summary>RG-16: resets the whole run after a win or a loss; returns false while still running.</summary>
    public bool RestartRun()
    {
        RoguelikeRun run = RequireRun();
        if (!run.Restart())
        {
            return false;
        }

        ResetPresentationState();
        _roomKey = string.Empty;
        SyncRoomState();
        DrainEvents();
        return true;
    }

    // ---------- run log / headless autoplay ----------

    /// <summary>
    /// Headless autoplay smoke run: clears every room, picks the first offered skill on each level-up,
    /// collects ground buff points, visits the merchant to upgrade / buy weapons, and stops when the run
    /// ends (Won or Lost). Returns the summary lines printed by main.gd.
    /// </summary>
    public string RunAutoplayToEnd()
    {
        RoguelikeRun run = RequireRun();
        int guard = 0;
        while (!run.IsFinished && guard++ < MaxAutoplayTicks)
        {
            AutoplayTick(run);
        }

        WriteRunLog();
        var inv = CultureInfo.InvariantCulture;
        string outcome = run.Outcome.ToString();
        string summary = "autoplay run_end result= " + outcome
            + " rooms_cleared= " + _roomsCleared.ToString(inv)
            + " level_ups= " + _levelUps.ToString(inv)
            + " skills_picked= " + _skillsPicked.ToString(inv)
            + " buffs_picked= " + _buffsPicked.ToString(inv)
            + " merchant_buys= " + _merchantBuys.ToString(inv);
        // AC-M0-1 compatibility: keep the legacy `run_end duration_ms= <ms>` token on stdout and in run.log.
        string legacy = "autoplay run_end duration_ms= " + run.ElapsedMs.ToString(inv) + " result= " + outcome;
        return legacy + "\n" + summary;
    }

    /// <summary>Appends <c>run_end duration_ms= &lt;ms&gt;</c> to client/Logs/run.log once per run and returns the line.</summary>
    public string WriteRunLog()
    {
        RoguelikeRun run = RequireRun();
        string line = "run_end duration_ms= " + run.ElapsedMs.ToString(CultureInfo.InvariantCulture);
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

    // ---------- autoplay policy ----------

    private void AutoplayTick(RoguelikeRun run)
    {
        if (run.CurrentChoice is not null)
        {
            PickChoice(0);
            return;
        }

        RoguelikeRoomConfig room = run.CurrentRoom;

        // Shop room: walk to the merchant once, do the trades, then leave through the exit.
        if (room.Type == "shop" && !_autoplayMerchantDone)
        {
            if (_rogueConfig is null)
            {
                _autoplayMerchantDone = true;
                return;
            }

            if (!run.OpenMerchant())
            {
                if (!MoveTowardAndStep(run, _rogueConfig.Merchant.X, _rogueConfig.Merchant.Y))
                {
                    _autoplayMerchantDone = true; // standing on the merchant but interaction refused
                }

                return;
            }

            DrainEvents();
            AutoplayMerchantTrades(run);
            return;
        }

        // Battle / elite room not yet cleared: kite away from the enemies while the weapon auto-fires.
        if (room.Type != "shop" && !run.DoorOpen)
        {
            (float moveX, float moveY) = ComputeCombatMove(run);
            run.Step(moveX, moveY);
            SyncRoomState();
            DrainEvents();
            return;
        }

        // Room cleared (or shop after trading): collect remaining buff points, then head to the exit.
        int buffIndex = NearestUnpickedBuffPoint(run.Player.X, run.Player.Y);
        if (buffIndex >= 0)
        {
            MoveTowardAndStep(run, _buffPointX[buffIndex], _buffPointY[buffIndex]);
            return;
        }

        MoveTowardAndStep(run, room.Exit.X, room.Exit.Y);
    }

    /// <summary>
    /// Obstacle-aware autoplay step toward (targetX, targetY): follows a 4 px cell BFS distance field around
    /// the Core obstacles (buildings / cars / traffic lights / wall bands) instead of pushing straight into them. Returns false
    /// when the target is already reached (caller stops steering toward it).
    /// </summary>
    private bool MoveTowardAndStep(RoguelikeRun run, float targetX, float targetY)
    {
        float dx = targetX - run.Player.X;
        float dy = targetY - run.Player.Y;
        float dist = MathF.Sqrt((dx * dx) + (dy * dy));
        if (dist <= ArriveEpsilon)
        {
            StepWith(run, 0f, 0f);
            return false;
        }

        float dirX = dx / dist;
        float dirY = dy / dist;
        if (!EnsureNavTarget(run, targetX, targetY))
        {
            StepWith(run, dirX, dirY);
            return true;
        }

        int startCell = NearestWalkableCell(run.Player.X, run.Player.Y);
        if (startCell < 0)
        {
            StepWith(run, dirX, dirY);
            return true;
        }

        if (startCell == _navTargetCell)
        {
            StepWith(run, 0f, 0f);
            return false;
        }

        int nextCell = PickNavNeighbor(startCell, _navDist[startCell]);
        if (nextCell < 0)
        {
            StepWith(run, dirX, dirY);
            return true;
        }

        float goalX = ((nextCell % NavCols) * NavCellSize) + (NavCellSize * 0.5f);
        float goalY = ((nextCell / NavCols) * NavCellSize) + (NavCellSize * 0.5f);
        float ndx = goalX - run.Player.X;
        float ndy = goalY - run.Player.Y;
        float len = MathF.Sqrt((ndx * ndx) + (ndy * ndy));
        if (len <= MinDistance)
        {
            StepWith(run, dirX, dirY);
            return true;
        }

        StepWith(run, ndx / len, ndy / len);
        return true;
    }

    private void StepWith(RoguelikeRun run, float moveX, float moveY)
    {
        run.Step(moveX, moveY);
        SyncRoomState();
        DrainEvents();
    }

    /// <summary>Builds the walkable cell grid for the current room (a cell centre is walkable when the player circle fits).</summary>
    private void EnsureNavGrid(RoguelikeRun run)
    {
        string key = run.ChapterIndex.ToString(CultureInfo.InvariantCulture) + ":" + run.CurrentRoomId;
        if (string.Equals(key, _navKey, StringComparison.Ordinal))
        {
            return;
        }

        _navKey = key;
        _navTargetKey = string.Empty;
        _navTargetCell = -1;
        _navWalkable = new bool[NavCols * NavRows];
        float radius = _contactRadius;
        for (int row = 0; row < NavRows; row++)
        {
            float cy = (row * NavCellSize) + (NavCellSize * 0.5f);
            for (int col = 0; col < NavCols; col++)
            {
                float cx = (col * NavCellSize) + (NavCellSize * 0.5f);
                _navWalkable[(row * NavCols) + col] = !run.Layout.CircleBlocked(cx, cy, radius);
            }
        }
    }

    /// <summary>Computes (once per target) the 4-neighbour BFS distance field from the target cell to every walkable cell.</summary>
    private bool EnsureNavTarget(RoguelikeRun run, float targetX, float targetY)
    {
        EnsureNavGrid(run);
        string key = targetX.ToString("R", CultureInfo.InvariantCulture) + "," + targetY.ToString("R", CultureInfo.InvariantCulture);
        if (string.Equals(key, _navTargetKey, StringComparison.Ordinal))
        {
            return _navTargetCell >= 0;
        }

        _navTargetKey = key;
        _navTargetCell = NearestWalkableCell(targetX, targetY);
        _navDist = new int[NavCols * NavRows];
        if (_navTargetCell < 0)
        {
            return false;
        }

        Array.Fill(_navDist, -1);
        if (_navQueue.Length != NavCols * NavRows)
        {
            _navQueue = new int[NavCols * NavRows];
        }

        int head = 0;
        int tail = 0;
        _navQueue[tail++] = _navTargetCell;
        _navDist[_navTargetCell] = 0;
        while (head < tail)
        {
            int cell = _navQueue[head++];
            int col = cell % NavCols;
            int row = cell / NavCols;
            int next = _navDist[cell] + 1;
            if (col > 0)
            {
                VisitNavCell(cell - 1, next, ref tail);
            }

            if (col < NavCols - 1)
            {
                VisitNavCell(cell + 1, next, ref tail);
            }

            if (row > 0)
            {
                VisitNavCell(cell - NavCols, next, ref tail);
            }

            if (row < NavRows - 1)
            {
                VisitNavCell(cell + NavCols, next, ref tail);
            }
        }

        return true;
    }

    private void VisitNavCell(int cell, int distance, ref int tail)
    {
        if (_navWalkable[cell] && _navDist[cell] < 0)
        {
            _navDist[cell] = distance;
            _navQueue[tail++] = cell;
        }
    }

    /// <summary>Walkable cell whose centre is nearest to (x, y); -1 when the grid has no walkable cell.</summary>
    private int NearestWalkableCell(float x, float y)
    {
        if (_navWalkable.Length == 0)
        {
            return -1;
        }

        int col = Math.Clamp((int)(x / NavCellSize), 0, NavCols - 1);
        int row = Math.Clamp((int)(y / NavCellSize), 0, NavRows - 1);
        int best = -1;
        float bestSquared = float.MaxValue;
        int maxRing = Math.Max(NavCols, NavRows);
        for (int ring = 0; ring <= maxRing; ring++)
        {
            if (best >= 0 && ((ring - 1) * NavCellSize) + 2f >= MathF.Sqrt(bestSquared))
            {
                break;
            }

            int c0 = col - ring;
            int c1 = col + ring;
            int r0 = row - ring;
            int r1 = row + ring;
            for (int r = r0; r <= r1; r++)
            {
                for (int c = c0; c <= c1; c++)
                {
                    if (ring > 0 && c != c0 && c != c1 && r != r0 && r != r1)
                    {
                        continue;
                    }

                    if (c < 0 || c >= NavCols || r < 0 || r >= NavRows)
                    {
                        continue;
                    }

                    int cell = (r * NavCols) + c;
                    if (!_navWalkable[cell])
                    {
                        continue;
                    }

                    float ddx = (c * NavCellSize) + (NavCellSize * 0.5f) - x;
                    float ddy = (r * NavCellSize) + (NavCellSize * 0.5f) - y;
                    float squared = (ddx * ddx) + (ddy * ddy);
                    if (squared < bestSquared)
                    {
                        bestSquared = squared;
                        best = cell;
                    }
                }
            }
        }

        return best;
    }

    /// <summary>Next cell to steer toward: a neighbour one BFS step closer to the goal, else the reachable neighbour of least distance.</summary>
    private int PickNavNeighbor(int cell, int currentDist)
    {
        int col = cell % NavCols;
        int row = cell / NavCols;
        int best = -1;
        int bestDist = int.MaxValue;
        if (currentDist > 0)
        {
            bestDist = currentDist - 1;
        }

        if (col > 0 && _navWalkable[cell - 1] && _navDist[cell - 1] >= 0)
        {
            ConsiderNavNeighbor(cell - 1, ref best, ref bestDist);
        }

        if (col < NavCols - 1 && _navWalkable[cell + 1] && _navDist[cell + 1] >= 0)
        {
            ConsiderNavNeighbor(cell + 1, ref best, ref bestDist);
        }

        if (row > 0 && _navWalkable[cell - NavCols] && _navDist[cell - NavCols] >= 0)
        {
            ConsiderNavNeighbor(cell - NavCols, ref best, ref bestDist);
        }

        if (row < NavRows - 1 && _navWalkable[cell + NavCols] && _navDist[cell + NavCols] >= 0)
        {
            ConsiderNavNeighbor(cell + NavCols, ref best, ref bestDist);
        }

        return best;
    }

    private void ConsiderNavNeighbor(int neighbor, ref int best, ref int bestDist)
    {
        int dist = _navDist[neighbor];
        if (dist < bestDist || (best < 0 && dist < int.MaxValue))
        {
            best = neighbor;
            bestDist = dist;
        }
    }

    private void AutoplayMerchantTrades(RoguelikeRun run)
    {
        int guard = 0;
        bool acted = true;
        while (acted && guard++ < 64)
        {
            acted = false;
            if (run.UpgradeCurrentWeapon())
            {
                DrainEvents();
                acted = true;
                continue;
            }

            if (_rogueConfig is null)
            {
                break;
            }

            foreach (string weaponId in _rogueConfig.Merchant.Stock)
            {
                if (string.Equals(weaponId, run.CurrentWeaponId, StringComparison.Ordinal))
                {
                    continue;
                }

                if (run.BuyWeapon(weaponId))
                {
                    DrainEvents();
                    acted = true;
                    break;
                }
            }
        }

        run.CloseMerchant();
        _autoplayMerchantDone = true;
    }

    private int NearestUnpickedBuffPoint(float x, float y)
    {
        int best = -1;
        float bestSquared = float.MaxValue;
        for (int i = 0; i < _buffPointPicked.Count; i++)
        {
            if (_buffPointPicked[i])
            {
                continue;
            }

            float dx = _buffPointX[i] - x;
            float dy = _buffPointY[i] - y;
            float squared = dx * dx + dy * dy;
            if (squared < bestSquared)
            {
                bestSquared = squared;
                best = i;
            }
        }

        return best;
    }

    private (float MoveX, float MoveY) ComputeCombatMove(RoguelikeRun run)
    {
        PlayerState player = run.Player;
        float vx = 0f;
        float vy = 0f;
        bool anyEnemy = false;
        foreach (EnemyState enemy in run.Enemies)
        {
            if (enemy.IsDead)
            {
                continue;
            }

            float dx = player.X - enemy.X;
            float dy = player.Y - enemy.Y;
            float dist = MathF.Sqrt(dx * dx + dy * dy);
            if (dist <= MinDistance)
            {
                continue;
            }

            float weight = 1f / MathF.Max(dist, 1f);
            vx += dx / dist * weight;
            vy += dy / dist * weight;
            anyEnemy = true;
        }

        if (!anyEnemy)
        {
            // Waiting for the next spawn: drift back to the room center.
            float cx = _mapWidth * 0.5f - player.X;
            float cy = _mapHeight * 0.5f - player.Y;
            float cd = MathF.Sqrt(cx * cx + cy * cy);
            return cd > 8f ? (cx / cd, cy / cd) : (0f, 0f);
        }

        // Soft wall avoidance so the kite slides along the border instead of pinning into a corner.
        if (player.X < WallMargin)
        {
            vx += (WallMargin - player.X) / WallMargin;
        }
        else if (player.X > _mapWidth - WallMargin)
        {
            vx -= (player.X - (_mapWidth - WallMargin)) / WallMargin;
        }

        if (player.Y < WallMargin)
        {
            vy += (WallMargin - player.Y) / WallMargin;
        }
        else if (player.Y > _mapHeight - WallMargin)
        {
            vy -= (player.Y - (_mapHeight - WallMargin)) / WallMargin;
        }

        float length = MathF.Sqrt(vx * vx + vy * vy);
        return length > MinDistance ? (vx / length, vy / length) : (0f, 0f);
    }

    // ---------- state sync / events ----------

    private void ResetPresentationState()
    {
        _roomsCleared = 0;
        _levelUps = 0;
        _skillsPicked = 0;
        _buffsPicked = 0;
        _merchantBuys = 0;
        _bossEntered = 0;
        _bossPhaseChanges = 0;
        _bossKills = 0;
        _logWritten = false;
        _autoplayMerchantDone = false;
        _buffPointUnpicked = 0;
    }

    private void SyncRoomState()
    {
        RoguelikeRun run = RequireRun();
        string key = run.ChapterIndex.ToString(CultureInfo.InvariantCulture)
            + ":" + run.RoomIndex.ToString(CultureInfo.InvariantCulture);
        if (!string.Equals(key, _roomKey, StringComparison.Ordinal))
        {
            _roomKey = key;
            _autoplayMerchantDone = false;
            _buffPointIds.Clear();
            _buffPointX.Clear();
            _buffPointY.Clear();
            _buffPointPicked.Clear();
            foreach (RoguelikeBuffPointConfig point in run.CurrentRoom.BuffPoints)
            {
                _buffPointIds.Add(point.BuffId);
                _buffPointX.Add(point.X);
                _buffPointY.Add(point.Y);
                _buffPointPicked.Add(false);
            }

            _buffPointUnpicked = _buffPointPicked.Count;
        }

        ReconcileBuffPoints(run);
    }

    /// <summary>
    /// Core only exposes RemainingBuffPoints; when it drops, the nearest still-unpicked point to the
    /// player is the one that was just consumed (pickup requires distance &lt;= buffPickupRadius).
    /// </summary>
    private void ReconcileBuffPoints(RoguelikeRun run)
    {
        int remaining = run.RemainingBuffPoints;
        while (_buffPointUnpicked > remaining)
        {
            int best = NearestUnpickedBuffPoint(run.Player.X, run.Player.Y);
            if (best < 0)
            {
                break;
            }

            _buffPointPicked[best] = true;
            _buffPointUnpicked--;
        }
    }

    private void DrainEvents()
    {
        RoguelikeRun run = RequireRun();
        foreach (RoguelikeEvent ev in run.DrainEvents())
        {
            switch (ev)
            {
                case RoomEnteredEvent:
                    break;
                case RoomClearedEvent:
                    _roomsCleared++;
                    break;
                case LevelUpEvent:
                    _levelUps++;
                    break;
                case SkillChosenEvent:
                    _skillsPicked++;
                    break;
                case BuffPickedEvent picked when picked.Applied:
                    _buffsPicked++;
                    break;
                case WeaponBoughtEvent:
                case WeaponUpgradedEvent:
                    _merchantBuys++;
                    break;
                case BossEnteredEvent:
                    _bossEntered++;
                    break;
                case BossPhaseChangedEvent:
                    _bossPhaseChanges++;
                    break;
                case BossKilledEvent:
                    _bossKills++;
                    break;
            }
        }
    }

    // ---------- lookups / helpers ----------

    private RoguelikeWeaponConfig? FindWeapon(string weaponId)
    {
        if (_rogueConfig is null || string.IsNullOrEmpty(weaponId))
        {
            return null;
        }

        foreach (RoguelikeWeaponConfig weapon in _rogueConfig.Weapons)
        {
            if (string.Equals(weapon.Id, weaponId, StringComparison.Ordinal))
            {
                return weapon;
            }
        }

        return null;
    }

    private RoguelikeSkillConfig? FindSkill(string skillId)
    {
        if (_rogueConfig is null || string.IsNullOrEmpty(skillId))
        {
            return null;
        }

        foreach (RoguelikeSkillConfig skill in _rogueConfig.Skills)
        {
            if (string.Equals(skill.Id, skillId, StringComparison.Ordinal))
            {
                return skill;
            }
        }

        return null;
    }

    private RoguelikeBuffConfig? FindBuff(string buffId)
    {
        if (_rogueConfig is null || string.IsNullOrEmpty(buffId))
        {
            return null;
        }

        foreach (RoguelikeBuffConfig buff in _rogueConfig.Buffs)
        {
            if (string.Equals(buff.Id, buffId, StringComparison.Ordinal))
            {
                return buff;
            }
        }

        return null;
    }

    private string ChoiceIdAt(int index)
    {
        PendingSkillChoice? choice = RequireRun().CurrentChoice;
        if (choice is null || index < 0 || index >= choice.SkillIds.Count)
        {
            return string.Empty;
        }

        return choice.SkillIds[index];
    }

    private int CountOwnedSkills()
    {
        int count = 0;
        if (_rogueConfig is null)
        {
            return 0;
        }

        foreach (RoguelikeSkillConfig skill in _rogueConfig.Skills)
        {
            if (RequireRun().GetSkillStacks(skill.Id) > 0)
            {
                count++;
            }
        }

        return count;
    }

    private RoguelikeSkillConfig? OwnedSkillAt(int displayIndex)
    {
        if (_rogueConfig is null || displayIndex < 0)
        {
            return null;
        }

        int seen = 0;
        foreach (RoguelikeSkillConfig skill in _rogueConfig.Skills)
        {
            if (RequireRun().GetSkillStacks(skill.Id) > 0)
            {
                if (seen == displayIndex)
                {
                    return skill;
                }

                seen++;
            }
        }

        return null;
    }

    private int CountOwnedBuffs()
    {
        int count = 0;
        if (_rogueConfig is null)
        {
            return 0;
        }

        foreach (RoguelikeBuffConfig buff in _rogueConfig.Buffs)
        {
            if (RequireRun().GetBuffStacks(buff.Id) > 0)
            {
                count++;
            }
        }

        return count;
    }

    private RoguelikeBuffConfig? OwnedBuffAt(int displayIndex)
    {
        if (_rogueConfig is null || displayIndex < 0)
        {
            return null;
        }

        int seen = 0;
        foreach (RoguelikeBuffConfig buff in _rogueConfig.Buffs)
        {
            if (RequireRun().GetBuffStacks(buff.Id) > 0)
            {
                if (seen == displayIndex)
                {
                    return buff;
                }

                seen++;
            }
        }

        return null;
    }

    private string SkillIconPath(string skillId)
    {
        RoguelikeSkillConfig? skill = FindSkill(skillId);
        return skill is null ? string.Empty : "res://Art/Sprites/skill_" + CamelToSnake(skill.Effect) + ".png";
    }

    private string BuffIconPath(string buffId)
    {
        RoguelikeBuffConfig? buff = FindBuff(buffId);
        return buff is null ? string.Empty : "res://Art/Sprites/buff_" + CamelToSnake(buff.Effect) + ".png";
    }

    private static string WeaponIconPath(string weaponId)
    {
        if (string.IsNullOrEmpty(weaponId))
        {
            return string.Empty;
        }

        string shortId = weaponId.StartsWith("weapon.", StringComparison.Ordinal) ? weaponId.Substring(7) : weaponId;
        return "res://Art/Sprites/weapon_" + shortId + ".png";
    }

    private static string CamelToSnake(string text)
    {
        var sb = new StringBuilder(text.Length + 4);
        for (int i = 0; i < text.Length; i++)
        {
            char c = text[i];
            if (char.IsUpper(c))
            {
                if (i > 0)
                {
                    sb.Append('_');
                }

                sb.Append(char.ToLowerInvariant(c));
            }
            else
            {
                sb.Append(c);
            }
        }

        return sb.ToString();
    }

    private RoguelikeRun RequireRun() =>
        _run ?? throw new InvalidOperationException("CombatBridge.InitWithSeed must be called before use");
}
