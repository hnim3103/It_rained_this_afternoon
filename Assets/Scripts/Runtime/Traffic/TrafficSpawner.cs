using System;
using System.Collections.Generic;
using ItRained.Core;
using ItRained.Player;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Owns the TrafficFlow for one attempt and shows each vehicle with a pooled TrafficVehicle.</summary>
    public sealed class TrafficSpawner : MonoBehaviour {
        [SerializeField] private TrafficTuning _tuning;
        [SerializeField, Tooltip("motorbike, car, bus - VehicleKind order")] private VehicleType[] _types;

        private readonly Dictionary<Vehicle, TrafficVehicle> _shown = new Dictionary<Vehicle, TrafficVehicle>();
        private Pool<TrafficVehicle>[] _pools;
        private BikeTuning _bike;

        public event Action<VehicleKind> Honked;   // every honk of every attempt

        public TrafficFlow Flow { get; private set; }
        public int Active => _shown.Count;
        public int Created {
            get {
                int created = 0;
                foreach (Pool<TrafficVehicle> pool in _pools) {
                    created += pool.Created;
                }
                return created;
            }
        }

        public void Begin(LevelConfig level, BikeTuning bike, int seed) {
            _bike = bike;
            if (_pools == null) {
                _pools = new Pool<TrafficVehicle>[_types.Length];
                for (int i = 0; i < _types.Length; i++) {
                    _pools[i] = new Pool<TrafficVehicle>(_types[i].Prefab, transform, _tuning.PoolWarmUp);
    
                }
            }
            foreach (KeyValuePair<Vehicle, TrafficVehicle> shown in _shown) { // a restart hands every obj back
                _pools[(int)shown.Key.Kind].Release(shown.Value);
            }
            _shown.Clear();

            Flow = new TrafficFlow(level.TrafficDensity, level.Traffic, _tuning, _types, bike, seed);
            Flow.Spawned += Show;
            Flow.Removed += Hide;
            Flow.Honked += Honk;
            Flow.CoatOn += PutCoatOn;
        }

        public void Tick(float dt, BikeMotion player, bool raining) {
            Flow.Tick(dt, player, raining);
        }

        public void Apply() {
            foreach (KeyValuePair<Vehicle, TrafficVehicle> shown in _shown) {
                shown.Value.Place(shown.Key, _bike, _tuning);
            }
        }

        private void Show(Vehicle vehicle) {
            TrafficVehicle view = _pools[(int)vehicle.Kind].Get();
            view.Dress(vehicle.Look, vehicle.Coated, _tuning.UniformShare);
            _shown.Add(vehicle, view);
        } 

        private void Hide(Vehicle vehicle) {
            _pools[(int)vehicle.Kind].Release(_shown[vehicle]);
            _shown.Remove(vehicle);
        }

        private void PutCoatOn(Vehicle vehicle) => _shown[vehicle].Dress(vehicle.Look, true, _tuning.UniformShare);

        private void Honk(Vehicle vehicle) => Honked?.Invoke(vehicle.Kind);
    }
}