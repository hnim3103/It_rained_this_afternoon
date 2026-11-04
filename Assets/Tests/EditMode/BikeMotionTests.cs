using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class BikeMotionTests {
        private const float Dt = 0.02f;

        private static void Ride(BikeMotion bike, float seconds, bool throttle = false, bool brake = false, float steer = 0f) {
            int steps = Mathf.RoundToInt(seconds / Dt);
            for (int i = 0; i < steps; i++) {
                bike.Tick(Dt, throttle, brake, steer);
            }
        }

        private static BikeMotion AtLaneMax(float lanePosition) {
            var bike = new BikeMotion(new BikeTuning(), lanePosition);
            Ride(bike, 10f, throttle: true);
            return bike;
        }

        [TestCase(0f, 7f)]
        [TestCase(1f, 11f)]
        [TestCase(2f, 16f)]
        public void Throttle_ReachesTheLaneMax_AndStaysThere(float lanePosition, float max) {
            Assert.That(AtLaneMax(lanePosition).Speed, Is.EqualTo(max).Within(1e-3f));
        }

        [TestCase(1.4f, 1)]
        [TestCase(1.6f, 2)]
        [TestCase(-0.3f, 0)]
        [TestCase(2.3f, 2)]
        public void Lane_IsTheLaneUnderTheBikesCentre(float lanePosition, int lane) {
            Assert.That(new BikeMotion(new BikeTuning(), lanePosition).Lane, Is.EqualTo(lane));
        }

        [Test]
        public void TopSpeed_FollowsTheLaneUnderTheBike_EvenAcrossALine() {
            Assert.That(AtLaneMax(1.6f).Speed, Is.EqualTo(16f).Within(1e-3f));
            Assert.That(AtLaneMax(1.4f).Speed, Is.EqualTo(11f).Within(1e-3f));
        }

        [Test]
        public void HoldingASteer_TurnsTheBikeAt60DegreesPerSecond_UpTo20() {
            var bike = AtLaneMax(0f);   // from the curb lane, 1.1 s of turning stays clear of the median's easing zone
            Ride(bike, 0.1f, throttle: true, steer: +1f);
            Assert.That(bike.Heading, Is.EqualTo(6f).Within(0.01f));
            Ride(bike, 1f, throttle: true, steer: +1f);
            Assert.That(bike.Heading, Is.EqualTo(20f).Within(1e-4f));
        }

        [Test]
        public void ReleasingTheKey_StraightensTheBikeAt90DegreesPerSecond() {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.5f, throttle: true, steer: -1f);            // heading −20
            Ride(bike, 0.1f, throttle: true);
            Assert.That(bike.Heading, Is.EqualTo(-11f).Within(0.01f));
            Ride(bike, 0.2f, throttle: true);
            Assert.That(bike.Heading, Is.EqualTo(0f));
        }

        [Test]
        public void SidewaysSpeed_IsTheForwardSpeedAlongTheHeading() {
            var bike = AtLaneMax(1f);                                // 11 m/s
            Ride(bike, 0.5f, throttle: true, steer: +1f);            // heading 20°, still in lane 1
            float expected = 11f * Mathf.Sin(20f * Mathf.Deg2Rad) / 3f;   // lanes per second, lane width 3 m
            Assert.That(bike.LateralSpeed, Is.EqualTo(expected).Within(0.02f));
        }

        [Test]
        public void AStoppedBike_DoesNotDrift() {
            var bike = new BikeMotion(new BikeTuning(), 1f);
            Ride(bike, 1f, steer: +1f);
            Assert.That(bike.LanePosition, Is.EqualTo(1f));
        }

        [Test]
        public void TheBikeGoesStraightWhereverItStraightens_NoSnappingToLanes() {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.3f, throttle: true, steer: +1f);
            Ride(bike, 1f, throttle: true);                          // straightened by now
            float settled = bike.LanePosition;
            Ride(bike, 1f, throttle: true);
            Assert.That(bike.LanePosition, Is.EqualTo(settled).Within(1e-4f));
            Assert.That(settled, Is.GreaterThan(1.05f).And.LessThan(1.95f));
        }

        [Test]
        public void Steering_StopsAtTheEdgesOfTheRoad() {
            var tuning = new BikeTuning();
            var bike = AtLaneMax(2f);
            Ride(bike, 3f, throttle: true, steer: +1f);
            Assert.That(bike.LanePosition, Is.EqualTo(tuning.MaxLanePosition).Within(1e-3f));
            Ride(bike, 8f, throttle: true, steer: -1f);
            Assert.That(bike.LanePosition, Is.EqualTo(tuning.MinLanePosition).Within(1e-3f));
        }

        [TestCase(+1f, 2f)]    // into the median from the outer lane
        [TestCase(-1f, 0f)]    // into the curb from the curb lane
        public void HoldingIntoAnEdge_EasesTheHeadingOff_NeverSnaps(float steer, float lane) {
            var bike = AtLaneMax(lane);
            float previous = bike.Heading;
            float largestStep = 0f;
            for (int i = 0; i < 400; i++) {
                bike.Tick(Dt, true, false, steer);
                largestStep = Mathf.Max(largestStep, Mathf.Abs(bike.Heading - previous));
                previous = bike.Heading;
            }
            Assert.That(largestStep, Is.LessThanOrEqualTo(5f), "degrees in one step; the old clamp snapped up to 20°");
            Assert.That(bike.Heading, Is.EqualTo(0f).Within(0.5f), "straight along the edge");
        }

        [Test]
        public void SteeringAwayFromAnEdge_TurnsAtTheFullRate() {
            var bike = AtLaneMax(2f);
            Ride(bike, 3f, throttle: true, steer: +1f);     // pinned against the median
            Ride(bike, 0.2f, throttle: true, steer: -1f);
            Assert.That(bike.Heading, Is.EqualTo(-12f).Within(0.5f));   // 60°/s × 0.2 s
        }

        [Test]
        public void TheEdgeEasing_LeavesTheLaneCentresAlone() {
            var tuning = new BikeTuning();
            Assert.That(tuning.MinLanePosition + tuning.EdgeEaseZone, Is.LessThan(0f));
            Assert.That(tuning.MaxLanePosition - tuning.EdgeEaseZone, Is.GreaterThan(BikeTuning.LaneCount - 1f));
        }

        [Test]
        public void EnteringASlowerLane_SlowsAt6MetresPerSecondSquared() {
            var bike = AtLaneMax(2f);
            while (bike.Lane == 2) {
                bike.Tick(Dt, true, false, -1f);
            }
            float entered = bike.Speed;
            Ride(bike, 0.5f, throttle: true);
            Assert.That(bike.Speed, Is.EqualTo(entered - 3f).Within(0.05f));
            Ride(bike, 2f, throttle: true);
            Assert.That(bike.Speed, Is.EqualTo(11f).Within(1e-3f));
        }

        [Test]
        public void Brake_StopsFromTheOuterLaneMaxInUnder2Seconds() {   // (16 − 0.5) / 8 = 1.94 s
            var bike = AtLaneMax(2f);
            Ride(bike, 1.9f, brake: true);
            Assert.That(bike.IsStopped, Is.False);
            Ride(bike, 0.1f, brake: true);
            Assert.That(bike.IsStopped, Is.True);
        }

        [Test]
        public void OuterLaneToAStopAtTheCurb_TakesAtMost3Seconds() {   // + 4 s of raincoat ≈ 7 s (GDD §5.1: 6–7 s)
            var bike = AtLaneMax(2f);
            var raincoat = new RaincoatChange(new RaincoatTuning());
            float elapsed = 0f;
            while (!raincoat.CanChange(bike) && elapsed < 6f) {
                bool nearCurb = raincoat.IsNearCurb(bike);
                bike.Tick(Dt, false, nearCurb, nearCurb ? 0f : -1f);   // steer in first, then brake
                elapsed += Dt;
            }
            Assert.That(elapsed, Is.LessThanOrEqualTo(3f));   // if this fails, tune TurnRate / MaxHeading / CurbReach, not the bound
        }

        [Test]
        public void DistanceToCurb_IsMetresFromTheBikesSideToTheCurb() {
            var tuning = new BikeTuning();
            Assert.That(new BikeMotion(tuning, tuning.MinLanePosition).DistanceToCurb, Is.EqualTo(0f).Within(1e-5f));
            Assert.That(new BikeMotion(tuning, 0f).DistanceToCurb, Is.EqualTo(-tuning.MinLanePosition * tuning.LaneWidth).Within(1e-5f));
        }

        [Test]
        public void ThrottleAndBrakeTogether_Brake() {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.5f, throttle: true, brake: true);
            Assert.That(bike.Speed, Is.EqualTo(7f).Within(0.05f));
        }

        [Test]
        public void AAndDTogether_GoStraight() {
            var bike = AtLaneMax(1f);
            Ride(bike, 1f, throttle: true, steer: 0f);   // the input layer sums A (+1) and D (−1) to 0
            Assert.That(bike.Heading, Is.EqualTo(0f));
            Assert.That(bike.LanePosition, Is.EqualTo(1f));
        }

        [Test]
        public void Crash_Keeps15PercentOfTheSpeed_AndTakesControlAwayFor1Second() {
            var bike = AtLaneMax(2f);
            Assert.That(bike.Crash(), Is.True);
            Assert.That(bike.Speed, Is.EqualTo(2.4f).Within(1e-3f));
            Ride(bike, 0.96f, throttle: true, steer: -1f);
            Assert.That(bike.HasControl, Is.False);
            Assert.That(bike.Heading, Is.EqualTo(0f));                 // steering ignored
            Assert.That(bike.Speed, Is.LessThan(2.4f));                 // throttle ignored, coasting
            Ride(bike, 0.06f, throttle: true);
            Assert.That(bike.HasControl, Is.True);
        }

        [Test]
        public void Crash_IsIgnoredDuringTheImmunitySecond() {
            var bike = AtLaneMax(2f);
            bike.Crash();
            Ride(bike, 0.5f);
            float speed = bike.Speed;
            Assert.That(bike.Crash(), Is.False);
            Assert.That(bike.Speed, Is.EqualTo(speed));
            Ride(bike, 0.56f);
            Assert.That(bike.Crash(), Is.True);
        }

        [Test]
        public void Locked_DoesNotMove() {
            var bike = new BikeMotion(new BikeTuning(), 0f) { IsLocked = true };
            Ride(bike, 1f, throttle: true, steer: 1f);
            Assert.That(bike.Speed, Is.EqualTo(0f));
            Assert.That(bike.Distance, Is.EqualTo(0f));
            Assert.That(bike.LanePosition, Is.EqualTo(0f));
        }

        [Test]
        public void Distance_IsSpeedTimesTime_WhenGoingStraight() {
            var bike = AtLaneMax(0f);
            float start = bike.Distance;
            Ride(bike, 10f, throttle: true);
            Assert.That(bike.Distance - start, Is.EqualTo(70f).Within(0.1f));
        }

        [Test]
        public void LargeStep_DoesNotOvershootTheLaneCap() {
            var bike = AtLaneMax(2f);
            bike.Tick(5f, true, false, -1f);          // steers all the way to the curb lane in one call
            Assert.That(bike.Lane, Is.EqualTo(0));
            Assert.That(bike.Speed, Is.EqualTo(7f).Within(1e-3f));
        }

        [Test]
        public void TickZero_ChangesNothing() {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.1f, throttle: true, steer: 1f);
            float speed = bike.Speed, distance = bike.Distance, heading = bike.Heading, lane = bike.LanePosition;
            bike.Tick(0f, true, false, 1f);
            Assert.That(bike.Speed, Is.EqualTo(speed));
            Assert.That(bike.Distance, Is.EqualTo(distance));
            Assert.That(bike.Heading, Is.EqualTo(heading));
            Assert.That(bike.LanePosition, Is.EqualTo(lane));
        }
    }
}
