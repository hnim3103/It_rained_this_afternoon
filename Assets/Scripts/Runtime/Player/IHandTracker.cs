namespace ItRained.Player {
    /// <summary>The webcam hand tracker: the browser's in a Web build (WebHandTracker), the game's own in the
    /// Windows player (NativeHandTracker), a fake in tests.</summary>
    public interface IHandTracker {
        TrackerState State { get; }
        float LoadProgress { get; }   // 0–1 while Loading

        /// <summary>Opens the camera (the browser asks first), then loads the tracker files if they are not loaded yet.</summary>
        void Start(HandControlTuning tuning);

        /// <summary>Closes the camera, so its light goes off; the loaded tracker stays for the page session.</summary>
        void Stop();

        void ShowPreview(bool show);

        /// <summary>Fills the frame with the latest result; true when it is a new one.</summary>
        bool Read(HandFrame frame);
    }
}
