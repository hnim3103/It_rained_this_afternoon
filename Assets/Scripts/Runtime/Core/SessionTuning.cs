using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Session timings (GDD §7).</summary>
    [Serializable]
    public sealed class SessionTuning {
        [SerializeField, Min(0f), Tooltip("s of 3-2-1 before the ride")] private float _countdownTime = 3f;
        [SerializeField, Min(0f), Tooltip("s left when the timer turns red")] private float _timeWarning = 15f;
        [SerializeField, Min(0f), Tooltip("m past the finish line where the bike parks in front of the destination")] private float _parkDistance = 25f;
        [SerializeField, Min(0f), Tooltip("s the arrival scene lasts at most before the result")] private float _arrivalTime = 6f;
        [SerializeField, Range(0f, 1f), Tooltip("share of the wet limit from which the destination reacts to a wet arrival")] private float _wetArrivalShare = 0.5f;
        [SerializeField, Min(0.01f), Tooltip("s for the camera to ease from the rider's eyes to the third-person shot")] private float _arrivalCameraTime = 1.5f;
        [SerializeField, Min(0f), Tooltip("s the person at the destination reacts before the result")] private float _reactionTime = 2.5f;

        public float CountdownTime => _countdownTime;
        public float TimeWarning => _timeWarning;
        public float ParkDistance => _parkDistance;
        public float ArrivalTime => _arrivalTime;
        public float WetArrivalShare => _wetArrivalShare;
        public float ArrivalCameraTime => _arrivalCameraTime;
        public float ReactionTime => _reactionTime;
    }
}