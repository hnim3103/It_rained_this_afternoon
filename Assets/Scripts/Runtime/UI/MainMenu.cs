using System.Collections.Generic;
using ItRained.Audio;
using ItRained.Core;
using ItRained.Player;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace ItRained.UI {
    /// <summary>
    /// The title menu: play the next open level, pick a level (stars, locks), pick a bike, settings. Screens form a
    /// stack (Esc / gamepad B goes back); every screen focuses a button when it opens, so keyboard and gamepad work.
    /// </summary>
    public sealed class MainMenu : MonoBehaviour {
        private const string GameScene = "Main";

        [SerializeField] private MenuText _text;
        [SerializeField, Tooltip("levels 1–7 in order")] private LevelConfig[] _levels;
        [SerializeField] private BikeCatalog _bikes;
        [SerializeField, Tooltip("the button click")] private AudioMix _mix;

        [Header("Screens")]
        [SerializeField] private GameObject _titleScreen;
        [SerializeField] private GameObject _levelScreen;
        [SerializeField] private GameObject _bikeScreen;
        [SerializeField] private GameObject _settingsScreen;

        [Header("Title")]
        [SerializeField] private TMP_Text _gameTitle;
        [SerializeField] private TMP_Text _tagline;
        [SerializeField] private UnityEngine.UI.Button _playButton;
        [SerializeField] private UnityEngine.UI.Button _levelsButton;
        [SerializeField] private UnityEngine.UI.Button _bikeButton;
        [SerializeField] private UnityEngine.UI.Button _settingsButton;

        [Header("Levels")]
        [SerializeField] private LevelCard[] _levelCards;

        [Header("Bike")]
        [SerializeField] private UnityEngine.UI.Button[] _bikeChoices;
        [SerializeField] private TMP_Text _bikeHint;
        [SerializeField, Tooltip("steps through BikeCatalog.Colours")] private UnityEngine.UI.Button _colourChoice;
        [SerializeField] private Color _chosenColor = new Color(0.961f, 0.773f, 0.094f);   // palette 30

        [Header("Settings")]
        [SerializeField] private UnityEngine.UI.Slider _volume;
        [SerializeField] private UnityEngine.UI.Toggle _lowQuality;
        [SerializeField] private TMP_Text _volumeLabel;
        [SerializeField] private TMP_Text _lowQualityLabel;

        [Header("Shared")]
        [SerializeField, Tooltip("one Back button per sub-screen")] private UnityEngine.UI.Button[] _backButtons;
        [SerializeField, Tooltip("UI/Cancel by default")] private InputActionReference _cancel;

        private readonly Dictionary<GameObject, GameObject> _firstFocus = new Dictionary<GameObject, GameObject>();
        private ScreenStack<GameObject> _screens;
        private Progress _progress;
        private AudioSource _clicks;

        internal static IProgressStore StoreOverride { get; set; }   // tests swap in a memory store
        internal Progress Progress => _progress;
        internal GameObject CurrentScreen => _screens.Top;
        internal LevelCard[] LevelCards => _levelCards;

        private void Awake() {
            _progress = new Progress(StoreOverride ?? new PlayerPrefsStore());
            ApplySettings();
            _clicks = new GameObject("UiClicks").AddComponent<AudioSource>();
            DontDestroyOnLoad(_clicks.gameObject);   // the Play button's click sounds on while the game scene loads

            _screens = new ScreenStack<GameObject>(_titleScreen);
            _screens.Changed += (hide, show) => {
                hide.SetActive(false);
                Open(show);
            };
            foreach (GameObject screen in new[] { _levelScreen, _bikeScreen, _settingsScreen }) {
                screen.SetActive(false);
            }

            _gameTitle.SetText(_text.GameTitle);
            _tagline.SetText(_text.Tagline);
            Wire(_playButton, _text.Play, () => Play(NextLevel()));
            Wire(_levelsButton, _text.Levels, () => { FillLevels(); _screens.Push(_levelScreen); });
            Wire(_bikeButton, _text.Bike, () => { FillBikes(); _screens.Push(_bikeScreen); });
            Wire(_settingsButton, _text.Settings, () => { FillSettings(); _screens.Push(_settingsScreen); });
            foreach (UnityEngine.UI.Button back in _backButtons) {
                Wire(back, _text.Back, () => _screens.Back());
            }
            _volume.onValueChanged.AddListener(value => { _progress.Volume = value; ApplySettings(); });
            _lowQuality.onValueChanged.AddListener(on => { _progress.LowQuality = on; ApplySettings(); });

            _firstFocus[_titleScreen] = _playButton.gameObject;
            _firstFocus[_levelScreen] = _levelCards[0].Button.gameObject;
            _firstFocus[_bikeScreen] = _bikeChoices[0].gameObject;
            _firstFocus[_settingsScreen] = _volume.gameObject;
        }

        private void OnEnable() {
            if (_cancel != null) {
                _cancel.action.Enable();
                _cancel.action.performed += OnCancel;
            }
        }

        private void OnDisable() {
            if (_cancel != null) {
                _cancel.action.performed -= OnCancel;
            }
        }

        private void Start() => Open(_titleScreen);

        private void OnDestroy() {
            if (_clicks != null) {
                Destroy(_clicks.gameObject, _mix.Clip(Cue.UiClick).length);   // after the last click has sounded
            }
        }

        internal void Back() => _screens.Back();

        internal void Play(LevelConfig level) {
            MenuChoice.Level = level;
            SceneManager.LoadScene(GameScene);
        }

        /// <summary>The first open level without stars, or the last open one when every open level has stars.</summary>
        internal LevelConfig NextLevel() {
            LevelConfig last = _levels[0];
            foreach (LevelConfig level in _levels) {
                if (!_progress.IsOpen(level.Number)) {
                    break;
                }
                last = level;
                if (_progress.Stars(level.Number) == 0) {
                    return level;
                }
            }
            return last;
        }

        private void OnCancel(InputAction.CallbackContext _) => _screens.Back();

        private void Open(GameObject screen) {
            screen.SetActive(true);
            if (_firstFocus.TryGetValue(screen, out GameObject focus) && EventSystem.current != null) {
                EventSystem.current.SetSelectedGameObject(focus);
            }
        }

        private void FillLevels() {
            for (int i = 0; i < _levelCards.Length; i++) {
                bool shown = i < _levels.Length;
                _levelCards[i].gameObject.SetActive(shown);
                if (!shown) {
                    continue;
                }
                LevelConfig level = _levels[i];
                _levelCards[i].Show(string.Format(_text.LevelNumber, level.Number), level.Title,
                    _progress.Stars(level.Number), _progress.IsOpen(level.Number), _text.Locked, () => { Click(); Play(level); });
            }
        }

        private void FillBikes() {
            _bikeHint.SetText(_text.BikeHint);
            BikeCatalog.Entry[] bikes = _bikes.Bikes;
            for (int i = 0; i < _bikeChoices.Length; i++) {
                bool shown = i < bikes.Length;
                _bikeChoices[i].gameObject.SetActive(shown);
                if (!shown) {
                    continue;
                }
                string id = bikes[i].Id;
                bool chosen = id == _progress.Bike;
                Wire(_bikeChoices[i], chosen ? $"{bikes[i].Name}  ({_text.Chosen})" : bikes[i].Name, () => {
                    _progress.Bike = id;
                    FillBikes();
                });
                _bikeChoices[i].GetComponentInChildren<TMP_Text>().color = chosen ? _chosenColor : Color.white;
            }
            BikeCatalog.Colour[] colours = _bikes.Colours;
            int at = Mathf.Max(0, System.Array.FindIndex(colours, c => c.Swatch == _progress.BikeColour));
            string chip = ColorUtility.ToHtmlStringRGB(colours[at].Shown);   // a block of the colour before its name
            Wire(_colourChoice, $"{_text.Colour}:  <mark=#{chip}FF>      </mark>  {colours[at].Name}", () => {
                _progress.BikeColour = colours[(at + 1) % colours.Length].Swatch;
                FillBikes();
            });
        }

        private void FillSettings() {
            _volumeLabel.SetText(_text.Volume);
            _lowQualityLabel.SetText(_text.LowQuality);
            _volume.SetValueWithoutNotify(_progress.Volume);
            _lowQuality.SetIsOnWithoutNotify(_progress.LowQuality);
        }

        private void ApplySettings() {
            AudioListener.volume = _progress.Volume;
            if (!_progress.HasQualityChoice) {
                return;   // the Web build's default quality stands until the player picks one
            }
            int level = System.Array.IndexOf(QualitySettings.names, _progress.LowQuality ? "Mobile" : "PC");
            if (level >= 0 && level != QualitySettings.GetQualityLevel()) {
                QualitySettings.SetQualityLevel(level, applyExpensiveChanges: true);
            }
        }

        private void Wire(UnityEngine.UI.Button button, string label, System.Action click) {
            button.GetComponentInChildren<TMP_Text>().SetText(label);
            button.onClick.RemoveAllListeners();
            button.onClick.AddListener(() => {
                Click();
                click();
            });
        }

        private void Click() => _clicks.PlayOneShot(_mix.Clip(Cue.UiClick), _mix.Volume(Cue.UiClick));
    }
}
