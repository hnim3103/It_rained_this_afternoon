using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>The arrival camera: from the rider's eyes out to a third-person shot of the bike parking at the destination.</summary>
    public sealed class ArrivalShot : MonoBehaviour {
        [SerializeField] private Transform _camera;
        [SerializeField] private GameObject _cockpit;
        [SerializeField, Tooltip("a Motorbike traffic prefab in the scene: the player seen from outside")] private TrafficVehicle _standIn;
        [SerializeField, Tooltip("camera position in the bike's space: behind, to the left, above")] private Vector3 _shotOffset = new Vector3(-3.5f, 2.4f, -5f);
        [SerializeField, Tooltip("where the camera looks, in the bike's space: past the bike toward the door")] private Vector3 _lookOffset = new Vector3(1.5f, 1.2f, 2f);

        private Vector3 _startLocal; // the eye, in the bike's space so the shot moves with the parking bike
        private Quaternion _startRotaion; // the eye's rotation relative on the bike

        public void Begin() {
            _standIn.gameObject.SetActive(false);
            _cockpit.SetActive(true);
        }

        public void Play(Transform bike, bool coatWorn) {
            _startLocal = bike.InverseTransformPoint(_camera.position);
            _startRotaion = Quaternion.Inverse(bike.rotation) * _camera.rotation;
            _cockpit.SetActive(false);
            _standIn.gameObject.SetActive(true);
            _standIn.Dress(0, coatWorn); // look 0 is the Dream with the blue poncho, like the player's cockpit
        }

        public void Apply(float blend, Transform bike) {
            _standIn.transform.SetLocalPositionAndRotation(bike.position, bike.rotation);
            Vector3 shot = bike.TransformPoint(_shotOffset);
            Quaternion look = Quaternion.LookRotation(bike.TransformPoint(_lookOffset) - shot);
            _camera.SetPositionAndRotation(Vector3.Lerp(bike.TransformPoint(_startLocal), shot, blend),
                Quaternion.Slerp(bike.rotation * _startRotaion, look, blend));
        }
    }
}