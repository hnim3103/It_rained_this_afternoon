using ItRained.Cameras;
using UnityEngine;
using UnityEngine.UI;

namespace ItRained.UI {
    /// <summary>Full-screen red that fades after a crash (GDD §5.5).</summary>
    public sealed class CrashFlash : MonoBehaviour {
        [SerializeField] private CameraTuning _tuning;
        [SerializeField] private Image _image;

        private float _left;
        public float Alpha { get; private set; }
        public void Begin() {
            _left = 0f;
            Show();
        }

        public void Play() {
            _left = _tuning.CrashFlashTime;
            Show();
        }

        public void Apply(float dt) {
            if (_left > 0f) {
                _left = Mathf.Max(0f, _left - dt);
                Show();
            }
        }

        private void Show() {
            float left = _tuning.CrashFlashTime > 0f ? _left / _tuning.CrashFlashTime : 0f;
            Alpha = _tuning.CrashFlashAlpha * left * left;   // slow out: the red snaps on and melts away
            Color color = _image.color;
            color.a = Alpha;
            _image.color = color;
            _image.enabled = Alpha > 0f;
        }
    }
}