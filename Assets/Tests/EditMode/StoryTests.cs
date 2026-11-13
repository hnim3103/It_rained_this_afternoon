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

        private static ArrivalSceneData Said(string text) => new ArrivalSceneData(new[] { new SceneLine(0, text, 0f) });

        [Test]
        public void Scene_PicksTheDataForEachOutcome() {
            var story = ScriptableObject.CreateInstance<LevelStory>();
            story.Configure(null, new StoryActor[0], null, Said("won"), Said("late"), Said("wet"), Said("coat"));
            Assert.That(story.Scene(ArrivalScene.Victory).Lines[0].Text, Is.EqualTo("won"));
            Assert.That(story.Scene(ArrivalScene.Late).Lines[0].Text, Is.EqualTo("late"));
            Assert.That(story.Scene(ArrivalScene.Soaked).Lines[0].Text, Is.EqualTo("wet"));
            Assert.That(story.Scene(ArrivalScene.Embarrassed).Lines[0].Text, Is.EqualTo("coat"));
            Object.DestroyImmediate(story);
        }

        [Test]
        public void ALine_WithoutItsOwnTime_UsesTheDefault() {
            var scene = new ArrivalSceneData(new[] { new SceneLine(0, "a", 0f), new SceneLine(0, "b", 4f) });
            Assert.That(scene.Seconds(2.5f), Is.EqualTo(new[] { 2.5f, 4f }));
        }

        [Test]
        public void TheLines_FromTheCutOn_PlayInTheCut() {
            var scene = new ArrivalSceneData(new[] { new SceneLine(0, "a", 0f), new SceneLine(1, "b", 0f), new SceneLine(0, "c", 0f) },
                cutSet: null, cutCast: new StoryActor[0], cutFrom: 1);
            Assert.That(new[] { scene.InCut(0), scene.InCut(1), scene.InCut(2) }, Is.EqualTo(new[] { false, true, true }));
            Assert.That(new ArrivalSceneData(new[] { new SceneLine(0, "a", 0f) }).InCut(0), Is.False, "no cut");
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

        // ---- Level data (Story v2, story_plan.md §2, "Changes from v1" and §2a) ----

        private static readonly string[] Titles =
            { "Sáng thứ Hai đi chợ", "Đi phỏng vấn", "Đi hẹn hò", "Ngày đầu đi làm", "Cơn rào bất chợt", "Đón người yêu", "Bão về" };
        private static readonly string[] Destinations =
            { "FamilyHouse", "TechLobby", "GardenCafe", "OfficeEntrance", "QuanNhau", "LanHouse", "FamilyHouseNight" };
        private static readonly string[] Light = { "Morning", "Noon", "Sunset", "Morning", "Afternoon", "Dusk", "Night" };
        private static readonly string[] WhoWaits = { "Mum", "Thao", "Lan", "Boss", "Tuan", "LanFather", "Dad" };
        private const int OfficeLevel = 4;

        [Test]
        public void EveryLevel_HasAStory_WithADestinationACastALightAndFourScenes() {
            foreach (LevelConfig level in TestAssets.Levels()) {
                LevelStory story = level.Story;
                Assert.That(story, Is.Not.Null, $"level {level.Number}");
                Assert.That(story.Destination, Is.Not.Null, $"level {level.Number} destination");
                Assert.That(story.TimeOfDay, Is.Not.Null, $"level {level.Number} light");
                Assert.That(story.Cast, Is.Not.Empty, $"level {level.Number} cast");
                Assert.That(story.Cast.Select(actor => actor.Prefab), Is.All.Not.Null, $"level {level.Number} cast prefab");
                foreach (ArrivalScene outcome in System.Enum.GetValues(typeof(ArrivalScene))) {
                    ArrivalSceneData scene = story.Scene(outcome);
                    string where = $"level {level.Number} {outcome}";
                    Assert.That(scene.Lines, Is.Not.Empty, where);
                    for (int i = 0; i < scene.Lines.Count; i++) {
                        SceneLine line = scene.Lines[i];
                        Assert.That(line.Text, Is.Not.Empty, $"{where} line {i}");
                        int people = scene.InCut(i) ? scene.CutCast.Count : story.Cast.Count;
                        Assert.That(line.Speaker, Is.InRange(-1, people - 1), $"{where} line {i}: speaker is someone there");
                    }
                    Assert.That(scene.Poses.Count, Is.EqualTo(0).Or.EqualTo(story.Cast.Count), $"{where}: a pose per person, or none");
                }
                Assert.That(story.Cast.Select(actor => actor.Name), Is.All.Not.Empty, $"level {level.Number}: every person has a name");
                Assert.That(story.SignText, Is.Not.Empty, $"level {level.Number}: its sign says something");
            }
        }

        [Test]
        public void EveryCamera_StandsInsideTheSet_LookingOutAtTheStreet() {   // story_plan.md §7, shot 1
            foreach (LevelConfig level in TestAssets.Levels()) {
                Assert.That(level.Story.CameraPosition.z, Is.LessThan(0f), $"level {level.Number}: behind the front");
                Assert.That(level.Story.CameraLookAt.z, Is.GreaterThan(1f), $"level {level.Number}: looking out at the curb");
            }
        }

        [Test]
        public void Level4_FollowsTheDesign() {   // story_plan.md §7, v1's level 1 table, moved to level 4 in Story v2
            LevelStory story = TestAssets.Levels()[OfficeLevel - 1].Story;
            Assert.That(story.Scene(ArrivalScene.Victory).Lines.Select(line => line.Text), Has.Some.Contains("5 triệu"), "the boss names the trial pay");
            Assert.That(story.Scene(ArrivalScene.Victory).Poses[0], Is.EqualTo("ArmsCrossedSmoking"), "the boss smokes, arms crossed");
            Assert.That(story.Scene(ArrivalScene.Victory).EmptyDoor, Is.False, "only on time does the boss wait at the door");
            Assert.That(story.Scene(ArrivalScene.Embarrassed).Lines[0].Text, Does.Contain("bão riêng"));
            // Every failure (designer, 2026-11-06): nobody at the door, every line inside the office.
            foreach (ArrivalScene failure in new[] { ArrivalScene.Late, ArrivalScene.Soaked, ArrivalScene.Embarrassed }) {
                ArrivalSceneData scene = story.Scene(failure);
                Assert.That(scene.EmptyDoor, Is.True, $"{failure}: nobody at the door");
                Assert.That(scene.CutSet, Is.Not.Null, $"{failure}: cuts to the office");
                Assert.That(scene.CutSet.name, Is.EqualTo("OfficeInterior"));
                Assert.That(Enumerable.Range(0, scene.Lines.Count).All(scene.InCut), Is.True, $"{failure}: every line in the office");
            }
            ArrivalSceneData late = story.Scene(ArrivalScene.Late);
            Assert.That(late.CutCast[late.Lines[0].Speaker].Prefab.name, Is.EqualTo("Boss"), "the boss scolds, inside");
            Assert.That(late.CutPoses[late.Lines[0].Speaker], Is.EqualTo("Scolding"));
            ArrivalSceneData coat = story.Scene(ArrivalScene.Embarrassed);
            Assert.That(coat.CutCast[coat.Lines[0].Speaker].Prefab.name, Is.EqualTo("Boss"));
            ArrivalSceneData soaked = story.Scene(ArrivalScene.Soaked);
            Assert.That(soaked.CutCast.Select(actor => actor.Prefab.name), Is.EquivalentTo(new[] { "Coworker1", "Coworker2" }), "no boss: the coworkers");
            Assert.That(soaked.Lines.Select(line => line.Speaker).Distinct(), Is.EquivalentTo(new[] { 0, 1 }), "both laugh at Minh");
        }

        [Test]
        public void SomeoneAbsent_IsInTheCast_AndSaysNothing() {
            foreach (LevelConfig level in TestAssets.Levels()) {
                foreach (ArrivalScene outcome in System.Enum.GetValues(typeof(ArrivalScene))) {
                    ArrivalSceneData scene = level.Story.Scene(outcome);
                    foreach (int absent in scene.Absent) {
                        Assert.That(absent, Is.InRange(0, level.Story.Cast.Count - 1), $"level {level.Number} {outcome}");
                        Assert.That(Enumerable.Range(0, scene.Lines.Count).Where(i => !scene.InCut(i)).Select(i => scene.Lines[i].Speaker),
                            Has.No.Member(absent), $"level {level.Number} {outcome}: an absent person does not speak");
                    }
                }
            }
        }

        [Test]
        public void EveryLevelButTheOffice_FollowsTheDraft() {   // story_plan.md §7, "Levels 2–7", approved 2026-11-06
            LevelConfig[] levels = TestAssets.Levels();
            Assert.That(levels[1].Story.Scene(ArrivalScene.Late).Absent, Is.EqualTo(new[] { 0 }), "level 2 late: Thảo is gone");
            Assert.That(levels[5].Story.Scene(ArrivalScene.Late).Absent, Is.EqualTo(new[] { 0 }), "level 6 late: Lan went inside");
            LevelStory home = levels[6].Story;
            int lan = Enumerable.Range(0, home.Cast.Count).Single(i => home.Cast[i].Prefab.name == "Lan");
            Assert.That(home.Cast[lan].RidesWithMinh, Is.True, "level 7: Lan rides pillion");
            Assert.That(home.Scene(ArrivalScene.Victory).Lines.Select(line => line.Speaker), Has.Member(lan), "and greets the family");
            foreach (LevelConfig level in levels.Where(level => level.Number != OfficeLevel)) {
                foreach (ArrivalScene outcome in System.Enum.GetValues(typeof(ArrivalScene))) {
                    ArrivalSceneData scene = level.Story.Scene(outcome);
                    Assert.That(scene.Poses.Count, Is.EqualTo(level.Story.Cast.Count), $"level {level.Number} {outcome}: a pose per person");
                    Assert.That(scene.CutSet, Is.Null, $"level {level.Number} {outcome}: played at the destination");
                }
            }
        }

        [Test]
        public void TheStoryCards_ComeAfterLevels1_2And7() {   // story_plan.md §2a: Tuấn's tip, the job offer, the closing card
            LevelConfig[] levels = TestAssets.Levels();
            Assert.That(levels[0].Story.Scene(ArrivalScene.Victory).Card, Does.Contain("Tuấn").And.Contain("Mây Xanh"), "the tip");
            Assert.That(levels[1].Story.Scene(ArrivalScene.Victory).Card, Does.Contain("MÂY XANH").And.Contain("him3107 studio"),
                "the job offer follows the interview");
            Assert.That(levels[6].Story.Scene(ArrivalScene.Victory).Card, Is.Not.Empty, "the closing card");
            int cards = levels.SelectMany(level => System.Enum.GetValues(typeof(ArrivalScene)).Cast<ArrivalScene>()
                .Select(outcome => level.Story.Scene(outcome).Card)).Count(card => !string.IsNullOrEmpty(card));
            Assert.That(cards, Is.EqualTo(3), "only those three");
        }

        [Test]
        public void EveryLevel_OpensOnMinhsMonologue_OfTwoToFourLines() {   // story_plan.md §2b
            foreach (LevelConfig level in TestAssets.Levels()) {
                Assert.That(level.Monologue.Count, Is.InRange(2, 4), level.name);
                Assert.That(level.Monologue, Has.All.Not.Empty, level.name);
            }
        }

        [Test]
        public void Titles_FollowTheStoryPlan() {   // GDD §6 as changed by Story v2
            Assert.That(TestAssets.Levels().Select(level => level.Title), Is.EqualTo(Titles));
        }

        [Test]
        public void Level7_Victory_AnswersGrandmasMondayQuestions() {   // story_plan.md §1: the family opens and closes the week
            LevelStory home = TestAssets.Levels()[6].Story;
            ArrivalSceneData won = home.Scene(ArrivalScene.Victory);
            Assert.That(won.Lines.Select(line => home.Cast[line.Speaker].Prefab.name), Has.Member("Grandma"));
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
        public void EveryLevel_HasAStreetOfItsOwn_OfAtLeastThreeSegments() {   // SegmentSequence needs three kinds
            foreach (LevelConfig level in TestAssets.Levels()) {
                Assert.That(level.Story.StreetSegments.Count, Is.GreaterThanOrEqualTo(3), $"level {level.Number}");
                Assert.That(level.Story.StreetSegments, Has.None.Null.And.Unique, $"level {level.Number}");
            }
        }

        [Test]
        public void NewRoadTuning_PutsTheHouseFrontsEightMetresFromTheCentreLine() {   // StreetSegmentBuilder.FacadeX
            Assert.That(new RoadTuning().FacadeX, Is.EqualTo(8f));
            Assert.That(new RoadTuning().SidewalkHeight, Is.EqualTo(0.15f), "the curb and sidewalk top (build_street_kit.py)");
        }

        [Test]
        public void TheNightPalette_Glows() {   // its emission keyword has gone missing twice; without it no window lights up
            var night = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Materials/PaletteNight.mat");
            Assert.That(night.IsKeywordEnabled("_EMISSION"), Is.True, "rerun It Rained/Data/Seed Level Stories");
            Assert.That(night.GetTexture("_EmissionMap"), Is.Not.Null);
        }

        [Test]
        public void Lamps_ComeOnFromSunset_AndNightTurnsTheSunOff() {   // Sunset, Dusk (level 6) and Night
            foreach (LevelConfig level in TestAssets.Levels()) {
                TimeOfDay time = level.Story.TimeOfDay;
                Assert.That(time.LampsOn, Is.EqualTo(time.name == "Sunset" || time.name == "Dusk" || time.name == "Night"), time.name);
                Assert.That(time.SunIntensity, time.name == "Night" ? Is.Zero : Is.GreaterThan(0f), time.name);
                Assert.That(time.Sky, Is.Not.Null, time.name);
            }
        }
    }
}
