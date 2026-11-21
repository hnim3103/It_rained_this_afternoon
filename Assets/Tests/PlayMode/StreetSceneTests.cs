using System.Collections;
using System.Linq;
using ItRained.Core;
using ItRained.Environment;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The street in the real Main scene: the four segments, end to end, never the same one twice in a row.</summary>
    public sealed class StreetSceneTests {
        private const float TimeScale = 10f;
        private const float Timeout = 15f;   // real seconds for any wait
        private static readonly string[] SceneSegments = { "SegmentA", "SegmentB", "SegmentC", "SegmentD" };   // a level whose story names no street

        private GameManager _game;
        private ScriptedRideInput _rider;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            _rider = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            _game.Input = _rider;
            yield return null;
            Time.timeScale = TimeScale;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
        }

        [TearDown]
        public void TearDown() => Time.timeScale = 1f;

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = PlayModeSetUp.Clock;
            while (!done()) {
                Assert.That(PlayModeSetUp.Clock - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        // The street the scene's starting level rides (its story's own segments, LevelStory.StreetSegments).
        private string[] LevelSegments() => _game.Level.Story.StreetSegments.Select(segment => segment.name).ToArray();

        private void AssertStreet() => AssertStreet(LevelSegments());

        private void AssertStreet(string[] segments) {
            var shown = _game.Street.Shown.OrderBy(segment => segment.position.z).ToList();
            Assert.That(shown, Has.Count.EqualTo(5), "five segments: one behind for the mirrors, four ahead");
            for (int i = 0; i < shown.Count; i++) {
                Assert.That(segments.Any(name => shown[i].name.StartsWith(name)), Is.True, $"{shown[i].name} is one of the new segments");
                Assert.That(shown[i].gameObject.activeInHierarchy, Is.True);
                if (i > 0) {
                    Assert.That(shown[i].position.z - shown[i - 1].position.z, Is.EqualTo(50f).Within(0.01f), "end to end");
                    Assert.That(Base(shown[i], segments), Is.Not.EqualTo(Base(shown[i - 1], segments)), $"two {Base(shown[i], segments)} in a row at z {shown[i].position.z}");
                }
            }
        }

        private static string Base(Transform segment, string[] segments) => segments.First(name => segment.name.StartsWith(name));

        [UnityTest]
        public IEnumerator AtTheStart_TheStreetIsFourDifferentNeighbours() {
            AssertStreet();
            yield break;
        }

        [UnityTest]
        public IEnumerator AfterRidingFar_TheStreetIsStillFourDifferentNeighbours() {
            _rider.Commands = new RideCommands { Throttle = true, Steer = 1f };   // out to the fast lane: 16 m/s, not the curb lane's 7
            yield return WaitUntil(() => _game.Bike.Motion.Distance > 220f, "220 m of riding (two segments recycled)");
            AssertStreet();
        }

        [UnityTest]
        public IEnumerator ANewLevelsStreet_ReplacesTheLastLevels() {   // LevelStory.StreetSegments
            Transform[] own = { new GameObject("ThemeX").transform, new GameObject("ThemeY").transform, new GameObject("ThemeZ").transform };
            _game.Street.Begin(new RoadTuning(), seed: 1, endZ: 1000f, own);
            Assert.That(_game.Street.Shown, Has.Count.EqualTo(5));
            Assert.That(_game.Street.Shown.All(segment => segment.name.StartsWith("Theme")), Is.True, "only the new level's segments");
            yield return null;   // the last level's copies are destroyed at the end of the frame
            int copies = StreetTreadmill.CopiesPerKind(own.Length, new RoadTuning().SegmentCount);   // three: five shown from three kinds
            int segments = _game.Street.transform.Cast<Transform>().Count(child => child.name != "Sheltering");   // the rain crowd lives under the street too
            Assert.That(segments, Is.EqualTo(own.Length * copies + 1), "the pooled copies of each, and the end segment");

            _game.Street.Begin(new RoadTuning(), seed: 1, endZ: 1000f);
            AssertStreet(SceneSegments);   // a level whose story names no street gets the scene's own
        }

        [UnityTest]
        public IEnumerator OnlyTheShownCopiesAreActive() {   // two copies per segment are pooled; the spare ones stay hidden
            _rider.Commands = new RideCommands { Throttle = true, Steer = 1f };
            yield return WaitUntil(() => _game.Bike.Motion.Distance > 220f, "220 m of riding");
            int active = _game.Street.GetComponentsInChildren<Transform>(includeInactive: false)
                .Count(child => child.parent == _game.Street.transform);
            Assert.That(active, Is.EqualTo(5));
        }
    }
}
