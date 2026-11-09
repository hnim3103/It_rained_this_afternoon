using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class SplashesTests {
        private static Splashes Splashes() => new Splashes(minWetness: 0.5f, perSpeed: 2f, range: 40f);

        [Test]
        public void DampRoad_NoSplash() => Assert.That(Splashes().PerSecond(0.5f, 10f, 5f), Is.EqualTo(0f));

        [Test]
        public void SoakedRoad_SplashesWithSpeed() {
            Assert.That(Splashes().PerSecond(1f, 10f, 5f), Is.EqualTo(20f));
            Assert.That(Splashes().PerSecond(1f, 5f, 5f), Is.EqualTo(10f));
        }

        [Test]
        public void HalfWayToSoaked_HalfTheSpray() => Assert.That(Splashes().PerSecond(0.75f, 10f, 5f), Is.EqualTo(10f).Within(1e-4f));

        [Test]
        public void StandingStill_NoSplash() => Assert.That(Splashes().PerSecond(1f, 0f, 5f), Is.EqualTo(0f));

        [Test]
        public void FarAway_NoSplash() {
            Assert.That(Splashes().PerSecond(1f, 10f, 41f), Is.EqualTo(0f), "ahead");
            Assert.That(Splashes().PerSecond(1f, 10f, -41f), Is.EqualTo(0f), "behind: the mirrors see it, but not that far");
        }
    }
}
