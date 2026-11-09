using System.Collections;
using System.Linq;
using ItRained.Core;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The Main scene plays the level picked in the menu (MenuChoice), or its own when nothing was picked.</summary>
    public sealed class MenuChoiceSceneTests {
        [TearDown]
        public void TearDown() => MenuChoice.Level = null;

        private static IEnumerator LoadMain() {
            yield return SceneManager.LoadSceneAsync("Main");
            yield return null;
        }

        [UnityTest]
        public IEnumerator PlaysTheLevelTheMenuChose() {
            yield return LoadMain();   // loads the seven levels the scene holds
            LevelConfig third = Resources.FindObjectsOfTypeAll<LevelConfig>().FirstOrDefault(level => level.Number == 3);
            Assume.That(third, Is.Not.Null, "level 3 is loaded with the scene");
            MenuChoice.Level = third;
            yield return LoadMain();
            Assert.That(Object.FindFirstObjectByType<GameManager>().Level, Is.SameAs(third));
        }

        [UnityTest]
        public IEnumerator NothingChosen_PlaysTheScenesOwnLevel() {
            MenuChoice.Level = null;
            yield return LoadMain();
            Assert.That(Object.FindFirstObjectByType<GameManager>().Level.Number, Is.EqualTo(1));
        }
    }
}
