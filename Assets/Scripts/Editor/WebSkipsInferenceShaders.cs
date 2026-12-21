using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Inference Engine's shaders sit in its Resources folder, so every build takes them (about 9 MB), but only the
    /// Windows player's NativeHandTracker runs them: a Web build strips all their variants.
    /// </summary>
    public sealed class WebSkipsInferenceShaders : IPreprocessShaders, IPreprocessComputeShaders {
        private const string Package = "Packages/com.unity.ai.inference/";

        public int callbackOrder => 0;

        public void OnProcessShader(Shader shader, ShaderSnippetData snippet, IList<ShaderCompilerData> data) => Strip(shader, data);

        public void OnProcessComputeShader(ComputeShader shader, string kernelName, IList<ShaderCompilerData> data) => Strip(shader, data);

        private static void Strip(Object shader, IList<ShaderCompilerData> data) {
            if (EditorUserBuildSettings.activeBuildTarget == BuildTarget.WebGL
                && AssetDatabase.GetAssetPath(shader).StartsWith(Package)) {
                data.Clear();
            }
        }
    }
}
