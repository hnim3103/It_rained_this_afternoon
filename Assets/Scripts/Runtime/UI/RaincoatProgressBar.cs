using ItRained.Player;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>Centred bar shown only while the raincoat changes, filled by its progress.</summary>
    public sealed class RaincoatProgressBar : MonoBehaviour {
        [SerializeField] private GameObject _root;
        [SerializeField] private RectTransform _fill;

        public void Apply(RaincoatChange change) {
            _root.SetActive(change.IsChanging);
            _fill.anchorMax = new Vector2(change.Progress, 1f);
        }
    }
}