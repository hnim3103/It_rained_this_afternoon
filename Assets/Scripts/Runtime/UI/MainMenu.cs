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
        [SerializeField, Tooltip("Đua Vui, the children's race: its button, and ?volunteer in the Web address")] private LevelConfig _funRace;
        [SerializeField] private BikeCatalog _bikes;
        [SerializeField, Tooltip("the button click")] private AudioMix _mix;

        [Header("Screens")]
        [SerializeField] private GameObject _titleScreen;
        [SerializeField] private GameObject _levelScreen;
        [SerializeField] private GameObject _bikeScreen;
        [SerializeField] private GameObject _settingsScreen;
        [SerializeField, Tooltip("keyboard or camera: asked on the first Play")] private GameObject _inputScreen;
        [SerializeField, Tooltip("the keyboard's controls, shown once")] private GameObject _keyboardScreen;
        [SerializeField] private CameraSetupScreen _cameraScreen;

        [Header("Input")]
        [SerializeField] private HandControlTuning _handTuning;
        [SerializeField] private TMP_Text _inputHeading;
        [SerializeField] private TMP_Text _inputHint;
        [SerializeField] private UnityEngine.UI.Button _keyboardChoice;
        [SerializeField] private UnityEngine.UI.Button _cameraChoice;
        [SerializeField] private TMP_Text _keyboardHeading;
        [SerializeField] private TMP_Text _keyboardControls;
        [SerializeField, Tooltip("Bắt đầu, or Đã hiểu from the settings")] private UnityEngine.UI.Button _keyboardStart;
        [SerializeField, Tooltip("on the settings screen: opens the input choice")] private UnityEngine.UI.Button _inputSetting;
        [SerializeField, Tooltip("on the settings screen")] private UnityEngine.UI.Button _replayGuide;

        [Header("Title")]
        [SerializeField] private TMP_Text _gameTitle;
        [SerializeField, Tooltip("the blue drop after the title's last letter")] private RectTransform _titleDrop;
        [SerializeField, Tooltip("bottom right: mutes and unmutes")] private UnityEngine.UI.Button _mute;
        [SerializeField] private UnityEngine.UI.Image _muteIcon;
        [SerializeField] private Sprite _soundOn;
        [SerializeField] private Sprite _soundOff;
        [SerializeField] private UnityEngine.UI.Button _playButton;
        [SerializeField] private UnityEngine.UI.Button _levelsButton;
        [SerializeField] private UnityEngine.UI.Button _bikeButton;
        [SerializeField] private UnityEngine.UI.Button _settingsButton;
        [SerializeField, Tooltip("starts the Fun Race")] private UnityEngine.UI.Button _funRaceButton;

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
        private LevelConfig _pending;   // the level the input screens lead to; null when opened from the settings
        private static bool _kioskOpened;   // ?volunteer opens the Fun Race once per page, not on every return to the menu

        internal static IProgressStore StoreOverride { get; set; }   // tests swap in a memory store
        internal Progress Progress => _progress;
        internal GameObject CurrentScreen => _screens.Top;
        internal LevelCard[] LevelCards => _levelCards;
        internal GameObject InputScreen => _inputScreen;
        internal GameObject KeyboardScreen => _keyboardScreen;
        internal CameraSetupScreen CameraScreen => _cameraScreen;
        internal UnityEngine.UI.Button CameraChoice => _cameraChoice;

        private void Awake() {
            MenuChoice.Tracker.Stop();   // back from a camera ride: the camera's light goes off, the next Play calibrates again
            MenuChoice.Calibration = null;
            _progress = new Progress(StoreOverride ?? new PlayerPrefsStore());
            ApplySettings();
            _clicks = new GameObject("UiClicks").AddComponent<AudioSource>();
            DontDestroyOnLoad(_clicks.gameObject);   // the Play button's click sounds on while the game scene loads

            _screens = new ScreenStack<GameObject>(_titleScreen);
            _screens.Changed += (hide, show) => {
                hide.SetActive(false);
                Open(show);
            };
            foreach (GameObject screen in new[] { _levelScreen, _bikeScreen, _settingsScreen, _inputScreen, _keyboardScreen, _cameraScreen.gameObject }) {
                screen.SetActive(false);
            }

            _gameTitle.SetText(_text.GameTitle);
            Wire(_playButton, _text.Play, () => Choose(NextLevel()));
            _inputHeading.SetText(_text.InputHeading);
            _inputHint.SetText(_text.InputHint);
            Wire(_keyboardChoice, _text.Keyboard, () => Pick(camera: false));
            Wire(_cameraChoice, _text.Camera, () => Pick(camera: true));
            _keyboardHeading.SetText(_text.KeyboardHeading);
            _keyboardControls.SetText(_text.KeyboardControls);
            Wire(_replayGuide, _text.ReplayGuide, () => { _pending = null; OpenGuide(replay: true); });
            Wire(_levelsButton, _text.Levels, () => { FillLevels(); _screens.Push(_levelScreen); });
            Wire(_bikeButton, _text.Bike, () => { FillBikes(); _screens.Push(_bikeScreen); });
            Wire(_settingsButton, _text.Settings, () => { FillSettings(); _screens.Push(_settingsScreen); });
            if (_funRaceButton != null && _funRace != null) {   // null until the menu is rebuilt
                Wire(_funRaceButton, _text.FunRace, () => Choose(_funRace));
            }
            foreach (UnityEngine.UI.Button back in _backButtons) {
                Wire(back, _text.Back, () => _screens.Back());
            }
            _volume.onValueChanged.AddListener(value => { _progress.Volume = value; _progress.Muted = false; ApplySettings(); });
            if (_mute != null) {   // null until the menu is rebuilt
                _mute.onClick.AddListener(() => { _progress.Muted = !_progress.Muted; ApplySettings(); });
            }
            _lowQuality.onValueChanged.AddListener(on => { _progress.LowQuality = on; ApplySettings(); });

            _firstFocus[_titleScreen] = _playButton.gameObject;
            _firstFocus[_levelScreen] = _levelCards[0].Button.gameObject;
            _firstFocus[_bikeScreen] = _bikeChoices[0].gameObject;
            _firstFocus[_settingsScreen] = _volume.gameObject;
            _firstFocus[_inputScreen] = _keyboardChoice.gameObject;
            _firstFocus[_keyboardScreen] = _keyboardStart.gameObject;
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

        private void Start() {
            Open(_titleScreen);
            if (!_kioskOpened && _funRace != null && UrlFlag.Has(Application.absoluteURL, "volunteer")) {
                _kioskOpened = true;
                Choose(_funRace);
            }
            if (_titleDrop != null) {   // after the layout: the title's last letter has its place by now
                Canvas.ForceUpdateCanvases();
                _gameTitle.ForceMeshUpdate();
                TMP_CharacterInfo last = _gameTitle.textInfo.characterInfo[_gameTitle.textInfo.characterCount - 1];
                _titleDrop.localPosition = (Vector3)(Vector2)last.topRight + new Vector3(_titleDrop.rect.width * 0.6f, -_titleDrop.rect.height * 0.1f);
            }
        }

        private void OnDestroy() {
            if (_clicks != null) {
                Destroy(_clicks.gameObject, _mix.Clip(Cue.UiClick).length);   // after the last click has sounded
            }
        }

        internal void Back() => _screens.Back();

        /// <summary>Play a level: the first time, ask keyboard or camera; then that control's guide once; then ride.</summary>
        internal void Choose(LevelConfig level) {
            _pending = level;
            if (_progress.HasInputChoice) {
                OpenGuide(replay: false);
            }
            else {
                _screens.Push(_inputScreen);
            }
        }

        internal void Play(LevelConfig level, HandCalibration grip = null) {
            MenuChoice.Level = level;
            MenuChoice.Calibration = grip;   // null rides on the keyboard
            SceneManager.LoadScene(GameScene);
        }

        // From the input screen: before a level, go on to that control; from the settings, only save it.
        private void Pick(bool camera) {
            _progress.UseCamera = camera;
            if (_pending != null) {
                OpenGuide(replay: false);
            }
            else {
                FillSettings();
                _screens.Back();
            }
        }

        // The saved control's next screen: the camera always sets up (with the full guide the first time or on a replay);
        // the keyboard shows its card the first time or on a replay, else the level starts at once.
        private void OpenGuide(bool replay) {
            if (_progress.UseCamera) {
                bool firstTime = replay || !_progress.CameraGuideDone;
                bool funRace = _pending != null && _pending.IsFunRace;   // no calibration or practice: hands up and tilt
                _cameraScreen.Begin(_text, _handTuning, MenuChoice.Tracker, firstTime, grip => {
                    if (firstTime && !funRace) {   // the practice was skipped: the story levels still owe it
                        _progress.CameraGuideDone = true;
                    }
                    if (_pending != null) {
                        _cameraScreen.HandOff();
                        Play(_pending, grip);
                    }
                    else {
                        _screens.Back();   // a replay from the settings: the camera closes
                    }
                }, UseKeyboardInstead, calibrate: !funRace);
                _screens.Push(_cameraScreen.gameObject);
            }
            else if (replay || !_progress.KeyboardCardSeen) {
                Wire(_keyboardStart, _pending != null ? _text.Start : _text.GotIt, () => {
                    _progress.KeyboardCardSeen = true;
                    if (_pending != null) {
                        Play(_pending);
                    }
                    else {
                        _screens.Back();
                    }
                });
                _screens.Push(_keyboardScreen);
            }
            else {
                Play(_pending);
            }
        }

        // The camera cannot run, or the player gave up on it: the keyboard is saved, and the level goes on with it.
        private void UseKeyboardInstead() {
            _progress.UseCamera = false;
            _screens.Back();
            if (_pending != null) {
                OpenGuide(replay: false);
            }
            else {
                FillSettings();
            }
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
                    _progress.Stars(level.Number), _progress.IsOpen(level.Number), _text.Locked, () => { Click(); Choose(level); });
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
            Wire(_inputSetting, string.Format(_text.InputSetting, _progress.UseCamera ? _text.Camera : _text.Keyboard), () => {
                _pending = null;
                _screens.Push(_inputScreen);
            });
        }

        private void ApplySettings() {
            AudioListener.volume = _progress.Loudness;
            if (_muteIcon != null) {
                _muteIcon.sprite = _progress.Muted ? _soundOff : _soundOn;
            }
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
