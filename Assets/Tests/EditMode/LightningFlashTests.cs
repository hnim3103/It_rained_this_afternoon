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
        public void ATail_StrikesAgainWeaker_ThenEasesBackToOne() {   // timing and slow-out (Disney)
            var flash = new LightningFlash(boost: 3f, time: 0.1f, tail: 0.4f, afterStrike: 0.6f);
            flash.Strike();
            flash.Tick(0.1f + 0.4f * 0.1f);
            float glow = flash.Light;
            Assert.That(glow, Is.GreaterThan(1f).And.LessThan(3f), "glowing, below the strike");
            flash.Tick(0.4f * 0.15f);
            Assert.That(flash.Light, Is.EqualTo(1f + 2f * 0.6f).Within(1e-4f), "the second strike");
            flash.Tick(0.4f * 0.3f);
            float late = flash.Light;
            Assert.That(late, Is.GreaterThan(1f).And.LessThan(glow), "fading");
            flash.Tick(0.4f);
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
