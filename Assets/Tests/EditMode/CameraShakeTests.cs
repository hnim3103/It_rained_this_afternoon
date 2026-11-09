using ItRained.Cameras;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class CameraShakeTests {
        private CameraTuning _tuning;

        [SetUp]
        public void SetUp() => _tuning = ScriptableObject.CreateInstance<CameraTuning>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_tuning);

        private CameraShake Shake() => new CameraShake(_tuning.ShakeTime, _tuning.ShakeOffset, _tuning.ShakeRoll, _tuning.ShakeFrequency);

        [Test]
        public void Defaults_MatchThePlan() => Assert.That(_tuning.ShakeTime, Is.EqualTo(0.3f));

        [Test]
        public void Idle_DoesNotMoveTheView() {
            CameraShake shake = Shake();
            shake.Tick(0.1f);
            Assert.That(shake.Offset, Is.EqualTo(Vector3.zero));
            Assert.That(shake.Roll, Is.EqualTo(0f));
        }

        [Test]
        public void Kick_ShakesTheView_WithinItsSize() {
            CameraShake shake = Shake();
            shake.Kick();
            float most = 0f;
            for (int i = 0; i < 10; i++) {
                shake.Tick(0.01f);
                most = Mathf.Max(most, shake.Offset.magnitude);
                Assert.That(Mathf.Abs(shake.Offset.x), Is.LessThanOrEqualTo(_tuning.ShakeOffset));
                Assert.That(Mathf.Abs(shake.Roll), Is.LessThanOrEqualTo(_tuning.ShakeRoll));
            }
            Assert.That(most, Is.GreaterThan(0.2f * _tuning.ShakeOffset), "a crash is felt");
        }

        [Test]
        public void DiesOutAfterTheShakeTime() {
            CameraShake shake = Shake();
            shake.Kick();
            for (int i = 0; i < 31; i++) {
                shake.Tick(0.01f);
            }
            Assert.That(shake.Offset.magnitude, Is.EqualTo(0f));
            Assert.That(shake.Roll, Is.EqualTo(0f));
        }

        [Test]
        public void SmallerLater_TraumaFallsOff() {
            CameraShake shake = Shake();
            shake.Kick();
            shake.Tick(0.15f);
            Assert.That(shake.Trauma, Is.EqualTo(0.5f).Within(1e-4f));
        }
    }
}
