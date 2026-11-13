using ItRained.Core;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>
    /// Every PlayMode test plays on in-memory progress (the player's saved bike, stars and settings never steer or change
    /// a test) and on a fixed 1/60 s step, so a slow or background Editor plays the same game, only slower; the tests'
    /// timeouts count that clock (Clock), not the wall clock.
    /// </summary>
    [SetUpFixture]
    public sealed class PlayModeSetUp {
        /// <summary>Unscaled game seconds: frames × the fixed step (Time.unscaledTime keeps following the wall clock).</summary>
        internal static float Clock => Time.frameCount * Time.captureDeltaTime;

        [OneTimeSetUp]
        public void SetUp() {
            GameManager.StoreOverride = new MemoryStore();
            Time.captureDeltaTime = 1f / 60f;
        }

        [OneTimeTearDown]
        public void Restore() {
            GameManager.StoreOverride = null;
            Time.captureDeltaTime = 0f;
        }
    }
}
