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
            Assert.That(new SessionTuning().ArrivalTime, Is.EqualTo(6f));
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

        [Test]
        public void Reaction_CoatOnInDryWeather_IsTheEmbarrassingOne() {
            Assert.That(ArrivalReactions.Pick(coatWorn: true, WeatherLevel.Clear, wetness: 10f, wetLimit: 70f, wetShare: 0.5f),
                Is.EqualTo(ArrivalReaction.Coated));
        }

        [Test]
        public void Reaction_CoatOnInTheRain_IsNotEmbarrassing() {
            Assert.That(ArrivalReactions.Pick(true, WeatherLevel.Rain, 10f, 70f, 0.5f), Is.EqualTo(ArrivalReaction.Perfect));
        }

        [Test]
        public void Reaction_WetPastHalfTheLimit_IsTheWetOne() {
            Assert.That(ArrivalReactions.Pick(false, WeatherLevel.Clear, 35f, 70f, 0.5f), Is.EqualTo(ArrivalReaction.Wet));
            Assert.That(ArrivalReactions.Pick(false, WeatherLevel.Clear, 34f, 70f, 0.5f), Is.EqualTo(ArrivalReaction.Perfect));
        }

        [Test]
        public void Reaction_CoatedBeatsWet() {
            Assert.That(ArrivalReactions.Pick(true, WeatherLevel.Clear, 60f, 70f, 0.5f), Is.EqualTo(ArrivalReaction.Coated));
        }
    }
}
