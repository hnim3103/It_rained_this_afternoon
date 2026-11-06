using System.Collections;
using ItRained.Core;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The HUD in the real Main scene (designer, 2026-11-06): no speed (the cockpit dial shows it), and the two meters as bars with a percentage.</summary>
    public sealed class HudSceneTests {
        private GameManager _game;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindAnyObjectByType<GameManager>();
            yield return null;
            _game.Flow.Start();
            yield return null;
        }

        [UnityTest]
        public IEnumerator TheHud_ShowsNoSpeed_AndNoRawMeterNumbers() {
            yield return null;
            Assert.That(_game.Hud.StatsText, Does.Not.Contain("km/h"));
            Assert.That(_game.Hud.StatsText, Does.Not.Contain("/"), "no 31/70-style numbers");
        }

        [UnityTest]
        public IEnumerator BothBars_ShowTheirShareAsAPercent() {
            yield return null;
            Assert.That(_game.StatusBars.WetText, Is.EqualTo($"{Mathf.RoundToInt(_game.Status.Meter.WetShare * 100f)}%"));
            Assert.That(_game.StatusBars.EmbarrassmentText, Is.EqualTo($"{Mathf.RoundToInt(_game.Status.Meter.EmbarrassmentShare * 100f)}%"));
            Assert.That(_game.StatusBars.WetFill, Is.EqualTo(_game.Status.Meter.WetShare).Within(0.01f));
        }
    }
}
