using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>`?stress` on the Web build's address starts the Gate 2 stress level.</summary>
    public sealed class UrlFlagTests {
        [TestCase("https://example.com/game/index.html?stress", true)]
        [TestCase("https://example.com/game/?lang=vi&stress", true)]
        [TestCase("https://example.com/game/?stress=1", true)]
        [TestCase("https://example.com/game/?stressful", false)]
        [TestCase("https://example.com/stress/index.html", false)]
        [TestCase("https://example.com/game/index.html", false)]
        [TestCase("", false)]
        [TestCase(null, false)]
        public void Has_OnlyTheExactQueryFlag(string url, bool expected) =>
            Assert.That(UrlFlag.Has(url, "stress"), Is.EqualTo(expected));
    }
}
