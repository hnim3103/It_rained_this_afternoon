using System.Collections;
using System.Linq;
using ItRained.Core;
using ItRained.Environment;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The wet road in the real Main scene: the street's Road meshes on shared runtime copies that follow the wetness.</summary>
    public sealed class WetRoadSceneTests {
        private static readonly int Smoothness = Shader.PropertyToID("_Smoothness");
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

        private WetRoad _wet;
        private MeshRenderer[] _roads;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            yield return null;   // Start: the street is built, the weather view applied once
            GameManager game = Object.FindFirstObjectByType<GameManager>();
            _wet = game.Street.GetComponent<WetRoad>();
            _roads = game.Street.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name == "Road").ToArray();
        }

        [Test]
        public void EveryRoadMesh_UsesTheSharedWetCopies() {
            Assert.That(_wet, Is.Not.Null, "WetRoad on the Street");
            Assert.That(_roads, Is.Not.Empty);
            Assert.That(_wet.Materials, Is.Not.Empty);
            foreach (MeshRenderer road in _roads) {
                foreach (Material material in road.sharedMaterials) {
                    if (material == null) {
                        continue;   // an Asset Store pack's material, absent in CI (Assets/ThirdParty is not in Git)
                    }
                    Assert.That(_wet.Materials, Does.Contain(material), $"{road.transform.parent.name}: {material.name}");
                }
            }
        }

        [Test]
        public void Soaked_IsSmoothAndDark_AndDryingRestoresTheMaterial() {
            Material copy = _wet.Materials.First();   // the asphalt (pack) locally, the kit's Palette in CI
            _wet.Apply(0f, 0.85f, 0.7f);
            float drySmoothness = copy.GetFloat(Smoothness);
            Color dryColor = copy.GetColor(BaseColor);

            _wet.Apply(1f, 0.85f, 0.7f);
            Assert.That(copy.GetFloat(Smoothness), Is.EqualTo(Mathf.Max(drySmoothness, 0.85f)).Within(1e-4f));
            Assert.That(copy.GetColor(BaseColor).r, Is.EqualTo(dryColor.r * 0.7f).Within(1e-4f));

            _wet.Apply(0f, 0.85f, 0.7f);
            Assert.That(copy.GetFloat(Smoothness), Is.EqualTo(drySmoothness).Within(1e-4f));
            Assert.That(copy.GetColor(BaseColor) == dryColor, Is.True);
        }
    }
}
