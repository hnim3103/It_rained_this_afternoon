using System;
using ItRained.Cameras;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>The speedometer needle and the throttle grip; plain C#, eased so they move like the real parts.</summary>
    public sealed class CockpitGauges {
        private const float KmhPerMs = 3.6f;

        private readonly CameraTuning _tuning;

        public CockpitGauges(CameraTuning tuning) {
            _tuning = tuning;
            Reset();
        }

        /// <summary>Degrees clockwise from straight up as the rider sees the dial; 0 km/h is half the sweep to the left.</summary>
        public float NeedleAngle { get; private set; }
        /// <summary>Degrees the right grip is twisted back, 0 to ThrottleTwist.</summary>
        public float ThrottleAngle { get; private set; }

        public void Reset() {
            NeedleAngle = -_tuning.SpeedoSweep / 2f;
            ThrottleAngle = 0f;
        }

        public void Tick(float dt, float speed, bool throttle) {
            float share = Mathf.Clamp01(speed * KmhPerMs / _tuning.SpeedoMaxKmh);
            float needle = -_tuning.SpeedoSweep / 2f + share * _tuning.SpeedoSweep;
            NeedleAngle = Ease(NeedleAngle, needle, dt, _tuning.NeedleLag);
            ThrottleAngle = Ease(ThrottleAngle, throttle ? _tuning.ThrottleTwist : 0f, dt, _tuning.ThrottleTwistTime);
        }

        // Exponential ease: frame-rate independent, never overshoots, lands on the target after a long frame.
        private static float Ease(float value, float target, float dt, float time) =>
            Mathf.Lerp(value, target, 1f - Mathf.Exp(-dt / time));
    }
}