using System.Collections;
using ItRained.Core;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The Main scene saves a won level's stars (so the next level opens in the menu) and goes back to the menu.</summary>
    public sealed class ProgressSceneTests {
        private const float Timeout = 20f;   // real seconds for any wait

        private MemoryStore _store;
        private GameManager _game;

        [UnitySetUp]
        public IEnumerator SetUp() {
            _store = new MemoryStore();
            GameManager.StoreOverride = _store;
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            _game.Input = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            yield return null;
        }

        [TearDown]
        public void TearDown() {
            GameManager.StoreOverride = new MemoryStore();
            Time.timeScale = 1f;
        }

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = Time.realtimeSinceStartup;
            while (!done()) {
                Assert.That(Time.realtimeSinceStartup - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        [UnityTest]
        public IEnumerator WinningALevel_SavesItsStars_AndOpensTheNext() {
            Assume.That(_game.Level.Number, Is.EqualTo(1));
            var progress = new Progress(_store);
            Assert.That(progress.IsOpen(2), Is.False, "level 2 is locked before the win");

            Time.timeScale = 4f;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
            _game.Bike.Motion.PlaceAt(_game.Level.Distance + 1f, 5f);   // across the line, dry and early
            yield return WaitUntil(() => _game.Flow.State == SessionState.Arriving, "the win");

            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Won));
            Assert.That(progress.Stars(1), Is.EqualTo(_game.Run.Stars).And.GreaterThan(0), "saved");
            Assert.That(progress.IsOpen(2), Is.True, "level 2 opens");
        }

        [UnityTest]
        public IEnumerator BackToMenu_LoadsTheMenu() {
            _game.BackToMenu();
            yield return WaitUntil(() => SceneManager.GetActiveScene().name == "Menu", "the menu");
        }
    }
}
