using Core.Combat;

namespace Core.Roguelike;

/// <summary>
/// In-flight player projectile. Flies straight at fixed speed; disappears after hitting
/// (pierce + 1) enemies or when leaving the map.
/// </summary>
public sealed class Projectile
{
    public float X { get; internal set; }

    public float Y { get; internal set; }

    public float DirX { get; internal set; }

    public float DirY { get; internal set; }

    public int Damage { get; internal set; }

    public int PierceRemaining { get; internal set; }

    public int Speed { get; internal set; }

    internal HashSet<EnemyState> HitEnemies { get; } = new();
}
