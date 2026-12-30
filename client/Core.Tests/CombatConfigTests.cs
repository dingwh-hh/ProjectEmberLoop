using Core.Combat;
using Xunit;

namespace Core.Tests;

public class CombatConfigTests
{
    [Fact]
    public void CombatConfig_Load_AndSpawn_UseValuesFromCombatJson()
    {
        var json = TestPaths.ReadCombatJson();
        var cfg = TestConfig.LoadDefault();
        Assert.NotNull(cfg);

        var loop = new CombatLoop(cfg, 7);
        double px = N.D(loop.Player.X);
        double py = N.D(loop.Player.Y);

        var expected = new Dictionary<string, int>();
        foreach (var node in json["enemies"]!.AsArray())
        {
            var e = node!.AsObject();
            var id = (string)e["id"]!;
            expected[id] = (int)e["maxHp"]!;
            loop.SpawnEnemy(id, (float)px, (float)py);
        }

        bool ok = N.D(loop.Player.MaxHp) == (int)json["player"]!["maxHp"]!;
        foreach (var pair in expected)
        {
            var e = loop.Enemies.First(x => x.Id == pair.Key);
            ok &= N.D(e.MaxHp) == pair.Value;
            ok &= N.D(e.Hp) == pair.Value;
        }

        MarkerSink.Emit("hp_from_config", ok ? "True" : "False");
        Assert.True(ok, "enemy/player MaxHp must come from shared/data/combat.json");
    }

    [Fact]
    public void CombatConfig_Load_Default_BossEntries_UseSharedJsonValues()
    {
        var cfg = TestConfig.LoadDefault();
        Assert.Equal(4, cfg.Version);

        var bossC1 = cfg.Enemies.Single(e => e.Id == "enemy.boss_c1");
        Assert.Equal(900, bossC1.MaxHp);
        Assert.NotNull(bossC1.Boss);
        Assert.Equal(50, bossC1.Boss!.Phase2HpPercent);
        Assert.Equal(1600, bossC1.Boss.AttackIntervalMs);
        Assert.Equal(2, bossC1.Boss.Phase1Attacks.Count);
        Assert.Equal(3, bossC1.Boss.Phase2Attacks.Count);
        Assert.Equal("fan", bossC1.Boss.Phase1Attacks[0].Type);
        Assert.Equal("dash", bossC1.Boss.Phase1Attacks[1].Type);

        var bossC2 = cfg.Enemies.Single(e => e.Id == "enemy.boss_c2");
        Assert.Equal(1500, bossC2.MaxHp);
        Assert.NotNull(bossC2.Boss);
        Assert.Equal("summon", bossC2.Boss!.Phase1Attacks[1].Type);
        Assert.Equal("enemy.b", bossC2.Boss.Phase1Attacks[1].SummonEnemyId);
        Assert.Equal(2, bossC2.Boss.Phase1Attacks[1].SummonCount);

        // Regular enemies never carry a boss section in the shipped config.
        Assert.All(cfg.Enemies.Where(e => !e.Id.StartsWith("enemy.boss_", StringComparison.Ordinal)),
            e => Assert.Null(e.Boss));
    }

    [Fact]
    public void CombatConfig_Load_BossRules_Throw()
    {
        // Boss enemy id requires a boss section.
        var exMissing = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadVariant("combat_boss_missing", root =>
            {
                var boss = TestConfig.EnemyNode(root, "enemy.boss_c1");
                boss.Remove("boss");
            }));
        Assert.Contains("enemy.boss_c1", exMissing.Message);

        // Regular enemy must not have a boss section.
        var exForbidden = Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadVariant("combat_regular_boss", root =>
            {
                TestConfig.EnemyNode(root, "enemy.a")["boss"] = root["enemies"]![3]!["boss"]!.DeepClone();
            }));
        Assert.Contains("enemy.a", exForbidden.Message);

        // Unknown boss attack type.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadVariant("combat_boss_type", root =>
            {
                TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["phase1Attacks"]![0]!["type"] = "laser";
            }));

        // Missing required attack parameter for the declared type.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadVariant("combat_boss_fan", root =>
            {
                TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["phase1Attacks"]![0]!.AsObject().Remove("spreadDeg");
            }));

        // Out-of-range phase2HpPercent.
        Assert.Throws<InvalidDataException>(() =>
            TestConfig.LoadVariant("combat_boss_pct", root =>
            {
                TestConfig.EnemyNode(root, "enemy.boss_c1")["boss"]!["phase2HpPercent"] = 95;
            }));
    }
}
