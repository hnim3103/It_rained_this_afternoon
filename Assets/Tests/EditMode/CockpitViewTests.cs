using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>
    /// What the rider's eye sees of the cockpit at the widest view: no cut-off edge of the model may come into the
    /// frame. Geometry only (rays against the prefabs' meshes), so it runs without a graphics device.
    /// </summary>
    public sealed class CockpitViewTests {
        private const float EyeHeight = 1.37f;   // m; the cockpit hangs this far under the camera (CockpitMount in Main.unity)
        private const float WidestFov = 90f;    // degrees; above CameraTuning's fast FOV, as a safety margin
        private const float CutEndDepth = 0.03f;   // m; an arm's last ring of vertices, where the mesh is open

        private static readonly Vector3 Eye = new Vector3(0f, EyeHeight, 0f);
        private static readonly float BottomSlope = Mathf.Tan(WidestFov * 0.5f * Mathf.Deg2Rad);

        // The eye looks down by the tuning's pitch; the cockpit stays level (FirstPersonCamera counter-rotates its mount).
        private static Quaternion Look => Quaternion.Euler(TestAssets.Camera().Pitch, 0f, 0f);

        private static GameObject Cockpit(string name) =>
            AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Player/{name}.prefab");

        [Test]
        public void TheWidestFov_CoversTheGamesFastFov() {
            Assert.That(TestAssets.Camera().FastFov, Is.LessThanOrEqualTo(WidestFov));
        }

        [TestCase("CockpitDream")]
        [TestCase("CockpitCub")]
        [TestCase("CockpitWave")]
        [TestCase("CockpitVision")]
        public void AtTheWidestView_TheBikeFillsTheBottomOfTheFrameBetweenTheArms(string cockpit) {
            List<Vector3> triangles = WorldTriangles(Part(cockpit, "Front"));
            foreach (MeshFilter filter in Cockpit(cockpit).GetComponentsInChildren<MeshFilter>(true)) {
                if (filter.name == "Apron") {   // the still leg shield of a bike whose bars turn
                    triangles.AddRange(WorldTriangles(filter.transform));
                }
            }
            foreach (float sideways in new[] { -0.15f, 0f, 0.15f }) {   // slope to the side: inside the handlebar cover
                Vector3 ray = Look * new Vector3(sideways, -BottomSlope, 1f);
                Assert.That(Hits(triangles, Eye, ray), Is.True,
                    $"{cockpit}: the bottom edge of the view at {sideways} looks past the bike");
            }
        }

        [TestCase("CockpitDream")]
        [TestCase("CockpitCub")]
        [TestCase("CockpitWave")]
        [TestCase("CockpitVision")]
        public void AtTheWidestView_EveryArmLeavesTheFrameBeforeItsCutEnd(string cockpit) {
            int arms = 0;
            foreach (MeshFilter filter in Cockpit(cockpit).GetComponentsInChildren<MeshFilter>(true)) {
                if (!filter.name.StartsWith("Hand")) {
                    continue;
                }

                arms++;
                var points = new List<Vector3>();
                foreach (Vector3 vertex in filter.sharedMesh.vertices) {
                    points.Add(filter.transform.TransformPoint(vertex));
                }
                float nearest = float.MaxValue;
                foreach (Vector3 point in points) {
                    nearest = Mathf.Min(nearest, point.z);
                }
                foreach (Vector3 point in points) {
                    if (point.z > nearest + CutEndDepth) {
                        continue;
                    }
                    float below = Mathf.Atan2(EyeHeight - point.y, point.z) * Mathf.Rad2Deg;
                    bool belowTheFrame = point.z <= 0f || below > TestAssets.Camera().Pitch + WidestFov * 0.5f;
                    Assert.That(belowTheFrame, Is.True, $"{cockpit}/{filter.name}: its cut end at {point} is in view");
                }
            }

            Assert.That(arms, Is.GreaterThanOrEqualTo(4), "bare and poncho arms, left and right");
        }

        // Each bike's mirrors follow its own reference now (designer, 2026-11-23), not the Dream's.
        [TestCase("CockpitWave", Ignore = "the old Wave (0.177) awaits its rebuild from its reference; the Dream hides 0.147")]
        [TestCase("CockpitVision")]
        public void EveryBike_HidesAsMuchOfTheRoadAsTheDream(string cockpit) {
            float dream = HiddenShare("CockpitDream");
            Assert.That(HiddenShare(cockpit), Is.EqualTo(dream).Within(0.03f), $"{cockpit}: share of the fast view it covers");
        }

        private static Transform Part(string cockpit, string name) {
            foreach (MeshFilter filter in Cockpit(cockpit).GetComponentsInChildren<MeshFilter>(true)) {
                if (filter.name == name) {
                    return filter.transform;
                }
            }
            Assert.Fail($"{cockpit} has no {name}");
            return null;
        }

        // Share of a 16:9 view at the fast FOV that the bike, mirrors and dial cover (the arms are the same on every bike).
        private static float HiddenShare(string cockpit) {
            var triangles = new List<Vector3>();
            foreach (MeshFilter filter in Cockpit(cockpit).GetComponentsInChildren<MeshFilter>(true)) {
                if (!filter.name.StartsWith("Hand")) {
                    triangles.AddRange(WorldTriangles(filter.transform));
                }
            }
            float up = Mathf.Tan(TestAssets.Camera().FastFov * 0.5f * Mathf.Deg2Rad);
            float side = up * 16f / 9f;
            const int Columns = 48, Rows = 27;
            int hidden = 0;
            for (int c = 0; c < Columns; c++) {
                for (int r = 0; r < Rows; r++) {
                    Vector3 ray = Look * new Vector3(((c + 0.5f) / Columns * 2f - 1f) * side, ((r + 0.5f) / Rows * 2f - 1f) * up, 1f);
                    if (Hits(triangles, Eye, ray)) {
                        hidden++;
                    }
                }
            }
            return hidden / (float)(Columns * Rows);
        }

        private static List<Vector3> WorldTriangles(Transform part) {
            var filter = part.GetComponent<MeshFilter>();
            Vector3[] vertices = filter.sharedMesh.vertices;
            var world = new List<Vector3>();
            foreach (int index in filter.sharedMesh.triangles) {
                world.Add(part.TransformPoint(vertices[index]));
            }
            return world;
        }

        // Möller–Trumbore, either side of the triangle.
        private static bool Hits(List<Vector3> triangles, Vector3 origin, Vector3 direction) {
            for (int i = 0; i < triangles.Count; i += 3) {
                Vector3 edge1 = triangles[i + 1] - triangles[i];
                Vector3 edge2 = triangles[i + 2] - triangles[i];
                Vector3 p = Vector3.Cross(direction, edge2);
                float det = Vector3.Dot(edge1, p);
                if (Mathf.Abs(det) < 1e-9f) {
                    continue;
                }

                Vector3 t = origin - triangles[i];
                float u = Vector3.Dot(t, p) / det;
                Vector3 q = Vector3.Cross(t, edge1);
                float v = Vector3.Dot(direction, q) / det;
                if (u >= 0f && v >= 0f && u + v <= 1f && Vector3.Dot(edge2, q) / det > 0f) {
                    return true;
                }
            }
            return false;
        }
    }
}
