using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>Prototype HUD: the run's numbers top-left, the weather top-right, the screen's message in the centre.</summary>
    public sealed class DebugHud : MonoBehaviour {
        [SerializeField] private TMP_Text _time;
        [SerializeField] private TMP_Text _stats;
        [SerializeField] private TMP_Text _weather;
        [SerializeField] private TMP_Text _message;
        [SerializeField] private Color _timeWarningColor = new Color(1f, 0.35f, 0.3f);

        private GameTextTable _text;
        private SessionTuning _session;
        private Color _timeColor;
        private int _weatherKey = -1;
        private int _messageKey = -1;

        internal string StatsText => _stats.text;   // tests
        internal bool ShowsRideInfo => _time.enabled;

        private void Awake() => _timeColor = _time.color;

        public void Begin(GameTextTable text, SessionTuning session) {
            _text = text;
            _session = session;
            _weatherKey = -1;
            _messageKey = -1;
        }

        // shortcut: the debug labels below live in code; the Phase 2 HUD takes every line from GameTextTable.
        public void Apply(SessionFlow flow, LevelConfig level, LevelRun run, BikeMotion bike, StatusMeter status,
            WeatherMachine weather, RaincoatChange coat) {
            bool riding = flow.State != SessionState.Arriving;   // the arrival scene is filmed without the ride's numbers
            _time.enabled = riding;
            _stats.enabled = riding;
            _weather.enabled = riding;
            _time.SetText("{0:1} s", run.TimeLeft);
            _time.color = run.TimeLeft < _session.TimeWarning ? _timeWarningColor : _timeColor;
            _stats.SetText("{0:0} m", run.DistanceLeft);   // speed: the cockpit's dial; wet and embarrassment: StatusBars
            ShowWeather(weather, coat);
            ShowMessage(flow, level, run, weather, coat);
        }

        private void ShowWeather(WeatherMachine weather, RaincoatChange coat) {
            int key = (int)weather.Phase | (int)weather.Level << 2 | (int)weather.Forecast << 4
                | (weather.Thunder ? 1 << 6 : 0) | (coat.IsWorn ? 1 << 7 : 0) | (coat.IsChanging ? 1 << 8 : 0);
            if (key == _weatherKey) {
                return;
            }
            _weatherKey = key;
            string coatState = coat.IsChanging ? "changing" : coat.IsWorn ? "on" : "off";
            _weather.SetText($"{weather.Phase} {weather.Level}\nforecast {weather.Forecast}{(weather.Thunder ? ", thunder" : "")}\ncoat {coatState}");
        }

        private void ShowMessage(SessionFlow flow, LevelConfig level, LevelRun run, WeatherMachine weather, RaincoatChange coat) {
            bool hint = flow.State == SessionState.Playing && weather.Phase == WeatherPhase.Raining && !coat.IsWorn
                && level.Number != 1;   // level 1 has its own hints (HintBar)
            int count = flow.State == SessionState.Countdown ? Mathf.CeilToInt(flow.CountdownLeft) : 0;
            int key = (int)flow.State * 100 + count * 2 + (hint ? 1 : 0);
            if (key == _messageKey) {
                return;
            }
            _messageKey = key;

            switch (flow.State) {
                case SessionState.Intro:
                    string goals = string.Format(_text.Goals, level.Distance, level.TimeLimit, level.WetLimit, level.EmbarrassmentLimit);
                    _message.SetText($"{level.Title}\n{level.Intro}\n\n{goals}\n\n{_text.StartHint}");
                    break;
                case SessionState.Countdown:
                    _message.SetText("{0}", count);
                    break;
                case SessionState.Playing:
                    _message.SetText(hint ? _text.PullOverHint : string.Empty);
                    break;
                case SessionState.Paused:
                    _message.SetText(_text.Paused);
                    break;
                case SessionState.Arriving:
                    _message.SetText(string.Empty);   // the scene's lines show in the DialogueBox
                    break;
                default:
                    string stars = run.Outcome == RunOutcome.Won ? "\n" + string.Format(_text.Stars, run.Stars) : string.Empty;
                    _message.SetText($"{_text.ForOutcome(run.Outcome)}{stars}\n\n{_text.ResultHint}");
                    break;
            }
        }
    }
}
