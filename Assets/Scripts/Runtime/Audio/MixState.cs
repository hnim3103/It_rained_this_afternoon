using ItRained.Weather;

namespace ItRained.Audio {
    /// <summary>What the mix follows this frame.</summary>
    public struct MixState {
        public WeatherLevel Weather;
        public bool Paused;
        public float TrafficDensity;   // the level's vehicles per second
        public float Speed;            // 0–1 of the bike's top speed
        public bool Throttle;
        public bool EngineOn;          // off once the bike is parked for the arrival scene
        public bool ChangingCoat;
    }
}
