using System.Text.Json;
using System.Text.Json.Serialization;

namespace Core.Config;

/// <summary>
/// Root object of shared/data/combat.json (version 2).
/// Single source of truth for all combat tunables; no numbers are duplicated in code.
/// </summary>
public sealed class CombatConfig
{
    private static readonly JsonSerializerOptions SerializerOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        ReadCommentHandling = JsonCommentHandling.Skip,
        AllowTrailingCommas = true,
    };

    [JsonPropertyName("version")]
    public int Version { get; init; }

    [JsonPropertyName("map")]
    public MapConfig Map { get; init; } = new();

    [JsonPropertyName("enemies")]
    public IReadOnlyList<EnemyConfig> Enemies { get; init; } = Array.Empty<EnemyConfig>();

    [JsonPropertyName("weapon")]
    public WeaponConfig Weapon { get; init; } = new();

    [JsonPropertyName("player")]
    public PlayerConfig Player { get; init; } = new();

    [JsonPropertyName("run")]
    public RunConfig Run { get; init; } = new();

    /// <summary>Loads and validates a combat.json file.</summary>
    public static CombatConfig Load(string path)
    {
        if (string.IsNullOrWhiteSpace(path))
        {
            throw new ArgumentException("combat config path is required", nameof(path));
        }

        if (!File.Exists(path))
        {
            throw new FileNotFoundException($"combat config not found: {path}", path);
        }

        CombatConfig? config;
        try
        {
            config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(path), SerializerOptions);
        }
        catch (JsonException ex)
        {
            throw new InvalidDataException($"combat config is not valid JSON: {path}", ex);
        }

        if (config is null)
        {
            throw new InvalidDataException($"combat config is empty: {path}");
        }

        config.Validate();
        return config;
    }

    private void Validate()
    {
        if (Map is null || Enemies is null || Weapon is null || Player is null || Run is null)
        {
            throw new InvalidDataException("combat config is missing a required section");
        }

        if (Map.Width <= 0 || Map.Height <= 0)
        {
            throw new InvalidDataException("map.width and map.height must be positive");
        }

        if (Weapon.Damage <= 0 || Weapon.CooldownMs <= 0 || Weapon.Knockback < 0 || Weapon.BulletSpeed <= 0)
        {
            throw new InvalidDataException("weapon values are out of range");
        }

        if (Player.MaxHp <= 0 || Player.MoveSpeed <= 0 || Player.ContactRadius < 0)
        {
            throw new InvalidDataException("player values are out of range");
        }

        if (Run.DurationMs <= 0 || Run.KillTarget <= 0 || Run.SpawnIntervalMs <= 0)
        {
            throw new InvalidDataException("run values are out of range");
        }

        if (Enemies.Count == 0)
        {
            throw new InvalidDataException("enemies must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var enemy in Enemies)
        {
            if (enemy is null || string.IsNullOrEmpty(enemy.Id))
            {
                throw new InvalidDataException("every enemy needs a non-empty id");
            }

            if (!ids.Add(enemy.Id))
            {
                throw new InvalidDataException($"duplicate enemy id: {enemy.Id}");
            }

            if (enemy.MaxHp <= 0 || enemy.HitFlashMs < 0 || enemy.Speed <= 0 ||
                enemy.ContactDamage < 0 || enemy.ContactCooldownMs < 0)
            {
                throw new InvalidDataException($"enemy values are out of range: {enemy.Id}");
            }
        }
    }
}
