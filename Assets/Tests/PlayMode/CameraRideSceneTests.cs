using System.Collections;
using ItRained.Core;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The real Main scene ridden in camera mode: a FakeHandTracker replays hand poses, merged with a scripted keyboard.</summary>
    public sealed class CameraRideSceneTests {
        private const float Timeout = 40f;   // game seconds for any wait

        private GameManager _game;
        private ScriptedRideInput _keys;
        private FakeHandTracker _tracker;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            _keys = new GameObject("ScriptedKeys").AddComponent<ScriptedRideInput>();
            _tracker = new FakeHandTracker();
            TestHands.Both(_tracker.Frame);   // level fists, as the menu's calibration left them
            yield return null;   // GameManager.Start: the level is on its intro, on the keyboard
            _game.Input = _keys;
            _game.UseHands(_tracker, TestHands.GripHeight());
        }

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = PlayModeSetUp.Clock;
            while (!done()) {
                Assert.That(PlayModeSetUp.Clock - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        private IEnumerator Play() {
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
        }

        [Test]
        public void ARide_ShowsTheCameraPreview() => Assert.That(_tracker.IsPreviewShown, Is.True);

        [UnityTest]
        public IEnumerator FistsInTheIntro_StartTheLevel() {
            Assert.That(_game.UsesHands, Is.True);
            yield return new WaitForSeconds(1.5f);
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Intro), "fists held over from the menu start nothing");

            // Let go, then grip for a second: one intro line at a time, like Enter, then the ride. The grip is held on real
            // time (CameraRideInput ticks on unscaled time), which a fast headless run outpaces tenfold on the frame clock,
            // so this cycle and its timeout follow the real clock.
            float start = Time.realtimeSinceStartup;
            while (_game.Flow.State == SessionState.Intro) {
                float now = Time.realtimeSinceStartup - start;
                Assert.That(now, Is.LessThan(Timeout), "timed out waiting for the level to start");
                bool letGo = Mathf.Repeat(now, 1.6f) < 0.3f;
                TestHands.Both(_tracker.Frame, letGo ? TestHands.Open : TestHands.Fist, letGo ? TestHands.Open : TestHands.Fist);
                yield return null;
            }
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Countdown));
        }

        [UnityTest]
        public IEnumerator TiltingRight_MovesTheBikeTowardTheCurb() {
            yield return Play();
            _keys.Commands.Steer = 1f;   // out of the curb lane on the keyboard first, on the hands' throttle
            yield return WaitUntil(() => _game.Bike.Motion.LanePosition > 1.2f, "the middle lane");
            _keys.Commands.Steer = 0f;
            float before = _game.Bike.Motion.LanePosition;
            TestHands.Both(_tracker.Frame, tilt: -20f);
            yield return WaitUntil(() => _game.Bike.Motion.LanePosition < before - 0.5f, "the bike to move toward the curb");
            Assert.That(_game.Bike.Motion.Speed, Is.GreaterThan(0f), "the fists keep the throttle open");
        }

        [UnityTest]
        public IEnumerator HandsAway_PauseTheRide_AndFistsResume() {
            yield return Play();
            TestHands.None(_tracker.Frame);
            yield return WaitUntil(() => _game.Flow.State == SessionState.Paused, "the pause");
            Assert.That(_game.HandPaused, Is.True);
            Assert.That(_game.Hud.IsPauseOpen, Is.True);

            TestHands.Both(_tracker.Frame);
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "fists to resume");
            Assert.That(_game.HandPaused, Is.False);
        }

        [UnityTest]
        public IEnumerator RaisedHandsStoppedAtTheCurb_PutTheCoatOn() {
            yield return Play();
            yield return WaitUntil(() => {   // the keyboard pulls over and stops; the hands then mime the poncho
                bool near = _game.Raincoat.Change.IsNearCurb(_game.Bike.Motion);
                _keys.Commands.Steer = near ? 0f : -1f;
                _keys.Commands.Brake = near;
                float hands = near ? TestHands.Open : TestHands.Fist;   // open palms brake, fists ride
                TestHands.Both(_tracker.Frame, hands, hands);
                return _game.Raincoat.Change.CanChange(_game.Bike.Motion);
            }, "stopped at the curb");
            TestHands.Both(_tracker.Frame, lift: 2f);
            yield return WaitUntil(() => _game.Raincoat.Change.IsWorn, "the raincoat");
        }
    }
}
