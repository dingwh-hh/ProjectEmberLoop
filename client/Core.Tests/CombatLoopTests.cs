using Core.Combat;
using Xunit;

namespace Core.Tests;

/// <summary>Rules from docs/design/combat-loop.md (20 ms tick, auto-fire, contact, ending priority).</summary>
public class CombatLoopTests
{
    private static double MapW() => (double)TestPaths.ReadCombatJson()["map"]!["width"]!;
    private static double MapH() => (double)TestPaths.ReadCombatJson()["map"]!["height"]!;
    private static double PlayerX(CombatLoop loop) => N.D(loop.Player.X);
    private static double PlayerY(CombatLoop loop) => N.D(loop.Player.Y);

    private static EnemyState? FindEnemy(CombatLoop loop, string id) =>
        loop.Enemies.FirstOrDefault(e => e.Id == id);

    private static void StepUntil(CombatLoop loop, Func<bool> done, int maxTicks, string what)
    {
        for (int i = 0; i < maxTicks && !done(); i++)
        {
            loop.Step(0f, 0f);
        }

        Assert.True(done(), $"condition not reached within {maxTicks} ticks: {what}");
    }

    /// <summary>Spawns an enemy at the same Y as the player, horizontally offset on the side with map room.</summary>
    private static void PlaceEnemyNear(CombatLoop loop, string id, double distance)
    {
        double mapW = MapW();
        double px = PlayerX(loop);
        double py = PlayerY(loop);
        double x = px + distance <= mapW - 2 ? px + distance : px - distance;
        loop.SpawnEnemy(id, (float)x, (float)py);
    }

    // ---------- AC-1.1: auto fire + damage from combat.json ----------

    [Fact]
    public void CombatLoop_AutoFire_HitsEnemy_HpReducedByWeaponDamage()
    {
        var json = TestPaths.ReadCombatJson();
        int weaponDamage = (int)json["weapon"]!["damage"]!;
        var loop = new CombatLoop(TestConfig.LoadDefault(), 11);
        PlaceEnemyNear(loop, "enemy.a", 60);
        var spawned = FindEnemy(loop, "enemy.a")!;
        int hpBefore = (int)N.D(spawned.Hp);

        StepUntil(loop, () => (int)N.D(FindEnemy(loop, "enemy.a")!.Hp) < hpBefore, 100, "enemy.a takes one hit");

        var e = FindEnemy(loop, "enemy.a")!;
        int hpAfter = (int)N.D(e.Hp);
        Assert.Equal(hpBefore - weaponDamage, hpAfter);
        Assert.Equal(0.0, N.D(loop.Kills));
        Assert.Equal("Running", loop.Result.ToString());
        MarkerSink.Emit("enemy_hurt_hp", hpAfter.ToString(System.Globalization.CultureInfo.InvariantCulture));
    }

    // ---------- AC-1.6: bullet ----------

    [Fact]
    public void CombatLoop_Bullet_IsFiredThenHitsEnemy_AndDisappears()
    {
        var json = TestPaths.ReadCombatJson();
        int weaponDamage = (int)json["weapon"]!["damage"]!;
        var loop = new CombatLoop(TestConfig.LoadDefault(), 12);
        PlaceEnemyNear(loop, "enemy.c", 120);
        int hpBefore = (int)N.D(FindEnemy(loop, "enemy.c")!.Hp);

        bool sawBullet = false;
        for (int i = 0; i < 60 && (int)N.D(FindEnemy(loop, "enemy.c")!.Hp) == hpBefore; i++)
        {
            loop.Step(0f, 0f);
            if (loop.Bullets.Count() > 0)
            {
                sawBullet = true;
            }
        }

        var e = FindEnemy(loop, "enemy.c")!;
        Assert.True(sawBullet, "a bullet must be in flight after firing");
        Assert.Equal(hpBefore - weaponDamage, (int)N.D(e.Hp));
        Assert.Empty(loop.Bullets); // bullet disappears on hit (first hit lands before the next shot)
    }

    [Fact]
    public void CombatLoop_Hit_KnocksEnemyBackAlongBulletDirection()
    {
        var json = TestPaths.ReadCombatJson();
        int knockback = (int)json["weapon"]!["knockback"]!;
        var loop = new CombatLoop(TestConfig.LoadDefault(), 13);
        double mapW = MapW();
        double px = PlayerX(loop);
        double py = PlayerY(loop);
        double ex = px + 60 <= mapW - 2 ? px + 60 : px - 60;
        double dir = ex > px ? 1.0 : -1.0;
        loop.SpawnEnemy("enemy.a", (float)ex, (float)py);

        var e0 = FindEnemy(loop, "enemy.a")!;
        int hpBefore = (int)N.D(e0.Hp);
        double prevX = N.D(e0.X);
        double hitDeltaX = double.NaN;
        for (int i = 0; i < 100; i++)
        {
            loop.Step(0f, 0f);
            var e = FindEnemy(loop, "enemy.a")!;
            double x = N.D(e.X);
            if ((int)N.D(e.Hp) < hpBefore)
            {
                hitDeltaX = (x - prevX) * dir;
                break;
            }

            prevX = x;
        }

        Assert.False(double.IsNaN(hitDeltaX), "enemy.a was never hit");
        Assert.True(
            hitDeltaX > knockback * 0.5,
            $"hit must knock the enemy back along the bullet direction (~{knockback} px), observed {hitDeltaX}");
        Check.Close(py, N.D(FindEnemy(loop, "enemy.a")!.Y), 0.01, "knockback along +X must not move enemy Y");
    }

    // ---------- enemy-hurt: hit flash ----------

    [Fact]
    public void CombatLoop_Hit_StartsHitFlash_ThenExpires()
    {
        var json = TestPaths.ReadCombatJson();
        int flashMs = (int)TestConfig.EnemyNode(json, "enemy.c")["hitFlashMs"]!;
        var loop = new CombatLoop(TestConfig.LoadDefault(), 14);
        PlaceEnemyNear(loop, "enemy.c", 24);
        int hpBefore = (int)N.D(FindEnemy(loop, "enemy.c")!.Hp);

        StepUntil(loop, () => (int)N.D(FindEnemy(loop, "enemy.c")!.Hp) < hpBefore, 100, "enemy.c takes one hit");

        var e = FindEnemy(loop, "enemy.c")!;
        Assert.True(N.D(e.HitFlashRemainingMs) > 0, "hit flash must start after a hit");
        Assert.True(
            N.D(e.HitFlashRemainingMs) <= flashMs + 0.001,
            $"hit flash must not exceed hitFlashMs={flashMs}, was {N.D(e.HitFlashRemainingMs)}");

        for (int i = 0; i < 10; i++)
        {
            loop.Step(0f, 0f); // +200 ms, still before the next shot (cooldown 400 ms)
        }

        e = FindEnemy(loop, "enemy.c")!;
        Assert.True(
            N.D(e.HitFlashRemainingMs) <= 0.001,
            $"hit flash must expire after {flashMs} ms, remaining={N.D(e.HitFlashRemainingMs)}");
    }

    // ---------- AC-1.6: weapon cooldown ----------

    [Fact]
    public void CombatLoop_Weapon_FiresAtMostOncePerCooldown()
    {
        var json = TestPaths.ReadCombatJson();
        int cooldownMs = (int)json["weapon"]!["cooldownMs"]!;
        var loop = new CombatLoop(TestConfig.LoadDefault(), 16);
        PlaceEnemyNear(loop, "enemy.c", 300); // far enough that two bullets are in flight together

        var shotTimes = new List<long>();
        int prev = 0;
        for (int i = 0; i < 80 && shotTimes.Count < 2; i++)
        {
            loop.Step(0f, 0f);
            int now = loop.Bullets.Count();
            if (now > prev)
            {
                shotTimes.Add((long)Math.Round(N.D(loop.ElapsedMs)));
            }

            prev = now;
        }

        Assert.Equal(2, shotTimes.Count);
        Assert.Equal((long)cooldownMs, shotTimes[1] - shotTimes[0]);
    }

    [Fact]
    public void CombatLoop_NoEnemies_StartsEmpty_AndDoesNotFire()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 15);
        Assert.Empty(loop.Enemies);
        Assert.Empty(loop.Bullets);

        for (int i = 0; i < 10; i++)
        {
            loop.Step(0f, 0f); // 200 ms < spawnIntervalMs (1500 ms): no enemy spawned yet
        }

        Assert.Empty(loop.Enemies);
        Assert.Empty(loop.Bullets);
        Assert.Equal(0.0, N.D(loop.Kills));
        Assert.Equal(200.0, N.D(loop.ElapsedMs));
        Assert.False(loop.IsFinished);
        Assert.Equal("Running", loop.Result.ToString());
    }

    // ---------- AC-1.6: contact damage ----------

    [Fact]
    public void CombatLoop_Contact_DamagesPlayer_WithPerEnemyCooldown()
    {
        var cfg = TestConfig.LoadVariant("contact_cd", root =>
        {
            var e = TestConfig.EnemyNode(root, "enemy.c");
            e["maxHp"] = 9999;
            e["contactDamage"] = 12;
            e["contactCooldownMs"] = 1000;
            root["weapon"]!["damage"] = 1;
            root["weapon"]!["knockback"] = 0;
            root["run"]!["spawnIntervalMs"] = 60000;
        });
        var loop = new CombatLoop(cfg, 17);
        int startHp = (int)N.D(loop.Player.Hp);
        Assert.True(startHp > 50, "player must start with enough hp");
        loop.SpawnEnemy("enemy.c", (float)PlayerX(loop), (float)PlayerY(loop));

        for (int i = 0; i < 45; i++)
        {
            loop.Step(0f, 0f); // 900 ms
        }

        Assert.Equal(startHp - 12, (int)N.D(loop.Player.Hp)); // exactly one contact within cooldown

        for (int i = 0; i < 11; i++)
        {
            loop.Step(0f, 0f); // 1120 ms total -> cooldown (1000 ms) elapsed once
        }

        Assert.Equal(startHp - 24, (int)N.D(loop.Player.Hp));
        Assert.Equal("Running", loop.Result.ToString());
    }

    // ---------- AC-1.6: ending conditions & priority ----------

    [Fact]
    public void CombatLoop_PlayerDies_WhenHpReachesZero_ResultLost_StopsAdvancing()
    {
        var cfg = TestConfig.LoadVariant("player_death", root =>
        {
            var e = TestConfig.EnemyNode(root, "enemy.c");
            e["maxHp"] = 9999;
            e["contactDamage"] = 5;
            e["contactCooldownMs"] = 1000;
            root["player"]!["maxHp"] = 5;
            root["weapon"]!["damage"] = 1;
            root["weapon"]!["knockback"] = 0;
            root["run"]!["spawnIntervalMs"] = 60000;
        });
        var loop = new CombatLoop(cfg, 18);
        loop.SpawnEnemy("enemy.c", (float)PlayerX(loop), (float)PlayerY(loop));

        StepUntil(loop, () => loop.IsFinished, 20, "player dies from contact damage");

        Assert.Equal("Lost", loop.Result.ToString());
        Assert.Equal(0.0, N.D(loop.Player.Hp));
        Assert.Equal(20.0, N.D(loop.ElapsedMs));

        loop.Step(1f, 0f);
        Assert.Equal(20.0, N.D(loop.ElapsedMs)); // finished run must not advance
    }

    [Fact]
    public void CombatLoop_EndsWon_WhenKillTargetReached()
    {
        var cfg = TestConfig.LoadVariant("win", root =>
        {
            root["run"]!["killTarget"] = 1;
            root["run"]!["spawnIntervalMs"] = 60000;
        });
        var loop = new CombatLoop(cfg, 19);
        PlaceEnemyNear(loop, "enemy.a", 24);

        StepUntil(loop, () => loop.IsFinished, 200, "enemy.a is killed and run is won");

        Assert.Equal("Won", loop.Result.ToString());
        Assert.Equal(1.0, N.D(loop.Kills));
        Assert.True(N.D(loop.ElapsedMs) < 300000);
        Assert.Equal(0.0, N.D(loop.ElapsedMs) % 20);
        Assert.False(
            loop.Enemies.Any(e => e.Id == "enemy.a" && !e.IsDead),
            "killed enemy must leave the field");

        loop.Step(0f, 0f);
        Assert.Equal("Won", loop.Result.ToString());
    }

    [Fact]
    public void CombatLoop_EndsTimeout_AtDurationMs()
    {
        var cfg = TestConfig.LoadVariant("timeout", root =>
        {
            root["run"]!["durationMs"] = 1000;
            root["run"]!["spawnIntervalMs"] = 60000;
        });
        var loop = new CombatLoop(cfg, 20);
        for (int i = 0; i < 49; i++)
        {
            loop.Step(0f, 0f);
        }

        Assert.Equal(980.0, N.D(loop.ElapsedMs));
        Assert.False(loop.IsFinished);
        Assert.Equal("Running", loop.Result.ToString());

        loop.Step(0f, 0f);
        Assert.True(loop.IsFinished);
        Assert.Equal("Timeout", loop.Result.ToString());
        Assert.Equal(1000.0, N.D(loop.ElapsedMs));

        loop.Step(1f, 1f);
        Assert.Equal(1000.0, N.D(loop.ElapsedMs));
    }

    [Fact]
    public void CombatLoop_EndPriority_LostBeatsTimeout_OnSameTick()
    {
        // contactDamage 5 every tick (contactCooldownMs=0) x 50 ticks = 250 hp -> dies on tick 50,
        // which is exactly elapsed 1000 ms == durationMs; priority 负 > 胜 > 超时 => Lost.
        var cfg = TestConfig.LoadVariant("priority_lost_timeout", root =>
        {
            var e = TestConfig.EnemyNode(root, "enemy.c");
            e["maxHp"] = 9999;
            e["contactDamage"] = 5;
            e["contactCooldownMs"] = 0;
            root["player"]!["maxHp"] = 250;
            root["weapon"]!["damage"] = 1;
            root["weapon"]!["knockback"] = 0;
            root["run"]!["durationMs"] = 1000;
            root["run"]!["spawnIntervalMs"] = 60000;
        });
        var loop = new CombatLoop(cfg, 21);
        loop.SpawnEnemy("enemy.c", (float)PlayerX(loop), (float)PlayerY(loop));

        StepUntil(loop, () => loop.IsFinished, 120, "run finishes");

        Assert.Equal("Lost", loop.Result.ToString());
        Assert.Equal(1000.0, N.D(loop.ElapsedMs));
        Assert.Equal(0.0, N.D(loop.Player.Hp));
    }

    // ---------- spawn schedule ----------

    [Fact]
    public void CombatLoop_SpawnsEnemies_EverySpawnInterval_RotatingIds()
    {
        var json = TestPaths.ReadCombatJson();
        double mapW = MapW();
        double mapH = MapH();
        int intervalMs = (int)json["run"]!["spawnIntervalMs"]!; // 1500
        var loop = new CombatLoop(TestConfig.LoadDefault(), 22);

        for (int i = 0; i < 74; i++)
        {
            loop.Step(0f, 0f); // 1480 ms < 1500 ms
        }

        Assert.Empty(loop.Enemies);

        for (int i = 0; i < 2; i++)
        {
            loop.Step(0f, 0f); // 1520 ms -> first spawn (at 1500 ms)
        }

        var first = FindEnemy(loop, "enemy.a");
        Assert.NotNull(first);
        Assert.InRange(N.D(first!.X), 0.0, mapW);
        Assert.InRange(N.D(first.Y), 0.0, mapH);

        int toSecond = (intervalMs * 2 + 20 - 1520) / 20; // 1520 ms -> 3020 ms
        for (int i = 0; i < toSecond; i++)
        {
            loop.Step(0f, 0f);
        }

        Assert.NotNull(FindEnemy(loop, "enemy.b"));
        Assert.Null(FindEnemy(loop, "enemy.c"));

        int toThird = (intervalMs * 3 + 20 - (intervalMs * 2 + 20)) / 20; // 3020 ms -> 4520 ms
        for (int i = 0; i < toThird; i++)
        {
            loop.Step(0f, 0f);
        }

        Assert.NotNull(FindEnemy(loop, "enemy.c"));
    }

    [Fact]
    public void CombatLoop_SpawnRotation_FiltersBossEnemies_FourthSpawnIsEnemyA()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 23);

        // 4th spawn happens at 6000 ms (300 ticks); without the boss filter it would be enemy.boss_c1.
        for (int i = 0; i < 300; i++)
        {
            loop.Step(0f, 0f);
        }

        Assert.Contains(loop.Enemies, e => e.Id == "enemy.a");
        Assert.DoesNotContain(loop.Enemies, e => e.Id.StartsWith("enemy.boss_", StringComparison.Ordinal));
    }

    // ---------- player movement ----------

    [Fact]
    public void CombatLoop_PlayerMove_UsesMoveSpeed_AndStaysInsideMap()
    {
        var json = TestPaths.ReadCombatJson();
        double mapW = MapW();
        double mapH = MapH();
        double moveSpeed = (double)json["player"]!["moveSpeed"]!;
        var cfg = TestConfig.LoadVariant("move", root =>
        {
            root["run"]!["spawnIntervalMs"] = 60000;
        });
        var loop = new CombatLoop(cfg, 23);
        double x0 = PlayerX(loop);
        double y0 = PlayerY(loop);
        Assert.InRange(x0, 0.0, mapW);
        Assert.InRange(y0, 0.0, mapH);

        double dirX = x0 + 30 <= mapW ? 1.0 : -1.0;
        for (int i = 0; i < 10; i++)
        {
            loop.Step((float)dirX, 0f); // 200 ms -> moveSpeed * 0.2 px
        }

        Check.Close(x0 + dirX * moveSpeed * 0.2, PlayerX(loop), 0.5, "player x after 10 ticks of move");
        Check.Close(y0, PlayerY(loop), 0.01, "player y must not change when moveY=0");

        for (int i = 0; i < 1000; i++)
        {
            loop.Step((float)dirX, 0f); // 20 s -> far beyond the map edge
        }

        double xEnd = PlayerX(loop);
        Assert.InRange(xEnd, 0.0, mapW);
        if (dirX > 0)
        {
            Assert.True(xEnd >= mapW - 40, $"player should be clamped near the right edge, x={xEnd}");
        }
        else
        {
            Assert.True(xEnd <= 40, $"player should be clamped near the left edge, x={xEnd}");
        }
    }

    // ---------- AC-1.5: determinism ----------

    [Fact]
    public void CombatLoop_Deterministic_SameSeedAndInputs_SameStateHash()
    {
        static string Run(int seed)
        {
            var loop = new CombatLoop(TestConfig.LoadDefault(), seed);
            for (int i = 0; i < 250; i++)
            {
                bool right = i % 40 < 20;
                loop.Step(right ? 1f : 0f, right ? 0f : 1f);
            }

            return loop.StateHash()?.ToString() ?? "";
        }

        string h1 = Run(12345);
        string h2 = Run(12345);

        Assert.False(string.IsNullOrEmpty(h1), "StateHash must be non-empty");
        Assert.Equal(h1, h2);
        MarkerSink.Emit("state_hash", h1);
    }

    // ---------- events ----------

    [Fact]
    public void CombatLoop_DrainEvents_YieldsHitEvent_ThenEmpty()
    {
        var loop = new CombatLoop(TestConfig.LoadDefault(), 24);
        PlaceEnemyNear(loop, "enemy.a", 24);
        int hpBefore = (int)N.D(FindEnemy(loop, "enemy.a")!.Hp);
        StepUntil(loop, () => (int)N.D(FindEnemy(loop, "enemy.a")!.Hp) < hpBefore, 100, "hit");

        int first = 0;
        foreach (var _ in loop.DrainEvents())
        {
            first++;
        }

        Assert.True(first >= 1, "a hit must emit at least one event");

        int second = 0;
        foreach (var _ in loop.DrainEvents())
        {
            second++;
        }

        Assert.Equal(0, second);
    }
}
