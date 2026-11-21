using ItRained.Audio;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>A bike's revs with EngineProfile's defaults (the Honda Dream: a 4-speed), and with a scooter's CVT.</summary>
    public sealed class EngineProfileTests {
        private const float Tolerance = 0.0001f;

        private EngineProfile _engine;

        [SetUp]
        public void SetUp() => _engine = ScriptableObject.CreateInstance<EngineProfile>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_engine);

        private void MakeItACvt() {
            var so = new SerializedObject(_engine);
            so.FindProperty("_isCvt").boolValue = true;
            so.FindProperty("_idleRpm").floatValue = 1700f;
            so.FindProperty("_cvtHoldRpm._min").floatValue = 5000f;
            so.FindProperty("_cvtHoldRpm._max").floatValue = 5800f;
            so.FindProperty("_cvtCoastRpm").floatValue = 4200f;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        [TestCase(0f, 0)]
        [TestCase(0.3f, 0)]
        [TestCase(0.4375f, 1, Description = "the curb lane's 7 of 16 m/s: 2nd")]
        [TestCase(0.6875f, 2, Description = "the middle lane's 11 m/s: 3rd")]
        [TestCase(1f, 3, Description = "flat out in 4th")]
        public void TheGearFollowsTheSpeed_FromAStop(float speed, int gear) =>
            Assert.That(_engine.Gear(0, speed), Is.EqualTo(gear));

        [Test]
        public void SlowingDown_TheGearBelowGoesBackIn_OnlyWellUnderItsTopSpeed() {
            Assert.That(_engine.Gear(1, 0.34f), Is.EqualTo(1), "just under 1st's top speed of 0.35: 2nd stays in");
            Assert.That(_engine.Gear(1, 0.27f), Is.EqualTo(0), "under 0.8 of it");
            Assert.That(_engine.Gear(3, 0.1f), Is.EqualTo(0), "a crash takes the speed away at once: straight down to 1st");
        }

        [Test]
        public void TheRevsRiseWithTheSpeedInAGear_AndDropInTheNextOne() {
            Assert.That(_engine.Rpm(0, 0.3f, false), Is.GreaterThan(_engine.Rpm(0, 0.2f, false)));
            Assert.That(_engine.Rpm(0, 0.35f, false), Is.EqualTo(5500f).Within(0.01f), "1st's top speed: the shift rpm");
            Assert.That(_engine.Rpm(1, 0.35f, false), Is.EqualTo(5500f * 0.35f / 0.59f).Within(0.01f), "the same speed in 2nd");
            Assert.That(_engine.Rpm(3, 1f, false), Is.EqualTo(5500f).Within(0.01f), "top speed in 4th");
        }

        [Test]
        public void TheEngineIdlesAtAStop_AndTheThrottleRevsItAgainstTheClutch() {
            Assert.That(_engine.Rpm(0, 0f, false), Is.EqualTo(1400f));
            Assert.That(_engine.Rpm(0, 0f, true), Is.EqualTo(2600f));
            Assert.That(_engine.Rpm(3, 0.1f, false), Is.EqualTo(1400f), "never under idle");
        }

        [Test]
        public void TheIdleLoopGivesWayToTheRunningLoop_AsTheRevsRise() {
            Assert.That(_engine.RunShare(1400f), Is.EqualTo(0f));
            Assert.That(_engine.RunShare(2300f), Is.EqualTo(0.5f).Within(Tolerance), "halfway from 1800 to 2800");
            Assert.That(_engine.RunShare(4000f), Is.EqualTo(1f));
        }

        [Test]
        public void AGearChange_DipsTheEngine_AndLetsItBack() {
            Assert.That(_engine.ShiftGain(_engine.ShiftTime), Is.EqualTo(0.35f).Within(Tolerance));
            Assert.That(_engine.ShiftGain(_engine.ShiftTime / 2f), Is.EqualTo(0.675f).Within(Tolerance));
            Assert.That(_engine.ShiftGain(0f), Is.EqualTo(1f));
        }

        [Test]
        public void TheGearsAndRevsAreTheAssetsNumbers() {
            var so = new SerializedObject(_engine);
            so.FindProperty("_idleRpm").floatValue = 1000f;
            so.FindProperty("_shiftRpm").floatValue = 8000f;
            so.FindProperty("_clutchRpm").floatValue = 3000f;
            so.FindProperty("_downshift").floatValue = 0.5f;
            so.FindProperty("_crossfadeRpm._min").floatValue = 1000f;
            so.FindProperty("_crossfadeRpm._max").floatValue = 2000f;
            so.FindProperty("_shiftTime").floatValue = 1f;
            so.FindProperty("_shiftDip").floatValue = 0f;
            SerializedProperty tops = so.FindProperty("_gearTopSpeeds");   // a two-speed
            tops.arraySize = 2;
            tops.GetArrayElementAtIndex(0).floatValue = 0.5f;
            tops.GetArrayElementAtIndex(1).floatValue = 1f;
            so.ApplyModifiedPropertiesWithoutUndo();

            Assert.That(_engine.Gear(0, 1f), Is.EqualTo(1), "no third gear");
            Assert.That(_engine.Gear(1, 0.3f), Is.EqualTo(1));
            Assert.That(_engine.Gear(1, 0.2f), Is.EqualTo(0));
            Assert.That(_engine.Rpm(0, 0f, false), Is.EqualTo(1000f));
            Assert.That(_engine.Rpm(0, 0f, true), Is.EqualTo(3000f));
            Assert.That(_engine.Rpm(1, 0.6f, false), Is.EqualTo(4800f).Within(0.01f));
            Assert.That(_engine.RunShare(1500f), Is.EqualTo(0.5f).Within(Tolerance));
            Assert.That(_engine.ShiftGain(0.5f), Is.EqualTo(0.5f).Within(Tolerance));
        }

        [Test]
        public void ACvt_HasOneGear_AtEverySpeed() {
            MakeItACvt();
            for (float speed = 0f; speed <= 1f; speed += 0.05f) {
                Assert.That(_engine.Gear(0, speed), Is.EqualTo(0));
            }
            Assert.That(_engine.Gear(3, 1f), Is.EqualTo(0), "also coming from a geared bike's 4th");
        }

        [Test]
        public void ACvt_HoldsTheRevsInItsBand_WhileTheSpeedBuilds() {
            MakeItACvt();
            Assert.That(_engine.Rpm(0, 0f, true), Is.EqualTo(5000f), "from a stop: straight to the band");
            Assert.That(_engine.Rpm(0, 0.5f, true), Is.EqualTo(5400f).Within(0.01f));
            Assert.That(_engine.Rpm(0, 1f, true), Is.EqualTo(5800f).Within(0.01f));
        }

        [Test]
        public void ACvt_OffTheThrottle_TheRevsFallWithTheSpeed_DownToIdle() {
            MakeItACvt();
            Assert.That(_engine.Rpm(0, 1f, false), Is.EqualTo(4200f).Within(0.01f));
            Assert.That(_engine.Rpm(0, 0.5f, false), Is.EqualTo(2100f).Within(0.01f));
            Assert.That(_engine.Rpm(0, 0.1f, false), Is.EqualTo(1700f), "never under idle");
            Assert.That(_engine.Rpm(0, 0f, false), Is.EqualTo(1700f));
        }
    }
}
