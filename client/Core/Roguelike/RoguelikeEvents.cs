namespace Core.Roguelike;

/// <summary>Lifecycle of a roguelike run (docs/design/roguelike-core.md §3.1).</summary>
public enum RunOutcome
{
    Running,
    Won,
    Lost,
}

/// <summary>A pending three-choice skill selection for one level-up.</summary>
public sealed record PendingSkillChoice(int Level, IReadOnlyList<string> SkillIds);

/// <summary>Base type for events emitted while the roguelike run advances.</summary>
public abstract record RoguelikeEvent;

/// <summary>Entered a room (also emitted on restart for the first room).</summary>
public sealed record RoomEnteredEvent(string ChapterId, string RoomId, string RoomType) : RoguelikeEvent;

/// <summary>All enemies of the current room are dead (or the room is a shop); the door is now open.</summary>
public sealed record RoomClearedEvent(string RoomId) : RoguelikeEvent;

/// <summary>Player level increased by one.</summary>
public sealed record LevelUpEvent(int Level) : RoguelikeEvent;

/// <summary>Three-choice (or fewer when the pool is exhausted) selection offered for a level-up.</summary>
public sealed record SkillChoicesOfferedEvent(int Level, IReadOnlyList<string> SkillIds) : RoguelikeEvent;

/// <summary>Player picked one offered skill; stacks is the new stack count.</summary>
public sealed record SkillChosenEvent(string SkillId, int Stacks) : RoguelikeEvent;

/// <summary>An alive enemy took a hit.</summary>
public sealed record EnemyDamagedEvent(string EnemyId, int Damage, int HpAfter) : RoguelikeEvent;

/// <summary>An enemy died; xp and gold are the settled amounts after multipliers.</summary>
public sealed record EnemyKilledEvent(string EnemyId, int Xp, int Gold) : RoguelikeEvent;

/// <summary>A ground buff point was consumed; applied is false when the buff was already at max stacks.</summary>
public sealed record BuffPickedEvent(string BuffId, int Stacks, bool Applied) : RoguelikeEvent;

/// <summary>The merchant interface opened in a shop room.</summary>
public sealed record MerchantOpenedEvent : RoguelikeEvent;

/// <summary>A weapon was bought from the merchant (replaces the current weapon at level 1).</summary>
public sealed record WeaponBoughtEvent(string WeaponId, int Price) : RoguelikeEvent;

/// <summary>The current weapon was upgraded by one level.</summary>
public sealed record WeaponUpgradedEvent(string WeaponId, int NewLevel, int Cost) : RoguelikeEvent;

/// <summary>Run finished (won or lost).</summary>
public sealed record RunEndedEvent(RunOutcome Outcome) : RoguelikeEvent;

/// <summary>Run was restarted after a win or a loss.</summary>
public sealed record RunRestartedEvent(int Seed) : RoguelikeEvent;

/// <summary>A boss entered the boss room (first tick, RG-17).</summary>
public sealed record BossEnteredEvent(string EnemyId) : RoguelikeEvent;

/// <summary>A boss entered phase 2 (emitted at most once per boss, RG-20).</summary>
public sealed record BossPhaseChangedEvent(string EnemyId, int Phase) : RoguelikeEvent;

/// <summary>A boss was killed (RG-18 / RG-28).</summary>
public sealed record BossKilledEvent(string EnemyId) : RoguelikeEvent;
