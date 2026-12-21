using ItRained.Player;

namespace ItRained.Core {
    /// <summary>
    /// What the menu hands to the Main scene: the level to play (null = the scene's own default) and, in camera mode, the
    /// grip the setup screen calibrated (null = ride on the keyboard). The tracker lives as long as the page.
    /// </summary>
    public static class MenuChoice {
        public static LevelConfig Level { get; set; }
        public static HandCalibration Calibration { get; set; }
        public static IHandTracker Tracker { get; set; } =   // tests swap in a fake
#if UNITY_STANDALONE_WIN && !UNITY_EDITOR
            new NativeHandTracker();
#else
            new WebHandTracker();
#endif
    }
}
