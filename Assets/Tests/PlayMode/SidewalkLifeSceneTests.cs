using System.Collections;
using System.Linq;
using ItRained.Core;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The people sheltering under the awnings in the real Main scene, on the downpour of the ?stress level.</summary>
    public sealed class SidewalkLifeSceneTests {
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
            _game.StartLevel(UnityEditor.AssetDatabase.LoadAssetAtPath<LevelConfig>("Assets/Data/Debug/StressTest.asset"));
            Time.timeScale = TimeScale;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
        }

        [TearDown]
        public void TearDown() => Time.timeScale = 1f;

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = PlayModeSetUp.Clock;
            while (!done()) {
                Assert.That(PlayModeSetUp.Clock - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        [UnityTest]
        public IEnumerator InADownpour_PeopleShelterOnTheSidewalk_MadeOnceAndNeverMoreThanThirty() {
            int made = _game.Life.Created;
            Assert.That(made, Is.LessThanOrEqualTo(30));
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Life.Crowd.Count > 0, "people under the awnings");
            float until = Time.time + 30f;
            while (Time.time < until && _game.Flow.State == SessionState.Playing) {
                Transform[] standing = _game.Life.People.Where(person => person.gameObject.activeSelf).ToArray();
                Assert.That(standing.Length, Is.EqualTo(_game.Life.Crowd.Count).And.LessThanOrEqualTo(30));
                foreach (Transform person in standing) {
                    Assert.That(person.gameObject.layer, Is.EqualTo(LayerMask.NameToLayer("Decoration")));
                    Assert.That(person.position.x, Is.GreaterThan(_game.Street.transform.position.x + 5f), "on the curb-side sidewalk");
                }
                yield return null;
            }
            Assert.That(_game.Life.Created, Is.EqualTo(made), "nothing made after the warm-up");
        }
    }
}
