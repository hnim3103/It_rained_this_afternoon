using ItRained.Core;
using ItRained.Weather;
using NUnit.Framework;
using UnityEditor;

namespace ItRained.Tests {
    /// <summary>The Gate 2 worst case (phase 2 plan, task 10): level 1's street, traffic density 2.0, a downpour that lasts.</summary>
    public sealed class StressLevelTests {
        private static LevelConfig Stress() =>
            AssetDatabase.LoadAssetAtPath<LevelConfig>("Assets/Data/Debug/StressTest.asset");

        [Test]
        public void Exists() => Assert.That(Stress(), Is.Not.Null, "Data/Debug/StressTest.asset");

        [Test]
        public void HasDenseTraffic() => Assert.That(Stress().TrafficDensity, Is.EqualTo(2f));

        [Test]
        public void RainsOnlyDownpours_SoonAndForLong() {
            WeatherSettings weather = Stress().Weather;
            Assert.That(weather.RainWeight(WeatherLevel.Drizzle), Is.EqualTo(0f));
            Assert.That(weather.RainWeight(WeatherLevel.Rain), Is.EqualTo(0f));
            Assert.That(weather.RainWeight(WeatherLevel.Downpour), Is.GreaterThan(0f));
            Assert.That(weather.FalseAlarmChance, Is.EqualTo(0f));
            Assert.That(weather.ClearTime.Max + weather.WarningTime, Is.LessThanOrEqualTo(10f), "raining within 10 s");
            Assert.That(weather.RainTime.Min, Is.GreaterThanOrEqualTo(90f), "long enough for a 60 s measurement");
            Assert.That(weather.IntensityChangeChance, Is.EqualTo(0f), "stays a downpour");
        }

        [Test]
        public void LastsThroughTheMeasurement() {
            LevelConfig stress = Stress();
            Assert.That(stress.Distance, Is.GreaterThanOrEqualTo(3000f), "no arrival within the 60 s");
            Assert.That(stress.TimeLimit, Is.GreaterThanOrEqualTo(300f), "not late within the 60 s");
            Assert.That(stress.WetLimit, Is.EqualTo(100f), "in the raincoat, not soaked within the 60 s");
            Assert.That(stress.EmbarrassmentLimit, Is.EqualTo(100f));
        }

        [Test]
        public void IsNotOneOfTheSevenLevels() =>
            Assert.That(TestAssets.Levels(), Has.No.Member(Stress()), "the menu never lists it");
    }
}
