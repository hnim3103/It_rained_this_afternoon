namespace ItRained.Core {
    /// <summary>Where the player is in one level: reading the intro, counting down, riding, paused, or reading the result.</summary>
    public enum SessionState {
        Intro,
        Countdown,
        Playing,
        Paused,
        Arriving,   // won: the bike parks and the destination's scene plays
        Result,
    }
}