using UnityEngine;

namespace ItRained.Player {
    /// <summary>Speed, racing-style steering, lane and crash rules for the player's bike. </summary>
    public sealed class BikeMotion {
        private const float MaxStep = 0.02f; // s per sub-step, so one large dt behaves like many small ones

        private readonly BikeTuning _tuning;
        private float _controlLossLeft;
        private float _immunityLeft;

        public BikeMotion(BikeTuning tuning, float startLanePosition = 0f) {
            _tuning = tuning;
            LanePosition = startLanePosition;
        }

        public float Heading { get; private set; } // degrees, + outward (toward lane 2)
        public float LanePosition { get; private set; } // 0 = curb lane centre ... 2 = outer lane centre
        public int Lane => Mathf.Clamp(Mathf.RoundToInt(LanePosition), 0, BikeTuning.LaneCount - 1);
        public float LateralSpeed { get; private set; } // lanes per second
        public float Speed { get; private set; } // m/s along the heading
        public float Distance { get; private set; }
        public bool IsStopped => Speed < _tuning.StopSpeed;
        public bool HasControl => _controlLossLeft <= 0f;
        public bool IsImmune => _immunityLeft > 0f;
        public bool IsLocked { get; set; }
        public float DistanceToCurb => (LanePosition - _tuning.MinLanePosition) * _tuning.LaneWidth;   // m from the bike's side


        public void Tick(float dt, bool throttle, bool brake, float steer) {
            int steps = Mathf.CeilToInt(dt / MaxStep);
            if (steps <= 0) {
                return;
            }

            float h = dt / steps;
            for (int i =0; i < steps; i++) {
                Step(h, throttle, brake, steer);
            }
        }

        /// <summary>Puts the bike on the curb lane at a distance and speed, heading straight: a loss's ride to the destination.</summary>
        public void PlaceAt(float distance, float speed) {
            Distance = distance;
            Speed = speed;
            LanePosition = 0f;   // the curb lane centre
            Heading = 0f;
            LateralSpeed = 0f;
            _controlLossLeft = 0f;
        }

        public bool Crash() {
            if (IsImmune){
                return false;
            }

            Speed *= _tuning.CrashSpeedFactor;
            _controlLossLeft = _tuning.CrashControlLoss;
            _immunityLeft = _tuning.CrashImmunity;
            return true;
        }


        private void Step(float h, bool throttle, bool brake, float steer) {
            _controlLossLeft = Mathf.Max(0f, _controlLossLeft - h);
            _immunityLeft = Mathf.Max(0f, _immunityLeft - h);

            if (IsLocked) {
                Speed = 0f;
                Heading = 0f;
                LateralSpeed = 0f;
                return;
            }

            UpdateHeading(h, steer);
            MoveSideways(h);
            UpdateSpeed(h, throttle, brake);
            Distance += Speed * Mathf.Cos(Heading * Mathf.Deg2Rad) * h;
        }

        private void UpdateHeading(float h, float steer) {
            if (HasControl && steer != 0f) {
                Heading = Mathf.Clamp(Heading + Mathf.Clamp(steer, -1f, 1f) * _tuning.TurnRate * h,
                -_tuning.MaxHeading, _tuning.MaxHeading);
            }
            else {
                Heading = Mathf.MoveTowards(Heading, 0f, _tuning.ReturnRate * h);
            }

            // Heading + is outward: cap it by the room left to each edge.
            Heading = Mathf.Clamp(Heading,
                -EdgeLimit(LanePosition - _tuning.MinLanePosition),
                EdgeLimit(_tuning.MaxLanePosition - LanePosition));
        }

        // Near an edge the heading toward it shrinks with the room left, so the bike rounds onto the edge instead of snapping straight.
        private float EdgeLimit(float room) => _tuning.EdgeEaseZone > 0f
            ? _tuning.MaxHeading * Mathf.Clamp01(room / _tuning.EdgeEaseZone)
            : _tuning.MaxHeading;

        private void MoveSideways(float h) {
            LateralSpeed = Speed * Mathf.Sin(Heading * Mathf.Deg2Rad) / _tuning.LaneWidth;
            float next = LanePosition + LateralSpeed * h;

            if (next <= _tuning.MinLanePosition) {
                next = _tuning.MinLanePosition;
                Heading = Mathf.Max(Heading, 0f);
            } 
            else if (next >= _tuning.MaxLanePosition) {
                next = _tuning.MaxLanePosition;
                Heading = Mathf.Min(Heading, 0f);
            }

            LanePosition = next;
        }

        private void UpdateSpeed(float h, bool throttle, bool brake) {
            float max =_tuning.LaneMaxSpeed(Lane); // the lane under the bike after it moved

            if (HasControl && brake) {
                Speed = Mathf.Max(0f, Speed -_tuning.Braking * h);
            }
            else if (Speed > max) {
                Speed = Mathf.Max(max, Speed - _tuning.LaneDeceleration * h);
            }
            else if (HasControl && throttle) {
                Speed = Mathf.Min(max, Speed + _tuning.Acceleration * h);
            }
            else {
                Speed = Mathf.Max(0f, Speed - _tuning.Coasting * h);
            }
        }
    }
}