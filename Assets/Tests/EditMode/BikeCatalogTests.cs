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
    }
}
