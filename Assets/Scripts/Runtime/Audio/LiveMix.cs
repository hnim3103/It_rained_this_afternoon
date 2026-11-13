using System;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>One attempt's mix: the loops' levels fading toward AudioMix's targets, and a one-shot for every game event.</summary>
    public sealed class LiveMix {
        private readonly AudioMix _mix;
        private readonly System.Random _random;
        private MixLevels _levels;
        private bool _isThunderDue;
        private float _thunderIn;   // s
        private bool _isNextThunderB;
        private int _blips;

        public LiveMix(AudioMix mix, int seed) {
            _mix = mix;
            _random = new System.Random(seed);
        }

        public event Action<Cue> Played;

        public MixLevels Levels => _levels;

        public void Tick(float dt, MixState state) {
            MixLevels target = _mix.Evaluate(state);
            float step = _mix.FadeSpeed * dt;
            _levels.Rain = Mathf.MoveTowards(_levels.Rain, target.Rain, step);
            _levels.Music = Mathf.MoveTowards(_levels.Music, target.Music, step);
            _levels.Traffic = Mathf.MoveTowards(_levels.Traffic, target.Traffic, step);
            _levels.Engine = Mathf.MoveTowards(_levels.Engine, target.Engine, step);
            _levels.EnginePitch = target.EnginePitch;   // the speed is already smooth
            _levels.Rustle = target.Rustle;             // not faded: the rustle stops with the hands

            if (_isThunderDue && !state.Paused) {
                _thunderIn -= dt;
                if (_thunderIn <= 0f) {
                    Thunder();
                }
            }
        }

        /// <summary>The thunder follows the flash by AudioMix.ThunderDelay.</summary>
        public void Lightning() {
            if (_isThunderDue) {
                Thunder();   // a second flash never swallows the first one's thunder
            }
            _isThunderDue = true;
            _thunderIn = _mix.ThunderDelay.Roll(_random);
        }

        public void Crash() => Play(Cue.Crash);

        public void Horn(VehicleKind kind) => Play(kind == VehicleKind.Motorbike ? Cue.HornHigh : Cue.HornLow);

        /// <summary>The letters showing of the dialogue line (0 without a line): a blip every AudioMix.LettersPerBlip.</summary>
        public void Typing(int letters) {
            int blips = letters / _mix.LettersPerBlip;
            if (blips > _blips) {
                Play(Cue.TypeBlip);
            }
            _blips = blips;   // back to 0 with a new line
        }

        public void Play(Cue cue) => Played?.Invoke(cue);

        private void Thunder() {
            _isThunderDue = false;
            Play(_isNextThunderB ? Cue.ThunderB : Cue.ThunderA);
            _isNextThunderB = !_isNextThunderB;
        }
    }
}
