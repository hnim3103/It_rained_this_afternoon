using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Star thresholds (GDD §5.6).</summary>
    [Serializable]
    public sealed class StarTuning {
        [SerializeField, Range(0f, 1f), Tooltip("second star: at least this share of the time left")] private float _timeShare = 0.2f;
        [SerializeField, Range(0f, 1f), Tooltip("third star: both stats below this share of their limits")] private float _statShare = 0.5f;

        public float TimeShare => _timeShare;
        public float StatShare => _statShare;
    }
}
