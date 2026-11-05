using ItRained.Core;
using ItRained.Player;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Shows one Vehicle: pivot at the middle of its footprint.</summary>
    public sealed class TrafficVehicle : MonoBehaviour {
        [SerializeField] private AudioSource _horn;
        
        public void Place(Vehicle vehicle, BikeTuning bike) => 
            transform.SetPositionAndRotation(
                new UnityEngine.Vector3(LaneLayout.X(vehicle.LanePosition, bike), 0f, vehicle.Z - vehicle.Type.Length / 2f),
                Quaternion.identity);

        public void Honk() => _horn.Play();
    }
}