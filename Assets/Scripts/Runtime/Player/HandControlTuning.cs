using UnityEngine;

namespace ItRained.Player {
    /// <summary>Camera control (Docs/plans/2026-11-12-camera-control.md §1); edit Data/Tuning/HandControlTuning.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Hand Control Tuning", fileName = "HandControlTuning")]
    public sealed class HandControlTuning : ScriptableObject {
        [Header("Steering")]
        [SerializeField, Range(0f, 45f), Tooltip("degrees of handlebar tilt that still ride straight")] private float _deadZone = 5f;
        [SerializeField, Range(1f, 90f), Tooltip("degrees of tilt that steer fully")] private float _fullSteer = 25f;
        [SerializeField, Min(0.001f), Tooltip("s, time constant of the steer smoothing")] private float _steerSmoothing = 0.08f;
        [SerializeField, Tooltip("steer also by turning the handlebar like a real one: the hand pushed toward the camera looks bigger")]
        private bool _turnSteering = true;
        [SerializeField, Range(0f, 1f), Tooltip("ln of right-over-left hand size that still rides straight (0.08 ≈ 8 % bigger)")] private float _turnDeadZone = 0.08f;
        [SerializeField, Range(0.01f, 2f), Tooltip("ln of right-over-left hand size that steers fully (0.3 ≈ 35 % bigger)")] private float _fullTurn = 0.3f;

        [Header("Grip")]
        [SerializeField, Range(0f, 1f), Tooltip("openness at most that counts as a fist")] private float _fistBelow = 0.35f;
        [SerializeField, Range(0f, 1f), Tooltip("openness at least that counts as an open hand")] private float _openAbove = 0.65f;
        [SerializeField, Min(0f), Tooltip("wrist-to-tip over wrist-to-knuckle of a curled finger (openness 0)")] private float _curledRatio = 1f;
        [SerializeField, Min(0f), Tooltip("the same ratio of a straight finger (openness 1)")] private float _straightRatio = 1.9f;
        [SerializeField, Min(0f), Tooltip("hand sizes above the grip height that count as raised (raincoat)")] private float _raisedBy = 1.5f;

        [Header("Timing")]
        [SerializeField, Min(0f), Tooltip("s a lost hand keeps the last commands")] private float _keepLost = 0.3f;
        [SerializeField, Min(0f), Tooltip("s without a hand in view before the ride pauses")] private float _awayAfter = 1f;
        [SerializeField, Min(0f), Tooltip("s both fists are held to start or resume")] private float _gripHold = 1f;

        [Header("Calibration")]
        [SerializeField, Min(0.1f), Tooltip("s of still fists that calibrate")] private float _calibrationTime = 1.5f;
        [SerializeField, Min(0f), Tooltip("hand sizes a palm may move and still count as still")] private float _stillWithin = 0.15f;

        [Header("Practice (first-time guide)")]
        [SerializeField, Min(0f), Tooltip("s a gesture is held to tick it off")] private float _practiceHold = 0.6f;
        [SerializeField, Range(0.05f, 1f), Tooltip("steer each way at least this much to tick off steering")] private float _practiceSteer = 0.5f;

        [Header("Camera")]
        [SerializeField, Min(160), Tooltip("px asked of the webcam")] private int _cameraWidth = 640;
        [SerializeField, Min(120)] private int _cameraHeight = 480;
        [SerializeField, Range(1, 60), Tooltip("detections a second at most")] private int _maxRate = 30;

        public float DeadZone => _deadZone;
        public float FullSteer => _fullSteer;
        public float SteerSmoothing => _steerSmoothing;
        public bool TurnSteering => _turnSteering;
        public float TurnDeadZone => _turnDeadZone;
        public float FullTurn => _fullTurn;
        public float FistBelow => _fistBelow;
        public float OpenAbove => _openAbove;
        public float CurledRatio => _curledRatio;
        public float StraightRatio => _straightRatio;
        public float RaisedBy => _raisedBy;
        public float KeepLost => _keepLost;
        public float AwayAfter => _awayAfter;
        public float GripHold => _gripHold;
        public float CalibrationTime => _calibrationTime;
        public float StillWithin => _stillWithin;
        public float PracticeHold => _practiceHold;
        public float PracticeSteer => _practiceSteer;
        public int CameraWidth => _cameraWidth;
        public int CameraHeight => _cameraHeight;
        public int MaxRate => _maxRate;
    }
}
