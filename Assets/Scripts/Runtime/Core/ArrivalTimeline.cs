using UnityEngine;

namespace ItRained.Core {
    /// <summary>
    /// The arrival scene's clock: the camera eases out; the reaction starts once the bike is parked (or anyway, late
    /// enough to still fit); the scene ends after the reaction, never before the camera is out, never after ArrivalTime.
    /// </summary>
    public sealed class ArrivalTimeline {
        private readonly SessionTuning _tuning;
        private float _time;
        private float _reactionStart = -1f;

        public ArrivalTimeline(SessionTuning tuning) {
            _tuning = tuning;
        }

        public float CameraBlend { get; private set; } // 0 = the rider's eyes, 1 = the third-person shot
        public bool Reacting => _reactionStart >= 0f;
        public bool Done { get; private set; }

        public void Tick(float dt, bool parked) {
            if (Done) {
                return;
            }
            _time += dt;
            float t = Mathf.Clamp01(_time / _tuning.ArrivalCameraTime);
            CameraBlend = t * t * (3f - 2f * t); // smoothstep: no jump at either end
            if (!Reacting && (parked || _time >= _tuning.ArrivalTime - _tuning.ReactionTime)) {
                _reactionStart = _time;
            }
            Done = _time >= _tuning.ArrivalTime 
                || (Reacting && _time - _reactionStart >= _tuning.ReactionTime && _time >= _tuning.ArrivalCameraTime);
        }

        public void Skip() => Done = true;
    }
}