using System;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>Owns the WeatherMachine for one attempt; GameManager ticks it.</summary>
    public sealed class WeatherSystem : MonoBehaviour {
        public event Action<WeatherPhase, WeatherLevel> Changed; // forwards Machine.Changed

        public WeatherMachine Machine { get; private set; }

        public void Begin(WeatherSettings settings, int seed) {
            if (Machine != null) {
                Machine.Changed -= Forward; // a restart must not leave the old machine wired up
            }
            Machine = new WeatherMachine(settings, seed);
            Machine.Changed += Forward;
        }

        public void Tick(float dt) => Machine.Tick(dt);

        private void Forward(WeatherPhase phase, WeatherLevel level) => Changed?.Invoke(phase, level);
    }
}