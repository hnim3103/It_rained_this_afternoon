using System;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Bike handling numbers; defaults are the GDD's starting values.</summary>
    [Serializable]
    public sealed class BikeTuning {
        public const int LaneCount = 3;

        [Header("Speed")]
        [SerializeField, Tooltip("m/s, curb lane → outer lane")] private float[] _laneMaxSpeeds = { 7f, 11f, 16f };
        [SerializeField, Min(0f), Tooltip("m/s²")] private float _acceleration = 3f;
        [SerializeField, Min(0f), Tooltip("m/s²")] private float _braking = 8f;
        [SerializeField, Min(0f), Tooltip("m/s² with no input")] private float _coasting = 1f;
        [SerializeField, Min(0f), Tooltip("m/s² when entering a slower lane")] private float _laneDeceleration = 6f;
        [SerializeField, Min(0f), Tooltip("m/s; below this the bike counts as stopped")] private float _stopSpeed = 0.5f;

        [Header("Steering")]
        [SerializeField, Min(0f), Tooltip("degrees per second while A or D is held")] private float _turnRate = 60f;
        [SerializeField, Min(0f), Tooltip("degrees per second back to straight")] private float _returnRate = 90f;
        [SerializeField, Range(0f, 45f), Tooltip("degrees")] private float _maxHeading = 20f;
        [SerializeField, Min(0.1f), Tooltip("m")] private float _laneWidth = 3f;
        [SerializeField, Tooltip("lane position of the curb edge")] private float _minLanePosition = -0.42f;
        [SerializeField, Tooltip("lane position of the median edge")] private float _maxLanePosition = 2.42f;
        [SerializeField, Min(0f), Tooltip("lanes from an edge where the heading toward it eases off")] private float _edgeEaseZone = 0.3f;

        [Header("Crash")]
        [SerializeField, Range(0f, 1f)] private float _crashSpeedFactor = 0.15f;
        [SerializeField, Min(0f), Tooltip("s")] private float _crashControlLoss = 1f;
        [SerializeField, Min(0f), Tooltip("s")] private float _crashImmunity = 1f;

        public float Acceleration => _acceleration;
        public float Braking => _braking;
        public float Coasting => _coasting;
        public float LaneDeceleration => _laneDeceleration;
        public float StopSpeed => _stopSpeed;
        public float TurnRate => _turnRate;
        public float ReturnRate => _returnRate;
        public float MaxHeading => _maxHeading;
        public float LaneWidth => _laneWidth;
        public float MinLanePosition => _minLanePosition;
        public float MaxLanePosition => _maxLanePosition;
        public float CrashSpeedFactor => _crashSpeedFactor;
        public float CrashControlLoss => _crashControlLoss;
        public float CrashImmunity => _crashImmunity;
        public float EdgeEaseZone => _edgeEaseZone;

        public float LaneMaxSpeed(int lane) => _laneMaxSpeeds[lane];
    }
}
