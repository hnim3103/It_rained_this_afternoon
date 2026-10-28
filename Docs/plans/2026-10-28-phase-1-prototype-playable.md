# Phase 1 — Playable Prototype Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A greybox level anyone can play from the keyboard — ride, read the sky, pull over, change the raincoat, dodge traffic, win or lose, restart with one key — and a Gate 1 playtest that decides whether the game is fun.

**Architecture:** The rule classes of [`2026-10-28-prototype-core-rules.md`](2026-10-28-prototype-core-rules.md) go into one scene, `Main.unity`. Only `GameManager` has an `Update`: each frame it reads the input once and ticks every system in the same order as `BalanceSim`, so the scene behaves exactly like the simulator. New logic that the scene needs (lane geometry, camera feel, street recycling, traffic spawning and collisions, session flow) is again plain C# with EditMode tests; MonoBehaviours stay thin. Traffic collides in lane space, not through PhysX (development plan §2.3).

**Tech Stack:** Unity 6000.4.7f1, URP, Input System 1.19 (project-wide actions), uGUI + TextMeshPro, Unity Test Framework (EditMode and PlayMode), Unity CLI + `com.unity.pipeline` for scene edits.

**Spec:** [`Docs/GDD.md`](../GDD.md) §3–§5 and §7; [`Docs/development_plan.md`](../development_plan.md) §2–§4 and Phase 1 (tasks 1.2–1.8).

## Global Constraints

- Starts after the core rules plan (all eight tasks merged) and Phase 0 (font, Web build).
- Everything in the core rules plan's Global Constraints still holds (C# 9, conventions, units, lanes 0 = curb … 2 = outer, `Tick(0)` changes nothing, one PR per task).
- Scenes and prefabs are built through the connected Editor (`unity status`, then `unity command` — `create_gameobject`, `add_component`, `set_transform`, `save_scene`, or `eval`), never by hand-editing YAML (`unity_conventions.md` §4). Each scene task ends with `save_all` and a `git diff --stat` showing the `.unity`/`.prefab` files.
- World layout: the player rides along +Z from z = 0; lane centres sit at x = 3 × (1 − lane), so lane 0 (curb) is at x = +3, lane 1 at 0, lane 2 at −3; the curb edge is at x = +4.6; eye height 1.3 m.
- Frame order (identical to `BalanceSim`): read input → raincoat → bike lock → bike → weather → traffic → crash check → status → run → views (camera, HUD, visuals). Systems expose `Begin(…)` and `Tick(float dt, …)`; none has its own `Update`.
- Placeholder art only: Unity primitives with flat URP Lit materials. No audio beyond one thunder placeholder.
- Player-facing text comes from the `GameTextTable` asset (task 5) and renders with the Phase 0 Vietnamese font.
- No tunable value is a C# constant (development plan §3.1): each task below creates or extends its settings asset — `GameTuning` (road, session), `CameraTuning`, `WeatherLook`, `TrafficTuning`, `VehicleType`, `GameTextTable` — through `LevelSeeder.CreateMissingAssets` (new assets get the defaults, existing ones are never overwritten), and tests build the settings with `ScriptableObject.CreateInstance` or `new` and their defaults.
- PlayMode tests live in `Assets/Tests/PlayMode/` (assembly `ItRained.Tests.PlayMode`, created in task 1).

## Review Focus

1. **Steering is held, not pressed:** the bike drifts sideways only while A or D is down and stops drifting the frame the key is released; A and D together go straight. Tests: `RideInputTests.ReleasingA_StopsSteering`, `AAndDTogether_GoStraight` (task 1).
2. **Restart in the middle of a crash, a raincoat change or a warning** must leave no state behind: speed 0, lane 0, coat off, timers reset, traffic cleared, darkness 0. Test: `GameSessionTests.Restart_ClearsEveryTimerAndThePool` (task 5).
3. **Vehicles spawned on top of the player** — a spawn must never overlap the player or another vehicle in its lane. Test: `SpawnPlannerTests.NeverSpawnsInsideTheSafetyGap` (task 6).
4. **Steering into a vehicle beside the player** must crash exactly once (immunity covers the overlap that follows). Test: `TrafficCollisionTests.SteeringIntoAVehicle_CrashesOnce` (task 6).
5. **Pause on the frame a limit is reached** must not let the outcome slip: pausing freezes everything with `Tick(0)`; resuming continues. Test: `SessionFlowTests.PauseFreezesTheRun` (task 5).

---

## File Structure

| File | Responsibility |
|---|---|
| `Assets/InputSystem_Actions.inputactions` | Project-wide actions: maps `Ride`, `Session` (the template's `UI` map stays for the EventSystem) |
| `Runtime/Player/RideCommands.cs` | One frame of rider intent: throttle, brake, steer, hold raincoat |
| `Runtime/Player/RideInputSource.cs` | Abstract MonoBehaviour: `RideCommands Read()`; keyboard and scripted implementations |
| `Runtime/Player/KeyboardRideInput.cs` | Reads the `Ride` map |
| `Runtime/Player/BikeController.cs` | Owns `BikeMotion`, places the bike transform from lane position and distance |
| `Runtime/Player/PlayerStatus.cs`, `RaincoatController.cs` | Own `StatusMeter`, `RaincoatChange`; raise events |
| `Runtime/Core/LaneLayout.cs` | Lane ↔ world X |
| `Runtime/Core/GameTextTable.cs`, `Data/Text/GameText.asset` | Every player-facing line, GDD copy verbatim |
| `Runtime/Cameras/CameraTuning.cs`, `Runtime/Weather/WeatherLook.cs`, `Runtime/Traffic/TrafficTuning.cs`, `Runtime/Traffic/VehicleType.cs` and their assets in `Data/` | Settings designers tune without code (development plan §3.1) |
| `Runtime/Core/SessionFlow.cs`, `SessionState.cs` | Intro → countdown → playing ⇄ paused → result |
| `Runtime/Core/GameManager.cs` | Composition root: the only `Update`, frame order, restart |
| `Runtime/Cameras/CameraFeel.cs`, `FirstPersonCamera.cs` | FOV and tilt rules; applies them to the camera |
| `Runtime/Cameras/RearViewMirrors.cs` | One rear camera → one RenderTexture → two side mirrors on the handlebar |
| `Runtime/Weather/WeatherSystem.cs`, `WeatherLook.cs`, `WeatherGreybox.cs` | Owns `WeatherMachine`; darkness and level → light, fog, rain rate; applies them |
| `Runtime/Environment/SegmentRecycler.cs`, `StreetTreadmill.cs` | Which segment sits where; moves the segment objects |
| `Runtime/Traffic/TrafficSettings.cs` | Per-level traffic numbers (in `LevelConfig`) |
| `Runtime/Traffic/VehicleType.cs` | ScriptableObject: prefab, length, width, weight |
| `Runtime/Traffic/LaneBody.cs`, `TrafficCollision.cs` | Lane-space box and overlap rule |
| `Runtime/Traffic/SpawnPlanner.cs`, `CarFollowing.cs` | When, where and how fast vehicles appear; speed behind a leader |
| `Runtime/Traffic/Pool.cs` | Generic object pool |
| `Runtime/Traffic/TrafficSpawner.cs`, `TrafficVehicle.cs` | Scene side of traffic |
| `Runtime/UI/DebugHud.cs`, `CrashFlash.cs`, `RaincoatProgressBar.cs` | Prototype HUD |
| `Assets/Scenes/Main.unity` | The one gameplay scene (replaces `SampleScene`) |
| `Assets/Prefabs/Player/Bike.prefab`, `Prefabs/Environment/Segment.prefab`, `Prefabs/Traffic/{Motorbike,Car,Bus}.prefab`, `Prefabs/UI/DebugHud.prefab` | Greybox prefabs |
| `Assets/Data/Traffic/{Motorbike,Car,Bus}.asset` | Vehicle types |
| `Assets/Art/Materials/Greybox*.mat`, `Assets/Art/Textures/MirrorRT.renderTexture` | Placeholder materials, mirror target |
| `Assets/Tests/PlayMode/ItRained.Tests.PlayMode.asmdef` and `*Tests.cs`; `Assets/Tests/EditMode/*Tests.cs` | Tests |

(`Runtime/` = `Assets/Scripts/Runtime/`. `Environment/` is a new area: add it to `unity_conventions.md` §1 in task 2.)

---

### Task 1: Ride input — branch `feat/ride-input`

**Files:** modify `Assets/InputSystem_Actions.inputactions`; create `RideCommands.cs`, `RideInputSource.cs`, `KeyboardRideInput.cs`; create `Assets/Tests/PlayMode/ItRained.Tests.PlayMode.asmdef`, `Assets/Tests/PlayMode/RideInputTests.cs`, `Assets/Tests/PlayMode/ScriptedRideInput.cs`.

**Interfaces:**
- Produces:

```csharp
namespace ItRained.Player
{
    public struct RideCommands
    {
        public bool Throttle;
        public bool Brake;
        public float Steer;             // +1 outward (A, ←), −1 toward the curb (D, →), 0 straight; held, not pressed
        public bool HoldRaincoat;
    }

    public abstract class RideInputSource : MonoBehaviour
    {
        public abstract RideCommands Read();   // called once per frame by GameManager
    }

    public sealed class KeyboardRideInput : RideInputSource
    {
        // [SerializeField] private InputActionAsset _actions;  (falls back to InputSystem.actions)
        public override RideCommands Read();
    }
}
```

- Actions (exact names; `GameManager` and tests look them up by path):

| Map | Action | Type | Bindings |
|---|---|---|---|
| `Ride` | `Throttle` | Button | W, ↑ |
| `Ride` | `Brake` | Button | S, ↓, Space |
| `Ride` | `Steer` | Value (Axis), 1D composite | positive A, ←; negative D, → |
| `Ride` | `Raincoat` | Button | E |
| `Session` | `Pause` | Button | Esc |
| `Session` | `Restart` | Button | R |
| `Session` | `Next` | Button | Enter, Numpad Enter |

Remove the template's `Player` map; keep its `UI` map (the EventSystem uses it).

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/ride-input`

- [ ] **Step 2: Create the PlayMode test assembly** `Assets/Tests/PlayMode/ItRained.Tests.PlayMode.asmdef` — as the EditMode one in the core rules plan, but `"name": "ItRained.Tests.PlayMode"`, `"includePlatforms": []`, and `"references"` adding `"Unity.InputSystem"` and `"Unity.InputSystem.TestFramework"`. Add `[assembly: InternalsVisibleTo("ItRained.Tests.PlayMode")]` to `AssemblyInfo.cs`. Delete `Assets/Tests/PlayMode/.gitkeep`.

- [ ] **Step 3: Write the failing tests** — `RideInputTests.cs` (derives from `InputTestFixture`; loads the project asset with `AssetDatabase.LoadAssetAtPath<InputActionAsset>("Assets/InputSystem_Actions.inputactions")`, assigns it to a `KeyboardRideInput` on a new GameObject, enables it):

```csharp
[UnityTest] public IEnumerator HoldingW_Throttles()                 // Press(keyboard.wKey); yield return null; Read().Throttle == true
[UnityTest] public IEnumerator Space_Brakes()                       // Brake == true
[UnityTest] public IEnumerator HoldingA_SteersOutward()             // Steer == +1 every frame while held
[UnityTest] public IEnumerator HoldingRightArrow_SteersTowardTheCurb()   // Steer == -1
[UnityTest] public IEnumerator ReleasingA_StopsSteering()          // Release(keyboard.aKey): Steer == 0 on the next frame
[UnityTest] public IEnumerator HoldingE_HoldsTheRaincoat()          // HoldRaincoat true while held, false after Release
[UnityTest] public IEnumerator AAndDTogether_GoStraight()           // Steer == 0
```

`ScriptedRideInput : RideInputSource` (test helper) returns whatever `RideCommands` a test sets — later PlayMode tests use it instead of the keyboard.

- [ ] **Step 4: Run them to verify they fail** — `unity test . --mode PlayMode --filter ItRained.Tests.RideInputTests --output Logs/test-results-playmode.xml`; expected: compile errors for `KeyboardRideInput`.

- [ ] **Step 5: Edit the actions asset through the Editor** (`eval` with `InputActionAsset` API or the Input Actions editor, then save) to the table above; implement the three classes: `KeyboardRideInput` caches the actions in `Awake`, `Read()` returns `IsPressed()` for Throttle/Brake/Raincoat and `ReadValue<float>()` of `Steer` (−1…+1) for steering.

- [ ] **Step 6: Run the tests to verify they pass** — same command; expected exit 0, `failed="0"`.

- [ ] **Step 7: Commit, push, open the PR** — `feat(input): add the Ride and Session action maps and keyboard ride input`.

---

### Task 2: Greybox street, bike and first-person camera — branch `feat/greybox-ride`

**Files:** create `LaneLayout.cs`, `BikeController.cs`, `CameraFeel.cs`, `FirstPersonCamera.cs`, `SegmentRecycler.cs`, `StreetTreadmill.cs`, a first `GameManager.cs` (input + bike only); `Main.unity`, `Bike.prefab`, `Segment.prefab`, greybox materials; tests `LaneLayoutTests.cs`, `CameraFeelTests.cs`, `SegmentRecyclerTests.cs` (EditMode). Remove `Assets/Scenes/SampleScene.unity` and `Assets/Settings/SampleSceneProfile.asset` from the build list and the project.

**Interfaces:**
- Consumes: `BikeMotion`, `GameTuning`, `LevelConfig` (core rules); `RideInputSource` (task 1).
- Produces:

```csharp
namespace ItRained.Core
{
    [Serializable] public sealed class RoadTuning   // in GameTuning as `Road`
    {
        public float LaneWidth { get; }               // 3 m
        public float CurbX { get; }                   // 4.6 m
    }

    public static class LaneLayout
    {
        public static float X(float lanePosition, RoadTuning road);   // LaneWidth × (1 − lanePosition)
    }
}
namespace ItRained.Cameras
{
    [CreateAssetMenu(menuName = "It Rained/Camera Tuning")]
    public sealed class CameraTuning : ScriptableObject   // Data/Tuning/CameraTuning.asset
    {
        public float EyeHeight { get; }               // 1.3 m
        public float RestFov { get; }                 // 60°
        public float FastFov { get; }                 // 72° at the outer lane's top speed
        public float MaxRoll { get; }                 // 8°
        public float Smoothing { get; }               // 0.15 s
        public float ThrottleTwist { get; }           // 25° (Phase 2 hands)
    }

    public static class CameraFeel
    {
        public static float Fov(float speed, float maxSpeed, CameraTuning camera);             // RestFov at 0 → FastFov at maxSpeed, clamped
        public static float Roll(float lateralSpeed, float maxSteerRate, CameraTuning camera); // ±MaxRoll at the full steering rate; leans into the turn
    }
    public sealed class FirstPersonCamera : MonoBehaviour { public void Apply(BikeMotion bike, float dt); }   // eases FOV and roll over Smoothing
}
namespace ItRained.Environment
{
    public sealed class SegmentRecycler
    {
        public SegmentRecycler(int count, float length);        // 4 segments of 50 m
        public float[] Positions { get; }                       // start Z of each segment
        public bool Update(float playerZ);                      // moves every segment that ends more than one length behind the player to the front; true if any moved
    }
}
namespace ItRained.Player
{
    public sealed class BikeController : MonoBehaviour
    {
        public BikeMotion Motion { get; }
        public void Begin(GameTuning tuning);                    // new BikeMotion in lane 0, transform at (LaneLayout.X(0), 0, 0)
        public void Tick(float dt, RideCommands commands);      // Motion.Tick(dt, throttle, brake, steer), then place the transform
    }
}
```

- [ ] **Step 1: Branch** — `feat/greybox-ride` from `master`.
- [ ] **Step 2: Write the failing EditMode tests**

```csharp
// LaneLayoutTests
[TestCase(0f, 3f)] [TestCase(1f, 0f)] [TestCase(2f, -3f)] [TestCase(0.5f, 1.5f)]
public void X_PlacesLanesFromTheCurbOutward(float lanePosition, float x) => Assert.That(LaneLayout.X(lanePosition, new RoadTuning()), Is.EqualTo(x).Within(1e-5f));
[Test] public void TheCurbIsRightOfLane0() => Assert.That(new RoadTuning().CurbX, Is.GreaterThan(LaneLayout.X(0f, new RoadTuning())));

// CameraFeelTests
[Test] public void Fov_Is60AtRest_And72AtTheOuterLaneMax()       // default CameraTuning: Fov(0,16)==60, Fov(16,16)==72, Fov(20,16)==72
[Test] public void Fov_GrowsWithSpeed()                           // Fov(8,16)==66
[Test] public void Roll_NeverExceeds8Degrees()                    // |Roll(±10)| == 8
[Test] public void Roll_IsZeroWhenGoingStraight()                 // Roll(0) == 0

// SegmentRecyclerTests
[Test] public void StartsWithSegmentsEndToEndFromZero()           // Positions == {0, 50, 100, 150}
[Test] public void ASegmentFarBehind_MovesToTheFront()            // Update(101f) → true, Positions contains 200, not 0
[Test] public void NothingMovesWhileTheSegmentIsStillClose()      // Update(99f) → false
[Test] public void ALargeJump_RecyclesSeveralSegments()           // Update(260f) → every segment end > 260 − 50
```

- [ ] **Step 3: Run them to verify they fail** — `unity test . --mode EditMode --filter "ItRained.Tests.(LaneLayout|CameraFeel|SegmentRecycler)Tests" --output Logs/test-results-editmode.xml`; expected: compile errors.
- [ ] **Step 4: Implement** the classes above; `GameManager` (this task's version) holds `[SerializeField]` references to `RideInputSource`, `BikeController`, `FirstPersonCamera`, `StreetTreadmill`, `GameTuning`, `LevelConfig`, calls `Begin` in `Start` and, in `Update`, `bike.Tick(dt, input.Read())`, then `camera.Apply`, then `treadmill.Follow(bike z)`.
- [ ] **Step 5: Build the scene through the Editor** — `Main.unity`: directional light, ground plane 12 m wide; `Segment.prefab` (50 m road with lane lines, curb at x = 4.6, a row of greybox houses at x = 8–20 on a `Decoration` layer — add the layer through `eval` on `TagManager`); `Bike.prefab` (handlebar cube at the camera's lower edge, `Camera` child at y = 1.3 with `FirstPersonCamera`, `KeyboardRideInput`, `BikeController`); `GameManager` object wired to `Level01`; `Main` first and only scene in Build Settings. `save_all`.
- [ ] **Step 6: Run the tests to verify they pass**, then a Play-mode check by the user: ride level 1's 800 m; FOV widens with speed; holding A or D drifts the bike smoothly across lanes and tilts the view up to 8°; the top speed changes with the lane under the bike; the Stats window shows about 60 FPS.
- [ ] **Step 7: Commit, push, open the PR** — `feat(bike): ride a greybox street in first person`. Add `Environment/` to `unity_conventions.md` §1 in the same PR.

---

### Task 3: Weather in the scene — branch `feat/weather-greybox`

**Files:** create `WeatherSystem.cs`, `WeatherLook.cs`, `WeatherGreybox.cs`; extend `GameManager.cs`; rain particle system and thunder placeholder in `Main.unity`; test `WeatherLookTests.cs`.

**Interfaces:**
- Consumes: `WeatherMachine`, `WeatherSettings` (core rules).
- Produces:

```csharp
namespace ItRained.Weather
{
    public sealed class WeatherSystem : MonoBehaviour
    {
        public WeatherMachine Machine { get; }
        public event Action<WeatherPhase, WeatherLevel> Changed;   // forwards Machine.Changed
        public void Begin(WeatherSettings settings, int seed);      // GameManager passes settings.FixedSeed ? settings.Seed : Environment.TickCount
        public void Tick(float dt);
    }

    public struct WeatherLookValues { public float SunIntensity; public float AmbientScale; public float FogDensity; public float RainPerSecond; }

    [CreateAssetMenu(menuName = "It Rained/Weather Look")]
    public sealed class WeatherLook : ScriptableObject   // Data/Weather/WeatherLook.asset
    {
        public int MaxRainParticles { get; }                         // 3000 (GDD §9)
        public float RainPerSecond(WeatherLevel level);              // Clear 0, Drizzle 300, Rain 900, Downpour 2500
        public float DarkSun { get; }                                // 0.25 — sun intensity at full darkness (1 when clear)
        public float DarkAmbient { get; }                            // 0.45
        public FloatRange Fog { get; }                               // 0.002 → 0.02
        public WeatherLookValues Evaluate(float darkness, WeatherLevel level);
    }

    public sealed class WeatherGreybox : MonoBehaviour { public void Apply(WeatherMachine machine); }   // light, RenderSettings, particle emission, thunder on a thundering warning
}
```

- [ ] **Step 1: Branch** — `feat/weather-greybox`.
- [ ] **Step 2: Write the failing tests** — `WeatherLookTests`:

```csharp
[Test] public void ClearSky_IsBrightWithoutRain()                 // Evaluate(0, Clear): sun 1, ambient 1, rain 0
[Test] public void FullDarkness_DimsTheSun()                      // Evaluate(1, Rain).SunIntensity == 0.25
[Test] public void RainGrowsWithTheLevel()                        // Drizzle < Rain < Downpour
[Test] public void RainNeverExceedsTheParticleBudget()            // every level: RainPerSecond × particle lifetime (1 s) <= 3000
[Test] public void LingeringClouds_StayDarkWithoutRain()          // Evaluate(0.8, Clear): rain 0, sun < 0.5
```

- [ ] **Step 3: Run to verify they fail.**
- [ ] **Step 4: Implement**; in `GameManager`, tick weather after the bike and call `WeatherGreybox.Apply` with the views. Rain: a particle system parented to the camera, stretched billboards, `maxParticles` 3000, emission rate from `WeatherLook`. Thunder: one placeholder clip from `Assets/Audio/SFX/` played when a warning starts with `Thunder` true.
- [ ] **Step 5: Run the tests to verify they pass**; Play-mode check by the user: warning (sky darkens, sometimes thunder) → rain → rain stops at once while the sky clears over ~6 s; false alarms darken and pass.
- [ ] **Step 6: Commit, push, open the PR** — `feat(weather): show warnings, rain and lingering clouds in the greybox`.

---

### Task 4: Status and raincoat in the scene — branch `feat/status-and-raincoat`

**Files:** create `PlayerStatus.cs`, `RaincoatController.cs`, `RaincoatProgressBar.cs`; extend `GameManager.cs`; PlayMode test `RaincoatInSceneTests.cs`.

**Interfaces:**
- Consumes: `StatusMeter`, `RaincoatChange`, `BikeMotion` (core rules); `RideCommands` (task 1); `WeatherSystem` (task 3).
- Produces:

```csharp
namespace ItRained.Player
{
    public sealed class PlayerStatus : MonoBehaviour
    {
        public StatusMeter Meter { get; }
        public void Begin(GameTuning tuning, LevelConfig level);
        public void Tick(float dt, WeatherLevel weather, float speed, bool coatOn);
    }

    public sealed class RaincoatController : MonoBehaviour
    {
        public RaincoatChange Change { get; }
        public event Action<bool> CoatChanged;                       // forwards Change.Completed
        public void Begin(GameTuning tuning);
        public void Tick(float dt, bool holding, BikeMotion bike);   // Change.Tick(dt, holding, RaincoatChange.CanChange(bike)); bike.IsLocked = Change.IsChanging
    }
}
```

- [ ] **Step 1: Branch** — `feat/status-and-raincoat`.
- [ ] **Step 2: Write the failing PlayMode tests** (scene-free: GameObjects built in the test with `ScriptedRideInput`):

```csharp
[UnityTest] public IEnumerator StoppedAtTheCurb_HoldingEFor4Seconds_PutsTheCoatOn()
[UnityTest] public IEnumerator TheBikeIsLockedWhileTheCoatChanges()            // throttle during the change: speed stays 0
[UnityTest] public IEnumerator ThePlayerGetsWetDuringThePutOn_NotDuringTheTakeOff()   // development plan §8 question 1
```

- [ ] **Step 3: Run to verify they fail.**
- [ ] **Step 4: Implement**; `GameManager` order per the Global Constraints. `RaincoatProgressBar`: a centred uGUI bar shown only while `IsChanging`, filled by `Progress`.
- [ ] **Step 5: Run the tests to verify they pass**; Play-mode check: hold E away from the curb does nothing; at the curb, stopped, the bar fills in 4 s (2 s to take off); releasing E empties it.
- [ ] **Step 6: Commit, push, open the PR** — `feat(raincoat): change the raincoat at the curb and track both stats in the scene`.

---

### Task 5: Session flow, debug HUD and restart — branch `feat/game-loop`

**Files:** create `GameTextTable.cs`, `SessionState.cs`, `SessionFlow.cs`, `DebugHud.cs`; finish `GameManager.cs`; `DebugHud.prefab`; tests `GameTextTests.cs`, `SessionFlowTests.cs` (EditMode), `GameSessionTests.cs` (PlayMode).

**Interfaces:**
- Consumes: `LevelRun`, `RunOutcome`, `StarRating` (core rules); every system above.
- Produces:

```csharp
namespace ItRained.Core
{
    [CreateAssetMenu(menuName = "It Rained/Game Text")]
    public sealed class GameTextTable : ScriptableObject   // Data/Text/GameText.asset — every player-facing line
    {
        public string Soaked { get; }               // "Ướt như chuột lột!" (GDD §3)
        public string Embarrassed { get; }          // "Quê độ!" (GDD §3)
        public string Late { get; }                 // "Trễ giờ! Sếp đang gọi điện..." (GDD §3)
        public string PullOverHint { get; }         // "Mưa rồi! Tấp vào lề (D)" (GDD §7)
        public string ForOutcome(RunOutcome outcome);   // the three above; "" for Playing and Won
    }

    [Serializable] public sealed class SessionTuning   // in GameTuning as `Session`
    {
        public float CountdownTime { get; }         // 3 s ("3-2-1", GDD §7)
        public float TimeWarning { get; }           // 15 s — the timer turns red below it (GDD §7)
    }

    public enum SessionState { Intro, Countdown, Playing, Paused, Result }

    public sealed class SessionFlow
    {
        public SessionFlow(SessionTuning session);
        public SessionState State { get; }
        public float CountdownLeft { get; }
        public void Start();                                                // Intro → Countdown
        public float Tick(float dt);                                        // returns the dt the game should run this frame (0 unless Playing); Countdown → Playing when it ends
        public void TogglePause();                                          // Playing ⇄ Paused
        public void Finish();                                               // Playing → Result
        public void Restart();                                              // any → Countdown
    }

    public sealed class GameManager : MonoBehaviour
    {
        public void StartLevel(LevelConfig level);   // Begin every system, flow.Start()
        public void Restart();                       // same level, every system reset in place, no scene reload
    }
}
```

- [ ] **Step 1: Branch** — `feat/game-loop`.
- [ ] **Step 2: Write the failing tests**

```csharp
// GameTextTests — the seeded Data/Text/GameText.asset holds the GDD copy verbatim
[Test] public void LossMessages_MatchTheGdd()   // ForOutcome(Soaked) == "Ướt như chuột lột!", Embarrassed == "Quê độ!", Late == "Trễ giờ! Sếp đang gọi điện..."

// SessionFlowTests
[Test] public void Start_CountsDownThreeSecondsBeforePlay()   // Start(); Tick(2.9f) == 0 and State Countdown; Tick(0.2f) > 0 and State Playing
[Test] public void PauseFreezesTheRun()                        // Playing → TogglePause → Tick(1) == 0; TogglePause → Tick(1) == 1
[Test] public void Finish_ShowsTheResult_AndStopsTime()        // Finish(); State Result; Tick(1) == 0
[Test] public void Restart_GoesBackToTheCountdown()            // from Result and from Paused

// GameSessionTests (PlayMode, a scene-free GameManager with ScriptedRideInput)
[UnityTest] public IEnumerator Restart_ClearsEveryTimerAndThePool()   // crash, half a coat change, a warning, then Restart: speed 0, lane 0, coat off, LevelRun time = limit, weather Phase Clear and Darkness 0, no active vehicles
[UnityTest] public IEnumerator R_RestartsFromTheResultScreen()
```

- [ ] **Step 3: Run to verify they fail.**
- [ ] **Step 4: Implement**; `GameManager.Update`: `Session` actions (Pause, Restart, Next), `dt = flow.Tick(Time.deltaTime)`, then the frame order with that `dt`; `LevelRun.Outcome != Playing` → `flow.Finish()`. `DebugHud` (TMP, `SetText` with format arguments, no per-frame allocation): level title, time left (red under 15 s), km/h, metres left, wetness / limit, embarrassment / limit, weather phase, level, forecast, thunder, coat state, outcome message and stars.
- [ ] **Step 5: Run the tests to verify they pass**; Play-mode check: start → 3-2-1 → ride → win or lose with the GDD message → R restarts at once.
- [ ] **Step 6: Commit, push, open the PR** — `feat(session): play a level from countdown to result and restart in place`.

---

### Task 6: Traffic, crashes and the two side mirrors — branch `feat/traffic-greybox`

**Files:** create the traffic files of the File Structure, `RearViewMirrors.cs`, `CrashFlash.cs`; add `TrafficSettings` to `LevelConfig` and to `LevelSeeder`'s table; vehicle prefabs and types; `MirrorRT.renderTexture`; tests `TrafficCollisionTests.cs`, `SpawnPlannerTests.cs`, `CarFollowingTests.cs`, `PoolTests.cs` (EditMode).

**Interfaces:**
- Consumes: `BikeMotion.Crash()`, `LaneLayout`, `LevelConfig`, `GameTuning.Bike.LaneMaxSpeed`.
- Produces:

```csharp
namespace ItRained.Traffic
{
    [Serializable] public sealed class TrafficSettings
    {
        public float Density { get; }               // vehicles per second (GDD §6 column)
        public float BehindShare { get; }           // share of spawns that come from behind: 0.25; level 4: 0.45
        public FloatRange AheadSpeed { get; }       // 0.3–0.8 × lane max (GDD §5.4)
        public FloatRange BehindSpeed { get; }      // 1.05–1.25 × lane max
        public FloatRange CutInInterval { get; }    // 2–5 s
        public float CutInChance { get; }           // 0.15
        public float MixWeight(VehicleKind kind);   // motorbike 6 : car 3 : bus 1 by default, per level
    }

    public readonly struct LaneBody
    {
        public LaneBody(float lanePosition, float z, float length, float width);   // z = front of the vehicle; widths in lanes (motorbike 0.3, car 0.6, bus 0.8, player 0.3)
        public float LanePosition { get; }  public float Z { get; }  public float Length { get; }  public float Width { get; }
    }

    public static class TrafficCollision
    {
        public static bool Overlaps(LaneBody a, LaneBody b);   // |Δlane| < (wa + wb) / 2 and the Z extents [z − length, z] intersect
    }

    [CreateAssetMenu(menuName = "It Rained/Traffic Tuning")]
    public sealed class TrafficTuning : ScriptableObject   // Data/Traffic/TrafficTuning.asset
    {
        public float AheadDistance { get; }         // 120 m in front of the player
        public float BehindDistance { get; }        // 40 m behind the player
        public float SafetyGap { get; }             // 8 m clear around a spawn point
        public float FollowGap { get; }             // 6 m
        public float HornDistance { get; }          // 8 m
        public float HornClosingSpeed { get; }      // 3 m/s
        public float HornCooldown { get; }          // 4 s
        public int PoolWarmUp { get; }              // 20 per vehicle type
    }

    [CreateAssetMenu(menuName = "It Rained/Vehicle Type")]
    public sealed class VehicleType : ScriptableObject   // Data/Traffic/Motorbike, Car, Bus.asset
    {
        public VehicleKind Kind { get; }
        public TrafficVehicle Prefab { get; }
        public float Length { get; }                // 2 / 4.5 / 10 m
        public float Width { get; }                 // 0.3 / 0.6 / 0.8 lane
    }

    public static class CarFollowing
    {
        public static float Speed(float desired, float gap, float leaderSpeed, float followGap);  // desired when gap ≥ 2 × followGap; leaderSpeed at followGap; 0 below 2 m
    }

    public struct SpawnOrder { public float Delay; public bool FromBehind; public int Lane; public float Speed; public VehicleKind Kind; }
    public enum VehicleKind { Motorbike, Car, Bus }

    public sealed class SpawnPlanner
    {
        public SpawnPlanner(TrafficSettings settings, TrafficTuning tuning, Func<int, float> laneMax, int seed);
        public SpawnOrder Next(float playerZ, IReadOnlyList<LaneBody> occupied);   // Delay drawn as −ln(U) / Density; a blocked lane is skipped; kind drawn from settings.MixWeight
    }

    public sealed class Pool<T> where T : Component
    {
        public Pool(T prefab, Transform parent, int warm);
        public T Get();  public void Release(T item);  public int Created { get; }  public int Active { get; }
    }
}
```

- [ ] **Step 1: Branch** — `feat/traffic-greybox`.
- [ ] **Step 2: Write the failing tests**

```csharp
// TrafficCollisionTests
[Test] public void SameLaneOverlappingZ_Collides()
[Test] public void SameLaneWithAGap_DoesNotCollide()
[Test] public void NeighbouringLanes_DoNotCollide()                     // lanes 0 and 1, same Z
[Test] public void AStraddlingBike_CollidesWithBothLanes()              // player at lane position 0.5 vs a car in lane 0 and a car in lane 1
[Test] public void SteeringIntoAVehicle_CrashesOnce()                   // BikeMotion + Crash(): the first overlap crashes, the next 50 frames of overlap do not (immunity)
[Test] public void ABusIsTenMetresLong()                                // overlap at z − 9.9, none at z − 10.1

// SpawnPlannerTests
[Test] public void SpawnRate_MatchesTheDensity()                        // density 1.4: 10,000 orders, mean Delay within 5 % of 1 / 1.4
[Test] public void AheadSpeeds_StayBetween30And80PercentOfTheLaneMax()
[Test] public void BehindSpeeds_StayBetween105And125PercentOfTheLaneMax()
[Test] public void BehindShare_FollowsTheSetting()                       // 0.45 ± 0.03 over 10,000
[Test] public void NeverSpawnsInsideTheSafetyGap()                      // an occupied lane at the spawn Z is never chosen
[Test] public void SameSeed_SameTraffic()

// CarFollowingTests
[Test] public void FarBehind_KeepsTheDesiredSpeed()
[Test] public void AtTheSafeGap_MatchesTheLeader()
[Test] public void TooClose_Stops()

// PoolTests
[Test] public void AfterWarmUp_GetAndReleaseCreateNothing()             // warm 20; 1,000 Get/Release cycles: Created == 20
```

- [ ] **Step 3: Run to verify they fail.**
- [ ] **Step 4: Implement**; `TrafficSpawner` keeps vehicles between `BehindDistance` behind and `AheadDistance` ahead and releases those outside; `TrafficVehicle` drives its lane with `CarFollowing` behind any vehicle ahead in its lane, including the player, honks (placeholder) when closing in, and every `CutInInterval` changes lane with `CutInChance` if the target lane is clear. After the bike moves, `GameManager` checks `TrafficCollision.Overlaps` between the player and each vehicle and calls `bike.Motion.Crash()`; a crash triggers `CrashFlash` (full-screen red, alpha 0.5 → 0 over 0.4 s). `RearViewMirrors`: two mirrors on stalks at the ends of the handlebar, like a real motorbike (development plan §0). One camera at the rider's head faces −Z with a wide field of view and renders `MirrorRT` (320 × 160, the GDD §9 budget) without the `Decoration` layer; each mirror mesh samples its half of the texture with U flipped — the left mirror shows the outer lanes behind (checked before steering out with A), the right mirror the curb side (before steering in with D). One render serves both mirrors. Add the traffic columns to `LevelSeeder` (density from GDD §6, `BehindShare` 0.45 on level 4, 0.25 elsewhere) and reseed missing fields.
- [ ] **Step 5: Run the tests to verify they pass**; Play-mode check: overtaking vehicles appear only in the mirror; steering in front of one crashes (speed drops, red flash, a second of no control); no `Instantiate` in the Profiler after the first seconds.
- [ ] **Step 6: Commit, push, open the PR** — `feat(traffic): spawn pooled lane traffic with crashes and two side mirrors`.

---

### Task 7: Gate 1 playtest — branch `docs/playtest-1`

**Files:** create `Docs/playtests/2026-xx-xx-gate-1.md`; modify `Docs/development_plan.md` (gate decision).

- [ ] **Step 1: Prepare** — a Web build (Phase 0 settings) or the Editor; levels 1–3 seeded; the balance report from the core rules plan's task 8 at hand.
- [ ] **Step 2: Run five sessions** — each tester plays levels 1, 2 and 3 twice with no coaching beyond "keys: W A S D, hold E". Observe silently.
- [ ] **Step 3: Record per tester, in the playtest file:**

| Tester | Levels won | Replayed without being asked (Y/N) | Each loss: reason the tester gives | "Was it your decision or bad luck?" | Moments they laughed | Confusions |
|---|---|---|---|---|---|---|

- [ ] **Step 4: Decide the gate** (development plan §5): pass when at least 3 of 5 replayed unprompted and most losses are explained as the tester's own decision. Fail: list at most three tuning changes (warning time, rates, traffic), apply them within one week, retest; a second fail stops art work and reopens the core loop.
- [ ] **Step 5: Commit, push, open the PR** — `docs(docs): record the Gate 1 playtest and decision`. When passed, tag `v0.1.0-prototype` on `master` (`CONTRIBUTING.md`, "Milestones and Tags").
