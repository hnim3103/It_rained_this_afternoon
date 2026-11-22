using System;
using ItRained.Cameras;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>The speedometer needle, the throttle grip and the handlebar; plain C#, eased so they move like the real parts.</summary>
    public sealed class CockpitGauges {
        private const float KmhPerMs = 3.6f;

        private readonly CameraTuning _tuning;
        private readonly float _sweep;

        /// <param name="sweep">degrees from 0 to the end of the dial's scale</param>
        public CockpitGauges(CameraTuning tuning, float sweep) {
            _tuning = tuning;
            _sweep = sweep;
            Reset();
        }

        /// <summary>Degrees clockwise from straight up as the rider sees the dial; 0 km/h is half the sweep to the left.</summary>
        public float NeedleAngle { get; private set; }
        /// <summary>Degrees the right grip is twisted back, 0 to ThrottleTwist.</summary>
        public float ThrottleAngle { get; private set; }
        /// <summary>Degrees the handlebar is turned to the right (negative: left), up to HandlebarTurn.</summary>
        public float BarAngle { get; private set; }

        public void Reset() {
            NeedleAngle = -_sweep / 2f;
            ThrottleAngle = 0f;
            BarAngle = 0f;
        }

        /// <param name="steer">-1 (full left) to 1 (full right): the heading as a share of its maximum</param>
        public void Tick(float dt, float speed, bool throttle, float steer = 0f) {
            float share = Mathf.Clamp01(speed * KmhPerMs / _tuning.SpeedoMaxKmh);
            float needle = -_sweep / 2f + share * _sweep;
            NeedleAngle = Ease(NeedleAngle, needle, dt, _tuning.NeedleLag);
            ThrottleAngle = Ease(ThrottleAngle, throttle ? _tuning.ThrottleTwist : 0f, dt, _tuning.ThrottleTwistTime);
            BarAngle = Ease(BarAngle, Mathf.Clamp(steer, -1f, 1f) * _tuning.HandlebarTurn, dt, _tuning.Smoothing);
        }

        // Exponential ease: frame-rate independent, never overshoots, lands on the target after a long frame.
        private static float Ease(float value, float target, float dt, float time) =>
            Mathf.Lerp(value, target, 1f - Mathf.Exp(-dt / time));
    }
}