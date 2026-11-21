using ItRained.Audio;
using ItRained.Core;
using ItRained.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ItRained.EditorTools {
    /// <summary>
    /// Wires the audio, safe to run again: creates Data/Audio/AudioMix.asset and fills its empty clip slots from
    /// Assets/Audio/SFX, sets the clips' import settings for the Web, puts an AudioDirector in Main and hands it to
    /// GameManager, gives the menu the mix for its button click, and removes the clipless AudioSources the old thunder
    /// and horns played.
    /// </summary>
    public static class AudioWiring {
        internal const string MixPath = "Assets/Data/Audio/AudioMix.asset";
        private const string ClipFolder = "Assets/Audio/SFX";
        private const string MainPath = "Assets/Scenes/Main.unity";
        private const string MenuPath = "Assets/Scenes/Menu.unity";

        // AudioMix field → clip in ClipFolder. No music clip yet: _musicLoop stays empty.
        private static readonly (string Field, string Clip)[] Clips = {
            ("_rainLoop", "RainLoop"), ("_engineLoop", "EngineLoop"), ("_engineIdleLoop", "EngineIdleLoop"),
            ("_gearShift", "GearShift"), ("_trafficLoop", "TrafficBedLoop"),
            ("_rustleLoop", "RaincoatRustleLoop"), ("_thunderA", "ThunderA"), ("_thunderB", "ThunderB"),
            ("_hornHigh", "HornHigh"), ("_hornLow", "HornLow"), ("_crash", "Crash"), ("_phoneRing", "PhoneRing"),
            ("_typeBlip", "TypeBlip"), ("_uiClick", "UiClick"),
        };

        private static readonly string[] VehiclePrefabs = {
            "Assets/Prefabs/Traffic/Motorbike.prefab", "Assets/Prefabs/Traffic/Car.prefab", "Assets/Prefabs/Traffic/Bus.prefab",
        };

        [MenuItem("It Rained/Audio/Wire Audio")]
        public static void Wire() {
            for (int i = 0; i < SceneManager.sceneCount; i++) {
                if (SceneManager.GetSceneAt(i).isDirty) {   // switching scenes below would silently drop unsaved edits
                    Debug.LogError($"Save {SceneManager.GetSceneAt(i).name} before wiring the audio.");
                    return;
                }
            }
            ImportClips();
            FillMix();
            RemoveHornSources();
            WireMenu();
            WireMain();   // last: leaves the designer in Main
            Debug.Log("Audio wired: AudioMix, Main (AudioDirector) and Menu (button click).");
        }

        // The Web decodes compressed-in-memory clips late and imprecisely (Unity manual, Audio in Web): decompressed
        // on load, the loops repeat cleanly and the first crash is not swallowed by a clip still loading.
        private static void ImportClips() {
            foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { ClipFolder })) {
                var importer = (AudioImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                AudioImporterSampleSettings settings = importer.defaultSampleSettings;
                if (settings.loadType == AudioClipLoadType.DecompressOnLoad && settings.preloadAudioData) {
                    continue;
                }
                settings.loadType = AudioClipLoadType.DecompressOnLoad;
                settings.preloadAudioData = true;
                importer.defaultSampleSettings = settings;
                importer.SaveAndReimport();
            }
        }

        private static void FillMix() {
            if (!AssetDatabase.IsValidFolder("Assets/Data/Audio")) {
                AssetDatabase.CreateFolder("Assets/Data", "Audio");
            }
            var mix = AssetDatabase.LoadAssetAtPath<AudioMix>(MixPath);
            if (mix == null) {
                mix = ScriptableObject.CreateInstance<AudioMix>();
                AssetDatabase.CreateAsset(mix, MixPath);
            }
            var so = new SerializedObject(mix);
            foreach ((string field, string clip) in Clips) {
                SerializedProperty slot = so.FindProperty(field);
                if (slot.objectReferenceValue == null) {   // never replaces a clip someone picked
                    slot.objectReferenceValue = AssetDatabase.LoadAssetAtPath<AudioClip>($"{ClipFolder}/{clip}.wav");
                }
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        // TrafficVehicle no longer has a horn of its own: AudioDirector plays every honk.
        private static void RemoveHornSources() {
            foreach (string path in VehiclePrefabs) {
                GameObject root = PrefabUtility.LoadPrefabContents(path);
                if (RemoveSilentSources(root)) {
                    PrefabUtility.SaveAsPrefabAsset(root, path);
                }
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        private static void WireMain() {
            Scene scene = EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);
            var director = Object.FindAnyObjectByType<AudioDirector>();
            if (director == null) {
                director = new GameObject("Audio").AddComponent<AudioDirector>();
            }
            // Loaded after the scene opened: switching scenes unloads assets and leaves stale references behind.
            Set(director, "_mix", AssetDatabase.LoadAssetAtPath<AudioMix>(MixPath));
            Set(Object.FindAnyObjectByType<GameManager>(), "_audio", director);
            foreach (GameObject root in scene.GetRootGameObjects()) {
                RemoveSilentSources(root);   // the thunder source WeatherGreybox used to play
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
        }

        private static void WireMenu() {
            Scene scene = EditorSceneManager.OpenScene(MenuPath, OpenSceneMode.Single);
            Set(Object.FindAnyObjectByType<MainMenu>(), "_mix", AssetDatabase.LoadAssetAtPath<AudioMix>(MixPath));
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
        }

        private static void Set(Object target, string field, Object value) {
            var so = new SerializedObject(target);
            so.FindProperty(field).objectReferenceValue = value;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // Every AudioSource is made at run time now; one left in a scene or prefab without a clip is a dead leftover.
        private static bool RemoveSilentSources(GameObject root) {
            bool removed = false;
            foreach (AudioSource source in root.GetComponentsInChildren<AudioSource>(true)) {
                if (source.clip == null) {
                    Object.DestroyImmediate(source);
                    removed = true;
                }
            }
            return removed;
        }
    }
}
