using System.Globalization;
using System.Reflection;
using System.Text.Json.Nodes;
using Core.Combat;
using Core.Config;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>
/// Chapter-end boss rules (docs/design/roguelike-core.md 4.10 / RG-17~RG-29 / EX-16~22 / AC-B2~B5).
/// Boss rooms are reached via RogueTestKit.BossRoomVariant (chapter 1 = one boss room).
/// </summary>
public class BossTests
{
    private static CombatConfig DefaultCombat() => TestConfig.LoadDefault();

    private static EnemyState BossOf(RoguelikeRun run) => run.Enemies.First(e => e.IsBoss);

    private static void Step(RoguelikeRun run, int ticks, float mx = 0f, float my = 0f)
    {
        for (int i = 0; i < ticks; i++)
        {
            run.Step(mx, my);
        }
    }

    private static void PlacePlayer(RoguelikeRun run, float x, float y)
    {
        var type = run.Player.GetType();
        type.GetProperty("X", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!.SetValue(run.Player, x);
        type.GetProperty("Y", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!.SetValue(run.Player, y);
    }

    private static JsonObject Fan(int telegraphMs, int count, int spreadDeg, int bulletSpeed, int bulletDamage) => new()
    {
        ["type"] = "fan",
        ["telegraphMs"] = telegraphMs,
        ["count"] = count,
        ["spreadDeg"] = spreadDeg,
        ["bulletSpeed"] = bulletSpeed,
        ["bulletDamage"] = bulletDamage,
    };

    private static JsonObject Ring(int telegraphMs, int count, int bulletSpeed, int bulletDamage) => new()
    {
        ["type"] = "ring",
        ["telegraphMs"] = telegraphMs,
        ["count"] = count,
        ["bulletSpeed"] = bulletSpeed,
        ["bulletDamage"] = bulletDamage,
    };

    private static JsonObject Dash(int telegraphMs, int dashSpeed, int dashDurationMs) => new()
    {
        ["type"] = "dash",
        ["telegraphMs"] = telegraphMs,
        ["dashSpeed"] = dashSpeed,
        ["dashDurationMs"] = dashDurationMs,
    };

    private static JsonObject Summon(int telegraphMs, string enemyId, int count) => new()
    {
        ["type"] = "summon",
        ["telegraphMs"] = telegraphMs,
        ["summonEnemyId"] = enemyId,
        ["summonCount"] = count,
    };

    private static void SetAttackList(JsonObject combatRoot, string enemyId, int phase, params JsonObject[] attacks)
    {
        var list = new JsonArray();
        foreach (var attack in attacks)
        {
            list.Add(attack);
        }

        RogueTestKit.SetBossAttacks(combatRoot, enemyId, phase, list);
    }

    // ---------- AC-B2: entry / clear / exit / chapter 2 / win ----------

    [Fact]
    public void Boss_B2_Entry_Spawn_Clear_Door_Chapter2_AndWin()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("boss_b2", root =>
        {
            var chapters = root["chapters"]!.AsArray();
            chapters[0]!.AsObject()["roomIds"] = new JsonArray("room.c1_r1", "room.c1_boss");
            chapters[1]!.AsObject()["roomIds"] = new JsonArray("room.c2_shop", "room.c2_boss");
            RogueTestKit.FastBattle(root, "room.c1_r1", exitX: 900, exitY: 270);
            RogueTestKit.SetPistol(root, damage: 1500, knockback: 0); // one-shot 900 / 1500 hp bosses
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 1101);

        // Clear the first room and walk through its exit into room.c1_boss.
        RogueTestKit.StepUntil(run, () => run.RoomCleared, 3000, "room.c1_r1 cleared");
        RogueTestKit.WalkOutOfRoom(run, "enter room.c1_boss");
        Assert.Equal("room.c1_boss", run.CurrentRoomId);
        Assert.Empty(run.Enemies); // the boss is not present before the first tick in the room

        run.Step(0f, 0f); // first tick in the boss room
        Assert.Single(run.Enemies);
        var boss1 = run.Enemies[0];
        Assert.Equal("enemy.boss_c1", boss1.Id);
        Assert.True(boss1.IsBoss);
        Check.Close(480.0, N.D(boss1.X), 0.001, "boss c1 spawn x");
        Check.Close(135.0, N.D(boss1.Y), 0.001, "boss c1 spawn y");
        Assert.Equal(900, boss1.MaxHp);
        Assert.Equal(900, boss1.Hp);
        Assert.Equal(1, boss1.BossPhase);
        Assert.Equal(BossAttackState.Interval, boss1.BossState);
        Assert.Equal(0, boss1.BossAttackIndex);

        var entryEvents = run.DrainEvents();
        Assert.Single(entryEvents.OfType<BossEnteredEvent>());
        Assert.Contains(entryEvents, e => e is BossEnteredEvent be && be.EnemyId == "enemy.boss_c1");
        Assert.Contains(entryEvents, e => e is RoomEnteredEvent re && re.RoomId == "room.c1_boss");

        // Kill boss c1: room clears, door opens, rewards settle (40 xp / 50 gold).
        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "boss c1 dies");
        Assert.True(run.RoomCleared);
        Assert.Empty(run.Enemies);
        Assert.Equal("room.c1_boss", run.CurrentRoomId);

        // Exit of the chapter boss leads to chapter 2 room 0 (street layout: walk around the car row).
        RogueTestKit.WalkOutOfRoom(run, "enter chapter 2");
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.Equal(1, run.ChapterIndex);
        Assert.Equal(0, run.RoomIndex);
        Assert.Equal("chapter.2", run.CurrentChapterId);
        Assert.Equal("room.c2_shop", run.CurrentRoomId);

        // Shop exit leads to chapter 2's final boss room.
        RogueTestKit.StepUntil(run, () => run.CurrentRoomId == "room.c2_boss", 600, "enter room.c2_boss", mx: 1f);
        Assert.Empty(run.Enemies);
        run.Step(0f, 0f);
        Assert.Single(run.Enemies);
        var boss2 = run.Enemies[0];
        Assert.Equal("enemy.boss_c2", boss2.Id);
        Check.Close(480.0, N.D(boss2.X), 0.001, "boss c2 spawn x");
        Check.Close(135.0, N.D(boss2.Y), 0.001, "boss c2 spawn y");
        Assert.Equal(1500, boss2.MaxHp);
        Assert.Equal(1500, boss2.Hp);

        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "boss c2 dies");
        Assert.Contains(run.DrainEvents(), e => e is BossKilledEvent bk && bk.EnemyId == "enemy.boss_c2");

        // Exiting the final chapter boss ends the run with Won.
        RogueTestKit.StepUntil(run, () => run.IsFinished, 600, "leave final boss exit", mx: 1f);
        Assert.Equal(RunOutcome.Won, run.Outcome);
        Assert.Contains(run.DrainEvents(), e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Won);
    }

    // ---------- AC-B3: failure / death priority ----------

    [Fact]
    public void Boss_B3_PlayerHpZero_Loses()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_b3_lost", "room.c1_boss");
        var combat = TestConfig.LoadVariant("boss_b3_lost_combat", root =>
        {
            root["player"]!["maxHp"] = 5;
        });
        var run = new RoguelikeRun(cfg, combat, 1102);

        RogueTestKit.StepUntil(run, () => run.IsFinished, 3000, "player dies in the boss room", my: -1f);
        Assert.Equal(RunOutcome.Lost, run.Outcome);
        Assert.Equal(0, (int)N.D(run.Player.Hp));
        Assert.Contains(run.DrainEvents(), e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Lost);
    }

    [Fact]
    public void Boss_B3_SameTick_PlayerDeath_And_BossDeath_Loses()
    {
        // Fan locks straight down at the player, bulletSpeed 999 hits the 5-hp player on the same
        // tick (17) that the 900-damage bullet kills the 900-hp boss: death takes priority (EX-19).
        var cfg = RogueTestKit.BossRoomVariant("boss_b3_both", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 900, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_b3_both_combat", root =>
        {
            root["player"]!["maxHp"] = 5;
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["speed"] = 1; // slow chase keeps both bullets aligned on tick 17
            boss["boss"]!["attackIntervalMs"] = 100;
            var fan = Fan(100, 1, 0, 999, 5);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)fan.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, fan);
        });
        var run = new RoguelikeRun(cfg, combat, 1103);

        RogueTestKit.StepUntil(run, () => run.IsFinished, 200, "player and boss die on the same tick");
        Assert.Equal(RunOutcome.Lost, run.Outcome);
        Assert.Equal(0, (int)N.D(run.Player.Hp));
        Assert.Equal(1, run.Kills); // the boss did die on the same tick
        Assert.False(run.RoomCleared); // death priority: room clear is not evaluated
        Assert.False(run.DoorOpen);
        var events = run.DrainEvents();
        Assert.Contains(events, e => e is BossKilledEvent);
        Assert.Contains(events, e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Lost);
        Assert.DoesNotContain(events, e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Won);
    }

    // ---------- AC-B4: phase 2 ----------

    [Fact]
    public void Boss_B4_Phase2_EntersSameTickAtThreshold_AndSwitchesToPhase2Sequence()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_b4_phase", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 200, knockback: 0); // 900 -> 700 -> 500 -> 300 (<= 450, > 0) on hit 3
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 1104);

        RogueTestKit.StepUntil(run, () => run.Enemies.Count > 0 && run.Enemies[0].BossPhase == 2, 200, "phase 2");
        var boss = BossOf(run);
        Assert.Equal(2, boss.BossPhase);
        Assert.Equal(300, boss.Hp); // floor(900 * 50 / 100) = 450 threshold, still alive
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossAttackIndex);
        var events = run.DrainEvents();
        Assert.Single(events.OfType<BossPhaseChangedEvent>());
        Assert.Contains(events, e => e is BossPhaseChangedEvent pc && pc.EnemyId == "enemy.boss_c1" && pc.Phase == 2);

        // Next telegraph must come from phase2Attacks[0] (fan 400 ms / 7 pellets, not phase1's 500 / 5).
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Telegraph, 200, "phase 2 telegraph");
        Assert.Equal(0, boss.BossAttackIndex);
        Assert.Equal("fan", boss.BossCurrentAttack!.Type);
        Assert.Equal(400, boss.BossCurrentAttack.TelegraphMs);
        Assert.Equal(7, boss.BossCurrentAttack.Count);
    }

    [Fact]
    public void Boss_B4_LethalSingleHit_SkipsPhase2()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_b4_lethal", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 900, knockback: 0); // 900 -> 0 in one hit (EX-18)
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 1105);

        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "boss dies from one lethal hit");
        var events = run.DrainEvents();
        Assert.DoesNotContain(events, e => e is BossPhaseChangedEvent);
        Assert.Single(events.OfType<BossKilledEvent>());
        Assert.Contains(events, e => e is EnemyKilledEvent ek && ek.EnemyId == "enemy.boss_c1" && ek.Xp == 40 && ek.Gold == 50);
        Assert.Equal(50, run.Gold);
        Assert.Equal(3, run.Level); // 40 xp: 10 + 15 consumed, 15 left
        Assert.Equal(15, run.Xp);
    }

    [Fact]
    public void Boss_EX17_PhaseSwitchMidTelegraph_DoesNotInterrupt_ThenIndexResets()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_ex17", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 270, knockback: 0); // 900 -> 630 -> 360 (<= 450) -> 90 -> 0
        });
        var combat = TestConfig.LoadVariant("boss_ex17_combat", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 400;
        });
        var run = new RoguelikeRun(cfg, combat, 1106);

        // First hit leaves 630 (> 450); second hit (during the phase-1 fan telegraph) enters phase 2.
        RogueTestKit.StepUntil(run, () => run.Enemies.Count > 0 && run.Enemies[0].BossPhase == 2, 200, "phase 2 mid telegraph");
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(360, boss.Hp);
        Assert.Equal(500, boss.BossCurrentAttack!.TelegraphMs);
        Assert.Equal(5, boss.BossCurrentAttack.Count); // still the phase-1 fan

        // The phase-1 attack completes with its own config (5 pellets), then index resets to 0.
        RogueTestKit.StepUntil(run, () => run.EnemyBullets.Count > 0, 100, "phase-1 fan releases");
        Assert.Equal(5, run.EnemyBullets.Count);
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossAttackIndex);
        Assert.Null(boss.BossCurrentAttack);

        // The following telegraph comes from phase2Attacks[0] (fan 400 ms / 7 pellets).
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Telegraph, 100, "phase 2 telegraph");
        Assert.Equal(0, boss.BossAttackIndex);
        Assert.Equal(400, boss.BossCurrentAttack!.TelegraphMs);
        Assert.Equal(7, boss.BossCurrentAttack.Count);
    }

    // ---------- AC-B5: restart ----------

    [Fact]
    public void Boss_B5_RestartAfterLoss_ResetsPhaseIndexEnemiesAndEnemyBullets()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("boss_b5_loss", root =>
        {
            var chapters = root["chapters"]!.AsArray();
            chapters[0]!.AsObject()["roomIds"] = new JsonArray("room.c1_shop", "room.c2_boss");
            RogueTestKit.SetPistol(root, damage: 300, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_b5_loss_combat", root =>
        {
            root["player"]!["maxHp"] = 15;
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c2");
            boss["maxHp"] = 5000;
            boss["boss"]!["phase2HpPercent"] = 90;
            boss["boss"]!["attackIntervalMs"] = 100;
            SetAttackList(root, "enemy.boss_c2", 1, Ring(100, 12, 150, 10), Summon(100, "enemy.b", 2));
            SetAttackList(root, "enemy.boss_c2", 2, Ring(100, 12, 170, 8), Summon(100, "enemy.b", 2));
        });
        var run = new RoguelikeRun(cfg, combat, 1107);

        // Walk through the shop into the chapter-1 boss room (RoomIndex 1).
        RogueTestKit.StepUntil(run, () => run.CurrentRoomId == "room.c2_boss", 600, "enter boss room", mx: 1f);
        Assert.Equal(1, run.RoomIndex);

        // Die while boss is in phase 2 with summons alive and enemy bullets in flight.
        RogueTestKit.StepUntil(run, () => run.IsFinished, 600, "player dies in boss room");
        Assert.Equal(RunOutcome.Lost, run.Outcome);
        Assert.Equal(1, run.RoomIndex);
        var boss = BossOf(run);
        Assert.Equal(2, boss.BossPhase);
        Assert.Contains(run.Enemies, e => e.Id == "enemy.b");
        Assert.NotEmpty(run.EnemyBullets);

        Assert.True(run.Restart());
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.Equal(0, run.ChapterIndex);
        Assert.Equal(0, run.RoomIndex);
        Assert.Equal("chapter.1", run.CurrentChapterId);
        Assert.Equal("room.c1_shop", run.CurrentRoomId); // chapters[0].roomIds[0]
        Assert.Equal(0, run.ElapsedMs);
        Assert.Empty(run.Enemies);
        Assert.Empty(run.EnemyBullets);

        // Re-enter the boss room: a fresh boss starts at phase 1, index 0, no summons, no bullets.
        RogueTestKit.StepUntil(run, () => run.CurrentRoomId == "room.c2_boss", 600, "enter boss room again", mx: 1f);
        Assert.Empty(run.Enemies);
        Assert.Empty(run.EnemyBullets);
        run.Step(0f, 0f);
        Assert.Single(run.Enemies);
        var fresh = BossOf(run);
        Assert.Equal("enemy.boss_c2", fresh.Id);
        Assert.Equal(1, fresh.BossPhase);
        Assert.Equal(BossAttackState.Interval, fresh.BossState);
        Assert.Equal(0, fresh.BossAttackIndex);
        Assert.Equal(100, fresh.BossIntervalRemainingMs);
        Assert.Empty(run.EnemyBullets);
    }

    [Fact]
    public void Boss_B5_RestartAfterWin_ResetsToFirstRoom()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("boss_b5_win", root =>
        {
            var chapters = root["chapters"]!.AsArray();
            chapters[0]!.AsObject()["roomIds"] = new JsonArray("room.c1_boss");
            chapters[1]!.AsObject()["roomIds"] = new JsonArray("room.c2_boss");
            RogueTestKit.SetPistol(root, damage: 1500, knockback: 0);
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 1108);

        RogueTestKit.StepUntil(run, () => run.CurrentRoomId == "room.c1_boss", 10, "start in c1 boss");
        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "boss 1 dies");
        RogueTestKit.WalkOutOfRoom(run, "enter chapter 2");
        Assert.Equal(1, run.ChapterIndex);
        Assert.Equal("room.c2_boss", run.CurrentRoomId);
        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "boss 2 dies");
        RogueTestKit.StepUntil(run, () => run.IsFinished, 600, "leave final exit", mx: 1f);
        Assert.Equal(RunOutcome.Won, run.Outcome);

        Assert.True(run.Restart());
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.Equal(0, run.ChapterIndex);
        Assert.Equal(0, run.RoomIndex);
        Assert.Equal("room.c1_boss", run.CurrentRoomId); // chapters[0].roomIds[0]
        Assert.Empty(run.Enemies);
        Assert.Empty(run.EnemyBullets);

        run.Step(0f, 0f);
        Assert.Single(run.Enemies);
        var fresh = BossOf(run);
        Assert.Equal("enemy.boss_c1", fresh.Id);
        Assert.Equal(1, fresh.BossPhase);
        Assert.Equal(0, fresh.BossAttackIndex);
        Assert.Equal(BossAttackState.Interval, fresh.BossState);
    }

    // ---------- RG-23 / RG-24: attack cycle timing ----------

    [Fact]
    public void Boss_RG23_AttackCycle_EntryWait_Telegraph_Release_Interval_InFixedOrder()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg23", "room.c1_boss");
        var combat = TestConfig.LoadVariant("boss_rg23_combat", root =>
        {
            root["weapon"]!["damage"] = 10;
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 200;
            SetAttackList(root, "enemy.boss_c1", 1, Fan(100, 1, 0, 150, 5), Ring(200, 4, 150, 5));
            SetAttackList(root, "enemy.boss_c1", 2, Ring(100, 4, 150, 5));
        });
        var run = new RoguelikeRun(cfg, combat, 1110);

        run.Step(0f, 0f); // tick 1: boss spawns at the end of the tick, interval timer untouched
        Assert.Single(run.Enemies);
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(200, boss.BossIntervalRemainingMs);
        Assert.Equal(0, boss.BossAttackIndex);

        Step(run, 9); // ticks 2..10: entry wait 200 ms = 10 ticks
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(20, boss.BossIntervalRemainingMs);

        run.Step(0f, 0f); // tick 11: entry wait ends -> attack 0 telegraph begins
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(0, boss.BossAttackIndex);
        Assert.Equal("fan", boss.BossCurrentAttack!.Type);
        Assert.Equal(100, boss.BossTelegraphRemainingMs);

        Step(run, 4); // ticks 12..15: telegraph 100 ms = 5 ticks
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(20, boss.BossTelegraphRemainingMs);
        Assert.Empty(run.EnemyBullets);

        run.Step(0f, 0f); // tick 16: release fan (1 pellet), then interval
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Null(boss.BossCurrentAttack);
        Assert.Equal(1, boss.BossAttackIndex);
        Assert.Equal(200, boss.BossIntervalRemainingMs);
        Assert.Single(run.EnemyBullets);

        Step(run, 9); // ticks 17..25: interval 200 ms = 10 ticks
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(20, boss.BossIntervalRemainingMs);

        run.Step(0f, 0f); // tick 26: attack 1 telegraph (ring 200 ms)
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(1, boss.BossAttackIndex);
        Assert.Equal("ring", boss.BossCurrentAttack!.Type);
        Assert.Equal(200, boss.BossTelegraphRemainingMs);

        Step(run, 9); // ticks 27..35: telegraph 200 ms = 10 ticks
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(20, boss.BossTelegraphRemainingMs);

        run.Step(0f, 0f); // tick 36: release ring (4 pellets), index wraps to 0
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossAttackIndex);
        Assert.Null(boss.BossCurrentAttack);
        Assert.Equal(5, run.EnemyBullets.Count);
    }

    // ---------- AC-1.6: four attack types ----------

    [Fact]
    public void Boss_AttackFan_LocksDirectionAtTelegraphStart_AndEvenlySpacesPellets()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_fan", "room.c1_boss");
        var combat = TestConfig.LoadVariant("boss_fan_combat", root =>
        {
            root["weapon"]!["damage"] = 10;
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 100;
            var fan = Fan(100, 5, 60, 180, 8);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)fan.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, fan);
        });
        var run = new RoguelikeRun(cfg, combat, 1120);

        run.Step(0f, 0f); // tick 1 spawn
        Step(run, 4); // ticks 2..5 interval
        run.Step(0f, 0f); // tick 6: telegraph starts, locks boss -> player (straight down)
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        float lockX = boss.BossLockDirX;
        float lockY = boss.BossLockDirY;
        double fanDx = run.Player.X - boss.X;
        double fanDy = run.Player.Y - boss.Y;
        double fanLen = Math.Sqrt((fanDx * fanDx) + (fanDy * fanDy));
        Check.Close(fanDx / fanLen, lockX, 1e-4, "fan lock dir x = boss -> player");
        Check.Close(fanDy / fanLen, lockY, 1e-4, "fan lock dir y = boss -> player");
        Assert.True(lockY > 0.999, "fan locks straight down toward the player below");

        // Player sidesteps during the remaining telegraph ticks: the locked direction must not follow.
        Step(run, 4, mx: 1f); // ticks 7..10
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Check.Close(lockX, N.D(boss.BossLockDirX), 1e-6, "fan lock dir x unchanged by player movement");
        Check.Close(lockY, N.D(boss.BossLockDirY), 1e-6, "fan lock dir y unchanged by player movement");

        double bossX = N.D(boss.X);
        double bossY = N.D(boss.Y);
        run.Step(0f, 0f); // tick 11: release 5 pellets
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(5, run.EnemyBullets.Count);
        for (int i = 0; i < 5; i++)
        {
            var bullet = run.EnemyBullets[i];
            Check.Close(bossX, N.D(bullet.X), 0.001, "fan pellet spawn x");
            Check.Close(bossY, N.D(bullet.Y), 0.001, "fan pellet spawn y");
            Assert.Equal(180, bullet.Speed);
            Assert.Equal(8, bullet.Damage);

            double dot = bullet.DirX * lockX + bullet.DirY * lockY;
            double cross = lockX * bullet.DirY - lockY * bullet.DirX;
            double angleDeg = Math.Atan2(cross, dot) * 180.0 / Math.PI;
            double expected = -30.0 + 60.0 * i / 4.0; // -spreadDeg/2 + spreadDeg * i / (count - 1)
            Check.Close(expected, angleDeg, 0.5, $"fan pellet {i} angle vs locked axis");
        }
    }

    [Fact]
    public void Boss_AttackFan_SinglePellet_FiresAlongLockedAxis()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_fan1", "room.c1_boss");
        var combat = TestConfig.LoadVariant("boss_fan1_combat", root =>
        {
            root["weapon"]!["damage"] = 10;
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 100;
            var fan = Fan(100, 1, 60, 180, 8);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)fan.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, fan);
        });
        var run = new RoguelikeRun(cfg, combat, 1121);

        run.Step(0f, 0f);
        Step(run, 4);
        run.Step(0f, 0f); // tick 6 telegraph
        var boss = BossOf(run);
        float lockX = boss.BossLockDirX;
        float lockY = boss.BossLockDirY;
        Step(run, 5); // ticks 7..11 -> release
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Single(run.EnemyBullets);
        var bullet = run.EnemyBullets[0];
        Check.Close(lockX, N.D(bullet.DirX), 1e-5, "single fan pellet dir x");
        Check.Close(lockY, N.D(bullet.DirY), 1e-5, "single fan pellet dir y");
    }

    [Fact]
    public void Boss_AttackRing_FirstPelletPlusX_ClockwiseEvenSpacing()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_ring", "room.c1_boss");
        var combat = TestConfig.LoadVariant("boss_ring_combat", root =>
        {
            root["weapon"]!["damage"] = 10;
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 100;
            var ring = Ring(100, 4, 150, 10);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)ring.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, ring);
        });
        var run = new RoguelikeRun(cfg, combat, 1122);

        run.Step(0f, 0f); // tick 1 spawn
        Step(run, 4); // ticks 2..5 interval
        run.Step(0f, 0f); // tick 6 telegraph
        Assert.Equal(BossAttackState.Telegraph, BossOf(run).BossState);
        Step(run, 4); // ticks 7..10 telegraph
        run.Step(0f, 0f); // tick 11 release 4 pellets
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(4, run.EnemyBullets.Count);

        double[] expectedX = { 1.0, 0.0, -1.0, 0.0 };
        double[] expectedY = { 0.0, 1.0, 0.0, -1.0 };
        for (int i = 0; i < 4; i++)
        {
            var bullet = run.EnemyBullets[i];
            Check.Close(expectedX[i], N.D(bullet.DirX), 1e-4, $"ring pellet {i} dir x (first +x, clockwise)");
            Check.Close(expectedY[i], N.D(bullet.DirY), 1e-4, $"ring pellet {i} dir y (first +x, clockwise)");
            Assert.Equal(150, bullet.Speed);
            Assert.Equal(10, bullet.Damage);
        }
    }

    [Fact]
    public void Boss_AttackDash_StopsDuringTelegraph_MovesLockedDirection_ThenIntervals()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_dash", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_dash_combat", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 100;
            var dash = Dash(100, 300, 200); // 10 ticks * 6 px = 60 px
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)dash.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, dash);
        });
        var run = new RoguelikeRun(cfg, combat, 1123);

        run.Step(0f, 0f); // tick 1 spawn
        Step(run, 4); // ticks 2..5 interval
        run.Step(0f, 0f); // tick 6 telegraph
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal("dash", boss.BossCurrentAttack!.Type);
        double dashDx = run.Player.X - boss.X;
        double dashDy = run.Player.Y - boss.Y;
        double dashLen = Math.Sqrt((dashDx * dashDx) + (dashDy * dashDy));
        Check.Close(dashDx / dashLen, boss.BossLockDirX, 1e-4, "dash lock x = boss -> player");
        Check.Close(dashDy / dashLen, boss.BossLockDirY, 1e-4, "dash lock y = boss -> player");
        Assert.True(boss.BossLockDirY > 0.999, "dash locks straight down toward the player below");
        double lockY = boss.BossLockDirY;
        double y0 = N.D(boss.Y);
        Assert.InRange(y0, 135.0, 135.0 + (4 * 0.7) + 0.01); // chased during the 4 interval ticks, then stopped for telegraph
        Assert.True(y0 > 135.0, "boss chased during the 4 interval ticks before the telegraph");

        Step(run, 4); // ticks 7..10: telegraph stop
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Check.Close(y0, N.D(boss.Y), 0.0001, "boss must not move during telegraph");

        run.Step(0f, 0f); // tick 11: dash begins, no movement yet
        Assert.Equal(BossAttackState.Dash, boss.BossState);
        Assert.Equal(200, boss.BossDashRemainingMs);
        Check.Close(y0, N.D(boss.Y), 0.0001, "dash release tick does not move yet");

        Step(run, 9); // ticks 12..20: 9 dash ticks * 6 px
        Assert.Equal(BossAttackState.Dash, boss.BossState);
        Assert.Equal(20, boss.BossDashRemainingMs);
        Check.Close(y0 + 54.0, N.D(boss.Y), 0.01, "dash moved 9 * dashSpeed * 20 ms");

        run.Step(0f, 0f); // tick 21: the 10th dash step (60 px total) ends the dash -> interval
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossDashRemainingMs);
        Assert.Equal(100, boss.BossIntervalRemainingMs);
        Assert.Null(boss.BossCurrentAttack);
        Assert.Equal(0, boss.BossAttackIndex);
        // Dash distance is 60 px along the locked direction; the same tick's MoveEnemies also applies one
        // interval chase step (up to 0.7 px, direction given by the grid waypoint).
        double dashEndY = y0 + (60.0 * lockY);
        Assert.InRange(N.D(boss.Y), dashEndY - 0.01, dashEndY + 0.7 + 0.01);
    }

    [Fact]
    public void Boss_EX21_Dash_StopsAtMapBoundary_AndIntervalsEarly()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_dash_ex21", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_dash_ex21_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 5000; // long entry wait: player reaches the bottom edge first
            var dash = Dash(100, 999, 5000);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)dash.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, dash);
        });
        var run = new RoguelikeRun(cfg, combat, 1124);

        // Player starts on the grid column x = 496 and walks down to the bottom wall band: stops at
        // y = 512 - 24 = 488; the boss chases straight down the same grid column and stops at y = 512 - 48 = 464.
        PlacePlayer(run, 496f, 270f);
        for (int i = 0; i < 200 && N.D(run.Player.Y) < 488.0; i++)
        {
            run.Step(0f, 1f);
        }

        Assert.Equal(488.0, N.D(run.Player.Y));
        RogueTestKit.StepUntil(
            run,
            () => run.Enemies.Count > 0 && run.Enemies[0].BossState == BossAttackState.Telegraph,
            500,
            "dash telegraph");
        var boss = BossOf(run);
        double telegraphDx = run.Player.X - boss.X;
        double telegraphDy = run.Player.Y - boss.Y;
        double telegraphLen = Math.Sqrt((telegraphDx * telegraphDx) + (telegraphDy * telegraphDy));
        Check.Close(telegraphDx / telegraphLen, boss.BossLockDirX, 1e-4, "dash locked direction x = boss -> player");
        Check.Close(telegraphDy / telegraphLen, boss.BossLockDirY, 1e-4, "dash locked direction y = boss -> player");
        Assert.True(boss.BossLockDirY > 0.99, "dash locked straight down toward the bottom-edge player");
        RogueTestKit.StepUntil(run, () => boss.BossState == BossAttackState.Dash, 20, "dash release");
        Assert.Equal(5000, boss.BossDashRemainingMs);
        Assert.True(N.D(boss.Y) < 464.0, "dash starts above the bottom wall band");

        int dashTicks = 0;
        while (boss.BossState == BossAttackState.Dash && dashTicks < 100)
        {
            run.Step(0f, 0f);
            dashTicks++;
            if (boss.BossState == BossAttackState.Dash)
            {
                Assert.True(N.D(boss.Y) < 464.0, "still dashing while above the bottom wall band");
                Assert.True(boss.BossDashRemainingMs > 0, "dash timer still running while dashing");
            }
        }

        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Check.Close(464.0, N.D(boss.Y), 0.0001, "dash stops exactly at the bottom wall band (512 - 48)");
        Assert.Equal(0, boss.BossDashRemainingMs);
        Assert.Equal(5000, boss.BossIntervalRemainingMs); // attackIntervalMs 5000: interval timer starts right away
        Assert.Null(boss.BossCurrentAttack);
        Assert.True(dashTicks < 250, "dash ended early, long before dashDurationMs = 5000 ms");

        run.Step(0f, 0f); // interval resumes (player is at the same spot, so no chase movement)
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Check.Close(464.0, N.D(boss.Y), 0.0001, "no residual dash movement after the bottom wall stop");
    }

    [Fact]
    public void Boss_AttackSummon_AlternatesSides48Px_WithRoomScaledRegularEnemies()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_summon", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_summon_combat", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 100;
            var summon = Summon(100, "enemy.b", 3);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)summon.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, summon);
        });
        var run = new RoguelikeRun(cfg, combat, 1125);

        run.Step(0f, 0f); // tick 1 spawn
        Step(run, 4); // ticks 2..5 interval
        run.Step(0f, 0f); // tick 6 telegraph
        Assert.Equal("summon", BossOf(run).BossCurrentAttack!.Type);
        Step(run, 4); // ticks 7..10 telegraph
        var bossBeforeRelease = BossOf(run);
        double spawnBossX = bossBeforeRelease.X;
        double spawnBossY = bossBeforeRelease.Y;
        run.Step(0f, 0f); // tick 11 release 3 summons
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Interval, boss.BossState);
        Assert.Equal(0, boss.BossAttackIndex);
        Assert.Equal(4, run.Enemies.Count); // boss + 3 summons

        // Summon candidates are relative to the boss position at release: left 48 (legal); right 48 is
        // blocked by building 05 body (x 544..640, y 47..143), so it searches rightward 96/144/192/240
        // (blocked) and lands at right 288; left 96 (legal).
        double[] expectedX = { spawnBossX - 48.0, spawnBossX + 288.0, spawnBossX - 96.0 };
        for (int i = 0; i < 3; i++)
        {
            var summon = run.Enemies[1 + i];
            Assert.Equal("enemy.b", summon.Id);
            Assert.False(summon.IsBoss);
            // Spawn point is the first legal candidate; the same tick's regular chase moves it at most 0.9 px.
            Check.Close(expectedX[i], N.D(summon.X), 1.0, $"summon {i} x");
            Check.Close(spawnBossY, N.D(summon.Y), 1.0, $"summon {i} y");
            Assert.Equal(50, summon.MaxHp); // enemy.b 50 * room hp 100%
            Assert.Equal(50, summon.Hp);
        }
    }

    [Fact]
    public void Boss_EX22_SummonSpawnPoints_UseLegalPoints_NotClampedIntoWalls()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_summon_ex22", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0); // boss 9999 hp survives the whole setup
        });
        var combat = TestConfig.LoadVariant("boss_summon_ex22_combat", root =>
        {
            root["player"]!["moveSpeed"] = 999; // reach the left wall within the boss's 5000 ms entry wait
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["speed"] = 999;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 5000;
            var summon = Summon(100, "enemy.b", 4);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)summon.DeepClone());
            SetAttackList(root, "enemy.boss_c1", 2, summon);
        });
        var run = new RoguelikeRun(cfg, combat, 1126);

        // Walk into the bottom lane and to the left wall band: the player stops at x = 32 + 24 = 56,
        // the fast boss chases into the bottom-left corner and stops at x = 32 + 48 = 80, y = 512 - 48 = 464.
        for (int i = 0; i < 80 && N.D(run.Player.Y) < 456.0; i++)
        {
            run.Step(0f, 1f);
        }

        for (int i = 0; i < 80 && N.D(run.Player.X) > 56.0; i++)
        {
            run.Step(-1f, 0f);
        }

        Assert.Equal(56.0, N.D(run.Player.X));
        RogueTestKit.StepUntil(run, () => run.Enemies.Count > 1, 500, "summons release at the left wall");

        var boss = BossOf(run);
        Check.Close(80.0, N.D(boss.X), 0.001, "boss stopped at the left wall band (32 + 48)");
        Check.Close(464.0, N.D(boss.Y), 0.001, "boss stopped at the bottom wall band (512 - 48)");
        Assert.Equal(5, run.Enemies.Count); // boss + 4 summons: every summon found a legal point
        var layout = run.Layout;
        Assert.DoesNotContain(run.Enemies, e => N.D(e.X) < 56.0); // never clamped into the wall band
        for (int i = 1; i < run.Enemies.Count; i++)
        {
            var summon = run.Enemies[i];
            Assert.Equal("enemy.b", summon.Id);
            // The same tick's chase moves a summon at most 0.9 px; it must still be clear of every obstacle.
            Assert.False(layout.CircleBlocked(summon.X, summon.Y, 24f), $"summon {i} must be outside obstacles");
            Assert.InRange(N.D(summon.X), 56.0, 904.0);
            Check.Close(N.D(boss.Y), N.D(summon.Y), 1.0, $"summon {i} keeps boss y");
        }
    }

    // ---------- AC-1.7: enemy bullets ----------

    [Fact]
    public void Boss_RG25_EnemyBullet_Moves20msPerTick_LeavesMap_NoCollisionWithPlayerBulletsOrEnemies()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg25", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_rg25_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var ring = Ring(100, 1, 150, 8); // single pellet to +x from the boss, far above the player
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)ring.DeepClone(), Ring(5000, 1, 1, 0));
            SetAttackList(root, "enemy.boss_c1", 2, ring);
        });
        var run = new RoguelikeRun(cfg, combat, 1130);

        RogueTestKit.StepUntil(run, () => run.EnemyBullets.Count == 1, 60, "enemy bullet spawned");
        var bullet = run.EnemyBullets[0];
        Assert.Equal(150, bullet.Speed);
        Assert.Equal(8, bullet.Damage);
        double x0 = N.D(bullet.X);
        double y0 = N.D(bullet.Y);

        run.Step(0f, 0f);
        Assert.Single(run.EnemyBullets);
        Check.Close(x0 + 3.0, N.D(run.EnemyBullets[0].X), 0.001, "enemy bullet moves bulletSpeed * 20 ms");
        Check.Close(y0, N.D(run.EnemyBullets[0].Y), 0.001, "enemy bullet keeps direction y");

        bool sawPlayerBullet = false;
        double lastX = N.D(run.EnemyBullets[0].X);
        int guard = 0;
        while (run.EnemyBullets.Count > 0 && guard++ < 400)
        {
            Assert.Single(run.EnemyBullets); // never collides with the boss / player bullets
            lastX = N.D(run.EnemyBullets[0].X);
            Check.Close(y0, N.D(run.EnemyBullets[0].Y), 0.001, "enemy bullet keeps y across the map");
            if (run.Bullets.Count > 0)
            {
                sawPlayerBullet = true;
            }

            run.Step(0f, 0f);
        }

        Assert.Empty(run.EnemyBullets); // left the map boundary and vanished
        Assert.True(lastX <= 960.0, "last in-map x is within the map");
        Assert.True(sawPlayerBullet, "player bullets and enemy bullets coexisted without colliding");
        Assert.Equal(100, (int)N.D(run.Player.Hp)); // passed far from the player: no damage
    }

    [Fact]
    public void Boss_RG26_EnemyBulletHit_UsesArmorDamage_AndSettlesOnce()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg26_armor", "room.c1_boss", root =>
        {
            // Armor +20 picked up at tick 1: max(1, 10 - 20) = 1 damage.
            TestConfig.RoguelikeNode(root, "buffs", "buff.armor")["value"] = 20;
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["buffPoints"] = new JsonArray(
                new JsonObject { ["buffId"] = "buff.armor", ["x"] = 480, ["y"] = 270 });
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_rg26_armor_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var fan = Fan(100, 1, 0, 400, 10);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)fan.DeepClone(), Ring(5000, 1, 1, 0));
            SetAttackList(root, "enemy.boss_c1", 2, fan);
        });
        var run = new RoguelikeRun(cfg, combat, 1131);

        RogueTestKit.StepUntil(run, () => run.EnemyBullets.Count == 1, 60, "enemy bullet spawned");
        Assert.Equal(20, run.Armor);
        Assert.Equal(100, (int)N.D(run.Player.Hp));
        var bullet = run.EnemyBullets[0];
        var fanBoss = BossOf(run);
        Check.Close(N.D(fanBoss.X), N.D(bullet.X), 0.05, "fan pellet spawns on the boss column at the stationary player");
        Assert.True(bullet.DirY > 0.999, "fan points straight down at the stationary player");

        double hitX = 0.0;
        double hitY = 0.0;
        int guard = 0;
        while (run.EnemyBullets.Count > 0 && guard++ < 100)
        {
            double bx = N.D(run.EnemyBullets[0].X);
            double by = N.D(run.EnemyBullets[0].Y);
            run.Step(0f, 0f);
            if (run.EnemyBullets.Count == 0)
            {
                hitX = bx;
                hitY = by + 8.0; // bulletSpeed 400 * 20 ms
            }
        }

        Assert.Empty(run.EnemyBullets);
        double dx = 480.0 - hitX;
        double dy = 270.0 - hitY;
        double dist = Math.Sqrt(dx * dx + dy * dy);
        Assert.True(dist <= 24.0, $"hit distance {dist} must be within player.contactRadius 24");
        Assert.Equal(99, (int)N.D(run.Player.Hp)); // 100 - max(1, 10 - 20)

        // The bullet is gone and only settled once: no further damage in the follow-up window.
        Step(run, 40);
        Assert.Equal(99, (int)N.D(run.Player.Hp));
        Assert.Empty(run.EnemyBullets);
    }

    [Fact]
    public void Boss_RG26_EnemyBulletMiss_OutsideContactRadius_DealsNoDamage()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg26_miss", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_rg26_miss_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var fan = Fan(100, 1, 0, 400, 10);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)fan.DeepClone(), Ring(5000, 1, 1, 0));
            SetAttackList(root, "enemy.boss_c1", 2, fan);
        });
        var run = new RoguelikeRun(cfg, combat, 1132);

        RogueTestKit.StepUntil(run, () => run.EnemyBullets.Count == 1, 60, "enemy bullet spawned");
        int guard = 0;
        while (run.EnemyBullets.Count > 0 && guard++ < 200)
        {
            run.Step(1f, 0f); // sidestep: lateral offset grows well beyond contactRadius 24
        }

        Assert.Empty(run.EnemyBullets);
        Assert.Equal(100, (int)N.D(run.Player.Hp));
    }

    [Fact]
    public void Boss_RG26_LethalEnemyBullet_ImmediatelyLoses()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg26_lethal", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 1, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_rg26_lethal_combat", root =>
        {
            root["player"]!["maxHp"] = 5;
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["speed"] = 1;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            var fan = Fan(100, 1, 0, 400, 10);
            SetAttackList(root, "enemy.boss_c1", 1, (JsonObject)fan.DeepClone(), Ring(5000, 1, 1, 0));
            SetAttackList(root, "enemy.boss_c1", 2, fan);
        });
        var run = new RoguelikeRun(cfg, combat, 1133);

        RogueTestKit.StepUntil(run, () => run.IsFinished, 100, "lethal enemy bullet");
        Assert.Equal(RunOutcome.Lost, run.Outcome);
        Assert.Equal(0, (int)N.D(run.Player.Hp));
        Assert.Empty(run.EnemyBullets);
        Assert.Contains(run.DrainEvents(), e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Lost);
    }

    // ---------- RG-27 / RG-18: hurt during telegraph, boss death cleanup ----------

    [Fact]
    public void Boss_RG27_HurtDuringTelegraph_AppliesFlashAndKnockback_WithoutInterrupting()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_hurt_tg", "room.c1_boss"); // default pistol knockback 16
        var combat = TestConfig.LoadVariant("boss_hurt_tg_combat", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["attackIntervalMs"] = 100;
        });
        var run = new RoguelikeRun(cfg, combat, 1141);

        run.Step(0f, 0f); // tick 1 spawn
        Step(run, 4); // ticks 2..5 interval
        run.Step(0f, 0f); // tick 6: phase-1 fan telegraph (500 ms)
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal("fan", boss.BossCurrentAttack!.Type);
        double yBeforeHit = N.D(boss.Y);

        int guard = 0;
        while (boss.Hp == 900 && guard++ < 40)
        {
            run.Step(0f, 0f);
        }

        Assert.Equal(890, boss.Hp); // took one pistol hit while telegraphing
        Assert.Equal(BossAttackState.Telegraph, boss.BossState); // telegraph is not interrupted
        Assert.True(boss.HitFlashRemainingMs > 0.0, "hit flash must start on the hit tick");
        Assert.Equal(120, (int)N.D(boss.HitFlashRemainingMs)); // enemy.boss_c1 hitFlashMs 120
        Check.Close(yBeforeHit - 16.0, N.D(boss.Y), 0.01, "knockback 16 px along the shot direction (up)");

        RogueTestKit.StepUntil(run, () => run.EnemyBullets.Count > 0, 100, "telegraph still completes");
        Assert.Equal(5, run.EnemyBullets.Count); // phase-1 fan (5 pellets) released as scheduled
    }

    [Fact]
    public void Boss_RG18_BossDeath_ClearsSummonsAndEnemyBullets_WithoutSettlingThem()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg18", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 10, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_rg18_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 20; // hit 1 (10 hp) enters phase 2 at <= 10; hit 2 kills on ~tick 37
            boss["boss"]!["phase2HpPercent"] = 50;
            boss["boss"]!["attackIntervalMs"] = 100;
            SetAttackList(
                root,
                "enemy.boss_c1",
                1,
                Summon(100, "enemy.b", 2),
                Ring(5000, 1, 1, 0));
            SetAttackList(
                root,
                "enemy.boss_c1",
                2,
                Ring(100, 12, 150, 10),
                Ring(5000, 1, 1, 0));
        });
        var run = new RoguelikeRun(cfg, combat, 1160);

        // Tick 21: two enemy.b summons (released tick 11) and 12 ring bullets (released tick 21) are alive.
        RogueTestKit.StepUntil(
            run,
            () => run.Enemies.Count(e => e.Id == "enemy.b") >= 2 && run.EnemyBullets.Count > 0,
            100,
            "summons and enemy bullets alive");
        Assert.True(BossOf(run).Hp > 0);
        Assert.Equal(12, run.EnemyBullets.Count);

        // Boss death immediately clears both the summons and the enemy bullets (RG-18).
        RogueTestKit.StepUntil(run, () => run.DoorOpen, 300, "boss dies");
        Assert.True(run.RoomCleared);
        Assert.Empty(run.Enemies);
        Assert.Empty(run.EnemyBullets);
        Assert.Equal(1, run.Kills); // summons disappeared without being killed
        Assert.Equal(50, run.Gold); // only boss_c1 gold 50; no enemy.b gold (5 each)
        Assert.Equal(3, run.Level); // only boss_c1 xp 40: 10 + 15 consumed, 15 left
        Assert.Equal(15, run.Xp);
    }

    // ---------- AC-1.8: determinism / StateHash / rng ----------

    private static string RunBossTicks(RoguelikeConfig cfg, CombatConfig combat, int seed, bool moving, int ticks = 300)
    {
        var run = new RoguelikeRun(cfg, combat, seed);
        for (int i = 0; i < ticks; i++)
        {
            if (moving)
            {
                bool right = i % 40 < 20;
                run.Step(right ? 1f : 0f, right ? 0f : 1f);
            }
            else
            {
                run.Step(0f, 0f);
            }
        }

        return run.StateHash();
    }

    private static uint ReadRngState(RoguelikeRun run)
    {
        var field = typeof(RoguelikeRun).GetField("_rng", BindingFlags.Instance | BindingFlags.NonPublic)!;
        object boxed = field.GetValue(run)!;
        var prop = boxed.GetType().GetProperty("State", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!;
        return Convert.ToUInt32(prop.GetValue(boxed), CultureInfo.InvariantCulture);
    }

    private static (RoguelikeConfig Cfg, CombatConfig Combat) BossDeterminismSetup()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_rg29", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_rg29_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            SetAttackList(root, "enemy.boss_c1", 1, Fan(100, 3, 60, 180, 8), Dash(100, 200, 100));
            SetAttackList(root, "enemy.boss_c1", 2, Ring(100, 4, 170, 8), Fan(100, 3, 60, 200, 8));
        });
        return (cfg, combat);
    }

    [Fact]
    public void Boss_RG29_SameSeedSameInputs_SameStateHash_DifferentInputsDiffer()
    {
        var (cfg, combat) = BossDeterminismSetup();

        string h1 = RunBossTicks(cfg, combat, 424242, moving: true);
        string h2 = RunBossTicks(cfg, combat, 424242, moving: true);
        Assert.False(string.IsNullOrEmpty(h1), "StateHash must be non-empty");
        Assert.Equal(h1, h2);

        string h3 = RunBossTicks(cfg, combat, 424242, moving: false);
        Assert.NotEqual(h1, h3); // different player input -> different boss lock/bullet state -> different hash
    }

    [Fact]
    public void Boss_RG29_BossBehavior_DoesNotConsumeSharedRng()
    {
        var (cfg, combat) = BossDeterminismSetup();
        var run = new RoguelikeRun(cfg, combat, 12345);
        Assert.Equal(12345u, ReadRngState(run));

        // 300 ticks of boss entry, fan/ring bullets, dash and chase; no kills / no level-up.
        Step(run, 300);
        Assert.Equal(12345u, ReadRngState(run));
    }

    [Fact]
    public void Boss_RG29_StateHash_CoversBossFieldsAndEnemyBullets()
    {
        var (cfg, combat) = BossDeterminismSetup();
        var run = new RoguelikeRun(cfg, combat, 4242);
        RogueTestKit.StepUntil(run, () => run.EnemyBullets.Count > 0 && run.Enemies.Count > 0, 100, "boss firing");
        var boss = BossOf(run);
        var bullet = run.EnemyBullets[0];
        string baseHash = run.StateHash();

        void MutateAndAssert(object target, string propName, object newValue, string what)
        {
            var prop = target.GetType().GetProperty(propName, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!;
            object? old = prop.GetValue(target);
            prop.SetValue(target, newValue);
            string mutated = run.StateHash();
            prop.SetValue(target, old);
            Assert.NotEqual(baseHash, mutated);
            Assert.Equal(baseHash, run.StateHash());
            Assert.NotNull(what);
        }

        MutateAndAssert(boss, "BossPhase", 2, "phase");
        MutateAndAssert(boss, "BossAttackIndex", boss.BossAttackIndex + 1, "attack index");
        MutateAndAssert(boss, "BossState", BossAttackState.Dash, "attack state");
        MutateAndAssert(boss, "BossIntervalRemainingMs", boss.BossIntervalRemainingMs + 20, "interval remaining");
        MutateAndAssert(boss, "BossTelegraphRemainingMs", boss.BossTelegraphRemainingMs + 20, "telegraph remaining");
        MutateAndAssert(boss, "BossDashRemainingMs", boss.BossDashRemainingMs + 20, "dash remaining");
        MutateAndAssert(boss, "BossLockDirX", boss.BossLockDirX + 0.25f, "lock dir x");
        MutateAndAssert(boss, "BossLockDirY", boss.BossLockDirY + 0.25f, "lock dir y");
        MutateAndAssert(bullet, "X", bullet.X + 1f, "enemy bullet x");
        MutateAndAssert(bullet, "Y", bullet.Y + 1f, "enemy bullet y");
        MutateAndAssert(bullet, "Speed", bullet.Speed + 1, "enemy bullet speed");
        MutateAndAssert(bullet, "Damage", bullet.Damage + 1, "enemy bullet damage");
    }

    // ---------- AC-1.9: boss events ----------

    [Fact]
    public void Boss_Events_EnteredOnce_PhaseChangedOnce_KilledOnce()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_events", "room.c1_boss", root =>
        {
            RogueTestKit.SetPistol(root, damage: 270, knockback: 0); // 900 -> 630 -> 360 (phase 2) -> 90 -> dead
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 1140);

        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "boss dies");
        var events = run.DrainEvents();

        var entered = events.OfType<BossEnteredEvent>().ToList();
        Assert.Single(entered);
        Assert.Equal("enemy.boss_c1", entered[0].EnemyId);

        var phase = events.OfType<BossPhaseChangedEvent>().ToList();
        Assert.Single(phase);
        Assert.Equal("enemy.boss_c1", phase[0].EnemyId);
        Assert.Equal(2, phase[0].Phase);

        var killed = events.OfType<BossKilledEvent>().ToList();
        Assert.Single(killed);
        Assert.Equal("enemy.boss_c1", killed[0].EnemyId);

        Assert.Contains(events, e => e is EnemyKilledEvent ek && ek.EnemyId == "enemy.boss_c1" && ek.Xp == 40 && ek.Gold == 50);
        Assert.Contains(events, e => e is RoomClearedEvent rc && rc.RoomId == "room.c1_boss");
        Assert.Contains(events, e => e is LevelUpEvent || e is SkillChoicesOfferedEvent);
    }

    // ---------- EX-3: pause freeze ----------

    [Fact]
    public void Boss_EX3_PausedRun_FreezesBossTimersMovementAndEnemyBullets()
    {
        var cfg = RogueTestKit.BossRoomVariant("boss_ex3", "room.c1_boss", root =>
        {
            root["run"]!["levelUpBaseXp"] = 8; // one summon kill (enemy.b xp 8) opens one choice
            root["run"]!["levelUpXpStep"] = 0;
            RogueTestKit.SetPistol(root, damage: 10, knockback: 0);
        });
        var combat = TestConfig.LoadVariant("boss_ex3_combat", root =>
        {
            var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
            boss["maxHp"] = 9999;
            boss["contactDamage"] = 0;
            boss["boss"]!["attackIntervalMs"] = 100;
            SetAttackList(
                root,
                "enemy.boss_c1",
                1,
                Summon(100, "enemy.b", 1),
                Fan(100, 1, 0, 20, 0), // very slow bullet stays in flight during the pause
                Ring(5000, 1, 1, 0));
            SetAttackList(root, "enemy.boss_c1", 2, Ring(5000, 1, 1, 0));
        });
        var run = new RoguelikeRun(cfg, combat, 1150);

        // Kill the summoned enemy.b -> xp 8 -> level-up choice opens -> run is paused.
        RogueTestKit.StepUntil(run, () => run.CurrentChoice != null, 600, "level-up choice from summon kill");
        Assert.True(run.IsPaused);
        var boss = BossOf(run);
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(5000, boss.BossCurrentAttack!.TelegraphMs);
        Assert.Single(run.EnemyBullets);
        var bullet = run.EnemyBullets[0];

        long elapsed = run.ElapsedMs;
        float bx = boss.X;
        float by = boss.Y;
        int remaining = boss.BossTelegraphRemainingMs;
        double ex = N.D(bullet.X);
        double ey = N.D(bullet.Y);

        for (int i = 0; i < 5; i++)
        {
            run.Step(1f, 1f);
        }

        Assert.Equal(elapsed, run.ElapsedMs);
        Check.Close(bx, N.D(boss.X), 1e-6, "boss x frozen while paused");
        Check.Close(by, N.D(boss.Y), 1e-6, "boss y frozen while paused");
        Assert.Equal(BossAttackState.Telegraph, boss.BossState);
        Assert.Equal(remaining, boss.BossTelegraphRemainingMs);
        Assert.Single(run.EnemyBullets);
        Check.Close(ex, N.D(bullet.X), 1e-6, "enemy bullet x frozen while paused");
        Check.Close(ey, N.D(bullet.Y), 1e-6, "enemy bullet y frozen while paused");

        // Choosing a skill closes the choice; time, boss timers and enemy bullets resume.
        RogueTestKit.PickOfferedSkill(run);
        Assert.False(run.IsPaused);
        run.Step(0f, 0f);
        Assert.Equal(elapsed + 20, run.ElapsedMs);
        Assert.Equal(remaining - 20, boss.BossTelegraphRemainingMs);
        Assert.Single(run.EnemyBullets);
        double moved = Math.Sqrt(
            Math.Pow(N.D(bullet.X) - ex, 2) + Math.Pow(N.D(bullet.Y) - ey, 2));
        Check.Close(0.4, moved, 0.001, "enemy bullet resumes at speed 20 * 20 ms");
    }
}
