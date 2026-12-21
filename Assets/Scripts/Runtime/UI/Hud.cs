using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;

namespace ItRained.UI {
    /// <summary>
    /// The level's HUD (GDD §7) and its screens: intro card, 3-2-1, pause and results. The rule objects are rebuilt on
    /// every restart, so the HUD polls them once a frame and touches a label only when what it shows changes.
    /// </summary>
    public sealed class Hud : MonoBehaviour {
        [Header("Riding")]
        [SerializeField, Tooltip("parent of the ride's numbers, shown from the 3-2-1 to the finish")] private GameObject _ride;
        [SerializeField] private TMP_Text _title;
        [SerializeField] private TMP_Text _time;
        [SerializeField] private TMP_Text _distance;
        [SerializeField] private UnityEngine.UI.Image _weather;
        [SerializeField, Tooltip("one per WeatherLevel: clear, drizzle, rain, downpour")] private Sprite[] _weatherIcons;
        [SerializeField, Tooltip("blinks during a weather warning")] private UnityEngine.UI.Image _storm;
        [SerializeField, Tooltip("next to the embarrassment bar while the raincoat is worn")] private GameObject _coat;
        [SerializeField] private TMP_Text _countdown;

        [Header("Intro card")]
        [SerializeField] private GameObject _intro;
        [SerializeField] private TMP_Text _introTitle;
        [SerializeField] private TMP_Text _introLine;
        [SerializeField] private TMP_Text _introGoals;
        [SerializeField] private TMP_Text _introStart;

        [Header("Pause")]
        [SerializeField] private GameObject _pause;
        [SerializeField] private TMP_Text _pauseTitle;
        [SerializeField, Tooltip("camera mode: how to resume a pause the hands caused")] private TMP_Text _pauseHint;
        [SerializeField] private UnityEngine.UI.Button _resume;
        [SerializeField] private UnityEngine.UI.Button _pauseRetry;
        [SerializeField] private UnityEngine.UI.Button _pauseMenu;

        [Header("Result")]
        [SerializeField] private GameObject _result;
        [SerializeField] private TMP_Text _outcome;
        [SerializeField, Tooltip("stars and stats, shown after a win")] private GameObject _winInfo;
        [SerializeField] private UnityEngine.UI.Image[] _stars;
        [SerializeField] private TMP_Text _stats;
        [SerializeField] private UnityEngine.UI.Button _retry;
        [SerializeField] private UnityEngine.UI.Button _next;
        [SerializeField] private UnityEngine.UI.Button _menu;
        [SerializeField] private Color _starOn = new Color(0.961f, 0.773f, 0.094f);        // palette 30
        [SerializeField] private Color _starOff = new Color(1f, 1f, 1f, 0.2f);

        private GameManager _game;
        private GameTextTable _text;
        private SessionTuning _session;
        private int _shownState = -1;
        private int _shownTime = -1;
        private int _shownDistance = -1;
        private int _shownWeather = -1;
        private int _shownCount = -1;
        private int _shownGoals = -1;   // 1 once the intro's goals and start prompt show (after Minh's monologue)

        internal bool ShowsRideInfo => _ride.activeSelf;   // tests
        internal string TimeText => _time.text;
        internal Color TimeColor => _time.color;
        internal bool IsIntroOpen => _intro.activeSelf;
        internal string GoalsText => _introGoals.text;
        internal string StartText => _introStart.text;
        internal bool IsPauseOpen => _pause.activeSelf;
        internal bool IsResultOpen => _result.activeSelf;
        internal bool ShowsNext => _next.gameObject.activeSelf;
        internal string OutcomeText => _outcome.text;
        internal UnityEngine.UI.Button ResumeButton => _resume;

        private void Awake() {
            _resume.onClick.AddListener(() => _game.Flow.TogglePause());
            _pauseRetry.onClick.AddListener(() => _game.Restart());
            _retry.onClick.AddListener(() => _game.Restart());
            _next.onClick.AddListener(() => _game.NextLevel());
            _pauseMenu.onClick.AddListener(() => _game.BackToMenu());
            _menu.onClick.AddListener(() => _game.BackToMenu());
        }

        public void Begin(GameManager game, GameTextTable text, SessionTuning session) {
            _game = game;
            _text = text;
            _session = session;
            _shownState = _shownTime = _shownDistance = _shownWeather = _shownCount = _shownGoals = -1;
            _pauseTitle.SetText(text.PauseTitle);
            Label(_resume, text.Resume);
            Label(_pauseRetry, text.Retry);
            Label(_pauseMenu, text.ToMenu);
            Label(_retry, text.Retry);
            Label(_next, text.NextLevel);
            Label(_menu, text.ToMenu);
        }

        public void Apply(SessionFlow flow, LevelConfig level, LevelRun run, StatusMeter status, WeatherMachine weather,
            RaincoatChange coat) {
            if ((int)flow.State != _shownState) {
                _shownState = (int)flow.State;
                Show(flow.State, level, run, status);
            }
            if (flow.State == SessionState.Intro && (_game.InMonologue ? 0 : 1) != _shownGoals) {
                _shownGoals = _game.InMonologue ? 0 : 1;
                ShowGoals(_shownGoals == 1, level);
            }
            if (flow.State == SessionState.Countdown) {
                int count = Mathf.CeilToInt(flow.CountdownLeft);
                if (count != _shownCount) {
                    _shownCount = count;
                    _countdown.SetText("{0}", count);
                }
            }
            _coat.SetActive(coat.IsWorn);
            if (!_ride.activeSelf) {
                return;
            }

            int time = Mathf.CeilToInt(run.TimeLeft) * 2 + (run.TimeLeft < _session.TimeWarning ? 1 : 0);   // and its colour
            if (time != _shownTime) {
                _shownTime = time;
                HudFormat.Time(_time, run.TimeLeft, _session);
            }
            int metres = Mathf.CeilToInt(run.DistanceLeft);
            if (metres != _shownDistance) {
                _shownDistance = metres;
                HudFormat.Distance(_distance, run.DistanceLeft);
            }
            if ((int)weather.Level != _shownWeather) {
                _shownWeather = (int)weather.Level;
                _weather.sprite = _weatherIcons[_shownWeather];
            }
            _storm.enabled = weather.Phase == WeatherPhase.Warning
                && Mathf.Repeat(Time.unscaledTime * _session.WarningBlink, 1f) < 0.5f;
        }

        private void Show(SessionState state, LevelConfig level, LevelRun run, StatusMeter status) {
            _ride.SetActive(state == SessionState.Countdown || state == SessionState.Playing || state == SessionState.Paused);
            _countdown.gameObject.SetActive(state == SessionState.Countdown);
            _intro.SetActive(state == SessionState.Intro);
            _pause.SetActive(state == SessionState.Paused);
            _result.SetActive(state == SessionState.Result);
            _shownCount = -1;
            GameObject selected = null;   // nothing selected outside the pause: Enter must not also press a button
            switch (state) {
                case SessionState.Intro:
                    _introTitle.SetText(level.Title);
                    _introLine.SetText(level.Monologue.Count > 0 ? string.Empty : level.Intro);   // the monologue says it instead
                    break;
                case SessionState.Countdown:
                    _title.SetText(level.IsFunRace ? level.Title : string.Format(_text.LevelNumber, level.Number));
                    break;
                case SessionState.Paused:
                    selected = _resume.gameObject;
                    if (_pauseHint != null) {   // null until the HUD is rebuilt
                        _pauseHint.SetText(_game.HandPaused ? _text.HandsResumeHint : string.Empty);
                    }
                    break;
                case SessionState.Result:
                    ShowResult(run, status, level);
                    break;
            }
            if (EventSystem.current != null) {
                EventSystem.current.SetSelectedGameObject(selected);
            }
        }

        // Emptied rather than hidden, so the title does not move when they appear.
        private void ShowGoals(bool show, LevelConfig level) {
            _introGoals.SetText(show && !level.IsFunRace   // a child's race has no limits to meet
                ? string.Format(_text.Goals, level.Distance, level.TimeLimit, level.WetLimit, level.EmbarrassmentLimit) : string.Empty);
            string start = !_game.UsesHands ? _text.StartHint : level.IsFunRace ? _text.FunRaceStartHintHands : _text.StartHintHands;
            _introStart.SetText(show ? start : string.Empty);
        }

        private void ShowResult(LevelRun run, StatusMeter status, LevelConfig level) {
            bool won = run.Outcome == RunOutcome.Won;
            _outcome.SetText(level.IsFunRace ? _text.FunRaceWon : _text.ForOutcome(run.Outcome));
            _winInfo.SetActive(won);
            _next.gameObject.SetActive(_game.CanGoNext);
            if (!won) {
                return;
            }
            for (int i = 0; i < _stars.Length; i++) {
                _stars[i].color = i < run.Stars ? _starOn : _starOff;
            }
            int left = Mathf.CeilToInt(run.TimeLeft);
            _stats.SetText(string.Format(_text.ResultStats, left / 60, left % 60,
                Mathf.RoundToInt(status.WetShare * 100f), Mathf.RoundToInt(status.EmbarrassmentShare * 100f)));
        }

        private static void Label(UnityEngine.UI.Button button, string text) => button.GetComponentInChildren<TMP_Text>(true).SetText(text);
    }
}
