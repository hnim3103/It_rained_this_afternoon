using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class RoadWetnessTests {
        private static RoadWetness Road() => new RoadWetness(wetTime: 5f, dryTime: 20f);

        private static void Tick(RoadWetness road, float seconds, bool raining) {
            for (int i = 0; i < (int)(seconds / 0.1f + 0.5f); i++) {
                road.Tick(0.1f, raining);
            }
        }

        [Test]
        public void StartsDry() => Assert.That(Road().Value, Is.EqualTo(0f));

        [Test]
        public void Rain_WetsTheRoadInWetTime() {
            RoadWetness road = Road();
            Tick(road, 2.5f, raining: true);
            Assert.That(road.Value, Is.EqualTo(0.5f).Within(1e-4f));
            Tick(road, 2.5f, raining: true);
            Assert.That(road.Value, Is.EqualTo(1f).Within(1e-4f));
            Tick(road, 10f, raining: true);
            Assert.That(road.Value, Is.EqualTo(1f), "never wetter than wet");
        }

        [Test]
        public void NoRain_DriesTheRoadInDryTime() {
            RoadWetness road = Road();
            Tick(road, 5f, raining: true);
            Tick(road, 10f, raining: false);
            Assert.That(road.Value, Is.EqualTo(0.5f).Within(1e-4f));
            Tick(road, 10f, raining: false);
            Assert.That(road.Value, Is.EqualTo(0f).Within(1e-4f));
            Tick(road, 10f, raining: false);
            Assert.That(road.Value, Is.EqualTo(0f), "never drier than dry");
        }

        [Test]
        public void Reset_DriesAtOnce() {
            RoadWetness road = Road();
            Tick(road, 5f, raining: true);
            road.Reset();
            Assert.That(road.Value, Is.EqualTo(0f));
        }
    }
}
