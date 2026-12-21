using ItRained.Player;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Child of the bike (which yaws); this eases FOV and roll, looks down at the cockpit, and shakes the view on a crash.
    /// The cockpit mount is counter-rotated so the cockpit stays level with the bike while the eye looks down.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public sealed class FirstPersonCamera : MonoBehaviour {
        [SerializeField] private CameraTuning _tuning;
        [SerializeField, Tooltip("child that holds the cockpit; its local position is the bike-space drop from the eye")]
        private Transform _cockpitMount;

        private Camera _camera;
        private float _maxSpeed;
        private float _maxHeading;
        private float _roll;
        private CameraShake _shake;
        private Vector3 _mountDrop;
        private float _rideTime;   // s of riding, for the road buzz's noise

        internal CameraShake ShakeState => _shake;   // tests

        private void Awake() {
            if (_cockpitMount != null) {
                _mountDrop = _cockpitMount.localPosition;
            }
        }

        public void Begin(BikeTuning bike) {
            _camera = GetComponent<Camera>();
            _maxSpeed = bike.LaneMaxSpeed(BikeTuning.LaneCount - 1);
            _maxHeading = bike.MaxHeading;
            _roll = 0f;
            _rideTime = 0f;
            _shake = new CameraShake(_tuning.ShakeTime, _tuning.ShakeOffset, _tuning.ShakeRoll, _tuning.ShakeFrequency);
            _camera.fieldOfView = _tuning.RestFov;
            Place(Vector3.zero, 0f);
        }

        public void Apply(BikeMotion bike, float dt) {
            float t = _tuning.Smoothing > 0f ? 1f - Mathf.Exp(-dt / _tuning.Smoothing) : 1f; // frame-rate independent
            _camera.fieldOfView = Mathf.Lerp(_camera.fieldOfView, CameraFeel.Fov(bike.Speed, _maxSpeed, _tuning), t);
            _roll = Mathf.Lerp(_roll, CameraFeel.Roll(bike.Heading, _maxHeading, _tuning), t);
            _shake.Tick(dt);
            _rideTime += dt;
            // the shake and the road buzz ride on top of the eased lean: offsets, never the follow itself (camera-systems skill)
            Place(_shake.Offset + CameraFeel.Rumble(bike.Speed, _maxSpeed, _rideTime, _tuning), _roll + _shake.Roll);
        }

        private void Place(Vector3 offset, float roll) {
            Quaternion lean = Quaternion.Euler(0f, 0f, roll);
            Quaternion look = Quaternion.Euler(_tuning.Pitch, 0f, roll);
            transform.SetLocalPositionAndRotation(new Vector3(0f, _tuning.EyeHeight, 0f) + offset, look);
            if (_cockpitMount != null) {   // the cockpit leans with the rider but does not look down with the eye
                Quaternion level = Quaternion.Inverse(look) * lean;
                _cockpitMount.SetLocalPositionAndRotation(level * _mountDrop, level);
            }
        }

        public void Shake() => _shake.Kick();
    }
}