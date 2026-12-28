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

        Assert.Equal(1, cfg.Version);
        Assert.Equal("weapon.pistol", cfg.Run.StartingWeaponId);
        Assert.Equal(0, cfg.Run.StartingGold);
        Assert.Equal(20, cfg.Run.MaxLevel);
        Assert.Equal(3, cfg.Run.LevelUpChoiceCount);
        Assert.Equal(2, cfg.Chapters.Count);
        Assert.Equal(4, cfg.Chapters[0].RoomIds.Count);
        Assert.Equal(5, cfg.Chapters[1].RoomIds.Count);
        Assert.Equal(9, cfg.Rooms.Count);
        Assert.Equal(10, cfg.Skills.Count);
        Assert.Equal(3, cfg.Buffs.Count);
        Assert.Equal(3, cfg.Weapons.Count);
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
