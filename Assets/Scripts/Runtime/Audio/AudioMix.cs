using ItRained.Core;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>Every clip and every number of the mix; Data/Audio/AudioMix.asset. Volumes are AudioSource volumes, 0–1.</summary>
    [CreateAssetMenu(menuName = "It Rained/Audio Mix", fileName = "AudioMix")]
    public sealed class AudioMix : ScriptableObject {
        [Header("Loop clips")]
        [SerializeField] private AudioClip _rainLoop;
        [SerializeField, Tooltip("revving, recorded at Run Loop Rpm")] private AudioClip _engineLoop;
        [SerializeField, Tooltip("ticking over, recorded at Idle Loop Rpm")] private AudioClip _engineIdleLoop;
        [SerializeField] private AudioClip _trafficLoop;
        [SerializeField] private AudioClip _rustleLoop;
        [SerializeField, Tooltip("empty: no music yet")] private AudioClip _musicLoop;

        [Header("One-shot clips")]
        [SerializeField] private AudioClip _thunderA;
        [SerializeField] private AudioClip _thunderB;
        [SerializeField, Tooltip("motorbikes")] private AudioClip _hornHigh;
        [SerializeField, Tooltip("cars and buses")] private AudioClip _hornLow;
        [SerializeField] private AudioClip _crash;
        [SerializeField, Tooltip("the clunk of the gear pedal")] private AudioClip _gearShift;
        [SerializeField] private AudioClip _phoneRing;
        [SerializeField] private AudioClip _typeBlip;
        [SerializeField] private AudioClip _uiClick;

        [Header("Rain and music")]
        [SerializeField, Tooltip("Clear, Drizzle, Rain, Downpour")] private float[] _rainVolumes = { 0f, 0.3f, 0.6f, 1f };
        [SerializeField, Range(0f, 1f)] private float _music = 0.7f;
        [SerializeField, Range(0f, 1f)] private float _musicInRain = 0.4f;
        [SerializeField, Range(0f, 1f)] private float _musicInDownpour = 0.25f;
        [SerializeField, Range(0f, 1f)] private float _musicPaused = 0.35f;

        [Header("Traffic bed")]
        [SerializeField, Range(0f, 1f)] private float _trafficBase = 0.2f;
        [SerializeField, Min(0f), Tooltip("per vehicle a second of the level's density")] private float _trafficPerDensity = 0.25f;

        [Header("Engine")]
        [SerializeField, Range(0f, 1f), Tooltip("stopped")] private float _engineIdleVolume = 0.25f;
        [SerializeField, Range(0f, 1f), Tooltip("at top speed")] private float _engineMaxVolume = 0.55f;
        [SerializeField, Range(0f, 1f), Tooltip("added while the throttle is held")] private float _throttleBoost = 0.1f;

        [Header("Engine revs: a 4-speed semi-automatic single (Honda Dream, Wave)")]
        [SerializeField, Tooltip("of the bike's top speed, where each gear reaches the shift rpm and the next one goes in; of 16 m/s: 5.6, 9.4, 13, 16")]
        private float[] _gearTopSpeeds = { 0.35f, 0.59f, 0.81f, 1f };
        [SerializeField, Range(0.1f, 1f), Tooltip("× the top speed of the gear below: slower than this, that gear goes back in")] private float _downshift = 0.8f;
        [SerializeField, Min(1f), Tooltip("rpm, stopped")] private float _idleRpm = 1400f;
        [SerializeField, Min(1f), Tooltip("rpm at a gear's top speed")] private float _shiftRpm = 5500f;
        [SerializeField, Min(0f), Tooltip("rpm the throttle holds from a stop, while the centrifugal clutch slips")] private float _clutchRpm = 2600f;
        [SerializeField, Min(1f), Tooltip("rpm per second the revs rise and fall at most")] private float _revSpeed = 9000f;
        [SerializeField, Min(1f), Tooltip("rpm the idle loop was recorded at")] private float _idleLoopRpm = 1400f;
        [SerializeField, Min(1f), Tooltip("rpm the running loop was recorded at")] private float _runLoopRpm = 4000f;
        [SerializeField, Tooltip("rpm: only the idle loop below, only the running loop above")] private FloatRange _crossfadeRpm = new FloatRange(1800f, 2800f);
        [SerializeField, Min(0.01f), Tooltip("s the engine takes to come back after a gear change")] private float _shiftTime = 0.25f;
        [SerializeField, Range(0f, 1f), Tooltip("× engine volume at the gear change")] private float _shiftDip = 0.35f;

        [Header("Raincoat, pause, fades")]
        [SerializeField, Range(0f, 1f)] private float _rustleVolume = 0.6f;
        [SerializeField, Range(0f, 1f), Tooltip("× rain, traffic, engine and rustle while paused")] private float _pausedWorld = 0.3f;
        [SerializeField, Min(0.01f), Tooltip("volume per second")] private float _fadeSpeed = 1f;

        [Header("One-shots")]
        [SerializeField, Range(0f, 1f)] private float _thunderVolume = 0.9f;
        [SerializeField, Tooltip("s after the lightning")] private FloatRange _thunderDelay = new FloatRange(0.5f, 2f);
        [SerializeField, Range(0f, 1f)] private float _hornVolume = 0.6f;
        [SerializeField, Range(0f, 1f)] private float _crashVolume = 0.9f;
        [SerializeField, Range(0f, 1f)] private float _gearShiftVolume = 0.35f;
        [SerializeField, Range(0f, 1f)] private float _phoneVolume = 0.7f;
        [SerializeField, Range(0f, 1f)] private float _typeBlipVolume = 0.4f;
        [SerializeField, Min(1), Tooltip("dialogue letters typed per blip")] private int _lettersPerBlip = 3;
        [SerializeField, Range(0f, 1f)] private float _uiClickVolume = 0.6f;

        public AudioClip RainLoop => _rainLoop;
        public AudioClip EngineLoop => _engineLoop;
        public AudioClip EngineIdleLoop => _engineIdleLoop;
        public AudioClip TrafficLoop => _trafficLoop;
        public AudioClip RustleLoop => _rustleLoop;
        public AudioClip MusicLoop => _musicLoop;
        public float Music => _music;
        public float MusicInRain => _musicInRain;
        public float MusicInDownpour => _musicInDownpour;
        public float MusicPaused => _musicPaused;
        public float TrafficBase => _trafficBase;
        public float TrafficPerDensity => _trafficPerDensity;
        public float RustleVolume => _rustleVolume;
        public float FadeSpeed => _fadeSpeed;
        public float IdleRpm => _idleRpm;
        public float RevSpeed => _revSpeed;
        public float IdleLoopRpm => _idleLoopRpm;
        public float RunLoopRpm => _runLoopRpm;
        public float ShiftTime => _shiftTime;
        public FloatRange ThunderDelay => _thunderDelay;
        public int LettersPerBlip => _lettersPerBlip;

        public float RainVolume(WeatherLevel level) => _rainVolumes[(int)level];

        /// <summary>The gear (0 = 1st) for the speed (0–1 of the bike's top speed), coming from the gear it is in.</summary>
        public int Gear(int gear, float speed) {
            gear = Mathf.Min(gear, _gearTopSpeeds.Length - 1);   // a gear taken out in the Inspector while riding
            while (gear < _gearTopSpeeds.Length - 1 && speed > _gearTopSpeeds[gear]) {
                gear++;
            }
            while (gear > 0 && speed < _gearTopSpeeds[gear - 1] * _downshift) {
                gear--;
            }
            return gear;
        }

        /// <summary>The revs the engine turns at in that gear: with the wheel, never under idle.</summary>
        public float Rpm(int gear, float speed, bool throttle) =>
            Mathf.Max(Mathf.Max(_idleRpm, throttle ? _clutchRpm : 0f), _shiftRpm * speed / _gearTopSpeeds[gear]);

        /// <summary>The running loop's share of the engine's power at these revs, 0–1; the idle loop has the rest.</summary>
        public float RunShare(float rpm) => Mathf.InverseLerp(_crossfadeRpm.Min, _crossfadeRpm.Max, rpm);

        /// <summary>× engine volume, shiftLeft seconds before a gear change is over.</summary>
        public float ShiftGain(float shiftLeft) => Mathf.Lerp(1f, _shiftDip, shiftLeft / _shiftTime);

        /// <summary>The volumes the loops fade toward.</summary>
        public MixLevels Evaluate(MixState state) {
            float world = state.Paused ? _pausedWorld : 1f;
            float speed = Mathf.Clamp01(state.Speed);
            float engine = Mathf.Lerp(_engineIdleVolume, _engineMaxVolume, speed) + (state.Throttle ? _throttleBoost : 0f);
            return new MixLevels {
                Rain = RainVolume(state.Weather) * world,
                Music = state.Paused ? _musicPaused
                    : state.Weather == WeatherLevel.Downpour ? _musicInDownpour
                    : state.Weather == WeatherLevel.Rain ? _musicInRain : _music,
                Traffic = Mathf.Clamp01(_trafficBase + _trafficPerDensity * state.TrafficDensity) * world,
                Engine = state.EngineOn ? Mathf.Clamp01(engine) * world : 0f,
                Rustle = state.ChangingCoat ? _rustleVolume * world : 0f,
            };
        }

        public AudioClip Clip(Cue cue) {
            switch (cue) {
                case Cue.ThunderA: return _thunderA;
                case Cue.ThunderB: return _thunderB;
                case Cue.HornHigh: return _hornHigh;
                case Cue.HornLow: return _hornLow;
                case Cue.Crash: return _crash;
                case Cue.GearShift: return _gearShift;
                case Cue.PhoneRing: return _phoneRing;
                case Cue.TypeBlip: return _typeBlip;
                default: return _uiClick;
            }
        }

        public float Volume(Cue cue) {
            switch (cue) {
                case Cue.ThunderA:
                case Cue.ThunderB: return _thunderVolume;
                case Cue.HornHigh:
                case Cue.HornLow: return _hornVolume;
                case Cue.Crash: return _crashVolume;
                case Cue.GearShift: return _gearShiftVolume;
                case Cue.PhoneRing: return _phoneVolume;
                case Cue.TypeBlip: return _typeBlipVolume;
                default: return _uiClickVolume;
            }
        }
    }
}
