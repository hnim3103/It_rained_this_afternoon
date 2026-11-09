using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>Gate 2 readout: average and 1 % low FPS over 60 s of a downpour on the stress level, frozen when done.</summary>
    public sealed class PerfOverlay : MonoBehaviour {
        private const float Window = 60f;
        private const float RefreshTime = 0.5f;

        [SerializeField] private TMP_Text _text;

        private FrameStats _stats;
        private float _refresh;

        private void Awake() => _stats = new FrameStats(Window);

        public void Apply(float frameTime, bool measuring) {
            if (measuring) {
                _stats.Add(frameTime);
            }
            if ((_refresh -= frameTime) > 0f) {
                return;
            }
            _refresh = RefreshTime;
            _text.SetText(_stats.IsDone ? "DONE  {0:0} s   avg {1:0} fps   1% low {2:0} fps" : "measuring  {0:0} s   avg {1:0} fps   1% low {2:0} fps",
                _stats.Seconds, _stats.AverageFps, _stats.OnePercentLowFps());
        }
    }
}