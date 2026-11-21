using ItRained.Audio;
using ItRained.Weather;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The mix targets with AudioMix's defaults: the numbers of development plan §3.1.</summary>
    public sealed class AudioMixTests {
        private const float Tolerance = 0.0001f;

        private AudioMix _mix;

        [SetUp]
        public void SetUp() => _mix = ScriptableObject.CreateInstance<AudioMix>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_mix);

        private static MixState Riding(WeatherLevel weather) =>
            new MixState { Weather = weather, TrafficDensity = 1f, Speed = 0.5f, EngineOn = true };

        [TestCase(WeatherLevel.Clear, 0f)]
        [TestCase(WeatherLevel.Drizzle, 0.3f)]
        [TestCase(WeatherLevel.Rain, 0.6f)]
        [TestCase(WeatherLevel.Downpour, 1f)]
        public void RainFollowsTheWeather(WeatherLevel weather, float volume) =>
            Assert.That(_mix.Evaluate(Riding(weather)).Rain, Is.EqualTo(volume).Within(Tolerance));

        [Test]
        public void MusicDucksUnderHeavyRain() {
            Assert.That(_mix.Evaluate(Riding(WeatherLevel.Clear)).Music, Is.EqualTo(0.7f).Within(Tolerance));
            Assert.That(_mix.Evaluate(Riding(WeatherLevel.Rain)).Music, Is.EqualTo(0.4f).Within(Tolerance));
            Assert.That(_mix.Evaluate(Riding(WeatherLevel.Downpour)).Music, Is.EqualTo(0.25f).Within(Tolerance));
        }

        [Test]
        public void Restart_RestoresTheMusic() {
            _mix.Evaluate(Riding(WeatherLevel.Downpour));
            Assert.That(_mix.Evaluate(Riding(WeatherLevel.Clear)).Music, Is.EqualTo(0.7f).Within(Tolerance), "nothing is remembered");
        }

        [Test]
        public void PauseLowersTheMusic() {
            MixState paused = Riding(WeatherLevel.Clear);
            paused.Paused = true;
            Assert.That(_mix.Evaluate(paused).Music, Is.EqualTo(0.35f).Within(Tolerance));
        }

        [Test]
        public void Pause_TurnsTheWorldDown_ButNotOff() {
            MixState paused = Riding(WeatherLevel.Downpour);
            paused.Paused = true;
            MixLevels playing = _mix.Evaluate(Riding(WeatherLevel.Downpour));
            MixLevels held = _mix.Evaluate(paused);
            Assert.That(held.Rain, Is.GreaterThan(0f).And.LessThan(playing.Rain));
            Assert.That(held.Engine, Is.GreaterThan(0f).And.LessThan(playing.Engine));
            Assert.That(held.Traffic, Is.GreaterThan(0f).And.LessThan(playing.Traffic));
        }

        [Test]
        public void TheTrafficBedGrowsWithTheDensity() {
            MixState empty = Riding(WeatherLevel.Clear);
            empty.TrafficDensity = 0f;
            MixState rushHour = Riding(WeatherLevel.Clear);
            rushHour.TrafficDensity = 2f;
            Assert.That(_mix.Evaluate(empty).Traffic, Is.EqualTo(0.2f).Within(Tolerance));
            Assert.That(_mix.Evaluate(rushHour).Traffic, Is.EqualTo(0.7f).Within(Tolerance), "0.2 + 0.25 × 2");
        }

        [Test]
        public void TheEngineIdlesWhenStopped_AndRisesWithTheSpeed() {
            MixState stopped = Riding(WeatherLevel.Clear);
            stopped.Speed = 0f;
            MixState flatOut = Riding(WeatherLevel.Clear);
            flatOut.Speed = 1f;
            MixLevels idle = _mix.Evaluate(stopped);
            MixLevels fast = _mix.Evaluate(flatOut);
            Assert.That(idle.Engine, Is.GreaterThan(0f), "a stopped bike still idles");
            Assert.That(fast.Engine, Is.GreaterThan(idle.Engine));
        }

        [TestCase(0f, 0)]
        [TestCase(0.3f, 0)]
        [TestCase(0.4375f, 1, Description = "the curb lane's 7 of 16 m/s: 2nd")]
        [TestCase(0.6875f, 2, Description = "the middle lane's 11 m/s: 3rd")]
        [TestCase(1f, 3, Description = "flat out in 4th")]
        public void TheGearFollowsTheSpeed_FromAStop(float speed, int gear) =>
            Assert.That(_mix.Gear(0, speed), Is.EqualTo(gear));

        [Test]
        public void SlowingDown_TheGearBelowGoesBackIn_OnlyWellUnderItsTopSpeed() {
            Assert.That(_mix.Gear(1, 0.34f), Is.EqualTo(1), "just under 1st's top speed of 0.35: 2nd stays in");
            Assert.That(_mix.Gear(1, 0.27f), Is.EqualTo(0), "under 0.8 of it");
            Assert.That(_mix.Gear(3, 0.1f), Is.EqualTo(0), "a crash takes the speed away at once: straight down to 1st");
        }

        [Test]
        public void TheRevsRiseWithTheSpeedInAGear_AndDropInTheNextOne() {
            Assert.That(_mix.Rpm(0, 0.3f, false), Is.GreaterThan(_mix.Rpm(0, 0.2f, false)));
            Assert.That(_mix.Rpm(0, 0.35f, false), Is.EqualTo(5500f).Within(0.01f), "1st's top speed: the shift rpm");
            Assert.That(_mix.Rpm(1, 0.35f, false), Is.EqualTo(5500f * 0.35f / 0.59f).Within(0.01f), "the same speed in 2nd");
            Assert.That(_mix.Rpm(3, 1f, false), Is.EqualTo(5500f).Within(0.01f), "top speed in 4th");
        }

        [Test]
        public void TheEngineIdlesAtAStop_AndTheThrottleRevsItAgainstTheClutch() {
            Assert.That(_mix.Rpm(0, 0f, false), Is.EqualTo(1400f));
            Assert.That(_mix.Rpm(0, 0f, true), Is.EqualTo(2600f));
            Assert.That(_mix.Rpm(3, 0.1f, false), Is.EqualTo(1400f), "never under idle");
        }

        [Test]
        public void TheIdleLoopGivesWayToTheRunningLoop_AsTheRevsRise() {
            Assert.That(_mix.RunShare(1400f), Is.EqualTo(0f));
            Assert.That(_mix.RunShare(2300f), Is.EqualTo(0.5f).Within(Tolerance), "halfway from 1800 to 2800");
            Assert.That(_mix.RunShare(4000f), Is.EqualTo(1f));
        }

        [Test]
        public void AGearChange_DipsTheEngine_AndLetsItBack() {
            Assert.That(_mix.ShiftGain(_mix.ShiftTime), Is.EqualTo(0.35f).Within(Tolerance));
            Assert.That(_mix.ShiftGain(_mix.ShiftTime / 2f), Is.EqualTo(0.675f).Within(Tolerance));
            Assert.That(_mix.ShiftGain(0f), Is.EqualTo(1f));
        }

        [Test]
        public void TheGearsAndRevsAreTheAssetsNumbers() {
            var so = new SerializedObject(_mix);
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

            Assert.That(_mix.Gear(0, 1f), Is.EqualTo(1), "no third gear");
            Assert.That(_mix.Gear(1, 0.3f), Is.EqualTo(1));
            Assert.That(_mix.Gear(1, 0.2f), Is.EqualTo(0));
            Assert.That(_mix.Rpm(0, 0f, false), Is.EqualTo(1000f));
            Assert.That(_mix.Rpm(0, 0f, true), Is.EqualTo(3000f));
            Assert.That(_mix.Rpm(1, 0.6f, false), Is.EqualTo(4800f).Within(0.01f));
            Assert.That(_mix.RunShare(1500f), Is.EqualTo(0.5f).Within(Tolerance));
            Assert.That(_mix.ShiftGain(0.5f), Is.EqualTo(0.5f).Within(Tolerance));
        }

        [Test]
        public void TheThrottleIsHeard() {
            MixState open = Riding(WeatherLevel.Clear);
            open.Throttle = true;
            Assert.That(_mix.Evaluate(open).Engine, Is.GreaterThan(_mix.Evaluate(Riding(WeatherLevel.Clear)).Engine));
        }

        [Test]
        public void TheEngineIsOffInTheArrivalScene() {
            MixState parked = Riding(WeatherLevel.Clear);
            parked.EngineOn = false;
            Assert.That(_mix.Evaluate(parked).Engine, Is.EqualTo(0f));
        }

        [Test]
        public void TheRaincoatRustlesOnlyWhileItChanges() {
            MixState changing = Riding(WeatherLevel.Rain);
            changing.ChangingCoat = true;
            Assert.That(_mix.Evaluate(changing).Rustle, Is.GreaterThan(0f));
            Assert.That(_mix.Evaluate(Riding(WeatherLevel.Rain)).Rustle, Is.EqualTo(0f));
        }
    }
}
