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

        [Test, Ignore("Levels 3-4: the middle lane alone arrives 7-9 s early - development_plan.md §6.1")]
        public void MiddleLaneNoStops_IsLateFromLevel3() {   // GDD §6, on time alone
            foreach (LevelConfig level in TestAssets.Levels().Where(level => level.Number >= 3)) {
                var outcomes = Seeds.Select(seed =>
                    BalanceSim.Run(level, TestAssets.Tuning(), RiderPolicies.MiddleLaneNoStops, seed, ignoreLimits: true).Outcome);
                Assert.That(outcomes, Has.None.EqualTo(RunOutcome.Won), $"Level {level.Number}");
            }
        }

        [Test, Ignore("Levels 2-7: wetness never dries and the coat leaks, so a careful rider is soaked by the second rain - development_plan.md §6.4")]
        public void ACarefulRider_WinsEveryLevelOnMostSeeds() {
            foreach (LevelConfig level in TestAssets.Levels()) {
                int wins = Seeds.Count(seed =>
                    BalanceSim.Run(level, TestAssets.Tuning(), RiderPolicies.Careful, seed).Outcome == RunOutcome.Won);
                Assert.That(wins, Is.GreaterThanOrEqualTo(12), $"Level {level.Number}: {wins} of 20");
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
