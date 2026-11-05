using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Assembles the four 50 m street segments and merges each into a Road and a Decoration mesh, one submesh per
    /// material. Buildings, props and trees come from SimplePoly City (Assets/ThirdParty, imported from the Asset Store,
    /// not in Git); the road, power poles and wires from our kit (RawAssets/Street/build_street_kit.py).
    /// Layout rules: Docs/art_direction.md.
    /// </summary>
    public static class StreetSegmentBuilder {
        private const string ModelFolder = "Assets/Art/Models";
        private const string KitFolder = "Assets/Art/Models/Street";
        private const string PackFolder = "Assets/ThirdParty/SimplePolyCity/Prefab";
        private const string MeshFolder = "Assets/Art/Models/Street/Segments";
        private const string PrefabFolder = "Assets/Prefabs/Environment";
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";

        // Authoring layout, not game tuning: a different seed gives a different street.
        private static readonly (string Name, int Seed)[] Segments = { ("SegmentA", 11), ("SegmentB", 23), ("SegmentC", 37), ("SegmentD", 41) };
        private const float Length = 50f;
        private const float FacadeX = 8f;         // back edge of the sidewalk
        private const float SidewalkX = 4.9f;     // front edge of the sidewalk, behind the curb
        private const float PoleX = 5.2f;
        private const float TreeX = -7f;          // grass strip beyond the median
        private static readonly float[] PoleZ = { 0f, 25f };
        private const float StreetLightYaw = 90f;   // arm over the road

        // "Ours/..." = our palette models under Assets/Art/Models; anything else = a SimplePoly City prefab.
        // Our tube houses are listed twice so they make up most of the street; the pack's narrow shops fill in.
        private static readonly string[] TubeHouses = { "Ours/Houses/TubeHouseA", "Ours/Houses/TubeHouseB", "Ours/Houses/TubeHouseC", "Ours/Houses/TubeHouseD" };
        private static readonly string[] Buildings = {
            "Ours/Houses/TubeHouseA", "Ours/Houses/TubeHouseB", "Ours/Houses/TubeHouseC", "Ours/Houses/TubeHouseD",
            "Ours/Houses/TubeHouseA", "Ours/Houses/TubeHouseB", "Ours/Houses/TubeHouseC", "Ours/Houses/TubeHouseD",
            "Buildings/Building_Bar", "Buildings/Building_Restaurant", "Buildings/Building_Drug Store",
            "Buildings/Building_Chicken Shop", "Buildings/Building_Bakery",
            "Buildings/Building Sky_small_color01", "Buildings/Building Sky_small_color02",
        };
        private static readonly string[] Trees = { "Natures/Natures_Big Tree", "Natures/Natures_Big Tree", "Natures/Natures_Bush_01" };
        private static readonly string[] Awnings = { "Ours/Props/AwningTarpBlue", "Ours/Props/AwningTarpOrange" };
        private static readonly string[] Stools = { "Ours/Props/StoolPlasticRed", "Ours/Props/StoolPlasticRed", "Ours/Props/StoolPlasticBlue" };

        private sealed class Batch {
            public readonly Dictionary<Material, List<CombineInstance>> ByMaterial = new Dictionary<Material, List<CombineInstance>>();
        }

        [MenuItem("It Rained/Art/Build Street Segments")]
        public static void BuildAll() {
            ConfigureKitImport();
            if (!AssetDatabase.IsValidFolder(MeshFolder)) {
                AssetDatabase.CreateFolder(KitFolder, "Segments");
            }
            foreach (var (name, seed) in Segments) {
                Build(name, seed);
            }
            AssetDatabase.SaveAssets();
        }

        private static void ConfigureKitImport() {
            foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { ModelFolder })) {
                var importer = (ModelImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                if (importer.materialImportMode == ModelImporterMaterialImportMode.None && !importer.importAnimation) {
                    continue;
                }
                importer.materialImportMode = ModelImporterMaterialImportMode.None;
                importer.importAnimation = false;
                importer.animationType = ModelImporterAnimationType.None;
                importer.importCameras = false;
                importer.importLights = false;
                importer.SaveAndReimport();
            }
        }

        private static void Build(string name, int seed) {
            var random = new System.Random(seed);
            var road = new Batch();
            var decoration = new Batch();
            var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);

            AddKit(road, "RoadSegment", Vector3.zero, palette);
            for (float z = 0f; z < Length; z += 10f) {   // the pack's 3 m sidewalk, 10 m tiles
                AddPrefab(road, "Roads/Road Sidewalk", 0f, b => new Vector3(SidewalkX - b.min.x, -b.max.y + 0.15f, z - b.min.z));
            }
            foreach (float z in PoleZ) {
                AddKit(decoration, "PowerPole", new Vector3(PoleX, 0f, z), palette);
                AddKit(decoration, "WireBundle", new Vector3(PoleX, 0f, z), palette);
            }

            // Shopfronts face +Z in the pack; turned -90° they face the road (-X), their width runs along the street.
            int last = -1;
            float cursor = 0f;
            while (cursor < Length) {
                int pick;
                do {
                    pick = random.Next(Buildings.Length);
                } while (pick == last);
                float width = Size(Buildings[pick], -90f).z;
                if (cursor + width > Length + 1f) {
                    if (Length - cursor < 7f) {
                        break;   // what is left becomes a hẻm, a narrow alley
                    }
                    continue;
                }
                float start = cursor;
                bool tubeHouse = System.Array.IndexOf(TubeHouses, Buildings[pick]) >= 0;
                // tube houses: facade (pivot) on the back edge of the sidewalk; pack shops: their front bound there
                AddPrefab(decoration, Buildings[pick], -90f, tubeHouse
                    ? (System.Func<Bounds, Vector3>)(b => new Vector3(FacadeX, 0f, start + width / 2f))
                    : b => new Vector3(FacadeX + 0.2f - b.min.x, -b.min.y, start - b.min.z));
                float centre = start + width / 2f;
                if (Mathf.Abs(centre - 25f) > 3f && centre > 3f && centre < Length - 3f) {
                    AddShopFront(decoration, random, start, width, tubeHouse);
                }
                last = pick;
                cursor += width + (random.NextDouble() < 0.2 ? 1.5f : 0f);   // now and then a hẻm between houses
            }

            AddPrefab(decoration, "Props/Props_Street Light", StreetLightYaw, b => new Vector3(PoleX - b.center.x, 0.15f - b.min.y, 12.5f - b.center.z));
            for (float z = 4f + (float)random.NextDouble() * 4f; z < Length - 2f; z += 9f + (float)random.NextDouble() * 5f) {
                string tree = Trees[random.Next(Trees.Length)];
                float zz = z;
                AddPrefab(decoration, tree, random.Next(4) * 90f, b => new Vector3(TreeX - b.center.x, -b.min.y, zz - b.center.z));
            }

            var root = new GameObject(name);
            Part(root, "Road", Merge($"{name}_Road", road, out Material[] roadMaterials), roadMaterials, 0, false);
            Part(root, "Decoration", Merge($"{name}_Decoration", decoration, out Material[] decorationMaterials), decorationMaterials,
                LayerMask.NameToLayer("Decoration"), true);
            PrefabUtility.SaveAsPrefabAsset(root, $"{PrefabFolder}/{name}.prefab");
            Object.DestroyImmediate(root);
        }

        /// <summary>The sidewalk in front of one building: a café under a tarp, a food cart, parked bikes or pots.</summary>
        private static void AddShopFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            float centre = start + width / 2f;
            double roll = random.NextDouble();
            if (tubeHouse && roll < 0.4) {   // a sidewalk café: tarp awning, low table, plastic stools
                AddPrefab(decoration, Awnings[random.Next(Awnings.Length)], -90f, b => new Vector3(FacadeX, 0.15f, centre));
                AddPrefab(decoration, "Ours/Props/TableLowMetal", random.Next(4) * 90f, b => new Vector3(6.6f - b.center.x, 0.15f - b.min.y, centre - b.center.z));
                int stools = 2 + random.Next(3);
                for (int i = 0; i < stools; i++) {
                    float angle = (i + (float)random.NextDouble() * 0.3f) * Mathf.PI * 2f / stools;
                    var spot = new Vector3(6.6f + Mathf.Cos(angle) * 0.6f, 0.15f, centre + Mathf.Sin(angle) * 0.6f);
                    AddPrefab(decoration, Stools[random.Next(Stools.Length)], random.Next(360), b => spot - new Vector3(b.center.x, b.min.y, b.center.z) + new Vector3(0f, 0f, 0f));
                }
            }
            else if (roll < 0.55) {
                if (tubeHouse && random.NextDouble() < 0.5) {
                    AddPrefab(decoration, Awnings[random.Next(Awnings.Length)], -90f, b => new Vector3(FacadeX, 0.15f, centre));
                }
                AddPrefab(decoration, "Ours/Props/FoodCart", 90f, b => new Vector3(6.3f - b.center.x, 0.15f - b.min.y, centre - b.center.z));
            }
            else if (roll < 0.8) {   // parked nose-out toward the road, side by side
                int bikes = 1 + random.Next(width > 4f ? 3 : 2);
                for (int i = 0; i < bikes; i++) {
                    float z = start + 0.8f + i * 0.9f;
                    AddPrefab(decoration, "Ours/Props/ParkedMotorbike", 0f, b => new Vector3(6.9f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
            if (random.NextDouble() < 0.35) {
                string pot = random.NextDouble() < 0.5 ? "Ours/Props/PlantPotLarge" : "Ours/Props/PlantPotSmall";
                AddPrefab(decoration, pot, 0f, b => new Vector3(FacadeX - 0.4f - b.center.x, 0.15f - b.min.y, start + width - 0.5f - b.center.z));
            }
        }

        private static void AddKit(Batch into, string piece, Vector3 position, Material material) {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{KitFolder}/{piece}.fbx");
            Debug.Assert(mesh != null, $"missing kit piece {piece}; run RawAssets/Street/build_street_kit.py");
            Add(into, material, new CombineInstance { mesh = mesh, transform = Matrix4x4.Translate(position) });
        }

        private static Vector3 Size(string prefab, float yaw) {
            GameObject temp = Spawn(prefab, yaw);
            Vector3 size = Bounds(temp).size;
            Object.DestroyImmediate(temp);
            return size;
        }

        /// <summary>Places a pack prefab turned by yaw; place() gets its bounds at the origin and returns the offset.</summary>
        private static void AddPrefab(Batch into, string prefab, float yaw, System.Func<Bounds, Vector3> place) {
            GameObject temp = Spawn(prefab, yaw);
            temp.transform.position = place(Bounds(temp));
            foreach (var renderer in temp.GetComponentsInChildren<MeshRenderer>()) {
                var mesh = renderer.GetComponent<MeshFilter>().sharedMesh;
                Material[] materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length && i < mesh.subMeshCount; i++) {
                    Add(into, materials[i], new CombineInstance { mesh = mesh, subMeshIndex = i, transform = renderer.localToWorldMatrix });
                }
            }
            Object.DestroyImmediate(temp);
        }

        private static GameObject Spawn(string prefab, float yaw) {
            bool ours = prefab.StartsWith("Ours/");
            string path = ours ? $"{ModelFolder}/{prefab.Substring(5)}.fbx" : $"{PackFolder}/{prefab}.prefab";
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            Debug.Assert(asset != null, ours ? $"missing {path}: run its RawAssets build script"
                : $"missing {prefab}: import SimplePoly City into Assets/ThirdParty/SimplePolyCity");
            var temp = Object.Instantiate(asset);
            temp.transform.SetPositionAndRotation(Vector3.zero, Quaternion.Euler(0f, yaw, 0f));
            if (ours) {
                var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
                foreach (var renderer in temp.GetComponentsInChildren<MeshRenderer>()) {
                    renderer.sharedMaterial = palette;
                }
            }
            return temp;
        }

        private static Bounds Bounds(GameObject go) {
            var renderers = go.GetComponentsInChildren<Renderer>();
            Bounds bounds = renderers[0].bounds;
            foreach (var renderer in renderers) {
                bounds.Encapsulate(renderer.bounds);
            }
            return bounds;
        }

        private static void Add(Batch into, Material material, CombineInstance part) {
            if (!into.ByMaterial.TryGetValue(material, out var list)) {
                into.ByMaterial[material] = list = new List<CombineInstance>();
            }
            list.Add(part);
        }

        private static Mesh Merge(string name, Batch batch, out Material[] materials) {
            var groups = new List<CombineInstance>();
            var used = new List<Material>();
            var temps = new List<Mesh>();
            foreach (var pair in batch.ByMaterial) {
                var group = new Mesh { indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
                group.CombineMeshes(pair.Value.ToArray(), mergeSubMeshes: true, useMatrices: true);
                groups.Add(new CombineInstance { mesh = group, transform = Matrix4x4.identity });
                used.Add(pair.Key);
                temps.Add(group);
            }
            // Rebuild an existing asset in place: keeps its GUID for the prefab, and Clear() makes the GPU copy refresh
            // (CopySerialized left the old vertex buffer on screen with the new UVs).
            string path = $"{MeshFolder}/{name}.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            bool isNew = mesh == null;
            if (isNew) {
                mesh = new Mesh();
            }
            mesh.Clear();
            mesh.name = name;
            mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.CombineMeshes(groups.ToArray(), mergeSubMeshes: false, useMatrices: false);
            mesh.RecalculateBounds();
            temps.ForEach(Object.DestroyImmediate);
            materials = used.ToArray();
            if (isNew) {
                AssetDatabase.CreateAsset(mesh, path);
            }
            else {
                EditorUtility.SetDirty(mesh);
            }
            return mesh;
        }

        private static void Part(GameObject root, string name, Mesh mesh, Material[] materials, int layer, bool castShadows) {
            var part = new GameObject(name) { layer = layer };
            part.transform.SetParent(root.transform, false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = part.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = materials;
            renderer.shadowCastingMode = castShadows ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
