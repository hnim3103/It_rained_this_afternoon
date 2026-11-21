using System.Collections.Generic;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>
    /// Plays the mix on AudioSources of its own: the loops run for the whole scene with their volume set every frame
    /// (the Web player has no audio effects), and every one-shot LiveMix asks for plays over the others.
    /// </summary>
    public sealed class AudioDirector : MonoBehaviour {
        [SerializeField] private AudioMix _mix;

        private readonly List<AudioSource> _loops = new List<AudioSource>();
        private AudioSource _rain;
        private AudioSource _engine;       // the running loop
        private AudioSource _engineIdle;
        private AudioSource _traffic;
        private AudioSource _rustle;
        private AudioSource _music;   // null until AudioMix has a music clip
        private AudioSource _shots;
        private LiveMix _live;

        internal IReadOnlyList<AudioSource> Loops => _loops;   // tests
        internal AudioSource Engine => _engine;
        internal AudioSource EngineIdle => _engineIdle;
        internal LiveMix Live => _live;

        private void Awake() {
            _rain = Loop(_mix.RainLoop);
            EngineProfile dream = _mix.Engine(null);   // until Begin names the bike
            _engine = Loop(dream.RunLoop);
            _engineIdle = Loop(dream.IdleLoop);
            _traffic = Loop(_mix.TrafficLoop);
            _rustle = Loop(_mix.RustleLoop);
            _music = Loop(_mix.MusicLoop);
            _shots = gameObject.AddComponent<AudioSource>();
            _shots.playOnAwake = false;
        }

        /// <summary>A new attempt on the bike with this BikeCatalog id: the mix starts over; the loops keep running.</summary>
        public void Begin(int seed, string bike) {
            _shots.Stop();   // a thunder or a phone still sounding from the last attempt
            EngineProfile engine = _mix.Engine(bike);
            Use(_engine, engine.RunLoop);
            Use(_engineIdle, engine.IdleLoop);
            _live = new LiveMix(_mix, engine, seed);
            _live.Played += Play;
        }

        public void Tick(float unscaledDt, MixState state) {
            _live.Tick(unscaledDt, state);
            MixLevels levels = _live.Levels;
            Apply(_rain, levels.Rain);
            Apply(_engine, levels.EngineRun, levels.EngineRunPitch);
            Apply(_engineIdle, levels.EngineIdle, levels.EngineIdlePitch);
            Apply(_traffic, levels.Traffic);
            Apply(_rustle, levels.Rustle);
            Apply(_music, levels.Music);
        }

        public void Lightning() => _live.Lightning();

        public void Crash() => _live.Crash();

        public void Horn(VehicleKind kind) => _live.Horn(kind);

        public void PhoneRing() => _live.Play(Cue.PhoneRing);

        public void Typing(int letters) => _live.Typing(letters);

        private AudioSource Loop(AudioClip clip) {
            if (clip == null) {
                return null;
            }
            AudioSource source = gameObject.AddComponent<AudioSource>();
            source.clip = clip;
            source.loop = true;
            source.playOnAwake = false;
            source.volume = 0f;
            _loops.Add(source);
            return source;
        }

        // Another bike's loop: only when it is another one, since changing the clip stops the source (Apply starts it again).
        private static void Use(AudioSource loop, AudioClip clip) {
            if (loop != null && clip != null && loop.clip != clip) {
                loop.Stop();
                loop.clip = clip;
            }
        }

        // A loop is never stopped or paused, only turned down; whatever else stops it (the object switched off and on,
        // a lost audio device), it starts again here.
        private static void Apply(AudioSource loop, float volume, float pitch = 1f) {
            if (loop == null) {
                return;
            }
            loop.volume = volume;
            loop.pitch = pitch;
            if (!loop.isPlaying) {
                loop.Play();
            }
        }

        private void Play(Cue cue) {
            AudioClip clip = _mix.Clip(cue);
            if (clip != null) {
                _shots.PlayOneShot(clip, _mix.Volume(cue));   // PlayOneShot mixes: a second crash never cuts the first
            }
        }
    }
}
