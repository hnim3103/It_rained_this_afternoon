using System.Collections;
using ItRained.Core;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The first-person cockpit in the real Main scene: needle, throttle grip, poncho sleeves, mirror glass.</summary>
    public sealed class CockpitSceneTests {
        private const float TimeScale = 5f;
        private const float Timeout = 15f;   // real seconds for any wait

        private GameManager _game;
        private ScriptedRideInput _rider;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindAnyObjectByType<GameManager>();
            _rider = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            _game.Input = _rider;
            yield return null;
            Time.timeScale = TimeScale;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
        }

        [TearDown]
        public void TearDown() => Time.timeScale = 1f;

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = Time.realtimeSinceStartup;
            while (!done()) {
                Assert.That(Time.realtimeSinceStartup - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        [UnityTest]
        public IEnumerator Riding_TurnsTheNeedle() {
            Quaternion rest = _game.Cockpit.Needle.localRotation;
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Bike.Motion.Speed > 6f, "6 m/s");   // the curb lane tops out at 7 m/s
            yield return new WaitForSeconds(0.5f);
            Assert.That(Quaternion.Angle(rest, _game.Cockpit.Needle.localRotation), Is.GreaterThan(35f),
                "about 49° round the dial at 6 m/s (21.6 km/h)");
        }

        [UnityTest]
        public IEnumerator HoldingTheThrottle_TwistsTheGrip() {
            Quaternion rest = _game.Cockpit.Throttle.localRotation;
            _rider.Commands = new RideCommands { Throttle = true };
            yield return new WaitForSeconds(0.5f);
            Assert.That(Quaternion.Angle(rest, _game.Cockpit.Throttle.localRotation), Is.EqualTo(25f).Within(1f));
            _rider.Commands = new RideCommands();
            yield return new WaitForSeconds(0.5f);
            Assert.That(Quaternion.Angle(rest, _game.Cockpit.Throttle.localRotation), Is.LessThan(1f));
        }

        [UnityTest]
        public IEnumerator PuttingTheCoatOn_ShowsThePonchoSleeves() {
            Assert.That(_game.Cockpit.ShowsPoncho, Is.False, "bare arms at the start");
            _rider.Commands = new RideCommands { Throttle = true, Steer = -1f };   // into the curb, as a player would
            yield return WaitUntil(() => _game.Bike.Motion.DistanceToCurb < 0.3f, "reaching the curb");
            _rider.Commands = new RideCommands { Brake = true };
            yield return WaitUntil(() => _game.Bike.Motion.IsStopped, "stopping");
            _rider.Commands = new RideCommands { HoldRaincoat = true };
            yield return WaitUntil(() => _game.Raincoat.Change.IsWorn, "the coat on");
            yield return null;
            Assert.That(_game.Cockpit.ShowsPoncho, Is.True);
        }

        [UnityTest]
        public IEnumerator TheMirrorGlass_ShowsTheRearCamera() {
            yield return null;
            Assert.That(_game.Cockpit.MirrorGlass, Has.Length.EqualTo(2));
            foreach (Renderer glass in _game.Cockpit.MirrorGlass) {
                Assert.That(glass.sharedMaterial.GetTexture("_BaseMap"), Is.Not.Null.And.InstanceOf<RenderTexture>(), glass.name);
                Assert.That(glass.gameObject.activeInHierarchy, Is.True, glass.name);
            }
        }
    }
}
