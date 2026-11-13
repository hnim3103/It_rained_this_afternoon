using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>Repainting a bike's body: only the vertices on its body swatch move to the chosen one.</summary>
    public sealed class BodyPaintTests {
        private const int Body = 12, Chrome = 7, Red = 8;

        private static Mesh TwoColours() {
            var mesh = new Mesh {
                vertices = new[] { Vector3.zero, Vector3.right, Vector3.up, Vector3.one },
                uv = new[] { BodyPaint.SwatchUv(Body), BodyPaint.SwatchUv(Body), BodyPaint.SwatchUv(Chrome), BodyPaint.SwatchUv(Chrome) },
                triangles = new[] { 0, 1, 2, 1, 3, 2 },
            };
            return mesh;
        }

        [Test]
        public void SwatchUv_MatchesTheBuildScripts() {   // swatch_uv in RawAssets/*/build_*.py
            Assert.That(BodyPaint.SwatchUv(0), Is.EqualTo(new Vector2(0.5f / 32f, 1f - 0.5f / 32f)));
            Assert.That(BodyPaint.SwatchUv(12), Is.EqualTo(new Vector2(4.5f / 32f, 1f - 1.5f / 32f)));
        }

        [Test]
        public void Repainting_MovesOnlyTheBody_OnACopy() {
            Mesh mesh = TwoColours();
            Mesh painted = BodyPaint.Repainted(mesh, Body, Red);
            Assert.That(painted, Is.Not.SameAs(mesh), "the shared model stays as it is");
            Assert.That(painted.uv, Is.EqualTo(new[] { BodyPaint.SwatchUv(Red), BodyPaint.SwatchUv(Red), BodyPaint.SwatchUv(Chrome), BodyPaint.SwatchUv(Chrome) }));
            Assert.That(mesh.uv[0], Is.EqualTo(BodyPaint.SwatchUv(Body)));
        }

        [Test]
        public void AMeshWithoutTheBodyColour_IsLeftAlone() {
            Mesh mesh = TwoColours();
            Assert.That(BodyPaint.Repainted(mesh, Red, Body), Is.SameAs(mesh));
        }
    }
}
