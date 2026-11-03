using System.Collections;
using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The real Main scene with a scripted rider; time runs 20× so a level-1 warning arrives in a couple of seconds.</summary>
    public sealed class GameSessionTests {
        private const float TimeScale = 20f;
        private const float Timeout = 15f;   // real seconds for any wait

        private GameManager _game;
        private ScriptedRideInput _rider;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            Assert.That(_game, Is.Not.Null, "Main has a GameManager");
            _rider = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            _game.Input = _rider;
            yield return null;   // GameManager.Start: the level is on its intro
            Time.timeScale = TimeScale;
        }

        [TearDown]
        public void TearDown() => Time.timeScale = 1f;

        private IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = Time.realtimeSinceStartup;
            while (!done()) {
                Assert.That(Time.realtimeSinceStartup - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        private IEnumerator Play() {
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
        }

        [UnityTest]
        public IEnumerator StartsOnTheIntro_AndPlaysAfterTheCountdown() {
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Intro));
            yield return Play();
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Bike.Motion.Speed > 1f, "the bike to move");
        }

        [UnityTest]
        public IEnumerator Restart_ClearsEveryTimer() {   // Review focus 2: a crash, half a coat change and a warning at once
            yield return Play();

            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Weather.Machine.Phase == WeatherPhase.Warning, "the first warning");
            _game.Bike.Motion.Crash();

            // Pull over to the curb and start the coat, then restart halfway through.
            yield return WaitUntil(() => {
                bool nearCurb = _game.Raincoat.Change.IsNearCurb(_game.Bike.Motion);
                _rider.Commands = new RideCommands { Throttle = !nearCurb, Brake = nearCurb, Steer = nearCurb ? 0f : -1f, HoldRaincoat = true };
                return _game.Raincoat.Change.Progress > 0.3f;
            }, "half a raincoat change");
            Assume.That(_game.Weather.Machine.Darkness, Is.GreaterThan(0f), "setup: the sky is dark");
            Assume.That(_game.Run.TimeLeft, Is.LessThan(_game.Level.TimeLimit), "setup: the clock ran");

            _rider.Commands = new RideCommands();
            _game.Restart();

            BikeMotion bike = _game.Bike.Motion;
            Assert.That(bike.Speed, Is.EqualTo(0f), "speed");
            Assert.That(bike.LanePosition, Is.EqualTo(0f), "lane");
            Assert.That(bike.Heading, Is.EqualTo(0f), "heading");
            Assert.That(bike.Distance, Is.EqualTo(0f), "distance");
            Assert.That(bike.HasControl, Is.True, "crash control loss");
            Assert.That(bike.IsImmune, Is.False, "crash immunity");
            Assert.That(bike.IsLocked, Is.False, "raincoat lock");
            Assert.That(_game.Raincoat.Change.IsWorn, Is.False, "coat");
            Assert.That(_game.Raincoat.Change.IsChanging, Is.False, "coat change");
            Assert.That(_game.Status.Meter.Wetness, Is.EqualTo(0f), "wetness");
            Assert.That(_game.Status.Meter.Embarrassment, Is.EqualTo(0f), "embarrassment");
            Assert.That(_game.Run.TimeLeft, Is.EqualTo(_game.Level.TimeLimit), "clock");
            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Playing), "outcome");
            Assert.That(_game.Weather.Machine.Phase, Is.EqualTo(WeatherPhase.Clear), "weather");
            Assert.That(_game.Weather.Machine.Darkness, Is.EqualTo(0f), "darkness");
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Countdown), "back to the countdown");
        }

        [UnityTest]
        public IEnumerator Restart_FromTheResult_PlaysAgain() {
            yield return Play();
            _game.Flow.Finish();
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Result));
            _game.Restart();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown after the restart");
        }

        [UnityTest]
        public IEnumerator ReachingALimit_EndsTheRunOnTheResultScreen() {
            yield return Play();
            _rider.Commands = new RideCommands { Throttle = true };   // no coat: level 1's rain soaks the rider
            yield return WaitUntil(() => _game.Flow.State == SessionState.Result, "the result screen");
            Assert.That(_game.Run.Outcome, Is.Not.EqualTo(RunOutcome.Playing));
            float frozen = _game.Bike.Motion.Distance;
            yield return null;
            Assert.That(_game.Bike.Motion.Distance, Is.EqualTo(frozen), "the result screen freezes the ride");
        }
    }
}
