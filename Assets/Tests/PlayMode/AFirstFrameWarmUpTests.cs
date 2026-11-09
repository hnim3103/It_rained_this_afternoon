using System.Collections;
using NUnit.Framework;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>
    /// Runs before every other PlayMode test. In batch mode (CI, `unity test`) the URP package logs a one-off editor
    /// error at the first rendered frame of the session ("Host type is not matching any asset type at Path
    /// …TraceRenderingLayerMask.urtshader"), which would fail whichever test renders first. This renders that frame
    /// with log errors ignored, here only: every later test still fails on any error.
    /// Named to sort first: fixtures run in alphabetical order (this NUnit allows [Order] on methods only).
    /// </summary>
    public sealed class AFirstFrameWarmUpTests {
        [UnityTest]
        public IEnumerator FirstFrame_IsRendered() {
            LogAssert.ignoreFailingMessages = true;
            yield return SceneManager.LoadSceneAsync("Main");
            for (int i = 0; i < 3; i++) {
                yield return null;
            }
            LogAssert.ignoreFailingMessages = false;
        }
    }
}
