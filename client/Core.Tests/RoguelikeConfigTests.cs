using System.Text.Json;
using System.Text.Json.Nodes;
using Core.Config;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

public class RoguelikeConfigTests
{
    [Fact]
    public void RoguelikeConfig_Load_Default_UsesSharedJsonValues()
    {
        var cfg = TestConfig.LoadRoguelikeDefault();

        Assert.Equal(3, cfg.Version);
        Assert.Equal("weapon.pistol", cfg.Run.StartingWeaponId);
        Assert.Equal(0, cfg.Run.StartingGold);
        Assert.Equal(20, cfg.Run.MaxLevel);
        Assert.Equal(3, cfg.Run.LevelUpChoiceCount);
        Assert.Equal(2, cfg.Chapters.Count);
        Assert.Equal(5, cfg.Chapters[0].RoomIds.Count);
        Assert.Equal(6, cfg.Chapters[1].RoomIds.Count);
        Assert.Equal("room.c1_boss", cfg.Chapters[0].RoomIds[4]);
        Assert.Equal("room.c2_boss", cfg.Chapters[1].RoomIds[5]);
        Assert.Equal(11, cfg.Rooms.Count);
        Assert.Equal(5, cfg.EnemyRewards.Count);
        Assert.Equal(40, cfg.EnemyRewards.Single(r => r.Id == "enemy.boss_c1").Xp);
        Assert.Equal(50, cfg.EnemyRewards.Single(r => r.Id == "enemy.boss_c1").Gold);
        Assert.Equal(80, cfg.EnemyRewards.Single(r => r.Id == "enemy.boss_c2").Xp);
        Assert.Equal(100, cfg.EnemyRewards.Single(r => r.Id == "enemy.boss_c2").Gold);
        var c1Boss = cfg.Rooms.Single(r => r.Id == "room.c1_boss");
        Assert.Equal("boss", c1Boss.Type);
        Assert.Equal("enemy.boss_c1", c1Boss.EnemyPool.Single());
        Assert.Equal(1, c1Boss.EnemyCount);
        var c2Boss = cfg.Rooms.Single(r => r.Id == "room.c2_boss");
        Assert.Equal("boss", c2Boss.Type);
        Assert.Equal("enemy.boss_c2", c2Boss.EnemyPool.Single());
        Assert.Equal(1, c2Boss.EnemyCount);
        Assert.Equal(10, cfg.Skills.Count);
        Assert.Equal(3, cfg.Buffs.Count);
        Assert.Equal(3, cfg.Weapons.Count);
        Assert.Equal("one", cfg.Weapons.Single(w => w.Id == "weapon.pistol").Hold);
        Assert.Equal("two", cfg.Weapons.Single(w => w.Id == "weapon.smg").Hold);
        Assert.Equal("two", cfg.Weapons.Single(w => w.Id == "weapon.shotgun").Hold);
        Assert.Equal(2, cfg.Merchant.Stock.Count);

        // The shipped config must pass the cross-config reference check (EX-12).
        cfg.ValidateAgainstCombat(TestConfig.LoadDefault());
    }

    [Fact]
    public void RoguelikeConfig_Load_MissingReferences_ThrowsWithMissingId()
    {
        var exRoom = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_room_ref", root =>
            {
                var chapter = root["chapters"]![0]!.AsObject();
                chapter["roomIds"]!.AsArray()[0] = "room.missing";
            }));
        Assert.Contains("room.missing", exRoom.Message);

        var exBuff = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_buff_ref", root =>
            {
                var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1");
                room["buffPoints"] = new JsonArray(
                    new JsonObject { ["buffId"] = "buff.missing", ["x"] = 1, ["y"] = 1 });
            }));
        Assert.Contains("buff.missing", exBuff.Message);

        var exWeapon = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_weapon_ref", root =>
            {
                root["run"]!["startingWeaponId"] = "weapon.missing";
            }));
        Assert.Contains("weapon.missing", exWeapon.Message);

        var exStock = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_stock_ref", root =>
            {
                root["merchant"]!["stock"] = new JsonArray("weapon.missing");
            }));
        Assert.Contains("weapon.missing", exStock.Message);
    }

    [Fact]
    public void RoguelikeConfig_Load_InvalidRoomOrWeaponShape_Throws()
    {
        // EX-11: shop room must have no enemies.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_shop", root =>
            {
                var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_shop");
                room["enemyCount"] = 1;
            }));

        // battle room needs enemies.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_battle", root =>
            {
                var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_r1");
                room["enemyPool"] = new JsonArray();
                room["enemyCount"] = 0;
            }));

        // upgradeCosts length must equal levels length - 1.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_bad_costs", root =>
            {
                var weapon = TestConfig.RoguelikeNode(root, "weapons", "weapon.pistol");
                var costs = weapon["upgradeCosts"]!.AsArray();
                costs.RemoveAt(costs.Count - 1);
            }));

        // weapon hold is required and must be one / two.
        var exHoldMissing = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_hold_missing", root =>
            {
                TestConfig.RoguelikeNode(root, "weapons", "weapon.pistol").Remove("hold");
            }));
        Assert.Contains("weapon.pistol", exHoldMissing.Message);

        var exHoldInvalid = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_hold_invalid", root =>
            {
                TestConfig.RoguelikeNode(root, "weapons", "weapon.smg")["hold"] = "three";
            }));
        Assert.Contains("weapon.smg", exHoldInvalid.Message);
    }

    [Fact]
    public void RoguelikeConfig_Load_ChapterBossRoomRules_ThrowWithChapterAndRoomId()
    {
        // EX-16: missing boss room.
        var missing = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_no_boss", root =>
            {
                var chapter = root["chapters"]![1]!.AsObject();
                chapter["roomIds"]!.AsArray().RemoveAt(chapter["roomIds"]!.AsArray().Count - 1);
            }));
        Assert.Contains("chapter.2", missing.Message);
        Assert.Contains("room.c2_elite", missing.Message);

        // EX-16: more than one boss room.
        var multiple = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_two_boss", root =>
            {
                var chapter = root["chapters"]![0]!.AsObject();
                chapter["roomIds"]!.AsArray().Add("room.c2_boss");
            }));
        Assert.Contains("chapter.1", multiple.Message);
        Assert.Contains("room.c1_boss", multiple.Message);
        Assert.Contains("room.c2_boss", multiple.Message);

        // EX-16: boss room is not the last room.
        var notLast = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_boss_not_last", root =>
            {
                var roomIds = root["chapters"]![0]!.AsObject()["roomIds"]!.AsArray();
                var last = roomIds[roomIds.Count - 1]!.DeepClone();
                var prev = roomIds[roomIds.Count - 2]!.DeepClone();
                roomIds[roomIds.Count - 1] = prev;
                roomIds[roomIds.Count - 2] = last;
            }));
        Assert.Contains("chapter.1", notLast.Message);
        Assert.Contains("room.c1_boss", notLast.Message);
    }

    [Fact]
    public void RoguelikeConfig_Load_BossRoomShape_Throws()
    {
        // EX-11: boss room enemyCount must be 1.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_boss_count", root =>
            {
                TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["enemyCount"] = 2;
            }));

        // EX-11: boss room enemyPool must be exactly one entry.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_boss_pool2", root =>
            {
                TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["enemyPool"] =
                    new JsonArray("enemy.boss_c1", "enemy.boss_c2");
            }));

        // EX-11: boss room enemyPool must be a boss enemy id.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadRoguelikeVariant("rl_boss_pool_regular", root =>
            {
                TestConfig.RoguelikeNode(root, "rooms", "room.c1_boss")["enemyPool"] = new JsonArray("enemy.a");
            }));
    }

    [Fact]
    public void RoguelikeConfig_ValidateAgainstCombat_BossRules_Throw()
    {
        var rl = TestConfig.LoadRoguelikeDefault();
        var def = TestConfig.LoadDefault();

        // EX-12: boss room enemyPool[0] points to an enemy without a boss section.
        var noBossEnemies = def.Enemies.Select(e => e.Id == "enemy.boss_c1"
            ? new EnemyConfig
            {
                Id = e.Id,
                MaxHp = e.MaxHp,
                HitFlashMs = e.HitFlashMs,
                Speed = e.Speed,
                ContactDamage = e.ContactDamage,
                ContactCooldownMs = e.ContactCooldownMs,
            }
            : e).ToList();
        var noBoss = new CombatConfig
        {
            Version = def.Version,
            Map = def.Map,
            Enemies = noBossEnemies,
            Weapon = def.Weapon,
            Player = def.Player,
            Run = def.Run,
        };
        var exBoss = Assert.Throws<InvalidDataException>(() => rl.ValidateAgainstCombat(noBoss));
        Assert.Contains("room.c1_boss", exBoss.Message);
        Assert.Contains("enemy.boss_c1", exBoss.Message);
        Assert.Contains("boss section", exBoss.Message);

        // EX-12: enemyRewards must cover every combat.json enemy id.
        var missingReward = TestConfig.LoadRoguelikeVariant("rl_missing_boss_reward", root =>
        {
            var rewards = root["enemyRewards"]!.AsArray();
            for (int i = rewards.Count - 1; i >= 0; i--)
            {
                if ((string?)rewards[i]!["id"] == "enemy.boss_c2")
                {
                    rewards.RemoveAt(i);
                }
            }
        });
        var exReward = Assert.Throws<InvalidDataException>(() => missingReward.ValidateAgainstCombat(def));
        Assert.Contains("enemy.boss_c2", exReward.Message);

        // EX-12: summonEnemyId must be a defined regular enemy (not a boss / unknown).
        var bossC2 = def.Enemies.Single(e => e.Id == "enemy.boss_c2");
        var bossTarget = new BossConfig
        {
            Phase2HpPercent = bossC2.Boss!.Phase2HpPercent,
            AttackIntervalMs = bossC2.Boss.AttackIntervalMs,
            Phase1Attacks = new[]
            {
                new BossAttackConfig { Type = "summon", TelegraphMs = 600, SummonEnemyId = "enemy.boss_c1", SummonCount = 2 },
            },
            Phase2Attacks = bossC2.Boss.Phase2Attacks,
        };
        var summonEnemies = def.Enemies.Select(e => e.Id == "enemy.boss_c2"
            ? new EnemyConfig
            {
                Id = e.Id,
                MaxHp = e.MaxHp,
                HitFlashMs = e.HitFlashMs,
                Speed = e.Speed,
                ContactDamage = e.ContactDamage,
                ContactCooldownMs = e.ContactCooldownMs,
                Boss = bossTarget,
            }
            : e).ToList();
        var summonBoss = new CombatConfig
        {
            Version = def.Version,
            Map = def.Map,
            Enemies = summonEnemies,
            Weapon = def.Weapon,
            Player = def.Player,
            Run = def.Run,
        };
        var exSummonBoss = Assert.Throws<InvalidDataException>(() => rl.ValidateAgainstCombat(summonBoss));
        Assert.Contains("summonEnemyId", exSummonBoss.Message);
        Assert.Contains("enemy.boss_c1", exSummonBoss.Message);

        var unknownTarget = new BossConfig
        {
            Phase2HpPercent = bossC2.Boss!.Phase2HpPercent,
            AttackIntervalMs = bossC2.Boss.AttackIntervalMs,
            Phase1Attacks = new[]
            {
                new BossAttackConfig { Type = "summon", TelegraphMs = 600, SummonEnemyId = "enemy.x", SummonCount = 2 },
            },
            Phase2Attacks = bossC2.Boss.Phase2Attacks,
        };
        var unknownEnemies = def.Enemies.Select(e => e.Id == "enemy.boss_c2"
            ? new EnemyConfig
            {
                Id = e.Id,
                MaxHp = e.MaxHp,
                HitFlashMs = e.HitFlashMs,
                Speed = e.Speed,
                ContactDamage = e.ContactDamage,
                ContactCooldownMs = e.ContactCooldownMs,
                Boss = unknownTarget,
            }
            : e).ToList();
        var summonUnknown = new CombatConfig
        {
            Version = def.Version,
            Map = def.Map,
            Enemies = unknownEnemies,
            Weapon = def.Weapon,
            Player = def.Player,
            Run = def.Run,
        };
        var exSummonUnknown = Assert.Throws<InvalidDataException>(() => rl.ValidateAgainstCombat(summonUnknown));
        Assert.Contains("summonEnemyId", exSummonUnknown.Message);
        Assert.Contains("enemy.x", exSummonUnknown.Message);
    }

    [Fact]
    public void RoguelikeConfig_ValidateAgainstCombat_UnknownEnemyPool_Throws()
    {
        var cfg = TestConfig.LoadRoguelikeVariant("rl_unknown_enemy", root =>
        {
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_elite");
            room["enemyPool"] = new JsonArray("enemy.c");
        });

        var combatRoot = TestPaths.ReadCombatJson();
        var enemies = combatRoot["enemies"]!.AsArray();
        for (int i = enemies.Count - 1; i >= 0; i--)
        {
            if ((string?)enemies[i]!["id"] == "enemy.c")
            {
                enemies.RemoveAt(i);
            }
        }

        var dir = Path.Combine(AppContext.BaseDirectory, "testcfg");
        Directory.CreateDirectory(dir);
        var path = Path.Combine(dir, "rl_combat_no_c.json");
        File.WriteAllText(path, combatRoot.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
        var combat = CombatConfig.Load(path);

        var ex = Assert.Throws<InvalidDataException>(() => cfg.ValidateAgainstCombat(combat));
        Assert.Contains("enemy.c", ex.Message);
        Assert.Throws<InvalidDataException>(() => new RoguelikeRun(cfg, combat, 1));
    }
}
