using ItRained.UI;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>Level 1's hints (phase 2 plan, task 8): one test per row of the table, and the order rules.</summary>
    public sealed class HintSequencerTests {
        private static HintSequencer Hints() => new HintSequencer(throttleDoneSpeed: 3f, outwardDoneLane: 1);

        private static void Ride(HintSequencer hints, float speed = 0f, int lane = 0, bool atCurb = false,
            bool rain = false, bool coat = false) =>
            hints.Tick(speed, lane, atCurb, rain, coat);

        [Test]
        public void Throttle_ShownAtTheStart_DoneAbove3MetresASecond() {
            HintSequencer hints = Hints();
            Assert.That(hints.Current, Is.EqualTo(HintStep.Throttle));
            Ride(hints, speed: 3f);
            Assert.That(hints.Current, Is.EqualTo(HintStep.Throttle), "3 m/s is not yet more than 3");
            Ride(hints, speed: 3.1f);
            Assert.That(hints.Current, Is.EqualTo(HintStep.ChangeLane));
        }

        [Test]
        public void ChangeLane_ShownAfterThrottle_DoneInLane1() {
            HintSequencer hints = Hints();
            Ride(hints, speed: 5f);
            Assert.That(hints.Current, Is.EqualTo(HintStep.ChangeLane));
            Ride(hints, speed: 5f, lane: 1);
            Assert.That(hints.Current, Is.EqualTo(HintStep.WaitForRain), "nothing to say until the rain");
        }

        [Test]
        public void PullOver_ShownWhenRainComes_DoneStoppedAtTheCurb() {
            HintSequencer hints = Hints();
            Ride(hints, speed: 5f);
            Ride(hints, speed: 5f, lane: 1);
            Ride(hints, speed: 5f, lane: 1, rain: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.PullOver));
            Ride(hints, rain: true, atCurb: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.HoldRaincoat));
        }

        [Test]
        public void HoldRaincoat_ShownStoppedAtTheCurb_DoneWhenWorn() {
            HintSequencer hints = Hints();
            Ride(hints, speed: 5f);
            Ride(hints, speed: 5f, lane: 1);
            Ride(hints, rain: true, atCurb: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.HoldRaincoat));
            Ride(hints, rain: true, atCurb: true, coat: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.BackToSpeed));
        }

        [Test]
        public void BackToSpeed_ShownWhenTheCoatIsOn_DoneInLane1() {
            HintSequencer hints = Hints();
            Ride(hints, speed: 5f);
            Ride(hints, speed: 5f, lane: 1);
            Ride(hints, rain: true, atCurb: true, coat: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.BackToSpeed));
            Ride(hints, speed: 5f, lane: 1, rain: true, coat: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.Done));
        }

        [Test]
        public void ADoneStepIsNeverShownAgain() {
            HintSequencer hints = Hints();
            Ride(hints, speed: 5f);
            Ride(hints, speed: 0f);
            Assert.That(hints.Current, Is.EqualTo(HintStep.ChangeLane), "slowing down does not bring the throttle hint back");
            Ride(hints, speed: 5f, lane: 1);
            Ride(hints, speed: 5f, lane: 0);
            Assert.That(hints.Current, Is.EqualTo(HintStep.WaitForRain));
        }

        [Test]
        public void DoingTheActionEarly_SkipsTheStep() {
            HintSequencer hints = Hints();
            Ride(hints, speed: 5f, lane: 1);   // already in lane 1 when the throttle is learnt
            Assert.That(hints.Current, Is.EqualTo(HintStep.WaitForRain));
        }

        [Test]
        public void RainBeforeTheLessonsEnd_GoesStraightToPullOver() {
            HintSequencer hints = Hints();
            Ride(hints, rain: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.PullOver));
        }

        [Test]
        public void RidingOffWithoutTheCoat_AsksToPullOverAgain() {
            HintSequencer hints = Hints();
            Ride(hints, rain: true, atCurb: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.HoldRaincoat));
            Ride(hints, speed: 5f, rain: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.PullOver));
        }

        [Test]
        public void CoatOnEarly_SkipsToBackToSpeed() {
            HintSequencer hints = Hints();
            Ride(hints, rain: true, coat: true);
            Assert.That(hints.Current, Is.EqualTo(HintStep.BackToSpeed));
        }
    }
}
