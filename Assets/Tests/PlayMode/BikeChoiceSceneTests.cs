using System.Collections;
using System.Collections.Generic;
using System.Linq;
using ItRained.Core;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The Main scene rides the bike picked in the menu (Progress.Bike), seen from the seat and in the arrival scene.</summary>
    public sealed class BikeChoiceSceneTests {
        private sealed class MemoryStore : IProgressStore {
            private readonly Dictionary<string, object> _values = new Dictionary<string, object>();
            public int GetInt(string key, int fallback) => _values.TryGetValue(key, out object v) ? (int)v : fallback;
            public void SetInt(string key, int value) => _values[key] = value;
            public float GetFloat(string key, float fallback) => _values.TryGetValue(key, out object v) ? (float)v : fallback;
            public void SetFloat(string key, float value) => _values[key] = value;
            public string GetString(string key, string fallback) => _values.TryGetValue(key, out object v) ? (string)v : fallback;
            public void SetString(string key, string value) => _values[key] = value;
            public void Save() { }
        }

        private GameManager _game;

        private IEnumerator Load(string bike) {
            var store = new MemoryStore();
            if (bike != null) {
                new Progress(store).Bike = bike;
            }
            GameManager.StoreOverride = store;
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            yield return null;   // the scene's first cockpit is gone by the next frame
        }

        [TearDown]
        public void TearDown() => GameManager.StoreOverride = null;

        private static Cockpit[] ActiveCockpits() =>
            Object.FindObjectsByType<Cockpit>(FindObjectsSortMode.None).Where(c => c.gameObject.activeInHierarchy).ToArray();

        [UnityTest]
        public IEnumerator PickingTheCub_RidesTheCubCockpit_AndArrivesOnACub() {
            yield return Load("Cub");
            Assert.That(_game.Cockpit.name, Is.EqualTo("CockpitCub"));
            Assert.That(ActiveCockpits(), Is.EqualTo(new[] { _game.Cockpit }), "only the chosen cockpit, the scene's Dream is gone");
            Assert.That(_game.Director.StandIn.Looks[_game.Director.Look].name, Is.EqualTo("Cub"), "the arrival scene's bike");
        }

        [UnityTest]
        public IEnumerator WithNoChoice_TheDreamIsRidden() {
            yield return Load(null);
            Assert.That(_game.Cockpit.name, Is.EqualTo("CockpitDream"));
            Assert.That(ActiveCockpits(), Has.Length.EqualTo(1));
            Assert.That(_game.Director.StandIn.Looks[_game.Director.Look].name, Is.EqualTo("Dream"));
        }
    }
}
