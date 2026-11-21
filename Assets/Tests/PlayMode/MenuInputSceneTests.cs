using System.Collections;
using ItRained.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The menu's input choice: asked on the first Play; in the Editor the camera cannot run, so it explains and offers the keyboard.</summary>
    public sealed class MenuInputSceneTests {
        private MainMenu _menu;

        [UnitySetUp]
        public IEnumerator SetUp() {
            MainMenu.StoreOverride = new MemoryStore();
            yield return SceneManager.LoadSceneAsync("Menu");
            _menu = Object.FindFirstObjectByType<MainMenu>();
            yield return null;
        }

        [TearDown]
        public void TearDown() => MainMenu.StoreOverride = null;

        [UnityTest]
        public IEnumerator TheFirstPlay_AsksForTheInput() {
            _menu.Choose(_menu.NextLevel());
            yield return null;
            Assert.That(_menu.CurrentScreen, Is.SameAs(_menu.InputScreen));
        }

        [UnityTest]
        public IEnumerator ChoosingTheCamera_WhereItCannotRun_ExplainsAndOffersTheKeyboard() {
            _menu.Choose(_menu.NextLevel());
            _menu.CameraChoice.onClick.Invoke();
            yield return null;
            Assert.That(_menu.CurrentScreen, Is.SameAs(_menu.CameraScreen.gameObject));
            Assert.That(_menu.Progress.UseCamera, Is.True, "the choice is saved");
            Assert.That(_menu.CameraScreen.Setup.Step, Is.EqualTo(CameraSetupStep.Why), "the first time explains before asking");

            _menu.CameraScreen.PrimaryButton.onClick.Invoke();   // Bật camera
            yield return null;
            yield return null;
            Assert.That(_menu.CameraScreen.Setup.Step, Is.EqualTo(CameraSetupStep.Problem));
            Assert.That(_menu.CameraScreen.BodyText, Is.Not.Empty);
            Assert.That(_menu.CameraScreen.KeyboardButton.gameObject.activeSelf, Is.True);

            _menu.CameraScreen.KeyboardButton.onClick.Invoke();
            yield return null;
            Assert.That(_menu.Progress.UseCamera, Is.False);
            Assert.That(_menu.CurrentScreen, Is.SameAs(_menu.KeyboardScreen), "the keyboard's card, the first time");
        }
    }
}
