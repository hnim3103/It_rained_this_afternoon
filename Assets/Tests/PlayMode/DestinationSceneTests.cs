using System.Collections;
using System.Linq;
using ItRained.Core;
using ItRained.Traffic;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>
    /// The level's end in the real Main scene, on a 40 m test level carrying level 7's story (the family house at
    /// night): the set and its people stand at the curb past the line, in the end segment's gap, under the level's light.
    /// </summary>
    public sealed class DestinationSceneTests {
        private const float LevelDistance = 40f;
        private const float FacadeX = 8f;            // RoadTuning default: the back of the sidewalk
        private const float SidewalkHeight = 0.15f;  // RoadTuning default: the top of the curb and the sidewalk
        private const float Tolerance = 0.01f;

        private GameManager _game;
        private LevelConfig _level;
        private LevelStory _story;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindAnyObjectByType<GameManager>();
            yield return null;
            var level7 = UnityEditor.AssetDatabase.LoadAssetAtPath<LevelConfig>("Assets/Data/Levels/Level07.asset");
            _story = level7.Story;
            _level = TestLevel(_story);
            _game.StartLevel(_level);
            yield return null;
        }

        [TearDown]
        public void TearDown() => Object.Destroy(_level);

        private LevelConfig TestLevel(LevelStory story) {
            var level = ScriptableObject.CreateInstance<LevelConfig>();
            level.Configure(7, "Test", "Test", LevelDistance, 100f, 100f, 100f, 0f, _game.Level.Weather, new TrafficSettings());
            var serialized = new UnityEditor.SerializedObject(level);
            serialized.FindProperty("_story").objectReferenceValue = story;
            serialized.ApplyModifiedPropertiesWithoutUndo();
            return level;
        }

        private static float Spot => LevelDistance + new SessionTuning().ParkDistance;

        [UnityTest]
        public IEnumerator TheSet_StandsAtTheCurbPastTheLine_FacingTheRoad() {
            Transform set = _game.Stage.Set;
            Assert.That(set, Is.Not.Null);
            Assert.That(set.name, Does.StartWith(_story.Destination.name));
            Assert.That(Vector3.Distance(set.position, new Vector3(FacadeX, SidewalkHeight, Spot)), Is.LessThan(Tolerance),
                "on the sidewalk, whose top is 0.15 m above the road");
            Assert.That(Vector3.Distance(set.forward, Vector3.left), Is.LessThan(Tolerance), "its front faces the road (-X)");
            yield break;
        }

        [UnityTest]
        public IEnumerator TheCast_StandsAtTheirSpotsInTheSet() {
            Transform set = _game.Stage.Set;
            Assert.That(_game.Stage.Cast.Count, Is.EqualTo(_story.Cast.Count));
            for (int i = 0; i < _story.Cast.Count; i++) {
                StoryActor actor = _story.Cast[i];
                Transform person = _game.Stage.Cast[i];
                Assert.That(person.name, Does.StartWith(actor.Prefab.name));
                Assert.That(Vector3.Distance(person.position, set.TransformPoint(actor.Position)), Is.LessThan(Tolerance), actor.Prefab.name);
                Assert.That(Quaternion.Angle(person.rotation, set.rotation * Quaternion.Euler(0f, actor.Yaw, 0f)), Is.LessThan(0.1f), actor.Prefab.name);
            }
            yield break;
        }

        [UnityTest]
        public IEnumerator TheSign_HangsWhereItsSetHasIt_AndSaysTheStorysText() {
            TMPro.TMP_Text sign = _game.Stage.Set.GetComponentInChildren<TMPro.TMP_Text>();
            Assert.That(sign, Is.Not.Null);
            Assert.That(sign.text, Is.EqualTo(_story.SignText));
            Assert.That(sign.transform.position.y, Is.GreaterThan(1f), "up on the set, not lying on the ground");
            yield break;
        }

        [UnityTest]
        public IEnumerator Restarting_LeavesOneSet() {
            _game.Restart();
            _game.Restart();
            yield return null;   // Destroy lands at the end of the frame
            Assert.That(_game.Stage.transform.childCount, Is.EqualTo(1));
        }

        [UnityTest]
        public IEnumerator ALevelWithoutAStory_PlacesNothing() {
            LevelConfig plain = TestLevel(null);
            _game.StartLevel(plain);
            yield return null;
            Assert.That(_game.Stage.Set, Is.Null);
            Assert.That(_game.Stage.transform.childCount, Is.Zero);
            Object.Destroy(plain);
        }

        [UnityTest]
        public IEnumerator TheEndSegment_LiesUnderTheSpot() {   // the segment holding the spot is the one with the gap
            float start = Mathf.Floor(Spot / 50f) * 50f;
            Transform under = _game.Street.Shown.Single(segment => Mathf.Abs(segment.position.z - start) < Tolerance);
            Assert.That(under.name, Does.StartWith("SegmentEnd"));
            Assert.That(_game.Street.Shown.Count(segment => segment.name.StartsWith("SegmentEnd")), Is.EqualTo(1));
            yield break;
        }

        [UnityTest]
        public IEnumerator AtNight_TheLampsTheHeadlightAndTheWindowsComeOn() {
            Assume.That(_story.TimeOfDay.LampsOn, Is.True, "level 7 is night");
            Assert.That(_game.Night.IsOn, Is.True);
            AssertEvening(on: true);
            yield break;
        }

        [UnityTest]
        public IEnumerator AMorningLevel_TurnsTheEveningOffAgain() {
            var level1 = UnityEditor.AssetDatabase.LoadAssetAtPath<LevelConfig>("Assets/Data/Levels/Level01.asset");
            LevelConfig morning = TestLevel(level1.Story);
            _game.StartLevel(morning);
            yield return null;
            Assert.That(_game.Night.IsOn, Is.False);
            AssertEvening(on: false);
            Object.Destroy(morning);
        }

        private void AssertEvening(bool on) {
            Light[] lamps = _game.Street.GetComponentsInChildren<Light>(true);
            Assert.That(lamps, Is.Not.Empty, "the segments carry their lamp lights");
            Assert.That(lamps.Select(lamp => lamp.enabled), Is.All.EqualTo(on), "street lamps");
            string palette = on ? "PaletteNight" : "Palette";
            foreach (Transform shown in _game.Street.Shown) {
                // null: a material from an Asset Store pack, absent in CI (Assets/ThirdParty is not in Git)
                Assert.That(shown.GetComponentsInChildren<Renderer>().SelectMany(r => r.sharedMaterials).Where(m => m != null).Select(m => m.name),
                    Has.Member(palette).And.No.Member(on ? "Palette" : "PaletteNight"), shown.name);
            }
            Assert.That(_game.Stage.Set.GetComponent<Renderer>().sharedMaterial.name, Is.EqualTo(palette), "the destination set");
        }

        [UnityTest]
        public IEnumerator TheLevelsLight_ReplacesTheScenes() {   // clear weather at the start: no storm darkening yet
            TimeOfDay time = _story.TimeOfDay;
            Light sun = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Single(light => light.type == LightType.Directional);
            Assert.That(Quaternion.Angle(sun.transform.rotation, time.SunRotation), Is.LessThan(0.1f));
            Assert.That(sun.intensity, Is.EqualTo(time.SunIntensity).Within(Tolerance));
            Assert.That(sun.color, Is.EqualTo(time.SunColor));
            Assert.That(RenderSettings.ambientSkyColor, Is.EqualTo(time.AmbientSky));
            Assert.That(RenderSettings.ambientGroundColor, Is.EqualTo(time.AmbientGround));
            Assert.That(RenderSettings.skybox.name, Does.StartWith(time.Sky.name), "a copy of the level's sky");
            yield break;
        }
    }
}
