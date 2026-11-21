using System;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>How many people shelter under the awnings in each weather (GDD §8); part of GameTuning.</summary>
    [Serializable]
    public sealed class StreetLifeTuning {
        [Header("Share of a segment's shelter spots taken")]
        [SerializeField, Range(0f, 1f)] private float _drizzleShare = 0.1f;
        [SerializeField, Range(0f, 1f)] private float _rainShare = 0.25f;
        [SerializeField, Range(0f, 1f)] private float _downpourShare = 0.4f;

        [Header("Figures")]
        [SerializeField, Range(0, 30), Tooltip("made up front: the most standing along the shown street at once (Phase 3 plan: ≤ 30)")] private int _maxFigures = 30;
        [SerializeField, Range(0f, 90f), Tooltip("° a figure turns away from facing the road, either way")] private float _yawJitter = 25f;

        public int MaxFigures => _maxFigures;
        public float YawJitter => _yawJitter;

        public float Share(WeatherLevel level) => level switch {
            WeatherLevel.Drizzle => _drizzleShare,
            WeatherLevel.Rain => _rainShare,
            WeatherLevel.Downpour => _downpourShare,
            _ => 0f,   // a clear sky sends everyone on their way
        };
    }
}
