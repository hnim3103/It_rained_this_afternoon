using UnityEngine;

namespace ItRained.Weather {
    /// <summary>
    /// Spray from a vehicle's wheels: none until the road is wetter than minWetness, then perSpeed drops a second per
    /// m/s, reaching full at a soaked road; none beyond `range` m from the player, either way.
    /// </summary>
    public sealed class Splashes {
        private readonly float _minWetness;
        private readonly float _perSpeed;
        private readonly float _range;

        public Splashes(float minWetness, float perSpeed, float range) {
            _minWetness = minWetness;
            _perSpeed = perSpeed;
            _range = range;
        }

        /// <param name="distance">m from the player, + ahead</param>
        public float PerSecond(float wetness, float speed, float distance) {
            if (Mathf.Abs(distance) > _range) {
                return 0f;
            }
            float wet = Mathf.InverseLerp(_minWetness, 1f, wetness);
            return wet * _perSpeed * Mathf.Max(0f, speed);
        }
    }
}
