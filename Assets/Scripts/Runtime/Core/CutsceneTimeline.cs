using System.Collections.Generic;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>
    /// The arrival scene's clock (Docs/story_plan.md §7): a fade on losses, the bike riding in until it parks (capped),
    /// Minh getting off, his close-up, then each line for its own time. Skip jumps to the first line, then line by line.
    /// </summary>
    public sealed class CutsceneTimeline {
        private const float Epsilon = 1e-4f;   // s: summed frame times land a hair short of a phase's time

        private readonly SessionTuning _tuning;
        private readonly IReadOnlyList<float> _lineSeconds;
        private readonly bool _walkIn;   // a failure: Minh walks into the office instead of his close-up
        private readonly bool _card;     // a story card follows the last line
        private float _phaseTime;
        private float _rideTime;   // since the ride-in began: drives the camera ease and the fade back in

        public CutsceneTimeline(SessionTuning tuning, bool fade, IReadOnlyList<float> lineSeconds, bool walkIn = false, bool card = false) {
            _tuning = tuning;
            _lineSeconds = lineSeconds;
            _walkIn = walkIn;
            _card = card;
            Phase = fade ? CutscenePhase.Fade : CutscenePhase.RideIn;
        }

        public CutscenePhase Phase { get; private set; }
        public int Line { get; private set; } = -1;          // the line showing, -1 outside the Lines phase
        public bool Done => Phase == CutscenePhase.Done;
        public bool FadeJustEnded { get; private set; }       // this tick: the screen is black, move the bike now

        public float FadeAlpha => Phase == CutscenePhase.Fade || Phase == CutscenePhase.Card ? Mathf.Clamp01(_phaseTime / _tuning.FadeTime)
            : HadFade && Phase != CutscenePhase.Done ? 1f - Mathf.Clamp01(_rideTime / _tuning.FadeTime) : 0f;

        public float CameraBlend {   // 0 = the rider's eyes, 1 = the scene's shot; smoothstep, no jump at either end
            get {
                if (Phase == CutscenePhase.Fade) {
                    return 0f;
                }
                float t = Mathf.Clamp01(_rideTime / _tuning.ArrivalCameraTime);
                return t * t * (3f - 2f * t);
            }
        }

        public float PhaseProgress => Mathf.Clamp01(_phaseTime / Mathf.Max(PhaseLength, Epsilon));   // 0..1 through the phase

        private float PhaseLength => Phase switch {
            CutscenePhase.Fade => _tuning.FadeTime,
            CutscenePhase.RideIn => _tuning.RideInTime,
            CutscenePhase.Dismount => _tuning.DismountTime,
            CutscenePhase.CloseUp => CloseUpLength,
            CutscenePhase.Lines => _lineSeconds[Line],
            CutscenePhase.Card => _tuning.CardTime,
            _ => 1f,
        };

        private float CloseUpLength => _walkIn ? _tuning.WalkInTime : _tuning.CloseUpTime;

        private bool HadFade { get; set; }

        public void Tick(float dt, bool parked) {
            FadeJustEnded = false;
            if (Done) {
                return;
            }
            _phaseTime += dt;
            if (Phase != CutscenePhase.Fade) {
                _rideTime += dt;
            }
            switch (Phase) {
                case CutscenePhase.Fade:
                    if (_phaseTime >= _tuning.FadeTime - Epsilon) {
                        HadFade = true;
                        FadeJustEnded = true;
                        Enter(CutscenePhase.RideIn);
                    }
                    break;
                case CutscenePhase.RideIn:
                    if (parked || _phaseTime >= _tuning.RideInTime - Epsilon) {
                        Enter(CutscenePhase.Dismount);
                    }
                    break;
                case CutscenePhase.Dismount:
                    if (_phaseTime >= _tuning.DismountTime - Epsilon) {
                        Enter(CutscenePhase.CloseUp);
                    }
                    break;
                case CutscenePhase.CloseUp:
                    if (_phaseTime >= CloseUpLength - Epsilon) {
                        NextLine();
                    }
                    break;
                case CutscenePhase.Lines:
                    if (_phaseTime >= _lineSeconds[Line] - Epsilon) {
                        NextLine();
                    }
                    break;
                case CutscenePhase.Card:
                    if (_phaseTime >= _tuning.CardTime - Epsilon) {
                        Enter(CutscenePhase.Done);
                    }
                    break;
            }
        }

        public void Skip() {
            if (Phase == CutscenePhase.Fade || Done) {
                return;   // the bike is still being moved
            }
            if (Phase == CutscenePhase.Card) {
                Enter(CutscenePhase.Done);
                return;
            }
            NextLine();
        }

        private void NextLine() {
            int next = Phase == CutscenePhase.Lines ? Line + 1 : 0;
            if (next < _lineSeconds.Count) {
                Enter(CutscenePhase.Lines);
                Line = next;
            }
            else {
                Enter(_card ? CutscenePhase.Card : CutscenePhase.Done);
            }
        }

        private void Enter(CutscenePhase phase) {
            Phase = phase;
            _phaseTime = 0f;
            Line = -1;
        }
    }
}
