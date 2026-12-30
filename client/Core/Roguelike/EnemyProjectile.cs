namespace Core.Roguelike;

/// <summary>
/// In-flight enemy bullet produced by boss attacks (fan / ring). Kept in its own list so it
/// never collides with player bullets or enemies (RG-25); flies straight at fixed speed and
/// disappears when it leaves the map or hits the player (RG-26).
/// </summary>
public sealed class EnemyProjectile
{
    public float X { get; internal set; }

    public float Y { get; internal set; }

    public float DirX { get; internal set; }

    public float DirY { get; internal set; }

    public int Speed { get; internal set; }

    public int Damage { get; internal set; }
}
