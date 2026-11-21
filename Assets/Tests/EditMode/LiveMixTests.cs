using System.Collections.Generic;
using ItRained.Audio;
using ItRained.Traffic;
using ItRained.Weather;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>
    /// The mix over time with AudioMix's defaults (fade speed 1 a second, thunder 0.5–2 s after the flash) and
    /// EngineProfile's (the Honda Dream), or a scooter's CVT.
    /// </summary>
    public sealed class LiveMixTests {
        private const float Frame = 1f / 60f;
        private const float Tolerance = 0.0001f;

        private AudioMix _mix;
        private EngineProfile _engine;
        private LiveMix _live;
        private List<Cue> _played;

        [SetUp]
        public void SetUp() {
            _mix = ScriptableObject.CreateInstance<AudioMix>();
            _engine = ScriptableObject.CreateInstance<EngineProfile>();
            _played = new List<Cue>();
            _live = NewAttempt();
        }

        [TearDown]
        public void TearDown() {
            Object.DestroyImmediate(_mix);
            Object.DestroyImmediate(_engine);
        }

        private LiveMix NewAttempt() {
            var live = new LiveMix(_mix, _engine, seed: 7);
            live.Played += _played.Add;
            return live;
        }

        // In 1st gear, as a new attempt starts: no gear change among the sounds played.
        private static MixState Riding(WeatherLevel weather) =>
            new MixState { Weather = weather, TrafficDensity = 1f, Speed = 0.3f, EngineOn = true };

        private void MakeItACvt() {
            var so = new SerializedObject(_engine);
            so.FindProperty("_isCvt").boolValue = true;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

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
            MixLevels steady = _live.Levels;
            for (int frame = 0; frame < 3600; frame++) {
                _live.Tick(Frame, downpour);
                MixLevels levels = _live.Levels;
                Assert.That(levels.Rain, Is.EqualTo(settled.Rain).Within(Tolerance), "rain");
                Assert.That(levels.Engine, Is.EqualTo(settled.Engine).Within(Tolerance), "engine");
                Assert.That(levels.Traffic, Is.EqualTo(settled.Traffic).Within(Tolerance), "traffic");
                Assert.That(levels.Rustle, Is.EqualTo(settled.Rustle).Within(Tolerance), "rustle");
                Assert.That(levels.EngineRun, Is.GreaterThan(0f).And.EqualTo(steady.EngineRun).Within(Tolerance), "engine loop");
                Assert.That(levels.EngineRunPitch, Is.GreaterThan(0f).And.EqualTo(steady.EngineRunPitch).Within(Tolerance), "engine pitch");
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
        public void AtAStop_OnlyTheIdleLoopIsHeard_AsItWasRecorded() {
            MixState stopped = Riding(WeatherLevel.Clear);
            stopped.Speed = 0f;
            Run(_live, 1f, stopped);
            MixLevels levels = _live.Levels;
            Assert.That(levels.EngineRpm, Is.EqualTo(_engine.IdleRpm));
            Assert.That(levels.EngineIdle, Is.GreaterThan(0f).And.EqualTo(levels.Engine).Within(Tolerance));
            Assert.That(levels.EngineRun, Is.EqualTo(0f));
            Assert.That(levels.EngineIdlePitch, Is.EqualTo(1f).Within(Tolerance), "idle rpm = the idle loop's rpm");
        }

        [Test]
        public void PullingAway_TheRevsClimbInEveryGear_AndFallAtEachOfTheThreeChanges() {
            MixState state = Riding(WeatherLevel.Clear);
            state.Throttle = true;
            int falls = 0;
            bool wasFalling = false;
            float last = _live.Levels.EngineRpm;
            for (float t = 0f; t < 6f; t += Frame) {
                state.Speed = Mathf.Min(1f, t * 3f / 16f);   // BikeTuning: 3 m/s² up to 16 m/s
                _live.Tick(Frame, state);
                bool isFalling = _live.Levels.EngineRpm < last - 0.01f;
                if (isFalling && !wasFalling) {
                    falls++;
                }
                wasFalling = isFalling;
                last = _live.Levels.EngineRpm;
            }
            Assert.That(falls, Is.EqualTo(3), "the revs fall only at 1st → 2nd, 2nd → 3rd and 3rd → 4th");
            Assert.That(_played, Is.EqualTo(new[] { Cue.GearShift, Cue.GearShift, Cue.GearShift }));
            Assert.That(_live.Gear, Is.EqualTo(3));
            Assert.That(last, Is.EqualTo(5500f).Within(0.01f), "top speed in 4th");
            Assert.That(_live.Levels.EngineRunPitch, Is.EqualTo(5500f / _engine.RunLoopRpm).Within(Tolerance));
            Assert.That(_live.Levels.EngineIdle, Is.EqualTo(0f), "no idle thump in the revs");
        }

        [Test]
        public void AGearChange_DipsTheEngine_ClunksOnce_AndTheEngineComesBack() {
            MixState state = Riding(WeatherLevel.Clear);
            Run(_live, 2f, state);
            float before = _live.Levels.EngineRun;
            float revs = _live.Levels.EngineRpm;

            state.Speed = 0.4f;   // over 1st's top speed
            _live.Tick(Frame, state);
            Assert.That(_played, Is.EqualTo(new[] { Cue.GearShift }));
            Assert.That(_live.Levels.EngineRun, Is.GreaterThan(0f).And.LessThan(before * 0.5f), "never silent");
            Assert.That(_live.Levels.EngineRpm, Is.EqualTo(revs - _engine.RevSpeed * Frame).Within(0.01f), "the revs take a moment to fall");

            Run(_live, 1f, state);
            Assert.That(_played.Count, Is.EqualTo(1));
            Assert.That(_live.Levels.EngineRun, Is.EqualTo(_live.Levels.Engine).Within(Tolerance));
            Assert.That(_live.Levels.EngineRpm, Is.EqualTo(_engine.Rpm(1, 0.4f, false)).Within(0.01f).And.LessThan(revs));
        }

        [Test]
        public void BetweenIdleAndRevving_BothLoopsAreHeard_AtTheSameRevs() {
            MixState crawling = Riding(WeatherLevel.Clear);
            crawling.Speed = 2300f / 5500f * 0.35f;   // 2,300 rpm in 1st: halfway through the crossfade
            Run(_live, 2f, crawling);
            MixLevels levels = _live.Levels;
            Assert.That(levels.EngineIdle, Is.GreaterThan(0f));
            Assert.That(levels.EngineIdle, Is.EqualTo(levels.EngineRun).Within(Tolerance));
            Assert.That(levels.EngineIdle * levels.EngineIdle + levels.EngineRun * levels.EngineRun,
                Is.EqualTo(levels.Engine * levels.Engine).Within(Tolerance), "equal power");
            Assert.That(levels.EngineIdlePitch * _engine.IdleLoopRpm, Is.EqualTo(2300f).Within(0.5f));
            Assert.That(levels.EngineRunPitch * _engine.RunLoopRpm, Is.EqualTo(2300f).Within(0.5f));
        }

        [Test]
        public void TheLoopsRecordedRevs_AreTheAssetsNumbers() {
            var so = new SerializedObject(_engine);
            so.FindProperty("_idleLoopRpm").floatValue = 700f;
            so.FindProperty("_runLoopRpm").floatValue = 2800f;
            so.FindProperty("_revSpeed").floatValue = 100f;
            so.ApplyModifiedPropertiesWithoutUndo();
            MixState open = Riding(WeatherLevel.Clear);
            open.Speed = 0f;
            open.Throttle = true;
            _live.Tick(1f, open);
            Assert.That(_live.Levels.EngineRpm, Is.EqualTo(1500f).Within(0.01f), "100 rpm in a second, from idle");
            Assert.That(_live.Levels.EngineIdlePitch, Is.EqualTo(1500f / 700f).Within(Tolerance));
            Assert.That(_live.Levels.EngineRunPitch, Is.EqualTo(1500f / 2800f).Within(Tolerance));
        }

        [Test]
        public void ACvt_NeverChangesGear_AndItsRevsNeverFall_PullingAway() {
            MakeItACvt();
            MixState state = Riding(WeatherLevel.Clear);
            state.Throttle = true;
            float last = _live.Levels.EngineRpm;
            float atASecond = 0f;
            for (float t = 0f; t < 6f; t += Frame) {
                state.Speed = Mathf.Min(1f, t * 3f / 16f);   // BikeTuning: 3 m/s² up to 16 m/s
                _live.Tick(Frame, state);
                Assert.That(_live.Levels.EngineRpm, Is.GreaterThanOrEqualTo(last), "no rev drop");
                Assert.That(_live.Levels.EngineRun, Is.EqualTo(_live.Levels.Engine * Mathf.Sqrt(_engine.RunShare(_live.Levels.EngineRpm))).Within(Tolerance), "no dip");
                last = _live.Levels.EngineRpm;
                if (atASecond == 0f && t >= 1f) {
                    atASecond = last;
                }
            }
            Assert.That(_played, Is.Empty, "no gear pedal");
            Assert.That(_live.Gear, Is.EqualTo(0));
            Assert.That(last, Is.EqualTo(_engine.Rpm(0, 1f, true)).Within(0.01f));
            Assert.That(last - atASecond, Is.LessThan(0.2f * last), "the revs are up in the first second and hold while the speed builds");
        }

        [Test]
        public void ACvt_SlowingToAStop_GoesBackToIdle_WithoutAGearChange() {
            MakeItACvt();
            MixState state = Riding(WeatherLevel.Clear);
            state.Speed = 1f;
            state.Throttle = true;
            Run(_live, 2f, state);
            state.Throttle = false;
            for (float speed = 1f; speed > 0f; speed -= 0.5f * Frame) {
                state.Speed = speed;
                _live.Tick(Frame, state);
            }
            state.Speed = 0f;
            Run(_live, 1f, state);
            Assert.That(_played, Is.Empty);
            Assert.That(_live.Levels.EngineRpm, Is.EqualTo(_engine.IdleRpm));
        }

        [Test]
        public void AQuieterBike_IsQuieter_AtTheSameMix() {
            Run(_live, 2f, Riding(WeatherLevel.Clear));
            float dream = _live.Levels.EngineRun;
            var so = new SerializedObject(_engine);
            so.FindProperty("_volume").floatValue = 0.5f;
            so.ApplyModifiedPropertiesWithoutUndo();
            LiveMix quiet = NewAttempt();
            Run(quiet, 2f, Riding(WeatherLevel.Clear));
            Assert.That(quiet.Levels.EngineRun, Is.EqualTo(dream * 0.5f).Within(Tolerance));
            Assert.That(quiet.Levels.Engine, Is.EqualTo(_live.Levels.Engine).Within(Tolerance), "the mix itself is the same");
        }

        [Test]
        public void AParkedBike_ChangesGearInSilence() {
            MixState parked = Riding(WeatherLevel.Clear);
            parked.EngineOn = false;
            parked.Speed = 0.4f;
            Run(_live, 1f, parked);
            Assert.That(_played, Is.Empty);
            Assert.That(_live.Levels.EngineRun, Is.EqualTo(0f));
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
