using System.IO;
using Unity.InferenceEngine;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;

namespace ItRained.EditorTools {
    /// <summary>
    /// Every Windows build, from BuildScript or File > Build, carries NativeHandTracker's models: Assets/Data/HandTracking's
    /// ONNX files written as .sentis into the player's StreamingAssets/HandModels, and none of the browser tracker's files.
    /// A Windows build without the models stops, so a player never ships with a camera mode that cannot work.
    /// </summary>
    public sealed class WindowsHandModels : IPreprocessBuildWithReport, IPostprocessBuildWithReport {
        private static readonly string[] Models = {   // NativeHandTracker.DetectorFile and LandmarkerFile, as ONNX
            "Assets/Data/HandTracking/hand_detector.onnx",
            "Assets/Data/HandTracking/hand_landmarks_detector.onnx",
        };

        public int callbackOrder => 0;

        public void OnPreprocessBuild(BuildReport report) {
            if (!IsWindows(report)) {
                return;
            }
            foreach (string model in Models) {   // out of Git
                if (AssetDatabase.LoadAssetAtPath<ModelAsset>(model) == null) {
                    throw new BuildFailedException($"Missing {model}: run RawAssets/HandTracking/fetch_hand_tracker.py first.");
                }
            }
        }

        public void OnPostprocessBuild(BuildReport report) {
            if (!IsWindows(report)) {
                return;
            }
            string exe = report.summary.outputPath;
            string streaming = Path.Combine(Path.GetDirectoryName(exe), Path.GetFileNameWithoutExtension(exe) + "_Data", "StreamingAssets");
            string browserTracker = Path.Combine(streaming, "HandTracking");
            if (Directory.Exists(browserTracker)) {
                Directory.Delete(browserTracker, true);   // 22 MB only a browser uses
            }
            string folder = Path.Combine(streaming, "HandModels");
            Directory.CreateDirectory(folder);
            foreach (string model in Models) {
                ModelWriter.Save(Path.Combine(folder, Path.GetFileNameWithoutExtension(model) + ".sentis"),
                    AssetDatabase.LoadAssetAtPath<ModelAsset>(model));
            }
        }

        private static bool IsWindows(BuildReport report) =>
            report.summary.platform == BuildTarget.StandaloneWindows64 || report.summary.platform == BuildTarget.StandaloneWindows;
    }
}
