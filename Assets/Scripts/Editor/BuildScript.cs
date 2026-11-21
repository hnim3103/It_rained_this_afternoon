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
    /// A build that does not succeed throws, so batch mode exits non-zero and CI goes red.
    /// </summary>
    public static class BuildScript {
        private const string DefaultOutput = "Builds/Web";
        private const string Template = "PROJECT:ItRainedThisAfternoon";   // Assets/WebGLTemplates/ItRainedThisAfternoon

        [MenuItem("It Rained/Build/Web")]
        public static void BuildWeb() {
            string[] scenes = EditorBuildSettings.scenes.Where(scene => scene.enabled).Select(scene => scene.path).ToArray();
            if (scenes.Length == 0) {
                throw new InvalidOperationException("No scene is enabled in Build Settings.");
            }
            PlayerSettings.WebGL.template = Template;
            PlayerSettings.WebGL.nameFilesAsHashes = true;   // an update never mixes with files a browser has cached
            var options = new BuildPlayerOptions {
                scenes = scenes,
                locationPathName = Argument("-buildOutput") ?? DefaultOutput,
                target = BuildTarget.WebGL,
                options = BuildOptions.None,
            };
            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;
            if (summary.result != BuildResult.Succeeded) {
                throw new Exception($"Web build {summary.result}: {summary.totalErrors} errors");
            }
            Debug.Log($"Web build: {summary.totalSize / (1024f * 1024f):0.0} MB in {summary.totalTime} → {options.locationPathName}");
        }

        /// <summary>The value after `name` on the command line, or null.</summary>
        private static string Argument(string name) {
            string[] args = System.Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, name);
            return at >= 0 && at + 1 < args.Length ? args[at + 1] : null;
        }
    }
}
