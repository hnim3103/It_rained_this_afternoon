using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>The arrival scene's timing: camera out, the reaction once the bike is parked, then the result.</summary>
    public sealed class ArrivalTimelineTests {
        private const float Frame = 0.02f;

        private static ArrivalTimeline Timeline() => new ArrivalTimeline(new SessionTuning());

        private static void Run(ArrivalTimeline timeline, float seconds, bool parked) {
            for (float t = 0f; t < seconds; t += Frame) {
                timeline.Tick(Frame, parked);
            }
        }

        [Test]
        public void NewSessionTuning_DefaultsMatchThePlan() {
            var tuning = new SessionTuning();
            Assert.That(tuning.ArrivalCameraTime, Is.EqualTo(1.5f));
            Assert.That(tuning.ReactionTime, Is.EqualTo(2.5f));
            Assert.That(tuning.ArrivalTime, Is.EqualTo(6f));
        }

        [Test]
        public void TheCamera_EasesOutOverItsTime() {
            ArrivalTimeline timeline = Timeline();
            Assert.That(timeline.CameraBlend, Is.EqualTo(0f));
            Run(timeline, 0.15f, false);
            Assert.That(timeline.CameraBlend, Is.GreaterThan(0f).And.LessThan(0.1f), "eases in, no jump");
            float last = timeline.CameraBlend;
            for (float t = 0f; t < 1.5f; t += Frame) {
                timeline.Tick(Frame, false);
                Assert.That(timeline.CameraBlend, Is.GreaterThanOrEqualTo(last));
                last = timeline.CameraBlend;
            }
            Assert.That(timeline.CameraBlend, Is.EqualTo(1f));
        }

        [Test]
        public void TheReaction_WaitsForTheBikeToPark() {
            ArrivalTimeline timeline = Timeline();
            Run(timeline, 2f, parked: false);
            Assert.That(timeline.Reacting, Is.False);
            timeline.Tick(Frame, parked: true);
            Assert.That(timeline.Reacting, Is.True);
        }

        [Test]
        public void TheReaction_StartsAnyway_IfParkingTakesTooLong() {   // at ArrivalTime − ReactionTime = 3.5 s
            ArrivalTimeline timeline = Timeline();
            Run(timeline, 3.4f, parked: false);
            Assert.That(timeline.Reacting, Is.False);
            Run(timeline, 0.2f, parked: false);
            Assert.That(timeline.Reacting, Is.True);
        }

        [Test]
        public void TheScene_EndsAfterTheReaction() {
            ArrivalTimeline timeline = Timeline();
            Run(timeline, 2f, parked: true);   // parked at once: the reaction runs 0 → 2.5 s
            Assert.That(timeline.Done, Is.False);
            Run(timeline, 0.6f, parked: true);
            Assert.That(timeline.Done, Is.True);
        }

        [Test]
        public void TheScene_NeverEndsBeforeTheCameraIsOut() {
            var tuning = new SessionTuning();
            ArrivalTimeline timeline = Timeline();
            Run(timeline, tuning.ArrivalCameraTime - 0.1f, parked: true);
            Assert.That(timeline.Done, Is.False);
        }

        [Test]
        public void TheScene_NeverOutlastsTheArrivalTime() {
            ArrivalTimeline timeline = Timeline();
            Run(timeline, 6.05f, parked: false);
            Assert.That(timeline.Done, Is.True);
        }

        [Test]
        public void Skip_EndsTheSceneAtOnce() {
            ArrivalTimeline timeline = Timeline();
            timeline.Tick(Frame, false);
            timeline.Skip();
            Assert.That(timeline.Done, Is.True);
        }
    }
}
