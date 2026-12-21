using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class HandlebarGesturesTests {
        private const float Step = 1f / 30f;   // s, the tracker's top rate

        private HandControlTuning _tuning;
        private HandlebarGestures _gestures;
        private HandFrame _frame;

        [SetUp]
        public void SetUp() {
            _tuning = ScriptableObject.CreateInstance<HandControlTuning>();
            _gestures = new HandlebarGestures(_tuning, TestHands.GripHeight());
            _frame = new HandFrame();
        }

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_tuning);

        // Long enough for the steer smoothing to settle.
        private RideCommands Hold(float seconds = 1f, bool isNew = true) {
            for (float t = 0f; t < seconds; t += Step) {
                _gestures.Tick(Step, _frame, isNew);
            }
            return _gestures.Commands;
        }

        [Test]
        public void LevelFists_RideStraightWithThrottle() {
            TestHands.Both(_frame);
            RideCommands commands = Hold();
            Assert.That(commands.Throttle, Is.True);
            Assert.That(commands.Brake || commands.HoldRaincoat, Is.False);
            Assert.That(commands.Steer, Is.EqualTo(0f).Within(1e-4f));
        }

        [Test]
        public void RightFistLower_SteersTowardTheCurb() {
            TestHands.Both(_frame, tilt: -15f);
            RideCommands commands = Hold();
            Assert.That(commands.Steer, Is.LessThan(-0.4f));
            Assert.That(commands.Throttle, Is.True, "still gripping");
        }

        [Test]
        public void LeftFistLower_SteersOutward() {
            TestHands.Both(_frame, tilt: 15f);
            Assert.That(Hold().Steer, Is.GreaterThan(0.4f));
        }

        [Test]
        public void TurningTheBarLeft_RightGripForward_SteersOutward() {   // like a real handlebar
            TestHands.Both(_frame, turn: _tuning.FullTurn);
            Assert.That(Hold().Steer, Is.EqualTo(1f).Within(0.02f));
        }

        [Test]
        public void TurningTheBarRight_LeftGripForward_SteersTowardTheCurb() {
            TestHands.Both(_frame, turn: -(_tuning.TurnDeadZone + _tuning.FullTurn) / 2f);
            RideCommands commands = Hold();
            Assert.That(commands.Steer, Is.LessThan(-0.3f).And.GreaterThan(-0.7f), "half way: half the steer");
            Assert.That(commands.Throttle, Is.True, "still gripping");
        }

        [Test]
        public void ASmallSizeDifference_RidesStraight() {
            TestHands.Both(_frame, turn: _tuning.TurnDeadZone * 0.8f);
            Assert.That(Hold().Steer, Is.EqualTo(0f).Within(1e-4f));
        }

        [Test]
        public void TheCalibratedBaseline_IsStraight() {   // an off-centre camera sees one hand bigger
            _gestures = new HandlebarGestures(_tuning, TestHands.GripHeight(), turnBaseline: 0.2f);
            TestHands.Both(_frame, turn: 0.2f);
            Assert.That(Hold().Steer, Is.EqualTo(0f).Within(1e-4f));
        }

        [Test]
        public void TiltAndTurnTogether_TheStrongerSteers() {
            TestHands.Both(_frame, tilt: -(_tuning.FullSteer + 10f), turn: (_tuning.TurnDeadZone + _tuning.FullTurn) / 2f);
            Assert.That(Hold().Steer, Is.LessThan(-0.9f), "the full tilt toward the curb beats the half turn outward");
        }

        [Test]
        public void TiltInsideTheDeadZone_DoesNotSteer() {
            TestHands.Both(_frame, tilt: _tuning.DeadZone - 1f);
            Assert.That(Hold().Steer, Is.EqualTo(0f).Within(1e-4f));
        }

        [Test]
        public void TiltPastTheFullAngle_SteersFully() {
            TestHands.Both(_frame, tilt: -(_tuning.FullSteer + 10f));
            Assert.That(Hold(2f).Steer, Is.EqualTo(-1f).Within(1e-3f));
        }

        [Test]
        public void OpenPalms_BrakeWithoutThrottle() {
            TestHands.Both(_frame, TestHands.Open, TestHands.Open);
            RideCommands commands = Hold();
            Assert.That(commands.Brake, Is.True);
            Assert.That(commands.Throttle, Is.False);
        }

        [Test]
        public void OneOpenHand_DoesNotBrake() {
            TestHands.Both(_frame, TestHands.Open, TestHands.Fist);
            RideCommands commands = Hold();
            Assert.That(commands.Brake, Is.False);
            Assert.That(commands.Throttle, Is.False, "a loose grip coasts");
        }

        [Test]
        public void OneHandInView_PressesNothing() {
            TestHands.One(_frame);
            RideCommands commands = Hold();
            Assert.That(commands.Throttle || commands.Brake || commands.HoldRaincoat, Is.False);
            Assert.That(_gestures.IsAway, Is.False, "a hand is still in view");
        }

        [Test]
        public void RaisedHands_HoldTheRaincoat_AndCoast() {
            TestHands.Both(_frame, lift: _tuning.RaisedBy + 0.5f);
            RideCommands commands = Hold();
            Assert.That(commands.HoldRaincoat, Is.True);
            Assert.That(commands.Throttle || commands.Brake, Is.False);
        }

        [Test]
        public void LoweringTheHands_LetsGoOfTheRaincoat() {
            TestHands.Both(_frame, lift: _tuning.RaisedBy + 0.5f);
            Hold();
            TestHands.Both(_frame);
            RideCommands commands = Hold(Step);
            Assert.That(commands.HoldRaincoat, Is.False);
            Assert.That(commands.Throttle, Is.True);
        }

        [Test]
        public void AHandLostBriefly_KeepsTheLastCommands() {
            TestHands.Both(_frame, tilt: -15f);
            RideCommands before = Hold();
            TestHands.One(_frame);
            RideCommands during = Hold(_tuning.KeepLost * 0.5f);
            Assert.That(during.Throttle, Is.EqualTo(before.Throttle));
            Assert.That(during.Steer, Is.EqualTo(before.Steer).Within(1e-3f));

            RideCommands after = Hold(_tuning.KeepLost);
            Assert.That(after.Throttle, Is.False, "lost for longer: nothing pressed");
        }

        [Test]
        public void NoHandsFor1Second_IsAway() {
            TestHands.Both(_frame);
            Hold();
            TestHands.None(_frame);
            Hold(_tuning.AwayAfter * 0.8f);
            Assert.That(_gestures.IsAway, Is.False);
            bool wentAway = false;
            for (float t = 0f; t < _tuning.AwayAfter * 0.4f; t += Step) {
                _gestures.Tick(Step, _frame, true);
                wentAway |= _gestures.WentAway;
            }
            Assert.That(_gestures.IsAway, Is.True);
            Assert.That(wentAway, Is.True, "WentAway marks the moment once");
            Assert.That(_gestures.WentAway, Is.False, "and only once");
        }

        [Test]
        public void NoResultsFromTheTracker_AlsoCountAsAway() {   // tracking failed or stopped
            TestHands.Both(_frame);
            Hold();
            Hold(_tuning.AwayAfter + 0.1f, isNew: false);
            Assert.That(_gestures.IsAway, Is.True);
        }

        [Test]
        public void FistsHeldFor1Second_IsGripHeld() {
            TestHands.Both(_frame);
            Hold(_tuning.GripHold * 0.8f);
            Assert.That(_gestures.IsGripHeld, Is.False);
            Hold(_tuning.GripHold * 0.4f);
            Assert.That(_gestures.IsGripHeld, Is.True);
        }

        [Test]
        public void GripStarted_NeedsTheHandsToLetGoFirst() {   // fists carried over from the menu's calibration start nothing
            TestHands.Both(_frame);
            bool started = false;
            for (float t = 0f; t < 2f; t += Step) {
                _gestures.Tick(Step, _frame, true);
                started |= _gestures.GripStarted;
            }
            Assert.That(started, Is.False, "held from the start");

            TestHands.Both(_frame, TestHands.Open, TestHands.Open);
            Hold(0.2f);
            TestHands.Both(_frame);
            for (float t = 0f; t < 2f; t += Step) {
                _gestures.Tick(Step, _frame, true);
                started |= _gestures.GripStarted;
            }
            Assert.That(started, Is.True, "let go, then gripped");
        }

        [Test]
        public void HandsUp_OpenHandsShownFor1Second_StartTheRace() {   // the Fun Race
            _gestures = new HandlebarGestures(_tuning, 0f, handsUp: true);
            TestHands.Both(_frame, TestHands.Open, TestHands.Open);
            Hold(_tuning.GripHold - 0.1f);
            Assert.That(_gestures.IsGripHeld, Is.False);
            bool started = false;
            for (float t = 0f; t < 0.2f; t += Step) {
                _gestures.Tick(Step, _frame, true);
                started |= _gestures.GripStarted;
            }
            Assert.That(started, Is.True);
        }

        [Test]
        public void HandsUp_RaisedOpenHands_StillSteer_AndNeverHoldTheRaincoat() {
            _gestures = new HandlebarGestures(_tuning, 0f, handsUp: true);
            TestHands.Both(_frame, TestHands.Open, TestHands.Open, tilt: 15f, lift: _tuning.RaisedBy + 0.5f);
            RideCommands commands = Hold();
            Assert.That(commands.Steer, Is.GreaterThan(0.4f));
            Assert.That(commands.HoldRaincoat, Is.False);
        }

        [Test]
        public void HandsUp_TheNextStart_NeedsTheHandsToLeaveFirst() {   // the last child's hands start nothing
            _gestures = new HandlebarGestures(_tuning, 0f, handsUp: true);
            TestHands.Both(_frame);
            Hold(_tuning.GripHold + 0.2f);
            TestHands.Both(_frame, TestHands.Open, TestHands.Open);
            Hold(0.2f);
            Hold(_tuning.GripHold + 0.2f);
            Assert.That(_gestures.GripStarted, Is.False);
            TestHands.None(_frame);
            Hold(_tuning.AwayAfter + 0.1f);
            TestHands.Both(_frame);
            bool started = false;
            for (float t = 0f; t < _tuning.GripHold + 0.2f; t += Step) {
                _gestures.Tick(Step, _frame, true);
                started |= _gestures.GripStarted;
            }
            Assert.That(started, Is.True);
        }

        [Test]
        public void TheSamePoseFurtherAway_GivesTheSameCommands() {
            TestHands.Both(_frame, TestHands.Fist, TestHands.Fist, tilt: -15f);
            RideCommands near = Hold();

            float far = TestHands.Size * 0.5f;
            _gestures = new HandlebarGestures(_tuning, TestHands.GripHeight(far));
            TestHands.Both(_frame, TestHands.Fist, TestHands.Fist, tilt: -15f, size: far);
            RideCommands further = Hold();
            Assert.That(further.Throttle, Is.EqualTo(near.Throttle));
            Assert.That(further.Steer, Is.EqualTo(near.Steer).Within(1e-3f));

            TestHands.Both(_frame, lift: _tuning.RaisedBy + 0.5f, size: far);
            Assert.That(Hold().HoldRaincoat, Is.True, "raised is measured in hand sizes");
        }

        [Test]
        public void TickZero_ChangesNothing() {
            TestHands.Both(_frame, tilt: -15f);
            Hold(0.1f);
            RideCommands before = _gestures.Commands;
            bool held = _gestures.IsGripHeld;
            TestHands.Both(_frame, TestHands.Open, TestHands.Open, tilt: 20f);
            _gestures.Tick(0f, _frame, false);
            Assert.That(_gestures.Commands.Steer, Is.EqualTo(before.Steer));
            Assert.That(_gestures.Commands.Throttle, Is.EqualTo(before.Throttle));
            Assert.That(_gestures.IsGripHeld, Is.EqualTo(held));
        }
    }
}
