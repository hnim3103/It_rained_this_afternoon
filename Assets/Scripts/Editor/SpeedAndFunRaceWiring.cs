using ItRained.Cameras;
using ItRained.Core;
using ItRained.Weather;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ItRained.EditorTools {
    /// <summary>
    /// Faster lanes and the Fun Race (Docs/development_plan.md §0, 2026-12-21), safe to run again: sets the lanes 25 %
    /// faster with every rate and level length scaled alike (each level still takes the same seconds, so the weather and
    /// raincoat balance holds), widens the FOV, creates the Fun Race level, adds the speed lines to Main and rebuilds the
    /// menu with the Fun Race button. Run from the menu or with -executeMethod.
    /// </summary>
    public static class SpeedAndFunRaceWiring {
        private const string MainPath = "Assets/Scenes/Main.unity";
        private const string TuningPath = "Assets/Data/Tuning/GameTuning.asset";
        private const string CameraTuningPath = "Assets/Data/Tuning/CameraTuning.asset";
        private const string Level1Path = "Assets/Data/Levels/Level01.asset";
        private const float Scale = 1.25f;

        // GDD §6 as tuned in development plan §4.3, × Scale, to the nearest 50 m: a level parks mid-segment (StoryTests).
        private static readonly float[] LevelDistances = { 1000f, 1250f, 1250f, 1500f, 1600f, 1850f, 2250f };

        [MenuItem("It Rained/Scene/Wire Speed Feel and Fun Race")]
        public static void Wire() {
            for (int i = 0; i < SceneManager.sceneCount; i++) {
                if (SceneManager.GetSceneAt(i).isDirty) {   // switching scenes below would silently drop unsaved edits
                    Debug.LogError($"Save {SceneManager.GetSceneAt(i).name} before wiring.");
                    return;
                }
            }
            TuneData();
            CreateFunRace();
            AssetDatabase.SaveAssets();
            WireMain();
            MenuSceneBuilder.Build();
            Debug.Log("Wired: faster lanes, wider FOV, the Fun Race level, speed lines in Main, the Fun Race button in Menu.");
        }

        private static void TuneData() {
            var tuning = new SerializedObject(AssetDatabase.LoadAssetAtPath<GameTuning>(TuningPath));
            float[] lanes = { 7f * Scale, 11f * Scale, 16f * Scale };
            SerializedProperty laneMax = tuning.FindProperty("_bike._laneMaxSpeeds");
            for (int i = 0; i < lanes.Length; i++) {
                laneMax.GetArrayElementAtIndex(i).floatValue = lanes[i];
            }
            tuning.FindProperty("_bike._acceleration").floatValue = 3f * Scale;
            tuning.FindProperty("_bike._braking").floatValue = 8f * Scale;
            tuning.FindProperty("_bike._coasting").floatValue = 1f * Scale;
            tuning.FindProperty("_bike._laneDeceleration").floatValue = 6f * Scale;
            tuning.FindProperty("_status._speedFactor").floatValue = 0.03f / Scale;   // the same wetness at the same share of top speed
            tuning.FindProperty("_session._approachSpeed").floatValue = 8f * Scale;
            tuning.ApplyModifiedPropertiesWithoutUndo();

            var camera = new SerializedObject(AssetDatabase.LoadAssetAtPath<CameraTuning>(CameraTuningPath));
            camera.FindProperty("_fastFov").floatValue = 76f;
            camera.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(camera.targetObject);   // writes the speed-feel defaults

            for (int i = 0; i < LevelDistances.Length; i++) {
                var level = new SerializedObject(AssetDatabase.LoadAssetAtPath<LevelConfig>($"Assets/Data/Levels/Level{i + 1:00}.asset"));
                level.FindProperty("_distance").floatValue = LevelDistances[i];
                level.ApplyModifiedPropertiesWithoutUndo();
            }
        }

        // About a minute a child: 800 m is ~60 s in the middle lane, ~40 s outer, ~90 s hugging the curb. The clock only
        // gives stars (a clean middle-lane ride keeps 2); drizzle only, no traffic from behind, light traffic ahead.
        private static void CreateFunRace() {
            var level = AssetDatabase.LoadAssetAtPath<LevelConfig>(MenuSceneBuilder.FunRacePath);
            if (level == null) {
                level = ScriptableObject.CreateInstance<LevelConfig>();
                AssetDatabase.CreateAsset(level, MenuSceneBuilder.FunRacePath);
            }
            var weather = new WeatherSettings(new FloatRange(20f, 30f), new FloatRange(8f, 12f), 4f, 0.2f, 0f,
                1f, 0f, 0f, 6f, false, 0);
            level.Configure(1, "Đua Vui", "Xe tự chạy! Con chỉ cần lái, né các xe khác để chở đồ về cho mẹ nha.",
                800f, 75f, 100f, 100f, 0.6f, weather, new ItRained.Traffic.TrafficSettings(0f));
            var so = new SerializedObject(level);
            so.FindProperty("_funRace").boolValue = true;
            so.FindProperty("_monologue").arraySize = 0;
            so.FindProperty("_story").objectReferenceValue = AssetDatabase.LoadAssetAtPath<LevelConfig>(Level1Path).Story;   // the market, and mum
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(level);
        }

        private static void WireMain() {
            Scene scene = EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);
            var game = Object.FindAnyObjectByType<GameManager>();
            var eye = Object.FindAnyObjectByType<FirstPersonCamera>();
            var rain = (ParticleSystem)new SerializedObject(Object.FindAnyObjectByType<WeatherGreybox>()).FindProperty("_rain").objectReferenceValue;

            SpeedLines lines = Object.FindAnyObjectByType<SpeedLines>();
            if (lines == null) {
                lines = new GameObject("SpeedLines", typeof(ParticleSystem), typeof(SpeedLines)).GetComponent<SpeedLines>();
            }
            var particles = lines.GetComponent<ParticleSystem>();
            ParticleSystem.MainModule main = particles.main;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startSpeed = 0f;
            main.maxParticles = 200;
            main.playOnAwake = true;
            main.loop = true;
            ParticleSystem.EmissionModule emission = particles.emission;
            emission.rateOverTime = 0f;   // SpeedLines emits by hand
            ParticleSystem.ShapeModule shape = particles.shape;
            shape.enabled = false;
            var renderer = lines.GetComponent<ParticleSystemRenderer>();
            renderer.sharedMaterial = rain.GetComponent<ParticleSystemRenderer>().sharedMaterial;   // the rain's streak
            renderer.renderMode = ParticleSystemRenderMode.Stretch;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;

            var so = new SerializedObject(lines);
            so.FindProperty("_tuning").objectReferenceValue = AssetDatabase.LoadAssetAtPath<CameraTuning>(CameraTuningPath);
            so.FindProperty("_particles").objectReferenceValue = particles;
            so.FindProperty("_eye").objectReferenceValue = eye.transform;
            so.ApplyModifiedPropertiesWithoutUndo();
            var gameSo = new SerializedObject(game);
            gameSo.FindProperty("_speedLines").objectReferenceValue = lines;
            gameSo.ApplyModifiedPropertiesWithoutUndo();
            EditorSceneManager.SaveScene(scene);
        }
    }
}
