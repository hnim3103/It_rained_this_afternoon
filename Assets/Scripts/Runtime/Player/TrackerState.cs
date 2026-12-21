namespace ItRained.Player {
    /// <summary>The numbers hand-tracker.js writes in the buffer's first float; Unsupported is set by C# only.</summary>
    public enum TrackerState {
        Off = 0,
        Loading = 1,       // the camera is on, the tracker files load (progress in IHandTracker.LoadProgress)
        Running = 2,
        Denied = 3,
        NoCamera = 4,
        Insecure = 5,      // not HTTPS or localhost: no getUserMedia
        Failed = 6,        // the files did not load, or the worker failed
        Unsupported = 7,   // the Editor, or a player that is neither Web nor Windows
        Asking = 8,        // waiting for the browser's camera permission
    }
}
