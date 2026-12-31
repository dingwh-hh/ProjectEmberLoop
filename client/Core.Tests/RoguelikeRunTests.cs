using System.Globalization;
using System.Text.Json.Nodes;
using Core.Combat;
using Core.Config;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>Core roguelike rules from docs/design/roguelike-core.md.</summary>
public class RoguelikeRunTests
{
    private static CombatConfig DefaultCombat() => TestConfig.LoadDefault();

    private static RoguelikeRun LevelUpWithSingleSkill(
        string name,
        string skillId,
        int seed,
        Action<JsonObject>? mutate = null)
    {
        var cfg = RogueTestKit.SingleSkillVariant(name, skillId, mutate);
        var run = new RoguelikeRun(cfg, DefaultCombat(), seed);
        RogueTestKit.StepUntil(run, () => run.CurrentChoice != null || run.IsFinished, 3000, $"level up for {skillId}");
        Assert.NotNull(run.CurrentChoice);
        Assert.True(run.ChooseSkill(skillId));
        return run;
    }

    // ---------- rooms / chapters ----------

    [Fact]
    public void RoguelikeRun_ClearRoom_OpensDoor_ExitAdvances_AndWins()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_clear", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", exitX: 900, exitY: 270);
        });
        // SingleRoom appends the chapter boss room; one-shot it so exit still ends the run with Won.
        var combat = TestConfig.LoadVariant("rl_clear_boss_hp1", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["maxHp"] = 1;
        });
        var run = new RoguelikeRun(cfg, combat, 201);

        Assert.Equal("chapter.1", run.CurrentChapterId);
        Assert.Equal("room.c1_r1", run.CurrentRoomId);
        Assert.Equal(0, run.ChapterIndex);
        Assert.Equal(0, run.RoomIndex);
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.False(run.RoomCleared);
        Assert.False(run.DoorOpen);
        Check.Close(480.0, N.D(run.Player.X), 0.01, "player starts at room center x");
        Check.Close(270.0, N.D(run.Player.Y), 0.01, "player starts at room center y");

        for (int i = 0; i < 4; i++)
        {
            run.Step(0f, 0f);
        }

        Assert.Empty(run.Enemies); // 80 ms < 100 ms spawn interval
        run.Step(0f, 0f);
        Assert.Single(run.Enemies); // spawned at 100 ms
        Assert.False(run.DoorOpen);

        RogueTestKit.StepUntil(run, () => run.RoomCleared, 3000, "room cleared");
        Assert.True(run.RoomCleared);
        Assert.True(run.DoorOpen);
        Assert.Equal(RunOutcome.Running, run.Outcome); // exit at (900, 270) is far from the player
        Assert.Empty(run.Enemies);
        Assert.Equal(1, run.Kills);
        MarkerSink.Emit("rl_room_clear", "1");

        var clearedEvents = run.DrainEvents();
        Assert.Contains(clearedEvents, e => e is RoomClearedEvent);
        Assert.DoesNotContain(clearedEvents, e => e is RunEndedEvent);

        RogueTestKit.WalkOutOfRoom(run, "leave room.c1_r1");
        Assert.Equal("room.c1_boss", run.CurrentRoomId);
        RogueTestKit.WalkOutOfRoom(run, "leave the boss room exit");
        Assert.Equal(RunOutcome.Won, run.Outcome);
        Assert.Contains(run.DrainEvents(), e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Won);
        MarkerSink.Emit("rl_run_end", "1");

        run.Step(1f, 0f);
        Assert.Equal(RunOutcome.Won, run.Outcome); // finished run no longer advances
    }

    [Fact]
    public void RoguelikeRun_DoorClosed_TouchingExit_DoesNotAdvance()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_door_closed", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", exitX: 480, exitY: 270, hpPercent: 1000);
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 202);

        for (int i = 0; i < 10; i++)
        {
            run.Step(0f, 0f);
        }

        Assert.Equal("room.c1_r1", run.CurrentRoomId);
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.False(run.DoorOpen);
        Assert.False(run.RoomCleared);
        Assert.Single(run.Enemies);
    }

    [Fact]
    public void RoguelikeRun_LastRoomOfChapter_AdvancesToNextChapterFirstRoom()
    {
        // EX-16: every chapter ends with its boss room, so the chapter boss is the last room.
        var cfg = TestConfig.LoadRoguelikeVariant("rl_chapter", root =>
        {
            var chapters = root["chapters"]!.AsArray();
            while (chapters.Count > 2)
            {
                chapters.RemoveAt(chapters.Count - 1);
            }

            var c1 = chapters[0]!.AsObject();
            c1["roomIds"] = new JsonArray("room.c1_boss");
            var c2 = chapters[1]!.AsObject();
            c2["roomIds"] = new JsonArray("room.c1_shop", "room.c2_boss");
        });
        var combat = TestConfig.LoadVariant("rl_chapter_boss_hp1", root =>
        {
            TestConfig.EnemyNode(root, "enemy.boss_c1")["maxHp"] = 1;
            TestConfig.EnemyNode(root, "enemy.boss_c2")["maxHp"] = 1;
        });
        var run = new RoguelikeRun(cfg, combat, 203);

        Assert.Equal("room.c1_boss", run.CurrentRoomId);
        RogueTestKit.StepUntil(run, () => run.DoorOpen, 600, "chapter 1 boss dies");
        RogueTestKit.WalkOutOfRoom(run, "reach chapter 2");
        Assert.Equal(1, run.ChapterIndex);
        Assert.Equal(0, run.RoomIndex);
        Assert.Equal("chapter.2", run.CurrentChapterId);
        Assert.Equal("room.c1_shop", run.CurrentRoomId);
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.True(run.DoorOpen); // shop door opens on entry
        Assert.True(run.RoomCleared);

        RogueTestKit.StepUntil(run, () => run.RoomIndex == 1, 1200, "reach chapter 2 boss", mx: 1f);
        Assert.Equal("room.c2_boss", run.CurrentRoomId);
        RogueTestKit.StepUntil(run, () => run.IsFinished, 3000, "leave final boss exit", mx: 1f);
        Assert.Equal(RunOutcome.Won, run.Outcome);
    }

    // ---------- xp / level up / choices ----------

    [Fact]
    public void RoguelikeRun_LevelUp_OffersThreeChoices_FreezesTime_UntilChosen()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_levelup", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", xp: 10, gold: 0);
            root["run"]!["levelUpBaseXp"] = 10;
            root["run"]!["levelUpXpStep"] = 0;
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 301);

        RogueTestKit.StepUntil(run, () => run.CurrentChoice != null || run.IsFinished, 3000, "first level up");
        Assert.False(run.IsFinished);
        Assert.Equal(2, run.Level);
        Assert.Equal(0, run.Xp);
        Assert.Equal(1, run.PendingChoiceCount);
        Assert.True(run.IsPaused);

        var choice = run.CurrentChoice!;
        Assert.Equal(3, choice.SkillIds.Count);
        Assert.Equal(3, choice.SkillIds.Distinct().Count());
        Assert.All(choice.SkillIds, id => Assert.StartsWith("skill.", id));
        MarkerSink.Emit("rl_levelup", "1");
        MarkerSink.Emit("rl_skill_choices", choice.SkillIds.Count.ToString(CultureInfo.InvariantCulture));

        long elapsed = run.ElapsedMs;
        double x = N.D(run.Player.X);
        double y = N.D(run.Player.Y);
        for (int i = 0; i < 5; i++)
        {
            run.Step(1f, 1f);
        }

        Assert.Equal(elapsed, run.ElapsedMs);
        Check.Close(x, N.D(run.Player.X), 0.001, "player x frozen during skill choice");
        Check.Close(y, N.D(run.Player.Y), 0.001, "player y frozen during skill choice");

        Assert.False(run.ChooseSkill("skill.not_offered"));
        string pick = choice.SkillIds[0];
        Assert.True(run.ChooseSkill(pick));
        Assert.Equal(1, run.GetSkillStacks(pick));
        Assert.Null(run.CurrentChoice);
        Assert.False(run.IsPaused);
        Assert.Equal(0, run.PendingChoiceCount);

        var events = run.DrainEvents();
        Assert.Contains(events, e => e is LevelUpEvent lv && lv.Level == 2);
        Assert.Contains(events, e => e is SkillChoicesOfferedEvent offered && offered.SkillIds.Count == 3);
        Assert.Contains(events, e => e is SkillChosenEvent chosen && chosen.SkillId == pick && chosen.Stacks == 1);

        run.Step(0f, 0f);
        Assert.Equal(elapsed + 20, run.ElapsedMs);
    }

    [Fact]
    public void RoguelikeRun_MultiLevelUp_QueuesSequentialChoices()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_multilevel", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", xp: 100, gold: 0);
            root["run"]!["levelUpBaseXp"] = 10;
            root["run"]!["levelUpXpStep"] = 5;
            root["run"]!["maxLevel"] = 20;
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 302);

        RogueTestKit.StepUntil(run, () => run.CurrentChoice != null || run.IsFinished, 3000, "multi level up");
        Assert.Equal(6, run.Level); // thresholds 10 + 15 + 20 + 25 + 30 = 100
        Assert.Equal(0, run.Xp);
        Assert.Equal(5, run.PendingChoiceCount);

        for (int i = 0; i < 5; i++)
        {
            Assert.NotNull(run.CurrentChoice);
            var ids = run.CurrentChoice!.SkillIds;
            Assert.Equal(3, ids.Count);
            Assert.Equal(3, ids.Distinct().Count());
            Assert.True(run.ChooseSkill(ids[0]));
            Assert.Equal(4 - i, run.PendingChoiceCount);
        }

        Assert.Null(run.CurrentChoice);
        Assert.False(run.IsPaused);
        Assert.Equal(5, run.SkillStacks.Values.Sum());
    }

    [Fact]
    public void RoguelikeRun_LevelUpPoolExhausted_ShowsAllAvailableThenSkipsChoice()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_ex1", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", enemyCount: 2, xp: 10, gold: 0);
            root["run"]!["levelUpBaseXp"] = 10;
            root["run"]!["levelUpXpStep"] = 0;
            RogueTestKit.SingleSkill(root, "skill.power_shot", maxStacks: 1);
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 303);

        RogueTestKit.StepUntil(run, () => run.CurrentChoice != null || run.IsFinished, 3000, "first level up");
        Assert.Equal(2, run.Level);
        var choice = run.CurrentChoice!;
        Assert.Single(choice.SkillIds);
        Assert.Equal("skill.power_shot", choice.SkillIds[0]);
        Assert.True(run.ChooseSkill("skill.power_shot"));

        RogueTestKit.StepUntil(run, () => run.Level >= 3 || run.IsFinished, 3000, "second kill reaches level 3");
        Assert.False(run.IsFinished);
        Assert.Equal(3, run.Level);
        Assert.Null(run.CurrentChoice); // no eligible skills left -> choice skipped, level still +1
        Assert.Equal(0, run.PendingChoiceCount);
        Assert.Equal(1, run.GetSkillStacks("skill.power_shot"));
    }

    [Fact]
    public void RoguelikeRun_MaxLevel_StopsXpGain_StillGainsGold()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_maxlevel", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", enemyCount: 2, xp: 10, gold: 10);
            root["run"]!["levelUpBaseXp"] = 10;
            root["run"]!["levelUpXpStep"] = 0;
            root["run"]!["maxLevel"] = 2;
            RogueTestKit.SingleSkill(root, "skill.power_shot");
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 304);

        RogueTestKit.StepUntil(run, () => run.CurrentChoice != null || run.IsFinished, 3000, "reach max level");
        Assert.Equal(2, run.Level);
        Assert.Equal(0, run.Xp);
        Assert.Equal(10, run.Gold);
        Assert.True(run.ChooseSkill("skill.power_shot"));

        RogueTestKit.StepUntil(run, () => run.Kills >= 2 || run.IsFinished, 3000, "second kill");
        Assert.Equal(2, run.Level);
        Assert.Equal(0, run.Xp); // EX-4: no more xp accumulation at max level
        Assert.Equal(20, run.Gold); // gold is still awarded
        Assert.Null(run.CurrentChoice);
    }

    // ---------- skill effects (design §4.4 table) ----------

    [Fact]
    public void Skill_DamagePercent_ChangesEffectiveDamage()
    {
        var run = LevelUpWithSingleSkill("rl_skill_damage", "skill.power_shot", 401);
        Assert.Equal(1, run.GetSkillStacks("skill.power_shot"));
        Assert.Equal(12, run.EffectiveDamage); // floor(10 * 120 / 100)
    }

    [Fact]
    public void Skill_FireRatePercent_ChangesEffectiveCooldown()
    {
        var run = LevelUpWithSingleSkill("rl_skill_firerate", "skill.rapid_fire", 402);
        Assert.Equal(347, run.EffectiveCooldownMs); // floor(400 * 100 / 115) = 347
    }

    [Fact]
    public void Skill_Pierce_And_Multishot_ChangeProjectileCounts()
    {
        var pierce = LevelUpWithSingleSkill("rl_skill_pierce", "skill.pierce", 403);
        Assert.Equal(1, pierce.EffectivePierce);

        var multi = LevelUpWithSingleSkill("rl_skill_multishot", "skill.multishot", 404, root =>
        {
            root["run"]!["startingWeaponId"] = "weapon.shotgun";
        });
        Assert.Equal(3, multi.CurrentWeapon.Levels[0].Pellets);
        Assert.Equal(4, multi.EffectivePellets); // shotgun base 3 + 1
    }

    [Fact]
    public void Skill_Vitality_RaisesMaxHp_AndHealsSameAmount()
    {
        var run = LevelUpWithSingleSkill("rl_skill_vitality", "skill.vitality", 405);
        Assert.Equal(120, run.MaxHp);
        Assert.Equal(120, (int)N.D(run.Player.MaxHp));
        Assert.Equal(120, (int)N.D(run.Player.Hp));
    }

    [Fact]
    public void Skill_ArmorUp_AddsArmor()
    {
        var run = LevelUpWithSingleSkill("rl_skill_armor", "skill.armor_up", 406);
        Assert.Equal(1, run.Armor);
    }

    [Fact]
    public void Skill_Vampirism_AddsLifeOnKill()
    {
        var run = LevelUpWithSingleSkill("rl_skill_vampirism", "skill.vampirism", 407);
        Assert.Equal(2, run.LifeOnKill);
    }

    [Fact]
    public void Skill_FleetFoot_IncreasesMoveSpeed_AndMovesFaster()
    {
        var run = LevelUpWithSingleSkill("rl_skill_fleet", "skill.fleet_foot", 408);
        Assert.Equal(165, run.MoveSpeed); // floor(150 * 110 / 100)
        double x0 = N.D(run.Player.X);
        for (int i = 0; i < 10; i++)
        {
            run.Step(1f, 0f);
        }

        Check.Close(x0 + 33.0, N.D(run.Player.X), 0.5, "10 ticks at move speed 165");
    }

    [Fact]
    public void Skill_Scholar_XpGainPercent_AppliedToNextKill()
    {
        var run = LevelUpWithSingleSkill("rl_skill_scholar", "skill.scholar", 409, root =>
        {
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1")["enemyCount"] = 2;
            root["run"]!["levelUpXpStep"] = 1000;
        });
        Assert.Equal(15, run.XpGainPercent);
        Assert.Equal(2, run.Level);

        RogueTestKit.StepUntil(run, () => run.Xp >= 11 || run.IsFinished, 3000, "second kill xp gain");
        Assert.Equal(11, run.Xp); // floor(10 * 115 / 100)
        Assert.Equal(2, run.Level);
    }

    [Fact]
    public void Skill_Scavenger_GoldGainPercent_AppliedToNextKill()
    {
        var run = LevelUpWithSingleSkill("rl_skill_scavenger", "skill.scavenger", 410, root =>
        {
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1")["enemyCount"] = 2;
            TestConfig.RoguelikeNode(root, "enemyRewards", "enemy.a")["gold"] = 10;
            root["run"]!["levelUpXpStep"] = 1000;
        });
        Assert.Equal(20, run.GoldGainPercent);
        Assert.Equal(10, run.Gold); // first kill before picking scavenger

        RogueTestKit.StepUntil(run, () => run.Gold >= 22 || run.IsFinished, 3000, "second kill gold gain");
        Assert.Equal(22, run.Gold); // 10 + floor(10 * 120 / 100) = 22
    }

    // ---------- ground buff points ----------

    [Fact]
    public void RoguelikeRun_BuffPoints_AllThreeBuffsApplied_ThenPointsGone()
    {
        var cfg = RogueTestKit.ShopVariant("rl_buffs", root =>
        {
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_shop");
            room["buffPoints"] = new JsonArray(
                new JsonObject { ["buffId"] = "buff.hp", ["x"] = 480, ["y"] = 270 },
                new JsonObject { ["buffId"] = "buff.armor", ["x"] = 481, ["y"] = 270 },
                new JsonObject { ["buffId"] = "buff.move_speed", ["x"] = 480, ["y"] = 271 });
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 501);

        Assert.Equal(3, run.RemainingBuffPoints);
        run.Step(0f, 0f);
        Assert.Equal(0, run.RemainingBuffPoints);
        Assert.Equal(1, run.GetBuffStacks("buff.hp"));
        Assert.Equal(1, run.GetBuffStacks("buff.armor"));
        Assert.Equal(1, run.GetBuffStacks("buff.move_speed"));
        Assert.Equal(120, run.MaxHp);
        Assert.Equal(120, (int)N.D(run.Player.Hp));
        Assert.Equal(1, run.Armor);
        Assert.Equal(165, run.MoveSpeed);
        Assert.Equal(3, run.DrainEvents().OfType<BuffPickedEvent>().Count());
        MarkerSink.Emit("rl_buff_pick", "1");
    }

    [Fact]
    public void RoguelikeRun_BuffAtMaxStacks_PointStillConsumed_StacksNotIncreased()
    {
        var cfg = RogueTestKit.ShopVariant("rl_buff_cap", root =>
        {
            TestConfig.RoguelikeNode(root, "buffs", "buff.hp")["maxStacks"] = 1;
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_shop");
            room["buffPoints"] = new JsonArray(
                new JsonObject { ["buffId"] = "buff.hp", ["x"] = 480, ["y"] = 270 },
                new JsonObject { ["buffId"] = "buff.hp", ["x"] = 480, ["y"] = 272 });
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 502);

        run.Step(0f, 0f);
        Assert.Equal(0, run.RemainingBuffPoints);
        Assert.Equal(1, run.GetBuffStacks("buff.hp"));
        Assert.Equal(120, run.MaxHp);
        var picked = run.DrainEvents().OfType<BuffPickedEvent>().ToList();
        Assert.Equal(2, picked.Count);
        Assert.True(picked[0].Applied);
        Assert.False(picked[1].Applied);
        Assert.Equal(1, picked[1].Stacks);
    }

    // ---------- gold / merchant / weapons ----------

    [Fact]
    public void RoguelikeRun_Merchant_BuyAndUpgradeWeapon_FreezeTime()
    {
        var cfg = RogueTestKit.ShopVariant("rl_merchant", root =>
        {
            root["run"]!["startingGold"] = 100;
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 601);

        Assert.Equal("room.c1_shop", run.CurrentRoomId);
        Assert.True(run.DoorOpen);
        Assert.False(run.OpenMerchant()); // 70 px away > merchant.interactRadius 48

        RogueTestKit.WalkUpToMerchant(run); // 8 ticks up -> (480, 246), 46 px from the merchant
        Check.Close(246.0, N.D(run.Player.Y), 0.01, "player walked near the merchant");
        Assert.True(run.OpenMerchant());
        Assert.True(run.MerchantOpen);
        Assert.True(run.IsPaused);

        long elapsed = run.ElapsedMs;
        run.Step(1f, 0f);
        Assert.Equal(elapsed, run.ElapsedMs); // merchant interface freezes time

        Assert.False(run.BuyWeapon("weapon.pistol")); // not on the shelf
        Assert.False(run.BuyWeapon("weapon.unknown"));
        Assert.True(run.BuyWeapon("weapon.smg")); // price 50
        Assert.Equal(50, run.Gold);
        Assert.Equal("weapon.smg", run.CurrentWeaponId);
        Assert.Equal(1, run.WeaponLevel);
        MarkerSink.Emit("rl_merchant_buy", "1");

        Assert.False(run.BuyWeapon("weapon.smg")); // EX-7: already the current weapon
        Assert.Equal(50, run.Gold);

        Assert.True(run.UpgradeCurrentWeapon()); // smg 1 -> 2 costs 35
        Assert.Equal(15, run.Gold);
        Assert.Equal(2, run.WeaponLevel);
        MarkerSink.Emit("rl_weapon_upgrade", "1");

        Assert.False(run.UpgradeCurrentWeapon()); // EX-5: next cost 50 > gold 15
        Assert.Equal(15, run.Gold);
        Assert.Equal(2, run.WeaponLevel);

        run.CloseMerchant();
        Assert.False(run.MerchantOpen);
        run.Step(0f, 0f);
        Assert.Equal(elapsed + 20, run.ElapsedMs);
    }

    [Fact]
    public void RoguelikeRun_Merchant_NotInShop_CannotOpen()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_merchant_battle", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", hpPercent: 1000);
        });
        var run = new RoguelikeRun(cfg, DefaultCombat(), 602);

        for (int i = 0; i < 8; i++)
        {
            run.Step(0f, -1f);
        }

        Check.Close(246.0, N.D(run.Player.Y), 0.01, "player near the merchant coordinates");
        Assert.False(run.OpenMerchant()); // battle room has no merchant
    }

    [Fact]
    public void RoguelikeRun_Merchant_InsufficientGold_And_MaxLevelUpgrade()
    {
        var poorCfg = RogueTestKit.ShopVariant("rl_merchant_poor", root =>
        {
            root["run"]!["startingGold"] = 10;
        });
        var poor = new RoguelikeRun(poorCfg, DefaultCombat(), 603);
        RogueTestKit.WalkUpToMerchant(poor);
        Assert.True(poor.OpenMerchant());
        Assert.False(poor.BuyWeapon("weapon.smg")); // price 50 > gold 10
        Assert.Equal(10, poor.Gold);
        Assert.Equal("weapon.pistol", poor.CurrentWeaponId);

        var richCfg = RogueTestKit.ShopVariant("rl_merchant_max", root =>
        {
            root["run"]!["startingGold"] = 1000;
            root["run"]!["startingWeaponId"] = "weapon.smg";
        });
        var rich = new RoguelikeRun(richCfg, DefaultCombat(), 604);
        RogueTestKit.WalkUpToMerchant(rich);
        Assert.True(rich.OpenMerchant());
        Assert.True(rich.UpgradeCurrentWeapon()); // 35
        Assert.True(rich.UpgradeCurrentWeapon()); // 50
        Assert.True(rich.UpgradeCurrentWeapon()); // 65 -> max level 4
        Assert.Equal(4, rich.WeaponLevel);
        Assert.Equal(850, rich.Gold);
        Assert.False(rich.UpgradeCurrentWeapon()); // EX-6: already max level, no charge
        Assert.Equal(4, rich.WeaponLevel);
        Assert.Equal(850, rich.Gold);
    }

    // ---------- failure / restart ----------

    [Fact]
    public void RoguelikeRun_PlayerDeath_Loses_AndRestartResetsEverything()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_death", root =>
        {
            RogueTestKit.SingleRoom(root, "room.c1_r1");
            RogueTestKit.FastBattle(root, "room.c1_r1", hpPercent: 1000);
            TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1")["enemyDamagePercent"] = 100;
            root["run"]!["startingGold"] = 7;
        });
        var combat = TestConfig.LoadVariant("rl_lowhp", root => root["player"]!["maxHp"] = 5);
        var run = new RoguelikeRun(cfg, combat, 701);

        Assert.Equal(5, (int)N.D(run.Player.Hp));
        Assert.False(run.Restart()); // not allowed while the run is still running

        RogueTestKit.StepUntil(run, () => run.IsFinished, 3000, "player dies on contact");
        Assert.Equal(RunOutcome.Lost, run.Outcome);
        Assert.Equal(0, (int)N.D(run.Player.Hp));
        Assert.Contains(run.DrainEvents(), e => e is RunEndedEvent ended && ended.Outcome == RunOutcome.Lost);

        Assert.True(run.Restart());
        Assert.Equal(RunOutcome.Running, run.Outcome);
        Assert.Equal(1, run.Level);
        Assert.Equal(0, run.Xp);
        Assert.Equal(7, run.Gold);
        Assert.Equal("weapon.pistol", run.CurrentWeaponId);
        Assert.Equal(1, run.WeaponLevel);
        Assert.Equal(0, run.ChapterIndex);
        Assert.Equal(0, run.RoomIndex);
        Assert.Equal("room.c1_r1", run.CurrentRoomId);
        Assert.Equal(0, run.ElapsedMs);
        Assert.Equal(5, (int)N.D(run.Player.Hp));
        Assert.Equal(5, (int)N.D(run.Player.MaxHp));
        Assert.Empty(run.SkillStacks);
        Assert.Empty(run.BuffStacks);
        Assert.Empty(run.Enemies);
        Assert.Empty(run.Bullets);
        Assert.Null(run.CurrentChoice);
        Assert.False(run.IsPaused);
        Assert.Contains(run.DrainEvents(), e => e is RunRestartedEvent);
        MarkerSink.Emit("rl_restart", "1");

        for (int i = 0; i < 5; i++)
        {
            run.Step(0f, 0f);
        }

        Assert.Equal(100, run.ElapsedMs);
        Assert.Single(run.Enemies);
    }

    // ---------- determinism ----------

    [Fact]
    public void RoguelikeRun_Deterministic_SameSeedAndInputs_SameStateHash()
    {
        static string Run(int seed)
        {
            var cfg = TestConfig.LoadRoguelikeDefault();
            var run = new RoguelikeRun(cfg, DefaultCombat(), seed);
            for (int i = 0; i < 250; i++)
            {
                bool right = i % 40 < 20;
                run.Step(right ? 1f : 0f, right ? 0f : 1f);
            }

            return run.StateHash() ?? "";
        }

        string h1 = Run(424242);
        string h2 = Run(424242);
        Assert.False(string.IsNullOrEmpty(h1), "StateHash must be non-empty");
        Assert.Equal(h1, h2);
    }
}
