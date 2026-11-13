using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>
    /// The arrival scene's lines (cutscene plan, task E): a box at the bottom of the screen, the speaker's name in a tag
    /// above the line, the line typed out letter by letter; it fades in and out.
    /// </summary>
    public sealed class DialogueBox : MonoBehaviour {
        [SerializeField] private CanvasGroup _group;
        [SerializeField] private GameObject _nameTag;
        [SerializeField] private TMP_Text _name;
        [SerializeField] private TMP_Text _line;
        [SerializeField, Min(0f), Tooltip("letters a second; 0 shows the line at once")] private float _lettersPerSecond = 40f;
        [SerializeField, Min(0.01f), Tooltip("s to fade in or out")] private float _fadeTime = 0.15f;

        private string _shown;
        private float _typing;

        internal bool IsOpen { get; private set; }   // tests
        internal string Speaker => _name.text;
        internal string Line => _line.text;
        internal int Typed => _line.maxVisibleCharacters;   // letters showing of the line
        public bool IsTyping => IsOpen && _line.maxVisibleCharacters < _line.text.Length;

        /// <summary>Opens on a line; the same line again keeps typing where it is.</summary>
        public void Show(string speaker, string line) {
            if (IsOpen && line == _shown) {
                return;
            }
            IsOpen = true;
            _shown = line;
            _typing = 0f;
            _nameTag.SetActive(!string.IsNullOrEmpty(speaker));   // a caption has no name
            _name.SetText(speaker ?? string.Empty);
            _line.SetText(line);
            _line.maxVisibleCharacters = 0;
        }

        /// <summary>Shows the rest of the line at once.</summary>
        public void Finish() {
            if (_lettersPerSecond > 0f) {
                _typing = Mathf.Max(_typing, (_line.text.Length + 1) / _lettersPerSecond);   // + 1: no float shortfall
            }
            _line.maxVisibleCharacters = _line.text.Length;
        }

        public void Hide() {
            IsOpen = false;
            _shown = null;
        }

        public void Apply(float dt) {
            _typing += dt;
            _line.maxVisibleCharacters = Typewriter.Visible(_typing, _line.text.Length, _lettersPerSecond);
            _group.alpha = Mathf.MoveTowards(_group.alpha, IsOpen ? 1f : 0f, dt / _fadeTime);
        }
    }
}
