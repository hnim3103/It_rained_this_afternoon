using UnityEngine;

namespace ItRained.UI {
    /// <summary>How many letters of a line show after some time, typed at a steady speed; 0 speed shows it all.</summary>
    public static class Typewriter {
        public static int Visible(float seconds, int length, float lettersPerSecond) =>
            lettersPerSecond <= 0f ? length : Mathf.Min(length, Mathf.FloorToInt(seconds * lettersPerSecond));
    }
}
