using System.Reflection;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Core.Combat;
using Core.Config;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>
/// IT-007 grid pathfinding tests (docs/design/roguelike-core.md §4.11.5 / §6.5 / §8.1 AC-IT7-1~7,
/// contract AC-1.1~1.7): obstacle routing across all 11 rooms, unified rules for regular enemies / bosses /
/// summons with telegraph &amp; dash unchanged, legal cells &amp; waypoints with lazy 48 tier, recompute &amp;
/// discard on player cell change / EnterRoom / restart, unreachable fallback (c1_elite isolated spawn
/// (64,192) + blocked-cell remap), determinism &amp; StateHash without nav fields, and regular regression.
/// </summary>
public class NavTests
{
    private static CombatConfig DefaultCombat() => TestConfig.LoadDefault();

    // ---------- helpers ----------

    private static void SetProperty(object target, string name, object value)
    {
        var prop = target.GetType().GetProperty(name, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!;
        prop.SetValue(target, value);
    }

    private static void PlacePlayer(RoguelikeRun run, float x, float y)
    {
        SetProperty(run.Player, "X", x);
        SetProperty(run.Player, "Y", y);
    }

    private static void PlaceEnemy(EnemyState enemy, float x, float y)
    {
        SetProperty(enemy, "X", x);
        SetProperty(enemy, "Y", y);
    }

    private static NavGrid ReadNav(RoguelikeRun run) =>
        (NavGrid)typeof(RoguelikeRun).GetField("_nav", BindingFlags.Instance | BindingFlags.NonPublic)!.GetValue(run)!;

    private static double Distance(float ax, float ay, float bx, float by)
    {
        double dx = ax - bx;
        double dy = ay - by;
        return Math.Sqrt(dx * dx + dy * dy);
    }

    /// <summary>Single-room battle variant for tests; does not touch the room's buffPoints / layout inputs.</summary>
    private static RoguelikeConfig BattleVariant(
        string name,
        string roomId,
        Action<JsonObject>? mutate = null,
        int enemySpeedPercent = 300)
    {
        return TestConfig.LoadRoguelikeVariant(name, root =>
        {
            RogueTestKit.SingleRoom(root, roomId);
            var room = TestConfig.RoguelikeNode(root, "rooms", roomId);
            room["type"] = "battle";
            room["enemyPool"] = new JsonArray("enemy.a");
            room["enemyCount"] = 1;
            room["spawnIntervalMs"] = 20;
            room["enemyHpPercent"] = 1000;
            room["enemyDamagePercent"] = 50;
            room["enemySpeedPercent"] = enemySpeedPercent;
            root["run"]!["levelUpBaseXp"] = 9999;
            root["run"]!["levelUpXpStep"] = 0;
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
            mutate?.Invoke(root);
        });
    }

    private static JsonObject SummonAttack(int telegraphMs, string enemyId, int count) => new()
    {
        ["type"] = "summon",
        ["telegraphMs"] = telegraphMs,
        ["summonEnemyId"] = enemyId,
        ["summonCount"] = count,
    };

    private static JsonObject FanAttack(int telegraphMs, int count, int spreadDeg, int bulletSpeed, int bulletDamage) => new()
    {
        ["type"] = "fan",
        ["telegraphMs"] = telegraphMs,
        ["count"] = count,
        ["spreadDeg"] = spreadDeg,
        ["bulletSpeed"] = bulletSpeed,
        ["bulletDamage"] = bulletDamage,
    };

    private static JsonObject DashAttack(int telegraphMs, int dashSpeed, int dashDurationMs) => new()
    {
        ["type"] = "dash",
        ["telegraphMs"] = telegraphMs,
        ["dashSpeed"] = dashSpeed,
        ["dashDurationMs"] = dashDurationMs,
    };

    private static bool StraightLineBlocked(RoomLayout layout, float ax, float ay, float bx, float by, float radius)
    {
        const int samples = 256;
        for (int i = 1; i < samples; i++)
        {
            float t = i / (float)samples;
            float x = ax + ((bx - ax) * t);
            float y = ay + ((by - ay) * t);
            if (layout.CircleBlocked(x, y, radius))
            {
                return true;
            }
        }

        return false;
    }

    /// <summary>Reachable preset spawn point farthest (grid distance) from the player; street prefers a blocked straight line.</summary>
    private static int FarthestReachableSpawn(NavGrid nav, RoomLayout layout, bool preferBlocked)
    {
        int best = -1;
        int bestDistance = -1;
        for (int i = 0; i < layout.SpawnPoints.Count; i++)
        {
            var point = layout.SpawnPoints[i];
            int cell = nav.NearestWalkableCell(point.X, point.Y, NavGrid.NavRegularRadius);
            if (cell < 0)
            {
                continue;
            }

            int distance = nav.DistanceRegular(cell);
            if (distance < 0)
            {
                continue;
            }

            if (preferBlocked &&
                !StraightLineBlocked(layout, point.X, point.Y, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, NavGrid.NavRegularRadius))
            {
                continue;
            }

            if (distance > bestDistance)
            {
                bestDistance = distance;
                best = i;
            }
        }

        return best;
    }

    private static void AssertCellCenterTarget(RoomLayout layout, float tx, float ty, float radius)
    {
        float colF = (tx - 48f) / NavGrid.NavCellSize;
        float rowF = (ty - 48f) / NavGrid.NavCellSize;
        int col = (int)MathF.Round(colF);
        int row = (int)MathF.Round(rowF);
        Assert.InRange(col, 0, NavGrid.NavCols - 1);
        Assert.InRange(row, 0, NavGrid.NavRows - 1);
        Check.Close(colF, col, 1e-4, "waypoint is a cell centre x");
        Check.Close(rowF, row, 1e-4, "waypoint is a cell centre y");
        Assert.True(tx >= 32f && tx <= 928f && ty >= 32f && ty <= 512f, $"waypoint stays in the inner region ({tx}, {ty})");
        Assert.False(layout.CircleBlocked(tx, ty, radius), $"waypoint must be walkable for radius {radius} ({tx}, {ty})");
    }

    /// <summary>Simulates one regular-tier chase on the grid with speed 1.2 px/tick; returns ticks used.</summary>
    private static int SimulateChase(
        NavGrid nav,
        RoomLayout layout,
        float startX,
        float startY,
        float speedPxPerTick,
        int maxTicks,
        out double minDistance)
    {
        const float radius = NavGrid.NavRegularRadius;
        float px = RoomLayout.PlayerEntryX;
        float py = RoomLayout.PlayerEntryY;
        float ex = startX;
        float ey = startY;
        minDistance = Distance(ex, ey, px, py);
        int ticks = 0;
        for (; ticks < maxTicks && minDistance > 24.0; ticks++)
        {
            bool navigated = nav.ResolveTarget(ex, ey, radius, px, py, out float tx, out float ty);
            Assert.True(navigated, $"chase must stay navigable or fall back deterministically (min {minDistance})");
            if (tx != px || ty != py)
            {
                AssertCellCenterTarget(layout, tx, ty, radius);
            }

            if (MathF.Abs(tx - ex) <= 1e-4f && MathF.Abs(ty - ey) <= 1e-4f)
            {
                break;
            }

            nav.StepChase(ref ex, ref ey, tx, ty, px, py, radius, speedPxPerTick);
            Assert.True(float.IsFinite(ex) && float.IsFinite(ey), "enemy position must be finite");
            Assert.InRange(ex, 32f + radius - 1e-2f, 928f - radius + 1e-2f);
            Assert.InRange(ey, 32f + radius - 1e-2f, 512f - radius + 1e-2f);
            Assert.False(layout.CircleBlocked(ex, ey, radius - 0.01f), $"enemy must never enter obstacles ({ex}, {ey})");
            minDistance = Math.Min(minDistance, Distance(ex, ey, px, py));
        }

        if (minDistance > 24.0)
        {
            throw new Xunit.Sdk.XunitException($"stuck at ({ex}, {ey}) after {ticks} ticks, min {minDistance}");
        }

        return ticks;
    }

    private static void AssertRealRunReachesContact(string name, string roomId, int seed, int maxTicks = 2000)
    {
        var run = new RoguelikeRun(BattleVariant(name, roomId), DefaultCombat(), seed);
        var layout = run.Layout;
        double minDistance = double.MaxValue;
        for (int i = 0; i < maxTicks && minDistance > 24.0; i++)
        {
            run.Step(0f, 0f);
            foreach (var enemy in run.Enemies)
            {
                Assert.True(float.IsFinite(enemy.X) && float.IsFinite(enemy.Y), $"{roomId}: enemy finite ({enemy.X}, {enemy.Y})");
                Assert.InRange(enemy.X, 32f + 24f - 1e-2f, 928f - 24f + 1e-2f);
                Assert.InRange(enemy.Y, 32f + 24f - 1e-2f, 512f - 24f + 1e-2f);
                Assert.False(layout.CircleBlocked(enemy.X, enemy.Y, 24f - 0.01f), $"{roomId}: enemy inside obstacle ({enemy.X}, {enemy.Y})");
                minDistance = Math.Min(minDistance, Distance(enemy.X, enemy.Y, run.Player.X, run.Player.Y));
            }

            if (run.CurrentChoice is not null)
            {
                RogueTestKit.PickOfferedSkill(run);
            }
        }

        Assert.True(run.Enemies.Count > 0, $"{roomId}: enemy spawned");
        Assert.True(minDistance <= 24.0 + 1e-3, $"{roomId}: enemy reached contact distance (min {minDistance}; enemies {run.Enemies.Count}, last ({run.Enemies.LastOrDefault()?.X}, {run.Enemies.LastOrDefault()?.Y}), player ({run.Player.X}, {run.Player.Y}))");
    }

    // ---------- AC-1.1 / AC-IT7-1: route around buildings / cars / traffic lights / wall bands ----------

    [Fact]
    public void Nav_RoutesAroundObstacles_AllRooms_ReachesContact()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();
        int streetRooms = 0;
        int subwayRooms = 0;
        for (int chapterIndex = 0; chapterIndex < cfg.Chapters.Count; chapterIndex++)
        {
            var chapter = cfg.Chapters[chapterIndex];
            string theme = chapterIndex == 0 ? RoomLayout.ThemeStreet : RoomLayout.ThemeSubway;
            foreach (string roomId in chapter.RoomIds)
            {
                var room = cfg.Rooms.Single(r => r.Id == roomId);
                var layout = RoomLayout.Create(room, theme, cfg.Merchant.X, cfg.Merchant.Y);
                var nav = new NavGrid(room.Id, layout);
                nav.UpdatePlayer(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, false);
                Assert.True(nav.HasRegularField, $"{roomId}: regular field built");

                bool street = theme == RoomLayout.ThemeStreet;
                int index = FarthestReachableSpawn(nav, layout, preferBlocked: street);
                Assert.True(index >= 0, $"{roomId}: no reachable spawn point {(street ? "behind an obstacle" : "")}");
                var start = layout.SpawnPoints[index];
                if (street)
                {
                    streetRooms++;
                    Assert.True(
                        StraightLineBlocked(layout, start.X, start.Y, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, 24f),
                        $"{roomId}: straight line from {start} to the player is blocked by obstacles");
                }
                else
                {
                    subwayRooms++;
                }

                int ticks = SimulateChase(nav, layout, start.X, start.Y, 1.2f, 3000, out double minDistance);
                Assert.True(minDistance <= 24.0 + 1e-3, $"{roomId}: enemy reached contact distance (min {minDistance}, {ticks} ticks)");
            }
        }

        Assert.Equal(5, streetRooms);  // chapter.1: r1 / r2 / shop / elite / boss
        Assert.Equal(6, subwayRooms);  // chapter.2: r1 / r2 / shop / r3 / elite / boss

        // Real RoguelikeRun integration across the street rooms (chapter 1; includes obstacle-dense rooms).
        AssertRealRunReachesContact("nav_real_r1", "room.c1_r1", 8001);
        AssertRealRunReachesContact("nav_real_r2", "room.c1_r2", 8002);
        AssertRealRunReachesContact("nav_real_shop", "room.c1_shop", 8003);
        AssertRealRunReachesContact("nav_real_elite", "room.c1_elite", 8004);
    }

    // ---------- AC-1.2 / AC-IT7-2: unified rules for regular / boss / summons; telegraph & dash unchanged ----------

    [Fact]
    public void Nav_UnifiedRules_RegularBossSummon_TelegraphAndDashUnchanged()
    {
        // Boss Interval chase around obstacles using the 48 px tier.
        var bossCfg = RogueTestKit.BossRoomVariant("nav_boss_chase", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["enemyDamagePercent"] = 50;
        });
        var bossCombat = TestConfig.LoadVariant("nav_boss_chase_combat", root =>
        {
            root["player"]!["maxHp"] = 9999;
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["speed"] = 200;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 10000; // stays in Interval the whole chase (schema max 10000)
            var fan = FanAttack(100, 1, 0, 10, 0);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)fan.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)fan.DeepClone()));
        });
        var bossRun = new RoguelikeRun(bossCfg, bossCombat, 8101);
        bossRun.Step(0f, 0f); // tick 1: boss spawns at (480, 135)
        var boss = bossRun.Enemies.Single();
        Assert.True(boss.IsBoss);
        PlacePlayer(bossRun, 300f, 430f); // straight line crosses car (360, 248, 64, 32)
        var bossLayout = bossRun.Layout;
        Assert.True(StraightLineBlocked(bossLayout, boss.X, boss.Y, 300f, 430f, 48f), "boss straight path is blocked by obstacles");
        double bossMin = double.MaxValue;
        for (int i = 0; i < 1500 && bossMin > 24.0; i++)
        {
            bossRun.Step(0f, 0f);
            Assert.Equal(BossAttackState.Interval, boss.BossState);
            Assert.True(float.IsFinite(boss.X) && float.IsFinite(boss.Y), "boss position finite");
            Assert.False(bossLayout.CircleBlocked(boss.X, boss.Y, 48f - 0.05f), $"boss never enters obstacles ({boss.X}, {boss.Y})");
            bossMin = Math.Min(bossMin, Distance(boss.X, boss.Y, bossRun.Player.X, bossRun.Player.Y));
        }

        Assert.True(bossMin <= 24.0 + 1e-3, $"boss Interval chase reached contact distance (min {bossMin})");
        Assert.True(ReadNav(bossRun).HasBossField, "48 tier field computed while the boss chases");

        // Telegraph: the boss stands still (RG-22 unchanged).
        var tgCfg = RogueTestKit.BossRoomVariant("nav_boss_telegraph", "room.c1_boss", root => RogueTestKit.SetPistol(root, damage: 1, knockback: 0));
        var tgCombat = TestConfig.LoadVariant("nav_boss_telegraph_combat", root =>
        {
            root["player"]!["maxHp"] = 9999;
            var bossCfgNode = TestConfig.EnemyNode(root, "enemy.boss_c1");
            bossCfgNode["maxHp"] = 9999;
            bossCfgNode["speed"] = 200;
            bossCfgNode["contactDamage"] = 0;
            bossCfgNode["boss"]!["attackIntervalMs"] = 100;
            var fan = FanAttack(200, 1, 0, 10, 0);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)fan.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)fan.DeepClone()));
        });
        var tgRun = new RoguelikeRun(tgCfg, tgCombat, 8102);
        tgRun.Step(0f, 0f);
        var tgBoss = tgRun.Enemies.Single();
        RogueTestKit.StepUntil(tgRun, () => tgBoss.BossState == BossAttackState.Telegraph, 60, "telegraph starts");
        float tgX = tgBoss.X;
        float tgY = tgBoss.Y;
        for (int i = 0; i < 5; i++)
        {
            tgRun.Step(0f, 0f);
        }

        Assert.Equal(BossAttackState.Telegraph, tgBoss.BossState); // 200 ms = 10 ticks; 5 ticks still inside
        Check.Close(tgX, tgBoss.X, 1e-4, "boss stands still during telegraph (x)");
        Check.Close(tgY, tgBoss.Y, 1e-4, "boss stands still during telegraph (y)");

        // Dash: moves along the locked direction and stops at the first obstacle (unchanged).
        var dashCfg = RogueTestKit.BossRoomVariant("nav_boss_dash", "room.c1_boss", root => RogueTestKit.SetPistol(root, damage: 1, knockback: 0));
        var dashCombat = TestConfig.LoadVariant("nav_boss_dash_combat", root =>
        {
            root["player"]!["maxHp"] = 9999;
            var dashBossCfg = TestConfig.EnemyNode(root, "enemy.boss_c1");
            dashBossCfg["maxHp"] = 9999;
            dashBossCfg["speed"] = 1;
            dashBossCfg["contactDamage"] = 0;
            dashBossCfg["boss"]!["attackIntervalMs"] = 100;
            var dash = DashAttack(100, 320, 5000);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)dash.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)dash.DeepClone()));
        });
        var dashRun = new RoguelikeRun(dashCfg, dashCombat, 8103);
        dashRun.Step(0f, 0f);
        var dashBoss = dashRun.Enemies.Single();
        PlacePlayer(dashRun, 420f, 135f);
        RogueTestKit.StepUntil(dashRun, () => dashBoss.BossState == BossAttackState.Telegraph, 60, "dash telegraph");
        float lockX = dashBoss.BossLockDirX;
        float lockY = dashBoss.BossLockDirY;
        Check.Close(-1.0, lockX, 1e-3, "dash locks straight left x");
        Check.Close(0.0, lockY, 1e-3, "dash locks straight left y");
        RogueTestKit.StepUntil(dashRun, () => dashBoss.BossState == BossAttackState.Dash, 20, "dash starts");
        float dashX = dashBoss.X;
        float dashY = dashBoss.Y;
        dashRun.Step(0f, 0f);
        Assert.Equal(BossAttackState.Dash, dashBoss.BossState);
        Check.Close(dashX + (lockX * 320f * 0.02f), dashBoss.X, 0.05, "dash moves along the locked direction");
        Check.Close(dashY, dashBoss.Y, 0.05, "dash keeps its y");
        RogueTestKit.StepUntil(dashRun, () => dashBoss.BossState != BossAttackState.Dash, 80, "dash stops at the building");
        Assert.Equal(BossAttackState.Interval, dashBoss.BossState);
        Assert.False(dashRun.Layout.CircleBlocked(dashBoss.X, dashBoss.Y, 48f - 0.05f), "dash stops outside the building");

        // Summoned adds use the same grid pathfinding as regular enemies.
        var sumCfg = RogueTestKit.BossRoomVariant("nav_boss_summon", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["enemyDamagePercent"] = 50;
        });
        var sumCombat = TestConfig.LoadVariant("nav_boss_summon_combat", root =>
        {
            root["player"]!["maxHp"] = 9999;
            var sumBossCfg = TestConfig.EnemyNode(root, "enemy.boss_c1");
            sumBossCfg["maxHp"] = 9999;
            sumBossCfg["speed"] = 35;
            sumBossCfg["contactDamage"] = 0;
            sumBossCfg["boss"]!["attackIntervalMs"] = 100;
            var summon = SummonAttack(100, "enemy.b", 2);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)summon.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)summon.DeepClone()));
            TestConfig.EnemyNode(root, "enemy.b")["maxHp"] = 9999;
        });
        var sumRun = new RoguelikeRun(sumCfg, sumCombat, 8104);
        sumRun.Step(0f, 0f);
        PlacePlayer(sumRun, 300f, 430f);
        var sumLayout = sumRun.Layout;
        bool sawSummons = false;
        double summonMin = double.MaxValue;
        for (int i = 0; i < 1600 && summonMin > 24.0; i++)
        {
            sumRun.Step(0f, 0f);
            foreach (var enemy in sumRun.Enemies)
            {
                if (enemy.IsBoss)
                {
                    continue;
                }

                sawSummons = true;
                Assert.True(float.IsFinite(enemy.X) && float.IsFinite(enemy.Y), "summon position finite");
                Assert.InRange(enemy.X, 32f + 24f - 1e-2f, 928f - 24f + 1e-2f);
                Assert.InRange(enemy.Y, 32f + 24f - 1e-2f, 512f - 24f + 1e-2f);
                Assert.False(sumLayout.CircleBlocked(enemy.X, enemy.Y, 24f - 0.01f), "summon never enters obstacles");
                summonMin = Math.Min(summonMin, Distance(enemy.X, enemy.Y, sumRun.Player.X, sumRun.Player.Y));
            }
        }

        Assert.True(sawSummons, "boss released summon adds");
        Assert.True(summonMin <= 24.0 + 1e-3, $"summoned add reached contact distance via grid pathfinding (min {summonMin})");
    }

    // ---------- AC-1.3 / AC-IT7-3: legal cells & waypoints, lazy 48 tier ----------

    [Fact]
    public void Nav_FieldsAndWaypoints_Legal_AndBossFieldLazy()
    {
        Assert.Equal(32, NavGrid.NavCellSize);
        Assert.Equal(28, NavGrid.NavCols);
        Assert.Equal(15, NavGrid.NavRows);
        Assert.Equal(420, NavGrid.NavCellCount);
        Assert.Equal(24f, NavGrid.NavRegularRadius);
        Assert.Equal(48f, NavGrid.NavBossRadius);
        for (int col = 0; col < NavGrid.NavCols; col++)
        {
            for (int row = 0; row < NavGrid.NavRows; row++)
            {
                int cell = NavGrid.CellIndex(col, row);
                Check.Close(48.0 + (32.0 * col), NavGrid.CellCenterX(cell), 1e-4, "cell centre x = 48 + 32 c");
                Check.Close(48.0 + (32.0 * row), NavGrid.CellCenterY(cell), 1e-4, "cell centre y = 48 + 32 r");
            }
        }

        var cfg = TestConfig.LoadRoguelikeDefault();
        for (int chapterIndex = 0; chapterIndex < cfg.Chapters.Count; chapterIndex++)
        {
            var chapter = cfg.Chapters[chapterIndex];
            string theme = chapterIndex == 0 ? RoomLayout.ThemeStreet : RoomLayout.ThemeSubway;
            foreach (string roomId in chapter.RoomIds)
            {
                var room = cfg.Rooms.Single(r => r.Id == roomId);
                var layout = RoomLayout.Create(room, theme, cfg.Merchant.X, cfg.Merchant.Y);

                var regularNav = new NavGrid(room.Id, layout);
                regularNav.UpdatePlayer(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, needBossField: false);
                Assert.True(regularNav.HasRegularField, $"{roomId}: regular field built");
                Assert.False(regularNav.HasBossField, $"{roomId}: 48 tier is lazy and not built without a boss");
                Assert.True(regularNav.PlayerCellRegular >= 0);
                Assert.Equal(0, regularNav.DistanceRegular(regularNav.PlayerCellRegular));

                for (int cell = 0; cell < NavGrid.NavCellCount; cell++)
                {
                    float cx = NavGrid.CellCenterX(cell);
                    float cy = NavGrid.CellCenterY(cell);
                    Assert.InRange(cx, 32f, 928f);
                    Assert.InRange(cy, 32f, 512f);
                    bool expectedWalkable = !layout.CircleBlocked(cx, cy, NavGrid.NavRegularRadius);
                    Assert.Equal(expectedWalkable, regularNav.IsWalkableRegular(cell));
                    int distance = regularNav.DistanceRegular(cell);
                    if (distance >= 0)
                    {
                        Assert.True(regularNav.IsWalkableRegular(cell), $"{roomId}: reachable cell {cell} must be walkable");
                        Assert.False(layout.CircleBlocked(cx, cy, NavGrid.NavRegularRadius), $"{roomId}: reachable cell centre blocked ({cx}, {cy})");
                        if (distance >= 1 && Distance(cx, cy, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY) > NavGrid.NavCellSize)
                        {
                            bool ok = regularNav.ResolveTarget(cx, cy, NavGrid.NavRegularRadius, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, out float tx, out float ty);
                            Assert.True(ok, $"{roomId}: cell {cell} waypoint resolved");
                            AssertCellCenterTarget(layout, tx, ty, NavGrid.NavRegularRadius);
                            int targetCell = NavGrid.CellIndex((int)MathF.Round((tx - 48f) / 32f), (int)MathF.Round((ty - 48f) / 32f));
                            Assert.Equal(distance - 1, regularNav.DistanceRegular(targetCell));
                            int manhattan = Math.Abs(NavGrid.CellCol(targetCell) - NavGrid.CellCol(cell)) + Math.Abs(NavGrid.CellRow(targetCell) - NavGrid.CellRow(cell));
                            Assert.Equal(1, manhattan);
                        }
                    }
                }

                // 48 tier: lazily built only when requested (a boss is chasing) and its cells stay legal.
                var bossNav = new NavGrid(room.Id, layout);
                Assert.False(bossNav.HasBossField);
                bossNav.UpdatePlayer(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, needBossField: true);
                Assert.True(bossNav.HasBossField, $"{roomId}: 48 tier built lazily when a boss is chasing");
                Assert.True(bossNav.PlayerCellBoss >= 0);
                Assert.Equal(0, bossNav.DistanceBoss(bossNav.PlayerCellBoss));
                for (int cell = 0; cell < NavGrid.NavCellCount; cell++)
                {
                    float cx = NavGrid.CellCenterX(cell);
                    float cy = NavGrid.CellCenterY(cell);
                    Assert.InRange(cx, 32f, 928f);
                    Assert.InRange(cy, 32f, 512f);
                    bool expectedWalkable = !layout.CircleBlocked(cx, cy, NavGrid.NavBossRadius);
                    Assert.Equal(expectedWalkable, bossNav.IsWalkableBoss(cell));
                    if (bossNav.DistanceBoss(cell) >= 0)
                    {
                        Assert.True(bossNav.IsWalkableBoss(cell), $"{roomId}: reachable boss cell {cell} must be walkable");
                        Assert.False(layout.CircleBlocked(cx, cy, NavGrid.NavBossRadius), $"{roomId}: boss cell centre blocked ({cx}, {cy})");
                    }
                }
            }
        }

        // Run integration: regular rooms never build the 48 field; boss rooms do once the boss chases.
        var regularRun = new RoguelikeRun(BattleVariant("nav_lazy_regular", "room.c1_r1"), DefaultCombat(), 8111);
        regularRun.Step(0f, 0f);
        regularRun.Step(0f, 0f);
        Assert.False(ReadNav(regularRun).HasBossField, "regular room never builds the 48 tier");

        var bossCfg = RogueTestKit.BossRoomVariant("nav_lazy_boss", "room.c1_boss", root => RogueTestKit.SetPistol(root, damage: 1, knockback: 0));
        var bossCombat = TestConfig.LoadVariant("nav_lazy_boss_combat", root =>
        {
            var bossCfgNode = TestConfig.EnemyNode(root, "enemy.boss_c1");
            bossCfgNode["maxHp"] = 9999;
            bossCfgNode["speed"] = 35;
            bossCfgNode["contactDamage"] = 0;
            bossCfgNode["boss"]!["attackIntervalMs"] = 10000;
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray(FanAttack(100, 1, 0, 10, 0)));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray(FanAttack(100, 1, 0, 10, 0)));
        });
        var bossRun = new RoguelikeRun(bossCfg, bossCombat, 8112);
        bossRun.Step(0f, 0f); // spawns the boss at the end of tick 1; MoveEnemies ran before the spawn
        Assert.False(ReadNav(bossRun).HasBossField);
        bossRun.Step(0f, 0f); // tick 2: boss chases in Interval -> 48 tier computed
        Assert.True(ReadNav(bossRun).HasBossField, "boss room builds the 48 tier only once a boss is chasing");
    }

    // ---------- AC-1.4 / AC-IT7-4: recompute on player cell change / EnterRoom / restart, discard old field ----------

    [Fact]
    public void Nav_Recompute_OnPlayerCellChange_RoomEnter_Restart_DiscardOld()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();
        var c1r1 = cfg.Rooms.Single(r => r.Id == "room.c1_r1");
        var layout = RoomLayout.Create(c1r1, RoomLayout.ThemeStreet, cfg.Merchant.X, cfg.Merchant.Y);
        var nav = new NavGrid(c1r1.Id, layout);
        nav.UpdatePlayer(480f, 270f, false);
        int firstCell = nav.PlayerCellRegular;
        Assert.True(firstCell >= 0);
        Assert.Equal(0, nav.DistanceRegular(firstCell));
        int probeCell = nav.NearestWalkableCell(704f, 384f, 24f);
        int beforeProbe = nav.DistanceRegular(probeCell);
        Assert.True(beforeProbe > 0);

        // Same cell (tiny move inside the cell): no recompute, field unchanged.
        nav.UpdatePlayer(481f, 271f, false);
        Assert.Equal(firstCell, nav.PlayerCellRegular);
        Assert.Equal(beforeProbe, nav.DistanceRegular(probeCell));

        // Player crosses into another cell: field rebuilt from the new player cell, no residue of the old one.
        nav.UpdatePlayer(304f, 432f, false);
        int secondCell = nav.PlayerCellRegular;
        Assert.NotEqual(firstCell, secondCell);
        Assert.Equal(0, nav.DistanceRegular(secondCell));
        Assert.True(nav.DistanceRegular(firstCell) > 0, "old player cell no longer roots the field");
        Assert.NotEqual(beforeProbe, nav.DistanceRegular(probeCell));

        // EnterRoom: old grid is replaced by a fresh one for the new room (player cell reset to the entry cell).
        var shopRun = new RoguelikeRun(RogueTestKit.ShopVariant("nav_recompute_enter"), DefaultCombat(), 8201);
        RunStep(shopRun, 1);
        var oldNav = ReadNav(shopRun);
        int oldCell = oldNav.PlayerCellRegular;
        Assert.Equal(oldNav.NearestWalkableCell(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, 24f), oldCell);
        RogueTestKit.WalkOutOfRoom(shopRun, "nav enter boss room");
        Assert.Equal("room.c1_boss", shopRun.CurrentRoomId);
        var newNav = ReadNav(shopRun);
        Assert.NotSame(oldNav, newNav);
        Assert.Equal("room.c1_boss", newNav.RoomId);
        Assert.False(newNav.HasRegularField, "new room discards the old field");
        Assert.Equal("room.c1_shop", oldNav.RoomId); // old grid still belongs to the previous room
        RunStep(shopRun, 1);
        Assert.True(newNav.HasRegularField);
        Assert.Equal(newNav.NearestWalkableCell(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, 24f), newNav.PlayerCellRegular);
        Assert.Equal(0, newNav.DistanceRegular(newNav.PlayerCellRegular));

        // Restart: discards the previous grid and starts fresh on the first room.
        var deathCfg = BattleVariant("nav_recompute_restart", "room.c1_r1", root =>
        {
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1")["enemyDamagePercent"] = 100;
        });
        var deathCombat = TestConfig.LoadVariant("nav_recompute_restart_combat", root => root["player"]!["maxHp"] = 3);
        var deathRun = new RoguelikeRun(deathCfg, deathCombat, 8202);
        RogueTestKit.StepUntil(deathRun, () => deathRun.IsFinished, 3000, "player dies on contact");
        Assert.Equal(RunOutcome.Lost, deathRun.Outcome);
        var beforeRestart = ReadNav(deathRun);
        Assert.True(deathRun.Restart());
        var afterRestart = ReadNav(deathRun);
        Assert.NotSame(beforeRestart, afterRestart);
        Assert.Equal("room.c1_r1", afterRestart.RoomId);
        Assert.False(afterRestart.HasRegularField);
        RunStep(deathRun, 1);
        Assert.True(afterRestart.HasRegularField);
        Assert.Equal(0, afterRestart.DistanceRegular(afterRestart.PlayerCellRegular));
    }

    private static void RunStep(RoguelikeRun run, int ticks)
    {
        for (int i = 0; i < ticks; i++)
        {
            run.Step(0f, 0f);
        }
    }

    // ---------- AC-1.5 / AC-IT7-5: unreachable fallback, isolated spawn, remap after push-out ----------

    [Fact]
    public void Nav_Unreachable_Fallback_IsolatedSpawn_AndBlockedCellRemap()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();
        var elite = cfg.Rooms.Single(r => r.Id == "room.c1_elite");
        var eliteLayout = RoomLayout.Create(elite, RoomLayout.ThemeStreet, cfg.Merchant.X, cfg.Merchant.Y);
        Assert.Contains(new RoomPoint(64, 192), eliteLayout.SpawnPoints);
        var eliteNav = new NavGrid(elite.Id, eliteLayout);
        eliteNav.UpdatePlayer(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, false);
        int isolatedCell = eliteNav.NearestWalkableCell(64f, 192f, NavGrid.NavRegularRadius);
        Assert.True(isolatedCell >= 0);
        Assert.Equal(-1, eliteNav.DistanceRegular(isolatedCell)); // isolated grid component: dist == -1
        Assert.False(
            eliteNav.ResolveTarget(64f, 192f, NavGrid.NavRegularRadius, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, out float fallbackX, out float fallbackY),
            "dist == -1 must report the straight-chase fallback");
        Check.Close(RoomLayout.PlayerEntryX, fallbackX, 1e-4, "fallback target is the player body x");
        Check.Close(RoomLayout.PlayerEntryY, fallbackY, 1e-4, "fallback target is the player body y");

        // Real run: enemy spawned at the isolated preset point (64, 192): deterministic, never tunnels, bounded.
        static (string Hash, float X, float Y) RunIsolated(int seed)
        {
            var run = new RoguelikeRun(BattleVariant("nav_isolated_" + seed, "room.c1_elite"), DefaultCombat(), seed);
            var runLayout = run.Layout;
            for (int i = 0; i < 3 && run.Enemies.Count == 0; i++)
            {
                run.Step(0f, 0f);
            }

            Assert.Single(run.Enemies);
            var enemy = run.Enemies[0];
            PlaceEnemy(enemy, 64f, 192f);
            for (int i = 0; i < 300; i++)
            {
                run.Step(0f, 0f);
                Assert.True(float.IsFinite(enemy.X) && float.IsFinite(enemy.Y), "isolated enemy position finite");
                Assert.InRange(enemy.X, 32f + 24f - 1e-2f, 928f - 24f + 1e-2f);
                Assert.InRange(enemy.Y, 32f + 24f - 1e-2f, 512f - 24f + 1e-2f);
                Assert.False(runLayout.CircleBlocked(enemy.X, enemy.Y, 24f - 0.01f), "isolated enemy never enters obstacles");
            }

            return (run.StateHash(), enemy.X, enemy.Y);
        }

        var first = RunIsolated(8301);
        var second = RunIsolated(8301);
        Assert.True(first.X != 64f || first.Y != 192f, "fallback enemy moves (no dead loop at the spawn point)");
        Assert.Equal(first.Hash, second.Hash);
        Assert.Equal(first.X, second.X, 3);
        Assert.Equal(first.Y, second.Y, 3);

        // Player cell mapping failure: fully blocked synthetic layout -> fallback straight chase to the player body.
        var synthetic = new RoomLayout(
            new[] { new Obstacle(0, 0, RoomLayout.MapWidth, RoomLayout.MapHeight, ObstacleKind.Wall, 0, 0) },
            Array.Empty<RoomPoint>());
        var blockedNav = new NavGrid("room.synthetic", synthetic);
        blockedNav.UpdatePlayer(480f, 270f, false);
        Assert.Equal(-1, blockedNav.PlayerCellRegular);
        Assert.False(blockedNav.HasRegularField);
        Assert.False(blockedNav.ResolveTarget(200f, 200f, NavGrid.NavRegularRadius, 480f, 270f, out float bx, out float by));
        Check.Close(480.0, bx, 1e-4, "unmapped player falls back to straight chase x");
        Check.Close(270.0, by, 1e-4, "unmapped player falls back to straight chase y");

        // Knockback / push-out landing in a non-walkable cell: remapped to the nearest walkable cell on the next step.
        var c1r1 = cfg.Rooms.Single(r => r.Id == "room.c1_r1");
        var layout = RoomLayout.Create(c1r1, RoomLayout.ThemeStreet, cfg.Merchant.X, cfg.Merchant.Y);
        var nav = new NavGrid(c1r1.Id, layout);
        nav.UpdatePlayer(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, false);
        Assert.True(layout.CircleBlocked(88f, 104f, 24f), "probe point is inside building 05 body");
        int remapped = nav.NearestWalkableCell(88f, 104f, NavGrid.NavRegularRadius);
        Assert.True(remapped >= 0);
        Assert.True(nav.IsWalkableRegular(remapped));
        Assert.True(nav.DistanceRegular(remapped) >= 0);
        bool remapOk = nav.ResolveTarget(88f, 104f, NavGrid.NavRegularRadius, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, out float rx, out float ry);
        Assert.True(remapOk, "blocked enemy cell remaps to the nearest walkable cell");
        AssertCellCenterTarget(layout, rx, ry, NavGrid.NavRegularRadius);
        int nextCell = NavGrid.CellIndex((int)MathF.Round((rx - 48f) / 32f), (int)MathF.Round((ry - 48f) / 32f));
        Assert.Equal(nav.DistanceRegular(remapped) - 1, nav.DistanceRegular(nextCell));
        Assert.True(rx != RoomLayout.PlayerEntryX || ry != RoomLayout.PlayerEntryY, "remapped target is a grid waypoint, not the fallback");
    }

    // ---------- AC-1.6 / AC-IT7-6: determinism & StateHash without nav fields ----------

    [Fact]
    public void Nav_Determinism_StateHash_NoNavFields()
    {
        static string Play(int seed, bool alternate)
        {
            var run = new RoguelikeRun(TestConfig.LoadRoguelikeDefault(), DefaultCombat(), seed);
            for (int i = 0; i < 220; i++)
            {
                if (alternate)
                {
                    bool right = i % 20 < 10;
                    run.Step(right ? 1f : 0f, right ? 0f : 1f);
                }
                else
                {
                    run.Step(0f, 0f);
                }

                if (run.CurrentChoice is not null)
                {
                    RogueTestKit.PickOfferedSkill(run);
                }
            }

            return run.StateHash();
        }

        string h1 = Play(909090, true);
        string h2 = Play(909090, true);
        string h3 = Play(909090, false);
        Assert.False(string.IsNullOrEmpty(h1));
        Assert.Equal(h1, h2);
        Assert.NotEqual(h1, h3);

        // StateHash payload carries no nav field; mutating the derived distance-field cache leaves it unchanged.
        var runA = new RoguelikeRun(TestConfig.LoadRoguelikeDefault(), DefaultCombat(), 909091);
        RunStep(runA, 60);
        string before = runA.StateHashPayload();
        Assert.Matches(new Regex(@";obstacles=18:[0-9A-F]{8}$"), before);
        Assert.DoesNotContain("nav", before, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("dist", before, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("path", before, StringComparison.OrdinalIgnoreCase);
        string hashBefore = runA.StateHash();
        var navA = ReadNav(runA);
        int cellBefore = navA.PlayerCellRegular;
        navA.UpdatePlayer(700f, 450f, needBossField: true); // mutate the derived cache only
        Assert.NotEqual(cellBefore, navA.PlayerCellRegular);
        Assert.True(navA.HasBossField);
        Assert.Equal(before, runA.StateHashPayload());
        Assert.Equal(hashBefore, runA.StateHash());
    }

    // ---------- AC-1.7: regular control does not regress ----------

    [Fact]
    public void Nav_RegularChase_OpenRoom_TimingBound_AndCombatLoopIntact()
    {
        // Open (walls-only) subway room: the grid staircase path adds only bounded Manhattan overhead,
        // never an obstacle detour.
        var cfg = TestConfig.LoadRoguelikeDefault();
        var c2r1 = cfg.Rooms.Single(r => r.Id == "room.c2_r1");
        var layout = RoomLayout.Create(c2r1, RoomLayout.ThemeSubway, cfg.Merchant.X, cfg.Merchant.Y);
        Assert.Equal(4, layout.Obstacles.Count);
        var nav = new NavGrid(c2r1.Id, layout);
        nav.UpdatePlayer(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, false);
        var start = layout.SpawnPoints[0];
        double startDistance = Distance(start.X, start.Y, RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY);
        int expectedTicks = (int)Math.Ceiling(Math.Max(0.0, startDistance - 24.0) / 1.2);
        int ticks = SimulateChase(nav, layout, start.X, start.Y, 1.2f, 1500, out double minDistance);
        Assert.True(minDistance <= 24.0 + 1e-3, "open-room enemy reached contact distance");
        Assert.InRange(ticks, Math.Max(0, expectedTicks - 5), (expectedTicks * 2) + 60);

        // Real combat loop: the enemy still reaches the player, deals contact damage and the run keeps running.
        var run = new RoguelikeRun(BattleVariant("nav_regular_combat", "room.c1_r1", enemySpeedPercent: 100), DefaultCombat(), 8401);
        double minRunDistance = double.MaxValue;
        int hpBefore = (int)N.D(run.Player.Hp);
        for (int i = 0; i < 1500 && minRunDistance > 24.0; i++)
        {
            run.Step(0f, 0f);
            foreach (var enemy in run.Enemies)
            {
                minRunDistance = Math.Min(minRunDistance, Distance(enemy.X, enemy.Y, run.Player.X, run.Player.Y));
            }
        }

        Assert.True(minRunDistance <= 24.0 + 1e-3, $"regular enemy reached contact distance (min {minRunDistance}; enemies {run.Enemies.Count}, last ({run.Enemies.LastOrDefault()?.X}, {run.Enemies.LastOrDefault()?.Y}))");
        for (int i = 0; i < 30; i++)
        {
            run.Step(0f, 0f);
        }

        Assert.True((int)N.D(run.Player.Hp) < hpBefore, "contact damage still applies after pathfound chase");
        Assert.Equal(RunOutcome.Running, run.Outcome);
    }
}
