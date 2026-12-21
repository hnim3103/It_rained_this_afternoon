using ItRained.Player;

namespace ItRained.Tests {
    /// <summary>Test stand-in for the webcam tracker: every Read is a new result holding whatever Frame the test set.</summary>
    public sealed class FakeHandTracker : IHandTracker {
        public readonly HandFrame Frame = new HandFrame();

        public TrackerState State { get; set; } = TrackerState.Running;
        public float LoadProgress { get; set; }
        public bool IsStarted { get; private set; }
        public string[] Cameras { get; set; } = System.Array.Empty<string>();
        public string CameraName { get; set; } = string.Empty;
        public bool IsPreviewShown { get; private set; }

        public void Start(HandControlTuning tuning) => IsStarted = true;
        public void Stop() => IsStarted = IsPreviewShown = false;
        public void ShowPreview(bool show) => IsPreviewShown = show;

        public bool Read(HandFrame frame) {
            frame.CopyFrom(Frame);
            return true;
        }
    }
}
