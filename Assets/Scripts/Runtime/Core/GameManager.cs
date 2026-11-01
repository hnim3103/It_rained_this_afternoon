using ItRained.Cameras;
using ItRained.Environment;
using ItRained.Player;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Composition root and the only Update: reads input once, then ticks every system in frame order.</summary>
    public sealed class GameManager : MonoBehaviour {
        [SerializeField] private GameTuning _tuning;
        [SerializeField] private LevelConfig _level;
        [SerializeField] private RideInputSource _input;
        [SerializeField] private BikeController _bike;
        [SerializeField] private FirstPersonCamera _camera;
        [SerializeField] private StreetTreadmill _street;
        [SerializeField] private WeatherSystem _weather;
        [SerializeField] private WeatherGreybox _weatherView;

        private void Start() {
            _bike.Begin(_tuning);
            _camera.Begin(_tuning.Bike);
            _street.Begin(_tuning.Road);
            WeatherSettings weather = _level.Weather;
            _weather.Begin(weather, weather.FixedSeed ? weather.Seed : System.Environment.TickCount); // System. — ItRained.Environment would hide it
        }

        private void Update() {
           float dt = Time.deltaTime;
           _bike.Tick(dt, _input.Read());
           _weather.Tick(dt);
           _camera.Apply(_bike.Motion, dt);
           _weatherView.Apply(_weather.Machine);
           _street.Follow(_bike.Motion.Distance); 
        }
    }
}