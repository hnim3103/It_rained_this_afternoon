using ItRained.Player;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Points every cockpit prefab at its own front, speedometer (face, dial material, needle pivot and sweep) and mirrors
    /// (RawAssets/Player/build_player_bike.py and build_speedo_dial.py). A missing cockpit (Wave, Vision) starts as a copy
    /// of CockpitDream.prefab, so it has the same hands, throttle and mirror wiring. Safe to run again.
    /// </summary>
    public static class BikeCockpitBuilder {
        private const string Folder = "Assets/Prefabs/Player";
        private const string Models = "Assets/Art/Models/Player";
        private const string DreamDial = "Assets/Art/Materials/SpeedoDial.mat";

        // DIAL_N from build_player_bike.py's printout: the dial's axis; the Cub's, the Wave's and the Vision's faces look
        // up at the rider (CUB_N at 63 deg, WAVE_N at 69 deg, VISION_N at 60 deg).
        private static readonly Vector3 NeedleAxis = new Vector3(0f, 0.9659f, -0.2588f);
        private static readonly Vector3 CubNeedleAxis = new Vector3(0f, 0.891f, -0.454f);
        private static readonly Vector3 WaveNeedleAxis = new Vector3(0f, 0.9342f, -0.3567f);
        private static readonly Vector3 VisionNeedleAxis = new Vector3(0f, 0.866f, -0.5f);

        // The Cub's steering head (the cockpit brief): the bars turn round an axis through it, its top leaning back 22 deg.
        private static readonly Vector3 SteeringHead = new Vector3(0f, 0.95f, 0.65f);
        private static readonly Vector3 SteerAxis = Quaternion.Euler(-22f, 0f, 0f) * Vector3.up;

        // Name, the suffix of its models, the suffix of its mirrors, from the printout its needle pivot, axis and sweep,
        // and whether its bars turn (it then has a still Apron: PlayerBikeApron<models>).
        private static readonly (string name, string models, string mirrors, Vector3 pivot, Vector3 axis, float sweep, bool turns)[] Bikes = {
            ("Dream", "", "Dream", new Vector3(0f, 1.0404f, 0.5996f), NeedleAxis, 180f, false),
            ("Cub", "Cub", "Cub", new Vector3(0f, 1.0303f, 0.5939f), CubNeedleAxis, 120f, true),
            ("Wave", "Wave", "Vision", new Vector3(0f, 1.0277f, 0.5934f), WaveNeedleAxis, 181.2f, false),
            ("Vision", "Vision", "Vision", new Vector3(0f, 1.0239f, 0.5993f), VisionNeedleAxis, 180f, false),
        };

        [MenuItem("It Rained/Art/Build Bike Cockpits")]
        public static void Build() {
            foreach (var bike in Bikes) {
                Build(bike.name, bike.models, bike.mirrors, bike.pivot, bike.axis, bike.sweep, bike.turns);
            }
            AssetDatabase.SaveAssets();
        }

        private static void Build(string name, string models, string mirrors, Vector3 pivot, Vector3 axis, float sweep,
                                  bool turns) {
            string prefab = $"{Folder}/Cockpit{name}.prefab";
            if (AssetDatabase.LoadAssetAtPath<GameObject>(prefab) == null
                && !AssetDatabase.CopyAsset($"{Folder}/CockpitDream.prefab", prefab)) {
                throw new System.InvalidOperationException($"could not copy CockpitDream.prefab to {prefab}");
            }
            Material dial = DialMaterial(models);
            GameObject root = PrefabUtility.LoadPrefabContents(prefab);
            try {
                root.name = $"Cockpit{name}";   // GameManager and the tests know a cockpit by this name
                Transform handlebar = turns ? Handlebar(root) : null;
                if (turns) {
                    Dress(root, prefab, "Apron", $"PlayerBikeApron{models}", null);
                }
                Dress(root, prefab, "Front", $"PlayerBikeFront{models}", null);
                Dress(root, prefab, "SpeedoFace", $"PlayerSpeedoFace{models}", dial);
                Transform needle = Dress(root, prefab, "Needle", $"PlayerSpeedoNeedle{models}", null);
                needle.SetPositionAndRotation(root.transform.TransformPoint(pivot), root.transform.rotation);
                foreach (string side in new[] { "L", "R" }) {
                    Dress(root, prefab, $"Mirror{side}", $"PlayerMirror{mirrors}{side}", null);
                    Dress(root, prefab, $"MirrorGlass{side}", $"PlayerMirrorGlass{mirrors}{side}", null);
                }

                var cockpit = new SerializedObject(root.GetComponent<Cockpit>());
                cockpit.FindProperty("_needleAxis").vector3Value = axis;   // the handlebar does not rotate at rest
                cockpit.FindProperty("_handlebar").objectReferenceValue = handlebar;
                cockpit.FindProperty("_steerAxis").vector3Value = SteerAxis;
                cockpit.FindProperty("_speedoSweep").floatValue = sweep;
                cockpit.ApplyModifiedPropertiesWithoutUndo();
                PrefabUtility.SaveAsPrefabAsset(root, prefab);
            } finally {
                PrefabUtility.UnloadPrefabContents(root);
            }
            Debug.Log($"{prefab}: front, speedometer ({sweep}°) and mirrors of the {name}");
        }

        // Every part but the still Apron moves under a Handlebar pivot at the steering head (the cockpit brief). The pivot
        // has no rotation, so the parts keep their axes; Cockpit turns it round SteerAxis.
        private static Transform Handlebar(GameObject root) {
            Transform handlebar = root.transform.Find("Handlebar");
            if (handlebar == null) {
                handlebar = new GameObject("Handlebar").transform;
                handlebar.SetParent(root.transform, false);
                handlebar.localPosition = SteeringHead;
                var parts = new System.Collections.Generic.List<Transform>();
                foreach (Transform child in root.transform) {
                    if (child != handlebar) {
                        parts.Add(child);
                    }
                }
                foreach (Transform part in parts) {
                    part.SetParent(handlebar, true);
                }
            }
            if (Find(root.transform, "Apron") == null) {
                Transform front = Find(root.transform, "Front");
                var apron = Object.Instantiate(front.gameObject, root.transform).transform;   // same material and layer
                apron.name = "Apron";
                apron.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
                apron.localScale = front.lossyScale;
            }
            return handlebar;
        }

        private static Transform Find(Transform root, string name) {
            foreach (Transform child in root.GetComponentsInChildren<Transform>(true)) {
                if (child.name == name) {
                    return child;
                }
            }
            return null;
        }

        private static Transform Dress(GameObject root, string prefab, string child, string model, Material material) {
            Transform part = Find(root.transform, child);
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{Models}/{model}.fbx");
            if (part == null || mesh == null) {
                throw new System.InvalidOperationException($"{prefab}: missing child {child} or mesh {model}");
            }
            part.GetComponent<MeshFilter>().sharedMesh = mesh;
            if (material != null) {
                part.GetComponent<MeshRenderer>().sharedMaterial = material;
            }
            return part;
        }

        // The Dream's dial material, or a copy of it with the bike's own face texture.
        private static Material DialMaterial(string models) {
            if (models.Length == 0) {
                return AssetDatabase.LoadAssetAtPath<Material>(DreamDial);
            }
            string path = $"Assets/Art/Materials/SpeedoDial{models}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null) {
                material = new Material(AssetDatabase.LoadAssetAtPath<Material>(DreamDial)) { name = $"SpeedoDial{models}" };
                AssetDatabase.CreateAsset(material, path);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/Textures/SpeedoDial{models}.png"));
            EditorUtility.SetDirty(material);
            return material;
        }
    }
}
