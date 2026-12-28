namespace Core.Combat;

/// <summary>Base type for events emitted while the combat loop advances.</summary>
public abstract record CombatEvent;

/// <summary>An alive enemy took a hit (docs/design/enemy-hurt.md §2.1).</summary>
public sealed record EnemyDamaged(string EnemyId, int Damage, int HpAfter) : CombatEvent;

/// <summary>An enemy died and left the field.</summary>
public sealed record EnemyDied(string EnemyId) : CombatEvent;
