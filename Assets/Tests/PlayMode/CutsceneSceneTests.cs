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
        public IEnumerator RidingIn_TheShotIsLowAtTheCurb_WithTheBikeRidingAtIt() {   // designer, 2026-11-06: option C
            yield return null;
            Assert.That(_game.Arrival.Phase, Is.EqualTo(CutscenePhase.RideIn));
            Transform boss = _game.Stage.Cast[0];
            Vector3 from = boss.InverseTransformPoint(_game.Director.ShotFrom);
            Assert.That(from.x, Is.GreaterThan(3f), "up the road on his right");
            Assert.That(from.z, Is.GreaterThan(1.5f), "out at the curb");
            Assert.That(_game.Director.ShotFrom.y, Is.LessThan(1.2f), "low");
            Assert.That(Vector3.Distance(_game.Director.ShotSubject, _game.Bike.transform.position + Vector3.up * 1.1f), Is.LessThan(0.05f),
                "following the bike");
            Assert.That(_game.Cockpit.gameObject.activeInHierarchy, Is.False, "the first-person cockpit is hidden");
        }

        [UnityTest]
        public IEnumerator EveryShot_StaysOnOneSideOfTheLine_AndTheCameraNeverJumps() {   // the 180° rule; smooth moves
            Vector3 boss = _game.Stage.Cast[0].position;
            int side = 0;
            Vector3 last = Camera.position;
            while (_game.Flow.State == SessionState.Arriving) {
                // The line is the boss and Minh as they stand: it exists once Minh is off the bike at the curb.
                if (_game.Arrival.Phase == CutscenePhase.CloseUp || _game.Arrival.Phase == CutscenePhase.Lines) {
                    int now = ItRained.Cameras.ShotFraming.SideOfLine(boss, _game.Director.Minh.position, Camera.position);
                    side = side == 0 ? now : side;
                    Assert.That(now, Is.EqualTo(side), $"crossed the line in {_game.Arrival.Phase}");
                }
                Assert.That(Vector3.Distance(Camera.position, last), Is.LessThan(1.5f), $"jumped in {_game.Arrival.Phase}");
                last = Camera.position;
                yield return null;
            }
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
            var road = new RoadTuning();
            float ground = minh.position.x >= road.CurbX ? road.SidewalkHeight : 0f;
            Assert.That(minh.position.y, Is.EqualTo(ground).Within(0.01f), "feet on the ground under him: the curb's top or the road");
            Assert.That(Vector3.Distance(minh.position, bike), Is.InRange(0.5f, 1.5f), "beside the bike, not on it");
            Assert.That(minh.position.x, Is.GreaterThan(bike.x), "on the curb side");
            Vector3 toSet = _game.Stage.Set.position - minh.position;
            toSet.y = 0f;
            Assert.That(Vector3.Angle(minh.forward, toSet), Is.LessThan(20f), "facing the destination");
        }

        [UnityTest]
        public IEnumerator TheCloseUp_IsOnMinhsHelmet_AndTheCameraSettlesOnIt() {
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.CloseUp, "the close-up");
            yield return null;
            Vector3 head = _game.Director.Minh.position + Vector3.up * 1.5f;
            Assert.That(Vector3.Distance(_game.Director.ShotSubject, head), Is.LessThan(0.05f));
            Assert.That(Vector3.Distance(_game.Director.ShotFrom, head), Is.LessThan(3.5f), "close");
            Vector3 boss = _game.Stage.Cast[0].InverseTransformPoint(_game.Director.ShotFrom);
            Assert.That(new Vector2(boss.x, boss.z).magnitude, Is.LessThan(1.5f), "the reverse shot: over the boss's shoulder");
            Time.timeScale = 1f;
            yield return new WaitForSeconds(1f);
            if (_game.Arrival.Phase == CutscenePhase.CloseUp) {
                Assert.That(Vector3.Distance(Camera.position, _game.Director.ShotFrom), Is.LessThan(0.3f), "settled");
            }
        }

        [UnityTest]
        public IEnumerator DuringALine_TheTwoShotHoldsTheSpeakerAndMinh() {   // designer, 2026-11-06: option 3
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.Lines, "the boss's line");
            yield return null;
            int speaker = _story.Scene(ArrivalScene.Victory).Lines[_game.Arrival.Line].Speaker;
            Vector3 head = _game.Stage.Cast[speaker].position + Vector3.up * 1.5f;
            Time.timeScale = 1f;
            yield return new WaitForSeconds(0.8f);
            if (_game.Arrival.Phase == CutscenePhase.Lines) {
                UnityEngine.Camera lens = UnityEngine.Camera.main;
                foreach (Vector3 face in new[] { head, _game.Director.Minh.position + Vector3.up * 1.5f }) {
                    Vector3 seen = lens.WorldToViewportPoint(face);
                    Assert.That(seen.z, Is.GreaterThan(0f), "in front of the camera");
                    Assert.That(seen.x, Is.InRange(0.08f, 0.92f), "both in the frame: the two-shot");
                    Assert.That(seen.y, Is.InRange(0.08f, 0.92f));
                }
            }
        }

        [UnityTest]
        public IEnumerator Losing_LeavesTheDoorEmpty_MinhWalksIn_TheBossIsInside() {   // designer, 2026-11-06: no boss at the door on a failure
            var late = ScriptableObject.CreateInstance<LevelConfig>();
            late.Configure(1, "Late", "Late", 400f, 1f, 100f, 100f, 0f, _game.Level.Weather, new TrafficSettings());
            var serialized = new UnityEditor.SerializedObject(late);
            serialized.FindProperty("_story").objectReferenceValue = _story;
            serialized.ApplyModifiedPropertiesWithoutUndo();
            _game.StartLevel(late);
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Arriving, "the clock running out");
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.RideIn, "the fade");
            yield return null;
            Assert.That(_game.Stage.Cast[0].gameObject.activeInHierarchy, Is.False, "nobody waits at the door");
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.CloseUp && _game.Arrival.PhaseProgress > 0.97f, "the walk in");
            Vector3 door = _game.Stage.Set.position;
            Vector2 left = new Vector2(_game.Director.Minh.position.x - door.x, _game.Director.Minh.position.z - door.z);
            Assert.That(left.magnitude, Is.LessThan(1f), "Minh walked to the office door");
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.Lines, "the boss's line");
            yield return null;
            Assert.That(UnityEngine.Camera.main.transform.position.y, Is.LessThan(-100f), "the line is said in the office");
            Assert.That(_game.Director.Minh.gameObject.activeInHierarchy, Is.False, "gone inside");
            Object.Destroy(late);
        }

        [UnityTest]
        public IEnumerator TheLines_ShowInTheDialogueBox_UnderTheSpeakersName() {   // cutscene plan, task E
            Assert.That(_game.Dialogue.IsOpen, Is.False, "closed while the bike rides in");
            yield return WaitUntil(() => _game.Arrival.Phase == CutscenePhase.Lines, "the boss's line");
            yield return null;
            Assert.That(_game.Dialogue.IsOpen, Is.True);
            Assert.That(_game.Dialogue.Speaker, Is.EqualTo("Sếp Hùng"));
            Assert.That(_game.Dialogue.Line, Is.EqualTo(_story.Scene(ArrivalScene.Victory).Lines[0].Text));
            Assert.That(_game.Hud.ShowsRideInfo, Is.False, "the clock and distance hide for the scene");
            Assert.That(_game.StatusBars.gameObject.activeSelf, Is.False, "and so do the meters");
            yield return WaitUntil(() => _game.Flow.State == SessionState.Result, "the result");
            Assert.That(_game.Dialogue.IsOpen, Is.False, "closed for the result");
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
