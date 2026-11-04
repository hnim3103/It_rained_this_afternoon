using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Session timings (GDD §7).</summary>
    [Serializable]
    public sealed class SessionTuning {
        [SerializeField, Min(0f), Tooltip("s of 3-2-1 before the ride")] private float _countdownTime = 3f;
        [SerializeField, Min(0f), Tooltip("s left when the timer turns red")] private float _timeWarning = 15f;
    
        public float CountdownTime => _countdownTime;
        public float TimeWarning => _timeWarning;
    }
}