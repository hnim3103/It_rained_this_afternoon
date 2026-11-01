using ItRained.Cameras;
using ItRained.Environment;
using ItRained.Player;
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

        private void Start() {
            _bike.Begin(_tuning);
            _camera.Begin(_tuning.Bike);
            _street.Begin(_tuning.Road);
        }

        private void Update() {
           float dt = Time.deltaTime;
           _bike.Tick(dt, _input.Read());
           _camera.Apply(_bike.Motion, dt);
           _street.Follow(_bike.Motion.Distance); 
        }
    }
}