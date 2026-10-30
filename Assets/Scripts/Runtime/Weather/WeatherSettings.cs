using System;
using ItRained.Core;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>One level's weather numbers (GDD §5.2).</summary>
    [Serializable]
    public sealed class WeatherSettings {
        [SerializeField, Tooltip("s between rains")] private FloatRange _clearTime = new FloatRange(15f, 25f);
        [SerializeField, Tooltip("s per rain spell")] private FloatRange _rainTime = new FloatRange(15f, 25f);
        [SerializeField, Range(2f, 5f), Tooltip("s of darkening before rain")] private float _warningTime = 4f;
        [SerializeField, Range(0f, 1f)] private float _falseAlarmChance = 0.1f;
        [SerializeField, Range(0f, 1f)] private float _intensityChangeChance = 0.15f;
        [SerializeField, Min(0f)] private float _drizzleWeight = 1f;
        [SerializeField, Min(0f)] private float _rainWeight = 1f;
        [SerializeField, Min(0f)] private float _downpourWeight = 1f;
        [SerializeField, Min(0f), Tooltip("s the clouds take to clear after rain stops")] private float _cloudLingerTime = 6f;
        [SerializeField] private bool _fixedSeed;
        [SerializeField] private int _seed;

        public WeatherSettings() {
        }

        public WeatherSettings(FloatRange clearTime, FloatRange rainTime, float warningTime, float falseAlarmChance,
            float intensityChangeChance, float drizzleWeight, float rainWeight, float downpourWeight,
            float cloudLingerTime, bool fixedSeed, int seed) {
            _clearTime = clearTime;
            _rainTime = rainTime;
            _warningTime = warningTime;
            _falseAlarmChance = falseAlarmChance;
            _intensityChangeChance = intensityChangeChance;
            _drizzleWeight = drizzleWeight;
            _rainWeight = rainWeight;
            _downpourWeight = downpourWeight;
            _cloudLingerTime = cloudLingerTime;
            _fixedSeed = fixedSeed;
            _seed = seed;
        }

        public FloatRange ClearTime => _clearTime;
        public FloatRange RainTime => _rainTime;
        public float WarningTime => _warningTime;
        public float FalseAlarmChance => _falseAlarmChance;
        public float IntensityChangeChance => _intensityChangeChance;
        public float CloudLingerTime => _cloudLingerTime;
        public bool FixedSeed => _fixedSeed;
        public int Seed => _seed;

        public float RainWeight(WeatherLevel level) {
            switch (level) {
                case WeatherLevel.Drizzle: return _drizzleWeight;
                case WeatherLevel.Rain: return _rainWeight;
                case WeatherLevel.Downpour: return _downpourWeight;
                default: return 0f;
            }
        }
    }
}
