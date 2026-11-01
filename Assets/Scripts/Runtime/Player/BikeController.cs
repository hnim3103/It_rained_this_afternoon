using ItRained.Core;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Owns BikeMotion and places the bike: X from the lane, Z from the distance, yaw from the heading.</summary>
    public sealed class BikeController : MonoBehaviour {
        private BikeTuning _tuning;

        public BikeMotion Motion { get; private set; }

        public void Begin(GameTuning tuning) {
            _tuning = tuning.Bike;
            Motion = new BikeMotion(_tuning);
            Place();
        }

        public void Tick(float dt, RideCommands commands) {
            Motion.Tick(dt, commands.Throttle, commands.Brake, commands.Steer);
            Place();
        }


        private void Place() {
            transform.SetPositionAndRotation(
                new Vector3(LaneLayout.X(Motion.LanePosition, _tuning), 0f, Motion.Distance),
                Quaternion.Euler(0f, -Motion.Heading, 0f)); // heading + is outward = toward -X = a left turn
        }
    }
}