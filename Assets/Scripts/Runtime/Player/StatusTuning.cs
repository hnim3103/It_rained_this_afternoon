using System;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Wetness and embarrassment rates (GDD §3).</summary>
    [Serializable]
    public sealed class StatusTuning {
        public const float MaxValue = 100f;   // both stats run 0–100 (GDD §3), a scale, not a tunable

        [SerializeField, Tooltip("per second at a standstill: clear, drizzle, rain, downpour")]
        private float[] _wetRates = { 0f, 1.5f, 4f, 9f };
        [SerializeField, Tooltip("per second under the raincoat: clear, drizzle, rain, downpour")]
        private float[] _coatEmbarrassmentRates = { 3f, 0.4f, 0f, 0f };
        [SerializeField, Range(0f, 1f), Tooltip("share of the rain the raincoat blocks")] private float _coatBlock = 0.92f;
        [SerializeField, Min(0f), Tooltip("extra wetness per m/s of speed")] private float _speedFactor = 0.04f;

        public float CoatBlock => _coatBlock;
        public float SpeedFactor => _speedFactor;

        public float WetPerSecond(WeatherLevel weather, float speed, bool coatOn) {
            float rate = _wetRates[(int)weather] * (1f + _speedFactor * speed);
            return coatOn ? rate * (1f - _coatBlock) : rate;
        }

        public float EmbarrassmentPerSecond(WeatherLevel weather, bool coatOn) {
            return coatOn ? _coatEmbarrassmentRates[(int)weather] : 0f;
        }
    }
}
