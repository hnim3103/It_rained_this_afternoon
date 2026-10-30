using ItRained.Player;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>One attempt at a level: the clock, the distance left, and the outcome once it is decided.</summary>
    public sealed class LevelRun {
        private readonly float _distance;
        private readonly float _timeLitmit;
        private readonly StarTuning _stars;

        public LevelRun(float distance, float timeLimit, StarTuning stars) {
            _distance = distance;
            _timeLitmit = timeLimit;
            _stars = stars;
            TimeLeft = timeLimit;
            DistanceLeft = distance;
        }

        public float TimeLeft { get; private set; }
        public float DistanceLeft { get; private set; }
        public RunOutcome Outcome { get; private set; } = RunOutcome.Playing;
        public int Stars { get; private set; } // 0 until Won

        public void Tick(float dt, float distanceTravelled, StatusMeter status) {
            if (Outcome != RunOutcome.Playing) {
                return;
            }

            TimeLeft = Mathf.Max(0f, TimeLeft - dt);
            DistanceLeft = Mathf.Max(0f, _distance - distanceTravelled);

            // Limits beat the finish line, and the finish line beats the clock.
            if (status.IsSoaked) {
                Outcome = RunOutcome.Soaked;
            }
            else if (status.IsEmbarrassed) {
                Outcome = RunOutcome.Embarressed;
            }
            else if (DistanceLeft <= 0) {
                Outcome = RunOutcome.Won;
                Stars = StarRating.Count(TimeLeft, _timeLitmit, status.Wetness, status.WetLimit,
                    status.Embarrassment, status.EmbarrassmentLimit, _stars);
            }
            else if (TimeLeft <= 0f) {
                Outcome = RunOutcome.Late;
            }
        }
    }
}