using ItRained.Cameras;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class CameraFeelTests {
        private const float MaxSpeed = 16f;     // outer lane top speed
        private const float MaxHeading = 20f;

        private CameraTuning _camera;

        [SetUp]
        public void SetUp() => _camera = ScriptableObject.CreateInstance<CameraTuning>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_camera);

        [Test]
        public void Defaults_MatchThePlan() {
            Assert.That(_camera.EyeHeight, Is.EqualTo(1.42f));   // seated upright on a scooter, level with the other riders (2026-11-06)
            Assert.That(_camera.RestFov, Is.EqualTo(60f));   // the designer's cockpit brief (2026-11-22): 55-65 deg
            Assert.That(_camera.FastFov, Is.EqualTo(70f));
            Assert.That(_camera.Pitch, Is.EqualTo(15f));     // the dial in the lower middle third
            Assert.That(_camera.HandlebarTurn, Is.EqualTo(12f));
            Assert.That(_camera.MaxRoll, Is.EqualTo(8f));
            Assert.That(_camera.Smoothing, Is.EqualTo(0.15f));
            Assert.That(_camera.ThrottleTwist, Is.EqualTo(25f));
        }

        [Test]
        public void Fov_Is60AtRest_And70AtTheOuterLaneMax() {
            Assert.That(CameraFeel.Fov(0f, MaxSpeed, _camera), Is.EqualTo(60f).Within(1e-4f));
            Assert.That(CameraFeel.Fov(MaxSpeed, MaxSpeed, _camera), Is.EqualTo(70f).Within(1e-4f));
            Assert.That(CameraFeel.Fov(20f, MaxSpeed, _camera), Is.EqualTo(70f).Within(1e-4f), "clamped above the max");
        }

        [Test]
        public void TheLeanSpring_SwingsALittlePast_ThenSettles() {   // follow-through
            float roll = 0f, speed = 0f, most = 0f;
            for (int i = 0; i < 120; i++) {
                CameraFeel.Spring(ref roll, ref speed, 8f, _camera.LeanFrequency, _camera.LeanDamping, 1f / 60f);
                most = Mathf.Max(most, roll);
            }
            Assert.That(most, Is.GreaterThan(8.2f).And.LessThan(10f), "a small overshoot, not a wobble");
            Assert.That(roll, Is.EqualTo(8f).Within(0.1f), "settled after 2 s");
        }

        [Test]
        public void SpeedLines_StartAtTheirShare_AndPeakAtTopSpeed() {
            float from = _camera.SpeedLinesFrom * MaxSpeed;
            Assert.That(CameraFeel.SpeedLineRate(from - 0.5f, MaxSpeed, _camera), Is.EqualTo(0f));
            Assert.That(CameraFeel.SpeedLineRate(MaxSpeed, MaxSpeed, _camera), Is.EqualTo(_camera.SpeedLinesRate).Within(1e-3f));
            Assert.That(CameraFeel.SpeedLineRate(MaxSpeed * 2f, MaxSpeed, _camera), Is.EqualTo(_camera.SpeedLinesRate).Within(1e-3f), "clamped");
        }

        [Test]
        public void Rumble_IsStillAtAStop_AndStaysWithinItsSizeAtTopSpeed() {
            for (float t = 0f; t < 5f; t += 0.05f) {
                Assert.That(CameraFeel.Rumble(0f, MaxSpeed, t, _camera), Is.EqualTo(Vector3.zero));
                Assert.That(CameraFeel.Rumble(MaxSpeed, MaxSpeed, t, _camera).magnitude, Is.LessThanOrEqualTo(_camera.RumbleOffset * 1.5f));
            }
        }

        [Test]
        public void Fov_GrowsWithSpeed() {
            Assert.That(CameraFeel.Fov(8f, MaxSpeed, _camera), Is.EqualTo(65f).Within(1e-4f));
        }

        // Heading + is outward (toward lane 2, the rider's left); a positive roll tilts the view left, into that turn.
        [TestCase(20f, 8f)]
        [TestCase(-20f, -8f)]
        [TestCase(10f, 4f)]
        [TestCase(45f, 8f)]
        [TestCase(-45f, -8f)]
        public void Roll_LeansIntoTheTurn_AndNeverExceeds8Degrees(float heading, float roll) {
            Assert.That(CameraFeel.Roll(heading, MaxHeading, _camera), Is.EqualTo(roll).Within(1e-4f));
        }

        [Test]
        public void Roll_IsZeroWhenGoingStraight() {
            Assert.That(CameraFeel.Roll(0f, MaxHeading, _camera), Is.EqualTo(0f));
        }
    }
}
