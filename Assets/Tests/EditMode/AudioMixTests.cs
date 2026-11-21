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

        [Test]
        public void EveryBikeHasItsEngine_AndAnUnknownOneGetsTheDreams() {
            var dream = ScriptableObject.CreateInstance<EngineProfile>();
            var vision = ScriptableObject.CreateInstance<EngineProfile>();
            var so = new SerializedObject(_mix);
            SerializedProperty engines = so.FindProperty("_engines");
            engines.arraySize = 2;
            engines.GetArrayElementAtIndex(0).FindPropertyRelative("Bike").stringValue = "Dream";
            engines.GetArrayElementAtIndex(0).FindPropertyRelative("Engine").objectReferenceValue = dream;
            engines.GetArrayElementAtIndex(1).FindPropertyRelative("Bike").stringValue = "Vision";
            engines.GetArrayElementAtIndex(1).FindPropertyRelative("Engine").objectReferenceValue = vision;
            so.ApplyModifiedPropertiesWithoutUndo();

            Assert.That(_mix.Engine("Vision"), Is.SameAs(vision));
            Assert.That(_mix.Engine("Dream"), Is.SameAs(dream));
            Assert.That(_mix.Engine("Moped"), Is.SameAs(dream), "a bike without an engine of its own");
            Assert.That(_mix.Engine(null), Is.SameAs(dream));
            Object.DestroyImmediate(dream);
            Object.DestroyImmediate(vision);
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
