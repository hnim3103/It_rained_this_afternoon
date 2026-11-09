using UnityEngine;

namespace ItRained.Weather {
    /// <summary>How wet the road is, 0 dry to 1 soaked: rain wets it over wetTime, it dries over dryTime once the rain stops.</summary>
    public sealed class RoadWetness {
        private readonly float _wetTime;
        private readonly float _dryTime;

        public RoadWetness(float wetTime, float dryTime) {
            _wetTime = Mathf.Max(0.0001f, wetTime);
            _dryTime = Mathf.Max(0.0001f, dryTime);
        }

        public float Value { get; private set; }

        public void Tick(float dt, bool raining) =>
            Value = Mathf.Clamp01(Value + (raining ? dt / _wetTime : -dt / _dryTime));

        public void Reset() => Value = 0f;
    }
}
