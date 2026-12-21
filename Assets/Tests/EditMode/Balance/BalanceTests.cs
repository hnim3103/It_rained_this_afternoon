using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests.Balance {
    [Category("Balance")]
    public sealed class BalanceTests {
        private static readonly int[] Seeds = Enumerable.Range(1, 20).ToArray();

        [Test]
        public void MiddleLaneNoStops_IsLateFromLevel3() {   // GDD §6, on time alone
            foreach (LevelConfig level in TestAssets.Levels().Where(level => level.Number >= 3)) {
                var outcomes = Seeds.Select(seed =>
                    BalanceSim.Run(level, TestAssets.Tuning(), RiderPolicies.MiddleLaneNoStops, seed, ignoreLimits: true).Outcome);
                Assert.That(outcomes, Has.None.EqualTo(RunOutcome.Won), $"Level {level.Number}");
            }
        }

        [Test]
        public void ACarefulRider_WinsEveryLevelOnMostSeeds_AndCanReach3Stars() {   // phase 3 plan, task 3
            foreach (LevelConfig level in TestAssets.Levels()) {
                List<SimResult> results = Seeds.Select(seed =>
                    BalanceSim.Run(level, TestAssets.Tuning(), RiderPolicies.Careful, seed)).ToList();
                int wins = results.Count(r => r.Outcome == RunOutcome.Won);
                Assert.That(wins, Is.GreaterThanOrEqualTo(12), $"Level {level.Number}: {wins} of 20");
                Assert.That(results.Any(r => r.Stars == 3), $"Level {level.Number}: no 3-star seed");
            }
        }

        [Test]
        public void TheFunRace_IsWonByAChildWhoNeverSteers_WithinAMinuteAndAHalf() {   // the bike rides itself in the curb lane
            LevelConfig race = TestAssets.FunRace();
            foreach (int seed in Seeds) {
                SimResult result = BalanceSim.Run(race, TestAssets.Tuning(), RiderPolicies.ThrottleOnly, seed);
                Assert.That(result.Outcome, Is.EqualTo(RunOutcome.Won), $"seed {seed}");
                Assert.That(race.TimeLimit - result.TimeLeft, Is.LessThanOrEqualTo(90f), $"seed {seed}: the ride must fit the queue");
            }
        }

        [Test, Explicit("Writes Logs/balance-report.md; run on demand")]
        public void WriteReport() {
            var policies = new (string Name, IRiderPolicy Policy, bool IgnoreLimits)[] {
                ("Careful", RiderPolicies.Careful, false),
                ("Careful, coats for drizzle", RiderPolicies.CarefulInDrizzle, false),
                ("Outer lane, no stops", RiderPolicies.OuterLaneNoStops, false),
                ("Middle lane, no stops", RiderPolicies.MiddleLaneNoStops, false),
                ("Middle lane, time only", RiderPolicies.MiddleLaneNoStops, true),
            };
            var report = new StringBuilder("| Level | Rider | Wins / 20 | Time left (s) | Wetness | Embarrassment | Stars | Losses |\n|---|---|---|---|---|---|---|---|\n");
            foreach (LevelConfig level in TestAssets.Levels()) {
                foreach (var p in policies) {
                    List<SimResult> results = Seeds.Select(seed => BalanceSim.Run(level, TestAssets.Tuning(), p.Policy, seed, p.IgnoreLimits)).ToList();
                    string losses = string.Join(", ", results.Where(r => r.Outcome != RunOutcome.Won)
                        .GroupBy(r => r.Outcome).Select(g => $"{g.Key} {g.Count()}"));
                    report.AppendLine($"| {level.Number} | {p.Name} | {results.Count(r => r.Outcome == RunOutcome.Won)} | " +
                        $"{results.Average(r => r.TimeLeft):0.0} | {results.Average(r => r.Wetness):0} | " +
                        $"{results.Average(r => r.Embarrassment):0} | {results.Average(r => r.Stars):0.0} | {losses} |");
                }
            }

            Directory.CreateDirectory("Logs");
            File.WriteAllText("Logs/balance-report.md", report.ToString());
            TestContext.WriteLine(report.ToString());
        }
    }
}
