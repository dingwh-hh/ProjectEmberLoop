using Core.Config;

namespace Core.Combat;

/// <summary>
/// Mutable per-enemy state. Reference type: <see cref="EnemyHurt.Apply"/> mutates it in place.
/// </summary>
public sealed class EnemyState
{
    internal EnemyState(EnemyConfig config)
    {
        ArgumentNullException.ThrowIfNull(config);
        Id = config.Id;
        MaxHp = config.MaxHp;
        Hp = config.MaxHp;
        HitFlashMs = config.HitFlashMs;
        Speed = config.Speed;
        ContactDamage = config.ContactDamage;
        ContactCooldownMs = config.ContactCooldownMs;
    }

    public string Id { get; }

    public int Hp { get; internal set; }

    public int MaxHp { get; }

    public float HitFlashRemainingMs { get; internal set; }

    public float X { get; internal set; }

    public float Y { get; internal set; }

    public bool IsDead { get; internal set; }

    internal int KnockbackPx { get; init; }

    internal int HitFlashMs { get; }

    internal float Speed { get; }

    internal int ContactDamage { get; }

    internal int ContactCooldownMs { get; }

    internal float ContactCooldownRemainingMs { get; set; }
}
