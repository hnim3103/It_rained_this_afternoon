using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class LightningFlashTests {
        private static LightningFlash Flash() => new LightningFlash(boost: 3f, time: 0.1f);

        [Test]
        public void Idle_LeavesTheLightAlone() => Assert.That(Flash().Light, Is.EqualTo(1f));

        [Test]
        public void Strike_TriplesTheLightForItsTime() {
            LightningFlash flash = Flash();
            flash.Strike();
            Assert.That(flash.Light, Is.EqualTo(3f));
            flash.Tick(0.05f);
            Assert.That(flash.Light, Is.EqualTo(3f), "held, not faded: a flash is a flash");
            flash.Tick(0.06f);
            Assert.That(flash.Light, Is.EqualTo(1f));
        }

        [Test]
        public void StrikeAgain_RestartsTheFlash() {
            LightningFlash flash = Flash();
            flash.Strike();
            flash.Tick(0.08f);
            flash.Strike();
            flash.Tick(0.08f);
            Assert.That(flash.Light, Is.EqualTo(3f));
        }
    }
}
