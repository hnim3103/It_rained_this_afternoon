using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class VisorRainTests {
        private static VisorRain Visor() =>
            new VisorRain(new[] { 0f, 0.3f, 0.45f, 0.6f }, fadeTime: 2f, slide: 0.05f, slidePerSpeed: 0.01f);

        private static void Tick(VisorRain visor, float seconds, WeatherLevel level, float speed = 0f, bool shown = true) {
            for (int i = 0; i < (int)(seconds / 0.1f + 0.5f); i++) {
                visor.Tick(0.1f, level, speed, shown);
            }
        }

        [Test]
        public void Clear_NoDrops() {
            VisorRain visor = Visor();
            Tick(visor, 5f, WeatherLevel.Clear);
            Assert.That(visor.Alpha, Is.EqualTo(0f));
        }

        [Test]
        public void Downpour_FadesInToItsAlpha() {
            VisorRain visor = Visor();
            Tick(visor, 0.6f, WeatherLevel.Downpour);
            Assert.That(visor.Alpha, Is.EqualTo(0.3f).Within(1e-4f), "1 alpha per fade time: 0.6 over 1.2 s, half way at 0.6 s");
            Tick(visor, 5f, WeatherLevel.Downpour);
            Assert.That(visor.Alpha, Is.EqualTo(0.6f).Within(1e-4f));
        }

        [Test]
        public void LighterRain_SettlesLower() {
            VisorRain visor = Visor();
            Tick(visor, 5f, WeatherLevel.Downpour);
            Tick(visor, 5f, WeatherLevel.Drizzle);
            Assert.That(visor.Alpha, Is.EqualTo(0.3f).Within(1e-4f));
        }

        [Test]
        public void Hidden_FadesOut() {
            VisorRain visor = Visor();
            Tick(visor, 5f, WeatherLevel.Rain);
            Tick(visor, 5f, WeatherLevel.Rain, shown: false);
            Assert.That(visor.Alpha, Is.EqualTo(0f));
        }

        [Test]
        public void Drops_SlideFasterWithSpeed() {
            VisorRain still = Visor();
            VisorRain riding = Visor();
            Tick(still, 1f, WeatherLevel.Rain, speed: 0f);
            Tick(riding, 1f, WeatherLevel.Rain, speed: 10f);
            Assert.That(still.Slide, Is.EqualTo(0.05f).Within(1e-4f));
            Assert.That(riding.Slide, Is.EqualTo(0.15f).Within(1e-4f));
        }
    }
}
