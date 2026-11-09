using System.Collections;
using ItRained.Core;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The Low quality level in the real Main scene: half the rain, no visor drops, the mirror every other frame.</summary>
    public sealed class QualitySceneTests {
        private int _levelBefore;
        private GameManager _game;

        [UnitySetUp]
        public IEnumerator SetUp() {
            _levelBefore = QualitySettings.GetQualityLevel();
            QualitySettings.SetQualityLevel(System.Array.IndexOf(QualitySettings.names, "Mobile"), true);
            yield return SceneManager.LoadSceneAsync("Main");
            yield return null;
            _game = Object.FindFirstObjectByType<GameManager>();
        }

        [TearDown]
        public void TearDown() => QualitySettings.SetQualityLevel(_levelBefore, true);

        [Test]
        public void Low_PicksTheLowProfile() => Assert.That(_game.Quality.QualityLevel, Is.EqualTo("Mobile"));

        [Test]
        public void Low_HalvesTheRain() {
            WeatherGreybox weather = Object.FindFirstObjectByType<WeatherGreybox>();
            Assert.That(weather.Rain.main.maxParticles, Is.EqualTo(1500), "3000 on High");
        }

        [UnityTest]
        public IEnumerator Low_RendersTheMirrorEveryOtherFrame() {
            Camera mirror = GameObject.Find("MirrorCamera").GetComponent<Camera>();
            var rendered = new bool[4];
            for (int i = 0; i < rendered.Length; i++) {
                yield return null;
                rendered[i] = mirror.enabled;
            }
            Assert.That(rendered, Has.Exactly(2).True, "two of four frames");
            Assert.That(rendered[0], Is.Not.EqualTo(rendered[1]), "alternating");
        }
    }
}
