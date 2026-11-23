using System.Linq;
using ItRained.Player;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The four classic bikes the menu offers (development_plan.md §0), each riding its own cockpit.</summary>
    public sealed class BikeCatalogTests {
        [Test]
        public void TheCatalog_OffersTheFourBikes_EachOnItsOwnCockpit() {
            var catalog = AssetDatabase.LoadAssetAtPath<BikeCatalog>("Assets/Data/Bikes/BikeCatalog.asset");
            Assert.That(catalog.Bikes.Select(b => b.Id), Is.EquivalentTo(new[] { "Dream", "Cub", "Wave", "Vision" }));
            foreach (BikeCatalog.Entry bike in catalog.Bikes) {
                Assert.That(bike.Cockpit, Is.Not.Null, bike.Id);
                Assert.That(bike.Cockpit.name, Is.EqualTo($"Cockpit{bike.Id}"), $"{bike.Id}: GameManager swaps cockpits by name");
            }
        }

        [Test]
        public void EveryCockpit_IsPaintedInItsBodySwatch_SoAColourPickRepaintsIt() {
            var catalog = AssetDatabase.LoadAssetAtPath<BikeCatalog>("Assets/Data/Bikes/BikeCatalog.asset");
            foreach (BikeCatalog.Entry bike in catalog.Bikes) {
                Mesh front = bike.Cockpit.GetComponentsInChildren<MeshFilter>(true).First(f => f.name == "Front").sharedMesh;
                Mesh painted = BodyPaint.Repainted(front, bike.CockpitBody, bike.CockpitBody == 0 ? 1 : 0);
                Assert.That(painted, Is.Not.SameAs(front), $"{bike.Id}: no face of its front is on swatch {bike.CockpitBody}");
                Object.DestroyImmediate(painted);
            }
        }

        // The arrival scenes show the player's bike as the traffic motorbike's look of the same name, in the cockpit's colour.
        [Test]
        public void EveryArrivalBike_IsPaintedInItsBodySwatch_SoItTakesTheCockpitsColour() {
            var catalog = AssetDatabase.LoadAssetAtPath<BikeCatalog>("Assets/Data/Bikes/BikeCatalog.asset");
            var motorbike = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Traffic/Motorbike.prefab");
            foreach (BikeCatalog.Entry bike in catalog.Bikes) {
                Transform look = motorbike.transform.Find($"Looks/{bike.Id}");
                Assert.That(look, Is.Not.Null, $"{bike.Id}: the motorbike has no look of that name");
                Mesh body = look.GetComponent<MeshFilter>().sharedMesh;
                Mesh painted = BodyPaint.Repainted(body, bike.StandInBody, bike.StandInBody == 0 ? 1 : 0);
                Assert.That(painted, Is.Not.SameAs(body), $"{bike.Id}: no face of its arrival bike is on swatch {bike.StandInBody}");
                Object.DestroyImmediate(painted);
            }
        }
    }
}
