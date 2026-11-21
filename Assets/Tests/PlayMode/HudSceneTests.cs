using System.Collections;
using ItRained.Core;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>
    /// The HUD and the level's screens in the real Main scene (GDD §7; phase 2 plan, task 5): the time, the two meters as
    /// bars with a percentage (designer, 2026-11-06: no speed, the cockpit dial shows it), pause and results.
    /// </summary>
    public sealed class HudSceneTests {
        private const float TimeScale = 20f;
        private const float Timeout = 20f;   // real seconds for any wait

        private GameManager _game;

        [UnitySetUp]
        public IEnumerator SetUp() {
            GameManager.StoreOverride = new MemoryStore();   // a win here must not open levels for the player
            yield return SceneManager.LoadSceneAsync("Main");
            _game = Object.FindAnyObjectByType<GameManager>();
            _game.Input = new GameObject("ScriptedRider").AddComponent<ScriptedRideInput>();
            yield return null;
        }

        [TearDown]
        public void TearDown() {
            GameManager.StoreOverride = new MemoryStore();
            Time.timeScale = 1f;
        }

        private static IEnumerator WaitUntil(System.Func<bool> done, string what) {
            float start = PlayModeSetUp.Clock;
            while (!done()) {
                Assert.That(PlayModeSetUp.Clock - start, Is.LessThan(Timeout), $"timed out waiting for {what}");
                yield return null;
            }
        }

        private IEnumerator Play() {
            Assert.That(_game.Hud.IsIntroOpen, Is.True, "the level opens on its intro card");
            Time.timeScale = TimeScale;
            _game.Flow.Start();
            yield return WaitUntil(() => _game.Flow.State == SessionState.Playing, "the countdown");
            Time.timeScale = 1f;
            yield return null;
        }

        private IEnumerator ToTheResult() {
            Time.timeScale = TimeScale;
            yield return WaitUntil(() => {
                _game.SkipArrival();
                return _game.Flow.State == SessionState.Result;
            }, "the result");
            yield return null;
        }

        [UnityTest]
        public IEnumerator TheIntro_PlaysMinhsMonologue_ThenTheGoals_ThenEnterStarts() {   // story_plan.md §2b
            var monologue = _game.Level.Monologue;
            Assert.That(monologue.Count, Is.GreaterThan(0), "run It Rained/Story/Apply Story v2");
            Assert.That(_game.Hud.IsIntroOpen, Is.True);
            Assert.That(_game.Hud.GoalsText, Is.Empty, "the goals wait for the monologue");
            Assert.That(_game.Hud.StartText, Is.Empty);
            for (int i = 0; i < monologue.Count; i++) {
                Assert.That(_game.Dialogue.IsOpen, Is.True);
                Assert.That(_game.Dialogue.Speaker, Is.EqualTo("Minh"));
                Assert.That(_game.Dialogue.Line, Is.EqualTo(monologue[i]));
                Assert.That(_game.Dialogue.IsTyping, Is.True);

                _game.AdvanceIntro();   // what Enter does (GameManager.HandleSessionKeys)
                yield return null;
                Assert.That(_game.Dialogue.Line, Is.EqualTo(monologue[i]), "the first Enter only finishes the typing");
                Assert.That(_game.Dialogue.Typed, Is.EqualTo(monologue[i].Length));

                _game.AdvanceIntro();
                yield return null;
                Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Intro), "no Enter of the monologue starts the ride");
            }
            Assert.That(_game.Dialogue.IsOpen, Is.False, "the monologue is over");
            Assert.That(_game.Hud.GoalsText, Is.Not.Empty);
            Assert.That(_game.Hud.StartText, Is.EqualTo(Resources.FindObjectsOfTypeAll<GameTextTable>()[0].StartHint));

            _game.AdvanceIntro();
            yield return null;
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Countdown));
            Assert.That(_game.Hud.IsIntroOpen, Is.False);
        }

        [UnityTest]
        public IEnumerator ARestart_SkipsTheMonologue() {
            yield return WaitUntil(() => {
                _game.AdvanceIntro();   // Enter through the monologue and the goals
                return _game.Flow.State == SessionState.Countdown;
            }, "the countdown");
            _game.Restart();   // what R does
            yield return null;
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Countdown), "straight to the 3-2-1, not the intro card");
            Assert.That(_game.Hud.IsIntroOpen, Is.False);
            Assert.That(_game.Dialogue.IsOpen, Is.False);
        }

        [UnityTest]
        public IEnumerator TheTime_ShowsMinutesAndSeconds_AndTurnsRedUnderTheWarning() {
            yield return Play();
            Assert.That(_game.Hud.ShowsRideInfo, Is.True);
            int left = Mathf.CeilToInt(_game.Run.TimeLeft);
            Assert.That(_game.Hud.TimeText, Is.EqualTo($"{left / 60}:{left % 60:00}"));
            Assert.That(_game.Hud.TimeColor, Is.Not.EqualTo(ItRained.UI.HudFormat.Warning));

            _game.Run.Tick(_game.Level.TimeLimit - 10f, 0f, _game.Status.Meter);   // the clock jumps to 10 s left
            yield return null;
            Assert.That(_game.Hud.TimeText, Does.StartWith("0:"));
            Assert.That(_game.Hud.TimeColor, Is.EqualTo(ItRained.UI.HudFormat.Warning));
        }

        [UnityTest]
        public IEnumerator BothBars_ShowTheirShareAsAPercent() {
            yield return Play();
            Assert.That(_game.StatusBars.WetText, Is.EqualTo($"{Mathf.RoundToInt(_game.Status.Meter.WetShare * 100f)}%"));
            Assert.That(_game.StatusBars.EmbarrassmentText, Is.EqualTo($"{Mathf.RoundToInt(_game.Status.Meter.EmbarrassmentShare * 100f)}%"));
            Assert.That(_game.StatusBars.WetFill, Is.EqualTo(_game.Status.Meter.WetShare).Within(0.01f));
        }

        [UnityTest]
        public IEnumerator Pause_OpensItsScreen_AndResumeRidesOn() {
            yield return Play();
            _game.Flow.TogglePause();   // what Esc does (GameManager.HandleSessionKeys)
            yield return null;
            Assert.That(_game.Hud.IsPauseOpen, Is.True);
            Assert.That(EventSystem.current.currentSelectedGameObject, Is.EqualTo(_game.Hud.ResumeButton.gameObject),
                "the keyboard starts on Tiếp tục");

            _game.Hud.ResumeButton.onClick.Invoke();
            yield return null;
            Assert.That(_game.Flow.State, Is.EqualTo(SessionState.Playing));
            Assert.That(_game.Hud.IsPauseOpen, Is.False);
        }

        [UnityTest]
        public IEnumerator AWin_ShowsTheResultWithNext() {
            yield return Play();
            _game.Bike.Motion.PlaceAt(_game.Level.Distance + 1f, 5f);   // across the line, dry and early
            yield return ToTheResult();
            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Won));
            Assert.That(_game.Hud.IsResultOpen, Is.True);
            Assert.That(_game.Hud.ShowsNext, Is.True, "level 1 has a next level");
            Assert.That(_game.Hud.ShowsRideInfo, Is.False);
        }

        [UnityTest]
        public IEnumerator ALoss_ShowsTheResultWithoutNext() {
            yield return Play();
            _game.Run.Tick(_game.Level.TimeLimit, 0f, _game.Status.Meter);   // the clock runs out
            yield return ToTheResult();
            Assert.That(_game.Run.Outcome, Is.EqualTo(RunOutcome.Late));
            Assert.That(_game.Hud.IsResultOpen, Is.True);
            Assert.That(_game.Hud.OutcomeText, Is.EqualTo(Resources.FindObjectsOfTypeAll<GameTextTable>()[0].Late));
            Assert.That(_game.Hud.ShowsNext, Is.False);
        }

        // At the Game view's size: the HUD may sit over the road, never over the two mirrors or the speedometer.
        [UnityTest]
        public IEnumerator TheHud_CoversNeitherMirrorNorTheSpeedometer() {
            yield return Play();
            UnityEngine.Camera eye = UnityEngine.Camera.main;
            var hud = new System.Collections.Generic.List<RectTransform> {
                (RectTransform)_game.StatusBars.transform,
                (RectTransform)_game.StatusBars.transform.Find("Embarrassment/CoatIcon"),
                (RectTransform)_game.HintBar.transform,
            };
            foreach (Transform element in _game.Hud.transform.Find("Ride")) {
                hud.Add((RectTransform)element);
            }
            Canvas.ForceUpdateCanvases();
            foreach (Renderer part in _game.Cockpit.GetComponentsInChildren<Renderer>()) {
                if (part.name != "MirrorGlassL" && part.name != "MirrorGlassR" && part.name != "SpeedoFace") {
                    continue;
                }
                Rect seen = OnScreen(eye, part.bounds);
                foreach (RectTransform element in hud) {
                    Assert.That(OnScreen(element).Overlaps(seen), Is.False, $"{element.name} covers {part.name} at {Screen.width}×{Screen.height}");
                }
            }
        }

        private static Rect OnScreen(UnityEngine.Camera eye, Bounds bounds) {
            Vector2 min = Vector2.positiveInfinity, max = Vector2.negativeInfinity;
            for (int i = 0; i < 8; i++) {
                Vector3 corner = bounds.center + Vector3.Scale(bounds.extents, new Vector3(i & 1, (i >> 1) & 1, (i >> 2) & 1) * 2f - Vector3.one);
                Vector2 point = eye.WorldToScreenPoint(corner);
                min = Vector2.Min(min, point);
                max = Vector2.Max(max, point);
            }
            return Rect.MinMaxRect(min.x, min.y, max.x, max.y);
        }

        private static Rect OnScreen(RectTransform element) {   // an overlay canvas's world space is screen pixels
            var corners = new Vector3[4];
            element.GetWorldCorners(corners);
            return Rect.MinMaxRect(corners[0].x, corners[0].y, corners[2].x, corners[2].y);
        }
    }
}
