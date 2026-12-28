namespace Core.Combat;

/// <summary>Result of <see cref="EnemyHurt.Apply"/>.</summary>
public readonly record struct HurtResult(bool Applied, bool Died, int HpAfter);
