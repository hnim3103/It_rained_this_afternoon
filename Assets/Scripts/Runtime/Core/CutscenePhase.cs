namespace ItRained.Core {
    /// <summary>The arrival scene's steps, in order (Docs/story_plan.md §7).</summary>
    public enum CutscenePhase {
        Fade,       // losses only: the screen goes black while the bike is moved before the destination
        RideIn,     // the bike rides in and parks
        Dismount,   // Minh gets off
        CloseUp,    // the shot on Minh
        Lines,      // the people waiting speak, one line at a time
        Card,       // a story card on black: the job offer (level 4), the closing card (level 7)
        Done,
    }
}
