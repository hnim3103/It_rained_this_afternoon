using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class LevelRunTests {
        private static StatusMeter Dry() => new StatusMeter(new StatusTuning(), 70f, 60f);

        private static StatusMeter Soaked() {
            var meter = new StatusMeter(new StatusTuning(), 40f, 60f);
            meter.Tick(10f, WeatherLevel.Downpour, 0f, 0f);       // 90 ≥ 40
            return meter;
        }

        private static StatusMeter SoakedAndEmbarrassed() {
            var meter = new StatusMeter(new StatusTuning(), 40f, 25f);
            meter.Tick(10f, WeatherLevel.Downpour, 0f, 0f);
            meter.Tick(10f, WeatherLevel.Clear, 0f, 1f);           // 30 ≥ 25
            return meter;
        }

        [Test]
        public void ReachingTheDistanceInTime_Wins() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(60f, 800f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Won));
            Assert.That(run.TimeLeft, Is.EqualTo(60f));
        }

        [Test]
        public void RunningOutOfTime_IsLate() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(120f, 799f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Late));
        }

        [Test]
        public void ALimitReachedOnTheFinishLine_StillLoses() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(60f, 800f, Soaked());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Soaked));
        }

        [Test]
        public void WetnessIsCheckedBeforeEmbarrassment() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(1f, 10f, SoakedAndEmbarrassed());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Soaked));
        }

        [Test]
        public void FinishingAsTheTimeRunsOut_Wins() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(120f, 800f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Won));
        }

        [Test]
        public void TheOutcomeIsFinal() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(120f, 100f, Dry());
            run.Tick(1f, 800f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Late));
        }

        [Test]
        public void Stars_AreZeroUntilWon_ThenCounted() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(10f, 100f, Dry());
            Assert.That(run.Stars, Is.EqualTo(0));
            run.Tick(50f, 800f, Dry());
            Assert.That(run.Stars, Is.EqualTo(3));
        }

        [Test]
        public void ARunThatCannotBeLost_IgnoresLimitsAndClock_UntilTheFinish() {   // the Fun Race
            var run = new LevelRun(800f, 60f, new StarTuning(), canLose: false);
            run.Tick(90f, 700f, SoakedAndEmbarrassed());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Playing));
            Assert.That(run.TimeLeft, Is.EqualTo(0f));
            run.Tick(1f, 800f, SoakedAndEmbarrassed());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Won));
            Assert.That(run.Stars, Is.EqualTo(1), "finished, out of time, wet");
        }

        [Test]
        public void TickZero_ChangesNothing() {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(0f, 0f, Dry());
            Assert.That(run.TimeLeft, Is.EqualTo(120f));
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Playing));
        }

        [TestCase(30f, 30f, 20f, 3)]      // 25 % of the time left, both stats under half
        [TestCase(24f, 30f, 20f, 3)]      // exactly 20 % still earns the star
        [TestCase(23.9f, 30f, 20f, 2)]
        [TestCase(30f, 35f, 20f, 2)]      // wetness exactly half of 70 is not below half
        [TestCase(30f, 30f, 30f, 2)]      // embarrassment exactly half of 60 is not below half
        [TestCase(10f, 50f, 40f, 1)]
        public void StarRating_FollowsGddSection5_6(float timeLeft, float wetness, float embarrassment, int stars) {
            Assert.That(StarRating.Count(timeLeft, 120f, wetness, 70f, embarrassment, 60f, new StarTuning()), Is.EqualTo(stars));
        }
    }
}
