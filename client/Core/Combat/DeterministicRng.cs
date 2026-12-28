namespace Core.Combat;

/// <summary>
/// Small deterministic PRNG (xorshift32) seeded from the run seed, so the same seed and
/// inputs reproduce the same run (no system time / ambient randomness involved).
/// </summary>
internal struct DeterministicRng
{
    private const uint FallbackSeed = 0x9E3779B9u;

    private uint _state;

    public DeterministicRng(int seed)
    {
        uint state = unchecked((uint)seed);
        _state = state == 0u ? FallbackSeed : state;
    }

    public uint State => _state;

    public uint NextUInt()
    {
        uint x = _state;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        _state = x;
        return x;
    }

    /// <summary>Uniform value in [0, 1).</summary>
    public float NextFloat() => (NextUInt() >> 8) * (1f / 16777216f);
}
