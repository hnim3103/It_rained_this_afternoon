using ItRained.Player;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Gives CockpitCub.prefab the Cub's own speedometer and round mirror glass (RawAssets/Player/build_player_bike.py and
    /// build_speedo_dial.py -- --cub); the Dream keeps the shared pieces. Safe to run again.
    /// </summary>
    public static class CockpitCubBuilder {
        private const string Prefab = "Assets/Prefabs/Player/CockpitCub.prefab";
        private const string Models = "Assets/Art/Models/Player";
        private const string DreamDial = "Assets/Art/Materials/SpeedoDial.mat";
        private const string CubDial = "Assets/Art/Materials/SpeedoDialCub.mat";
        private const string CubDialTexture = "Assets/Art/Textures/SpeedoDialCub.png";

        // From build_player_bike.py's printout: CUB_DIAL_CENTRE, DIAL_N and CUB_SWEEP.
        private static readonly Vector3 NeedlePivot = new Vector3(0f, 1.0363f, 0.6161f);
        private static readonly Vector3 NeedleAxis = new Vector3(0f, 0.9659f, -0.2588f);
        private const float Sweep = 120f;

        [MenuItem("It Rained/Art/Build Cub Cockpit")]
        public static void Build() {
            Material dial = DialMaterial();
            GameObject root = PrefabUtility.LoadPrefabContents(Prefab);
            try {
                Dress(root, "SpeedoFace", "PlayerSpeedoFaceCub", dial);
                Transform needle = Dress(root, "Needle", "PlayerSpeedoNeedleCub", null);
                needle.SetLocalPositionAndRotation(NeedlePivot, Quaternion.identity);
                Dress(root, "MirrorGlassL", "PlayerMirrorGlassCubL", null);
                Dress(root, "MirrorGlassR", "PlayerMirrorGlassCubR", null);

                var cockpit = new SerializedObject(root.GetComponent<Cockpit>());
                cockpit.FindProperty("_needleAxis").vector3Value = NeedleAxis;
                cockpit.FindProperty("_speedoSweep").floatValue = Sweep;
                cockpit.ApplyModifiedPropertiesWithoutUndo();
                PrefabUtility.SaveAsPrefabAsset(root, Prefab);
            } finally {
                PrefabUtility.UnloadPrefabContents(root);
            }
            Debug.Log($"{Prefab}: Cub speedometer and round mirror glass");
        }

        private static Transform Dress(GameObject root, string child, string model, Material material) {
            Transform part = root.transform.Find(child);
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{Models}/{model}.fbx");
            if (part == null || mesh == null) {
                throw new System.InvalidOperationException($"{Prefab}: missing child {child} or mesh {model}");
            }
            part.GetComponent<MeshFilter>().sharedMesh = mesh;
            if (material != null) {
                part.GetComponent<MeshRenderer>().sharedMaterial = material;
            }
            return part;
        }

        // A copy of the Dream's dial material with the Cub's face texture.
        private static Material DialMaterial() {
            var material = AssetDatabase.LoadAssetAtPath<Material>(CubDial);
            if (material == null) {
                material = new Material(AssetDatabase.LoadAssetAtPath<Material>(DreamDial)) { name = "SpeedoDialCub" };
                AssetDatabase.CreateAsset(material, CubDial);
            }
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(CubDialTexture));
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssets();
            return material;
        }
    }
}
