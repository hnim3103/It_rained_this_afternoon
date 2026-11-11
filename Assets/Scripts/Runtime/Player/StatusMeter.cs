using ItRained.Weather;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Wetness and embarrassment over time: they only rise, stop at 100, and lose the level at their limits.</summary>
    public sealed class StatusMeter {
        private readonly StatusTuning _tuning;

        public StatusMeter(StatusTuning tuning, float wetLimit, float embarrassmentLimit) {
            _tuning = tuning;
            WetLimit = wetLimit;
            EmbarrassmentLimit = embarrassmentLimit;
        }

        public float Wetness { get; private set; }
        public float Embarrassment { get; private set; }
        public float WetLimit { get; }
        public float EmbarrassmentLimit { get; }
        public float WetShare => Mathf.Clamp01(Wetness / WetLimit);                       // 0..1, what the HUD's bar shows
        public float EmbarrassmentShare => Mathf.Clamp01(Embarrassment / EmbarrassmentLimit);
        public bool IsSoaked => Wetness >= WetLimit;
        public bool IsEmbarrassed => Embarrassment >= EmbarrassmentLimit;

        /// <param name="coatCover">RaincoatChange.Cover: 1 while worn (embarrassing in light rain), part-way while putting it on</param>
        public void Tick(float dt, WeatherLevel weather, float speed, float coatCover) {
            Wetness = Mathf.Min(StatusTuning.MaxValue, Wetness + _tuning.WetPerSecond(weather, speed, coatCover) * dt);
            Embarrassment = Mathf.Min(StatusTuning.MaxValue,
                Embarrassment + _tuning.EmbarrassmentPerSecond(weather, coatCover >= 1f) * dt);
        }
    }
}