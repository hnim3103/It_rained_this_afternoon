using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>Every PlayMode test plays on in-memory progress: the player's saved bike, stars and settings never steer or change a test.</summary>
    [SetUpFixture]
    public sealed class PlayModeSetUp {
        [OneTimeSetUp]
        public void UseMemory() => GameManager.StoreOverride = new MemoryStore();

        [OneTimeTearDown]
        public void Restore() => GameManager.StoreOverride = null;
    }
}
