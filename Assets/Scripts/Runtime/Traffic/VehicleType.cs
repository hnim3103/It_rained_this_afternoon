using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>One kind of traffic: its prefab and its footprint; Data/Traffic/Motorbike, Car, Bus.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Vehicle Type", fileName = "VehicleType")]
    public sealed class VehicleType : ScriptableObject {
        [SerializeField] private VehicleKind _kind;
        [SerializeField] private TrafficVehicle _prefab;
        [SerializeField, Min(0.1f), Tooltip("m")] private float _length = 2f;
        [SerializeField, Range(0.05f, 1f), Tooltip("lanes")] private float _width = 0.3f;

        public VehicleKind Kind => _kind;
        public TrafficVehicle Prefab => _prefab;
        public float Length => _length;
        public float Width => _width;
    }
}