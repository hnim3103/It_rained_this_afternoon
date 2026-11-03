using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class SessionFlowTests {
        private static SessionFlow Playing() {
            var flow = new SessionFlow(new SessionTuning());
            flow.Start();
            flow.Tick(3.1f);
            Assume.That(flow.State, Is.EqualTo(SessionState.Playing), "setup");
            return flow;
        }

        [Test]
        public void SessionTuning_DefaultsMatchTheGdd() {   // GDD §7
            var session = new SessionTuning();
            Assert.That(session.CountdownTime, Is.EqualTo(3f));
            Assert.That(session.TimeWarning, Is.EqualTo(15f));
        }

        [Test]
        public void GameTuning_HasSessionTuning() {
            Assert.That(TestAssets.Tuning().Session, Is.Not.Null);
        }

        [Test]
        public void StartsOnTheIntro_WithTheGameFrozen() {
            var flow = new SessionFlow(new SessionTuning());
            Assert.That(flow.State, Is.EqualTo(SessionState.Intro));
            Assert.That(flow.Tick(1f), Is.EqualTo(0f));
        }

        [Test]
        public void Start_CountsDownThreeSecondsBeforePlay() {
            var flow = new SessionFlow(new SessionTuning());
            flow.Start();
            Assert.That(flow.Tick(2.9f), Is.EqualTo(0f));
            Assert.That(flow.State, Is.EqualTo(SessionState.Countdown));
            Assert.That(flow.CountdownLeft, Is.EqualTo(0.1f).Within(1e-4f));

            Assert.That(flow.Tick(0.2f), Is.EqualTo(0.1f).Within(1e-4f), "only the time after the countdown ends is played");
            Assert.That(flow.State, Is.EqualTo(SessionState.Playing));
            Assert.That(flow.Tick(0.5f), Is.EqualTo(0.5f));
        }

        [Test]
        public void PauseFreezesTheRun() {
            SessionFlow flow = Playing();
            flow.TogglePause();
            Assert.That(flow.State, Is.EqualTo(SessionState.Paused));
            Assert.That(flow.Tick(1f), Is.EqualTo(0f));
            flow.TogglePause();
            Assert.That(flow.State, Is.EqualTo(SessionState.Playing));
            Assert.That(flow.Tick(1f), Is.EqualTo(1f));
        }

        [Test]
        public void Pause_DoesNothingOutsidePlay() {
            var flow = new SessionFlow(new SessionTuning());
            flow.TogglePause();
            Assert.That(flow.State, Is.EqualTo(SessionState.Intro));
            flow.Start();
            flow.TogglePause();
            Assert.That(flow.State, Is.EqualTo(SessionState.Countdown));
        }

        [Test]
        public void Finish_ShowsTheResult_AndStopsTime() {
            SessionFlow flow = Playing();
            flow.Finish();
            Assert.That(flow.State, Is.EqualTo(SessionState.Result));
            Assert.That(flow.Tick(1f), Is.EqualTo(0f));
            flow.TogglePause();
            Assert.That(flow.State, Is.EqualTo(SessionState.Result), "no pausing the result screen");
        }

        [Test]
        public void Restart_GoesBackToTheCountdown_FromTheResult() {
            SessionFlow flow = Playing();
            flow.Finish();
            flow.Restart();
            Assert.That(flow.State, Is.EqualTo(SessionState.Countdown));
            Assert.That(flow.CountdownLeft, Is.EqualTo(3f));
        }

        [Test]
        public void Restart_GoesBackToTheCountdown_FromPause() {
            SessionFlow flow = Playing();
            flow.TogglePause();
            flow.Restart();
            Assert.That(flow.State, Is.EqualTo(SessionState.Countdown));
            Assert.That(flow.Tick(1f), Is.EqualTo(0f));
        }

        [Test]
        public void Start_IsIgnoredOnceTheLevelHasStarted() {
            SessionFlow flow = Playing();
            flow.Start();
            Assert.That(flow.State, Is.EqualTo(SessionState.Playing));
        }
    }
}
