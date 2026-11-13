using System.Collections.Generic;
using System.Linq;
using ItRained.Environment;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine.TestTools.Constraints;
using Is = UnityEngine.TestTools.Constraints.Is;   // Unity's Is: NUnit's plus Is.Not.AllocatingGCMemory()

namespace ItRained.Tests {
    public sealed class SidewalkCrowdTests {
        private const float Length = 50f;
        private const int Kinds = 3;
        private static readonly StreetLifeTuning Tuning = new StreetLifeTuning();

        // Five segments as the treadmill shows them, one behind the start, all in one weather.
        private static SidewalkCrowd Fill(WeatherLevel weather, int seed = 7, int spots = 20, float first = -50f) {
            var crowd = new SidewalkCrowd(Tuning, seed, Kinds, Length);
            float[] starts = Enumerable.Range(0, 5).Select(i => first + i * Length).ToArray();
            crowd.Fill(starts, Enumerable.Repeat(weather, 5).ToArray(), Enumerable.Repeat(spots, 5).ToArray());
            return crowd;
        }

        private static HashSet<(int, int)> Taken(SidewalkCrowd crowd) =>
            new HashSet<(int, int)>(crowd.Figures.Take(crowd.Count).Select(figure => (figure.Slot, figure.Spot)));

        [Test]
        public void Defaults_StayWithinThirtyFigures_AndGrowWithTheRain() {
            Assert.That(Tuning.MaxFigures, Is.LessThanOrEqualTo(30), "Phase 3 plan, task 5: ≤ 30 figures visible");
            Assert.That(Tuning.Share(WeatherLevel.Clear), Is.EqualTo(0f));
            Assert.That(Tuning.Share(WeatherLevel.Drizzle), Is.GreaterThan(0f));
            Assert.That(Tuning.Share(WeatherLevel.Rain), Is.GreaterThan(Tuning.Share(WeatherLevel.Drizzle)));
            Assert.That(Tuning.Share(WeatherLevel.Downpour), Is.GreaterThan(Tuning.Share(WeatherLevel.Rain)));
        }

        [Test]
        public void ClearWeather_LeavesTheAwningsEmpty() {
            Assert.That(Fill(WeatherLevel.Clear).Count, Is.Zero);
        }

        [Test]
        public void MoreRain_MorePeople_AndTheDrizzlesPeopleStay() {
            SidewalkCrowd drizzle = Fill(WeatherLevel.Drizzle, spots: 10), rain = Fill(WeatherLevel.Rain, spots: 10);
            SidewalkCrowd downpour = Fill(WeatherLevel.Downpour, spots: 10);   // 50 spots: under the cap
            Assert.That(drizzle.Count, Is.GreaterThan(0));
            Assert.That(rain.Count, Is.GreaterThan(drizzle.Count));
            Assert.That(downpour.Count, Is.GreaterThan(rain.Count));
            Assert.That(Taken(drizzle).IsSubsetOf(Taken(rain)), "one roll per spot");
            Assert.That(Taken(rain).IsSubsetOf(Taken(downpour)));
        }

        [TestCase(WeatherLevel.Drizzle)]
        [TestCase(WeatherLevel.Rain)]
        [TestCase(WeatherLevel.Downpour)]
        public void OverAWholeStreet_TheTakenShareMatchesTheTuning(WeatherLevel weather) {
            int taken = 0, spots = 0;
            for (float first = 0f; first < 400f * Length; first += 5f * Length) {
                SidewalkCrowd crowd = Fill(weather, spots: 6, first: first);   // 30 spots a fill: a downpour takes about 12
                taken += crowd.Count;
                spots += 30;
            }
            Assert.That(taken / (float)spots, Is.EqualTo(Tuning.Share(weather)).Within(0.04f));
        }

        [Test]
        public void ADownpour_NeverShowsMoreThanTheCap_AndShortChangesOnlyTheNewestSegmentAhead() {
            var crowd = new SidewalkCrowd(Tuning, 7, Kinds, Length);
            float[] starts = { 150f, -50f, 100f, 0f, 50f };   // the treadmill's slots are in no order
            crowd.Fill(starts, Enumerable.Repeat(WeatherLevel.Downpour, 5).ToArray(), Enumerable.Repeat(40, 5).ToArray());
            Assert.That(crowd.Count, Is.EqualTo(Tuning.MaxFigures));
            float[] filled = crowd.Figures.Take(crowd.Count).Select(figure => starts[figure.Slot]).ToArray();
            Assert.That(filled, Is.Ordered, "rearmost first");
            Assert.That(filled, Has.Member(-50f), "the segment behind, in the mirrors, is served first");
        }

        [Test]
        public void TheSameSeedAndSegment_GetTheSamePeople_AnotherSeedOthers() {
            SidewalkCrowd a = Fill(WeatherLevel.Rain), b = Fill(WeatherLevel.Rain), other = Fill(WeatherLevel.Rain, seed: 8);
            Assert.That(a.Figures.Take(a.Count), Is.EqualTo(b.Figures.Take(b.Count)));
            Assert.That(Taken(a).SetEquals(Taken(other)), Is.False);
        }

        [Test]
        public void EveryFigure_IsAKnownModel_TurnedWithinTheJitter() {
            SidewalkCrowd crowd = Fill(WeatherLevel.Downpour);
            Assert.That(crowd.Figures.Take(crowd.Count).Select(figure => figure.Kind).Distinct().OrderBy(kind => kind),
                Is.EqualTo(new[] { 0, 1, 2 }), "every model turns up");
            foreach (SidewalkCrowd.Figure figure in crowd.Figures.Take(crowd.Count)) {
                Assert.That(figure.Yaw, Is.InRange(-Tuning.YawJitter, Tuning.YawJitter));
            }
        }

        [Test]
        public void ASegmentWithoutShelter_StaysEmpty() {
            Assert.That(Fill(WeatherLevel.Downpour, spots: 0).Count, Is.Zero);
        }

        [Test]
        public void Fill_DoesNotAllocate() {   // runs on every recycled segment
            var crowd = new SidewalkCrowd(Tuning, 7, Kinds, Length);
            float[] starts = { -50f, 0f, 50f, 100f, 150f };
            var weather = new[] { WeatherLevel.Rain, WeatherLevel.Rain, WeatherLevel.Downpour, WeatherLevel.Drizzle, WeatherLevel.Clear };
            int[] spots = { 20, 20, 20, 20, 20 };
            crowd.Fill(starts, weather, spots);
            Assert.That(() => crowd.Fill(starts, weather, spots), Is.Not.AllocatingGCMemory());
        }
    }
}
