using System.Collections;
using ItRained.Core;
using ItRained.Player;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>Traffic in the real Main scene; time runs 10× so traffic builds up in a couple of real seconds.</summary>
    public sealed class TrafficSceneTests {
        private const float TimeScale = 10f;
        private const float Timeout = 15f;   // real seconds for any wait

        private GameManager _game;
        private ScriptedRideInput _rider;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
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
        public IEnumerator Traffic_ShowsOneObjectPerVehicle() {
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Traffic.Flow.Vehicles.Count >= 3, "three vehicles");
            Assert.That(_game.Traffic.Active, Is.EqualTo(_game.Traffic.Flow.Vehicles.Count));
        }

        [UnityTest]
        public IEnumerator Restart_ClearsTheTraffic() {
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Traffic.Flow.Vehicles.Count > 0, "a vehicle");
            _game.Restart();
            Assert.That(_game.Traffic.Flow.Vehicles, Is.Empty);
            Assert.That(_game.Traffic.Active, Is.EqualTo(0));
        }

        [UnityTest]
        public IEnumerator ACrash_CostsControlFlashesRedAndShakesTheView() {
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Bike.Motion.Speed > 5f, "speed");
            BikeMotion bike = _game.Bike.Motion;
            _game.Traffic.Flow.Add(VehicleKind.Car, bike.Lane, bike.Distance + 2f, 0f);   // parked right on the bike
            yield return null;
            Assert.That(bike.HasControl, Is.False, "control lost");
            Assert.That(_game.Flash.Alpha, Is.GreaterThan(0f), "red flash");
            Assert.That(_game.Camera.ShakeState.Trauma, Is.GreaterThan(0f), "the view shakes");
            yield return WaitUntil(() => _game.Flash.Alpha == 0f, "the flash to fade");
            yield return WaitUntil(() => _game.Camera.ShakeState.Trauma == 0f, "the shake to die out");
        }

        [UnityTest]
        public IEnumerator AfterWarmUp_NothingIsInstantiated() {   // 20 per type warmed up; about 30 game seconds of traffic
            int warmed = _game.Traffic.Created;
            _rider.Commands = new RideCommands { Throttle = true };
            float until = Time.time + 30f;
            yield return WaitUntil(() => Time.time > until || _game.Flow.State != SessionState.Playing, "30 s of play");
            Assert.That(_game.Traffic.Created, Is.EqualTo(warmed));
        }
    }
}
