using ItRained.Core;
using ItRained.Player;
using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>
    /// The wet and embarrassment meters as two bars with a percentage (designer, 2026-11-06: the player needs how full,
    /// not the numbers). A bar turns to the warning colour as it nears its limit.
    /// </summary>
    public sealed class StatusBars : MonoBehaviour {
        [SerializeField] private RectTransform _wetFill;
        [SerializeField] private UnityEngine.UI.Image _wetImage;
        [SerializeField] private TMP_Text _wetLabel;
        [SerializeField] private TMP_Text _wetPercent;
        [SerializeField] private RectTransform _embarrassmentFill;
        [SerializeField] private UnityEngine.UI.Image _embarrassmentImage;
        [SerializeField] private TMP_Text _embarrassmentLabel;
        [SerializeField] private TMP_Text _embarrassmentPercent;
        [SerializeField] private Color _wetColor = new Color(0.25f, 0.6f, 0.95f);
        [SerializeField] private Color _embarrassmentColor = new Color(0.95f, 0.55f, 0.75f);
        [SerializeField] private Color _warningColor = new Color(1f, 0.3f, 0.25f);
        [SerializeField, Range(0f, 1f), Tooltip("share of the limit from which a bar shows the warning colour")] private float _warningShare = 0.8f;

        private int _wetShown = -1;
        private int _embarrassmentShown = -1;

        internal string WetText => _wetPercent.text;                     // tests
        internal string EmbarrassmentText => _embarrassmentPercent.text;
        internal float WetFill => _wetFill.anchorMax.x;

        public void Begin(GameTextTable text) {
            _wetLabel.SetText(text.WetLabel);
            _embarrassmentLabel.SetText(text.EmbarrassmentLabel);
            _wetShown = -1;
            _embarrassmentShown = -1;
        }

        public void Apply(StatusMeter meter) {
            Show(meter.WetShare, _wetFill, _wetImage, _wetPercent, _wetColor, ref _wetShown);
            Show(meter.EmbarrassmentShare, _embarrassmentFill, _embarrassmentImage, _embarrassmentPercent, _embarrassmentColor, ref _embarrassmentShown);
        }

        // Updates only when the whole percent changes: no text rebuild every frame.
        private void Show(float share, RectTransform fill, UnityEngine.UI.Image image, TMP_Text percent, Color color, ref int shown) {
            int now = Mathf.RoundToInt(share * 100f);
            if (now == shown) {
                return;
            }
            shown = now;
            fill.anchorMax = new Vector2(share, 1f);
            image.color = share >= _warningShare ? _warningColor : color;
            percent.SetText("{0}%", now);
        }
    }
}
