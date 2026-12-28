namespace Core.Combat;

/// <summary>
/// Enemy hurt rules from docs/design/enemy-hurt.md §2:
/// single hit per call, hp floor 0, exact-lethal kills, dead enemies ignore hits,
/// live hits apply knockback along the hit direction and (re)start the hit flash.
/// </summary>
public static class EnemyHurt
{
    public static HurtResult Apply(EnemyState enemy, int damage, float dirX, float dirY)
    {
        ArgumentNullException.ThrowIfNull(enemy);

        if (enemy.IsDead)
        {
            return new HurtResult(Applied: false, Died: false, HpAfter: enemy.Hp);
        }

        int dealt = Math.Max(0, damage);
        int hpAfter = Math.Max(0, enemy.Hp - dealt);
        enemy.Hp = hpAfter;

        if (hpAfter <= 0)
        {
            enemy.IsDead = true;
            enemy.HitFlashRemainingMs = 0f;
            return new HurtResult(Applied: true, Died: true, HpAfter: 0);
        }

        if (enemy.KnockbackPx != 0)
        {
            enemy.X += dirX * enemy.KnockbackPx;
            enemy.Y += dirY * enemy.KnockbackPx;
        }

        enemy.HitFlashRemainingMs = enemy.HitFlashMs;
        return new HurtResult(Applied: true, Died: false, HpAfter: hpAfter);
    }
}
