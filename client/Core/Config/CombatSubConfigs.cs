using System.Text.Json.Serialization;

namespace Core.Config;

/// <summary>map section: logical play field size in px (1 unit = 1 px).</summary>
public sealed class MapConfig
{
    [JsonPropertyName("width")]
    public int Width { get; init; }

    [JsonPropertyName("height")]
    public int Height { get; init; }
}

/// <summary>enemies[] entry.</summary>
public sealed class EnemyConfig
{
    [JsonPropertyName("id")]
    public string Id { get; init; } = string.Empty;

    [JsonPropertyName("maxHp")]
    public int MaxHp { get; init; }

    [JsonPropertyName("hitFlashMs")]
    public int HitFlashMs { get; init; }

    [JsonPropertyName("speed")]
    public int Speed { get; init; }

    [JsonPropertyName("contactDamage")]
    public int ContactDamage { get; init; }

    [JsonPropertyName("contactCooldownMs")]
    public int ContactCooldownMs { get; init; }

    /// <summary>Boss-only section; required for enemy.boss_c* ids, forbidden on regular enemies.</summary>
    [JsonPropertyName("boss")]
    public BossConfig? Boss { get; init; }
}

/// <summary>enemies[].boss section (docs/design/roguelike-core.md 6.2).</summary>
public sealed class BossConfig
{
    [JsonPropertyName("phase2HpPercent")]
    public int Phase2HpPercent { get; init; }

    [JsonPropertyName("attackIntervalMs")]
    public int AttackIntervalMs { get; init; }

    [JsonPropertyName("phase1Attacks")]
    public IReadOnlyList<BossAttackConfig> Phase1Attacks { get; init; } = Array.Empty<BossAttackConfig>();

    [JsonPropertyName("phase2Attacks")]
    public IReadOnlyList<BossAttackConfig> Phase2Attacks { get; init; } = Array.Empty<BossAttackConfig>();
}

/// <summary>enemies[].boss.*Attacks[] entry; required fields depend on type (docs/design/roguelike-core.md 4.10.4 / 6.2).</summary>
public sealed class BossAttackConfig
{
    [JsonPropertyName("type")]
    public string Type { get; init; } = string.Empty;

    [JsonPropertyName("telegraphMs")]
    public int TelegraphMs { get; init; }

    [JsonPropertyName("count")]
    public int? Count { get; init; }

    [JsonPropertyName("spreadDeg")]
    public int? SpreadDeg { get; init; }

    [JsonPropertyName("bulletSpeed")]
    public int? BulletSpeed { get; init; }

    [JsonPropertyName("bulletDamage")]
    public int? BulletDamage { get; init; }

    [JsonPropertyName("dashSpeed")]
    public int? DashSpeed { get; init; }

    [JsonPropertyName("dashDurationMs")]
    public int? DashDurationMs { get; init; }

    [JsonPropertyName("summonEnemyId")]
    public string? SummonEnemyId { get; init; }

    [JsonPropertyName("summonCount")]
    public int? SummonCount { get; init; }
}

/// <summary>weapon section.</summary>
public sealed class WeaponConfig
{
    [JsonPropertyName("damage")]
    public int Damage { get; init; }

    [JsonPropertyName("cooldownMs")]
    public int CooldownMs { get; init; }

    [JsonPropertyName("knockback")]
    public int Knockback { get; init; }

    [JsonPropertyName("bulletSpeed")]
    public int BulletSpeed { get; init; }
}

/// <summary>player section. contactRadius falls back to 24 when the key is absent.</summary>
public sealed class PlayerConfig
{
    public const int DefaultContactRadius = 24;

    [JsonPropertyName("maxHp")]
    public int MaxHp { get; init; }

    [JsonPropertyName("moveSpeed")]
    public int MoveSpeed { get; init; }

    [JsonPropertyName("contactRadius")]
    public int ContactRadius { get; init; } = DefaultContactRadius;
}

/// <summary>run section.</summary>
public sealed class RunConfig
{
    [JsonPropertyName("durationMs")]
    public int DurationMs { get; init; }

    [JsonPropertyName("killTarget")]
    public int KillTarget { get; init; }

    [JsonPropertyName("spawnIntervalMs")]
    public int SpawnIntervalMs { get; init; }
}
