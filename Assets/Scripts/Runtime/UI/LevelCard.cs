using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>One level in the level select: number, title, best stars, and a lock until the level before is won.</summary>
    public sealed class LevelCard : MonoBehaviour {
        [SerializeField] private UnityEngine.UI.Button _button;
        [SerializeField] private TMP_Text _number;
        [SerializeField] private TMP_Text _title;
        [SerializeField, Tooltip("three star images")] private UnityEngine.UI.Image[] _stars;
        [SerializeField] private Color _starEarned = new Color(0.961f, 0.773f, 0.094f);   // palette 30
        [SerializeField] private Color _starEmpty = new Color(1f, 1f, 1f, 0.18f);
        [SerializeField] private GameObject _lock;
        [SerializeField] private TMP_Text _lockLabel;

        public UnityEngine.UI.Button Button => _button;
        internal bool IsOpen => _button.interactable;   // tests

        public void Show(string number, string title, int stars, bool open, string lockedLabel, System.Action play) {
            _number.SetText(number);
            _title.SetText(title);
            for (int i = 0; i < _stars.Length; i++) {   // images, not ★ text: the Vietnamese font has no star glyph
                _stars[i].color = i < stars ? _starEarned : _starEmpty;
            }
            _lock.SetActive(!open);
            _lockLabel.SetText(lockedLabel);
            _button.interactable = open;
            _button.onClick.RemoveAllListeners();
            _button.onClick.AddListener(() => play());
        }
    }
}
