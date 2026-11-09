using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>One hint line on screen: a new line fades the old one out, swaps, and fades in.</summary>
    public sealed class HintBar : MonoBehaviour {
        [SerializeField] private CanvasGroup _group;
        [SerializeField] private TMP_Text _line;

        private string _shown = string.Empty;

        internal string Shown => _shown;   // tests
        internal float Alpha => _group.alpha;

        public void Apply(float dt, string text, float fadeTime) {
            text ??= string.Empty;
            bool swapping = text != _shown;
            float target = swapping || _shown.Length == 0 ? 0f : 1f;
            _group.alpha = Mathf.MoveTowards(_group.alpha, target, dt / fadeTime);
            if (swapping && _group.alpha <= 0f) {
                _shown = text;
                _line.SetText(text);
            }
        }
    }
}
