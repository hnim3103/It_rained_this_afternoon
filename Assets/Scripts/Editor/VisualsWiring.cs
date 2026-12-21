using ItRained.Cameras;
using ItRained.Core;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace ItRained.EditorTools {
    /// <summary>
    /// The visual pass for the Windows build (Docs/development_plan.md §0, 2026-12-21), safe to run again. On the PC
    /// quality level only, so the Web's Mobile level keeps its frame rate: 4× MSAA and 4096 px shadows over 80 m, a bloom
    /// look (appeal), and a speed look blended in with speed (staging, exaggeration: a tighter vignette, motion blur, a
    /// hint of chromatic aberration). The speed lines ease in and out over their life and taper at both ends (slow in and
    /// slow out). Run from the menu or with -executeMethod.
    /// </summary>
    public static class VisualsWiring {
        private const string MainPath = "Assets/Scenes/Main.unity";
        private const string PcPipelinePath = "Assets/Settings/PC_RPAsset.asset";
        private const string QualityHighPath = "Assets/Data/Tuning/QualityHigh.asset";
        private const string PcLookPath = "Assets/Settings/PcLook.asset";
        private const string SpeedLookPath = "Assets/Settings/SpeedLook.asset";

        [MenuItem("It Rained/Scene/Wire Windows Visuals")]
        public static void Wire() {
            for (int i = 0; i < SceneManager.sceneCount; i++) {
                if (SceneManager.GetSceneAt(i).isDirty) {   // switching scenes below would silently drop unsaved edits
                    Debug.LogError($"Save {SceneManager.GetSceneAt(i).name} before wiring.");
                    return;
                }
            }
            var pipeline = new SerializedObject(AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PcPipelinePath));
            pipeline.FindProperty("m_MSAA").intValue = 4;
            pipeline.FindProperty("m_MainLightShadowmapResolution").intValue = 4096;
            pipeline.FindProperty("m_ShadowDistance").floatValue = 80f;
            pipeline.ApplyModifiedPropertiesWithoutUndo();

            VolumeProfile look = Profile(PcLookPath);
            Bloom bloom = Get<Bloom>(look);
            bloom.threshold.Override(1.1f);   // only what HDR lights past white: lamps, headlights, the lightning, wet glints
            bloom.intensity.Override(0.5f);
            bloom.scatter.Override(0.7f);

            VolumeProfile speed = Profile(SpeedLookPath);
            Vignette vignette = Get<Vignette>(speed);
            vignette.intensity.Override(0.4f);   // the street's 0.22 tightens toward this with speed: the eye goes to the road
            vignette.smoothness.Override(0.5f);
            MotionBlur blur = Get<MotionBlur>(speed);
            blur.mode.Override(MotionBlurMode.CameraOnly);
            blur.quality.Override(MotionBlurQuality.Medium);
            blur.intensity.Override(0.3f);
            ChromaticAberration aberration = Get<ChromaticAberration>(speed);
            aberration.intensity.Override(0.12f);
            EditorUtility.SetDirty(look);
            EditorUtility.SetDirty(speed);

            var quality = new SerializedObject(AssetDatabase.LoadAssetAtPath<QualityProfile>(QualityHighPath));
            quality.FindProperty("_look").objectReferenceValue = look;
            quality.FindProperty("_speedLook").objectReferenceValue = speed;
            quality.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();

            WireSpeedLines();
            Debug.Log("Windows visuals wired: MSAA 4x, 4096 px shadows, PcLook bloom, SpeedLook, eased speed lines.");
        }

        private static VolumeProfile Profile(string path) {
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null) {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }
            return profile;
        }

        private static T Get<T>(VolumeProfile profile) where T : VolumeComponent {
            if (profile.TryGet(out T component)) {
                return component;
            }
            component = profile.Add<T>();
            component.name = typeof(T).Name;
            AssetDatabase.AddObjectToAsset(component, profile);
            return component;
        }

        private static void WireSpeedLines() {
            Scene scene = EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);
            var particles = Object.FindAnyObjectByType<SpeedLines>().GetComponent<ParticleSystem>();
            ParticleSystem.ColorOverLifetimeModule colour = particles.colorOverLifetime;
            colour.enabled = true;
            var fade = new Gradient();
            fade.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.25f), new GradientAlphaKey(1f, 0.6f), new GradientAlphaKey(0f, 1f) });
            colour.color = fade;   // slow in, slow out
            ParticleSystem.SizeOverLifetimeModule size = particles.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(
                new Keyframe(0f, 0.4f), new Keyframe(0.4f, 1f), new Keyframe(1f, 0.3f)));   // thin, full, thin
            EditorSceneManager.SaveScene(scene);
        }
    }
}
