using System.Collections;
using ItRained.Core;
using ItRained.Player;
using ItRained.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>Level 1's hints in the real Main scene (phase 2 plan, task 8).</summary>
    public sealed class HintSceneTests {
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
            Time.timeScale = 4f;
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
        public IEnumerator Level1_StartsOnTheThrottleHint_ThenTheLaneHint() {
            Assume.That(_game.Level.Number, Is.EqualTo(1), "Main opens on level 1");
            yield return WaitUntil(() => _game.HintBar.Alpha >= 1f, "the hint to fade in");
            Assert.That(_game.HintBar.Shown, Is.EqualTo("Giữ W để chạy"));

            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Hints.Current == HintStep.ChangeLane, "the throttle lesson");
            yield return WaitUntil(() => _game.HintBar.Shown == "Giữ A để ra làn ngoài, nhanh hơn" && _game.HintBar.Alpha >= 1f,
                "the lane hint");
        }

        [Test]
        public void TheFont_HasEveryLetterOfTheHints() {
            var text = Resources.FindObjectsOfTypeAll<GameTextTable>()[0];
            var font = _game.HintBar.GetComponentInChildren<TMPro.TMP_Text>().font;
            foreach (string line in new[] { text.ThrottleHint, text.ChangeLaneHint, text.PullOverHint, text.HoldRaincoatHint, text.BackToSpeedHint }) {
                Assert.That(font.HasCharacters(line, out uint[] missing, true, true), Is.True,
                    $"\"{line}\" misses {(missing == null ? "" : string.Join(" ", missing))}");
            }
        }
    }
}
