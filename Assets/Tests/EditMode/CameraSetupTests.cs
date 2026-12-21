using ItRained.Player;
using ItRained.UI;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class CameraSetupTests {
        private const float Step = 1f / 30f;

        private HandControlTuning _tuning;
        private HandFrame _frame;

        [SetUp]
        public void SetUp() {
            _tuning = ScriptableObject.CreateInstance<HandControlTuning>();
            _frame = new HandFrame();
        }

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_tuning);

        private void Run(CameraSetup setup, float seconds, TrackerState state = TrackerState.Running) {
            for (float t = 0f; t < seconds; t += Step) {
                setup.Tick(Step, state, 0f, _frame, true);
            }
        }

        private CameraSetup Calibrated(bool practise) {
            var setup = new CameraSetup(_tuning, explain: false, practise);
            TestHands.Both(_frame);
            Run(setup, Step);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Calibrating));
            Run(setup, _tuning.CalibrationTime + 0.2f);
            return setup;
        }

        [Test]
        public void TheGuide_ExplainsFirst_ThenFollowsTheBrowser() {
            var setup = new CameraSetup(_tuning, explain: true, practise: true);
            setup.Tick(Step, TrackerState.Running, 0f, _frame, true);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Why), "nothing happens before the player agrees");

            setup.Accept();
            setup.Tick(Step, TrackerState.Asking, 0f, _frame, false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Asking));
            setup.Tick(Step, TrackerState.Loading, 0.4f, _frame, false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Loading));
            Assert.That(setup.Progress, Is.EqualTo(0.4f));
            setup.Tick(Step, TrackerState.Running, 1f, _frame, false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Calibrating));
        }

        [Test]
        public void WithoutCalibration_TheSetupIsDoneOnceTheTrackerRuns() {   // the Fun Race
            var setup = new CameraSetup(_tuning, explain: false, practise: true, calibrate: false);
            setup.Tick(Step, TrackerState.Loading, 0.5f, _frame, false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Loading));
            setup.Tick(Step, TrackerState.Running, 1f, _frame, false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Done), "no calibration, no practice");
        }

        [TestCase(TrackerState.Denied)]
        [TestCase(TrackerState.NoCamera)]
        [TestCase(TrackerState.Insecure)]
        [TestCase(TrackerState.Failed)]
        [TestCase(TrackerState.Unsupported)]
        public void ATrackerThatCannotRun_IsAProblem(TrackerState state) {
            var setup = new CameraSetup(_tuning, explain: false, practise: true);
            setup.Tick(Step, state, 0f, _frame, false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Problem));
            Assert.That(setup.Problem, Is.EqualTo(state));
        }

        [Test]
        public void LaterPlays_EndWithTheCalibration() {
            CameraSetup setup = Calibrated(practise: false);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Done));
            Assert.That(setup.Calibration.IsDone, Is.True);
        }

        [Test]
        public void ThePractice_TicksOffEachGesture_InOrder() {
            CameraSetup setup = Calibrated(practise: true);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Go));

            Run(setup, _tuning.PracticeHold + 0.1f);   // fists: go
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Steer));

            TestHands.Both(_frame, tilt: -30f);
            Run(setup, 1f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Steer), "one way is not enough");
            TestHands.Both(_frame, tilt: 30f);
            Run(setup, 1f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Brake));

            TestHands.Both(_frame, TestHands.Open, TestHands.Open);
            Run(setup, _tuning.PracticeHold + 0.2f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Raincoat));

            TestHands.Both(_frame, lift: _tuning.RaisedBy + 0.5f);
            Run(setup, _tuning.PracticeHold + 0.2f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Pause));

            TestHands.None(_frame);
            Run(setup, _tuning.AwayAfter + 0.2f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Resume));

            TestHands.Both(_frame);
            Run(setup, _tuning.GripHold + 0.2f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Done));
        }

        [Test]
        public void AGestureNotYetAskedFor_DoesNotSkipAhead() {
            CameraSetup setup = Calibrated(practise: true);
            TestHands.Both(_frame, TestHands.Open, TestHands.Open);   // brake, while the guide asks for the grip
            Run(setup, 2f);
            Assert.That(setup.Step, Is.EqualTo(CameraSetupStep.Go));
        }
    }
}
