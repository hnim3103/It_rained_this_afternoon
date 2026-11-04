namespace ItRained.Core {
    /// <summary>Where the player is in one level: reading the intro, counting down, riding, paused, or reading the result.</summary>
    public enum SessionState {
        Intro,
        Countdown,
        Playing,
        Paused,
        Result,
    }
}