using ItRained.Cameras;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>First-person cockpit view: turns the needle and the throttle grip, swaps bare arms for poncho sleeves.</summary>
    public sealed class Cockpit : MonoBehaviour {
        [SerializeField] private CameraTuning _tuning;
        [SerializeField] private Transform _needle;
        [SerializeField, Tooltip("needle axis in its parent's space, pointing at the rider")] private Vector3 _needleAxis = new Vector3(0f, 0.342f, -0.9397f);
        [SerializeField, Range(30f, 360f), Tooltip("degrees from 0 to the end of this dial's scale (its texture)")] private float _speedoSweep = 200f;
        [SerializeField, Tooltip("pivot on the bar axis; the right hands are its children")] private Transform _throttle;
        [SerializeField] private Vector3 _throttleAxis = Vector3.right;
        [SerializeField] private GameObject[] _bareArms;
        [SerializeField] private GameObject[] _ponchoArms;
        [SerializeField] private Renderer[] _mirrorGlass;

        private CockpitGauges _gauges;
        private Quaternion _needleRest;
        private Quaternion _throttleRest;

        internal Transform Needle => _needle; // tests
        internal Transform Throttle => _throttle;
        internal Renderer[] MirrorGlass => _mirrorGlass;
        internal bool ShowsPoncho { get; private set; }

        private void Awake() {
            _needleRest = _needle.localRotation;
            _throttleRest = _throttle.localRotation;
        }

        public void Begin() {
            _gauges = new CockpitGauges(_tuning, _speedoSweep);
            ShowArms(false);
        }

        public void Apply(float dt, float speed, bool throttle, bool coatWorn) {
            _gauges.Tick(dt, speed, throttle);
            _needle.localRotation = Quaternion.AngleAxis(_gauges.NeedleAngle, _needleAxis) * _needleRest;
            _throttle.localRotation = _throttleRest * Quaternion.AngleAxis(_gauges.ThrottleAngle, _throttleAxis);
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