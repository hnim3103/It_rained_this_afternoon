using System.Collections;
using System.Collections.Generic;
using ItRained.Audio;
using ItRained.Core;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The real Main scene: the loops play for the whole session (ride, pause, restart), and every event is heard.</summary>
    public sealed class AudioSceneTests {
        private const float Timeout = 15f;   // real seconds for any wait

        private GameManager _game;
        private AudioDirector _audio;
        private ScriptedRideInput _rider;

        [UnitySetUp]
        public IEnumerator SetUp() {
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindFirstObjectByType<GameManager>();
            _audio = _game.AudioDirector;
            Assert.That(_audio, Is.Not.Null, "Main has an AudioDirector (It Rained > Audio > Wire Audio)");
            _rider = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            _game.Input = _rider;
            yield return null;   // GameManager.Start, and the first frame of the mix
        }

        private IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = PlayModeSetUp.Clock;
            while (!done()) {
                Assert.That(PlayModeSetUp.Clock - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        private IEnumerator Ride(float seconds) {
            float start = PlayModeSetUp.Clock;
            yield return WaitUntil(() => PlayModeSetUp.Clock - start >= seconds, "the ride");
        }

        private void AssertLoopsArePlaying(string when) {
            IReadOnlyList<AudioSource> loops = _audio.Loops;
            Assert.That(loops.Count, Is.GreaterThanOrEqualTo(5), "rain, the engine idling and revving, traffic bed and raincoat rustle");
            foreach (AudioSource loop in loops) {
                Assert.That(loop.loop, Is.True, $"{loop.clip.name} loops");
                Assert.That(loop.isPlaying, Is.True, $"{loop.clip.name} is playing {when}");
            }
        }

        [UnityTest]
        public IEnumerator TheLoopsPlay_ThroughARide_APause_AndARestart() {
            AssertLoopsArePlaying("on the intro");
            yield return Ride(0.5f);   // the fade-in
            Assert.That(_audio.EngineIdle.volume, Is.GreaterThan(0f), "a standing bike idles");
            Assert.That(_audio.Engine.volume, Is.EqualTo(0f), "and does not rev");

            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
            _rider.Commands = new RideCommands { Throttle = true };
            yield return Ride(2f);
            AssertLoopsArePlaying("after two seconds of riding");
            Assert.That(_audio.Engine.volume, Is.GreaterThan(0f), "the engine is heard");
            float ridingPitch = _audio.Engine.pitch;

            _game.Flow.TogglePause();
            yield return Ride(0.5f);
            AssertLoopsArePlaying("while paused");
            _game.Flow.TogglePause();

            _game.Restart();
            _rider.Commands = new RideCommands();
            yield return null;
            AssertLoopsArePlaying("right after a restart");
            Assert.That(_audio.Engine.pitch, Is.LessThan(ridingPitch), "the engine is back to idle");

            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown after the restart");
            _rider.Commands = new RideCommands { Throttle = true };
            yield return Ride(2f);
            AssertLoopsArePlaying("on the second attempt");
            Assert.That(_audio.Engine.volume, Is.GreaterThan(0f), "the engine is heard again");
        }

        [UnityTest]
        public IEnumerator TheLoopsPlayAgain_AfterTheSceneIsLoadedAgain() {   // back to the menu and in again
            yield return SceneManager.LoadSceneAsync("Main");
            _audio = Object.FindFirstObjectByType<GameManager>().AudioDirector;
            yield return null;
            yield return null;
            AssertLoopsArePlaying("in the reloaded scene");
        }

        [UnityTest]
        public IEnumerator TheChosenBikesEngineIsHeard() {
            Assert.That(_audio.EngineIdle.clip.name, Is.EqualTo("EngineIdleLoop"), "the Dream, with nothing chosen");
            var store = new MemoryStore();
            store.SetString("bike", "Vision");
            GameManager.StoreOverride = store;
            try {
                yield return SceneManager.LoadSceneAsync("Main");
            } finally {
                GameManager.StoreOverride = new MemoryStore();
            }
            _audio = Object.FindFirstObjectByType<GameManager>().AudioDirector;
            yield return null;
            yield return null;
            Assert.That(_audio.EngineIdle.clip.name, Is.EqualTo("VisionEngineIdleLoop"));
            Assert.That(_audio.Engine.clip.name, Is.EqualTo("VisionEngineLoop"));
            AssertLoopsArePlaying("on the Vision");
        }

        [UnityTest]
        public IEnumerator EveryCrashAndHonkIsPlayed_AlsoAfterARestart() {
            var played = new List<Cue>();
            _audio.Live.Played += played.Add;
            _audio.Crash();
            _audio.Crash();
            _audio.Horn(ItRained.Traffic.VehicleKind.Car);
            Assert.That(played, Is.EqualTo(new[] { Cue.Crash, Cue.Crash, Cue.HornLow }));

            _game.Restart();
            yield return null;
            played.Clear();
            _audio.Live.Played += played.Add;   // a new attempt has a new mix
            _audio.Crash();
            _audio.Horn(ItRained.Traffic.VehicleKind.Motorbike);
            Assert.That(played, Is.EqualTo(new[] { Cue.Crash, Cue.HornHigh }));
        }
    }
}
