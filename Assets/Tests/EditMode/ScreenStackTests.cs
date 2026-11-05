using ItRained.UI;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>The menu's screens: one shown at a time, Back returns to the one before, the title is never popped.</summary>
    public sealed class ScreenStackTests {
        [Test]
        public void Starts_OnTheRootScreen() {
            var stack = new ScreenStack<string>("Title");
            Assert.That(stack.Top, Is.EqualTo("Title"));
        }

        [Test]
        public void Push_ShowsTheNewScreen_AndBackReturns() {
            var stack = new ScreenStack<string>("Title");
            stack.Push("Levels");
            Assert.That(stack.Top, Is.EqualTo("Levels"));
            Assert.That(stack.Back(), Is.True);
            Assert.That(stack.Top, Is.EqualTo("Title"));
        }

        [Test]
        public void Back_OnTheRoot_DoesNothing() {
            var stack = new ScreenStack<string>("Title");
            Assert.That(stack.Back(), Is.False);
            Assert.That(stack.Top, Is.EqualTo("Title"));
        }

        [Test]
        public void Changed_ReportsTheScreenToHideAndToShow() {
            var stack = new ScreenStack<string>("Title");
            string hidden = null, shown = null;
            stack.Changed += (from, to) => { hidden = from; shown = to; };
            stack.Push("Settings");
            Assert.That(hidden, Is.EqualTo("Title"));
            Assert.That(shown, Is.EqualTo("Settings"));
            stack.Back();
            Assert.That(hidden, Is.EqualTo("Settings"));
            Assert.That(shown, Is.EqualTo("Title"));
        }
    }
}
