using ItRained.Core;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>
    /// Every clip and every number of the mix, and each bike's engine (EngineProfile); Data/Audio/AudioMix.asset.
    /// Volumes are AudioSource volumes, 0–1.
    /// </summary>
    [CreateAssetMenu(menuName = "It Rained/Audio Mix", fileName = "AudioMix")]
    public sealed class AudioMix : ScriptableObject {
        [Header("Loop clips")]
        [SerializeField] private AudioClip _rainLoop;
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
        [SerializeField, Tooltip("each bike's engine, the Dream's first: a bike without one gets the first")] private BikeEngine[] _engines = { };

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
        public FloatRange ThunderDelay => _thunderDelay;
        public int LettersPerBlip => _lettersPerBlip;

        public float RainVolume(WeatherLevel level) => _rainVolumes[(int)level];

        /// <summary>The engine of the bike with this BikeCatalog id, or the first one (the Dream's) when it has none.</summary>
        public EngineProfile Engine(string bike) {
            foreach (BikeEngine entry in _engines) {
                if (entry.Bike == bike) {
                    return entry.Engine;
                }
            }
            return _engines[0].Engine;
        }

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

        [System.Serializable]
        public struct BikeEngine {
            [Tooltip("BikeCatalog id")] public string Bike;
            public EngineProfile Engine;
        }
    }
}
