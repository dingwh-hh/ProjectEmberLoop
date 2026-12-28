namespace Core.Combat;

/// <summary>In-flight bullet; flies straight at fixed speed until it hits an enemy or leaves the map.</summary>
public sealed class BulletState
{
    public float X { get; internal set; }

    public float Y { get; internal set; }

    internal float DirX { get; init; }

    internal float DirY { get; init; }
}
