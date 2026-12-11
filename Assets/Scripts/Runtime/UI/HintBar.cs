using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>One hint line on screen, its key in a cap: a new line fades the old one out, swaps, and fades in.</summary>
    public sealed class HintBar : MonoBehaviour {
        [SerializeField] private CanvasGroup _group;
        [SerializeField] private TMP_Text _line;
        [SerializeField, Tooltip("the yellow cap showing a hint's key, \"(D)\" at its end")] private GameObject _keyCap;
        [SerializeField] private TMP_Text _key;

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
                _line.SetText(HudFormat.SplitKey(text, out string key));
                if (_keyCap != null) {   // null until the HUD is rebuilt
                    _keyCap.SetActive(key.Length > 0);
                    _key.SetText(key);
                }
            }
        }
    }
}
