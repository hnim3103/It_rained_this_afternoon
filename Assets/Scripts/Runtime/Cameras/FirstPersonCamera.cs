using ItRained.Player;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>Child of the bike (which yaws); this eases FOV and roll, and shakes the view on a crash.</summary>
    [RequireComponent(typeof(Camera))]
    public sealed class FirstPersonCamera : MonoBehaviour {
        [SerializeField] private CameraTuning _tuning;

        private Camera _camera;
        private float _maxSpeed;
        private float _maxHeading;
        private float _roll;
        private CameraShake _shake;

        internal CameraShake ShakeState => _shake;   // tests

        public void Begin(BikeTuning bike) {
            _camera = GetComponent<Camera>();
            _maxSpeed = bike.LaneMaxSpeed(BikeTuning.LaneCount - 1);
            _maxHeading = bike.MaxHeading;
            _roll = 0f;
            _shake = new CameraShake(_tuning.ShakeTime, _tuning.ShakeOffset, _tuning.ShakeRoll, _tuning.ShakeFrequency);
            _camera.fieldOfView = _tuning.RestFov;
            transform.SetLocalPositionAndRotation(new Vector3(0f, _tuning.EyeHeight, 0f), Quaternion.identity);
        }

        public void Apply(BikeMotion bike, float dt) {
            float t = _tuning.Smoothing > 0f ? 1f - Mathf.Exp(-dt / _tuning.Smoothing) : 1f; // frame-rate independent
            _camera.fieldOfView = Mathf.Lerp(_camera.fieldOfView, CameraFeel.Fov(bike.Speed, _maxSpeed, _tuning), t);
            _roll = Mathf.Lerp(_roll, CameraFeel.Roll(bike.Heading, _maxHeading, _tuning), t);
            _shake.Tick(dt);
            // the shake rides on top of the eased lean: an offset, never the follow itself (camera-systems skill)
            transform.SetLocalPositionAndRotation(new Vector3(0f, _tuning.EyeHeight, 0f) + _shake.Offset,
                Quaternion.Euler(0f, 0f, _roll + _shake.Roll));
        }

        public void Shake() => _shake.Kick();
    }
}