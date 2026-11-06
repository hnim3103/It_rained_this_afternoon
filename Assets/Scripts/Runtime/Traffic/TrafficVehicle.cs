using ItRained.Core;
using ItRained.Player;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Shows one Vehicle: pivot at the middle of its footprint.</summary>
    public sealed class TrafficVehicle : MonoBehaviour {
        [SerializeField] private AudioSource _horn;
        [SerializeField, Tooltip("one child per model; Dress shows one")] private GameObject[] _looks;
        [SerializeField, Tooltip("motorbikes only")] private GameObject _plainRider;
        [SerializeField, Tooltip("motorbikes only: blue, yellow")] private GameObject[] _ponchos;

        internal GameObject[] Looks => _looks; // tests
        internal GameObject PlainRider => _plainRider;
        internal GameObject[] Ponchos => _ponchos;

        /// <summary>Shows the model this look picks; a rider dresses for the weather they appear in and keeps it.</summary>
        public void Dress(int look, bool raining) {
            int model = look % _looks.Length;
            for (int i = 0; i < _looks.Length; i++) {
                _looks[i].SetActive(i == model);
            }
            if (_plainRider == null) {
                return;
            }
            _plainRider.SetActive(!raining);
            int poncho = look / _looks.Length % _ponchos.Length;
            for (int i = 0; i < _ponchos.Length; i++) {
                _ponchos[i].SetActive(raining && i == poncho);
            }
        }
        
        /// <summary>The bike alone, for the arrival scene's stand-in: the player's Minh rides it, not a traffic rider.</summary>
        public void HideRider() {
            if (_plainRider == null) {
                return;
            }
            _plainRider.SetActive(false);
            foreach (GameObject poncho in _ponchos) {
                poncho.SetActive(false);
            }
        }

        // Heading + turns toward −X (a left turn, as for the player); a motorbike leans into it.
        public void Place(Vehicle vehicle, BikeTuning bike, TrafficTuning tuning) =>
            transform.SetPositionAndRotation(
                new Vector3(LaneLayout.X(vehicle.LanePosition, bike), 0f, vehicle.Z - vehicle.Type.Length / 2f),
                Quaternion.Euler(0f, -vehicle.Heading, vehicle.Kind == VehicleKind.Motorbike ? vehicle.Heading * tuning.BikeLean : 0f));

        public void Honk() => _horn.Play();
    }
}