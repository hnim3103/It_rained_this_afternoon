using System;
using ItRained.Player;
using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>
    /// The menu's camera setup screen (camera-control plan §12): shows the CameraSetup steps, starts the tracker when the
    /// player agrees, shows the camera preview once the camera sends a picture, and lets the player switch webcams
    /// (Đổi camera). Leaving the screen closes the camera
    /// unless the level was started with it.
    /// </summary>
    public sealed class CameraSetupScreen : MonoBehaviour {
        [SerializeField] private TMP_Text _title;
        [SerializeField] private TMP_Text _body;
        [SerializeField, Tooltip("loading, then the calibration hold")] private UnityEngine.UI.Image _bar;
        [SerializeField, Tooltip("one per practised gesture, Go to Resume")] private TMP_Text[] _practice;
        [SerializeField, Tooltip("Bật camera, or Thử lại")] private UnityEngine.UI.Button _primary;
        [SerializeField] private UnityEngine.UI.Button _keyboard;
        [SerializeField] private Color _doneColor = new Color(0.961f, 0.773f, 0.094f);   // palette 30
        [SerializeField] private Color _waitingColor = new Color(0.91f, 0.863f, 0.769f, 0.45f);

        private MenuText _text;
        private HandControlTuning _tuning;
        private IHandTracker _tracker;
        private CameraSetup _setup;
        private bool _previewOn;
        private UnityEngine.UI.Button _switch;   // a copy of _keyboard, so the scene needs no new button
        private readonly HandFrame _frame = new HandFrame();
        private bool _practise;
        private bool _calibrate;
        private bool _handedOff;
        private int _shown = -1;   // step × 1000 + percent, so labels change only when what they show does
        private Action<HandCalibration> _done;

        internal CameraSetup Setup => _setup;   // tests
        internal string BodyText => _body.text;
        internal UnityEngine.UI.Button KeyboardButton => _keyboard;
        internal UnityEngine.UI.Button PrimaryButton => _primary;

        private void Update() {
            if (_setup == null) {
                return;
            }
            bool isNew = _setup.Step != CameraSetupStep.Why && _tracker.Read(_frame);
            CameraSetupStep before = _setup.Step;
            _setup.Tick(Time.unscaledDeltaTime, _tracker.State, _tracker.LoadProgress, _frame, isNew);
            bool preview = _setup.Step > CameraSetupStep.Loading && _setup.Step != CameraSetupStep.Problem;
            if (preview != _previewOn) {
                _previewOn = preview;
                _tracker.ShowPreview(preview);   // from the camera's first picture on, the Fun Race too
            }
            Show();
            if (_setup.Step == CameraSetupStep.Done && before != CameraSetupStep.Done) {
                _done(_setup.Calibration);
            }
        }

        private void OnDisable() {
            if (_tracker == null) {
                return;
            }
            _previewOn = false;
            _tracker.ShowPreview(false);
            if (!_handedOff) {
                _tracker.Stop();   // the camera's light goes off
            }
        }

        /// <param name="firstTime">explain, then practise each gesture after the calibration</param>
        /// <param name="done">the calibration, once the setup is through</param>
        /// <param name="useKeyboard">the player gave up on the camera</param>
        /// <param name="calibrate">false for the Fun Race: no calibration and no practice, the race starts once the camera runs</param>
        public void Begin(MenuText text, HandControlTuning tuning, IHandTracker tracker, bool firstTime,
            Action<HandCalibration> done, Action useKeyboard, bool calibrate = true) {
            _text = text;
            _tuning = tuning;
            _tracker = tracker;
            _practise = firstTime && calibrate;
            _calibrate = calibrate;
            _done = done;
            _handedOff = false;
            _keyboard.GetComponentInChildren<TMP_Text>().SetText(text.UseKeyboard);
            _keyboard.onClick.RemoveAllListeners();
            _keyboard.onClick.AddListener(() => useKeyboard());
            _primary.onClick.RemoveAllListeners();
            _primary.onClick.AddListener(OnPrimary);
            if (_switch == null) {
                _switch = Instantiate(_keyboard, _keyboard.transform.parent);
                _switch.name = "CameraSwitchButton";
                _switch.transform.SetSiblingIndex(_keyboard.transform.GetSiblingIndex());   // above Dùng bàn phím
            }
            _switch.onClick.RemoveAllListeners();
            _switch.onClick.AddListener(OnSwitch);
            Restart(explain: firstTime);
        }

        /// <summary>The level starts with the camera: it stays on.</summary>
        public void HandOff() => _handedOff = true;

        private void Restart(bool explain) {
            _setup = new CameraSetup(_tuning, explain, _practise, _calibrate);
            _shown = -1;
            if (!explain) {
                _tracker.Start(_tuning);
            }
            Show();
        }

        private void OnPrimary() {
            if (_setup.Step == CameraSetupStep.Why) {
                _tracker.Start(_tuning);
                _setup.Accept();
            }
            else {   // a retry after a problem
                _tracker.Stop();
                Restart(explain: false);
            }
        }

        /// <summary>The next webcam: the player judges each one by the preview.</summary>
        private void OnSwitch() {
            string[] cameras = _tracker.Cameras;
            _tracker.CameraName = cameras[(Array.IndexOf(cameras, _tracker.CameraName) + 1) % cameras.Length];
            _tracker.Stop();
            Restart(explain: false);
        }

        private void Show() {
            CameraSetupStep step = _setup.Step;
            int percent = Mathf.FloorToInt(_setup.Progress * 100f);
            int shown = (int)step * 1000 + percent;
            if (shown == _shown) {
                return;
            }
            _shown = shown;
            bool practising = step >= CameraSetupStep.Go && step <= CameraSetupStep.Done && _practise;
            _title.SetText(practising ? _text.PracticeHeading : _text.CameraHeading);
            switch (step) {
                case CameraSetupStep.Why: _body.SetText(_text.CameraWhy); break;
                case CameraSetupStep.Asking: _body.SetText(_text.CameraAsking); break;
                case CameraSetupStep.Loading: _body.SetText(string.Format(_text.CameraLoading, percent)); break;
                case CameraSetupStep.Calibrating: _body.SetText(_text.CameraCalibrate); break;
                case CameraSetupStep.Done: _body.SetText(_text.CameraReady); break;
                case CameraSetupStep.Problem: _body.SetText(_text.CameraProblem(_setup.Problem)); break;
                default: _body.SetText(string.Empty); break;
            }
            _bar.gameObject.SetActive(step == CameraSetupStep.Loading || step == CameraSetupStep.Calibrating);
            _bar.fillAmount = _setup.Progress;
            for (int i = 0; i < _practice.Length; i++) {
                _practice[i].gameObject.SetActive(practising);
                var gesture = (CameraSetupStep)((int)CameraSetupStep.Go + i);
                string line = i < _text.Practice.Length ? _text.Practice[i] : string.Empty;
                _practice[i].SetText(step > gesture ? $"{line}  · {_text.PracticeDone}" : step == gesture ? $"• {line}" : line);
                _practice[i].color = step > gesture ? _doneColor : step == gesture ? Color.white : _waitingColor;
            }
            bool retry = step == CameraSetupStep.Problem
                && _setup.Problem != TrackerState.Unsupported && _setup.Problem != TrackerState.Insecure;
            _primary.gameObject.SetActive(step == CameraSetupStep.Why || retry);
            _primary.GetComponentInChildren<TMP_Text>().SetText(step == CameraSetupStep.Why ? _text.CameraOn : _text.Retry);
            _keyboard.gameObject.SetActive(step == CameraSetupStep.Why || step == CameraSetupStep.Problem);
            _switch.gameObject.SetActive(step != CameraSetupStep.Why && _tracker.Cameras.Length > 1);
            _switch.GetComponentInChildren<TMP_Text>().SetText(_text.CameraSwitch(_tracker.CameraName));
        }
    }
}
