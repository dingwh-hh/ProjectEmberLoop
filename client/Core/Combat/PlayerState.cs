namespace Core.Combat;

/// <summary>Mutable player state during a run.</summary>
public sealed class PlayerState
{
    public int Hp { get; internal set; }

    public int MaxHp { get; internal set; }

    public float X { get; internal set; }

    public float Y { get; internal set; }
}
