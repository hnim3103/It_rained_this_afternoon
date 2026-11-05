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
            Alpha = _tuning.CrashFlashTime > 0f ? _tuning.CrashFlashAlpha * _left / _tuning.CrashFlashTime : 0f;
            Color color = _image.color;
            color.a = Alpha;
            _image.color = color;
            _image.enabled = Alpha > 0f;
        }
    }
}