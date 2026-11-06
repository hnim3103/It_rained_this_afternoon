using System.Collections;
using ItRained.Core;
using ItRained.Player;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>
    /// Reaching the destination in the real Main scene, on a 40 m test level with no traffic: the game parks the bike
    /// at the curb, freezes the clock and both stats, plays the scene and then shows the result.
    /// </summary>
    public sealed class ArrivalSceneTests {
        private const float TimeScale = 4f;
        private const float Timeout = 20f;   // real seconds for any wait
        private const float LevelDistance = 40f;

        private GameManager _game;
        private ScriptedRideInput _rider;
        private LevelConfig _level;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindAnyObjectByType<GameManager>();
            _rider = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            _game.Input = _rider;
            yield return null;
            _level = ScriptableObject.CreateInstance<LevelConfig>();
            _level.Configure(1, "Test", "Test", LevelDistance, 100f, 100f, 100f, 0f, _game.Level.Weather, new TrafficSettings());
            _game.StartLevel(_level);
            Time.timeScale = TimeScale;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
        }

        [TearDown]
        public void TearDown() {
            Time.timeScale = 1f;
            Object.Destroy(_level);
        }

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = Time.realtimeSinceStartup;
            while (!done()) {
                Assert.That(Time.realtimeSinceStartup - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        private IEnumerator RideToTheEnd() {
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Flow.State == SessionState.Arriving, "arriving");
            _rider.Commands = new RideCommands { Throttle = true, Steer = 1f };   // the player's input must not matter now
        }

        [UnityTest]
        public IEnumerator ReachingTheDestination_ParksAtTheCurb_ThenShowsTheResult() {
            yield return RideToTheEnd();
            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Won));
            yield return WaitUntil(() => _game.Flow.State == SessionState.Result, "the result");
            BikeMotion bike = _game.Bike.Motion;
            Assert.That(bike.IsStopped, Is.True, "stopped");
            Assert.That(bike.DistanceToCurb, Is.LessThan(AutoPark.CurbGap + 0.05f), "at the curb");
            Assert.That(bike.Distance, Is.EqualTo(LevelDistance + new SessionTuning().ParkDistance).Within(2f), "on the spot");
        }

        [UnityTest]
        public IEnumerator WhileArriving_TheClockAndBothStatsAreFrozen() {
            yield return RideToTheEnd();
            float time = _game.Run.TimeLeft;
            float wet = _game.Status.Meter.Wetness;
            float embarrassment = _game.Status.Meter.Embarrassment;
            yield return new WaitForSeconds(0.5f);
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Arriving));
            Assert.That(_game.Run.TimeLeft, Is.EqualTo(time));
            Assert.That(_game.Status.Meter.Wetness, Is.EqualTo(wet));
            Assert.That(_game.Status.Meter.Embarrassment, Is.EqualTo(embarrassment));
        }

        [UnityTest]
        public IEnumerator TheCamera_MovesOutToThirdPerson_AndTheCockpitHides() {
            Vector3 eye = _game.Bike.transform.InverseTransformPoint(Camera.main.transform.position);
            yield return RideToTheEnd();
            yield return WaitUntil(() => _game.Arrival.CameraBlend >= 1f, "the camera out");
            Vector3 now = _game.Bike.transform.InverseTransformPoint(Camera.main.transform.position);
            Assert.That(Vector3.Distance(eye, now), Is.GreaterThan(3f), "well away from the rider's eyes");
            Assert.That(_game.Cockpit.gameObject.activeInHierarchy, Is.False, "the first-person cockpit is hidden");
        }

        [UnityTest]
        public IEnumerator Skipping_GoesToTheLine_ThenToTheResult() {   // Enter: first the line, then on
            yield return RideToTheEnd();
            _game.SkipArrival();
            yield return null;
            Assert.That(_game.Arrival.Phase, Is.EqualTo(CutscenePhase.Lines));
            _game.SkipArrival();
            yield return null;
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Result));
        }

        [UnityTest]
        public IEnumerator Losing_FadesToTheDestination_ParksThere_AndKeepsTheOutcome() {   // story_plan.md §7
            var late = ScriptableObject.CreateInstance<LevelConfig>();
            late.Configure(1, "Test", "Test", 400f, 1f, 100f, 100f, 0f, _game.Level.Weather, new TrafficSettings());
            _game.StartLevel(late);
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
            _rider.Commands = new RideCommands { Throttle = true };   // far from the line when the clock runs out
            yield return WaitUntil(() => _game.Flow.State == SessionState.Arriving, "the clock running out");
            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Late));
            Assert.That(_game.Arrival.Phase, Is.EqualTo(CutscenePhase.Fade));
            yield return WaitUntil(() => _game.Arrival.Phase != CutscenePhase.Fade, "the fade");
            float spot = 400f + new SessionTuning().ParkDistance;
            Assert.That(_game.Bike.Motion.Distance, Is.EqualTo(spot - new SessionTuning().ApproachDistance).Within(1f),
                "moved just before the destination");
            yield return WaitUntil(() => _game.Flow.State == SessionState.Result, "the result");
            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Late), "the result still says late");
            Assert.That(_game.Bike.Motion.Distance, Is.EqualTo(spot).Within(2f), "parked on the spot");
            Object.Destroy(late);
        }

        [UnityTest]
        public IEnumerator Restart_AfterArriving_PutsTheRiderBackOnTheBike() {
            yield return RideToTheEnd();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Result, "the result");
            _game.Restart();
            yield return null;
            Assert.That(_game.Cockpit.gameObject.activeInHierarchy, Is.True, "first person again");
            Vector3 eye = _game.Bike.transform.InverseTransformPoint(Camera.main.transform.position);
            Assert.That(eye.y, Is.EqualTo(1.3f).Within(0.05f), "camera back at eye height");
        }
    }
}
