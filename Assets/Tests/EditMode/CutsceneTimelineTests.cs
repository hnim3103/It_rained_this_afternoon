using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>
    /// The arrival scene's clock (Docs/story_plan.md §7): a fade on losses, the bike riding in until it parks, Minh
    /// getting off, his close-up, then the lines one by one; Enter skips ahead.
    /// </summary>
    public sealed class CutsceneTimelineTests {
        private const float Frame = 0.02f;
        private static readonly SessionTuning Tuning = new SessionTuning();

        private static CutsceneTimeline Timeline(bool fade = false, params float[] lines) =>
            new CutsceneTimeline(Tuning, fade, lines.Length > 0 ? lines : new[] { 2f, 3f });

        private static void Run(CutsceneTimeline timeline, float seconds, bool parked = true) {
            for (float t = 0f; t < seconds - 1e-4f; t += Frame) {
                timeline.Tick(Frame, parked);
            }
        }

        [Test]
        public void NewSessionTuning_DefaultsMatchThePlan() {
            Assert.That(Tuning.FadeTime, Is.EqualTo(0.6f));
            Assert.That(Tuning.RideInTime, Is.EqualTo(8f));
            Assert.That(Tuning.DismountTime, Is.EqualTo(1.2f));
            Assert.That(Tuning.CloseUpTime, Is.EqualTo(1.5f));
            Assert.That(Tuning.ArrivalCameraTime, Is.EqualTo(1.5f));
            Assert.That(Tuning.ApproachDistance, Is.EqualTo(30f));
            Assert.That(Tuning.LineTime, Is.EqualTo(2.5f));
            Assert.That(Tuning.WalkInTime, Is.EqualTo(2.5f));
            Assert.That(Tuning.CardTime, Is.EqualTo(4.5f));
        }

        [Test]
        public void AWin_StartsWithTheRideIn_AndNoFade() {
            CutsceneTimeline timeline = Timeline();
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.RideIn));
            Assert.That(timeline.FadeAlpha, Is.Zero);
        }

        [Test]
        public void TheRideIn_WaitsForTheBikeToPark() {
            CutsceneTimeline timeline = Timeline();
            Run(timeline, 5f, parked: false);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.RideIn));
            Run(timeline, Frame, parked: true);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Dismount));
        }

        [Test]
        public void TheRideIn_EndsAnyway_AfterItsTime() {
            CutsceneTimeline timeline = Timeline();
            Run(timeline, Tuning.RideInTime + Frame, parked: false);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Dismount));
        }

        [Test]
        public void ThePhases_RunInOrder_ThenEachLineForItsTime() {
            CutsceneTimeline timeline = Timeline(false, 2f, 3f);
            Run(timeline, Frame);                                   // parked at once
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Dismount));
            Run(timeline, Tuning.DismountTime);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.CloseUp));
            Run(timeline, Tuning.CloseUpTime);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Lines));
            Assert.That(timeline.Line, Is.EqualTo(0));
            Run(timeline, 2f);
            Assert.That(timeline.Line, Is.EqualTo(1));
            Run(timeline, 3f);
            Assert.That(timeline.Done, Is.True);
            Assert.That(timeline.Line, Is.EqualTo(-1), "no line once done");
        }

        [Test]
        public void ALoss_FadesOut_ThenBackIn_AsTheRideStarts() {
            CutsceneTimeline timeline = Timeline(fade: true);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Fade));
            Run(timeline, Tuning.FadeTime / 2f);
            Assert.That(timeline.FadeAlpha, Is.EqualTo(0.5f).Within(0.05f));
            Run(timeline, Tuning.FadeTime / 2f, parked: false);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.RideIn));
            Assert.That(timeline.FadeAlpha, Is.EqualTo(1f).Within(0.05f), "black while the bike is moved");
            Run(timeline, Tuning.FadeTime, parked: false);
            Assert.That(timeline.FadeAlpha, Is.Zero.Within(0.05f));
        }

        [Test]
        public void TheFade_IgnoresParking_AndSkipping() {
            CutsceneTimeline timeline = Timeline(fade: true);
            timeline.Skip();
            Run(timeline, Frame, parked: true);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Fade));
        }

        [Test]
        public void Skip_BeforeTheLines_JumpsToTheFirstLine() {
            CutsceneTimeline timeline = Timeline();
            timeline.Skip();
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Lines));
            Assert.That(timeline.Line, Is.EqualTo(0));
        }

        [Test]
        public void Skip_DuringTheLines_GoesToTheNextLine_ThenEnds() {
            CutsceneTimeline timeline = Timeline();
            timeline.Skip();
            timeline.Skip();
            Assert.That(timeline.Line, Is.EqualTo(1));
            timeline.Skip();
            Assert.That(timeline.Done, Is.True);
        }

        [Test]
        public void WithoutLines_TheSceneEndsAfterTheCloseUp() {
            var timeline = new CutsceneTimeline(Tuning, false, new float[0]);
            Run(timeline, Frame + Tuning.DismountTime + Tuning.CloseUpTime);
            Assert.That(timeline.Done, Is.True);
        }

        [Test]
        public void TheCamera_EasesOutFromTheStartOfTheRideIn() {
            CutsceneTimeline timeline = Timeline(fade: true);
            Run(timeline, Tuning.FadeTime);
            Assert.That(timeline.CameraBlend, Is.Zero.Within(0.01f), "the fade does not count");
            Run(timeline, Tuning.ArrivalCameraTime / 2f, parked: false);
            Assert.That(timeline.CameraBlend, Is.EqualTo(0.5f).Within(0.05f));
            Run(timeline, Tuning.ArrivalCameraTime, parked: false);
            Assert.That(timeline.CameraBlend, Is.EqualTo(1f));
        }

        [Test]
        public void PhaseProgress_GoesFrom0To1_AcrossTheDismount() {   // Minh swings off the bike along it
            CutsceneTimeline timeline = Timeline();
            Run(timeline, Frame);
            Assert.That(timeline.PhaseProgress, Is.Zero.Within(0.02f));
            Run(timeline, Tuning.DismountTime / 2f);
            Assert.That(timeline.PhaseProgress, Is.EqualTo(0.5f).Within(0.02f));
            Run(timeline, Tuning.DismountTime / 2f - Frame);
            Assert.That(timeline.PhaseProgress, Is.EqualTo(1f).Within(0.02f));
        }

        [Test]
        public void WalkingIn_TakesThePlaceOfTheCloseUp_ForItsOwnTime() {   // a failure: Minh walks into the office
            var timeline = new CutsceneTimeline(Tuning, false, new[] { 2f }, walkIn: true);
            Run(timeline, Frame + Tuning.DismountTime);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.CloseUp));
            Run(timeline, Tuning.CloseUpTime);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.CloseUp), "still walking");
            Run(timeline, Tuning.WalkInTime - Tuning.CloseUpTime);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Lines));
        }

        [Test]
        public void ACard_FollowsTheLastLine_OnBlack_ThenTheSceneEnds() {   // the job offer (level 4), the closing card (level 7)
            var timeline = new CutsceneTimeline(Tuning, false, new[] { 2f }, card: true);
            timeline.Skip();                                     // to the line
            Run(timeline, 2f);
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Card));
            Run(timeline, Tuning.FadeTime);
            Assert.That(timeline.FadeAlpha, Is.EqualTo(1f).Within(0.05f), "faded to black for the card");
            Run(timeline, Tuning.CardTime - Tuning.FadeTime);
            Assert.That(timeline.Done, Is.True);
        }

        [Test]
        public void Skip_DuringACard_EndsTheScene() {
            var timeline = new CutsceneTimeline(Tuning, false, new[] { 2f }, card: true);
            timeline.Skip();
            timeline.Skip();
            Assert.That(timeline.Phase, Is.EqualTo(CutscenePhase.Card));
            timeline.Skip();
            Assert.That(timeline.Done, Is.True);
        }

        [Test]
        public void TheEndOfTheFade_IsReportedOnce() {   // the game moves the bike to the destination right then
            CutsceneTimeline timeline = Timeline(fade: true);
            int reported = 0;
            for (float t = 0f; t < Tuning.FadeTime * 3f; t += Frame) {
                timeline.Tick(Frame, false);
                reported += timeline.FadeJustEnded ? 1 : 0;
            }
            Assert.That(reported, Is.EqualTo(1));
        }
    }
}
