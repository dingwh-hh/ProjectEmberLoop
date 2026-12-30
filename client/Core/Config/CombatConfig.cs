using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;

namespace Core.Config;

/// <summary>
/// Root object of shared/data/combat.json (version 4).
/// Single source of truth for all combat tunables; no numbers are duplicated in code.
/// </summary>
public sealed class CombatConfig
{
    private static readonly Regex BossEnemyIdPattern = new("^enemy\\.boss_c[0-9]+$", RegexOptions.CultureInvariant);
    private static readonly Regex SummonEnemyIdPattern = new("^enemy\\.[a-c]$", RegexOptions.CultureInvariant);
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

            bool isBoss = BossEnemyIdPattern.IsMatch(enemy.Id);
            if (isBoss)
            {
                if (enemy.Boss is null)
                {
                    throw new InvalidDataException($"boss enemy requires a boss section: {enemy.Id}");
                }

                ValidateBoss(enemy);
            }
            else if (enemy.Boss is not null)
            {
                throw new InvalidDataException($"regular enemy must not have a boss section: {enemy.Id}");
            }
        }
    }

    private static void ValidateBoss(EnemyConfig enemy)
    {
        var boss = enemy.Boss!;
        if (boss.Phase2HpPercent < 10 || boss.Phase2HpPercent > 90)
        {
            throw new InvalidDataException($"boss.phase2HpPercent is out of range: {enemy.Id}");
        }

        if (boss.AttackIntervalMs < 100 || boss.AttackIntervalMs > 10000)
        {
            throw new InvalidDataException($"boss.attackIntervalMs is out of range: {enemy.Id}");
        }

        ValidateBossAttacks(boss.Phase1Attacks, enemy.Id, "phase1Attacks");
        ValidateBossAttacks(boss.Phase2Attacks, enemy.Id, "phase2Attacks");
    }

    private static void ValidateBossAttacks(IReadOnlyList<BossAttackConfig>? attacks, string enemyId, string field)
    {
        if (attacks is null || attacks.Count < 1 || attacks.Count > 8)
        {
            throw new InvalidDataException($"boss.{field} must have 1-8 attacks: {enemyId}");
        }

        foreach (var attack in attacks)
        {
            if (attack is null)
            {
                throw new InvalidDataException($"boss.{field} has a null attack: {enemyId}");
            }

            if (attack.TelegraphMs < 100 || attack.TelegraphMs > 5000)
            {
                throw new InvalidDataException($"boss.{field} telegraphMs is out of range: {enemyId}");
            }

            switch (attack.Type)
            {
                case "fan":
                    RequireRange(attack.Count, 1, 36, enemyId, field, "count");
                    RequireRange(attack.SpreadDeg, 0, 180, enemyId, field, "spreadDeg");
                    RequireRange(attack.BulletSpeed, 1, 999, enemyId, field, "bulletSpeed");
                    RequireRange(attack.BulletDamage, 0, 999, enemyId, field, "bulletDamage");
                    break;
                case "ring":
                    RequireRange(attack.Count, 1, 36, enemyId, field, "count");
                    RequireRange(attack.BulletSpeed, 1, 999, enemyId, field, "bulletSpeed");
                    RequireRange(attack.BulletDamage, 0, 999, enemyId, field, "bulletDamage");
                    break;
                case "dash":
                    RequireRange(attack.DashSpeed, 1, 999, enemyId, field, "dashSpeed");
                    RequireRange(attack.DashDurationMs, 100, 5000, enemyId, field, "dashDurationMs");
                    break;
                case "summon":
                    if (string.IsNullOrEmpty(attack.SummonEnemyId) || !SummonEnemyIdPattern.IsMatch(attack.SummonEnemyId))
                    {
                        throw new InvalidDataException($"boss.{field} summonEnemyId is invalid: {enemyId}");
                    }

                    RequireRange(attack.SummonCount, 1, 8, enemyId, field, "summonCount");
                    break;
                default:
                    throw new InvalidDataException($"unknown boss attack type '{attack.Type}': {enemyId}");
            }
        }
    }

    private static void RequireRange(int? value, int min, int max, string enemyId, string field, string key)
    {
        if (!value.HasValue || value.Value < min || value.Value > max)
        {
            throw new InvalidDataException($"boss.{field} {key} is required and out of range: {enemyId}");
        }
    }
}
