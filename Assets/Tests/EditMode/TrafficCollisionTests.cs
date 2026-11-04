using ItRained.Player;
using ItRained.Traffic;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class TrafficCollisionTests {
        private const float BikeLength = 2f;
        private const float BikeWidth = 0.3f;    // lanes
        private const float CarLength = 4.5f;
        private const float CarWidth = 0.6f;
        private const float BusLength = 10f;
        private const float BusWidth = 0.8f;

        private static LaneBody Bike(float lane, float z) => new LaneBody(lane, z, BikeLength, BikeWidth);
        private static LaneBody Car(float lane, float z) => new LaneBody(lane, z, CarLength, CarWidth);
        private static LaneBody Bus(float lane, float z) => new LaneBody(lane, z, BusLength, BusWidth);

        [Test]
        public void SameLaneOverlappingZ_Collides() {
            Assert.That(TrafficCollision.Overlaps(Bike(1f, 100f), Car(1f, 101f)), Is.True);
        }

        [Test]
        public void SameLaneWithAGap_DoesNotCollide() {
            Assert.That(TrafficCollision.Overlaps(Bike(1f, 100f), Car(1f, 106f)), Is.False);   // car rear at 101.5
        }

        [Test]
        public void Overlaps_IsSymmetric() {
            Assert.That(TrafficCollision.Overlaps(Car(1f, 101f), Bike(1f, 100f)), Is.True);
            Assert.That(TrafficCollision.Overlaps(Car(1f, 106f), Bike(1f, 100f)), Is.False);
        }

        [Test]
        public void NeighbouringLanes_DoNotCollide() {
            Assert.That(TrafficCollision.Overlaps(Car(0f, 100f), Car(1f, 100f)), Is.False);
        }

        // A car is 1.8 m wide and the bike 0.9 m: on the line between two lanes the bike clears each car by 0.6 m.
        [Test]
        public void ABikeOnTheLaneLine_SlipsBetweenTwoCars() {
            LaneBody bike = Bike(0.5f, 100f);
            Assert.That(TrafficCollision.Overlaps(bike, Car(0f, 100f)), Is.False);
            Assert.That(TrafficCollision.Overlaps(bike, Car(1f, 100f)), Is.False);
        }

        [Test]
        public void ABikeOnTheLaneLine_HitsABusInEitherLane() {
            LaneBody bike = Bike(0.5f, 100f);
            Assert.That(TrafficCollision.Overlaps(bike, Bus(0f, 100f)), Is.True);
            Assert.That(TrafficCollision.Overlaps(bike, Bus(1f, 100f)), Is.True);
        }

        [Test]
        public void ABusIsTenMetresLong() {   // the bike's front just behind the bus's rear, then just past it
            Assert.That(TrafficCollision.Overlaps(Bike(1f, 100f - 9.9f), Bus(1f, 100f)), Is.True);
            Assert.That(TrafficCollision.Overlaps(Bike(1f, 100f - 10.1f), Bus(1f, 100f)), Is.False);
        }

        [Test]
        public void SteeringIntoAVehicle_CrashesOnce() {   // immunity covers the overlap that follows the first hit
            var bike = new BikeMotion(new BikeTuning(), 1f);
            for (int i = 0; i < 300; i++) {
                bike.Tick(0.02f, true, false, 0f);   // up to speed in lane 1
            }
            int crashes = 0;
            for (int frame = 0; frame < 40; frame++) {   // 0.8 s of overlap, inside the 1 s of immunity
                bike.Tick(0.02f, true, false, 0f);
                LaneBody car = Car(1f, bike.Distance + 1f);
                if (TrafficCollision.Overlaps(Bike(bike.LanePosition, bike.Distance), car) && bike.Crash()) {
                    crashes++;
                }
            }
            Assert.That(crashes, Is.EqualTo(1));
        }
    }
}
