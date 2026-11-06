using ItRained.UI;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>The dialogue box types a line out letter by letter (cutscene plan, task E).</summary>
    public sealed class TypewriterTests {
        [TestCase(0f, 0)]
        [TestCase(0.5f, 20)]     // 40 letters a second
        [TestCase(10f, 26)]      // never past the line's end
        public void Visible_GrowsWithTime_UpToTheWholeLine(float seconds, int letters) {
            Assert.That(Typewriter.Visible(seconds, length: 26, lettersPerSecond: 40f), Is.EqualTo(letters));
        }

        [Test]
        public void ANonPositiveSpeed_ShowsTheWholeLineAtOnce() {
            Assert.That(Typewriter.Visible(0f, 26, 0f), Is.EqualTo(26));
        }
    }
}
