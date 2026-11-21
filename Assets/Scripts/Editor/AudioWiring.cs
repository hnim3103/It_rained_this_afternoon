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
    /// Assets/Audio/SFX, creates each bike's Data/Audio/&lt;Bike&gt;Engine.asset (starting numbers below; an existing
    /// one keeps its own) and lists it in the mix, sets the clips' import settings for the Web, puts an AudioDirector
    /// in Main and hands it to GameManager, gives the menu the mix for its button click, and removes the clipless
    /// AudioSources the old thunder and horns played.
    /// </summary>
    public static class AudioWiring {
        internal const string MixPath = "Assets/Data/Audio/AudioMix.asset";
        private const string ClipFolder = "Assets/Audio/SFX";
        private const string MainPath = "Assets/Scenes/Main.unity";
        private const string MenuPath = "Assets/Scenes/Menu.unity";

        // AudioMix field → clip in ClipFolder. No music clip yet: _musicLoop stays empty.
        private static readonly (string Field, string Clip)[] Clips = {
            ("_rainLoop", "RainLoop"), ("_gearShift", "GearShift"), ("_trafficLoop", "TrafficBedLoop"),
            ("_rustleLoop", "RaincoatRustleLoop"), ("_thunderA", "ThunderA"), ("_thunderB", "ThunderB"),
            ("_hornHigh", "HornHigh"), ("_hornLow", "HornLow"), ("_crash", "Crash"), ("_phoneRing", "PhoneRing"),
            ("_typeBlip", "TypeBlip"), ("_uiClick", "UiClick"),
        };

        // BikeCatalog id → its clips' prefix in ClipFolder and what its new EngineProfile differs in from the class's
        // defaults (the Dream's). The loops' rpm are ENGINES in RawAssets/Audio/build_sfx.py. The Dream comes first: it
        // is the engine of a bike without one.
        private static readonly (string Bike, string Clips, (string Field, float Value)[] Numbers, float[] Gears, bool IsCvt)[] Engines = {
            ("Dream", "", new (string, float)[0], null, false),
            // 110 cc: revs higher and quicker, a little louder
            ("Wave", "Wave", new[] {
                ("_idleLoopRpm", 1500f), ("_runLoopRpm", 4600f), ("_crossfadeRpm._min", 1900f), ("_crossfadeRpm._max", 3000f),
                ("_volume", 1.1f), ("_idleRpm", 1500f), ("_revSpeed", 12000f), ("_shiftRpm", 6200f), ("_clutchRpm", 3000f),
                ("_shiftTime", 0.2f),
            }, null, false),
            // 50–80 cc, three gears: low revs, slow to rise, quiet
            ("Cub", "Cub", new[] {
                ("_idleLoopRpm", 1200f), ("_runLoopRpm", 3200f), ("_crossfadeRpm._min", 1500f), ("_crossfadeRpm._max", 2300f),
                ("_volume", 0.85f), ("_idleRpm", 1200f), ("_revSpeed", 6500f), ("_shiftRpm", 4600f), ("_clutchRpm", 2200f),
                ("_shiftTime", 0.3f),
            }, new[] { 0.42f, 0.74f, 1f }, false),
            // 110 cc scooter: the revs go up to the variator's band in half a second and stay there
            ("Vision", "Vision", new[] {
                ("_idleLoopRpm", 1700f), ("_runLoopRpm", 5000f), ("_crossfadeRpm._min", 2100f), ("_crossfadeRpm._max", 3200f),
                ("_volume", 0.8f), ("_idleRpm", 1700f), ("_revSpeed", 6000f),
                ("_cvtHoldRpm._min", 5000f), ("_cvtHoldRpm._max", 5800f), ("_cvtCoastRpm", 4200f),
            }, null, true),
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
            SerializedProperty engines = so.FindProperty("_engines");
            foreach ((string bike, string clips, (string, float)[] numbers, float[] gears, bool isCvt) in Engines) {
                EngineProfile engine = Engine(bike, clips, numbers, gears, isCvt);
                int index = 0;
                while (index < engines.arraySize && engines.GetArrayElementAtIndex(index).FindPropertyRelative("Bike").stringValue != bike) {
                    index++;
                }
                if (index == engines.arraySize) {
                    engines.arraySize++;
                    engines.GetArrayElementAtIndex(index).FindPropertyRelative("Bike").stringValue = bike;
                    engines.GetArrayElementAtIndex(index).FindPropertyRelative("Engine").objectReferenceValue = null;   // a new element copies the last
                }
                SerializedProperty slot = engines.GetArrayElementAtIndex(index).FindPropertyRelative("Engine");
                if (slot.objectReferenceValue == null) {
                    slot.objectReferenceValue = engine;
                }
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        // The bike's EngineProfile: made with its starting numbers when there is none; its empty clip slots filled.
        private static EngineProfile Engine(string bike, string clips, (string Field, float Value)[] numbers, float[] gears, bool isCvt) {
            string path = $"Assets/Data/Audio/{bike}Engine.asset";
            var engine = AssetDatabase.LoadAssetAtPath<EngineProfile>(path);
            bool isNew = engine == null;
            if (isNew) {
                engine = ScriptableObject.CreateInstance<EngineProfile>();
                AssetDatabase.CreateAsset(engine, path);
            }
            var so = new SerializedObject(engine);
            if (isNew) {
                foreach ((string field, float value) in numbers) {
                    so.FindProperty(field).floatValue = value;
                }
                so.FindProperty("_isCvt").boolValue = isCvt;
                if (gears != null) {
                    SerializedProperty tops = so.FindProperty("_gearTopSpeeds");
                    tops.arraySize = gears.Length;
                    for (int i = 0; i < gears.Length; i++) {
                        tops.GetArrayElementAtIndex(i).floatValue = gears[i];
                    }
                }
            }
            foreach ((string field, string clip) in new[] { ("_idleLoop", "EngineIdleLoop"), ("_runLoop", "EngineLoop") }) {
                SerializedProperty slot = so.FindProperty(field);
                if (slot.objectReferenceValue == null) {   // never replaces a clip someone picked
                    slot.objectReferenceValue = AssetDatabase.LoadAssetAtPath<AudioClip>($"{ClipFolder}/{clips}{clip}.wav");
                }
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            return engine;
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
