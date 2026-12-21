using System;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// The Web build (phase 2 plan, task 9): the scenes enabled in Build Settings into Builds/Web, or into the folder
    /// after -buildOutput. Menu It Rained/Build/Web, or headless:
    /// unity build . --target WebGL --execute-method ItRained.EditorTools.BuildScript.BuildWeb
    /// The Windows build: the same scenes into Builds/Windows/ItRained.exe (Mono, x64, so it builds on any OS), for
    /// playing offline. Its camera mode runs MediaPipe's hand models in the game (NativeHandTracker); WindowsHandModels
    /// puts them into every Windows build, this one or File > Build.
    /// unity build . --target StandaloneWindows64 --execute-method ItRained.EditorTools.BuildScript.BuildWindows
    /// The offline package: the Web build into Builds/Offline/game plus RawAssets/OfflineKit (Play.bat, Fun Race (kids).bat,
    /// serve.ps1, README.txt), a little server on localhost, so the camera works in the browser without internet.
    /// unity build . --target WebGL --execute-method ItRained.EditorTools.BuildScript.BuildOffline
    /// A build that does not succeed throws, so batch mode exits non-zero and CI goes red.
    /// </summary>
    public static class BuildScript {
        private const string DefaultOutput = "Builds/Web";
        private const string WindowsOutput = "Builds/Windows/ItRained.exe";
        private const string OfflineOutput = "Builds/Offline";
        private const string OfflineKit = "RawAssets/OfflineKit";
        private const string TrackerModel = "Assets/StreamingAssets/HandTracking/hand_landmarker.task";
        private const string Template = "PROJECT:ItRainedThisAfternoon";   // Assets/WebGLTemplates/ItRainedThisAfternoon

        [MenuItem("It Rained/Build/Web")]
        public static void BuildWeb() {
            PlayerSettings.WebGL.template = Template;
            PlayerSettings.WebGL.nameFilesAsHashes = true;   // an update never mixes with files a browser has cached
            Build("Web", BuildTarget.WebGL, Argument("-buildOutput") ?? DefaultOutput);
        }

        [MenuItem("It Rained/Build/Offline (Web + camera, Windows)")]
        public static void BuildOffline() {
            if (!System.IO.File.Exists(TrackerModel)) {   // out of Git: without it the camera fails in the package
                throw new InvalidOperationException($"Missing {TrackerModel}: run RawAssets/HandTracking/fetch_hand_tracker.py first.");
            }
            string output = Argument("-buildOutput") ?? OfflineOutput;
            if (System.IO.Directory.Exists(output)) {
                System.IO.Directory.Delete(output, true);   // no files of an older build left beside the new one
            }
            PlayerSettings.WebGL.template = Template;
            PlayerSettings.WebGL.nameFilesAsHashes = true;
            Build("Offline", BuildTarget.WebGL, System.IO.Path.Combine(output, "game"));
            foreach (string file in System.IO.Directory.GetFiles(OfflineKit)) {
                System.IO.File.Copy(file, System.IO.Path.Combine(output, System.IO.Path.GetFileName(file)), true);
            }
        }

        [MenuItem("It Rained/Build/Windows")]
        public static void BuildWindows() => Build("Windows", BuildTarget.StandaloneWindows64, Argument("-buildOutput") ?? WindowsOutput);

        private static void Build(string name, BuildTarget target, string output) {
            string[] scenes = EditorBuildSettings.scenes.Where(scene => scene.enabled).Select(scene => scene.path).ToArray();
            if (scenes.Length == 0) {
                throw new InvalidOperationException("No scene is enabled in Build Settings.");
            }
            var options = new BuildPlayerOptions {
                scenes = scenes,
                locationPathName = output,
                target = target,
                options = BuildOptions.None,
            };
            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;
            if (summary.result != BuildResult.Succeeded) {
                throw new Exception($"{name} build {summary.result}: {summary.totalErrors} errors");
            }
            Debug.Log($"{name} build: {summary.totalSize / (1024f * 1024f):0.0} MB in {summary.totalTime} → {output}");
        }

        /// <summary>The value after `name` on the command line, or null.</summary>
        private static string Argument(string name) {
            string[] args = System.Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, name);
            return at >= 0 && at + 1 < args.Length ? args[at + 1] : null;
        }
    }
}
