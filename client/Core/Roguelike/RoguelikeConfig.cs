using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;
using Core.Config;

namespace Core.Roguelike;

/// <summary>
/// Root object of shared/data/roguelike.json (docs/design/roguelike-core.md §6).
/// Single source of truth for chapter / room / skill / buff / merchant / weapon / reward tunables.
/// </summary>
public sealed class RoguelikeConfig
{
    private static readonly Regex BossEnemyIdPattern = new("^enemy\\.boss_c[0-9]+$", RegexOptions.CultureInvariant);

    private static readonly JsonSerializerOptions SerializerOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        ReadCommentHandling = JsonCommentHandling.Skip,
        AllowTrailingCommas = true,
    };

    private static readonly HashSet<string> SkillEffects = new(StringComparer.Ordinal)
    {
        "damagePercent",
        "fireRatePercent",
        "pierce",
        "projectileCount",
        "maxHp",
        "armor",
        "lifeOnKill",
        "moveSpeedPercent",
        "xpGainPercent",
        "goldGainPercent",
    };

    private static readonly HashSet<string> BuffEffects = new(StringComparer.Ordinal)
    {
        "maxHp",
        "armor",
        "moveSpeedPercent",
    };

    [JsonPropertyName("version")]
    public int Version { get; init; }

    [JsonPropertyName("run")]
    public RoguelikeRunConfig Run { get; init; } = new();

    [JsonPropertyName("enemyRewards")]
    public IReadOnlyList<RoguelikeEnemyRewardConfig> EnemyRewards { get; init; } = Array.Empty<RoguelikeEnemyRewardConfig>();

    [JsonPropertyName("chapters")]
    public IReadOnlyList<RoguelikeChapterConfig> Chapters { get; init; } = Array.Empty<RoguelikeChapterConfig>();

    [JsonPropertyName("rooms")]
    public IReadOnlyList<RoguelikeRoomConfig> Rooms { get; init; } = Array.Empty<RoguelikeRoomConfig>();

    [JsonPropertyName("skills")]
    public IReadOnlyList<RoguelikeSkillConfig> Skills { get; init; } = Array.Empty<RoguelikeSkillConfig>();

    [JsonPropertyName("buffs")]
    public IReadOnlyList<RoguelikeBuffConfig> Buffs { get; init; } = Array.Empty<RoguelikeBuffConfig>();

    [JsonPropertyName("merchant")]
    public RoguelikeMerchantConfig Merchant { get; init; } = new();

    [JsonPropertyName("weapons")]
    public IReadOnlyList<RoguelikeWeaponConfig> Weapons { get; init; } = Array.Empty<RoguelikeWeaponConfig>();

    /// <summary>Loads and validates a roguelike.json file (internal references only).</summary>
    public static RoguelikeConfig Load(string path)
    {
        if (string.IsNullOrWhiteSpace(path))
        {
            throw new ArgumentException("roguelike config path is required", nameof(path));
        }

        if (!File.Exists(path))
        {
            throw new FileNotFoundException($"roguelike config not found: {path}", path);
        }

        RoguelikeConfig? config;
        try
        {
            config = JsonSerializer.Deserialize<RoguelikeConfig>(File.ReadAllText(path), SerializerOptions);
        }
        catch (JsonException ex)
        {
            throw new InvalidDataException($"roguelike config is not valid JSON: {path}", ex);
        }

        if (config is null)
        {
            throw new InvalidDataException($"roguelike config is empty: {path}");
        }

        config.Validate();
        return config;
    }

    /// <summary>
    /// Cross-config reference check (EX-12): room enemyPool / enemyRewards must point to enemies
    /// defined in combat.json; enemyRewards must cover every combat enemy; boss rooms must point
    /// to a boss enemy with a boss section; summonEnemyId must be a defined regular enemy.
    /// </summary>
    public void ValidateAgainstCombat(CombatConfig combat)
    {
        ArgumentNullException.ThrowIfNull(combat);
        if (combat.Enemies is null)
        {
            throw new InvalidDataException("combat config is missing enemies");
        }

        var enemiesById = new Dictionary<string, EnemyConfig>(StringComparer.Ordinal);
        foreach (var enemy in combat.Enemies)
        {
            enemiesById[enemy.Id] = enemy;
        }

        var missing = new List<string>();
        var rewardIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var reward in EnemyRewards)
        {
            rewardIds.Add(reward.Id);
            if (!enemiesById.ContainsKey(reward.Id))
            {
                missing.Add($"enemyRewards -> {reward.Id}");
            }
        }

        foreach (var enemy in combat.Enemies)
        {
            if (!rewardIds.Contains(enemy.Id))
            {
                missing.Add($"enemyRewards missing combat enemy -> {enemy.Id}");
            }
        }

        foreach (var room in Rooms)
        {
            foreach (var enemyId in room.EnemyPool)
            {
                if (!enemiesById.ContainsKey(enemyId))
                {
                    missing.Add($"room {room.Id}.enemyPool -> {enemyId}");
                }
            }

            if (room.Type == "boss" && room.EnemyPool.Count > 0)
            {
                string bossId = room.EnemyPool[0];
                if (enemiesById.TryGetValue(bossId, out var bossEnemy) && bossEnemy.Boss is null)
                {
                    missing.Add($"room {room.Id}.enemyPool -> {bossId} has no boss section");
                }
            }
        }

        foreach (var enemy in combat.Enemies)
        {
            if (enemy.Boss is null)
            {
                continue;
            }

            ValidateSummonIds(enemy, enemy.Boss.Phase1Attacks, enemiesById, missing);
            ValidateSummonIds(enemy, enemy.Boss.Phase2Attacks, enemiesById, missing);
        }

        if (missing.Count > 0)
        {
            throw new InvalidDataException(
                "roguelike config missing reference id(s): " + string.Join(", ", missing));
        }
    }

    private static void ValidateSummonIds(
        EnemyConfig enemy,
        IReadOnlyList<BossAttackConfig>? attacks,
        Dictionary<string, EnemyConfig> enemiesById,
        List<string> missing)
    {
        if (attacks is null)
        {
            return;
        }

        foreach (var attack in attacks)
        {
            if (attack is null || attack.Type != "summon")
            {
                continue;
            }

            string? summonId = attack.SummonEnemyId;
            if (string.IsNullOrEmpty(summonId) || !enemiesById.TryGetValue(summonId, out var summon))
            {
                missing.Add($"enemy {enemy.Id}.summonEnemyId -> {summonId ?? "(null)"}");
            }
            else if (summon.Boss is not null || BossEnemyIdPattern.IsMatch(summon.Id))
            {
                missing.Add($"enemy {enemy.Id}.summonEnemyId -> {summonId} must be a regular enemy");
            }
        }
    }

    private void Validate()
    {
        if (Version < 1)
        {
            throw new InvalidDataException("roguelike config version must be >= 1");
        }

        ValidateRun();
        ValidateEnemyRewards();
        ValidateChapters();
        ValidateRooms();
        ValidateSkills();
        ValidateBuffs();
        ValidateMerchant();
        ValidateWeapons();
        ValidateInternalReferences();
    }

    private void ValidateRun()
    {
        if (Run is null)
        {
            throw new InvalidDataException("roguelike config is missing run");
        }

        if (string.IsNullOrWhiteSpace(Run.StartingWeaponId))
        {
            throw new InvalidDataException("run.startingWeaponId is required");
        }

        if (Run.StartingGold < 0)
        {
            throw new InvalidDataException("run.startingGold must be >= 0");
        }

        if (Run.MaxLevel < 1)
        {
            throw new InvalidDataException("run.maxLevel must be >= 1");
        }

        if (Run.LevelUpBaseXp < 1 || Run.LevelUpXpStep < 0)
        {
            throw new InvalidDataException("run.levelUpBaseXp/levelUpXpStep are out of range");
        }

        if (Run.LevelUpChoiceCount < 1)
        {
            throw new InvalidDataException("run.levelUpChoiceCount must be >= 1");
        }

        if (Run.BuffPickupRadius < 1 || Run.DoorRadius < 1)
        {
            throw new InvalidDataException("run.buffPickupRadius/doorRadius must be >= 1");
        }
    }

    private void ValidateEnemyRewards()
    {
        if (EnemyRewards is null || EnemyRewards.Count == 0)
        {
            throw new InvalidDataException("enemyRewards must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var reward in EnemyRewards)
        {
            if (reward is null || string.IsNullOrWhiteSpace(reward.Id))
            {
                throw new InvalidDataException("every enemyRewards entry needs a non-empty id");
            }

            if (!ids.Add(reward.Id))
            {
                throw new InvalidDataException($"duplicate enemyRewards id: {reward.Id}");
            }

            if (reward.Xp < 1 || reward.Gold < 0)
            {
                throw new InvalidDataException($"enemyRewards values are out of range: {reward.Id}");
            }
        }
    }

    private void ValidateChapters()
    {
        if (Chapters is null || Chapters.Count == 0)
        {
            throw new InvalidDataException("chapters must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var chapter in Chapters)
        {
            if (chapter is null || string.IsNullOrWhiteSpace(chapter.Id))
            {
                throw new InvalidDataException("every chapter needs a non-empty id");
            }

            if (!ids.Add(chapter.Id))
            {
                throw new InvalidDataException($"duplicate chapter id: {chapter.Id}");
            }

            if (string.IsNullOrWhiteSpace(chapter.Name))
            {
                throw new InvalidDataException($"chapter name is required: {chapter.Id}");
            }

            if (chapter.RoomIds is null || chapter.RoomIds.Count == 0)
            {
                throw new InvalidDataException($"chapter roomIds must not be empty: {chapter.Id}");
            }

            ValidateChapterBossRoom(chapter);
        }
    }

    /// <summary>EX-16: every chapter has exactly one boss room and it is the last room of roomIds.</summary>
    private void ValidateChapterBossRoom(RoguelikeChapterConfig chapter)
    {
        var roomTypes = new Dictionary<string, string>(StringComparer.Ordinal);
        if (Rooms is not null)
        {
            foreach (var room in Rooms)
            {
                if (room is not null && !string.IsNullOrWhiteSpace(room.Id))
                {
                    roomTypes.TryAdd(room.Id, room.Type ?? string.Empty);
                }
            }
        }

        var bossRoomIds = new List<string>();
        int lastBossIndex = -1;
        for (int i = 0; i < chapter.RoomIds.Count; i++)
        {
            string? roomId = chapter.RoomIds[i];
            if (roomId is not null && roomTypes.TryGetValue(roomId, out string? type) && type == "boss")
            {
                bossRoomIds.Add(roomId);
                lastBossIndex = i;
            }
        }

        if (bossRoomIds.Count == 0)
        {
            throw new InvalidDataException(
                $"chapter {chapter.Id} has no boss room in roomIds ({string.Join(", ", chapter.RoomIds)})");
        }

        if (bossRoomIds.Count > 1)
        {
            throw new InvalidDataException(
                $"chapter {chapter.Id} must have exactly one boss room, found: {string.Join(", ", bossRoomIds)}");
        }

        if (lastBossIndex != chapter.RoomIds.Count - 1)
        {
            throw new InvalidDataException(
                $"chapter {chapter.Id} boss room {bossRoomIds[0]} must be the last room (last: {chapter.RoomIds[chapter.RoomIds.Count - 1]})");
        }
    }

    private void ValidateRooms()
    {
        if (Rooms is null || Rooms.Count == 0)
        {
            throw new InvalidDataException("rooms must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var room in Rooms)
        {
            if (room is null || string.IsNullOrWhiteSpace(room.Id))
            {
                throw new InvalidDataException("every room needs a non-empty id");
            }

            if (!ids.Add(room.Id))
            {
                throw new InvalidDataException($"duplicate room id: {room.Id}");
            }

            bool isShop = room.Type == "shop";
            bool isBattle = room.Type == "battle" || room.Type == "elite";
            bool isBoss = room.Type == "boss";
            if (!isShop && !isBattle && !isBoss)
            {
                throw new InvalidDataException($"unknown room type '{room.Type}': {room.Id}");
            }

            if (room.EnemyPool is null)
            {
                throw new InvalidDataException($"room enemyPool is missing: {room.Id}");
            }

            if (isShop)
            {
                if (room.EnemyCount != 0 || room.EnemyPool.Count != 0)
                {
                    throw new InvalidDataException($"shop room must have no enemies: {room.Id}");
                }
            }
            else if (isBoss)
            {
                if (room.EnemyCount != 1 || room.EnemyPool.Count != 1 ||
                    string.IsNullOrEmpty(room.EnemyPool[0]) || !BossEnemyIdPattern.IsMatch(room.EnemyPool[0]))
                {
                    throw new InvalidDataException($"boss room needs exactly 1 boss enemy: {room.Id}");
                }
            }
            else
            {
                if (room.EnemyCount < 1 || room.EnemyPool.Count == 0)
                {
                    throw new InvalidDataException($"battle/elite room needs enemies: {room.Id}");
                }
            }

            if (room.SpawnIntervalMs < 1)
            {
                throw new InvalidDataException($"room spawnIntervalMs is out of range: {room.Id}");
            }

            if (room.EnemyHpPercent < 1 || room.EnemyDamagePercent < 1 || room.EnemySpeedPercent < 1)
            {
                throw new InvalidDataException($"room enemy multipliers are out of range: {room.Id}");
            }

            if (room.Exit is null)
            {
                throw new InvalidDataException($"room exit is missing: {room.Id}");
            }

            if (room.BuffPoints is null)
            {
                throw new InvalidDataException($"room buffPoints is missing: {room.Id}");
            }
        }
    }

    private void ValidateSkills()
    {
        if (Skills is null || Skills.Count == 0)
        {
            throw new InvalidDataException("skills must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var skill in Skills)
        {
            if (skill is null || string.IsNullOrWhiteSpace(skill.Id))
            {
                throw new InvalidDataException("every skill needs a non-empty id");
            }

            if (!ids.Add(skill.Id))
            {
                throw new InvalidDataException($"duplicate skill id: {skill.Id}");
            }

            if (!SkillEffects.Contains(skill.Effect))
            {
                throw new InvalidDataException($"unknown skill effect '{skill.Effect}': {skill.Id}");
            }

            if (skill.Value < 1 || skill.MaxStacks < 1)
            {
                throw new InvalidDataException($"skill values are out of range: {skill.Id}");
            }
        }
    }

    private void ValidateBuffs()
    {
        if (Buffs is null || Buffs.Count == 0)
        {
            throw new InvalidDataException("buffs must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var buff in Buffs)
        {
            if (buff is null || string.IsNullOrWhiteSpace(buff.Id))
            {
                throw new InvalidDataException("every buff needs a non-empty id");
            }

            if (!ids.Add(buff.Id))
            {
                throw new InvalidDataException($"duplicate buff id: {buff.Id}");
            }

            if (!BuffEffects.Contains(buff.Effect))
            {
                throw new InvalidDataException($"unknown buff effect '{buff.Effect}': {buff.Id}");
            }

            if (buff.Value < 1 || buff.MaxStacks < 1)
            {
                throw new InvalidDataException($"buff values are out of range: {buff.Id}");
            }
        }
    }

    private void ValidateMerchant()
    {
        if (Merchant is null)
        {
            throw new InvalidDataException("roguelike config is missing merchant");
        }

        if (Merchant.InteractRadius < 1)
        {
            throw new InvalidDataException("merchant.interactRadius must be >= 1");
        }

        if (Merchant.Stock is null)
        {
            throw new InvalidDataException("merchant.stock is missing");
        }
    }

    private void ValidateWeapons()
    {
        if (Weapons is null || Weapons.Count == 0)
        {
            throw new InvalidDataException("weapons must not be empty");
        }

        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var weapon in Weapons)
        {
            if (weapon is null || string.IsNullOrWhiteSpace(weapon.Id))
            {
                throw new InvalidDataException("every weapon needs a non-empty id");
            }

            if (!ids.Add(weapon.Id))
            {
                throw new InvalidDataException($"duplicate weapon id: {weapon.Id}");
            }

            if (string.IsNullOrEmpty(weapon.Hold))
            {
                throw new InvalidDataException($"weapon hold is required: {weapon.Id}");
            }

            if (weapon.Hold != "one" && weapon.Hold != "two")
            {
                throw new InvalidDataException($"unknown weapon hold '{weapon.Hold}': {weapon.Id}");
            }

            if (weapon.Price < 0)
            {
                throw new InvalidDataException($"weapon price is out of range: {weapon.Id}");
            }

            if (weapon.Levels is null || weapon.Levels.Count == 0)
            {
                throw new InvalidDataException($"weapon levels must not be empty: {weapon.Id}");
            }

            foreach (var level in weapon.Levels)
            {
                if (level is null || level.Damage < 1 || level.CooldownMs < 1 ||
                    level.BulletSpeed < 1 || level.Knockback < 0 ||
                    level.Pellets < 1 || level.SpreadDeg < 0)
                {
                    throw new InvalidDataException($"weapon level values are out of range: {weapon.Id}");
                }
            }

            if (weapon.UpgradeCosts is null || weapon.UpgradeCosts.Count != weapon.Levels.Count - 1)
            {
                throw new InvalidDataException(
                    $"weapon upgradeCosts length must equal levels length - 1: {weapon.Id}");
            }

            foreach (var cost in weapon.UpgradeCosts)
            {
                if (cost < 0)
                {
                    throw new InvalidDataException($"weapon upgrade cost is out of range: {weapon.Id}");
                }
            }
        }
    }

    private void ValidateInternalReferences()
    {
        var roomIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var room in Rooms)
        {
            roomIds.Add(room.Id);
        }

        var buffIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var buff in Buffs)
        {
            buffIds.Add(buff.Id);
        }

        var weaponIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var weapon in Weapons)
        {
            weaponIds.Add(weapon.Id);
        }

        var missing = new List<string>();
        foreach (var chapter in Chapters)
        {
            foreach (var roomId in chapter.RoomIds)
            {
                if (roomId is null || !roomIds.Contains(roomId))
                {
                    missing.Add($"chapter {chapter.Id}.roomIds -> {roomId ?? "(null)"}");
                }
            }
        }

        foreach (var room in Rooms)
        {
            foreach (var point in room.BuffPoints)
            {
                if (point is null || point.BuffId is null || !buffIds.Contains(point.BuffId))
                {
                    missing.Add($"room {room.Id}.buffPoints -> {point?.BuffId ?? "(null)"}");
                }
            }
        }

        if (!weaponIds.Contains(Run.StartingWeaponId))
        {
            missing.Add($"run.startingWeaponId -> {Run.StartingWeaponId}");
        }

        foreach (var weaponId in Merchant.Stock)
        {
            if (weaponId is null || !weaponIds.Contains(weaponId))
            {
                missing.Add($"merchant.stock -> {weaponId ?? "(null)"}");
            }
        }

        if (missing.Count > 0)
        {
            throw new InvalidDataException(
                "roguelike config missing reference id(s): " + string.Join(", ", missing));
        }
    }
}
