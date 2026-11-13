using ItRained.Core;
using ItRained.Environment;
using ItRained.Traffic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ItRained.EditorTools {
    /// <summary>
    /// Wires the street life, safe to run again: rebuilds the street segments (their Shelter spots), puts a SidewalkLife
    /// on Main's street with the rain-only people and hands it to GameManager, and gives the traffic motorbike the
    /// ride-hailing drivers' green uniform raincoat.
    /// </summary>
    public static class StreetLifeWiring {
        private const string MainPath = "Assets/Scenes/Main.unity";
        private const string TuningPath = "Assets/Data/Tuning/GameTuning.asset";
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";
        private const string MotorbikePrefab = "Assets/Prefabs/Traffic/Motorbike.prefab";
        private const string TrafficTuningPath = "Assets/Data/Traffic/TrafficTuning.asset";
        private const string UniformModel = "Assets/Art/Models/Traffic/TrafficRiderRaincoatGreen.fbx";   // build_traffic_bikes.py
        private const string UniformChild = "RiderRaincoatGreen";
        // RawAssets/People/build_people.py: the newspaper over the head, the yellow poncho, the blue one going on.
        private static readonly string[] Sheltering = {
            "Assets/Art/Models/People/Ped04.fbx", "Assets/Art/Models/People/Ped05.fbx", "Assets/Art/Models/People/Ped06.fbx",
        };

        [MenuItem("It Rained/Scene/Wire Street Life")]
        public static void Wire() {
            for (int i = 0; i < SceneManager.sceneCount; i++) {
                if (SceneManager.GetSceneAt(i).isDirty) {   // switching scenes below would silently drop unsaved edits
                    Debug.LogError($"Save {SceneManager.GetSceneAt(i).name} before wiring the street life.");
                    return;
                }
            }
            StreetSegmentBuilder.BuildAll();
            EditorUtility.SetDirty(AssetDatabase.LoadAssetAtPath<GameTuning>(TuningPath));   // writes StreetLifeTuning's defaults
            EditorUtility.SetDirty(AssetDatabase.LoadAssetAtPath<TrafficTuning>(TrafficTuningPath));   // and UniformShare's
            AssetDatabase.SaveAssets();
            WireMotorbike();
            WireMain();
            Debug.Log("Street life wired: segments rebuilt with shelter spots, SidewalkLife in Main, the uniform raincoat on Motorbike.");
        }

        // A copy of the blue poncho rider, so the renderer keeps its settings, wearing the green uniform raincoat.
        private static void WireMotorbike() {
            GameObject root = PrefabUtility.LoadPrefabContents(MotorbikePrefab);
            var vehicle = new SerializedObject(root.GetComponent<TrafficVehicle>());
            var blue = (GameObject)vehicle.FindProperty("_ponchos").GetArrayElementAtIndex(0).objectReferenceValue;
            Transform uniform = blue.transform.parent.Find(UniformChild);
            if (uniform == null) {
                uniform = Object.Instantiate(blue, blue.transform.parent).transform;
                uniform.name = UniformChild;
            }
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(UniformModel);
            Debug.Assert(mesh != null, $"missing {UniformModel}: run RawAssets/Traffic/build_traffic_bikes.py");
            uniform.GetComponent<MeshFilter>().sharedMesh = mesh;
            uniform.gameObject.SetActive(false);
            vehicle.FindProperty("_uniform").objectReferenceValue = uniform.gameObject;
            vehicle.ApplyModifiedPropertiesWithoutUndo();
            PrefabUtility.SaveAsPrefabAsset(root, MotorbikePrefab);
            PrefabUtility.UnloadPrefabContents(root);
        }

        private static void WireMain() {
            Scene scene = EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);
            var street = Object.FindAnyObjectByType<StreetTreadmill>();
            if (!street.TryGetComponent(out SidewalkLife life)) {
                life = street.gameObject.AddComponent<SidewalkLife>();   // on the street: NightLights reaches the figures
            }
            var so = new SerializedObject(life);
            so.FindProperty("_street").objectReferenceValue = street;
            so.FindProperty("_material").objectReferenceValue = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
            SerializedProperty figures = so.FindProperty("_figures");
            figures.arraySize = Sheltering.Length;
            for (int i = 0; i < Sheltering.Length; i++) {
                var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(Sheltering[i]);
                Debug.Assert(mesh != null, $"missing {Sheltering[i]}: run RawAssets/People/build_people.py");
                figures.GetArrayElementAtIndex(i).objectReferenceValue = mesh;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            var game = new SerializedObject(Object.FindAnyObjectByType<GameManager>());
            game.FindProperty("_life").objectReferenceValue = life;
            game.ApplyModifiedPropertiesWithoutUndo();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
        }
    }
}
