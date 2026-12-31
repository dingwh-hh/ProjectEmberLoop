using System.Reflection;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Core.Combat;
using Core.Config;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>
/// IT-006 collision layer tests (docs/design/roguelike-core.md 4.11 / 6.5 / 8.1 AC-IT6-1~9,
/// contract AC-1.1~1.9): wall bands / buildings / cars, sliding, enemy & boss & summon chase,
/// knockback push-out, all-room layout & spawn contract, spawn rhythm without RNG, StateHash
/// obstacle field, 300-tick boundary stress, boss dash stop + corridor truncation, summon legal points.
/// </summary>
public class CollisionTests
{
    private static CombatConfig DefaultCombat() => TestConfig.LoadDefault();

    // ---------- shared helpers ----------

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

    private static void SetLayout(RoguelikeRun run, RoomLayout layout)
    {
        typeof(RoguelikeRun).GetField("_layout", BindingFlags.Instance | BindingFlags.NonPublic)!.SetValue(run, layout);
    }

    private static uint ReadRngState(RoguelikeRun run)
    {
        var field = typeof(RoguelikeRun).GetField("_rng", BindingFlags.Instance | BindingFlags.NonPublic)!;
        object boxed = field.GetValue(run)!;
        var prop = boxed.GetType().GetProperty("State", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!;
        return Convert.ToUInt32(prop.GetValue(boxed), System.Globalization.CultureInfo.InvariantCulture);
    }

    private static void AssertPlayerState(RoguelikeRun run)
    {
        float x = run.Player.X;
        float y = run.Player.Y;
        Assert.True(float.IsFinite(x) && float.IsFinite(y), $"player position must be finite ({x}, {y})");
        Assert.InRange(x, 56f - 1e-3f, 904f + 1e-3f);
        Assert.InRange(y, 56f - 1e-3f, 488f + 1e-3f);
        // Tangent positions sit exactly on the boundary; allow 0.01 px float tolerance for the strict check.
        Assert.False(run.Layout.CircleBlocked(x, y, 24f - 0.01f), $"player must stay outside obstacles ({x}, {y})");
    }

    private static void Hold(RoguelikeRun run, float mx, float my, int ticks)
    {
        for (int i = 0; i < ticks; i++)
        {
            run.Step(mx, my);
            AssertPlayerState(run);
        }
    }

    private static void AssertEnemyInside(RoomLayout layout, EnemyState enemy, float radius)
    {
        float x = enemy.X;
        float y = enemy.Y;
        Assert.True(float.IsFinite(x) && float.IsFinite(y), $"{enemy.Id} position must be finite ({x}, {y})");
        Assert.InRange(x, 32f + radius - 1e-3f, 928f - radius + 1e-3f);
        Assert.InRange(y, 32f + radius - 1e-3f, 512f - radius + 1e-3f);
        Assert.False(layout.CircleBlocked(x, y, radius - 0.01f), $"{enemy.Id} must stay outside obstacles ({x}, {y})");
    }

    /// <summary>Street room.c1_r1 kept exactly like the shipped config (layout identical), only delayed spawning.</summary>
    private static RoguelikeConfig StreetStallVariant(string name, Action<JsonObject>? mutate = null)
    {
        return TestConfig.LoadRoguelikeVariant(name, root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1");
            room["spawnIntervalMs"] = 60000; // no spawn during the short collision runs
            mutate?.Invoke(root);
        });
    }

    /// <summary>Starts in room.c1_boss, kills it (1 hp) and walks into room.c2_r1 of chapter 2 (subway, walls only).</summary>
    private static RoguelikeRun NewSubwayRun(string name, int seed)
    {
        var cfg = TestConfig.LoadRoguelikeVariant(name, root =>
        {
            var chapters = root["chapters"]!.AsArray();
            chapters[0]!.AsObject()["roomIds"] = new JsonArray("room.c1_boss");
            chapters[1]!.AsObject()["roomIds"] = new JsonArray("room.c2_r1", "room.c2_boss");
            root["run"]!["levelUpBaseXp"] = 9999; // no level-up choices during the walk
            root["run"]!["levelUpXpStep"] = 0;
            RogueTestKit.SetPistol(root, damage: 1500, knockback: 0);
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c2_r1");
            room["spawnIntervalMs"] = 60000;
        });
        var combat = TestConfig.LoadVariant(name + "_combat", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["maxHp"] = 1;
            TestConfig.EnemyNode(root, "enemy.boss_c2")["maxHp"] = 1;
        });
        var run = new RoguelikeRun(cfg, combat, seed);
        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, $"clear the chapter 1 boss ({name})");
        RogueTestKit.WalkOutOfRoom(run, $"enter chapter 2 ({name})");
        Assert.Equal("room.c2_r1", run.CurrentRoomId);
        Assert.Equal(1, run.ChapterIndex);
        Assert.Equal(4, run.Obstacles.Count); // subway: 4 wall bands only
        Check.Close(480.0, N.D(run.Player.X), 0.001, "player enters the subway room at center x");
        Check.Close(270.0, N.D(run.Player.Y), 0.001, "player enters the subway room at center y");
        return run;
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

    // ---------- AC-1.1 / AC-IT6-1: player vs wall bands / buildings / cars + sliding ----------

    [Fact]
    public void Collision_Player_StopsAtFourWallBands()
    {
        var run = NewSubwayRun("col_wall_bands", 2101);
        var layout = run.Layout;
        Assert.Equal(4, layout.Obstacles.Count);
        Assert.All(layout.Obstacles, o => Assert.Equal(ObstacleKind.Wall, o.Kind));

        Hold(run, -1f, 0f, 300);
        Check.Close(56.0, N.D(run.Player.X), 0.001, "left wall band stops the player at x = 32 + 24");
        Check.Close(270.0, N.D(run.Player.Y), 0.001, "left movement keeps y");

        Hold(run, 1f, 0f, 400);
        Check.Close(904.0, N.D(run.Player.X), 0.001, "right wall band stops the player at x = 928 - 24 (no door opening)");
        Check.Close(270.0, N.D(run.Player.Y), 0.001, "right movement keeps y");

        Hold(run, 0f, -1f, 350);
        Check.Close(56.0, N.D(run.Player.Y), 0.001, "top wall band stops the player at y = 32 + 24");

        Hold(run, 0f, 1f, 400);
        Check.Close(488.0, N.D(run.Player.Y), 0.001, "bottom wall band stops the player at y = 512 - 24");

        // Tangency is legal: the 24 px circle touches the wall band faces without entering them.
        Assert.False(layout.CircleBlocked(56f, 56f, 24f));
        Assert.False(layout.CircleBlocked(904f, 488f, 24f));
    }

    [Fact]
    public void Collision_Player_StopsAtBuilding_AndSlidesAlongIt()
    {
        var run = new RoguelikeRun(StreetStallVariant("col_building_slide"), DefaultCombat(), 2102);
        var layout = run.Layout;
        Assert.Equal(18, layout.Obstacles.Count); // 4 walls + 6 buildings + 6 cars + 2 traffic lights
        var building = layout.Obstacles.Single(o => o.Kind == ObstacleKind.Building && o.TypeIndex == 2);
        Assert.Equal((544, 63, 96, 64), (building.X, building.Y, building.Width, building.Height)); // body of building 03

        // Align below the building (x inside 544..640) then walk up into its bottom face (y = 127).
        Hold(run, 1f, 0f, 33);
        Check.Close(579.0, N.D(run.Player.X), 0.001, "player aligned below building 03");
        Hold(run, 0f, -1f, 100);
        Check.Close(151.0, N.D(run.Player.Y), 0.001, "building body bottom 127 + radius 24 stops the player at y = 151");

        // Diagonal up-right: the blocked Y axis stops, the tangent X component keeps advancing (slide).
        run.Step(1f, -1f);
        AssertPlayerState(run);
        Check.Close(582.0, N.D(run.Player.X), 0.001, "tangent input advances 3 px along the building");
        Check.Close(151.0, N.D(run.Player.Y), 0.001, "blocked axis stays at the building boundary");

        for (int i = 0; i < 40; i++)
        {
            run.Step(1f, -1f);
            AssertPlayerState(run);
        }

        // The slide carries the player past building 03's right edge (x = 640) into the 20 px gap before
        // building 05 (x 660..724, body bottom 126): a 24 px radius circle cannot fit through, so it wedges
        // just below the gap corners (y around 149..151) — still outside every obstacle on every tick.
        Assert.True(N.D(run.Player.X) > 640.0 && N.D(run.Player.X) < 660.0, $"slide advanced past x = 640 and stopped in the gap (x={run.Player.X})");
        Assert.True(N.D(run.Player.Y) <= 151.0 + 1e-3 && N.D(run.Player.Y) >= 147.0, $"slide stayed just below the two building bottoms (y={run.Player.Y})");
    }

    [Fact]
    public void Collision_Player_StopsAtCarCorner()
    {
        var run = new RoguelikeRun(StreetStallVariant("col_car_corner"), DefaultCombat(), 2103);
        var car = run.Layout.Obstacles.Single(o => o.Kind == ObstacleKind.Car && o.X == 648 && o.Y == 288);
        Assert.Equal((64, 32), (car.Width, car.Height)); // car body, not the 72 x 40 canvas

        Hold(run, 1f, 0f, 300);
        double expected = 648.0 - Math.Sqrt(24.0 * 24.0 - 18.0 * 18.0); // corner (648, 288), dy = 18 at y = 270
        Check.Close(expected, N.D(run.Player.X), 0.01, "player circle stops tangent to the car corner");
        Check.Close(270.0, N.D(run.Player.Y), 0.001, "car stops the blocked axis only");

        Hold(run, 1f, 0f, 100); // keeps pushing: stays outside, never penetrates
        Check.Close(expected, N.D(run.Player.X), 0.01, "still outside the car after pushing 100 more ticks");
    }

    // ---------- AC-1.1 (IT-006 S6 rework) / AC-IT6-1: traffic lights block the player and enemies ----------

    [Fact]
    public void Collision_PlayerAndEnemy_StopAtTrafficLights()
    {
        var run = new RoguelikeRun(StreetStallVariant("col_traffic_light_player"), DefaultCombat(), 2104);
        var layout = run.Layout;
        var north = layout.Obstacles.Single(o => o.Kind == ObstacleKind.TrafficLight && o.TypeIndex == 0);
        var south = layout.Obstacles.Single(o => o.Kind == ObstacleKind.TrafficLight && o.TypeIndex == 1);
        Assert.Equal((851, 171, 14, 45, 0, 0), (north.X, north.Y, north.Width, north.Height, north.TypeIndex, north.Facing));
        Assert.Equal((773, 441, 14, 44, 1, 1), (south.X, south.Y, south.Width, south.Height, south.TypeIndex, south.Facing));

        // North light (851..865): walking right from x = 817 stops at the left face 851 - 24 = 827.
        PlacePlayer(run, 817f, 193f);
        Hold(run, 1f, 0f, 30);
        Check.Close(827.0, N.D(run.Player.X), 0.001, "north traffic light stops the player at x = 851 - 24");
        Check.Close(193.0, N.D(run.Player.Y), 0.001, "traffic light stops the blocked axis only");
        Assert.False(layout.CircleBlocked(run.Player.X, run.Player.Y, 24f - 0.01f));
        Hold(run, 1f, 0f, 100);
        Check.Close(827.0, N.D(run.Player.X), 0.001, "pushing 100 more ticks never enters the traffic light");

        // South light (773..787): walking right from x = 739 stops at 773 - 24 = 749.
        PlacePlayer(run, 739f, 463f);
        Hold(run, 1f, 0f, 30);
        Check.Close(749.0, N.D(run.Player.X), 0.001, "south traffic light stops the player at x = 773 - 24");
        Check.Close(463.0, N.D(run.Player.Y), 0.001, "south light stops the blocked axis only");
        Hold(run, 1f, 0f, 100);
        Check.Close(749.0, N.D(run.Player.X), 0.001, "pushing 100 more ticks never enters the south light");

        // Enemy chasing straight through the south light: pushed out, never crosses to the right side.
        var cfg = TestConfig.LoadRoguelikeVariant("col_traffic_light_enemy", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1");
            room["enemyPool"] = new JsonArray("enemy.a");
            room["enemyCount"] = 1;
            room["spawnIntervalMs"] = 100;
            room["enemySpeedPercent"] = 300;
            room["enemyHpPercent"] = 1000;
            room["enemyDamagePercent"] = 50;
        });
        var enemyRun = new RoguelikeRun(cfg, DefaultCombat(), 2105);
        for (int i = 0; i < 5; i++)
        {
            enemyRun.Step(0f, 0f);
        }

        Assert.Single(enemyRun.Enemies);
        var enemy = enemyRun.Enemies[0];
        PlacePlayer(enemyRun, 820f, 463f);
        PlaceEnemy(enemy, 744f, 463f); // 5 px left of the south light contact line (773 - 24 = 749)
        // With grid pathfinding the enemy no longer pushes into the light face; it routes around the light body
        // (the only way across is above the light: y <= 441 - 24 = 417) and reaches the player on the other side,
        // still never overlapping any obstacle on any tick.
        bool sawDetour = false;
        double minEnemyDistance = double.MaxValue;
        for (int i = 0; i < 120; i++)
        {
            enemyRun.Step(0f, 0f);
            AssertEnemyInside(enemyRun.Layout, enemy, RoomLayout.RegularRadius);
            if (N.D(enemy.Y) <= 417.01)
            {
                sawDetour = true;
            }

            double dx = N.D(enemyRun.Player.X) - N.D(enemy.X);
            double dy = N.D(enemyRun.Player.Y) - N.D(enemy.Y);
            minEnemyDistance = Math.Min(minEnemyDistance, Math.Sqrt((dx * dx) + (dy * dy)));
        }

        Assert.True(sawDetour, "enemy detoured around the south traffic light instead of penetrating it");
        Assert.True(minEnemyDistance <= 24.0 + 4.0, $"enemy routed around the light to contact range (min {minEnemyDistance})");
        Assert.False(enemyRun.Layout.CircleBlocked(enemy.X, enemy.Y, 24f - 0.01f));
    }

    // ---------- AC-1.2 / AC-IT6-2: enemies / boss / summons never enter obstacles ----------

    [Fact]
    public void Collision_Enemy_Chase_SlidesAroundObstacles_AndNeverEnters()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("col_enemy_chase", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1");
            room["enemyPool"] = new JsonArray("enemy.a");
            room["enemyCount"] = 1;
            room["spawnIntervalMs"] = 100;
            room["enemySpeedPercent"] = 300;
            room["enemyHpPercent"] = 1000;
            room["enemyDamagePercent"] = 50;
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 2201);
        var layout = run.Layout;
        Assert.Equal(new RoomPoint(704, 384), layout.SpawnPoints[0]);
        double minDistance = double.MaxValue;
        int seen = 0;
        for (int i = 0; i < 500; i++)
        {
            run.Step(0f, 0f);
            foreach (var enemy in run.Enemies)
            {
                AssertEnemyInside(layout, enemy, RoomLayout.RegularRadius);
                double dx = N.D(run.Player.X) - N.D(enemy.X);
                double dy = N.D(run.Player.Y) - N.D(enemy.Y);
                double distance = Math.Sqrt(dx * dx + dy * dy);
                if (distance < minDistance)
                {
                    minDistance = distance;
                }

                seen++;
            }
        }

        Assert.True(seen > 0, "enemy spawned at the preset point");
        Assert.Single(run.Enemies);
        // The straight line from the spawn point crosses building 03 / the car row: passing the obstacles
        // by sliding and reaching contact range proves the chase follows the obstacles (no tunnelling).
        Assert.True(minDistance <= 24.0 + 3.61, $"enemy slid around obstacles to contact range (min {minDistance})");
    }

    [Fact]
    public void Collision_BossAndSummons_Chase_NeverEnterObstacles()
    {
        var cfg = RogueTestKit.BossRoomVariant("col_boss_summons", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["enemyDamagePercent"] = 50;
        });
        var combat = TestConfig.LoadVariant("col_boss_summons_combat", root =>
        {
            root["player"]!["maxHp"] = 9999;
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["speed"] = 200;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var summon = SummonAttack(100, "enemy.b", 3);
            var fan = FanAttack(100, 1, 0, 10, 0);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)summon.DeepClone(), (JsonObject)fan.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)fan.DeepClone(), (JsonObject)summon.DeepClone()));
        });
        var run = new RoguelikeRun(cfg, combat, 2202);
        var layout = run.Layout;
        bool sawSummons = false;
        for (int i = 0; i < 500; i++)
        {
            run.Step(0f, 0f);
            foreach (var enemy in run.Enemies)
            {
                AssertEnemyInside(layout, enemy, enemy.IsBoss ? RoomLayout.BossRadius : RoomLayout.RegularRadius);
                if (!enemy.IsBoss)
                {
                    sawSummons = true;
                }
            }
        }

        Assert.True(sawSummons, "boss summons were released and chased");
        Assert.Contains(run.Enemies, e => e.IsBoss);
        Assert.Equal(RunOutcome.Running, run.Outcome);
    }

    // ---------- AC-1.3 / AC-IT6-3: knockback push-out ----------

    [Fact]
    public void Collision_Knockback16_AdjacentToBuilding_EndsOutsideObstacle()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("col_knockback", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1");
            room["enemyPool"] = new JsonArray("enemy.a");
            room["enemyCount"] = 1;
            room["spawnIntervalMs"] = 100;
            room["enemySpeedPercent"] = 50;
            room["enemyHpPercent"] = 1000;
            room["enemyDamagePercent"] = 50;
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 2301);
        var layout = run.Layout;
        var building = layout.Obstacles.Single(o => o.Kind == ObstacleKind.Building && o.TypeIndex == 1);
        Assert.Equal((240, 48, 64, 96), (building.X, building.Y, building.Width, building.Height)); // body of building 02
        float bottom = building.Bottom; // 144

        for (int i = 0; i < 5; i++)
        {
            run.Step(0f, 0f); // 100 ms spawn interval -> enemy spawns on tick 5
        }

        Assert.Single(run.Enemies);
        var enemy = run.Enemies[0];
        Assert.Equal(300, enemy.Hp); // enemy.a 30 hp * 1000%
        PlacePlayer(run, 250f, 200f); // 31 px below the enemy so the first shot after the reposition lands fast
        PlaceEnemy(enemy, 250f, bottom + 24f + 1f); // 1 px below the building bottom face (touching)

        int guard = 0;
        while (enemy.Hp == 300 && guard++ < 200)
        {
            run.Step(0f, 0f);
            Assert.False(layout.CircleBlocked(enemy.X, enemy.Y, 24f - 0.01f));
        }

        Assert.True(enemy.Hp < 300, "enemy was hit by a bullet from below");
        // Pistol knockback = 16 px straight up into the building: the displacement is pushed back out so
        // the enemy rests just outside the body (bottom + 24), plus the same tick's 0.6 px chase step.
        Assert.True(N.D(enemy.Y) >= bottom + 24.0 - 1e-3, $"enemy must end outside the building (y={enemy.Y}, min {bottom + 24.0})");
        Check.Close(bottom + 24.0 + 0.6, N.D(enemy.Y), 1.0, "knockback pushed the enemy back to the building boundary");
        Assert.False(layout.CircleBlocked(enemy.X, enemy.Y, 24f - 0.01f));
    }

    // ---------- AC-1.4 / AC-IT6-4: all 11 rooms layout / spawn points / entry / summon contract ----------

    private static void AssertWall(Obstacle o, int x, int y, int w, int h)
    {
        Assert.Equal(ObstacleKind.Wall, o.Kind);
        Assert.Equal((x, y, w, h), (o.X, o.Y, o.Width, o.Height));
    }

    [Fact]
    public void Collision_AllRooms_Layout_SpawnPoints_Entries_And_SummonPoints()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();
        Assert.Equal(11, cfg.Rooms.Count);
        int streetRooms = 0;
        int subwayRooms = 0;
        int roomCount = 0;
        foreach (var chapter in cfg.Chapters)
        {
            int chapterIndex = cfg.Chapters.ToList().IndexOf(chapter);
            for (int r = 0; r < chapter.RoomIds.Count; r++)
            {
                var room = cfg.Rooms.Single(x => x.Id == chapter.RoomIds[r]);
                string theme = chapterIndex == 0 ? RoomLayout.ThemeStreet : RoomLayout.ThemeSubway;
                var layout = RoomLayout.Create(room, theme, cfg.Merchant.X, cfg.Merchant.Y);
                roomCount++;

                // Wall bands: fixed rects and order top -> bottom -> left -> right, no door openings.
                AssertWall(layout.Obstacles[0], 0, 0, 960, 32);
                AssertWall(layout.Obstacles[1], 0, 512, 960, 28);
                AssertWall(layout.Obstacles[2], 0, 0, 32, 540);
                AssertWall(layout.Obstacles[3], 928, 0, 32, 540);
                var buildings = layout.Obstacles.Where(o => o.Kind == ObstacleKind.Building).ToList();
                var cars = layout.Obstacles.Where(o => o.Kind == ObstacleKind.Car).ToList();
                var lights = layout.Obstacles.Where(o => o.Kind == ObstacleKind.TrafficLight).ToList();
                if (theme == RoomLayout.ThemeStreet)
                {
                    streetRooms++;
                    Assert.Equal(18, layout.Obstacles.Count); // 4 wall bands + 6 buildings + 6 cars + 2 traffic lights
                    Assert.Equal(6, buildings.Count);
                    Assert.Equal(6, cars.Count);
                    Assert.Equal(2, lights.Count);
                    Assert.Equal(new[] { 0, 1, 2, 3, 4, 5 }, buildings.Select(o => o.TypeIndex).OrderBy(x => x).ToArray());
                    Assert.Equal(new[] { 0, 1, 2, 3, 4, 5 }, cars.Select(o => o.TypeIndex).OrderBy(x => x).ToArray());
                    Assert.All(cars, c => Assert.InRange(c.Facing, 0, 1));
                    // Fixed order: 2 traffic lights after the 6 cars, north green then south red.
                    Assert.Equal(ObstacleKind.TrafficLight, layout.Obstacles[16].Kind);
                    Assert.Equal(ObstacleKind.TrafficLight, layout.Obstacles[17].Kind);
                    Assert.Equal((851, 171, 14, 45, 0, 0), (lights[0].X, lights[0].Y, lights[0].Width, lights[0].Height, lights[0].TypeIndex, lights[0].Facing));
                    Assert.Equal((773, 441, 14, 44, 1, 1), (lights[1].X, lights[1].Y, lights[1].Width, lights[1].Height, lights[1].TypeIndex, lights[1].Facing));
                }
                else
                {
                    subwayRooms++;
                    Assert.Equal(4, layout.Obstacles.Count); // walls only
                    Assert.Empty(buildings);
                    Assert.Empty(cars);
                    Assert.Empty(lights);
                }

                // Preset spawn points: >= 8 per room, grid points 64..896 x 64..448, circle radius 32 clear.
                Assert.True(layout.SpawnPoints.Count >= 8, $"{room.Id}: {layout.SpawnPoints.Count} spawn points < 8");
                uint previousKey = 0;
                int previousIndex = -1;
                foreach (var p in layout.SpawnPoints)
                {
                    Assert.False(layout.CircleBlocked(p.X, p.Y, RoomLayout.SpawnRadius), $"{room.Id} spawn ({p.X},{p.Y}) blocked");
                    Assert.True(
                        layout.DistanceToNearestObstacle(p.X, p.Y) >= 32f - 1e-4f,
                        $"{room.Id} spawn ({p.X},{p.Y}) closer than 32 px to an obstacle");
                    Assert.InRange(p.X, 64f, 896f);
                    Assert.InRange(p.Y, 64f, 448f);
                    Assert.Equal(0f, (p.X - 64f) % 64f);
                    Assert.Equal(0f, (p.Y - 64f) % 64f);
                    int col = (int)(p.X - 64f) / 64;
                    int row = (int)(p.Y - 64f) / 64;
                    int gridIndex = row * 14 + col;
                    uint key = RoomLayout.StableHash(room.Id + ":spawn", gridIndex);
                    Assert.True(
                        key > previousKey || (key == previousKey && gridIndex > previousIndex),
                        $"{room.Id} spawn points must ascend by (hash(RoomId + \":spawn\", i), i)");
                    previousKey = key;
                    previousIndex = gridIndex;
                }

                // Player entry (480, 270) radius 24 and Boss entry (480, 135) radius 48 clear of every obstacle.
                Assert.False(layout.CircleBlocked(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY, 24f), $"{room.Id} player entry");
                Assert.True(layout.DistanceToNearestObstacle(RoomLayout.PlayerEntryX, RoomLayout.PlayerEntryY) >= 24f - 1e-4f);
                Assert.False(layout.CircleBlocked(RoomLayout.BossEntryX, RoomLayout.BossEntryY, 48f), $"{room.Id} boss entry");
                Assert.True(
                    layout.DistanceToNearestObstacle(RoomLayout.BossEntryX, RoomLayout.BossEntryY) >= 48f - 1e-4f,
                    $"{room.Id} boss entry closer than 48 px to an obstacle");

                // Summon points from the boss entry position: radius 24 circle clear of every obstacle.
                var summonPoints = layout.FindSummonPoints(RoomLayout.BossEntryX, RoomLayout.BossEntryY, 4);
                Assert.NotEmpty(summonPoints);
                foreach (var s in summonPoints)
                {
                    Assert.False(layout.CircleBlocked(s.X, s.Y, 24f), $"{room.Id} summon ({s.X},{s.Y}) blocked");
                    Assert.True(layout.DistanceToNearestObstacle(s.X, s.Y) >= 24f - 1e-4f);
                    Assert.InRange(s.X, 56f, 904f);
                    Assert.Equal(RoomLayout.BossEntryY, s.Y);
                }
            }
        }

        Assert.Equal(11, roomCount);
        Assert.Equal(5, streetRooms);  // chapter.1: r1 / r2 / shop / elite / boss
        Assert.Equal(6, subwayRooms); // chapter.2: r1 / r2 / shop / r3 / elite / boss
    }

    [Fact]
    public void Collision_Layout_MatchesPinnedStreetBaselines()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();
        var c1r1 = RoomLayout.Create(cfg.Rooms.Single(r => r.Id == "room.c1_r1"), "street", cfg.Merchant.X, cfg.Merchant.Y);
        var expectedC1R1 = new (int X, int Y, int W, int H, ObstacleKind K, int T, int F)[]
        {
            (0, 0, 960, 32, ObstacleKind.Wall, 0, 0),
            (0, 512, 960, 28, ObstacleKind.Wall, 1, 0),
            (0, 0, 32, 540, ObstacleKind.Wall, 2, 0),
            (928, 0, 32, 540, ObstacleKind.Wall, 3, 0),
            (40, 56, 96, 96, ObstacleKind.Building, 5, 0),
            (156, 57, 64, 64, ObstacleKind.Building, 3, 0),
            (240, 48, 64, 96, ObstacleKind.Building, 1, 0),
            (324, 47, 64, 64, ObstacleKind.Building, 4, 0),
            (544, 63, 96, 64, ObstacleKind.Building, 2, 0),
            (660, 62, 64, 64, ObstacleKind.Building, 0, 0),
            (648, 288, 64, 32, ObstacleKind.Car, 1, 1),
            (144, 368, 64, 32, ObstacleKind.Car, 3, 1),
            (144, 328, 64, 32, ObstacleKind.Car, 5, 1),
            (504, 328, 64, 32, ObstacleKind.Car, 0, 0),
            (360, 328, 64, 32, ObstacleKind.Car, 2, 1),
            (360, 368, 64, 32, ObstacleKind.Car, 4, 0),
            (851, 171, 14, 45, ObstacleKind.TrafficLight, 0, 0),
            (773, 441, 14, 44, ObstacleKind.TrafficLight, 1, 1),
        };
        AssertObstacles(expectedC1R1, c1r1.Obstacles);
        AssertSpawnPrefix(c1r1, 63, new[]
        {
            (704, 384), (256, 384), (128, 256), (64, 448), (384, 448), (768, 64), (448, 448), (768, 320),
        });

        var c1boss = RoomLayout.Create(cfg.Rooms.Single(r => r.Id == "room.c1_boss"), "street", cfg.Merchant.X, cfg.Merchant.Y);
        var expectedC1Boss = new (int X, int Y, int W, int H, ObstacleKind K, int T, int F)[]
        {
            (0, 0, 960, 32, ObstacleKind.Wall, 0, 0),
            (0, 512, 960, 28, ObstacleKind.Wall, 1, 0),
            (0, 0, 32, 540, ObstacleKind.Wall, 2, 0),
            (928, 0, 32, 540, ObstacleKind.Wall, 3, 0),
            (40, 52, 64, 64, ObstacleKind.Building, 0, 0),
            (124, 49, 64, 96, ObstacleKind.Building, 1, 0),
            (208, 60, 64, 64, ObstacleKind.Building, 4, 0),
            (292, 49, 64, 64, ObstacleKind.Building, 3, 0),
            (544, 47, 96, 96, ObstacleKind.Building, 5, 0),
            (660, 51, 96, 64, ObstacleKind.Building, 2, 0),
            (360, 248, 64, 32, ObstacleKind.Car, 2, 1),
            (288, 288, 64, 32, ObstacleKind.Car, 1, 1),
            (288, 368, 64, 32, ObstacleKind.Car, 5, 0),
            (72, 208, 64, 32, ObstacleKind.Car, 4, 0),
            (72, 248, 64, 32, ObstacleKind.Car, 0, 1),
            (648, 248, 64, 32, ObstacleKind.Car, 3, 1),
            (851, 171, 14, 45, ObstacleKind.TrafficLight, 0, 0),
            (773, 441, 14, 44, ObstacleKind.TrafficLight, 1, 1),
        };
        AssertObstacles(expectedC1Boss, c1boss.Obstacles);
        AssertSpawnPrefix(c1boss, 65, new[]
        {
            (64, 320), (512, 448), (448, 128), (896, 320), (704, 384), (192, 192), (192, 256), (768, 320),
        });

        // Subway rooms generate the same 4 wall bands, no props, and the full spawn grid (98 points).
        var c2boss = RoomLayout.Create(cfg.Rooms.Single(r => r.Id == "room.c2_boss"), "subway", cfg.Merchant.X, cfg.Merchant.Y);
        Assert.Equal(4, c2boss.Obstacles.Count);
        Assert.Equal(98, c2boss.SpawnPoints.Count);
        Assert.Equal(new RoomPoint(448, 320), c2boss.SpawnPoints[0]);
    }

    private static void AssertObstacles(
        (int X, int Y, int W, int H, ObstacleKind K, int T, int F)[] expected,
        IReadOnlyList<Obstacle> actual)
    {
        Assert.Equal(expected.Length, actual.Count);
        for (int i = 0; i < expected.Length; i++)
        {
            var e = expected[i];
            var a = actual[i];
            Assert.Equal((e.X, e.Y, e.W, e.H, e.K, e.T, e.F), (a.X, a.Y, a.Width, a.Height, a.Kind, a.TypeIndex, a.Facing));
        }
    }

    private static void AssertSpawnPrefix(RoomLayout layout, int expectedCount, (int X, int Y)[] prefix)
    {
        Assert.Equal(expectedCount, layout.SpawnPoints.Count);
        for (int i = 0; i < prefix.Length; i++)
        {
            Assert.Equal(new RoomPoint(prefix[i].X, prefix[i].Y), layout.SpawnPoints[i]);
        }
    }

    // ---------- AC-1.5 / AC-IT6-5: spawn rhythm, pool rotation, preset order, no RNG ----------

    [Fact]
    public void Collision_Spawn_FollowsPresetPoints_PoolRotation_AndConsumesNoRng()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("col_spawn_rhythm", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r2");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r2");
            room["enemyPool"] = new JsonArray("enemy.a", "enemy.b");
            room["enemyCount"] = 5;
            room["spawnIntervalMs"] = 200;
            room["enemySpeedPercent"] = 50;
            room["enemyHpPercent"] = 1000;
            room["enemyDamagePercent"] = 50;
            RogueTestKit.SetPistol(root, knockback: 0);
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 3001);
        var layout = run.Layout;
        Assert.Equal(61, layout.SpawnPoints.Count);
        Assert.Equal(3001u, ReadRngState(run));

        string[] expectedIds = { "enemy.a", "enemy.b", "enemy.a", "enemy.b", "enemy.a" };
        var spawnTicks = new List<int>();
        int lastCount = 0;
        for (int tick = 1; tick <= 55; tick++)
        {
            run.Step(0f, 0f);
            if (run.Enemies.Count > lastCount)
            {
                Assert.Equal(lastCount + 1, run.Enemies.Count); // one spawn per 200 ms tick at most
                int index = lastCount;
                var spawned = run.Enemies[index];
                Assert.Equal(expectedIds[index], spawned.Id);
                var point = layout.SpawnPoints[index];
                Check.Close(point.X, N.D(spawned.X), 0.7, $"spawn {index} uses preset point x");
                Check.Close(point.Y, N.D(spawned.Y), 0.7, $"spawn {index} uses preset point y");
                spawnTicks.Add(tick);
                lastCount = run.Enemies.Count;
            }
        }

        Assert.Equal(5, lastCount);
        Assert.Equal(new[] { 10, 20, 30, 40, 50 }, spawnTicks.ToArray()); // 200 ms = 10 ticks per spawn
        Assert.Equal(3001u, ReadRngState(run)); // preset spawning consumes no shared RNG
    }

    [Fact]
    public void Collision_Spawn_EnemyCountAbovePointCount_CyclesPresetPoints()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("col_spawn_cycle", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_elite");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_elite");
            room["enemyPool"] = new JsonArray("enemy.c");
            room["enemyCount"] = 99;
            room["spawnIntervalMs"] = 100;
            room["enemySpeedPercent"] = 50;
            room["enemyHpPercent"] = 1000;
            room["enemyDamagePercent"] = 50;
            RogueTestKit.SetPistol(root, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("col_spawn_cycle_combat", root => root["player"]!["maxHp"] = 9999);
        var run = new RoguelikeRun(cfg, combat, 3002);
        var layout = run.Layout;
        int pointCount = layout.SpawnPoints.Count;
        Assert.Equal(60, pointCount);
        Assert.True(99 > pointCount);

        int lastCount = 0;
        var expectedPoints = new List<RoomPoint>();
        for (int tick = 1; tick <= 420 && lastCount < 66; tick++)
        {
            run.Step(0f, 0f);
            while (lastCount < run.Enemies.Count)
            {
                int index = lastCount;
                var spawned = run.Enemies[index];
                Assert.Equal("enemy.c", spawned.Id);
                var expected = layout.SpawnPoints[index % pointCount];
                Check.Close(expected.X, N.D(spawned.X), 0.4, $"spawn {index} cycles to preset point x");
                Check.Close(expected.Y, N.D(spawned.Y), 0.4, $"spawn {index} cycles to preset point y");
                expectedPoints.Add(expected);
                lastCount++;
            }
        }

        Assert.True(lastCount >= 66, $"enemyCount 99 > {pointCount} points still spawns (spawned {lastCount})");
        Assert.Equal(expectedPoints[0], expectedPoints[pointCount]);      // spawn 63 -> spawnPoints[0]
        Assert.Equal(expectedPoints[1], expectedPoints[pointCount + 1]);  // spawn 64 -> spawnPoints[1]
        Assert.Equal(expectedPoints[2], expectedPoints[pointCount + 2]);  // spawn 65 -> spawnPoints[2]
    }

    // ---------- AC-1.6 / AC-IT6-6: determinism & StateHash ----------

    [Fact]
    public void Collision_StateHash_AppendsObstaclesField_StreetAndSubway()
    {
        var streetRun = new RoguelikeRun(TestConfig.LoadRoguelikeDefault(), DefaultCombat(), 4001);
        Assert.Equal("room.c1_r1", streetRun.CurrentRoomId);
        Assert.Equal(18, streetRun.Obstacles.Count);
        string streetPayload = streetRun.StateHashPayload();
        Assert.Matches(new Regex(@";obstacles=18:[0-9A-F]{8}$"), streetPayload);
        Assert.Equal(streetRun.StateHash(), streetRun.StateHash());

        var subwayRun = NewSubwayRun("col_hash_subway", 4002);
        Assert.Equal("room.c2_r1", subwayRun.CurrentRoomId);
        string subwayPayload = subwayRun.StateHashPayload();
        Assert.Matches(new Regex(@";obstacles=4:[0-9A-F]{8}$"), subwayPayload);
        Assert.NotEqual(streetRun.Obstacles.Count, subwayRun.Obstacles.Count);
    }

    [Fact]
    public void Collision_Determinism_SameSeedSameInputs_SameHash_DifferentInputsDiffer_LayoutStable()
    {
        static string Play(int seed, bool alternate)
        {
            var run = new RoguelikeRun(TestConfig.LoadRoguelikeDefault(), DefaultCombat(), seed);
            for (int i = 0; i < 160; i++)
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
            }

            return run.StateHash();
        }

        string h1 = Play(424242, true);
        string h2 = Play(424242, true);
        string h3 = Play(424242, false);
        Assert.False(string.IsNullOrEmpty(h1));
        Assert.Equal(h1, h2);
        Assert.NotEqual(h1, h3);

        // Same RoomId -> identical layout / spawn points / layout hash.
        var cfg = TestConfig.LoadRoguelikeDefault();
        foreach (var room in cfg.Rooms)
        {
            string theme = room.Id.StartsWith("room.c1_", StringComparison.Ordinal) ? "street" : "subway";
            var a = RoomLayout.Create(room, theme, cfg.Merchant.X, cfg.Merchant.Y);
            var b = RoomLayout.Create(room, theme, cfg.Merchant.X, cfg.Merchant.Y);
            Assert.Equal(a.Obstacles, b.Obstacles);
            Assert.Equal(a.SpawnPoints, b.SpawnPoints);
            Assert.Equal(a.LayoutHash8, b.LayoutHash8);
            Assert.Matches(new Regex("^[0-9A-F]{8}$"), a.LayoutHash8);
        }

        // Pinned StableHash values cross-checked against the independent Python / GDScript oracle.
        Assert.Equal(4014647426u, RoomLayout.StableHash("room.c1_r1:building_order", 0));
        Assert.Equal(2419790781u, RoomLayout.StableHash("room.c1_r1:building_order", 1));
        Assert.Equal(2422532074u, RoomLayout.StableHash("room.c1_boss:spawn", 0));
        Assert.Equal(226904315u, RoomLayout.StableHash("room.c1_boss:car_cell", 3, 2));
    }

    // ---------- AC-1.7 / AC-IT6-7: 300-tick boundary stress, bottom wall band ----------

    [Fact]
    public void Collision_Boundary_300Ticks_NoTunnel_NoNaN_AndBottomBandEffective()
    {
        var still = new RoguelikeRun(StreetStallVariant("col_still"), DefaultCombat(), 5001);
        for (int i = 0; i < 300; i++)
        {
            still.Step(0f, 0f);
            AssertPlayerState(still);
        }

        Check.Close(480.0, N.D(still.Player.X), 0.0001, "zero speed keeps x");
        Check.Close(270.0, N.D(still.Player.Y), 0.0001, "zero speed keeps y");

        // Bottom wall band is written as y >= 512: the player circle stops at y = 512 - 24 = 488.
        var down = new RoguelikeRun(StreetStallVariant("col_down"), DefaultCombat(), 5002);
        Hold(down, 0f, 1f, 300);
        Check.Close(488.0, N.D(down.Player.Y), 0.001, "bottom wall band y >= 512 stops the player at 488");
        Assert.True(N.D(down.Player.Y) >= 488.0 - 1e-3, "player center never enters the bottom band");
        Hold(down, 0f, 1f, 300);
        Check.Close(488.0, N.D(down.Player.Y), 0.001, "300 more ticks hugging the bottom band never tunnel");
        Check.Close(480.0, N.D(down.Player.X), 0.001, "hugging keeps x");

        var up = new RoguelikeRun(StreetStallVariant("col_up"), DefaultCombat(), 5003);
        Hold(up, 0f, -1f, 300);
        Check.Close(56.0, N.D(up.Player.Y), 0.001, "top wall band stops the player at 32 + 24 = 56");
        Hold(up, 0f, -1f, 300);
        Check.Close(56.0, N.D(up.Player.Y), 0.001, "hugging the top band 300 more ticks never tunnels");

        var left = new RoguelikeRun(StreetStallVariant("col_left"), DefaultCombat(), 5004);
        Hold(left, -1f, 0f, 300);
        Check.Close(56.0, N.D(left.Player.X), 0.001, "left wall band stops the player at 32 + 24 = 56");
        Hold(left, -1f, 0f, 300);
        Check.Close(56.0, N.D(left.Player.X), 0.001, "hugging the left band 300 more ticks never tunnels");

        var right = new RoguelikeRun(StreetStallVariant("col_right_car"), DefaultCombat(), 5005);
        Hold(right, 1f, 0f, 300);
        double stopX = N.D(right.Player.X);
        Assert.True(stopX < 648.0, "player stopped before the car body at x = 648");
        for (int i = 0; i < 300; i++)
        {
            right.Step(1f, 0f);
            AssertPlayerState(right);
            Assert.True(N.D(right.Player.X) <= stopX + 1e-3, "300 ticks pushing against the car never penetrate");
        }
    }

    // ---------- AC-1.8 / AC-IT6-8: boss dash stops at building / car / wall band + corridor truncation ----------

    private static CombatConfig DashCombat(string name)
    {
        return TestConfig.LoadVariant(name, root =>
        {
            root["player"]!["maxHp"] = 9999;
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var dash1 = DashAttack(100, 320, 5000);
            var dash2 = DashAttack(100, 320, 5000);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray(dash1));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray(dash2));
        });
    }

    [Fact]
    public void Collision_BossDash_StopsAtBuilding_EndsDash_AndCorridorTruncated()
    {
        var cfg = RogueTestKit.BossRoomVariant("col_dash_building", "room.c1_boss", root => RogueTestKit.SetPistol(root, knockback: 0));
        var run = new RoguelikeRun(cfg, DashCombat("col_dash_building_combat"), 6001);
        run.Step(0f, 0f); // tick 1: boss spawns at (480, 135)
        var boss = run.Enemies.Single();
        Check.Close(480.0, N.D(boss.X), 0.001, "boss spawns at x = 480");
        Check.Close(135.0, N.D(boss.Y), 0.001, "boss spawns at y = 135");
        PlacePlayer(run, 420f, 135f);
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Telegraph, 30, "dash telegraph");
        float lockX = boss.BossLockDirX;
        float lockY = boss.BossLockDirY;
        double lockGoalDx = run.Player.X - boss.X;
        double lockGoalDy = run.Player.Y - boss.Y;
        double lockGoalLen = Math.Sqrt((lockGoalDx * lockGoalDx) + (lockGoalDy * lockGoalDy));
        Check.Close(lockGoalDx / lockGoalLen, lockX, 1e-4, "dash locked direction x = boss -> player");
        Check.Close(lockGoalDy / lockGoalLen, lockY, 1e-4, "dash locked direction y = boss -> player");
        Assert.True(lockX < -0.999, "dash locks straight left toward the player");
        float lockPosX = boss.X;
        float lockPosY = boss.Y;
        const float cfgLength = 320f * 5000 / 1000f; // 1600 px, far beyond the building

        // Building 03 body: (292, 49, 64, 64) -> corner (356, 113); corridor is truncated to the tangent.
        float dy = lockPosY - 113f;
        float expectedTouchX = 356f + MathF.Sqrt(48f * 48f - dy * dy);
        float corridor = run.Layout.ClearTravelDistance(lockPosX, lockPosY, lockX, lockY, RoomLayout.BossRadius, cfgLength);
        Check.Close(lockPosX - expectedTouchX, corridor, 0.05, "warning corridor truncated to the building body distance");
        Assert.True(corridor < cfgLength && corridor < lockPosX - 32f, "corridor is much shorter than the dash length");

        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Dash, 20, "dash release");
        RogueTestKit.StepUntil(run, () => boss.BossState != BossAttackState.Dash, 40, "dash stops on the building");
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossDashRemainingMs);
        Assert.Equal(100, boss.BossIntervalRemainingMs);
        Assert.Null(boss.BossCurrentAttack);
        Assert.Equal(0, boss.BossAttackIndex);
        Check.Close(expectedTouchX, N.D(boss.X), 0.05, "boss stops at the building body boundary (circle tangent)");
        Check.Close(lockPosY, N.D(boss.Y), 0.05, "straight dash keeps y");
        Assert.False(run.Layout.CircleBlocked(boss.X, boss.Y, 48f - 0.05f));
        Check.Close(48.0, run.Layout.DistanceToNearestObstacle(boss.X, boss.Y), 0.05, "boss circle tangent to the obstacle");
    }

    [Fact]
    public void Collision_BossDash_StopsAtCar_EndsDash_AndCorridorTruncated()
    {
        var cfg = RogueTestKit.BossRoomVariant("col_dash_car", "room.c1_boss", root => RogueTestKit.SetPistol(root, knockback: 0));
        var run = new RoguelikeRun(cfg, DashCombat("col_dash_car_combat"), 6002);
        run.Step(0f, 0f);
        var boss = run.Enemies.Single();
        PlaceEnemy(boss, 580f, 300f);
        PlacePlayer(run, 660f, 320f);
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Telegraph, 30, "dash telegraph");
        float lockX = boss.BossLockDirX;
        float lockY = boss.BossLockDirY;
        float lockPosX = boss.X;
        float lockPosY = boss.Y;
        const float cfgLength = 320f * 5000 / 1000f;

        var layout = run.Layout;
        float corridor = layout.ClearTravelDistance(lockPosX, lockPosY, lockX, lockY, RoomLayout.BossRadius, cfgLength);
        Assert.InRange(corridor, 1f, 100f);
        Assert.True(corridor < cfgLength, "warning corridor truncated by the car");
        float endX = lockPosX + lockX * corridor;
        float endY = lockPosY + lockY * corridor;
        Assert.False(layout.CircleBlocked(endX, endY, 48f - 0.05f));
        Check.Close(48.0, layout.DistanceToNearestObstacle(endX, endY), 0.05, "corridor ends tangent to the car body");

        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Dash, 20, "dash release");
        RogueTestKit.StepUntil(run, () => boss.BossState != BossAttackState.Dash, 40, "dash stops on the car");
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossDashRemainingMs);
        Assert.Equal(100, boss.BossIntervalRemainingMs);
        Assert.Null(boss.BossCurrentAttack);
        Assert.False(layout.CircleBlocked(boss.X, boss.Y, 48f - 0.05f));
        // The dash tick resolves X against the car boundary and then slides up to one step along Y, so the
        // final circle is just outside the car (48 .. 48 + one 6.4 px step).
        double finalDistance = layout.DistanceToNearestObstacle(boss.X, boss.Y);
        Assert.InRange(finalDistance, 48.0 - 0.05, 48.0 + 6.4 + 0.1);
        double travel = (N.D(boss.X) - lockPosX) * lockX + (N.D(boss.Y) - lockPosY) * lockY;
        Assert.InRange(travel, corridor - 7.6, corridor + 2.0);
    }

    [Fact]
    public void Collision_DashCorridor_TruncatesAtWallBands()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();
        var subway = RoomLayout.Create(cfg.Rooms.Single(r => r.Id == "room.c2_boss"), "subway", cfg.Merchant.X, cfg.Merchant.Y);
        // From the boss entry point (480, 135): bottom band top y = 512, circle radius 48 -> contact y = 464.
        Check.Close(464.0 - 135.0, subway.ClearTravelDistance(480f, 135f, 0f, 1f, 48f, 1000f), 0.01, "bottom wall band truncates");
        Check.Close(880.0 - 480.0, subway.ClearTravelDistance(480f, 270f, 1f, 0f, 48f, 1000f), 0.01, "right wall band truncates");
        Check.Close(135.0 - 80.0, subway.ClearTravelDistance(480f, 135f, 0f, -1f, 48f, 1000f), 0.01, "top wall band truncates");
        Check.Close(32.0, subway.ClearTravelDistance(480f, 135f, 0f, 1f, 48f, 32f), 0.001, "dash length caps the corridor");

        var street = RoomLayout.Create(cfg.Rooms.Single(r => r.Id == "room.c1_boss"), "street", cfg.Merchant.X, cfg.Merchant.Y);
        float corner = MathF.Sqrt(48f * 48f - 22f * 22f);
        Check.Close(480f - (356f + corner), street.ClearTravelDistance(480f, 135f, -1f, 0f, 48f, 1000f), 0.05, "building body truncates");
    }

    // ---------- AC-1.9 / AC-IT6-9: summon legal points & skip ----------

    [Fact]
    public void Collision_Summon_NearBuilding_SearchesLegalPoints()
    {
        var cfg = RogueTestKit.BossRoomVariant("col_summon_building", "room.c1_boss", root => RogueTestKit.SetPistol(root, damage: 1, knockback: 0));
        var combat = TestConfig.LoadVariant("col_summon_building_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var summon = SummonAttack(100, "enemy.b", 4);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)summon.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)summon.DeepClone()));
        });
        var run = new RoguelikeRun(cfg, combat, 7001);
        run.Step(0f, 0f);
        var boss = run.Enemies.Single();
        PlaceEnemy(boss, 490f, 135f); // right next to building 05 body (x 544..640, y 47..143)
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Telegraph, 30, "summon telegraph");
        float tx = boss.X;
        float ty = boss.Y;
        var layout = run.Layout;
        Assert.True(layout.CircleBlocked(tx + 48f, ty, 24f), "nominal right 48 point is too close to building 05");
        Assert.Empty(run.LastSummonPoints); // nothing landed yet

        RogueTestKit.StepUntil(run, () => run.Enemies.Count > 1, 40, "summon release");
        var points = run.LastSummonPoints;
        Assert.Equal(run.Enemies.Count - 1, points.Count);
        Assert.Equal(4, points.Count);
        for (int i = 0; i < points.Count; i++)
        {
            Assert.False(layout.CircleBlocked(points[i].X, points[i].Y, 24f), $"summon point {i} must be clear of obstacles");
            Assert.True(layout.DistanceToNearestObstacle(points[i].X, points[i].Y) >= 24f - 1e-3f, $"summon point {i} distance >= 24");
            var summon = run.Enemies[1 + i];
            Assert.Equal("enemy.b", summon.Id);
            // The same tick's chase moves a summon at most 0.9 px (enemy.b 45 px/s).
            Check.Close(points[i].X, N.D(summon.X), 1.0, $"summon {i} spawned at the legal point x");
            Check.Close(points[i].Y, N.D(summon.Y), 1.0, $"summon {i} spawned at the legal point y");
        }

        Check.Close(tx - 48f, points[0].X, 0.01, "first summon takes the legal left 48 candidate");
        Assert.Equal(ty, points[0].Y, 3);
        Assert.True(points[1].X > tx + 48f, "second summon searched outward past the blocked nominal right 48 point");
    }

    [Fact]
    public void Collision_Summon_BlockedBothSides_SkipsThatSummon()
    {
        // Synthetic layout: two solid halves cover the whole map, so no summon candidate is ever legal.
        var synthetic = new RoomLayout(
            new[]
            {
                new Obstacle(0, 0, 480, 540, ObstacleKind.Wall, 0, 0),
                new Obstacle(480, 0, 480, 540, ObstacleKind.Wall, 1, 0),
            },
            Array.Empty<RoomPoint>());
        Assert.Null(RoomLayout.FindSummonPoint(synthetic.Obstacles, 480f, 270f, 0, Array.Empty<RoomPoint>()));
        Assert.Empty(synthetic.FindSummonPoints(480f, 270f, 3));

        var cfg = RogueTestKit.BossRoomVariant("col_summon_skip", "room.c1_boss", root => RogueTestKit.SetPistol(root, damage: 1, knockback: 0));
        var combat = TestConfig.LoadVariant("col_summon_skip_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var summon = SummonAttack(100, "enemy.b", 2);
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 1, new JsonArray((JsonObject)summon.DeepClone()));
            RogueTestKit.SetBossAttacks(root, "enemy.boss_c1", 2, new JsonArray((JsonObject)summon.DeepClone()));
        });
        var run = new RoguelikeRun(cfg, combat, 7002);
        run.Step(0f, 0f);
        var boss = run.Enemies.Single();
        SetLayout(run, synthetic); // every landing point on either side is illegal
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Telegraph, 30, "summon telegraph");
        Assert.Equal("summon", boss.BossCurrentAttack!.Type);
        Assert.Empty(run.PreviewSummonPoints(boss));

        int guard = 0;
        while (boss.BossState == BossAttackState.Telegraph && guard++ < 20)
        {
            run.Step(0f, 0f);
        }

        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Single(run.Enemies); // the boss only: both summons were skipped
        Assert.Empty(run.LastSummonPoints);
    }

    [Fact]
    public void Collision_SummonSearch_PrefersSameSide_ThenOtherSide_AndSkipsOccupied()
    {
        // Everything left of x = 432 is blocked: left candidates at the boss's y are illegal.
        var obstacles = new[] { new Obstacle(0, 0, 432, 540, ObstacleKind.Wall, 0, 0) };
        var p0 = RoomLayout.FindSummonPoint(obstacles, 480f, 270f, 0, Array.Empty<RoomPoint>());
        Assert.NotNull(p0);
        Check.Close(528f, p0!.Value.X, 0.001, "summon 0 falls through to the other side (right 48)");
        Check.Close(270f, p0.Value.Y, 0.001, "summon keeps the boss y");

        var occupied = new List<RoomPoint> { p0.Value };
        var p1 = RoomLayout.FindSummonPoint(obstacles, 480f, 270f, 1, occupied);
        Assert.NotNull(p1);
        Check.Close(576f, p1!.Value.X, 0.001, "summon 1 searches outward on its own side past the occupied point");

        occupied.Add(p1.Value);
        var p2 = RoomLayout.FindSummonPoint(obstacles, 480f, 270f, 2, occupied);
        Assert.NotNull(p2);
        Check.Close(624f, p2!.Value.X, 0.001, "summon 2 skips occupied points on both sides");

        // Same-side outward search: right 48 blocked by a small rect, right 96 is legal.
        var small = new[] { new Obstacle(504, 200, 40, 140, ObstacleKind.Wall, 0, 0) };
        var p = RoomLayout.FindSummonPoint(small, 480f, 270f, 1, Array.Empty<RoomPoint>());
        Assert.NotNull(p);
        Check.Close(576f, p!.Value.X, 0.001, "nominal right 48 illegal -> same-side right 96");
    }
}
