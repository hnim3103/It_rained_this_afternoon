namespace ItRained.Core {
    /// <summary>Which scene plays at the destination (Docs/story_plan.md §7): one per way the run can end.</summary>
    public enum ArrivalScene {
        Victory,       // in time, under both limits
        Late,          // the clock ran out
        Soaked,        // the wet meter filled
        Embarrassed,   // the embarrassment meter filled
    }
}
