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
