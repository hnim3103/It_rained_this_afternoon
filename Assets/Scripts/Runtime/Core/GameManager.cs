using System.Collections.Generic;
using ItRained.Audio;
using ItRained.Cameras;
using ItRained.Environment;
using ItRained.Player;
using ItRained.UI;
using ItRained.Weather;
using ItRained.Traffic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Serialization;
using UnityEngine.SceneManagement;

namespace ItRained.Core {
    /// <summary>Composition root and the only Update: session keys, then every system in frame order with the session's dt.</summary>
    public sealed class GameManager : MonoBehaviour {
        private const string MenuScene = "Menu";
        [SerializeField] private GameTuning _tuning;
        [SerializeField] private GameTextTable _text;
        [SerializeField, Tooltip("in order; Enter on a won result goes to the next")] private LevelConfig[] _levels;
        [SerializeField, Tooltip("the level played first")] private LevelConfig _level;
        [SerializeField, Tooltip("leave empty to use the project-wide actions")] private InputActionAsset _actions;
        [SerializeField, Tooltip("QualityHigh first: the fallback")] private QualityProfile[] _qualities;
        [SerializeField, Tooltip("renders the side mirrors")] private Camera _mirror;
        [SerializeField, Tooltip("the Gate 2 worst case, started by ?stress in the Web address")] private LevelConfig _stressLevel;
        [SerializeField] private PerfOverlay _perf;
        [SerializeField] private RideInputSource _input;
        [SerializeField, Tooltip("camera mode's gestures")] private HandControlTuning _handTuning;
        [SerializeField] private BikeController _bike;
        [SerializeField] private RaincoatController _raincoat;
        [SerializeField] private PlayerStatus _status;
        [SerializeField] private FirstPersonCamera _camera;
        [SerializeField, Tooltip("streaks at the edges of the view near the top speed")] private SpeedLines _speedLines;
        [SerializeField] private StreetTreadmill _street;
        [SerializeField, Tooltip("people sheltering under the awnings when it rains")] private SidewalkLife _life;
        [SerializeField] private WeatherSystem _weather;
        [SerializeField] private WeatherGreybox _weatherView;
        [SerializeField] private CloudLayer _clouds;
        [SerializeField] private TrafficSpawner _traffic;
        [SerializeField] private CrashFlash _flash;
        [SerializeField] private RaincoatProgressBar _raincoatBar;
        [SerializeField] private Hud _hud;
        [SerializeField, Tooltip("the scene's cockpit: replaced by the bike picked in the menu")] private Cockpit _cockpit;
        [SerializeField] private BikeCatalog _bikes;
        [SerializeField, FormerlySerializedAs("_arrivalShot")] private CutsceneDirector _director;
        [SerializeField] private DestinationStage _stage;
        [SerializeField] private NightLights _night;
        [SerializeField] private ScreenFade _fade;
        [SerializeField] private StatusBars _statusBars;
        [SerializeField] private DialogueBox _dialogue;
        [SerializeField] private VisorDrops _visor;
        [SerializeField] private TutorialHints _hintTuning;
        [SerializeField] private HintBar _hintBar;

        private HintSequencer _hints;   // level 1 only
        [SerializeField] private WheelSplashes _splashes;
        [SerializeField] private AudioDirector _audio;

        private SessionFlow _flow;
        private LevelRun _run;
        private InputAction _pause;
        private InputAction _restart;
        private InputAction _next;
        private AutoPark _park;
        private CutsceneTimeline _arrival;
        private ArrivalSceneData _scene;   // null on a level without a story (tests)
        private QualityProfile _quality;
        private float Spot => _level.Distance + _tuning.Session.ParkDistance;
        private Progress _progress;
        private InputAction _menu;
        private int _monologueLine = -1;   // the intro line Minh is saying; -1 = none, the goals show
        private CameraRideInput _hands;    // camera mode; null on the keyboard
        private float _resultTime;         // s on the result screen, for the Fun Race's restart
        private UnityEngine.Rendering.Volume _speedLook;   // null when the quality level has none

        internal RideInputSource Input { set => _input = value; }   // tests swap in a scripted rider
        internal SessionFlow Flow => _flow;
        internal LevelRun Run => _run;
        internal LevelConfig Level => _level;
        internal BikeController Bike => _bike;
        internal RaincoatController Raincoat => _raincoat;
        internal PlayerStatus Status => _status;
        internal WeatherSystem Weather => _weather;
        internal TrafficSpawner Traffic => _traffic;
        internal CrashFlash Flash => _flash;
        internal StreetTreadmill Street => _street;
        internal SidewalkLife Life => _life;
        internal FirstPersonCamera Camera => _camera;
        internal HintSequencer Hints => _hints;
        internal HintBar HintBar => _hintBar;
        internal Cockpit Cockpit => _cockpit;
        internal CutsceneTimeline Arrival => _arrival; // tests
        internal void SkipArrival() => _arrival?.Skip();
        internal DestinationStage Stage => _stage;
        internal NightLights Night => _night;
        internal CutsceneDirector Director => _director;
        internal StatusBars StatusBars => _statusBars;
        internal DialogueBox Dialogue => _dialogue;
        internal ScreenFade Fade => _fade;
        internal Hud Hud => _hud;
        internal AudioDirector AudioDirector => _audio;
        internal QualityProfile Quality => _quality;
        internal bool InMonologue => _monologueLine >= 0;
        internal bool UsesHands => _hands != null;
        internal bool HandPaused { get; private set; }   // the hands left the camera; fists resume
        internal static IProgressStore StoreOverride { get; set; }
        internal bool CanGoNext {   // a won level with one after it
            get {
                int index = System.Array.IndexOf(_levels, _level);
                return _run.Outcome == RunOutcome.Won && index >= 0 && index + 1 < _levels.Length;
            }
        }

        private void Awake() {
            if (_actions == null) {
                _actions = InputSystem.actions;
            }
            _pause = _actions.FindAction("Session/Pause", throwIfNotFound: true);
            _restart = _actions.FindAction("Session/Restart", throwIfNotFound: true);
            _next = _actions.FindAction("Session/Next", throwIfNotFound: true);
            _menu = _actions.FindAction("Session/Menu", throwIfNotFound: true);
            _progress = new Progress(StoreOverride ?? new PlayerPrefsStore());
            RideTheChosenBike();
        }

        private void RideTheChosenBike() {
            BikeCatalog.Entry bike = _bikes.Find(_progress.Bike);
            if (bike.Cockpit.name != _cockpit.name) {   // the scene holds the Dream
                Cockpit chosen = Instantiate(bike.Cockpit, _cockpit.transform.parent);
                chosen.transform.SetLocalPositionAndRotation(_cockpit.transform.localPosition, _cockpit.transform.localRotation);
                chosen.name = bike.Cockpit.name;
                _cockpit.gameObject.SetActive(false);   // Destroy waits for the end of the frame
                Destroy(_cockpit.gameObject);
                _cockpit = chosen;
            }
            _director.UseBike(_cockpit.gameObject, bike.Id);
            int colour = _progress.BikeColour;
            if (colour >= 0) {
                foreach (string part in new[] { "Front", "Apron" }) {   // Apron: the still leg shield of a bike whose bars turn
                    Transform found = Deep(_cockpit.transform, part);
                    if (found != null) {
                        Paint(found.gameObject, bike.CockpitBody, colour);
                    }
                }
            }
            // one bike from the seat and in the arrival scenes: the colour picked, or else the cockpit's own
            Paint(_director.StandInLook, bike.StandInBody, colour >= 0 ? colour : bike.CockpitBody);
        }

        private static Transform Deep(Transform root, string name) {
            foreach (Transform child in root.GetComponentsInChildren<Transform>(true)) {
                if (child.name == name) {
                    return child;
                }
            }
            return null;
        }

        private static void Paint(GameObject part, int body, int colour) {
            foreach (MeshFilter filter in part.GetComponentsInChildren<MeshFilter>(true)) {
                filter.sharedMesh = BodyPaint.Repainted(filter.sharedMesh, body, colour);
            }
        }

        private void OnEnable() {
            _actions.FindActionMap("Session", throwIfNotFound: true).Enable();
            _weatherView.LightningStruck += _audio.Lightning;
            _traffic.Honked += _audio.Horn;
        }

        private void OnDisable() {
            _actions.FindActionMap("Session", throwIfNotFound: true).Disable();
            _weatherView.LightningStruck -= _audio.Lightning;
            _traffic.Honked -= _audio.Horn;
        }

        private void Start() {
            _quality = QualityProfile.Pick(_qualities, QualitySettings.names[QualitySettings.GetQualityLevel()]);
            _weatherView.UseQuality(_quality.RainShare);
            AddVolume("QualityLook", _quality.Look, 1f);
            _speedLook = AddVolume("SpeedLook", _quality.SpeedLook, 0f);
            bool stress = UrlFlag.Has(Application.absoluteURL, "stress");
            _perf.gameObject.SetActive(stress);
            LevelConfig level = stress ? _stressLevel : MenuChoice.Level != null ? MenuChoice.Level : _level;
            if (MenuChoice.Calibration != null && _handTuning != null) {
                HandCalibration grip = MenuChoice.Calibration;
                UseHands(MenuChoice.Tracker, grip.GripHeight, level.IsFunRace, grip.IsDone ? grip.TurnBaseline : 0f);
            }
            StartLevel(level);
        }

        private void Update() {
            RideCommands commands = _input.Read();   // first: camera mode's gestures drive the session too
            if (_level.IsFunRace) {   // the bike rides itself: steering is a child's only control
                commands.Throttle = true;
                commands.Brake = false;
                commands.HoldRaincoat = false;
            }
            HandleSessionKeys();
            if (_hands != null) {
                HandleHands();
            }
            if (InMonologue && _flow.State != SessionState.Intro) {
                Say(-1);   // the ride started without the last Enter (tests): the monologue is over
            }
            float dt = _flow.Tick(Time.deltaTime);

            if (dt > 0f) {
                if (_flow.State == SessionState.Arriving) {
                    TickArrival(dt, ref commands);
                }
                else {
                    _raincoat.Tick(dt, commands.HoldRaincoat, _bike.Motion);   // before the bike: it sets the lock
                    _bike.Tick(dt, commands);
                    _traffic.Tick(dt, _bike.Motion, _weather.Machine.Level != WeatherLevel.Clear);
                    if (_traffic.Flow.Hits(_bike.Motion) && _bike.Motion.Crash()) {
                        _flash.Play();
                        _camera.Shake();
                        _audio.Crash();
                    }
                    _weather.Tick(dt);
                    _status.Tick(dt, _weather.Machine.Level, _bike.Motion.Speed, _raincoat.Change.Cover);
                    WeatherMachine sky = _weather.Machine;
                    bool rainComing = sky.Level != WeatherLevel.Clear
                        || (sky.Phase == WeatherPhase.Warning && sky.Forecast != WeatherLevel.Clear);
                    _hints?.Tick(_bike.Motion.Speed, _bike.Motion.Lane, _raincoat.Change.CanChange(_bike.Motion), rainComing,
                        _raincoat.Change.IsWorn);
                    _run.Tick(dt, _bike.Motion.Distance, _status.Meter);
                    if (_run.Outcome != RunOutcome.Playing) {
                        BeginArrival();   // a loss too: its scene plays at the destination (story_plan.md §7)
                    }
                }
                if (_perf.isActiveAndEnabled) {
                    _perf.Apply(Time.unscaledDeltaTime, _flow.State == SessionState.Playing && _weather.Machine.Level == WeatherLevel.Downpour);
                }
            }

            if (_flow.State == SessionState.Arriving && _arrival.Phase != CutscenePhase.Fade) {
                _director.Apply(_arrival, _bike.transform, _stage.Cast);
            }
            else {
                _camera.Apply(_bike.Motion, dt);
            }
            if (_speedLook != null) {   // the arrival's shots are not ridden
                _speedLook.weight = _flow.State == SessionState.Arriving ? 0f
                    : CameraFeel.FastShare(_bike.Motion.Speed, _tuning.Bike.LaneMaxSpeed(BikeTuning.LaneCount - 1), _camera.Tuning);
            }
            if (_speedLines != null) {   // none while filming the arrival
                _speedLines.Apply(_flow.State == SessionState.Playing ? dt : 0f, _bike.Motion.Speed, _tuning.Bike.LaneMaxSpeed(BikeTuning.LaneCount - 1));
            }
            // heading + is a left turn (BikeController); the bars turn right for a positive share
            _cockpit.Apply(dt, _bike.Motion.Speed, commands.Throttle, _raincoat.Change.IsWorn,
                -_bike.Motion.Heading / _tuning.Bike.MaxHeading);
            _weatherView.Apply(_weather.Machine, dt);
            _clouds.Apply(_weather.Machine, _bike.Motion.Distance, dt);
            _raincoatBar.Apply(_raincoat.Change);
            _street.Follow(_bike.Motion.Distance);
            _life.Apply(_weather.Machine.Level);
            _traffic.Apply();
            _splashes.Apply(dt, _traffic.Flow.Vehicles, _bike.Motion.Distance, _weatherView.Wetness, _tuning.Bike);
            _flash.Apply(dt);
            _visor.Apply(dt, _weather.Machine.Level, _bike.Motion.Speed, _flow.State != SessionState.Arriving && _quality.VisorDrops);
            bool card = _flow.State == SessionState.Arriving && _arrival.Phase == CutscenePhase.Card;
            _fade.Apply(_flow.State == SessionState.Arriving ? _arrival.FadeAlpha : 0f, card ? _scene.Card : string.Empty);
            _hud.Apply(_flow, _level, _run, _status.Meter, _weather.Machine, _raincoat.Change);
            _statusBars.gameObject.SetActive(_flow.State != SessionState.Arriving);   // hidden while the scene is filmed
            _statusBars.Apply(_status.Meter);
            _dialogue.Apply(Time.deltaTime);
            string hint = _flow.State != SessionState.Playing ? string.Empty
                : _level.IsFunRace ? UsesHands ? _text.FunRaceSteerHintHands : _text.FunRaceSteerHint
                : _hints != null ? _hintTuning.TextFor(_hints.Current, _text, UsesHands)
                : _weather.Machine.Phase == WeatherPhase.Raining && !_raincoat.Change.IsWorn
                    ? UsesHands ? _text.PullOverHintHands : _text.PullOverHint   // levels 2-7
                : string.Empty;
            _hintBar.Apply(Time.unscaledDeltaTime, hint, _hintTuning.FadeTime);
            _mirror.enabled = _quality.RendersMirror(Time.frameCount); // a skipped frame keeps the last mirror image
            _audio.Typing(_dialogue.IsOpen ? _dialogue.Typed : 0);
            _audio.Tick(Time.unscaledDeltaTime, new MixState {
                Weather = _weather.Machine.Level,
                Paused = _flow.State == SessionState.Paused,
                TrafficDensity = _level.TrafficDensity,
                Speed = _bike.Motion.Speed / _tuning.Bike.LaneMaxSpeed(BikeTuning.LaneCount - 1),
                Throttle = dt > 0f && commands.Throttle,
                EngineOn = _arrival == null || _arrival.Phase <= CutscenePhase.RideIn,   // switched off once parked
                ChangingCoat = _raincoat.Change.IsChanging,
            });
        }

        // A global volume over the street's look (priority 0), or null when the quality level has no such profile.
        private UnityEngine.Rendering.Volume AddVolume(string name, UnityEngine.Rendering.VolumeProfile profile, float weight) {
            if (profile == null) {
                return null;
            }
            var volume = new GameObject(name).AddComponent<UnityEngine.Rendering.Volume>();
            volume.isGlobal = true;
            volume.priority = 1f;
            volume.sharedProfile = profile;
            volume.weight = weight;
            return volume;
        }

        /// <summary>Camera mode: the hands on the handlebar ride, merged with the keyboard.</summary>
        internal void UseHands(IHandTracker tracker, float gripHeight, bool handsUp = false, float turnBaseline = 0f) {
            _hands = gameObject.AddComponent<CameraRideInput>();
            _hands.Begin(tracker, _handTuning, gripHeight, _input, handsUp, turnBaseline);
            _input = _hands;
            tracker.ShowPreview(true);   // the rider sees their hands stay in the picture; the menu's Stop hides it
        }

        public void StartLevel(LevelConfig level) {
            _level = level;
            _flow = new SessionFlow(_tuning.Session);
            BeginSystems();
            _hud.Begin(this, _text, _tuning.Session);
            _statusBars.Begin(_text);
            Say(0);   // a level without a monologue closes the box and shows the goals at once
        }

        public void Restart() {
            BeginSystems();
            _flow.Restart();
        }

        // Every system gets a fresh rule object: nothing from the last attempt survives a restart.
        private void BeginSystems() {
            _bike.Begin(_tuning);
            _raincoat.Begin(_tuning);
            _status.Begin(_tuning, _level);
            _camera.Begin(_tuning.Bike);
            _cockpit.Begin();
            WeatherSettings weather = _level.Weather;
            int seed = weather.FixedSeed ? weather.Seed : System.Environment.TickCount; 
            _street.Begin(_tuning.Road, seed, Spot, _level.Story != null ? _level.Story.StreetSegments : null);
            _life.Begin(_tuning.StreetLife, _tuning.Road, seed);   // before NightLights: the figures wear the street's palette
            _stage.Show(_level.Story, _tuning.Road.FacadeX, Spot, _tuning.Road.SidewalkHeight);   // the set stands on the sidewalk
            TimeOfDay time = _level.Story != null ? _level.Story.TimeOfDay : null;
            _weatherView.Begin(time);
            _night.Apply(time != null && time.LampsOn, _street.transform, _stage.transform);
            _weather.Begin(weather, seed);
            _clouds.Begin(seed, time != null ? time.SkyTint : Color.white);
            _traffic.Begin(_level, _tuning.Bike, seed);
            _flash.Begin();
            _hints = _level.Number == 1 && !_level.IsFunRace ? new HintSequencer(_hintTuning.ThrottleDoneSpeed, _hintTuning.OutwardDoneLane) : null;
            _run = new LevelRun(_level.Distance, _level.TimeLimit, _tuning.Stars, canLose: !_level.IsFunRace);
            _park = new AutoPark(_tuning.Bike);
            _arrival = null;
            _director.Begin();
            _audio.Begin(seed, _progress.Bike);
        }

        private void HandleSessionKeys() {
            switch (_flow.State) {
                case SessionState.Intro:
                    if (_next.WasPressedThisFrame()) {
                        AdvanceIntro();
                    }
                    break;
                case SessionState.Result:
                    _resultTime += Time.unscaledDeltaTime;
                    if (_level.IsFunRace && _resultTime >= _tuning.Session.FunRaceRestartTime) {
                        StartLevel(_level);   // back to the start card: the next child's hands or Enter start the race
                    }
                    else if (_restart.WasPressedThisFrame()) {
                        Restart();
                    }
                    else if (_next.WasPressedThisFrame()) {
                        NextLevel();
                    }
                    else if (_menu.WasPressedThisFrame()) {
                        BackToMenu();
                    }
                    break;
                case SessionState.Arriving:
                    if (_next.WasPressedThisFrame()) {
                        _arrival.Skip();
                    }
                    break;
                default:   // Countdown, Playing, Paused
                    if (_pause.WasPressedThisFrame()) {
                        _flow.TogglePause();
                    }
                    else if (_restart.WasPressedThisFrame()) {
                        Restart();
                    }
                    else if (_flow.State == SessionState.Paused && _menu.WasPressedThisFrame()) {
                        BackToMenu();
                    }
                    break;
            }
        }

        // Fists held start the level (one intro line at a time, like Enter); hands out of view pause the ride, and fists
        // resume only that pause: a pause from Esc resumes from the keyboard.
        private void HandleHands() {
            switch (_flow.State) {
                case SessionState.Intro:
                    if (_hands.GripStarted) {
                        AdvanceIntro();
                    }
                    break;
                case SessionState.Playing:
                    if (_hands.WentAway && !_level.IsFunRace) {   // a child who lets go rides on, straight
                        _flow.TogglePause();
                        HandPaused = true;
                    }
                    break;
                case SessionState.Paused:
                    if (HandPaused && _hands.GripStarted) {
                        _flow.TogglePause();
                    }
                    break;
            }
            HandPaused &= _flow.State == SessionState.Paused;
        }

        // One Enter does one thing: finish the typing, or the next line, or (once the goals show) start the ride.
        internal void AdvanceIntro() {
            if (!InMonologue) {
                _flow.Start();
            }
            else if (_dialogue.IsTyping) {
                _dialogue.Finish();
            }
            else {
                Say(_monologueLine + 1);
            }
        }

        private void Say(int line) {
            _monologueLine = line >= 0 && line < _level.Monologue.Count ? line : -1;
            if (InMonologue) {
                _dialogue.Show(_text.PlayerName, _level.Monologue[_monologueLine]);
            }
            else {
                _dialogue.Hide();
            }
        }

        internal void NextLevel() {
            if (CanGoNext) {
                StartLevel(_levels[System.Array.IndexOf(_levels, _level) + 1]);
            }
            else {
                Restart();   // lost, or the last level: Enter plays this one again
            }
        }

        // The run is over, won or lost: the game takes the bike to the curb and plays the outcome's scene; the clock, the
        // stats and crashes stay frozen from here. A loss first fades to black and puts the bike just before the spot.
        private void BeginArrival() {
            if (_run.Outcome == RunOutcome.Won && System.Array.IndexOf(_levels, _level) >= 0) {   // not the stress level or the Fun Race
                _progress.Record(_level.Number, _run.Stars); // the best stars stay; stars on this level open the next one
            }
            _flow.Arrive();
            _raincoat.Change.Stop();   // a change cut short by the run ending: its bar goes, and it no longer locks the bike
            _bike.Motion.IsLocked = false;
            ArrivalScene scene = ArrivalScenes.For(_run.Outcome);
            _scene = _level.Story != null ? _level.Story.Scene(scene) : null;
            float[] lines = _scene != null ? _scene.Seconds(_tuning.Session.LineTime) : new float[0];
            _arrival = new CutsceneTimeline(_tuning.Session, ArrivalScenes.Fades(scene), lines, walkIn: _scene != null && _scene.EmptyDoor,
                card: _scene != null && !string.IsNullOrEmpty(_scene.Card));
            if (!ArrivalScenes.Fades(scene)) {
                PlayScene();
            }
        }

        private void PlayScene() {
            Transform set = _stage.Set;
            var pose = set != null ? new Pose(set.position, set.rotation)
                : new Pose(new Vector3(_tuning.Road.FacadeX, _tuning.Road.SidewalkHeight, Spot), Quaternion.Euler(0f, -90f, 0f));   // where a set would stand
            _director.Play(_bike.transform, _raincoat.Change.IsWorn, _level.Story, _scene, pose, set, _stage.Cast, _tuning.Road);
            if (ArrivalScenes.For(_run.Outcome) == ArrivalScene.Late) {
                _audio.PhoneRing();   // whoever is waiting calls
            }
        }

        // The line's speaker by name (from the cast of where it is said) and its text; no name for a caption.
        private (string Speaker, string Text) Said(int line) {
            SceneLine said = _scene.Lines[line];
            IReadOnlyList<StoryActor> people = _scene.InCut(line) ? _scene.CutCast : _level.Story.Cast;
            return (said.Speaker >= 0 && said.Speaker < people.Count ? people[said.Speaker].Name : string.Empty, said.Text);
        }

        private void TickArrival(float dt, ref RideCommands commands) {
            if (_arrival.Phase == CutscenePhase.Fade) {
                _arrival.Tick(dt, false);
                if (_arrival.FadeJustEnded) {   // black: move the bike before the spot, then ride in like a win
                    SessionTuning session = _tuning.Session;
                    _bike.Motion.PlaceAt(Spot - session.ApproachDistance, session.ApproachSpeed);
                    _bike.Tick(0f, default);
                    PlayScene();
                }
                return;
            }
            commands = _park.Commands(_bike.Motion, Spot); // the player's keys no longer steer
            _bike.Tick(dt, commands);
            _traffic.Tick(dt, _bike.Motion, _weather.Machine.Level != WeatherLevel.Clear);
            _weather.Tick(dt);
            _arrival.Tick(dt, _park.IsParked(_bike.Motion, Spot));
            if (_scene != null && _arrival.Line >= 0) {
                (string speaker, string text) = Said(_arrival.Line);
                _dialogue.Show(speaker, text);
            }
            else {
                _dialogue.Hide();
            }
            if (_arrival.Done) {
                _flow.Finish();
                _resultTime = 0f;
            }
        }

        internal void BackToMenu() => SceneManager.LoadScene(MenuScene);
    }
}
