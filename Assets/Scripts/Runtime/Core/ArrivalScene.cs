namespace ItRained.Core {
    /// <summary>How the person at the destination reacts to the way the player arrives.</summary>
    public enum ArrivalReaction {
        Perfect,   // dry, no coat on a dry day
        Wet,       // soaked past the share of the wet limit
        Coated,    // still wrapped in the raincoat on a dry day: the embarrassing one
    }
}
