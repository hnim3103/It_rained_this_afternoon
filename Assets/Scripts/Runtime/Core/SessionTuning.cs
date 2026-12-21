using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Session timings (GDD §7).</summary>
    [Serializable]
    public sealed class SessionTuning {
        [SerializeField, Min(0f), Tooltip("s of 3-2-1 before the ride")] private float _countdownTime = 3f;
        [SerializeField, Min(0f), Tooltip("s left when the timer turns red")] private float _timeWarning = 15f;
        [SerializeField, Min(0.1f), Tooltip("Hz the HUD's storm icon blinks at during a weather warning")] private float _warningBlink = 2f;
        [SerializeField, Min(0f), Tooltip("m past the finish line where the bike parks in front of the destination")] private float _parkDistance = 25f;
        [SerializeField, Min(0.01f), Tooltip("s for the camera to ease from the rider's eyes to the scene's shot")] private float _arrivalCameraTime = 1.5f;
        [SerializeField, Min(0f), Tooltip("s a line shows when its scene gives no time of its own")] private float _reactionTime = 2.5f;
        [SerializeField, Min(0.01f), Tooltip("s of fading to black when a loss sends the bike to the destination, and back")] private float _fadeTime = 0.6f;
        [SerializeField, Min(0f), Tooltip("s the bike may take to ride in and park before the scene goes on anyway")] private float _rideInTime = 8f;
        [SerializeField, Min(0f), Tooltip("s for Minh to get off the bike")] private float _dismountTime = 1.2f;
        [SerializeField, Min(0f), Tooltip("s of the close-up on Minh before the lines")] private float _closeUpTime = 1.5f;
        [SerializeField, Min(0f), Tooltip("s for Minh to walk from his bike into the office, on a failure, instead of the close-up")] private float _walkInTime = 2.5f;
        [SerializeField, Min(0f), Tooltip("s a story card stays on screen, its fade to black included")] private float _cardTime = 4.5f;
        [SerializeField, Min(0f), Tooltip("m before the parking spot where a loss puts the bike back on the road")] private float _approachDistance = 30f;
        [SerializeField, Min(0f), Tooltip("m/s the bike rides in at after a loss's fade")] private float _approachSpeed = 8f;
        [SerializeField, Min(0f), Tooltip("s the Fun Race's result shows before it goes back to the start card for the next child")]
        private float _funRaceRestartTime = 8f;

        public float CountdownTime => _countdownTime;
        public float TimeWarning => _timeWarning;
        public float WarningBlink => _warningBlink;
        public float ParkDistance => _parkDistance;
        public float ArrivalCameraTime => _arrivalCameraTime;
        public float LineTime => _reactionTime;
        public float FadeTime => _fadeTime;
        public float RideInTime => _rideInTime;
        public float DismountTime => _dismountTime;
        public float CloseUpTime => _closeUpTime;
        public float WalkInTime => _walkInTime;
        public float CardTime => _cardTime;
        public float ApproachDistance => _approachDistance;
        public float ApproachSpeed => _approachSpeed;
        public float FunRaceRestartTime => _funRaceRestartTime;
    }
}