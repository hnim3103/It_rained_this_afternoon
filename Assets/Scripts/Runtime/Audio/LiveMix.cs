using System;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>
    /// One attempt's mix: the loops' levels fading toward AudioMix's targets, the revs of the bike's engine (through its
    /// gears, or held by its CVT), and a one-shot for every game event.
    /// </summary>
    public sealed class LiveMix {
        private readonly AudioMix _mix;
        private readonly EngineProfile _engine;
        private readonly System.Random _random;
        private MixLevels _levels;
        private bool _isThunderDue;
        private float _thunderIn;   // s
        private bool _isNextThunderB;
        private int _blips;
        private int _gear;          // 0 = 1st
        private float _shiftLeft;   // s of the gear change still to go

        public LiveMix(AudioMix mix, EngineProfile engine, int seed) {
            _mix = mix;
            _engine = engine;
            _random = new System.Random(seed);
            _levels.EngineRpm = engine.IdleRpm;
        }

        public event Action<Cue> Played;

        public MixLevels Levels => _levels;
        public int Gear => _gear;

        public void Tick(float dt, MixState state) {
            MixLevels target = _mix.Evaluate(state);
            float step = _mix.FadeSpeed * dt;
            _levels.Rain = Mathf.MoveTowards(_levels.Rain, target.Rain, step);
            _levels.Music = Mathf.MoveTowards(_levels.Music, target.Music, step);
            _levels.Traffic = Mathf.MoveTowards(_levels.Traffic, target.Traffic, step);
            _levels.Engine = Mathf.MoveTowards(_levels.Engine, target.Engine, step);
            _levels.Rustle = target.Rustle;   // not faded: the rustle stops with the hands
            TickEngine(dt, state);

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

        // The revs follow the speed within a gear and fall at each change up, where the engine dips and the pedal clunks;
        // a CVT has one gear and never changes.
        private void TickEngine(float dt, MixState state) {
            float speed = Mathf.Clamp01(state.Speed);
            int gear = _engine.Gear(_gear, speed);
            if (gear == _gear) {
                _shiftLeft = Mathf.Max(0f, _shiftLeft - dt);
            } else {
                _gear = gear;
                _shiftLeft = _engine.ShiftTime;
                if (state.EngineOn) {
                    Play(Cue.GearShift);
                }
            }
            float rpm = Mathf.MoveTowards(_levels.EngineRpm, _engine.Rpm(gear, speed, state.Throttle), _engine.RevSpeed * dt);
            float volume = _levels.Engine * _engine.Volume * _engine.ShiftGain(_shiftLeft);
            float run = _engine.RunShare(rpm);
            _levels.EngineRpm = rpm;
            _levels.EngineIdle = volume * Mathf.Sqrt(1f - run);   // equal power: the two loops are different sounds
            _levels.EngineRun = volume * Mathf.Sqrt(run);
            _levels.EngineIdlePitch = rpm / _engine.IdleLoopRpm;
            _levels.EngineRunPitch = rpm / _engine.RunLoopRpm;
        }

        private void Thunder() {
            _isThunderDue = false;
            Play(_isNextThunderB ? Cue.ThunderB : Cue.ThunderA);
            _isNextThunderB = !_isNextThunderB;
        }
    }
}
