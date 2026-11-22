using ItRained.Cameras;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The speedometer needle and the throttle grip of the first-person cockpit.</summary>
    public sealed class CockpitGaugesTests {
        private const float Frame = 0.02f;
        private const float Sweep = 200f;   // the Dream cluster's arc (SpeedoDial.png)
        private const float Zero = -100f;   // needle angle, degrees clockwise from straight up as the rider sees it

        private CameraTuning _tuning;

        [SetUp]
        public void SetUp() => _tuning = ScriptableObject.CreateInstance<CameraTuning>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_tuning);

        private static void Run(CockpitGauges gauges, float seconds, float speed, bool throttle) {
            for (float t = 0f; t < seconds; t += Frame) {
                gauges.Tick(Frame, speed, throttle);
            }
        }

        [Test]
        public void NewTuning_DefaultsMatchThePlan() {
            Assert.That(_tuning.SpeedoMaxKmh, Is.EqualTo(120f));
            Assert.That(_tuning.NeedleLag, Is.EqualTo(0.12f));
            Assert.That(_tuning.ThrottleTwist, Is.EqualTo(25f));
            Assert.That(_tuning.ThrottleTwistTime, Is.EqualTo(0.08f));
        }

        [Test]
        public void AStoppedBike_PointsAtZero() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            Run(gauges, 0.5f, 0f, false);
            Assert.That(gauges.NeedleAngle, Is.EqualTo(Zero).Within(0.01f));
        }

        [Test]
        public void ANarrowerDial_SpreadsTheSameScaleOverItsOwnSweep() {   // the Cub's 120 deg (SpeedoDialCub.png)
            var gauges = new CockpitGauges(_tuning, 120f);
            Assert.That(gauges.NeedleAngle, Is.EqualTo(-60f));
            Run(gauges, 2f, 50f, true);
            Assert.That(gauges.NeedleAngle, Is.EqualTo(60f).Within(0.2f));
        }

        [Test]
        public void AfterSettling_ThePointerShowsTheSpeed() {   // 16 m/s = 57.6 km/h, just left of the top
            var gauges = new CockpitGauges(_tuning, Sweep);
            Run(gauges, 2f, 16f, true);
            Assert.That(gauges.NeedleAngle, Is.EqualTo(Zero + Sweep * 57.6f / 120f).Within(0.2f));
        }

        [Test]
        public void AboveTheTopOfTheScale_ItStopsAt120() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            Run(gauges, 2f, 50f, true);
            Assert.That(gauges.NeedleAngle, Is.EqualTo(100f).Within(0.2f));
        }

        [Test]
        public void TheNeedle_LagsBehindASuddenChange() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            gauges.Tick(Frame, 16f, true);
            Assert.That(gauges.NeedleAngle, Is.GreaterThan(Zero + 1f).And.LessThan(-4f - 1f));
        }

        [Test]
        public void ALongFrame_LandsOnTheSpeedWithoutOvershooting() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            gauges.Tick(10f, 16f, true);
            Assert.That(gauges.NeedleAngle, Is.EqualTo(-4f).Within(0.01f));
            Assert.That(gauges.ThrottleAngle, Is.EqualTo(25f).Within(0.01f));
        }

        [Test]
        public void HoldingTheThrottle_TwistsTheGrip_AndLettingGoReturnsIt() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            Run(gauges, 0.5f, 5f, true);
            Assert.That(gauges.ThrottleAngle, Is.EqualTo(25f).Within(0.1f));
            Run(gauges, 0.5f, 5f, false);
            Assert.That(gauges.ThrottleAngle, Is.EqualTo(0f).Within(0.1f));
        }

        [Test]
        public void Reset_PutsTheNeedleAndGripBack() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            Run(gauges, 1f, 16f, true);
            gauges.Reset();
            Assert.That(gauges.NeedleAngle, Is.EqualTo(Zero));
            Assert.That(gauges.ThrottleAngle, Is.EqualTo(0f));
        }

        [Test]
        public void Steering_TurnsTheBars_UpToTheTuningsAngle_AndBack() {
            var gauges = new CockpitGauges(_tuning, Sweep);
            for (float t = 0f; t < 2f; t += Frame) {
                gauges.Tick(Frame, 5f, false, 1f);
            }
            Assert.That(gauges.BarAngle, Is.EqualTo(_tuning.HandlebarTurn).Within(0.01f), "full right");
            for (float t = 0f; t < 2f; t += Frame) {
                gauges.Tick(Frame, 5f, false, -3f);
            }
            Assert.That(gauges.BarAngle, Is.EqualTo(-_tuning.HandlebarTurn).Within(0.01f), "full left, clamped");
            gauges.Tick(Frame, 5f, false, 0f);
            Assert.That(gauges.BarAngle, Is.GreaterThan(-_tuning.HandlebarTurn), "eases back, no snap");
            Assert.That(gauges.BarAngle, Is.LessThan(0f));
        }
    }
}
