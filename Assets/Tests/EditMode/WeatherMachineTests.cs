using System.Collections.Generic;
using ItRained.Core;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class WeatherMachineTests {
        private static WeatherSettings Settings(float falseAlarm = 0f, float change = 0f,
            float drizzle = 1f, float rain = 1f, float downpour = 1f, float warning = 4f) =>
            new WeatherSettings(new FloatRange(10f, 20f), new FloatRange(10f, 20f), warning, falseAlarm, change,
                drizzle, rain, downpour, cloudLingerTime: 6f, fixedSeed: true, seed: 1);

        private static List<(WeatherPhase Phase, WeatherLevel Level, float Time)> Record(WeatherMachine weather,
            float seconds, float dt = 0.1f) {
            var changes = new List<(WeatherPhase, WeatherLevel, float)>();
            float time = 0f;
            weather.Changed += (phase, level) => changes.Add((phase, level, time));
            int steps = (int)(seconds / dt);
            for (int i = 0; i < steps; i++) {
                time += dt;
                weather.Tick(dt);
            }
            return changes;
        }

        private static void TickUntil(WeatherMachine weather, WeatherPhase phase) {
            for (int i = 0; i < 10000 && weather.Phase != phase; i++) {
                weather.Tick(0.1f);
            }
            Assert.That(weather.Phase, Is.EqualTo(phase));
        }

        [Test]
        public void SameSeed_GivesTheSameWeather() {
            var first = Record(new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 42), 600f);
            var second = Record(new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 42), 600f);
            Assert.That(first, Is.Not.Empty);
            Assert.That(second, Is.EqualTo(first));
        }

        [Test]
        public void Rain_AlwaysStartsAfterAWarningOfTheWarningTime() {
            var changes = Record(new WeatherMachine(Settings(warning: 3f), 7), 2000f);
            for (int i = 1; i < changes.Count; i++) {
                if (changes[i].Phase == WeatherPhase.Raining && changes[i - 1].Phase != WeatherPhase.Raining) {
                    Assert.That(changes[i - 1].Phase, Is.EqualTo(WeatherPhase.Warning));
                    Assert.That(changes[i].Time - changes[i - 1].Time, Is.EqualTo(3f).Within(0.11f));
                }
            }
        }

        [Test]
        public void RainStops_WithoutWarning_AndTheCloudsLinger() {
            var weather = new WeatherMachine(Settings(), 3);
            TickUntil(weather, WeatherPhase.Raining);
            TickUntil(weather, WeatherPhase.Clear);
            Assert.That(weather.Level, Is.EqualTo(WeatherLevel.Clear));
            Assert.That(weather.Darkness, Is.GreaterThan(0.9f));
            weather.Tick(6f);
            Assert.That(weather.Darkness, Is.EqualTo(0f));
        }

        [Test]
        public void FalseAlarms_FollowTheSetting() {
            var settings = new WeatherSettings(new FloatRange(1f, 2f), new FloatRange(1f, 2f), 2f, 0.35f, 0f,
                1f, 1f, 1f, 1f, true, 1);
            var weather = new WeatherMachine(settings, 11);
            int warnings = 0;
            int falseAlarms = 0;
            var previous = weather.Phase;
            weather.Changed += (phase, level) => {
                if (phase == WeatherPhase.Warning) warnings++;
                if (phase == WeatherPhase.Clear && previous == WeatherPhase.Warning) falseAlarms++;
                previous = phase;
            };
            while (warnings < 2000) {
                weather.Tick(0.5f);
            }
            Assert.That(falseAlarms / (float)warnings, Is.InRange(0.32f, 0.38f));
        }

        [Test]
        public void FalseAlarms_CanThunder() {
            var weather = new WeatherMachine(Settings(falseAlarm: 1f, drizzle: 0f, rain: 0f, downpour: 1f), 5);
            TickUntil(weather, WeatherPhase.Warning);
            Assert.That(weather.Thunder, Is.True);
            Assert.That(weather.Forecast, Is.EqualTo(WeatherLevel.Clear));
            weather.Tick(4.05f);
            Assert.That(weather.Phase, Is.EqualTo(WeatherPhase.Clear));
        }

        [Test]
        public void DrizzleWarnings_NeverThunder() {
            var weather = new WeatherMachine(Settings(drizzle: 1f, rain: 0f, downpour: 0f), 5);
            for (int i = 0; i < 20; i++) {
                TickUntil(weather, WeatherPhase.Warning);
                Assert.That(weather.Thunder, Is.False);
                TickUntil(weather, WeatherPhase.Clear);
            }
        }

        [Test]
        public void Weights_PickTheRainLevel() {
            var weather = new WeatherMachine(Settings(drizzle: 0f, rain: 0f, downpour: 1f), 4);
            for (int i = 0; i < 20; i++) {
                TickUntil(weather, WeatherPhase.Warning);
                Assert.That(weather.Thunder, Is.True);
                TickUntil(weather, WeatherPhase.Raining);
                Assert.That(weather.Level, Is.EqualTo(WeatherLevel.Downpour));
                TickUntil(weather, WeatherPhase.Clear);
            }
        }

        [Test]
        public void IntensityChange_KeepsItRainingAtAnotherLevel() {
            var weather = new WeatherMachine(Settings(change: 1f), 9);
            TickUntil(weather, WeatherPhase.Raining);
            var first = weather.Level;
            var changes = new List<(WeatherPhase Phase, WeatherLevel Level)>();
            weather.Changed += (phase, level) => changes.Add((phase, level));
            while (changes.Count == 0) {
                weather.Tick(0.1f);
            }
            Assert.That(changes[0].Phase, Is.EqualTo(WeatherPhase.Raining));
            Assert.That(changes[0].Level, Is.Not.EqualTo(first));
        }

        [Test]
        public void ZeroWeights_NeverRain() {
            var weather = new WeatherMachine(Settings(drizzle: 0f, rain: 0f, downpour: 0f), 4);
            var changes = Record(weather, 600f);
            Assert.That(changes, Is.Empty);
            Assert.That(weather.Phase, Is.EqualTo(WeatherPhase.Clear));
        }

        [Test]
        public void LargeStep_MatchesSmallSteps() {
            var big = new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 21);
            var small = new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 21);
            big.Tick(60f);
            for (int i = 0; i < 600; i++) {
                small.Tick(0.1f);
            }
            Assert.That(big.Phase, Is.EqualTo(small.Phase));
            Assert.That(big.Level, Is.EqualTo(small.Level));
            Assert.That(big.PhaseTimeLeft, Is.EqualTo(small.PhaseTimeLeft).Within(1e-3f));
        }

        [Test]
        public void TickZero_ChangesNothing() {
            var weather = new WeatherMachine(Settings(), 2);
            weather.Tick(5f);
            float left = weather.PhaseTimeLeft;
            float darkness = weather.Darkness;
            weather.Tick(0f);
            Assert.That(weather.PhaseTimeLeft, Is.EqualTo(left));
            Assert.That(weather.Darkness, Is.EqualTo(darkness));
        }
    }
}
