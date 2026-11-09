using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class WeatherLookTests {
        private WeatherLook _look;

        [SetUp]
        public void SetUp() => _look = ScriptableObject.CreateInstance<WeatherLook>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_look);

        [Test]
        public void Defaults_MatchThePlan() {
            Assert.That(_look.MaxRainParticles, Is.EqualTo(3000));
            Assert.That(_look.RainLifetime, Is.EqualTo(1f));
            Assert.That(_look.RainPerSecond(WeatherLevel.Clear), Is.EqualTo(0f));
            Assert.That(_look.RainPerSecond(WeatherLevel.Drizzle), Is.EqualTo(300f));
            Assert.That(_look.RainPerSecond(WeatherLevel.Rain), Is.EqualTo(900f));
            Assert.That(_look.RainPerSecond(WeatherLevel.Downpour), Is.EqualTo(2500f));
            Assert.That(_look.DarkSun, Is.EqualTo(0.25f));
            Assert.That(_look.DarkAmbient, Is.EqualTo(0.45f));
            Assert.That(_look.DarkSky, Is.EqualTo(0.35f));
            Assert.That(_look.Fog.Min, Is.EqualTo(0.012f));   // thick enough to hide the street end ~150 m ahead
            Assert.That(_look.Fog.Max, Is.EqualTo(0.03f));
            Assert.That(_look.WetTime, Is.EqualTo(5f));   // development_plan §3.1: wets in 5 s, dries in 20 s
            Assert.That(_look.DryTime, Is.EqualTo(20f));
            Assert.That(_look.WetSmoothness, Is.EqualTo(0.85f));
            Assert.That(_look.WetDarken, Is.EqualTo(0.7f));
            Assert.That(_look.FlashBoost, Is.EqualTo(3f));   // lightning × 3 for 0.1 s
            Assert.That(_look.FlashTime, Is.EqualTo(0.1f));
            Assert.That(_look.SplashMinWetness, Is.EqualTo(0.5f));   // splashes while _Wetness > 0.5, at most 200 particles
            Assert.That(_look.MaxSplashParticles, Is.EqualTo(200));
            Assert.That(_look.VisorAlpha, Is.EqualTo(new[] { 0f, 0.3f, 0.45f, 0.6f }));   // visor drops alpha up to 0.6
        }

        [Test]
        public void ClearSky_IsBrightWithoutRain() {
            WeatherLookValues clear = _look.Evaluate(0f, WeatherLevel.Clear);
            Assert.That(clear.SunIntensity, Is.EqualTo(1f));
            Assert.That(clear.AmbientScale, Is.EqualTo(1f));
            Assert.That(clear.SkyExposure, Is.EqualTo(1f));
            Assert.That(clear.FogDensity, Is.EqualTo(0.012f).Within(1e-6f));
            Assert.That(clear.FogColor == _look.ClearFogColor, Is.True, "fog colour");
            Assert.That(clear.RainPerSecond, Is.EqualTo(0f));
        }

        [Test]
        public void FullDarkness_DimsTheSunTheSkyAndTheAmbient_AndThickensTheFog() {
            WeatherLookValues dark = _look.Evaluate(1f, WeatherLevel.Rain);
            Assert.That(dark.SunIntensity, Is.EqualTo(0.25f).Within(1e-6f));
            Assert.That(dark.AmbientScale, Is.EqualTo(0.45f).Within(1e-6f));
            Assert.That(dark.SkyExposure, Is.EqualTo(0.35f).Within(1e-6f));
            Assert.That(dark.FogDensity, Is.EqualTo(0.03f).Within(1e-6f));
            Assert.That(dark.FogColor == _look.DarkFogColor, Is.True, "fog colour");
        }

        [Test]
        public void HalfDarkness_IsHalfway() {
            Assert.That(_look.Evaluate(0.5f, WeatherLevel.Clear).SunIntensity, Is.EqualTo(0.625f).Within(1e-6f));
        }

        [Test]
        public void Darkness_IsClampedTo0To1() {
            Assert.That(_look.Evaluate(-1f, WeatherLevel.Clear).SunIntensity, Is.EqualTo(1f));
            Assert.That(_look.Evaluate(2f, WeatherLevel.Clear).SunIntensity, Is.EqualTo(0.25f).Within(1e-6f));
        }

        [Test]
        public void RainGrowsWithTheLevel() {
            float drizzle = _look.Evaluate(1f, WeatherLevel.Drizzle).RainPerSecond;
            float rain = _look.Evaluate(1f, WeatherLevel.Rain).RainPerSecond;
            float downpour = _look.Evaluate(1f, WeatherLevel.Downpour).RainPerSecond;
            Assert.That(drizzle, Is.GreaterThan(0f));
            Assert.That(rain, Is.GreaterThan(drizzle));
            Assert.That(downpour, Is.GreaterThan(rain));
        }

        [Test]
        public void RainNeverExceedsTheParticleBudget() {   // GDD §9: at most 3000 rain particles alive
            for (var level = WeatherLevel.Clear; level <= WeatherLevel.Downpour; level++) {
                Assert.That(_look.RainPerSecond(level) * _look.RainLifetime, Is.LessThanOrEqualTo(_look.MaxRainParticles), level.ToString());
            }
        }

        [Test]
        public void LingeringClouds_StayDarkWithoutRain() {
            WeatherLookValues lingering = _look.Evaluate(0.8f, WeatherLevel.Clear);
            Assert.That(lingering.RainPerSecond, Is.EqualTo(0f));
            Assert.That(lingering.SunIntensity, Is.LessThan(0.5f));
        }
    }
}
