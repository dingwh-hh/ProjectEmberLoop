using System.Text.Json.Nodes;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>Small builders for mutated roguelike.json copies used by the roguelike tests.</summary>
internal static class RogueTestKit
{
    /// <summary>
    /// Trims chapters to the first one and sets its roomIds to [roomId, room.c1_boss].
    /// The trailing boss room keeps the chapter valid under EX-16 (exactly one boss room, last).
    /// </summary>
    public static void SingleRoom(JsonObject root, string roomId)
    {
        var chapters = root["chapters"]!.AsArray();
        while (chapters.Count > 1)
        {
            chapters.RemoveAt(chapters.Count - 1);
        }

        var first = chapters[0]!.AsObject();
        first["roomIds"] = new JsonArray(roomId, "room.c1_boss");
    }

    /// <summary>Single boss room as chapter 1 (chapter 2 keeps the shipped config).</summary>
    public static RoguelikeConfig BossRoomVariant(string name, string bossRoomId, Action<JsonObject>? mutate = null)
    {
        return TestConfig.LoadRoguelikeVariant(name, root =>
        {
            root["chapters"]![0]!["roomIds"] = new JsonArray(bossRoomId);
            mutate?.Invoke(root);
        });
    }

    /// <summary>Turns a room into a quick battle room (one/low-hp enemies, fast spawn, strong enemy speed).</summary>
    public static void FastBattle(
        JsonObject root,
        string roomId,
        int enemyCount = 1,
        int exitX = 900,
        int exitY = 270,
        int? xp = null,
        int? gold = null,
        int? spawnIntervalMs = null,
        string enemyId = "enemy.a",
        int hpPercent = 50)
    {
        var room = TestConfig.RoguelikeNode(root, "rooms", roomId);
        room["type"] = "battle";
        room["enemyPool"] = new JsonArray(enemyId);
        room["enemyCount"] = enemyCount;
        room["spawnIntervalMs"] = spawnIntervalMs ?? 100;
        room["enemyHpPercent"] = hpPercent;
        room["enemyDamagePercent"] = 50;
        room["enemySpeedPercent"] = 300;
        room["exit"] = new JsonObject { ["x"] = exitX, ["y"] = exitY };
        room["buffPoints"] = new JsonArray();

        if (xp.HasValue)
        {
            TestConfig.RoguelikeNode(root, "enemyRewards", "enemy.a")["xp"] = xp.Value;
        }

        if (gold.HasValue)
        {
            TestConfig.RoguelikeNode(root, "enemyRewards", "enemy.a")["gold"] = gold.Value;
        }
    }

    /// <summary>Replaces the skill pool with a single skill (optional maxStacks override).</summary>
    public static void SingleSkill(JsonObject root, string skillId, int? maxStacks = null)
    {
        JsonObject? chosen = null;
        foreach (var node in root["skills"]!.AsArray())
        {
            var skill = node!.AsObject();
            if ((string?)skill["id"] == skillId)
            {
                chosen = skill.DeepClone().AsObject();
                break;
            }
        }

        Assert.NotNull(chosen);
        if (maxStacks.HasValue)
        {
            chosen!["maxStacks"] = maxStacks.Value;
        }

        root["skills"] = new JsonArray(chosen);
    }

    /// <summary>Single battle room c1_r1 with one killable enemy that grants 10 xp and triggers first level-up.</summary>
    public static RoguelikeConfig SingleSkillVariant(string name, string skillId, Action<JsonObject>? mutate = null)
    {
        return TestConfig.LoadRoguelikeVariant(name, root =>
        {
            SingleRoom(root, "room.c1_r1");
            FastBattle(root, "room.c1_r1", xp: 10, gold: 0);
            SingleSkill(root, skillId);
            root["run"]!["levelUpBaseXp"] = 10;
            root["run"]!["levelUpXpStep"] = 0;
            mutate?.Invoke(root);
        });
    }

    /// <summary>Single shop room c1_shop with the exit far from the room center.</summary>
    public static RoguelikeConfig ShopVariant(string name, Action<JsonObject>? mutate = null)
    {
        return TestConfig.LoadRoguelikeVariant(name, root =>
        {
            SingleRoom(root, "room.c1_shop");
            var room = TestConfig.RoguelikeNode(root, "rooms", "room.c1_shop");
            room["buffPoints"] = new JsonArray();
            room["exit"] = new JsonObject { ["x"] = 900, ["y"] = 270 };
            mutate?.Invoke(root);
        });
    }

    /// <summary>Replaces one boss attack list (phase 1 / phase 2) of a boss enemy in a combat.json copy.</summary>
    public static void SetBossAttacks(JsonObject combatRoot, string enemyId, int phase, JsonArray attacks)
    {
        var enemy = TestConfig.EnemyNode(combatRoot, enemyId);
        enemy["boss"]!["phase" + phase + "Attacks"] = attacks;
    }

    /// <summary>Sets the starting pistol's per-level damage / knockback / bulletSpeed (RoguelikeRun uses roguelike.json weapons).</summary>
    public static void SetPistol(JsonObject root, int? damage = null, int? knockback = null, int? bulletSpeed = null)
    {
        var pistol = TestConfig.RoguelikeNode(root, "weapons", "weapon.pistol");
        foreach (var node in pistol["levels"]!.AsArray())
        {
            var level = node!.AsObject();
            if (damage.HasValue)
            {
                level["damage"] = damage.Value;
            }

            if (knockback.HasValue)
            {
                level["knockback"] = knockback.Value;
            }

            if (bulletSpeed.HasValue)
            {
                level["bulletSpeed"] = bulletSpeed.Value;
            }
        }
    }

    /// <summary>Player starts at (480, 270); 8 ticks up lands at (480, 246), 46 px from the merchant (480, 200).</summary>
    public static void WalkUpToMerchant(RoguelikeRun run, int ticks = 8)
    {
        for (int i = 0; i < ticks; i++)
        {
            run.Step(0f, -1f);
        }
    }

    /// <summary>
    /// Walks from the room entry point (480, 270) out through the exit without crossing the street car rows:
    /// drop into the lane below every car (y >= 440), run right past the car row (x >= 736, left of the south
    /// traffic light at x 773..787), rise above the south traffic light (y &lt;= 417), run right past it
    /// (x >= 800), rise to the exit lane (y &lt;= 246) and approach the exit. Stops as soon as the room changes
    /// or the run finishes; works for street, subway and the wall-only rooms alike (no-op waypoints when the
    /// lane is already met).
    /// </summary>
    public static void WalkOutOfRoom(RoguelikeRun run, string what, int maxTicks = 2500)
    {
        string roomId = run.CurrentRoomId;
        bool Left() => run.IsFinished || run.CurrentRoomId != roomId;

        StepUntil(run, () => Left() || run.Player.Y >= 440f, maxTicks, what + " (drop below the car rows)", my: 1f);
        if (!Left())
        {
            StepUntil(run, () => Left() || run.Player.X >= 736f, maxTicks, what + " (run right below the car row)", mx: 1f);
        }

        if (!Left())
        {
            StepUntil(run, () => Left() || run.Player.Y <= 417f, maxTicks, what + " (rise above the south traffic light)", my: -1f);
        }

        if (!Left())
        {
            StepUntil(run, () => Left() || run.Player.X >= 800f, maxTicks, what + " (run right past the south traffic light)", mx: 1f);
        }

        if (!Left())
        {
            StepUntil(run, () => Left() || run.Player.Y <= 246f, maxTicks, what + " (rise to the exit lane)", my: -1f);
        }

        if (!Left())
        {
            StepUntil(run, () => Left(), maxTicks, what + " (reach the exit)", mx: 1f);
        }
    }

    public static void StepUntil(
        RoguelikeRun run,
        Func<bool> done,
        int maxTicks,
        string what,
        float mx = 0f,
        float my = 0f)
    {
        for (int i = 0; i < maxTicks && !done(); i++)
        {
            // A level-up three-choice pauses the run (RG-7 / EX-3); pick the first offered
            // skill so stepping can continue. Tests that inspect the paused choice stop the
            // loop on CurrentChoice before this path runs.
            if (run.CurrentChoice is not null)
            {
                PickOfferedSkill(run);
                continue;
            }

            run.Step(mx, my);
        }

        Assert.True(done(), $"condition not reached within {maxTicks} ticks: {what}");
    }

    public static void PickOfferedSkill(RoguelikeRun run)
    {
        var choice = run.CurrentChoice;
        if (choice is null)
        {
            return;
        }

        foreach (var id in choice.SkillIds)
        {
            if (run.ChooseSkill(id))
            {
                return;
            }
        }

        Assert.Fail("no offered skill could be chosen");
    }
}
