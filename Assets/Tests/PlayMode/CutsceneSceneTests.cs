using System.Collections;
using ItRained.Core;
using ItRained.Player;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>
    /// The shots of an arrival scene (Docs/story_plan.md §7) in the real Main scene, on a 40 m test level carrying level 1's
    /// story: from inside the office looking out, Minh getting off the bike, his close-up, then the boss framed as he speaks.
    /// </summary>
    public sealed class CutsceneSceneTests {
        private const float TimeScale = 4f;
        private const float Timeout = 25f;   // real seconds for any wait
        private const float LevelDistance = 40f;

        private GameManager _game;
        private ScriptedRideInput _rider;
        private LevelConfig _level;
        private LevelStory _story;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindAnyObjectByType<GameManager>();
            _rider = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            _game.Input = _rider;
            yield return null;
            _story = UnityEditor.AssetDatabase.LoadAssetAtPath<LevelConfig>("Assets/Data/Levels/Level01.asset").Story;
            _level = ScriptableObject.CreateInstance<LevelConfig>();
            _level.Configure(1, "Test", "Test", LevelDistance, 100f, 100f, 100f, 0f, _game.Level.Weather, new TrafficSettings());
            var serialized = new UnityEditor.SerializedObject(_level);
            serialized.FindProperty("_story").objectReferenceValue = _story;
            serialized.ApplyModifiedPropertiesWithoutUndo();
            _game.StartLevel(_level);
            Time.timeScale = TimeScale;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
            _rider.Commands = new RideCommands { Throttle = true };
            yield return WaitUntil(() => _game.Flow.State == SessionState.Arriving, "arriving");
        }

        [TearDown]
        public void TearDown() {
            Time.timeScale = 1f;
            Object.Destroy(_level);
        }

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = Time.realtimeSinceStartup;
            while (!done()) {
                Assert.That(Time.realtimeSinceStartup - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        private static Transform Camera => UnityEngine.Camera.main.transform;

        [UnityTest]
        public IEnumerator RidingIn_TheCameraHoldsPastTheBoss_OnTheCurbWhereTheBikeStops() {   // designer, 2026-11-06
            yield return null;
            Assert.That(_game.Arrival.Phase, Is.EqualTo(CutscenePhase.RideIn));
            Transform boss = _game.Stage.Cast[0];
            Vector3 front = boss.position + boss.forward * 2.5f + Vector3.up;
            Assert.That(Vector3.Angle(Camera.forward, front - Camera.position), Is.LessThan(5f), "on the curb in front of him");
            Vector3 parked = new Vector3(0f, 1f, LevelDistance + new SessionTuning().ParkDistance);
            Assert.That(Mathf.Abs(front.z - parked.z), Is.LessThan(3f), "which is where the bike will stop");
            Vector3 toBoss = boss.position + Vector3.up * 1.4f - Camera.position;
            Assert.That(toBoss.magnitude, Is.LessThan(2.5f), "right behind the boss");
            Assert.That(Vector3.Dot(boss.forward, toBoss), Is.GreaterThan(0f), "on his back side");
            Assert.That(_game.Cockpit.gameObject.activeInHierarchy, Is.False, "the first-person cockpit is hidden");
        }

        [UnityTest]
        public IEnumerator TheBikeComingIn_CarriesMinh_AndNoTrafficRider() {
            yield return null;
            Assert.That(_game.Director.Minh, Is.Not.Null, "Minh rides the stand-in bike");
            Assert.That(Vector3.Distance(_game.Director.Minh.position, _game.Bike.transform.position), Is.LessThan(1f), "on the bike");
            foreach (MeshFilter part in _game.Director.StandIn.GetComponentsInChildren<MeshFilter>()) {
                Assert.That(part.sharedMesh.name, Does.Not.StartWith("TrafficRider"), "the traffic bike's own rider is hidden");
            }
        }

        [UnityTest]
        public IEnumerator AfterTheDismount_MinhStandsBesideTheBike_FacingTheDoor() {
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.CloseUp, "the close-up");
            Transform minh = _game.Director.Minh;
            Vector3 bike = _game.Bike.transform.position;
            Assert.That(minh.position.y, Is.EqualTo(0f).Within(0.05f), "feet on the ground");
            Assert.That(Vector3.Distance(minh.position, bike), Is.InRange(0.5f, 1.5f), "beside the bike, not on it");
            Assert.That(minh.position.x, Is.GreaterThan(bike.x), "on the curb side");
            Vector3 toSet = _game.Stage.Set.position - minh.position;
            toSet.y = 0f;
            Assert.That(Vector3.Angle(minh.forward, toSet), Is.LessThan(20f), "facing the destination");
        }

        [UnityTest]
        public IEnumerator TheCloseUp_LooksAtMinhsHelmet() {
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.CloseUp, "the close-up");
            yield return null;
            Vector3 head = _game.Director.Minh.position + Vector3.up * 1.5f;
            Assert.That(Vector3.Distance(Camera.position, head), Is.LessThan(2.5f), "close");
            Assert.That(Vector3.Angle(Camera.forward, head - Camera.position), Is.LessThan(10f), "on his head");
        }

        [UnityTest]
        public IEnumerator DuringALine_TheCameraFramesTheSpeaker() {
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.Lines, "the boss's line");
            yield return null;
            int speaker = _story.Scene(ArrivalScene.Victory).Lines[_game.Arrival.Line].Speaker;
            Vector3 head = _game.Stage.Cast[speaker].position + Vector3.up * 1.5f;
            Assert.That(Vector3.Angle(Camera.forward, head - Camera.position), Is.LessThan(15f), "the boss is in the middle");
        }

        [UnityTest]
        public IEnumerator Restarting_TakesMinhAway_AndPutsTheRiderBackOnTheBike() {
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.CloseUp, "the close-up");
            _game.Restart();
            yield return null;
            Assert.That(_game.Director.Minh, Is.Null);
            Assert.That(_game.Cockpit.gameObject.activeInHierarchy, Is.True, "first person again");
        }
    }
}
