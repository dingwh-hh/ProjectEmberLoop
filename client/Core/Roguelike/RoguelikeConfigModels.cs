using System.Text.Json.Serialization;

namespace Core.Roguelike;

/// <summary>run section of roguelike.json.</summary>
public sealed class RoguelikeRunConfig
{
    [JsonPropertyName("startingWeaponId")]
    public string StartingWeaponId { get; init; } = string.Empty;

    [JsonPropertyName("startingGold")]
    public int StartingGold { get; init; }

    [JsonPropertyName("maxLevel")]
    public int MaxLevel { get; init; }

    [JsonPropertyName("levelUpBaseXp")]
    public int LevelUpBaseXp { get; init; }

    [JsonPropertyName("levelUpXpStep")]
    public int LevelUpXpStep { get; init; }

    [JsonPropertyName("levelUpChoiceCount")]
    public int LevelUpChoiceCount { get; init; }

    [JsonPropertyName("buffPickupRadius")]
    public int BuffPickupRadius { get; init; }

    [JsonPropertyName("doorRadius")]
    public int DoorRadius { get; init; }
}

/// <summary>enemyRewards[] entry.</summary>
public sealed class RoguelikeEnemyRewardConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("xp")]
    public int Xp { get; init; }

    [JsonPropertyName("gold")]
    public int Gold { get; init; }
}

/// <summary>chapters[] entry.</summary>
public sealed class RoguelikeChapterConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("name")]
    public string Name { get; init; } = string.Empty;

    [JsonPropertyName("roomIds")]
    public IReadOnlyList<string> RoomIds { get; init; } = Array.Empty<string>();
}

/// <summary>rooms[].exit coordinates.</summary>
public sealed class RoguelikeExitConfig
{
    [JsonPropertyName("x")]
    public int X { get; init; }

    [JsonPropertyName("y")]
    public int Y { get; init; }
}

/// <summary>rooms[].buffPoints[] entry.</summary>
public sealed class RoguelikeBuffPointConfig
{
    [JsonPropertyName("buffId")]
    public string BuffId { get; init; } = string.Empty;

    [JsonPropertyName("x")]
    public int X { get; init; }

    [JsonPropertyName("y")]
    public int Y { get; init; }
}

/// <summary>rooms[] entry.</summary>
public sealed class RoguelikeRoomConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("type")]
    public string Type { get; init; } = string.Empty;

    [JsonPropertyName("enemyPool")]
    public IReadOnlyList<string> EnemyPool { get; init; } = Array.Empty<string>();

    [JsonPropertyName("enemyCount")]
    public int EnemyCount { get; init; }

    [JsonPropertyName("spawnIntervalMs")]
    public int SpawnIntervalMs { get; init; }

    [JsonPropertyName("enemyHpPercent")]
    public int EnemyHpPercent { get; init; }

    [JsonPropertyName("enemyDamagePercent")]
    public int EnemyDamagePercent { get; init; }

    [JsonPropertyName("enemySpeedPercent")]
    public int EnemySpeedPercent { get; init; }

    [JsonPropertyName("exit")]
    public RoguelikeExitConfig Exit { get; init; } = new();

    [JsonPropertyName("buffPoints")]
    public IReadOnlyList<RoguelikeBuffPointConfig> BuffPoints { get; init; } = Array.Empty<RoguelikeBuffPointConfig>();
}

/// <summary>skills[] entry.</summary>
public sealed class RoguelikeSkillConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("name")]
    public string Name { get; init; } = string.Empty;

    [JsonPropertyName("family")]
    public string Family { get; init; } = string.Empty;

    [JsonPropertyName("effect")]
    public string Effect { get; init; } = string.Empty;

    [JsonPropertyName("value")]
    public int Value { get; init; }

    [JsonPropertyName("maxStacks")]
    public int MaxStacks { get; init; }

    [JsonPropertyName("description")]
    public string Description { get; init; } = string.Empty;
}

/// <summary>buffs[] entry.</summary>
public sealed class RoguelikeBuffConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("name")]
    public string Name { get; init; } = string.Empty;

    [JsonPropertyName("effect")]
    public string Effect { get; init; } = string.Empty;

    [JsonPropertyName("value")]
    public int Value { get; init; }

    [JsonPropertyName("maxStacks")]
    public int MaxStacks { get; init; }

    [JsonPropertyName("description")]
    public string Description { get; init; } = string.Empty;
}

/// <summary>merchant section.</summary>
public sealed class RoguelikeMerchantConfig
{
    [JsonPropertyName("x")]
    public int X { get; init; }

    [JsonPropertyName("y")]
    public int Y { get; init; }

    [JsonPropertyName("interactRadius")]
    public int InteractRadius { get; init; }

    [JsonPropertyName("stock")]
    public IReadOnlyList<string> Stock { get; init; } = Array.Empty<string>();
}

/// <summary>weapons[].levels[] entry.</summary>
public sealed class RoguelikeWeaponLevelConfig
{
    [JsonPropertyName("damage")]
    public int Damage { get; init; }

    [JsonPropertyName("cooldownMs")]
    public int CooldownMs { get; init; }

    [JsonPropertyName("bulletSpeed")]
    public int BulletSpeed { get; init; }

    [JsonPropertyName("knockback")]
    public int Knockback { get; init; }

    [JsonPropertyName("pellets")]
    public int Pellets { get; init; }

    [JsonPropertyName("spreadDeg")]
    public int SpreadDeg { get; init; }
}

/// <summary>weapons[] entry.</summary>
public sealed class RoguelikeWeaponConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("name")]
    public string Name { get; init; } = string.Empty;

    [JsonPropertyName("hold")]
    public string Hold { get; init; } = string.Empty;

    [JsonPropertyName("price")]
    public int Price { get; init; }

    [JsonPropertyName("levels")]
    public IReadOnlyList<RoguelikeWeaponLevelConfig> Levels { get; init; } = Array.Empty<RoguelikeWeaponLevelConfig>();

    [JsonPropertyName("upgradeCosts")]
    public IReadOnlyList<int> UpgradeCosts { get; init; } = Array.Empty<int>();
}
