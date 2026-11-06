using System.IO;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Assembles the story cast and destination sets into prefabs. A character is its FBX parts parented joint to joint
    /// from RawAssets/Characters/&lt;name&gt;_joints.json (so code can pose it); a destination is its set plus its sign quad.
    /// Models: RawAssets/Characters/build_cast*.py and RawAssets/Destinations/build_destinations.py.
    /// </summary>
    public static class StoryPrefabBuilder {
        private const string JointFolder = "RawAssets/Characters";
        private const string CharacterModels = "Assets/Art/Models/Characters";
        private const string DestinationModels = "Assets/Art/Models/Destinations";
        private const string CharacterPrefabs = "Assets/Prefabs/Characters";
        private const string DestinationPrefabs = "Assets/Prefabs/Destinations";
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";
        private const string SignMaterial = "Assets/Art/Materials/SignAtlas.mat";

        // Set → its sign quad (null: none); the night house shares the day house's alley sign.
        private static readonly (string Set, string Sign)[] Destinations = {
            ("OfficeEntrance", "OfficeEntranceSign"), ("TechLobby", "TechLobbySign"), ("GardenCafe", "GardenCafeSign"), ("FamilyHouse", "HemSign"),
            ("FamilyHouseNight", "HemSign"), ("QuanNhau", "QuanNhauSign"), ("LanHouse", "LanHouseSign"),
            ("OfficeInterior", null),
        };

        [System.Serializable]
        private sealed class JointFile {
            public Part[] parts;
        }

        [System.Serializable]
        private sealed class Part {
            public string name;
            public string parent;
            public float[] localPosition;
        }

        [MenuItem("It Rained/Art/Build Story Prefabs")]
        public static void BuildAll() {
            Directory.CreateDirectory(CharacterPrefabs);
            Directory.CreateDirectory(DestinationPrefabs);
            var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
            var sign = AssetDatabase.LoadAssetAtPath<Material>(SignMaterial);
            int built = 0;
            foreach (string file in Directory.GetFiles(JointFolder, "*_joints.json")) {
                built += BuildCharacter(file, palette) ? 1 : 0;
            }
            foreach (var (set, signName) in Destinations) {
                built += BuildDestination(set, signName, palette, sign) ? 1 : 0;
            }
            AssetDatabase.SaveAssets();
            Debug.Log($"Story prefabs: {built} built");
        }

        private static bool BuildCharacter(string jointFile, Material palette) {
            var joints = JsonUtility.FromJson<JointFile>(File.ReadAllText(jointFile));
            if (joints?.parts == null || joints.parts.Length == 0) {
                Debug.LogError($"{jointFile}: no parts");
                return false;
            }
            // The root part (Hips, DogBody) names the character: "BossHips" → "Boss".
            Part rootPart = System.Array.Find(joints.parts, p => string.IsNullOrEmpty(p.parent));
            string name = Path.GetFileName(jointFile).Replace("_joints.json", "");
            name = char.ToUpperInvariant(name[0]) + name.Substring(1);
            name = rootPart != null && rootPart.name.StartsWith(name, System.StringComparison.OrdinalIgnoreCase)
                ? rootPart.name.Substring(0, name.Length) : name;

            var root = new GameObject(name);
            var made = new System.Collections.Generic.Dictionary<string, Transform>();
            try {
                foreach (Part part in joints.parts) {
                    var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{CharacterModels}/{part.name}.fbx");
                    if (mesh == null) {
                        Debug.LogError($"{name}: missing {part.name}.fbx");
                        return false;
                    }
                    var go = new GameObject(part.name.Substring(name.Length));   // "BossHead" → "Head"
                    go.AddComponent<MeshFilter>().sharedMesh = mesh;
                    go.AddComponent<MeshRenderer>().sharedMaterial = palette;
                    made[part.name] = go.transform;
                }
                // Parents come before children in the files, but parent by lookup so order never matters.
                foreach (Part part in joints.parts) {
                    Transform parent = string.IsNullOrEmpty(part.parent) ? root.transform : made[part.parent];
                    made[part.name].SetParent(parent, false);
                    float[] p = part.localPosition;
                    made[part.name].localPosition = new Vector3(p[0], p[1], p[2]);
                }
                PrefabUtility.SaveAsPrefabAsset(root, $"{CharacterPrefabs}/{name}.prefab");
                return true;
            }
            finally {
                Object.DestroyImmediate(root);
            }
        }

        // The office front was built with the boss, so it sits with the characters.
        private static Mesh DestinationMesh(string name) =>
            AssetDatabase.LoadAssetAtPath<Mesh>($"{DestinationModels}/{name}.fbx") ??
            AssetDatabase.LoadAssetAtPath<Mesh>($"{CharacterModels}/{name}.fbx");

        private static bool BuildDestination(string set, string signName, Material palette, Material sign) {
            var mesh = DestinationMesh(set);
            if (mesh == null) {
                Debug.LogError($"missing destination {set}.fbx");
                return false;
            }
            var root = new GameObject(set);
            try {
                root.AddComponent<MeshFilter>().sharedMesh = mesh;
                root.AddComponent<MeshRenderer>().sharedMaterial = palette;
                if (signName != null) {
                    var signMesh = DestinationMesh(signName);
                    var signGo = new GameObject("Sign");
                    signGo.transform.SetParent(root.transform, false);
                    signGo.AddComponent<MeshFilter>().sharedMesh = signMesh;
                    signGo.AddComponent<MeshRenderer>().sharedMaterial = sign;
                }
                PrefabUtility.SaveAsPrefabAsset(root, $"{DestinationPrefabs}/{set}.prefab");
                return true;
            }
            finally {
                Object.DestroyImmediate(root);
            }
        }
    }
}
