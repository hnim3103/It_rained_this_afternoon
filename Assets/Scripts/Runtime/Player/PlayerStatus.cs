using ItRained.Core;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Owns the rider's StatusMeter for one attempt.</summary>
    public sealed class PlayerStatus : MonoBehaviour {
        public StatusMeter Meter { get; private set; }

        public void Begin(GameTuning tuning, LevelConfig level) {
            Meter = new StatusMeter(tuning.Status, level.WetLimit, level.EmbarrassmentLimit);
        }

        public void Tick(float dt, WeatherLevel weather, float speed, float coatCover) => Meter.Tick(dt, weather, speed, coatCover);
    }
}
