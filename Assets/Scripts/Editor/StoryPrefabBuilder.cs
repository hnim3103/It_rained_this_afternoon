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
        private const string PropPrefabs = "Assets/Prefabs/Props";
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";

        // Set -> its sign quad (null: none) and the quad's centre in the set's space, from the set's build script (the quads
        // are modelled round their own origin). The night house shares the day house's alley sign.
        private static readonly (string Set, string Sign, Vector3 Centre, Vector2 Size)[] Destinations = {
            ("OfficeEntrance", "OfficeEntranceSign", new Vector3(0f, 3.62f, 0.072f), new Vector2(3.2f, 0.6f)),     // build_boss_office.py
            ("TechLobby", "TechLobbySign", new Vector3(0f, 2.55f, -5.885f), new Vector2(3.6f, 0.55f)),             // build_destinations.py
            ("GardenCafe", "GardenCafeSign", new Vector3(0f, 2.27f, 0.092f), new Vector2(1.5f, 0.34f)),
            ("FamilyHouse", "HemSign", new Vector3(2.175f, 3.33f, 0.172f), new Vector2(1.45f, 0.36f)),
            ("FamilyHouseNight", "HemSign", new Vector3(2.175f, 3.33f, 0.172f), new Vector2(1.45f, 0.36f)),
            ("QuanNhau", "QuanNhauSign", new Vector3(2.3f, 1.2f, 2.73f), new Vector2(0.72f, 0.9f)),
            ("LanHouse", "LanHouseSign", new Vector3(-1.95f, 1.55f, 0.302f), new Vector2(0.3f, 0.2f)),
            ("OfficeInterior", null, Vector3.zero, Vector2.zero),
        };
        private const string SignBoardMaterial = "Assets/Art/Materials/SignBoard.mat";
        private const string SignFont = "Assets/Fonts/BeVietnamPro-Bold SDF.asset";
        private static readonly Color SignBoardColor = new Color(0.95f, 0.94f, 0.9f);
        private static readonly Color SignTextColor = new Color(0.12f, 0.2f, 0.42f);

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
            int built = 0;
            foreach (string file in Directory.GetFiles(JointFolder, "*_joints.json")) {
                built += BuildCharacter(file, palette) ? 1 : 0;
            }
            foreach (var (set, signName, centre, size) in Destinations) {
                built += BuildDestination(set, signName, centre, size, palette, Board()) ? 1 : 0;
            }
            foreach (string prop in new[] { "Cigarette", "Towel", "Phone", "BeerGlass", "Ladle" }) {   // build_cast_level1.py, build_props.py
                built += BuildProp(prop, palette) ? 1 : 0;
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

        // A small held prop (the boss's cigarette): its mesh with the palette, pivot as modelled.
        private static bool BuildProp(string name, Material palette) {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{CharacterModels}/{name}.fbx");
            if (mesh == null) {
                Debug.LogError($"missing prop {name}.fbx");
                return false;
            }
            Directory.CreateDirectory(PropPrefabs);
            var root = new GameObject(name);
            try {
                root.AddComponent<MeshFilter>().sharedMesh = mesh;
                root.AddComponent<MeshRenderer>().sharedMaterial = palette;
                PrefabUtility.SaveAsPrefabAsset(root, $"{PropPrefabs}/{name}.prefab");
                return true;
            }
            finally {
                Object.DestroyImmediate(root);
            }
        }

        private static Material Board() {
            var board = AssetDatabase.LoadAssetAtPath<Material>(SignBoardMaterial);
            if (board == null) {
                board = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(board, SignBoardMaterial);
            }
            board.SetColor("_BaseColor", SignBoardColor);
            board.SetFloat("_Smoothness", 0.2f);
            EditorUtility.SetDirty(board);
            return board;
        }

        private static bool BuildDestination(string set, string signName, Vector3 centre, Vector2 size, Material palette, Material sign) {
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
                    signGo.transform.localPosition = centre;
                    signGo.AddComponent<MeshFilter>().sharedMesh = signMesh;
                    signGo.AddComponent<MeshRenderer>().sharedMaterial = sign;
                    // The text the level's story writes (DestinationStage); it faces the street (+Z) like the board.
                    var text = new GameObject("SignText").AddComponent<TMPro.TextMeshPro>();
                    text.transform.SetParent(signGo.transform, false);
                    text.transform.SetLocalPositionAndRotation(new Vector3(0f, 0f, 0.01f), Quaternion.Euler(0f, 180f, 0f));
                    text.rectTransform.sizeDelta = size * 0.92f;
                    text.font = AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>(SignFont);
                    text.color = SignTextColor;
                    text.alignment = TMPro.TextAlignmentOptions.Center;
                    text.enableAutoSizing = true;
                    text.fontSizeMin = 0.05f;
                    text.fontSizeMax = 4f;
                    text.text = string.Empty;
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
