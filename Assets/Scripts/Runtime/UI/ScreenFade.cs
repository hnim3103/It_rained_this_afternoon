using UnityEngine;
using UnityEngine.UI;

namespace ItRained.UI {
    /// <summary>Full-screen black for the cut from a lost ride to its scene at the destination (story_plan.md §7).</summary>
    public sealed class ScreenFade : MonoBehaviour {
        [SerializeField] private Image _image;

        public float Alpha => _image.color.a;

        public void Apply(float alpha) {
            Color color = _image.color;
            color.a = alpha;
            _image.color = color;
            _image.enabled = alpha > 0f;
        }
    }
}
