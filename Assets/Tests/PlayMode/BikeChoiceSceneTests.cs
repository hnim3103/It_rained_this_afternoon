using System.Collections;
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
        private GameManager _game;

        private IEnumerator Load(string bike, int colour = -1) {
            var store = new MemoryStore();
            if (bike != null) {
                new Progress(store).Bike = bike;
            }
            new Progress(store).BikeColour = colour;
            GameManager.StoreOverride = store;
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            yield return null;   // the scene's first cockpit is gone by the next frame
        }

        [TearDown]
        public void TearDown() => GameManager.StoreOverride = new MemoryStore();

        private static Cockpit[] ActiveCockpits() =>
            Object.FindObjectsByType<Cockpit>(FindObjectsSortMode.None).Where(c => c.gameObject.activeInHierarchy).ToArray();

        [UnityTest]
        public IEnumerator PickingTheCub_RidesTheCubCockpit_AndArrivesOnACub() => RidesAndArrivesOn("Cub");

        [UnityTest]
        public IEnumerator PickingTheWave_RidesTheWaveCockpit_AndArrivesOnAWave() => RidesAndArrivesOn("Wave");

        [UnityTest]
        public IEnumerator PickingTheVision_RidesTheVisionCockpit_AndArrivesOnAVision() => RidesAndArrivesOn("Vision");

        private IEnumerator RidesAndArrivesOn(string bike) {
            yield return Load(bike);
            Assert.That(_game.Cockpit.name, Is.EqualTo($"Cockpit{bike}"));
            Assert.That(ActiveCockpits(), Is.EqualTo(new[] { _game.Cockpit }), "only the chosen cockpit, the scene's Dream is gone");
            Assert.That(_game.Director.StandIn.Looks[_game.Director.Look].name, Is.EqualTo(bike), "the arrival scene's bike");
        }

        [UnityTest]
        public IEnumerator WithNoChoice_TheDreamIsRidden() {
            yield return Load(null);
            Assert.That(_game.Cockpit.name, Is.EqualTo("CockpitDream"));
            Assert.That(ActiveCockpits(), Has.Length.EqualTo(1));
            Assert.That(_game.Director.StandIn.Looks[_game.Director.Look].name, Is.EqualTo("Dream"));
        }

        [UnityTest]
        public IEnumerator PickingAColour_PaintsTheCockpitAndTheArrivalBike() {
            yield return Load("Cub", colour: 8);   // sign red
            Vector2 red = BodyPaint.SwatchUv(8);
            foreach (MeshFilter part in _game.Cockpit.GetComponentsInChildren<MeshFilter>(true)) {
                if (part.name == "Front" || part.name == "Apron") {   // the cover turns with the bars, the apron stays
                    Assert.That(part.sharedMesh.uv, Has.Some.EqualTo(red), $"{part.name} is red");
                    Assert.That(part.sharedMesh.uv, Has.None.EqualTo(BodyPaint.SwatchUv(66)), $"{part.name}: none of the Cub's navy is left");
                }
            }
            foreach (MeshFilter part in _game.Director.StandInLook.GetComponentsInChildren<MeshFilter>(true)) {
                Assert.That(part.sharedMesh.uv, Has.Some.EqualTo(red), $"{part.name}: the arrival Cub is red");
                Assert.That(part.sharedMesh.uv, Has.None.EqualTo(BodyPaint.SwatchUv(48)), $"{part.name}: the arrival Cub's navy is gone");
            }
        }

        // One bike in the cockpit and in the arrival scenes (designer, 2026-11-23): with no colour picked, its own colour.
        [UnityTest]
        public IEnumerator WithNoColour_TheArrivalBikeWearsTheCockpitsColour() {
            yield return Load("Wave");
            foreach (MeshFilter part in _game.Director.StandInLook.GetComponentsInChildren<MeshFilter>(true)) {
                Assert.That(part.sharedMesh.uv, Has.Some.EqualTo(BodyPaint.SwatchUv(68)), $"{part.name}: the cockpit Wave's blue");
                Assert.That(part.sharedMesh.uv, Has.None.EqualTo(BodyPaint.SwatchUv(14)), $"{part.name}: the traffic Wave's red");
            }
        }
    }
}
