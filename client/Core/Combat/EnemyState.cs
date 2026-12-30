using Core.Config;

namespace Core.Combat;

/// <summary>Attack cycle state of a boss enemy (docs/design/roguelike-core.md 4.10.4).</summary>
public enum BossAttackState
{
    /// <summary>Waiting for the next telegraph (entry wait and between attacks).</summary>
    Interval = 0,

    /// <summary>Telegraph in progress: Boss stands still, warning is shown.</summary>
    Telegraph = 1,

    /// <summary>Dash in progress along the locked direction.</summary>
    Dash = 2,
}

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
        Boss = config.Boss;
        if (Boss is not null)
        {
            BossPhase = 1;
            BossState = BossAttackState.Interval;
            BossAttackIndex = 0;
            BossAttackStartedPhase = 1;
            BossIntervalRemainingMs = Boss.AttackIntervalMs;
        }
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

    // ---------- boss state (RG-20 / RG-21 / RG-23 / RG-24) ----------

    public bool IsBoss => Boss is not null;

    /// <summary>1 or 2 for a boss; 0 for regular enemies.</summary>
    public int BossPhase { get; internal set; }

    /// <summary>Current attack-cycle stage: interval / telegraph / dash.</summary>
    public BossAttackState BossState { get; internal set; }

    /// <summary>Index of the current (or next) attack inside the sequence of its phase.</summary>
    public int BossAttackIndex { get; internal set; }

    /// <summary>Attack being telegraphed / dashed; null while in interval.</summary>
    public BossAttackConfig? BossCurrentAttack { get; internal set; }

    public int BossIntervalRemainingMs { get; internal set; }

    public int BossTelegraphRemainingMs { get; internal set; }

    public int BossDashRemainingMs { get; internal set; }

    public float BossLockDirX { get; internal set; }

    public float BossLockDirY { get; internal set; }

    internal BossConfig? Boss { get; }

    /// <summary>Phase whose sequence the current telegraph/dash attack was taken from (RG-24 stale check).</summary>
    internal int BossAttackStartedPhase { get; set; }

    internal bool IsSummon { get; set; }
}
