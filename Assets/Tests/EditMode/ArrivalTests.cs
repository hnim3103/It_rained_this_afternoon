using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>Reaching the destination: the Arriving state, auto-parking at the curb, and which reaction plays.</summary>
    public sealed class ArrivalTests {
        private const float Frame = 0.02f;

        private static SessionFlow PlayingFlow() {
            var flow = new SessionFlow(new SessionTuning());
            flow.Start();
            flow.Tick(10f);
            Assume.That(flow.State, Is.EqualTo(SessionState.Playing));
            return flow;
        }

        [Test]
        public void Arrive_FromPlaying_GoesToArriving_AndTimeKeepsRunning() {
            SessionFlow flow = PlayingFlow();
            flow.Arrive();
            Assert.That(flow.State, Is.EqualTo(SessionState.Arriving));
            Assert.That(flow.Tick(0.5f), Is.EqualTo(0.5f), "the parking and the scene still play");
        }

        [Test]
        public void Arriving_CannotBePaused_AndFinishShowsTheResult() {
            SessionFlow flow = PlayingFlow();
            flow.Arrive();
            flow.TogglePause();
            Assert.That(flow.State, Is.EqualTo(SessionState.Arriving));
            flow.Finish();
            Assert.That(flow.State, Is.EqualTo(SessionState.Result));
        }

        [Test]
        public void Arrive_OnlyFromPlaying() {
            var flow = new SessionFlow(new SessionTuning());
            flow.Arrive();
            Assert.That(flow.State, Is.EqualTo(SessionState.Intro));
        }

        [Test]
        public void Restart_DuringArriving_StartsTheCountdown() {
            SessionFlow flow = PlayingFlow();
            flow.Arrive();
            flow.Restart();
            Assert.That(flow.State, Is.EqualTo(SessionState.Countdown));
        }

        [Test]
        public void NewSessionTuning_ParksTwentyFiveMetresPastTheLine() {
            Assert.That(new SessionTuning().ParkDistance, Is.EqualTo(25f));
        }

        [TestCase(0f, 16f)]    // curb lane, flat out
        [TestCase(1f, 16f)]    // middle lane
        [TestCase(2f, 16f)]    // outer lane: must cross two lanes and still stop on the spot
        [TestCase(2f, 4f)]     // crawling in the outer lane
        [TestCase(0f, 0f)]     // already stopped short of the spot
        public void AutoPark_StopsAtTheCurbOnTheSpot(float lane, float speed) {
            var tuning = new BikeTuning();
            var bike = new BikeMotion(tuning, lane);
            Ride(bike, speed);
            float spot = bike.Distance + 25f;
            var park = new AutoPark(tuning);
            float time = 0f;
            for (; time < 8f && !park.IsParked(bike, spot); time += Frame) {
                RideCommands commands = park.Commands(bike, spot);
                Assert.That(commands.Steer, Is.LessThanOrEqualTo(0f), "never steers away from the curb");
                bike.Tick(Frame, commands.Throttle, commands.Brake, commands.Steer);
            }
            Assert.That(park.IsParked(bike, spot), Is.True, $"parked within 8 s (bike at {bike.Distance - spot:+0.0;-0.0} m, {bike.DistanceToCurb:0.00} m from the curb, {bike.Speed:0.0} m/s)");
            Assert.That(bike.Distance, Is.EqualTo(spot).Within(2f));
            Assert.That(bike.DistanceToCurb, Is.LessThan(AutoPark.CurbGap + 0.05f));
        }

        // Gets the bike up to a speed in its lane without steering.
        private static void Ride(BikeMotion bike, float speed) {
            for (float t = 0f; t < 30f && bike.Speed < speed; t += Frame) {
                bike.Tick(Frame, true, false, 0f);
            }
        }

        [TestCase(RunOutcome.Won, ArrivalScene.Victory)]
        [TestCase(RunOutcome.Late, ArrivalScene.Late)]
        [TestCase(RunOutcome.Soaked, ArrivalScene.Soaked)]
        [TestCase(RunOutcome.Embarressed, ArrivalScene.Embarrassed)]
        public void EveryOutcome_HasItsScene(RunOutcome outcome, ArrivalScene scene) {   // story_plan.md §7
            Assert.That(ArrivalScenes.For(outcome), Is.EqualTo(scene));
        }

        [Test]
        public void OnlyVictory_ArrivesWithoutAFade() {
            Assert.That(ArrivalScenes.Fades(ArrivalScene.Victory), Is.False);
            Assert.That(ArrivalScenes.Fades(ArrivalScene.Late), Is.True);
            Assert.That(ArrivalScenes.Fades(ArrivalScene.Soaked), Is.True);
            Assert.That(ArrivalScenes.Fades(ArrivalScene.Embarrassed), Is.True);
        }

        [Test]
        public void PlaceAt_PutsTheBikeOnTheCurbLane_AtTheGivenDistanceAndSpeed() {   // a loss moves the bike before the spot
            var bike = new BikeMotion(new BikeTuning(), 2f);
            bike.PlaceAt(500f, 6f);
            Assert.That(bike.Distance, Is.EqualTo(500f));
            Assert.That(bike.Speed, Is.EqualTo(6f));
            Assert.That(bike.LanePosition, Is.Zero);
            Assert.That(bike.Heading, Is.Zero, "straight along the road");
        }
    }
}
