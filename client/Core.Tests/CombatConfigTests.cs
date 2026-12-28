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
}
