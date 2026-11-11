using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>First-person camera feel; edit Data/Tuning/CameraTuning.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Camera Tuning", fileName = "CameraTuning")]
    public sealed class CameraTuning : ScriptableObject {
        [SerializeField, Min(0f), Tooltip("m")] private float _eyeHeight = 1.42f;
        [SerializeField, Range(30f, 100f), Tooltip("degrees at a standstill")] private float _restFov = 70f;
        [SerializeField, Range(30f, 100f), Tooltip("degrees at the outer lane's top speed")] private float _fastFov = 82f;
        [SerializeField, Range(0f, 30f), Tooltip("degrees of lean at full heading")] private float _maxRoll = 8f;
        [SerializeField, Min(0f), Tooltip("s to ease FOV and lean")] private float _smoothing = 0.15f;
        [SerializeField, Range(0f, 90f), Tooltip("degrees the throttle grip turns (Phase 2 hands)")] private float _throttleTwist = 25f;
        [SerializeField, Min(0.01f), Tooltip("s for the grip to twist or spring back")] private float _throttleTwistTime = 0.08f;
        [SerializeField, Min(1f), Tooltip("km/h at the end of the speedometer scale")] private float _speedoMaxKmh = 120f;
        [SerializeField, Range(90f, 360f), Tooltip("degrees from 0 to the end of the scale")] private float _speedoSweep = 200f;
        [SerializeField, Min(0.01f), Tooltip("s the needle takes to catch up (a real gauge lags a little)")] private float _needleLag = 0.12f;

        [SerializeField, Range(0f, 1f), Tooltip("red alpha right after a crash")] private float _crashFlashAlpha = 0.5f;
        [SerializeField, Min(0f), Tooltip("s to fade it out")] private float _crashFlashTime = 0.4f;
        [SerializeField, Min(0.01f), Tooltip("s a crash shake takes to die out")] private float _shakeTime = 0.3f;
        [SerializeField, Min(0f), Tooltip("m the eye moves at most, sideways and up")] private float _shakeOffset = 0.06f;
        [SerializeField, Range(0f, 15f), Tooltip("degrees of roll at most")] private float _shakeRoll = 3f;
        [SerializeField, Min(0.1f), Tooltip("how fast the shake wobbles (noise steps a second)")] private float _shakeFrequency = 25f;

        public float EyeHeight => _eyeHeight;
        public float RestFov => _restFov;
        public float FastFov => _fastFov;
        public float MaxRoll => _maxRoll;
        public float Smoothing => _smoothing;
        public float ThrottleTwist => _throttleTwist;
        public float CrashFlashAlpha => _crashFlashAlpha;
        public float CrashFlashTime => _crashFlashTime;
        public float ShakeTime => _shakeTime;
        public float ShakeOffset => _shakeOffset;
        public float ShakeRoll => _shakeRoll;
        public float ShakeFrequency => _shakeFrequency;
                public float ThrottleTwistTime => _throttleTwistTime;
        public float SpeedoMaxKmh => _speedoMaxKmh;
        public float SpeedoSweep => _speedoSweep;
        public float NeedleLag => _needleLag;

    }
}