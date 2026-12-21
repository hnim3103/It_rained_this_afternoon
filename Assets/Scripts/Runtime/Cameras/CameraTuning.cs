using ItRained.Core;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>First-person camera feel; edit Data/Tuning/CameraTuning.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Camera Tuning", fileName = "CameraTuning")]
    public sealed class CameraTuning : ScriptableObject {
        [SerializeField, Min(0f), Tooltip("m")] private float _eyeHeight = 1.42f;
        [SerializeField, Range(30f, 100f), Tooltip("degrees at a standstill")] private float _restFov = 60f;
        [SerializeField, Range(30f, 100f), Tooltip("degrees at the outer lane's top speed")] private float _fastFov = 70f;
        [SerializeField, Range(0f, 30f), Tooltip("degrees of lean at full heading")] private float _maxRoll = 8f;
        [SerializeField, Range(0f, 45f), Tooltip("degrees the rider looks down: the dial in the lower middle third, the road ahead above it")]
        private float _pitch = 15f;
        [SerializeField, Range(0f, 45f), Tooltip("degrees the handlebar turns at full heading, round its steering axis")]
        private float _handlebarTurn = 12f;
        [SerializeField, Min(0f), Tooltip("s to ease FOV and lean")] private float _smoothing = 0.15f;
        [SerializeField, Min(0.1f), Tooltip("Hz of the lean's spring: the view leans in, swings a little past on letting go, and settles (follow-through)")]
        private float _leanFrequency = 2.2f;
        [SerializeField, Range(0.1f, 1f), Tooltip("the lean spring's damping: 1 never overshoots, 0.55 swings about 12 % past")] private float _leanDamping = 0.55f;
        [SerializeField, Min(0f), Tooltip("degrees the FOV punches out on a crash, easing back with the shake (exaggeration)")] private float _crashFovPunch = 6f;
        [SerializeField, Range(0f, 90f), Tooltip("degrees the throttle grip turns (Phase 2 hands)")] private float _throttleTwist = 25f;
        [SerializeField, Min(0.01f), Tooltip("s for the grip to twist or spring back")] private float _throttleTwistTime = 0.08f;
        [SerializeField, Min(1f), Tooltip("km/h at the end of the speedometer scale")] private float _speedoMaxKmh = 120f;
        [SerializeField, Min(0.01f), Tooltip("s the needle takes to catch up (a real gauge lags a little)")] private float _needleLag = 0.12f;

        [SerializeField, Range(0f, 1f), Tooltip("red alpha right after a crash")] private float _crashFlashAlpha = 0.5f;
        [SerializeField, Min(0f), Tooltip("s to fade it out")] private float _crashFlashTime = 0.4f;
        [SerializeField, Min(0.01f), Tooltip("s a crash shake takes to die out")] private float _shakeTime = 0.3f;
        [SerializeField, Min(0f), Tooltip("m the eye moves at most, sideways and up")] private float _shakeOffset = 0.06f;
        [SerializeField, Range(0f, 15f), Tooltip("degrees of roll at most")] private float _shakeRoll = 3f;
        [SerializeField, Min(0.1f), Tooltip("how fast the shake wobbles (noise steps a second)")] private float _shakeFrequency = 25f;

        [Header("Speed feel")]
        [SerializeField, Min(0f), Tooltip("m the eye buzzes at most at top speed (grows with the square of the speed)")] private float _rumbleOffset = 0.004f;
        [SerializeField, Min(0.1f), Tooltip("how fast the road buzz wobbles (noise steps a second)")] private float _rumbleFrequency = 9f;
        [SerializeField, Range(0f, 1f), Tooltip("share of the top speed where the speed lines start")] private float _speedLinesFrom = 0.6f;
        [SerializeField, Min(0f), Tooltip("speed lines a second at top speed")] private float _speedLinesRate = 70f;
        [SerializeField, Min(0.05f), Tooltip("s a speed line lives")] private float _speedLineLife = 0.4f;
        [SerializeField, Min(1f), Tooltip("m ahead of the eye where speed lines appear")] private float _speedLineAhead = 16f;
        [SerializeField, Tooltip("m from the view's centre line: the lines stay out of the road ahead")] private FloatRange _speedLineRadius = new FloatRange(3f, 6.5f);
        [SerializeField, Min(0f), Tooltip("m of streak per m/s of the eye's speed")] private float _speedLineStretch = 0.08f;
        [SerializeField, Range(0f, 1f)] private float _speedLineAlpha = 0.35f;

        [Header("Arrival scenes (Docs/story_plan.md §7)")]
        [SerializeField, Range(10f, 100f), Tooltip("degrees: the wide shot of the bike riding in and Minh getting off")] private float _arrivalFov = 50f;
        [SerializeField, Tooltip("the arrival camera: x m up the road from the person waiting, y m above their feet, z m out from the curb onto the road")]
        private Vector3 _arrivalFrom = new Vector3(5f, 0.7f, 0.5f);
        [SerializeField, Min(0f), Tooltip("m the arrival camera pushes in toward Minh while he gets off")] private float _arrivalPushIn = 0.6f;
        [SerializeField, Range(10f, 100f), Tooltip("degrees: the close-up on Minh, a long lens")] private float _closeUpFov = 30f;
        [SerializeField, Min(0.5f), Tooltip("m from Minh's helmet to the close-up camera")] private float _closeUpDistance = 2.4f;
        [SerializeField, Range(0f, 80f), Tooltip("degrees the close-up camera stands off the line from Minh to the person waiting, on their right")]
        private float _closeUpAngle = 35f;
        [SerializeField, Range(1f, 45f), Tooltip("degrees the close-up camera steps farther round, up to side-on, while someone stands between it and Minh")]
        private float _closeUpAngleStep = 15f;
        [SerializeField, Min(0f), Tooltip("m around a person that the close-up's sight line to Minh must clear")] private float _sightRadius = 0.5f;
        [SerializeField, Tooltip("a line's 3/4 two-shot, in the space of the speaker looking at Minh: x across the line (+ the speaker's right), y up, z past Minh")]
        private Vector3 _twoShotFrom = new Vector3(2.8f, 1.6f, 1.4f);
        [SerializeField, Min(0f), Tooltip("m above their feet the two-shot aims at: below the heads, so the faces sit above the dialogue box")]
        private float _twoShotHeight = 1.2f;
        [SerializeField, Range(0.1f, 0.9f), Tooltip("share of the frame's width between the speaker and Minh in a two-shot")] private float _twoShotFill = 0.5f;
        [SerializeField, Range(10f, 100f), Tooltip("degrees: the longest lens a two-shot zooms to")] private float _twoShotMinFov = 32f;
        [SerializeField, Range(10f, 100f), Tooltip("degrees: the widest lens of a two-shot")] private float _twoShotMaxFov = 50f;
        [SerializeField, Range(10f, 100f), Tooltip("degrees: inside a room the scene cuts to, where the camera stands close")] private float _roomFov = 60f;
        [SerializeField, Min(0f), Tooltip("m: a new shot farther than this from the camera is a cut; nearer, the camera eases onto it")] private float _cutDistance = 1.5f;
        [SerializeField, Min(0.01f), Tooltip("s the camera takes to ease onto a shot")] private float _shotSmoothTime = 0.45f;
        [SerializeField, Min(0f), Tooltip("m the camera keeps in front of the destination's facade, so it never films from inside a wall")]
        private float _facadeGap = 0.5f;

        public float EyeHeight => _eyeHeight;
        public float RestFov => _restFov;
        public float FastFov => _fastFov;
        public float MaxRoll => _maxRoll;
        public float Pitch => _pitch;
        public float HandlebarTurn => _handlebarTurn;
        public float Smoothing => _smoothing;
        public float LeanFrequency => _leanFrequency;
        public float LeanDamping => _leanDamping;
        public float CrashFovPunch => _crashFovPunch;
        public float ThrottleTwist => _throttleTwist;
        public float CrashFlashAlpha => _crashFlashAlpha;
        public float CrashFlashTime => _crashFlashTime;
        public float ShakeTime => _shakeTime;
        public float ShakeOffset => _shakeOffset;
        public float ShakeRoll => _shakeRoll;
        public float ShakeFrequency => _shakeFrequency;
        public float ThrottleTwistTime => _throttleTwistTime;
        public float SpeedoMaxKmh => _speedoMaxKmh;
        public float NeedleLag => _needleLag;
        public float RumbleOffset => _rumbleOffset;
        public float RumbleFrequency => _rumbleFrequency;
        public float SpeedLinesFrom => _speedLinesFrom;
        public float SpeedLinesRate => _speedLinesRate;
        public float SpeedLineLife => _speedLineLife;
        public float SpeedLineAhead => _speedLineAhead;
        public FloatRange SpeedLineRadius => _speedLineRadius;
        public float SpeedLineStretch => _speedLineStretch;
        public float SpeedLineAlpha => _speedLineAlpha;
        public float ArrivalFov => _arrivalFov;
        public Vector3 ArrivalFrom => _arrivalFrom;
        public float ArrivalPushIn => _arrivalPushIn;
        public float CloseUpFov => _closeUpFov;
        public float CloseUpDistance => _closeUpDistance;
        public float CloseUpAngle => _closeUpAngle;
        public float CloseUpAngleStep => _closeUpAngleStep;
        public float SightRadius => _sightRadius;
        public Vector3 TwoShotFrom => _twoShotFrom;
        public float TwoShotHeight => _twoShotHeight;
        public float TwoShotFill => _twoShotFill;
        public float TwoShotMinFov => _twoShotMinFov;
        public float TwoShotMaxFov => _twoShotMaxFov;
        public float RoomFov => _roomFov;
        public float CutDistance => _cutDistance;
        public float ShotSmoothTime => _shotSmoothTime;
        public float FacadeGap => _facadeGap;

    }
}