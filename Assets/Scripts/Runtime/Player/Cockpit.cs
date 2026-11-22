using ItRained.Cameras;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>First-person cockpit view: turns the needle, the throttle grip and the handlebar, swaps bare arms for poncho sleeves.</summary>
    public sealed class Cockpit : MonoBehaviour {
        [SerializeField] private CameraTuning _tuning;
        [SerializeField] private Transform _needle;
        [SerializeField, Tooltip("needle axis in its parent's space, pointing at the rider")] private Vector3 _needleAxis = new Vector3(0f, 0.342f, -0.9397f);
        [SerializeField, Range(30f, 360f), Tooltip("degrees from 0 to the end of this dial's scale (its texture)")] private float _speedoSweep = 200f;
        [SerializeField, Tooltip("pivot on the bar axis; the right hands are its children")] private Transform _throttle;
        [SerializeField] private Vector3 _throttleAxis = Vector3.right;
        [SerializeField, Tooltip("everything that turns with the bars; none: the bars stay still")] private Transform _handlebar;
        [SerializeField, Tooltip("steering axis in the handlebar's parent space: up, its top leaning back toward the rider")]
        private Vector3 _steerAxis = new Vector3(0f, 0.9272f, -0.3746f);
        [SerializeField] private GameObject[] _bareArms;
        [SerializeField] private GameObject[] _ponchoArms;
        [SerializeField] private Renderer[] _mirrorGlass;

        private CockpitGauges _gauges;
        private Quaternion _needleRest;
        private Quaternion _throttleRest;
        private Quaternion _handlebarRest;

        internal Transform Needle => _needle; // tests
        internal Transform Throttle => _throttle;
        internal Transform Handlebar => _handlebar;
        internal Renderer[] MirrorGlass => _mirrorGlass;
        internal bool ShowsPoncho { get; private set; }

        private void Awake() {
            _needleRest = _needle.localRotation;
            _throttleRest = _throttle.localRotation;
            if (_handlebar != null) {
                _handlebarRest = _handlebar.localRotation;
            }
        }

        public void Begin() {
            _gauges = new CockpitGauges(_tuning, _speedoSweep);
            ShowArms(false);
        }

        /// <param name="steer">-1 (full left) to 1 (full right)</param>
        public void Apply(float dt, float speed, bool throttle, bool coatWorn, float steer) {
            _gauges.Tick(dt, speed, throttle, steer);
            _needle.localRotation = Quaternion.AngleAxis(_gauges.NeedleAngle, _needleAxis) * _needleRest;
            _throttle.localRotation = _throttleRest * Quaternion.AngleAxis(_gauges.ThrottleAngle, _throttleAxis);
            if (_handlebar != null) {
                _handlebar.localRotation = Quaternion.AngleAxis(_gauges.BarAngle, _steerAxis) * _handlebarRest;
            }
            if (coatWorn != ShowsPoncho) {
                ShowArms(coatWorn);
            }
        }

        private void ShowArms(bool poncho) {
            ShowsPoncho = poncho;
            foreach (GameObject arm in _bareArms) {
                arm.SetActive(!poncho);
            }
            foreach (GameObject arm in _ponchoArms) {
                arm.SetActive(poncho);
            }
        }
    }
}