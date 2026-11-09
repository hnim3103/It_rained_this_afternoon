using UnityEngine;
using UnityEngine.UI;

namespace ItRained.UI {
    /// <summary>Full-screen black: the cut from a lost ride to its scene at the destination, and a story card on it (story_plan.md §7).</summary>
    public sealed class ScreenFade : MonoBehaviour {
        [SerializeField] private Image _image;
        [SerializeField, Tooltip("a story card's text, centred on the black")] private TMPro.TMP_Text _card;

        public float Alpha => _image.color.a;
        internal string CardText => _card.text;   // tests

        public void Apply(float alpha, string card = "") {
            Color color = _image.color;
            color.a = alpha;
            _image.color = color;
            _image.enabled = alpha > 0f;
            if (_card.text != card) {
                _card.SetText(card);
            }
            _card.alpha = alpha;
        }
    }
}
