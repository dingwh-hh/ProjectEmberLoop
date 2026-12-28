using System.Text.Json.Nodes;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>Small builders for mutated roguelike.json copies used by the roguelike tests.</summary>
internal static class RogueTestKit
{
    /// <summary>Trims chapters to the first one and sets its roomIds to a single room.</summary>
    public static void SingleRoom(JsonObject root, string roomId)
    {
        var chapters = root["chapters"]!.AsArray();
        while (chapters.Count > 1)
        {
            chapters.RemoveAt(chapters.Count - 1);
        }

        var first = chapters[0]!.AsObject();
        first["roomIds"] = new JsonArray(roomId);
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

    /// <summary>Player starts at (480, 270); 8 ticks up lands at (480, 246), 46 px from the merchant (480, 200).</summary>
    public static void WalkUpToMerchant(RoguelikeRun run, int ticks = 8)
    {
        for (int i = 0; i < ticks; i++)
        {
            run.Step(0f, -1f);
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
            run.Step(mx, my);
        }

        Assert.True(done(), $"condition not reached within {maxTicks} ticks: {what}");
    }
}
