using System.Linq;
using ItRained.Core;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The story layer of each level (Docs/story_plan.md): where it ends, who waits, the light, the lines.</summary>
    public sealed class StoryTests {
        private const float Tolerance = 1e-4f;

        // ---- Rules ----

        [Test]
        public void Line_PicksTheLineForEachScene() {
            var story = ScriptableObject.CreateInstance<LevelStory>();
            story.Configure(null, new StoryActor[0], null, "won", "late", "wet", "coat");
            Assert.That(story.Line(ArrivalScene.Victory), Is.EqualTo("won"));
            Assert.That(story.Line(ArrivalScene.Late), Is.EqualTo("late"));
            Assert.That(story.Line(ArrivalScene.Soaked), Is.EqualTo("wet"));
            Assert.That(story.Line(ArrivalScene.Embarrassed), Is.EqualTo("coat"));
            Object.DestroyImmediate(story);
        }

        [TestCase(25f)]
        [TestCase(70f)]
        [TestCase(8f)]
        public void Sun_ShinesDownAtItsElevation(float elevation) {
            TimeOfDay time = Time(elevation, heading: 0f);
            Vector3 light = time.SunRotation * Vector3.forward;
            Assert.That(light.y, Is.EqualTo(-Mathf.Sin(elevation * Mathf.Deg2Rad)).Within(Tolerance));
            Object.DestroyImmediate(time);
        }

        [TestCase(0f, 0f, -1f)]      // sun straight ahead (+Z): light travels back toward the rider
        [TestCase(90f, -1f, 0f)]     // sun to the right (+X): light travels left
        [TestCase(180f, 0f, 1f)]     // sun behind
        public void Sun_ComesFromItsHeading(float heading, float x, float z) {
            TimeOfDay time = Time(0f, heading);
            Vector3 light = time.SunRotation * Vector3.forward;
            Assert.That(light.x, Is.EqualTo(x).Within(Tolerance));
            Assert.That(light.z, Is.EqualTo(z).Within(Tolerance));
            Object.DestroyImmediate(time);
        }

        private static TimeOfDay Time(float elevation, float heading) {
            var time = ScriptableObject.CreateInstance<TimeOfDay>();
            time.Configure(elevation, heading, Color.white, 1f, Color.grey, Color.grey, Color.grey, null, lampsOn: false, Color.white);
            return time;
        }

        // ---- Level data (story_plan.md §2–3) ----

        private static readonly string[] Destinations =
            { "OfficeEntrance", "TechLobby", "GardenCafe", "FamilyHouse", "QuanNhau", "LanHouse", "FamilyHouseNight" };
        private static readonly string[] Light = { "Morning", "Morning", "Sunset", "Afternoon", "Noon", "Sunset", "Night" };
        private static readonly string[] WhoWaits = { "Boss", "Thao", "Lan", "Mum", "Tuan", "LanFather", "Dad" };

        [Test]
        public void EveryLevel_HasAStory_WithADestinationACastALightAndThreeLines() {
            foreach (LevelConfig level in TestAssets.Levels()) {
                LevelStory story = level.Story;
                Assert.That(story, Is.Not.Null, $"level {level.Number}");
                Assert.That(story.Destination, Is.Not.Null, $"level {level.Number} destination");
                Assert.That(story.TimeOfDay, Is.Not.Null, $"level {level.Number} light");
                Assert.That(story.Cast, Is.Not.Empty, $"level {level.Number} cast");
                Assert.That(story.Cast.Select(actor => actor.Prefab), Is.All.Not.Null, $"level {level.Number} cast prefab");
                foreach (ArrivalScene scene in System.Enum.GetValues(typeof(ArrivalScene))) {
                    Assert.That(story.Line(scene), Is.Not.Empty, $"level {level.Number} {scene}");
                }
            }
        }

        [Test]
        public void Destinations_FollowTheStoryPlan() {
            Assert.That(TestAssets.Levels().Select(level => level.Story.Destination.name), Is.EqualTo(Destinations));
        }

        [Test]
        public void TimeOfDay_FollowsTheStoryPlan() {
            Assert.That(TestAssets.Levels().Select(level => level.Story.TimeOfDay.name), Is.EqualTo(Light));
        }

        [Test]
        public void ThePersonWhoWaits_IsInTheCast() {
            foreach (LevelConfig level in TestAssets.Levels()) {
                Assert.That(level.Story.Cast.Select(actor => actor.Prefab.name), Has.Member(WhoWaits[level.Number - 1]),
                    $"level {level.Number}");
            }
        }

        [Test]
        public void Level7_TheWholeFamilyWaits() {
            Assert.That(TestAssets.Levels()[6].Story.Cast.Select(actor => actor.Prefab.name),
                Is.SupersetOf(new[] { "Mum", "Dad", "Grandma", "Brother", "Dog" }));
        }

        [Test]
        public void TheCast_StandsAtTheSet() {          // set pivot = curb line centre, facade +Z; ≤ 9.4 m wide sets
            foreach (LevelConfig level in TestAssets.Levels()) {
                foreach (StoryActor actor in level.Story.Cast) {
                    Assert.That(Mathf.Abs(actor.Position.x), Is.LessThanOrEqualTo(4.7f), $"level {level.Number} {actor.Prefab.name}");
                    Assert.That(actor.Position.z, Is.InRange(-6f, 3f), $"level {level.Number} {actor.Prefab.name}");
                }
            }
        }

        [Test]
        public void EveryLevel_ParksInTheMiddleOfItsLastSegment() {   // where SegmentEnd leaves the gap for the set
            GameTuning tuning = TestAssets.Tuning();
            float length = tuning.Road.SegmentLength;
            foreach (LevelConfig level in TestAssets.Levels()) {
                float spot = level.Distance + tuning.Session.ParkDistance;
                Assert.That(spot % length, Is.EqualTo(length / 2f).Within(0.01f), $"level {level.Number} parks at {spot} m");
            }
        }

        [Test]
        public void NewRoadTuning_PutsTheHouseFrontsEightMetresFromTheCentreLine() {   // StreetSegmentBuilder.FacadeX
            Assert.That(new RoadTuning().FacadeX, Is.EqualTo(8f));
        }

        [Test]
        public void Lamps_ComeOnFromSunset_AndNightTurnsTheSunOff() {
            foreach (LevelConfig level in TestAssets.Levels()) {
                TimeOfDay time = level.Story.TimeOfDay;
                Assert.That(time.LampsOn, Is.EqualTo(time.name == "Sunset" || time.name == "Night"), time.name);
                Assert.That(time.SunIntensity, time.name == "Night" ? Is.Zero : Is.GreaterThan(0f), time.name);
                Assert.That(time.Sky, Is.Not.Null, time.name);
            }
        }
    }
}
