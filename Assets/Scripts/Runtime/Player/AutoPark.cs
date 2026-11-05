using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// Rides the bike for the arrival scene: steer to the curb, coast, then brake so it stops on the parking spot.
    /// It only produces RideCommands, so the bike parks with the same physics the player rides with.
    /// </summary>
    public sealed class AutoPark {
        // shortcut: parking-manoeuvre constants live here, not in SessionTuning; move them if a designer needs to tune them.
        public const float CurbGap = 0.3f;        // m from the curb counted as parked at it
        private const float StopMargin = 1f;      // m of braking distance kept in hand
        private const float CreepSpeed = 6f;      // m/s to roll up to a spot still ahead
        private const float SpotTolerance = 1.5f; // m from the spot counted as on it

        private readonly BikeTuning _tuning;

        public AutoPark(BikeTuning tuning) {
            _tuning = tuning;
        }

        public RideCommands Commands(BikeMotion bike, float spot) {
            float remaining = spot - bike.Distance;
            float stopping = bike.Speed * bike.Speed / (2f * _tuning.Braking);
            bool brake = remaining <= stopping + StopMargin || remaining < 0f;
            bool atCurb = bike.DistanceToCurb <= CurbGap;
            return new RideCommands {
                Steer = atCurb ? 0f : -1f,
                Brake = brake,
                // keep rolling until at the curb and on the spot: a stopped bike cannot move sideways
                Throttle = !brake && bike.Speed < CreepSpeed && (remaining > SpotTolerance || !atCurb),
            };
        }

        public bool IsParked(BikeMotion bike, float spot) =>
            bike.IsStopped && bike.DistanceToCurb <= CurbGap && Mathf.Abs(spot - bike.Distance) <= 2f;
    }
}
