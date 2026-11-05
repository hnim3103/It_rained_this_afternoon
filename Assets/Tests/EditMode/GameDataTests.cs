using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class GameDataTests {
        [Test]
        public void BikeTuning_DefaultsMatchTheGdd() {
            var bike = new BikeTuning();
            Assert.That(bike.LaneMaxSpeed(0), Is.EqualTo(7f));
            Assert.That(bike.LaneMaxSpeed(1), Is.EqualTo(11f));
            Assert.That(bike.LaneMaxSpeed(2), Is.EqualTo(16f));
            Assert.That(bike.LaneDeceleration, Is.EqualTo(6f));
            Assert.That(bike.StopSpeed, Is.EqualTo(0.5f));
            Assert.That(bike.CrashSpeedFactor, Is.EqualTo(0.15f));
            Assert.That(bike.CrashControlLoss, Is.EqualTo(1f));
            Assert.That(bike.CrashImmunity, Is.EqualTo(1f));
        }

        [Test]
        public void BikeTuning_DefaultsMatchTheDevelopmentPlan() {
            var bike = new BikeTuning();
            Assert.That(bike.Acceleration, Is.EqualTo(3f));
            Assert.That(bike.Braking, Is.EqualTo(8f));
            Assert.That(bike.Coasting, Is.EqualTo(1f));
            Assert.That(bike.TurnRate, Is.EqualTo(60f));
            Assert.That(bike.ReturnRate, Is.EqualTo(90f));
            Assert.That(bike.MaxHeading, Is.EqualTo(20f));
            Assert.That(bike.LaneWidth, Is.EqualTo(3f));
            Assert.That(bike.MinLanePosition, Is.EqualTo(-0.42f));   // bike side (0.35 m) touches the curb at x = 4.6
            Assert.That(bike.MaxLanePosition, Is.EqualTo(2.42f));
            Assert.That(bike.EdgeEaseZone, Is.EqualTo(0.3f));
        }

        [TestCase(WeatherLevel.Clear, 0f, 0f)]
        [TestCase(WeatherLevel.Drizzle, 1.5f, 0.045f)]   // coated: a 3 % leak instead of the GDD's 8 % (development plan §0)
        [TestCase(WeatherLevel.Rain, 4f, 0.12f)]
        [TestCase(WeatherLevel.Downpour, 9f, 0.27f)]
        public void WetPerSecond_AtAStandstill_MatchesTheGddTable(WeatherLevel weather, float bare, float coated) {
            var status = new StatusTuning();
            Assert.That(status.WetPerSecond(weather, 0f, false), Is.EqualTo(bare).Within(1e-4f));
            Assert.That(status.WetPerSecond(weather, 0f, true), Is.EqualTo(coated).Within(1e-4f));
        }

        [Test]
        public void WetPerSecond_InADownpourAt16MetresPerSecond_Is14_76() {   // GDD §3: "khoảng 14,8/giây"
            Assert.That(new StatusTuning().WetPerSecond(WeatherLevel.Downpour, 16f, false), Is.EqualTo(14.76f).Within(1e-3f));
        }

        [TestCase(WeatherLevel.Clear, 3f)]
        [TestCase(WeatherLevel.Drizzle, 0.4f)]
        [TestCase(WeatherLevel.Rain, 0f)]
        [TestCase(WeatherLevel.Downpour, 0f)]
        public void EmbarrassmentPerSecond_MatchesTheGddTable_AndNeedsTheCoat(WeatherLevel weather, float coated) {
            var status = new StatusTuning();
            Assert.That(status.EmbarrassmentPerSecond(weather, true), Is.EqualTo(coated).Within(1e-4f));
            Assert.That(status.EmbarrassmentPerSecond(weather, false), Is.EqualTo(0f));
        }

        [Test]
        public void RaincoatTuning_DefaultsMatchTheGdd() {
            var raincoat = new RaincoatTuning();
            Assert.That(raincoat.PutOnTime, Is.EqualTo(4f));
            Assert.That(raincoat.TakeOffTime, Is.EqualTo(2f));
            Assert.That(raincoat.CurbReach, Is.EqualTo(0.75f));   // m from the bike's side; the curb lane's centre is 1.26 m out
        }

        [Test]
        public void StarTuning_DefaultsMatchTheGdd() {
            var stars = new StarTuning();
            Assert.That(stars.TimeShare, Is.EqualTo(0.2f));
            Assert.That(stars.StatShare, Is.EqualTo(0.5f));
        }

        [Test]
        public void FloatRange_RollsInsideTheRange_AndRepeatsWithTheSameSeed() {
            var range = new FloatRange(10f, 20f);
            var first = new System.Random(7);
            var second = new System.Random(7);
            for (int i = 0; i < 1000; i++) {
                float value = range.Roll(first);
                Assert.That(value, Is.InRange(10f, 20f));
                Assert.That(range.Roll(second), Is.EqualTo(value));
            }
        }

        [Test]
        public void WeatherSettings_GiveClearNoRainWeight() {
            Assert.That(new WeatherSettings().RainWeight(WeatherLevel.Clear), Is.EqualTo(0f));
        }
    }
}
