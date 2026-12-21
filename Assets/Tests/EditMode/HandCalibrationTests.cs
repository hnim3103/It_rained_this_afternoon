using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class HandCalibrationTests {
        private const float Step = 0.05f;   // s, a 20 Hz tracker

        private HandControlTuning _tuning;
        private HandCalibration _calibration;
        private HandFrame _frame;

        [SetUp]
        public void SetUp() {
            _tuning = ScriptableObject.CreateInstance<HandControlTuning>();
            _calibration = new HandCalibration(_tuning);
            _frame = new HandFrame();
        }

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_tuning);

        private void Hold(float seconds) {
            for (float t = 0f; t < seconds; t += Step) {
                _calibration.Tick(Step, _frame, true);
            }
        }

        [Test]
        public void StillFistsFor1_5Seconds_Calibrate() {
            TestHands.Both(_frame);
            Hold(1.2f);
            Assert.That(_calibration.IsDone, Is.False, "not yet");
            Assert.That(_calibration.Progress, Is.GreaterThan(0.5f));
            Hold(0.5f);
            Assert.That(_calibration.IsDone, Is.True);
            Assert.That(_calibration.GripHeight, Is.EqualTo(TestHands.GripHeight()).Within(1e-4f));
            Assert.That(_calibration.HandSize, Is.EqualTo(TestHands.Size).Within(1e-4f));
        }

        [Test]
        public void MovingHands_RestartTheHold() {
            TestHands.Both(_frame);
            Hold(1f);
            TestHands.Both(_frame, lift: 1f);   // a whole hand size higher
            _calibration.Tick(Step, _frame, true);
            Assert.That(_calibration.Progress, Is.EqualTo(0f));
            Hold(1f);
            Assert.That(_calibration.IsDone, Is.False);
        }

        [Test]
        public void OpenHands_DoNotCalibrate() {
            TestHands.Both(_frame, TestHands.Open, TestHands.Open);
            Hold(3f);
            Assert.That(_calibration.IsDone, Is.False);
            Assert.That(_calibration.Progress, Is.EqualTo(0f));
        }

        [Test]
        public void Calibration_RecordsTheHandsSizeRatio_AsTheStraightTurn() {
            var tuning = ScriptableObject.CreateInstance<HandControlTuning>();
            var calibration = new HandCalibration(tuning);
            var frame = TestHands.Both(new HandFrame(), turn: 0.15f);
            for (float t = 0f; t < tuning.CalibrationTime + 0.2f; t += 1f / 30f) {
                calibration.Tick(1f / 30f, frame, true);
            }
            Assert.That(calibration.IsDone, Is.True);
            Assert.That(calibration.TurnBaseline, Is.EqualTo(0.15f).Within(1e-3f));
            Object.DestroyImmediate(tuning);
        }
    }
}
