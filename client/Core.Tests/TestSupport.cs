using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;
using Core.Config;
using Core.Roguelike;
using Xunit;

namespace Core.Tests;

/// <summary>Numeric helper so tests do not depend on int/long/float/double field types.</summary>
internal static class N
{
    public static double D(object? value) => Convert.ToDouble(value, CultureInfo.InvariantCulture);
}

internal static class Check
{
    public static void Close(double expected, double actual, double tolerance, string what)
    {
        Assert.True(
            Math.Abs(expected - actual) <= tolerance,
            $"{what}: expected {expected} (+/-{tolerance}) but was {actual}");
    }
}

internal static class TestPaths
{
    public static string CombatJsonPath()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        for (int i = 0; i < 12 && dir != null; i++, dir = dir.Parent)
        {
            var candidate = Path.Combine(dir.FullName, "shared", "data", "combat.json");
            if (File.Exists(candidate))
            {
                return candidate;
            }
        }

        throw new FileNotFoundException("shared/data/combat.json not found above " + AppContext.BaseDirectory);
    }

    public static JsonObject ReadCombatJson() =>
        JsonNode.Parse(File.ReadAllText(CombatJsonPath()))!.AsObject();

    public static string RoguelikeJsonPath()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        for (int i = 0; i < 12 && dir != null; i++, dir = dir.Parent)
        {
            var candidate = Path.Combine(dir.FullName, "shared", "data", "roguelike.json");
            if (File.Exists(candidate))
            {
                return candidate;
            }
        }

        throw new FileNotFoundException("shared/data/roguelike.json not found above " + AppContext.BaseDirectory);
    }

    public static JsonObject ReadRoguelikeJson() =>
        JsonNode.Parse(File.ReadAllText(RoguelikeJsonPath()))!.AsObject();
}

internal static class TestConfig
{
    public static CombatConfig LoadDefault() => CombatConfig.Load(TestPaths.CombatJsonPath());

    /// <summary>Writes a mutated copy of shared/data/combat.json under bin/ and loads it.</summary>
    public static CombatConfig LoadVariant(string name, Action<JsonObject> mutate)
    {
        var root = TestPaths.ReadCombatJson();
        mutate(root);
        var dir = Path.Combine(AppContext.BaseDirectory, "testcfg");
        Directory.CreateDirectory(dir);
        var path = Path.Combine(dir, name + ".json");
        File.WriteAllText(path, root.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
        return CombatConfig.Load(path);
    }

    public static JsonObject EnemyNode(JsonObject root, string id)
    {
        foreach (var node in root["enemies"]!.AsArray())
        {
            var e = node!.AsObject();
            if ((string?)e["id"] == id)
            {
                return e;
            }
        }

        throw new InvalidOperationException("enemy not found in combat.json: " + id);
    }

    public static RoguelikeConfig LoadRoguelikeDefault() => RoguelikeConfig.Load(TestPaths.RoguelikeJsonPath());

    /// <summary>Writes a mutated copy of shared/data/roguelike.json under bin/ and loads it.</summary>
    public static RoguelikeConfig LoadRoguelikeVariant(string name, Action<JsonObject> mutate)
    {
        var root = TestPaths.ReadRoguelikeJson();
        mutate(root);
        var dir = Path.Combine(AppContext.BaseDirectory, "testcfg");
        Directory.CreateDirectory(dir);
        var path = Path.Combine(dir, name + ".json");
        File.WriteAllText(path, root.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
        return RoguelikeConfig.Load(path);
    }

    public static JsonObject RoguelikeNode(JsonObject root, string arrayKey, string id)
    {
        foreach (var node in root[arrayKey]!.AsArray())
        {
            var item = node!.AsObject();
            if ((string?)item["id"] == id)
            {
                return item;
            }
        }

        throw new InvalidOperationException($"{id} not found in roguelike.json[{arrayKey}]");
    }
}

/// <summary>
/// Writes "key= value" marker lines to bin/.../markers/*.txt.
/// client/Core.Tests/Directory.Build.targets prints them to stdout after VSTest,
/// because dotnet test hides Console/ITestOutputHelper output of passing tests.
/// </summary>
internal static class MarkerSink
{
    private static readonly object Gate = new();
    private static readonly string Dir = Path.Combine(AppContext.BaseDirectory, "markers");

    static MarkerSink()
    {
        try
        {
            if (Directory.Exists(Dir))
            {
                Directory.Delete(Dir, true);
            }
        }
        catch
        {
            // stale markers are harmless; never fail a test run because of cleanup
        }

        Directory.CreateDirectory(Dir);
    }

    public static void Emit(string key, string value)
    {
        lock (Gate)
        {
            Directory.CreateDirectory(Dir);
            File.WriteAllText(Path.Combine(Dir, key + ".txt"), key + "= " + value + Environment.NewLine);
        }
    }
}
