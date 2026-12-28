using System.Globalization;
using Core.Combat;
using Xunit;

namespace Core.Tests;

/// <summary>Rules from docs/design/enemy-hurt.md (docs/design/enemy-hurt.md §2).</summary>
public class CombatEnemyHurtTests
{
    private static EnemyState SpawnFresh(CombatLoop loop, string id = "enemy.a")
    {
        loop.SpawnEnemy(id, (float)N.D(loop.Player.X), (float)N.D(loop.Player.Y));
        return loop.Enemies.First(e => e.Id == id);
    }

    private static int WeaponDamageFromConfig()
    {
        var json = TestPaths.ReadCombatJson();
        return (int)json["weapon"]!["damage"]!;
    }

    [Fact]
    public void CombatEnemyHurt_Apply_ReducesHpByDamage_NotDeadYet()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 1);
        var e = SpawnFresh(loop);
        int damage = WeaponDamageFromConfig();
        double hpBefore = N.D(e.Hp);
        Assert.True(hpBefore > damage, "enemy.a must survive a single hit for this test");

        var r = EnemyHurt.Apply(e, damage, 0f, 0f);

        Assert.True(r.Applied);
        Assert.False(r.Died);
        Assert.Equal(hpBefore - damage, N.D(r.HpAfter));
        Assert.Equal(hpBefore - damage, N.D(e.Hp));
        Assert.False(e.IsDead);
    }

    [Fact]
    public void CombatEnemyHurt_Apply_ExactLethal_KillsEnemy()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 2);
        var e = SpawnFresh(loop);
        int lethal = (int)N.D(e.Hp); // hp exactly equals damage -> dead (enemy-hurt.md §2.2.3)

        var r = EnemyHurt.Apply(e, lethal, 0f, 0f);

        Assert.True(r.Applied);
        Assert.True(r.Died);
        Assert.Equal(0.0, N.D(r.HpAfter));
        Assert.Equal(0.0, N.D(e.Hp));
        Assert.True(e.IsDead);
        MarkerSink.Emit("killed", r.Died ? "True" : "False");
    }

    [Fact]
    public void CombatEnemyHurt_Apply_Overkill_ClampsHpToZero_NeverNegative()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 3);
        var e = SpawnFresh(loop);

        var r = EnemyHurt.Apply(e, 999, 0f, 0f);

        Assert.True(r.Applied);
        Assert.True(r.Died);
        Assert.Equal(0.0, N.D(r.HpAfter));
        Assert.Equal(0.0, N.D(e.Hp));
        Assert.True(e.IsDead);
        MarkerSink.Emit("hp_floor", ((int)N.D(r.HpAfter)).ToString(CultureInfo.InvariantCulture));
    }

    [Fact]
    public void CombatEnemyHurt_Apply_OnDeadEnemy_IsIgnored_NoDamageNoKnockback()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 4);
        var e = SpawnFresh(loop);
        var lethal = EnemyHurt.Apply(e, 999, 0f, 0f);
        Assert.True(lethal.Died);

        double xBefore = N.D(e.X);
        double yBefore = N.D(e.Y);

        var r = EnemyHurt.Apply(e, 10, 1f, 0f);

        Assert.False(r.Applied);
        Assert.Equal(0.0, N.D(r.HpAfter));
        Assert.Equal(0.0, N.D(e.Hp));
        Assert.True(e.IsDead);
        Check.Close(xBefore, N.D(e.X), 1e-4, "dead enemy must not be knocked back");
        Check.Close(yBefore, N.D(e.Y), 1e-4, "dead enemy must not be knocked back");
        MarkerSink.Emit("hit_after_death", ((int)N.D(r.HpAfter)).ToString(CultureInfo.InvariantCulture));
    }
}
