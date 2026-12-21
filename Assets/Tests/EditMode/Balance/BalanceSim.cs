using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;

namespace ItRained.Tests.Balance {
    /// <summary>Plays one level with the real rules and a scripted rider, no scene; same frame order as GameManager.</summary>
    public static class BalanceSim {
        public static SimResult Run(LevelConfig level, GameTuning tuning, IRiderPolicy policy, int seed,
            bool ignoreLimits = false, float dt = 0.05f) {
            var bike = new BikeMotion(tuning.Bike);
            var weather = new WeatherMachine(level.Weather, level.Weather.FixedSeed ? level.Weather.Seed : seed);
            var raincoat = new RaincoatChange(tuning.Raincoat);
            var status = new StatusMeter(tuning.Status,
                ignoreLimits ? float.MaxValue : level.WetLimit,
                ignoreLimits ? float.MaxValue : level.EmbarrassmentLimit);
            var run = new LevelRun(level.Distance, level.TimeLimit, tuning.Stars, canLose: !level.IsFunRace);

            while (run.Outcome == RunOutcome.Playing) {
                RiderInput input = policy.Decide(bike, weather, raincoat);
                raincoat.Tick(dt, input.HoldRaincoat, raincoat.CanChange(bike));
                bike.IsLocked = raincoat.IsChanging;
                bike.Tick(dt, input.Throttle, input.Brake, input.Steer);
                weather.Tick(dt);
                status.Tick(dt, weather.Level, bike.Speed, raincoat.Cover);
                run.Tick(dt, bike.Distance, status);
            }

            return new SimResult {
                Outcome = run.Outcome,
                TimeLeft = run.TimeLeft,
                Wetness = status.Wetness,
                Embarrassment = status.Embarrassment,
                Stars = run.Stars,
            };
        }
    }
}
