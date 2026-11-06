using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class StatusMeterTests {
        private static StatusMeter Meter(float wetLimit = 70f, float embarrassmentLimit = 60f) =>
            new StatusMeter(new StatusTuning(), wetLimit, embarrassmentLimit);

        [Test]
        public void Shares_AreHowFullEachBarIs_CappedAtFull() {   // the HUD shows a percentage, not the raw numbers
            var meter = Meter(wetLimit: 70f, embarrassmentLimit: 60f);
            Assert.That(meter.WetShare, Is.Zero);
            meter.Tick(1f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.WetShare, Is.EqualTo(meter.Wetness / 70f).Within(1e-5f));
            meter.Tick(60f, WeatherLevel.Downpour, 16f, false);
            Assert.That(meter.WetShare, Is.EqualTo(1f), "full, never past it");
            meter.Tick(1f, WeatherLevel.Clear, 0f, true);
            Assert.That(meter.EmbarrassmentShare, Is.EqualTo(meter.Embarrassment / 60f).Within(1e-5f));
        }

        [Test]
        public void Wetness_GrowsAtTheGddRate() {
            var meter = Meter();
            meter.Tick(1f, WeatherLevel.Downpour, 16f, false);
            Assert.That(meter.Wetness, Is.EqualTo(14.76f).Within(1e-3f));
        }

        [Test]
        public void Raincoat_LeaksThreePercent_SpeedIncluded() {   // development plan §0: 9 × (1 + 0.04 × 16) × 0.03 per s
            var meter = Meter();
            meter.Tick(10f, WeatherLevel.Downpour, 16f, true);
            Assert.That(meter.Wetness, Is.EqualTo(4.428f).Within(1e-3f));
        }

        [Test]
        public void TheTuningAsset_LeaksThreePercentToo() {
            Assert.That(TestAssets.Tuning().Status.CoatBlock, Is.EqualTo(0.97f));
        }

        [Test]
        public void Embarrassment_GrowsOnlyUnderTheCoat_WhenTheRainIsLight() {
            var meter = Meter();
            meter.Tick(2f, WeatherLevel.Clear, 10f, true);
            Assert.That(meter.Embarrassment, Is.EqualTo(6f).Within(1e-3f));
            meter.Tick(10f, WeatherLevel.Rain, 10f, true);
            meter.Tick(10f, WeatherLevel.Clear, 10f, false);
            Assert.That(meter.Embarrassment, Is.EqualTo(6f).Within(1e-3f));
        }

        [Test]
        public void Stats_NeverDecrease_AndStopAt100() {
            var meter = Meter(wetLimit: 100f);
            meter.Tick(20f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.Wetness, Is.EqualTo(100f));
            meter.Tick(20f, WeatherLevel.Clear, 0f, false);
            Assert.That(meter.Wetness, Is.EqualTo(100f));
        }

        [Test]
        public void Soaked_OnceWetnessReachesTheLimit() {   // 40 / 9 = 4.44 s
            var meter = Meter(wetLimit: 40f);
            meter.Tick(4.4f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.IsSoaked, Is.False);
            meter.Tick(0.1f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.IsSoaked, Is.True);
        }

        [Test]
        public void Embarrassed_OnceEmbarrassmentReachesTheLimit() {   // 25 / 3 = 8.33 s
            var meter = Meter(embarrassmentLimit: 25f);
            meter.Tick(8.3f, WeatherLevel.Clear, 0f, true);
            Assert.That(meter.IsEmbarrassed, Is.False);
            meter.Tick(0.1f, WeatherLevel.Clear, 0f, true);
            Assert.That(meter.IsEmbarrassed, Is.True);
        }

        [Test]
        public void TickZero_ChangesNothing() {
            var meter = Meter();
            meter.Tick(1f, WeatherLevel.Rain, 5f, false);
            float wetness = meter.Wetness;
            meter.Tick(0f, WeatherLevel.Downpour, 16f, false);
            Assert.That(meter.Wetness, Is.EqualTo(wetness));
        }
    }
}
