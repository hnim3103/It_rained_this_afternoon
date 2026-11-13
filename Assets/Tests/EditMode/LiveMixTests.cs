using System.Collections.Generic;
using ItRained.Audio;
using ItRained.Traffic;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The mix over time with AudioMix's defaults: fade speed 1 a second, thunder 0.5–2 s after the flash.</summary>
    public sealed class LiveMixTests {
        private const float Frame = 1f / 60f;
        private const float Tolerance = 0.0001f;

        private AudioMix _mix;
        private LiveMix _live;
        private List<Cue> _played;

        [SetUp]
        public void SetUp() {
            _mix = ScriptableObject.CreateInstance<AudioMix>();
            _played = new List<Cue>();
            _live = NewAttempt();
        }

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_mix);

        private LiveMix NewAttempt() {
            var live = new LiveMix(_mix, seed: 7);
            live.Played += _played.Add;
            return live;
        }

        private static MixState Riding(WeatherLevel weather) =>
            new MixState { Weather = weather, TrafficDensity = 1f, Speed = 0.5f, EngineOn = true };

        private static void Run(LiveMix live, float seconds, MixState state) {
            for (float t = 0f; t < seconds; t += Frame) {
                live.Tick(Frame, state);
            }
        }

        [Test]
        public void TheRainFadesIn_AtTheFadeSpeed() {
            _live.Tick(0.25f, Riding(WeatherLevel.Downpour));
            Assert.That(_live.Levels.Rain, Is.EqualTo(0.25f).Within(Tolerance), "1 a second");
            Run(_live, 2f, Riding(WeatherLevel.Downpour));
            Assert.That(_live.Levels.Rain, Is.EqualTo(1f).Within(Tolerance));
        }

        [Test]
        public void TheRainFadesOut_WhenItClears() {
            Run(_live, 2f, Riding(WeatherLevel.Downpour));
            Run(_live, 2f, Riding(WeatherLevel.Clear));
            Assert.That(_live.Levels.Rain, Is.EqualTo(0f).Within(Tolerance));
        }

        [Test]
        public void TheLoopsNeverDrop_WhileTheirConditionHolds() {   // a minute of downpour: no loop plays once and goes quiet
            MixState downpour = Riding(WeatherLevel.Downpour);
            downpour.ChangingCoat = true;
            Run(_live, 2f, downpour);
            MixLevels settled = _mix.Evaluate(downpour);
            for (int frame = 0; frame < 3600; frame++) {
                _live.Tick(Frame, downpour);
                MixLevels levels = _live.Levels;
                Assert.That(levels.Rain, Is.EqualTo(settled.Rain).Within(Tolerance), "rain");
                Assert.That(levels.Engine, Is.EqualTo(settled.Engine).Within(Tolerance), "engine");
                Assert.That(levels.Traffic, Is.EqualTo(settled.Traffic).Within(Tolerance), "traffic");
                Assert.That(levels.Rustle, Is.EqualTo(settled.Rustle).Within(Tolerance), "rustle");
                Assert.That(levels.EnginePitch, Is.GreaterThan(0f), "engine pitch");
            }
        }

        [Test]
        public void TheEngineAndTheTrafficAreHeard_FromTheFirstSecondOfARide() {
            Run(_live, 1f, Riding(WeatherLevel.Clear));
            Assert.That(_live.Levels.Engine, Is.GreaterThan(0f));
            Assert.That(_live.Levels.Traffic, Is.GreaterThan(0f));
        }

        [Test]
        public void ARestart_BringsBackTheStartMix() {
            Run(_live, 2f, Riding(WeatherLevel.Clear));
            MixLevels firstStart = _live.Levels;
            Run(_live, 5f, Riding(WeatherLevel.Downpour));

            LiveMix again = NewAttempt();   // what AudioDirector.Begin does
            Run(again, 2f, Riding(WeatherLevel.Clear));

            Assert.That(again.Levels.Rain, Is.EqualTo(0f).Within(Tolerance), "the last attempt's rain is gone");
            Assert.That(again.Levels.Music, Is.EqualTo(firstStart.Music).Within(Tolerance), "music back up");
            Assert.That(again.Levels.Engine, Is.EqualTo(firstStart.Engine).Within(Tolerance), "engine");
            Assert.That(again.Levels.Traffic, Is.EqualTo(firstStart.Traffic).Within(Tolerance), "traffic");
        }

        [Test]
        public void TheRustle_StopsOnRelease_AndComesBackOnTheNextChange() {
            MixState changing = Riding(WeatherLevel.Rain);
            changing.ChangingCoat = true;
            _live.Tick(Frame, changing);
            Assert.That(_live.Levels.Rustle, Is.EqualTo(_mix.RustleVolume).Within(Tolerance));
            _live.Tick(Frame, Riding(WeatherLevel.Rain));
            Assert.That(_live.Levels.Rustle, Is.EqualTo(0f), "E released, or the change finished");
            _live.Tick(Frame, changing);
            Assert.That(_live.Levels.Rustle, Is.EqualTo(_mix.RustleVolume).Within(Tolerance), "the second change rustles too");
        }

        [Test]
        public void EveryCrash_AsksForItsSound() {
            _live.Crash();
            _live.Crash();
            _live.Crash();
            Assert.That(_played, Is.EqualTo(new[] { Cue.Crash, Cue.Crash, Cue.Crash }));
        }

        [Test]
        public void EveryHonk_AsksForAHorn_HighForMotorbikesLowForTheRest() {
            _live.Horn(VehicleKind.Motorbike);
            _live.Horn(VehicleKind.Car);
            _live.Horn(VehicleKind.Bus);
            _live.Horn(VehicleKind.Motorbike);
            Assert.That(_played, Is.EqualTo(new[] { Cue.HornHigh, Cue.HornLow, Cue.HornLow, Cue.HornHigh }));
        }

        [Test]
        public void Thunder_FollowsTheLightningByHalfToTwoSeconds() {
            _live.Lightning();
            _live.Tick(0.49f, Riding(WeatherLevel.Clear));
            Assert.That(_played, Is.Empty, "light is faster than sound");
            _live.Tick(1.52f, Riding(WeatherLevel.Clear));
            Assert.That(_played, Is.EqualTo(new[] { Cue.ThunderA }));
            Run(_live, 5f, Riding(WeatherLevel.Clear));
            Assert.That(_played.Count, Is.EqualTo(1), "one flash, one thunder");
        }

        [Test]
        public void EveryLightning_GetsItsThunder_AlternatingTheTwoClips() {
            for (int strike = 0; strike < 4; strike++) {
                _live.Lightning();
                Run(_live, 2.1f, Riding(WeatherLevel.Clear));
            }
            Assert.That(_played, Is.EqualTo(new[] { Cue.ThunderA, Cue.ThunderB, Cue.ThunderA, Cue.ThunderB }));
        }

        [Test]
        public void ASecondFlash_DoesNotSwallowTheFirstThunder() {
            _live.Lightning();
            _live.Lightning();
            Run(_live, 2.1f, Riding(WeatherLevel.Clear));
            Assert.That(_played.Count, Is.EqualTo(2));
        }

        [Test]
        public void Thunder_WaitsOutAPause() {
            MixState paused = Riding(WeatherLevel.Clear);
            paused.Paused = true;
            _live.Lightning();
            Run(_live, 5f, paused);
            Assert.That(_played, Is.Empty);
            Run(_live, 2.1f, Riding(WeatherLevel.Clear));
            Assert.That(_played.Count, Is.EqualTo(1));
        }

        [Test]
        public void Typing_BlipsEveryFewLetters_OnEveryLine() {
            int perBlip = _mix.LettersPerBlip;
            for (int line = 0; line < 2; line++) {
                _live.Typing(0);   // a new line starts from no letters
                for (int letters = 1; letters <= perBlip * 3; letters++) {
                    _live.Typing(letters);
                    _live.Typing(letters);   // a frame without a new letter
                }
            }
            Assert.That(_played.Count, Is.EqualTo(6), "three blips a line");
            Assert.That(_played, Is.All.EqualTo(Cue.TypeBlip));
        }
    }
}
