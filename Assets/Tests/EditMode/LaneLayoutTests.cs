using ItRained.Core;
using ItRained.Player;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class LaneLayoutTests {
        [TestCase(0f, 3f)]
        [TestCase(1f, 0f)]
        [TestCase(2f, -3f)]
        [TestCase(0.5f, 1.5f)]
        public void X_PlacesLanesFromTheCurbOutward(float lanePosition, float x) {
            Assert.That(LaneLayout.X(lanePosition, new BikeTuning()), Is.EqualTo(x).Within(1e-5f));
        }

        [Test]
        public void TheCurbIsRightOfLane0() {
            Assert.That(new RoadTuning().CurbX, Is.GreaterThan(LaneLayout.X(0f, new BikeTuning())));
        }

        [Test]
        public void RoadTuning_DefaultsMatchThePlan() {
            Assert.That(new RoadTuning().CurbX, Is.EqualTo(4.6f));
        }

        [Test]
        public void GameTuning_HasRoadTuning() {
            Assert.That(TestAssets.Tuning().Road, Is.Not.Null);
        }
    }
}
