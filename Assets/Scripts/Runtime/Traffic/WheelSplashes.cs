using System.Collections.Generic;
using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>
    /// Spray at the rear wheels of the traffic near the player on a wet road: one world-space particle system for all
    /// of them (its particle cap is the pool), emitted by hand at the rate Splashes gives.
    /// </summary>
    public sealed class WheelSplashes : MonoBehaviour {
        [SerializeField] private WeatherLook _look;
        [SerializeField] private ParticleSystem _particles;

        private Splashes _splashes;

        private void Awake() {
            _splashes = new Splashes(_look.SplashMinWetness, _look.SplashPerSpeed, _look.SplashRange);
            ParticleSystem.MainModule main = _particles.main;
            main.maxParticles = _look.MaxSplashParticles;
        }

        public void Apply(float dt, IReadOnlyList<Vehicle> vehicles, float playerZ, float wetness, BikeTuning bike) {
            var emit = new ParticleSystem.EmitParams();
            for (int v = 0; v < vehicles.Count; v++) {
                Vehicle vehicle = vehicles[v];
                float rate = _splashes.PerSecond(wetness, vehicle.Speed, vehicle.Z - playerZ);
                int count = Mathf.FloorToInt(rate * dt + Random.value);   // whole drops, the fraction by chance
                if (count == 0) {
                    continue;
                }
                float x = LaneLayout.X(vehicle.LanePosition, bike);
                float rearWheel = vehicle.Z - vehicle.Type.Length * 0.8f;
                float track = vehicle.Kind == VehicleKind.Motorbike ? 0f : vehicle.Type.Width * 0.38f;
                for (int i = 0; i < count; i++) {
                    float side = track == 0f ? 0f : (Random.value < 0.5f ? -track : track);
                    emit.position = new Vector3(x + side, 0.05f, rearWheel);
                    float outward = side == 0f ? 0f : Mathf.Sign(side) * 0.6f;   // thrown away from the wheel
                    emit.velocity = new Vector3(Random.Range(-0.8f, 0.8f) + outward,
                        Mathf.Lerp(_look.SplashRise.Min, _look.SplashRise.Max, Random.value), vehicle.Speed * _look.SplashCarry);
                    _particles.Emit(emit, 1);
                }
            }
        }
    }
}
