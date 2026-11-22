using ItRained.Traffic;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Gives the traffic car and bus our own models (RawAssets/Traffic/build_traffic_cars.py) in place of the pack's,
    /// safe to run again: each prefab's Looks become one child per model, at the vehicle's pivot, on the palette.
    /// </summary>
    public static class TrafficModelWiring {
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";
        private const string ModelFolder = "Assets/Art/Models/Traffic";
        // The ride reference's cars: the rainbow and the pink taxi, the blue and the white car; and the bus.
        private static readonly (string Prefab, string[] Models)[] Vehicles = {
            ("Assets/Prefabs/Traffic/Car.prefab", new[] { "TrafficTaxi", "TrafficTaxiPink", "TrafficCar", "TrafficCarWhite" }),
            ("Assets/Prefabs/Traffic/Bus.prefab", new[] { "TrafficBus" }),
        };

        [MenuItem("It Rained/Scene/Wire Traffic Models")]
        public static void Wire() {
            var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
            foreach ((string path, string[] models) in Vehicles) {
                GameObject root = PrefabUtility.LoadPrefabContents(path);
                Transform looks = root.transform.Find("Looks");
                for (int i = looks.childCount - 1; i >= 0; i--) {
                    Object.DestroyImmediate(looks.GetChild(i).gameObject);
                }
                var vehicle = new SerializedObject(root.GetComponent<TrafficVehicle>());
                SerializedProperty list = vehicle.FindProperty("_looks");
                list.arraySize = models.Length;
                for (int i = 0; i < models.Length; i++) {
                    var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{ModelFolder}/{models[i]}.fbx");
                    Debug.Assert(mesh != null, $"missing {models[i]}: run RawAssets/Traffic/build_traffic_cars.py");
                    // the models are in metres with the pivot at the footprint's centre on the road, as TrafficVehicle places it
                    var look = new GameObject(models[i].Substring("Traffic".Length), typeof(MeshFilter), typeof(MeshRenderer));
                    look.transform.SetParent(looks, false);
                    look.GetComponent<MeshFilter>().sharedMesh = mesh;
                    look.GetComponent<MeshRenderer>().sharedMaterial = palette;
                    look.SetActive(i == 0);
                    list.GetArrayElementAtIndex(i).objectReferenceValue = look;
                }
                vehicle.ApplyModifiedPropertiesWithoutUndo();
                PrefabUtility.SaveAsPrefabAsset(root, path);
                PrefabUtility.UnloadPrefabContents(root);
            }
            Debug.Log("Traffic models wired: Car and Bus show build_traffic_cars.py's models.");
        }
    }
}
