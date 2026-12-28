namespace Core.Combat;

/// <summary>Outcome of a combat run; priorities on the same tick: Lost &gt; Won &gt; Timeout.</summary>
public enum RunResult
{
    Running,
    Won,
    Lost,
    Timeout,
}
