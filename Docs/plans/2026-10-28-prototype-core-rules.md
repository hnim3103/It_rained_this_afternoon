# Prototype Core Rules Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The game's rules — bike motion, weather, wetness and embarrassment, raincoat, level outcome and stars — as plain C# classes with EditMode tests, the data assets of the seven levels, and a balance simulator, before any scene work.

**Architecture:** Each rule is a plain C# class in assembly `ItRained`, advanced by `Tick(float dt)`, with its numbers in `GameTuning` (global) and `LevelConfig` (per level) ScriptableObjects. The MonoBehaviours that put these classes in a scene belong to the next plan (tasks 1.2–1.7 of the development plan). A test-only `BalanceSim` drives the same classes with scripted riders to check the GDD's balance rules.

**Tech Stack:** Unity 6000.4.7f1, C# 9, Unity Test Framework 1.6 (NUnit 3.5) in EditMode; Unity CLI 1.0 beta (`unity test`, `unity run`) for headless runs.

**Spec:** [`Docs/GDD.md`](../GDD.md) §3, §5 and §6, with [`Docs/development_plan.md`](../development_plan.md) §3, §4 and §8 for the values and rules the GDD leaves open.

## Global Constraints

- Unity 6000.4.7f1, C# 9: block-scoped namespaces; no `required`, no `init`, no raw string literals.
- Follow [`Docs/unity_conventions.md`](../unity_conventions.md): namespace `ItRained.<Area>`, `_camelCase` private fields, `[SerializeField] private` fields with read-only properties, member order of §3.2.
- Units are metres, seconds and m/s. Lanes: 0 = curb (right), 1 = middle, 2 = outer. Stats run from 0 to 100 and never decrease.
- Rule classes never touch `UnityEngine.Random`, `Time` or scene objects: randomness comes from `new System.Random(seed)`, time from the `dt` argument, and `Tick(0)` changes nothing.
- GDD numbers, verbatim: lane max 7 / 11 / 16 m/s; moving into a slower lane slows the bike at 6 m/s²; raincoat 4 s on and 2 s off, only in lane 0 below 0.5 m/s, releasing the key resets progress; wetness per second for clear / drizzle / rain / downpour 0 / 1.5 / 4.0 / 9.0, plus 4 % per m/s, the raincoat blocks 92 %; embarrassment per second under the raincoat 3.0 / 0.4 / 0 / 0; crash: speed × 0.15, 1 s without control, 1 s of immunity; stars: finishing, at least 20 % of the time left, both stats below half their limits; warnings 2–5 s; false alarms 10–35 %.
- Values the GDD leaves open (development plan §3): acceleration 3 m/s², braking 8 m/s², coasting 1 m/s², racing-style steering — the bike turns at 60°/s up to 20° while A or D is held and straightens at 90°/s when released, moving sideways at speed × sin(heading) over 3 m lanes — road edges at lane positions −0.35 and 2.35, clouds linger 6 s.
- Steering is free, like an arcade racing game, not lane-by-lane (development plan §0, overriding GDD §4): the bike's continuous `LanePosition` decides which lane — and so which top speed — applies.
- Tests run headless while the project is closed in the Editor: `unity test . --mode EditMode --filter <Name> --output Logs/test-results-editmode.xml` — exit code 0 means pass, 6 means failed tests, and compile errors land in `%LOCALAPPDATA%\Unity\Editor\Editor.log`. With the Editor open, run the same tests from Window → General → Test Runner.
- The import done by `unity test` (or by the Editor) writes the `.meta` of every new file and folder; commit each `.meta` with its file. Delete a folder's `.gitkeep` once the folder holds a file.
- One branch and one pull request per task, squash-merged, title = the commit message ([`Docs/CONTRIBUTING.md`](../CONTRIBUTING.md)).

## Review Focus

1. **Frame spikes:** a tab switch can hand `Tick` a large `dt`, and tests or simulators pass large steps on purpose. One large step must end where many small ones do — no skipped warning, no speed overshooting a lane cap. Tests: `WeatherMachineTests.LargeStep_MatchesSmallSteps` (task 3), `BikeMotionTests.LargeStep_DoesNotOvershootTheLaneCap` (task 2).
2. **Pause:** time scale 0 means `Tick(0)`, which must change nothing and never divide by zero. Tests: `TickZero_ChangesNothing` in tasks 2–6.
3. **Mashed keys and the road edges:** throttle and brake together brake; A and D together go straight; holding a direction stops at the curb or median edge instead of leaving the road. Tests: `ThrottleAndBrakeTogether_Brake`, `AAndDTogether_GoStraight`, `Steering_StopsAtTheEdgesOfTheRoad` (task 2).
4. **E held before the bike has stopped:** the change starts as soon as the bike stops, without a second press; after a change finishes, holding E does not start the opposite change. Tests: `HoldingBeforeTheBikeStops_StartsAsSoonAsItStops`, `HoldingThroughCompletion_DoesNotStartTheOppositeChange` (task 5).
5. **Finish line and limits on the same frame:** limits win (wet before embarrassed), then the finish, then the clock; exactly 20 % of the time left still earns the star. Tests: `ALimitReachedOnTheFinishLine_StillLoses`, `WetnessIsCheckedBeforeEmbarrassment`, `FinishingAsTheTimeRunsOut_Wins`, `StarRating_FollowsGddSection5_6` (task 6).

---

## File Structure

| File | Responsibility |
|---|---|
| `Assets/Scripts/Runtime/ItRained.asmdef` | Runtime assembly `ItRained` |
| `Assets/Scripts/Runtime/AssemblyInfo.cs` | `InternalsVisibleTo` for `ItRained.Editor` and `ItRained.Tests.EditMode` |
| `Assets/Scripts/Runtime/Core/FloatRange.cs` | A min–max range rolled with a `System.Random` |
| `Assets/Scripts/Runtime/Core/GameTuning.cs` | ScriptableObject holding the bike, status and raincoat tuning |
| `Assets/Scripts/Runtime/Core/LevelConfig.cs` | ScriptableObject: one level's numbers and weather settings |
| `Assets/Scripts/Runtime/Core/RunOutcome.cs` | `Playing`, `Won`, `Soaked`, `Embarrassed`, `Late` |
| `Assets/Scripts/Runtime/Core/StarRating.cs` | GDD §5.6 star rule |
| `Assets/Scripts/Runtime/Core/LevelRun.cs` | Timer, distance and outcome of one attempt |
| `Assets/Scripts/Runtime/Player/BikeTuning.cs` | Bike numbers |
| `Assets/Scripts/Runtime/Player/BikeMotion.cs` | Speed, lanes, distance, crash |
| `Assets/Scripts/Runtime/Player/StatusTuning.cs` | Wetness and embarrassment rates |
| `Assets/Scripts/Runtime/Player/StatusMeter.cs` | Wetness and embarrassment over time |
| `Assets/Scripts/Runtime/Player/RaincoatTuning.cs` | Raincoat times |
| `Assets/Scripts/Runtime/Player/RaincoatChange.cs` | Hold-to-change rule |
| `Assets/Scripts/Runtime/Weather/WeatherLevel.cs` | `Clear`, `Drizzle`, `Rain`, `Downpour` |
| `Assets/Scripts/Runtime/Weather/WeatherPhase.cs` | `Clear`, `Warning`, `Raining` |
| `Assets/Scripts/Runtime/Weather/WeatherSettings.cs` | One level's weather numbers |
| `Assets/Scripts/Runtime/Weather/WeatherMachine.cs` | Weather state machine |
| `Assets/Scripts/Editor/ItRained.Editor.asmdef` | Editor assembly |
| `Assets/Scripts/Editor/LevelSeeder.cs` | Creates the tuning and level assets from the GDD tables |
| `Assets/Data/Tuning/GameTuning.asset`, `Assets/Data/Levels/Level01.asset` … `Level07.asset` | Data created by `LevelSeeder` |
| `Assets/Tests/EditMode/ItRained.Tests.EditMode.asmdef` | EditMode test assembly |
| `Assets/Tests/EditMode/<Class>Tests.cs`, `TestAssets.cs` | One test class per rule class; asset loading helpers |
| `Assets/Tests/EditMode/Balance/*.cs` | `BalanceSim`, rider policies, balance tests |

---

### Task 1: Assemblies and game data — branch `feat/game-data`

**Files:**
- Create: `Assets/Scripts/Runtime/ItRained.asmdef`, `Assets/Scripts/Runtime/AssemblyInfo.cs`
- Create: `Assets/Scripts/Runtime/Core/FloatRange.cs`, `GameTuning.cs`, `LevelConfig.cs`
- Create: `Assets/Scripts/Runtime/Player/BikeTuning.cs`, `StatusTuning.cs`, `RaincoatTuning.cs`
- Create: `Assets/Scripts/Runtime/Weather/WeatherLevel.cs`, `WeatherSettings.cs`
- Create: `Assets/Tests/EditMode/ItRained.Tests.EditMode.asmdef`, `Assets/Tests/EditMode/GameDataTests.cs`
- Delete: `Assets/Scripts/Runtime/.gitkeep`, `Assets/Tests/EditMode/.gitkeep`

**Interfaces:**
- Consumes: nothing.
- Produces (every later task relies on these names):

```csharp
namespace ItRained.Core
{
    [Serializable] public struct FloatRange
    {
        public FloatRange(float min, float max);
        public float Min { get; }
        public float Max { get; }
        public float Roll(System.Random random);        // uniform in [Min, Max]
    }

    [CreateAssetMenu(menuName = "It Rained/Game Tuning", fileName = "GameTuning")]
    public sealed class GameTuning : ScriptableObject
    {
        public BikeTuning Bike { get; }
        public StatusTuning Status { get; }
        public RaincoatTuning Raincoat { get; }
        public StarTuning Stars { get; }
    }

    [Serializable] public sealed class StarTuning
    {
        public float TimeShare { get; }                 // 0.2 — the second star needs at least 20 % of the time left
        public float StatShare { get; }                 // 0.5 — the third star needs both stats below half their limits
    }

    [CreateAssetMenu(menuName = "It Rained/Level Config", fileName = "Level")]
    public sealed class LevelConfig : ScriptableObject
    {
        public int Number { get; }                      // 1–7
        public string Title { get; }                    // e.g. "Đi hẹn hò"
        public string Intro { get; }                    // one line of context
        public float Distance { get; }                  // m
        public float TimeLimit { get; }                 // s
        public float WetLimit { get; }                  // 0–100
        public float EmbarrassmentLimit { get; }        // 0–100
        public float TrafficDensity { get; }            // vehicles per second
        public WeatherSettings Weather { get; }
        internal void Configure(int number, string title, string intro, float distance, float timeLimit,
            float wetLimit, float embarrassmentLimit, float trafficDensity, WeatherSettings weather);
    }
}

namespace ItRained.Player
{
    [Serializable] public sealed class BikeTuning
    {
        public const int LaneCount = 3;
        public float LaneMaxSpeed(int lane);            // 7, 11, 16
        public float Acceleration { get; }              // 3
        public float Braking { get; }                   // 8
        public float Coasting { get; }                  // 1
        public float LaneDeceleration { get; }          // 6
        public float TurnRate { get; }                  // 60° per second while A or D is held
        public float ReturnRate { get; }                // 90° per second back to straight when released
        public float MaxHeading { get; }                // 20°
        public float LaneWidth { get; }                 // 3 m
        public float MinLanePosition { get; }           // −0.35 (curb edge)
        public float MaxLanePosition { get; }           // 2.35 (median edge)
        public float StopSpeed { get; }                 // 0.5
        public float CrashSpeedFactor { get; }          // 0.15
        public float CrashControlLoss { get; }          // 1
        public float CrashImmunity { get; }             // 1
    }

    [Serializable] public sealed class StatusTuning
    {
        public const float MaxValue = 100f;
        public float CoatBlock { get; }                 // 0.92
        public float SpeedFactor { get; }               // 0.04 per m/s
        public float WetPerSecond(WeatherLevel weather, float speed, bool coatOn);
        public float EmbarrassmentPerSecond(WeatherLevel weather, bool coatOn);
    }

    [Serializable] public sealed class RaincoatTuning
    {
        public float PutOnTime { get; }                 // 4
        public float TakeOffTime { get; }               // 2
    }
}

namespace ItRained.Weather
{
    public enum WeatherLevel { Clear, Drizzle, Rain, Downpour }

    [Serializable] public sealed class WeatherSettings
    {
        public WeatherSettings();
        public WeatherSettings(FloatRange clearTime, FloatRange rainTime, float warningTime, float falseAlarmChance,
            float intensityChangeChance, float drizzleWeight, float rainWeight, float downpourWeight,
            float cloudLingerTime, bool fixedSeed, int seed);
        public FloatRange ClearTime { get; }            // s
        public FloatRange RainTime { get; }             // s
        public float WarningTime { get; }               // s
        public float FalseAlarmChance { get; }          // 0–1
        public float IntensityChangeChance { get; }     // 0–1
        public float RainWeight(WeatherLevel level);    // relative weight; 0 for Clear
        public float CloudLingerTime { get; }           // s
        public bool FixedSeed { get; }
        public int Seed { get; }
    }
}
```

- [ ] **Step 1: Branch**

```bash
git switch master && git pull --ff-only && git switch -c feat/game-data
```

- [ ] **Step 2: Create the two assemblies**

`Assets/Scripts/Runtime/ItRained.asmdef`:

```json
{
    "name": "ItRained",
    "rootNamespace": "ItRained",
    "references": [
        "Unity.InputSystem",
        "UnityEngine.UI",
        "Unity.TextMeshPro",
        "Unity.RenderPipelines.Core.Runtime",
        "Unity.RenderPipelines.Universal.Runtime"
    ],
    "includePlatforms": [],
    "excludePlatforms": [],
    "allowUnsafeCode": false,
    "overrideReferences": false,
    "precompiledReferences": [],
    "autoReferenced": true,
    "defineConstraints": [],
    "versionDefines": [],
    "noEngineReferences": false
}
```

`Assets/Tests/EditMode/ItRained.Tests.EditMode.asmdef`:

```json
{
    "name": "ItRained.Tests.EditMode",
    "rootNamespace": "ItRained.Tests",
    "references": [
        "ItRained",
        "UnityEngine.TestRunner",
        "UnityEditor.TestRunner"
    ],
    "includePlatforms": [
        "Editor"
    ],
    "excludePlatforms": [],
    "allowUnsafeCode": false,
    "overrideReferences": true,
    "precompiledReferences": [
        "nunit.framework.dll"
    ],
    "autoReferenced": false,
    "defineConstraints": [
        "UNITY_INCLUDE_TESTS"
    ],
    "versionDefines": [],
    "noEngineReferences": false
}
```

`Assets/Scripts/Runtime/AssemblyInfo.cs`:

```csharp
using System.Runtime.CompilerServices;

[assembly: InternalsVisibleTo("ItRained.Editor")]
[assembly: InternalsVisibleTo("ItRained.Tests.EditMode")]
```

- [ ] **Step 3: Write the failing tests** — `Assets/Tests/EditMode/GameDataTests.cs`

```csharp
using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests
{
    public sealed class GameDataTests
    {
        [Test]
        public void BikeTuning_DefaultsMatchTheGdd()
        {
            var bike = new BikeTuning();
            Assert.That(bike.LaneMaxSpeed(0), Is.EqualTo(7f));
            Assert.That(bike.LaneMaxSpeed(1), Is.EqualTo(11f));
            Assert.That(bike.LaneMaxSpeed(2), Is.EqualTo(16f));
            Assert.That(bike.LaneDeceleration, Is.EqualTo(6f));
            Assert.That(bike.StopSpeed, Is.EqualTo(0.5f));
            Assert.That(bike.CrashSpeedFactor, Is.EqualTo(0.15f));
            Assert.That(bike.CrashControlLoss, Is.EqualTo(1f));
            Assert.That(bike.CrashImmunity, Is.EqualTo(1f));
        }

        [Test]
        public void BikeTuning_DefaultsMatchTheDevelopmentPlan()
        {
            var bike = new BikeTuning();
            Assert.That(bike.Acceleration, Is.EqualTo(3f));
            Assert.That(bike.Braking, Is.EqualTo(8f));
            Assert.That(bike.Coasting, Is.EqualTo(1f));
            Assert.That(bike.TurnRate, Is.EqualTo(60f));
            Assert.That(bike.ReturnRate, Is.EqualTo(90f));
            Assert.That(bike.MaxHeading, Is.EqualTo(20f));
            Assert.That(bike.LaneWidth, Is.EqualTo(3f));
            Assert.That(bike.MinLanePosition, Is.EqualTo(-0.35f));
            Assert.That(bike.MaxLanePosition, Is.EqualTo(2.35f));
        }

        [TestCase(WeatherLevel.Clear, 0f, 0f)]
        [TestCase(WeatherLevel.Drizzle, 1.5f, 0.12f)]
        [TestCase(WeatherLevel.Rain, 4f, 0.32f)]
        [TestCase(WeatherLevel.Downpour, 9f, 0.72f)]
        public void WetPerSecond_AtAStandstill_MatchesTheGddTable(WeatherLevel weather, float bare, float coated)
        {
            var status = new StatusTuning();
            Assert.That(status.WetPerSecond(weather, 0f, false), Is.EqualTo(bare).Within(1e-4f));
            Assert.That(status.WetPerSecond(weather, 0f, true), Is.EqualTo(coated).Within(1e-4f));
        }

        [Test]
        public void WetPerSecond_InADownpourAt16MetresPerSecond_Is14_76()   // GDD §3: "khoảng 14,8/giây"
        {
            Assert.That(new StatusTuning().WetPerSecond(WeatherLevel.Downpour, 16f, false), Is.EqualTo(14.76f).Within(1e-3f));
        }

        [TestCase(WeatherLevel.Clear, 3f)]
        [TestCase(WeatherLevel.Drizzle, 0.4f)]
        [TestCase(WeatherLevel.Rain, 0f)]
        [TestCase(WeatherLevel.Downpour, 0f)]
        public void EmbarrassmentPerSecond_MatchesTheGddTable_AndNeedsTheCoat(WeatherLevel weather, float coated)
        {
            var status = new StatusTuning();
            Assert.That(status.EmbarrassmentPerSecond(weather, true), Is.EqualTo(coated).Within(1e-4f));
            Assert.That(status.EmbarrassmentPerSecond(weather, false), Is.EqualTo(0f));
        }

        [Test]
        public void RaincoatTuning_DefaultsMatchTheGdd()
        {
            var raincoat = new RaincoatTuning();
            Assert.That(raincoat.PutOnTime, Is.EqualTo(4f));
            Assert.That(raincoat.TakeOffTime, Is.EqualTo(2f));
        }

        [Test]
        public void StarTuning_DefaultsMatchTheGdd()
        {
            var stars = new StarTuning();
            Assert.That(stars.TimeShare, Is.EqualTo(0.2f));
            Assert.That(stars.StatShare, Is.EqualTo(0.5f));
        }

        [Test]
        public void FloatRange_RollsInsideTheRange_AndRepeatsWithTheSameSeed()
        {
            var range = new FloatRange(10f, 20f);
            var first = new System.Random(7);
            var second = new System.Random(7);
            for (int i = 0; i < 1000; i++)
            {
                float value = range.Roll(first);
                Assert.That(value, Is.InRange(10f, 20f));
                Assert.That(range.Roll(second), Is.EqualTo(value));
            }
        }

        [Test]
        public void WeatherSettings_GiveClearNoRainWeight()
        {
            Assert.That(new WeatherSettings().RainWeight(WeatherLevel.Clear), Is.EqualTo(0f));
        }
    }
}
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.GameDataTests --output Logs/test-results-editmode.xml`
Expected: non-zero exit; the Editor log shows `error CS0246` for `BikeTuning`, `StatusTuning`, `RaincoatTuning`, `FloatRange`, `WeatherSettings`.

- [ ] **Step 5: Implement the data types** with the signatures above

All values are `[SerializeField] private` fields initialised to the defaults in the Interfaces comments and exposed read-only. Rate tables are arrays indexed by `(int)WeatherLevel`: base wetness `{ 0f, 1.5f, 4f, 9f }`, embarrassment under the coat `{ 3f, 0.4f, 0f, 0f }`; lane speeds `{ 7f, 11f, 16f }`. `WetPerSecond = base × (1 + SpeedFactor × speed) × (coatOn ? 1 − CoatBlock : 1)`; `EmbarrassmentPerSecond = coatOn ? table : 0`. `WeatherSettings()` defaults: clear 15–25 s, rain 15–25 s, warning 4 s, false alarms 0.1, intensity change 0.15, weights 1 / 1 / 1, clouds linger 6 s, no fixed seed, seed 0. `GameTuning` holds `new BikeTuning()`, `new StatusTuning()`, `new RaincoatTuning()`, `new StarTuning()` in serialized fields. No value in this plan may become a C# constant: every default lives in a serialized field of one of these settings classes (development plan §3.1). `LevelConfig.Configure` assigns every field and is only for the editor seeder.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.GameDataTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"` in `Logs/test-results-editmode.xml`.

- [ ] **Step 7: Commit, push, open the PR**

```bash
git rm -q Assets/Scripts/Runtime/.gitkeep Assets/Tests/EditMode/.gitkeep
git add Assets/Scripts/Runtime Assets/Tests/EditMode
git commit -m "feat(level): add game tuning, level config and weather settings data"
git push -u origin feat/game-data
```

PR title: `feat(level): add game tuning, level config and weather settings data`.

---

### Task 2: Bike motion — branch `feat/bike-motion`

**Files:**
- Create: `Assets/Scripts/Runtime/Player/BikeMotion.cs`
- Test: `Assets/Tests/EditMode/BikeMotionTests.cs`

**Interfaces:**
- Consumes: `BikeTuning` (task 1).
- Produces:

```csharp
namespace ItRained.Player
{
    public sealed class BikeMotion
    {
        public BikeMotion(BikeTuning tuning, float startLanePosition = 0f);   // speed 0, heading 0
        public float Heading { get; }            // degrees; + turns outward (toward lane 2), − toward the curb; within ±MaxHeading
        public float LanePosition { get; }       // continuous: 0 = centre of the curb lane, 1 = middle, 2 = outer;
                                                 // stays within [MinLanePosition, MaxLanePosition]
        public int Lane { get; }                 // the lane under the bike's centre: round(LanePosition), clamped to 0–2
        public float LateralSpeed { get; }       // lanes per second in the last sub-step (camera roll)
        public float Speed { get; }              // m/s along the heading, never negative
        public float Distance { get; }           // m travelled down the road (the forward component)
        public bool IsStopped { get; }           // Speed < StopSpeed
        public bool HasControl { get; }          // false for CrashControlLoss seconds after a crash
        public bool IsImmune { get; }            // true for CrashImmunity seconds after a crash
        public bool IsLocked { get; set; }       // raincoat change: speed held at 0, input ignored
        public void Tick(float dt, bool throttle, bool brake, float steer);   // steer −1 (D, →, toward the curb) … +1 (A, ←, outward)
        public bool Crash();                     // false while immune
    }
}
```

Steering works like an arcade racing game (development plan §0): holding A or D turns the handlebar, so the bike's heading
swings up to `MaxHeading`; releasing the key lets it straighten by itself. The bike moves sideways at
`Speed × sin(Heading)`, so a stopped bike does not drift and a fast one crosses lanes quickly. The lane under the bike's
centre sets the top speed.

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/bike-motion`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/BikeMotionTests.cs`

```csharp
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests
{
    public sealed class BikeMotionTests
    {
        private const float Dt = 0.02f;

        private static void Ride(BikeMotion bike, float seconds, bool throttle = false, bool brake = false, float steer = 0f)
        {
            int steps = Mathf.RoundToInt(seconds / Dt);
            for (int i = 0; i < steps; i++)
            {
                bike.Tick(Dt, throttle, brake, steer);
            }
        }

        private static BikeMotion AtLaneMax(float lanePosition)
        {
            var bike = new BikeMotion(new BikeTuning(), lanePosition);
            Ride(bike, 10f, throttle: true);
            return bike;
        }

        [TestCase(0f, 7f)]
        [TestCase(1f, 11f)]
        [TestCase(2f, 16f)]
        public void Throttle_ReachesTheLaneMax_AndStaysThere(float lanePosition, float max)
        {
            Assert.That(AtLaneMax(lanePosition).Speed, Is.EqualTo(max).Within(1e-3f));
        }

        [TestCase(1.4f, 1)]
        [TestCase(1.6f, 2)]
        [TestCase(-0.3f, 0)]
        [TestCase(2.3f, 2)]
        public void Lane_IsTheLaneUnderTheBikesCentre(float lanePosition, int lane)
        {
            Assert.That(new BikeMotion(new BikeTuning(), lanePosition).Lane, Is.EqualTo(lane));
        }

        [Test]
        public void TopSpeed_FollowsTheLaneUnderTheBike_EvenAcrossALine()
        {
            Assert.That(AtLaneMax(1.6f).Speed, Is.EqualTo(16f).Within(1e-3f));
            Assert.That(AtLaneMax(1.4f).Speed, Is.EqualTo(11f).Within(1e-3f));
        }

        [Test]
        public void HoldingASteer_TurnsTheBikeAt60DegreesPerSecond_UpTo20()
        {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.1f, throttle: true, steer: +1f);
            Assert.That(bike.Heading, Is.EqualTo(6f).Within(0.01f));
            Ride(bike, 1f, throttle: true, steer: +1f);
            Assert.That(bike.Heading, Is.EqualTo(20f).Within(1e-4f));
        }

        [Test]
        public void ReleasingTheKey_StraightensTheBikeAt90DegreesPerSecond()
        {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.5f, throttle: true, steer: -1f);            // heading −20
            Ride(bike, 0.1f, throttle: true);
            Assert.That(bike.Heading, Is.EqualTo(-11f).Within(0.01f));
            Ride(bike, 0.2f, throttle: true);
            Assert.That(bike.Heading, Is.EqualTo(0f));
        }

        [Test]
        public void SidewaysSpeed_IsTheForwardSpeedAlongTheHeading()
        {
            var bike = AtLaneMax(1f);                                // 11 m/s
            Ride(bike, 0.5f, throttle: true, steer: +1f);            // heading 20°, still in lane 1
            float expected = 11f * Mathf.Sin(20f * Mathf.Deg2Rad) / 3f;   // lanes per second, lane width 3 m
            Assert.That(bike.LateralSpeed, Is.EqualTo(expected).Within(0.02f));
        }

        [Test]
        public void AStoppedBike_DoesNotDrift()
        {
            var bike = new BikeMotion(new BikeTuning(), 1f);
            Ride(bike, 1f, steer: +1f);
            Assert.That(bike.LanePosition, Is.EqualTo(1f));
        }

        [Test]
        public void TheBikeGoesStraightWhereverItStraightens_NoSnappingToLanes()
        {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.3f, throttle: true, steer: +1f);
            Ride(bike, 1f, throttle: true);                          // straightened by now
            float settled = bike.LanePosition;
            Ride(bike, 1f, throttle: true);
            Assert.That(bike.LanePosition, Is.EqualTo(settled).Within(1e-4f));
            Assert.That(settled, Is.GreaterThan(1.05f).And.LessThan(1.95f));
        }

        [Test]
        public void Steering_StopsAtTheEdgesOfTheRoad()
        {
            var bike = AtLaneMax(2f);
            Ride(bike, 3f, throttle: true, steer: +1f);
            Assert.That(bike.LanePosition, Is.EqualTo(2.35f).Within(1e-4f));
            Ride(bike, 8f, throttle: true, steer: -1f);
            Assert.That(bike.LanePosition, Is.EqualTo(-0.35f).Within(1e-4f));
        }

        [Test]
        public void EnteringASlowerLane_SlowsAt6MetresPerSecondSquared()
        {
            var bike = AtLaneMax(2f);
            while (bike.Lane == 2)
            {
                bike.Tick(Dt, true, false, -1f);
            }
            float entered = bike.Speed;
            Ride(bike, 0.5f, throttle: true);
            Assert.That(bike.Speed, Is.EqualTo(entered - 3f).Within(0.05f));
            Ride(bike, 2f, throttle: true);
            Assert.That(bike.Speed, Is.EqualTo(11f).Within(1e-3f));
        }

        [Test]
        public void Brake_StopsFromTheOuterLaneMaxInUnder2Seconds()   // (16 − 0.5) / 8 = 1.94 s
        {
            var bike = AtLaneMax(2f);
            Ride(bike, 1.9f, brake: true);
            Assert.That(bike.IsStopped, Is.False);
            Ride(bike, 0.1f, brake: true);
            Assert.That(bike.IsStopped, Is.True);
        }

        [Test]
        public void OuterLaneToAStopInTheCurbLane_TakesAtMost3Seconds()   // + 4 s of raincoat ≈ 7 s (GDD §5.1: 6–7 s)
        {
            var bike = AtLaneMax(2f);
            float elapsed = 0f;
            while (!(bike.Lane == 0 && bike.IsStopped) && elapsed < 6f)
            {
                bool inCurbLane = bike.Lane == 0;
                bike.Tick(Dt, false, inCurbLane, inCurbLane ? 0f : -1f);   // steer in first, then brake
                elapsed += Dt;
            }
            Assert.That(elapsed, Is.LessThanOrEqualTo(3f));   // if this fails, tune TurnRate / MaxHeading, not the bound
        }

        [Test]
        public void ThrottleAndBrakeTogether_Brake()
        {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.5f, throttle: true, brake: true);
            Assert.That(bike.Speed, Is.EqualTo(7f).Within(0.05f));
        }

        [Test]
        public void AAndDTogether_GoStraight()
        {
            var bike = AtLaneMax(1f);
            Ride(bike, 1f, throttle: true, steer: 0f);   // the input layer sums A (+1) and D (−1) to 0
            Assert.That(bike.Heading, Is.EqualTo(0f));
            Assert.That(bike.LanePosition, Is.EqualTo(1f));
        }

        [Test]
        public void Crash_Keeps15PercentOfTheSpeed_AndTakesControlAwayFor1Second()
        {
            var bike = AtLaneMax(2f);
            Assert.That(bike.Crash(), Is.True);
            Assert.That(bike.Speed, Is.EqualTo(2.4f).Within(1e-3f));
            Ride(bike, 0.96f, throttle: true, steer: -1f);
            Assert.That(bike.HasControl, Is.False);
            Assert.That(bike.Heading, Is.EqualTo(0f));                 // steering ignored
            Assert.That(bike.Speed, Is.LessThan(2.4f));                 // throttle ignored, coasting
            Ride(bike, 0.06f, throttle: true);
            Assert.That(bike.HasControl, Is.True);
        }

        [Test]
        public void Crash_IsIgnoredDuringTheImmunitySecond()
        {
            var bike = AtLaneMax(2f);
            bike.Crash();
            Ride(bike, 0.5f);
            float speed = bike.Speed;
            Assert.That(bike.Crash(), Is.False);
            Assert.That(bike.Speed, Is.EqualTo(speed));
            Ride(bike, 0.56f);
            Assert.That(bike.Crash(), Is.True);
        }

        [Test]
        public void Locked_DoesNotMove()
        {
            var bike = new BikeMotion(new BikeTuning(), 0f) { IsLocked = true };
            Ride(bike, 1f, throttle: true, steer: 1f);
            Assert.That(bike.Speed, Is.EqualTo(0f));
            Assert.That(bike.Distance, Is.EqualTo(0f));
            Assert.That(bike.LanePosition, Is.EqualTo(0f));
        }

        [Test]
        public void Distance_IsSpeedTimesTime_WhenGoingStraight()
        {
            var bike = AtLaneMax(0f);
            float start = bike.Distance;
            Ride(bike, 10f, throttle: true);
            Assert.That(bike.Distance - start, Is.EqualTo(70f).Within(0.1f));
        }

        [Test]
        public void LargeStep_DoesNotOvershootTheLaneCap()
        {
            var bike = AtLaneMax(2f);
            bike.Tick(5f, true, false, -1f);          // steers all the way to the curb lane in one call
            Assert.That(bike.Lane, Is.EqualTo(0));
            Assert.That(bike.Speed, Is.EqualTo(7f).Within(1e-3f));
        }

        [Test]
        public void TickZero_ChangesNothing()
        {
            var bike = AtLaneMax(1f);
            Ride(bike, 0.1f, throttle: true, steer: 1f);
            float speed = bike.Speed, distance = bike.Distance, heading = bike.Heading, lane = bike.LanePosition;
            bike.Tick(0f, true, false, 1f);
            Assert.That(bike.Speed, Is.EqualTo(speed));
            Assert.That(bike.Distance, Is.EqualTo(distance));
            Assert.That(bike.Heading, Is.EqualTo(heading));
            Assert.That(bike.LanePosition, Is.EqualTo(lane));
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.BikeMotionTests --output Logs/test-results-editmode.xml`
Expected: non-zero exit; `error CS0246` for `BikeMotion` in the Editor log.

- [ ] **Step 4: Implement `BikeMotion`** in `Assets/Scripts/Runtime/Player/BikeMotion.cs`

`Tick` splits `dt` into `ceil(dt / 0.02)` equal sub-steps `h` (none when `dt` is 0) and, for each:

```text
controlLossLeft, immunityLeft -= h (not below 0)
if IsLocked: Speed = 0; Heading = 0; LateralSpeed = 0; continue
if HasControl and steer != 0: Heading = clamp(Heading + clamp(steer, −1, 1) × TurnRate × h, −MaxHeading, MaxHeading)
else:                         Heading = MoveTowards(Heading, 0, ReturnRate × h)
LateralSpeed = Speed × sin(Heading) / LaneWidth                       // lanes per second
LanePosition = LanePosition + LateralSpeed × h, clamped to [MinLanePosition, MaxLanePosition];
               at an edge, a Heading pointing further out is set to 0
max = LaneMaxSpeed(Lane)                                              // Lane from the new LanePosition
if HasControl and brake:         Speed = max(0, Speed − Braking·h)
else if Speed > max:             Speed = max(max, Speed − LaneDeceleration·h)
else if HasControl and throttle: Speed = min(max, Speed + Acceleration·h)
else:                            Speed = max(0, Speed − Coasting·h)
Distance += Speed × cos(Heading) × h
```

`Lane` = `Mathf.Clamp(Mathf.RoundToInt(LanePosition), 0, 2)`. `Crash` returns false while immune; otherwise it multiplies `Speed` by `CrashSpeedFactor` and starts both timers.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.BikeMotionTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"`.

- [ ] **Step 6: Commit, push, open the PR**

```bash
git add Assets/Scripts/Runtime/Player/BikeMotion.cs Assets/Scripts/Runtime/Player/BikeMotion.cs.meta Assets/Tests/EditMode/BikeMotionTests.cs Assets/Tests/EditMode/BikeMotionTests.cs.meta
git commit -m "feat(bike): add racing-style steering capped by the lane under the bike"
git push -u origin feat/bike-motion
```

---

### Task 3: Weather state machine — branch `feat/weather-machine`

**Files:**
- Create: `Assets/Scripts/Runtime/Weather/WeatherPhase.cs`, `Assets/Scripts/Runtime/Weather/WeatherMachine.cs`
- Test: `Assets/Tests/EditMode/WeatherMachineTests.cs`

**Interfaces:**
- Consumes: `WeatherSettings`, `WeatherLevel`, `FloatRange` (task 1).
- Produces:

```csharp
namespace ItRained.Weather
{
    public enum WeatherPhase { Clear, Warning, Raining }

    public sealed class WeatherMachine
    {
        public WeatherMachine(WeatherSettings settings, int seed);
        public WeatherPhase Phase { get; }
        public WeatherLevel Level { get; }       // what wets the rider: Clear unless Phase == Raining
        public WeatherLevel Forecast { get; }    // during a warning: the coming level, or Clear for a false alarm
        public bool Thunder { get; }             // during a warning that looks like Rain or Downpour
        public float Darkness { get; }           // 0–1, for visuals only
        public float PhaseTimeLeft { get; }      // s
        public event Action<WeatherPhase, WeatherLevel> Changed;   // after every change of phase or level
        public void Tick(float dt);
    }
}
```

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/weather-machine`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/WeatherMachineTests.cs`

```csharp
using System.Collections.Generic;
using ItRained.Core;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests
{
    public sealed class WeatherMachineTests
    {
        private static WeatherSettings Settings(float falseAlarm = 0f, float change = 0f,
            float drizzle = 1f, float rain = 1f, float downpour = 1f, float warning = 4f) =>
            new WeatherSettings(new FloatRange(10f, 20f), new FloatRange(10f, 20f), warning, falseAlarm, change,
                drizzle, rain, downpour, cloudLingerTime: 6f, fixedSeed: true, seed: 1);

        private static List<(WeatherPhase Phase, WeatherLevel Level, float Time)> Record(WeatherMachine weather,
            float seconds, float dt = 0.1f)
        {
            var changes = new List<(WeatherPhase, WeatherLevel, float)>();
            float time = 0f;
            weather.Changed += (phase, level) => changes.Add((phase, level, time));
            int steps = (int)(seconds / dt);
            for (int i = 0; i < steps; i++)
            {
                time += dt;
                weather.Tick(dt);
            }
            return changes;
        }

        private static void TickUntil(WeatherMachine weather, WeatherPhase phase)
        {
            for (int i = 0; i < 10000 && weather.Phase != phase; i++)
            {
                weather.Tick(0.1f);
            }
            Assert.That(weather.Phase, Is.EqualTo(phase));
        }

        [Test]
        public void SameSeed_GivesTheSameWeather()
        {
            var first = Record(new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 42), 600f);
            var second = Record(new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 42), 600f);
            Assert.That(first, Is.Not.Empty);
            Assert.That(second, Is.EqualTo(first));
        }

        [Test]
        public void Rain_AlwaysStartsAfterAWarningOfTheWarningTime()
        {
            var changes = Record(new WeatherMachine(Settings(warning: 3f), 7), 2000f);
            for (int i = 1; i < changes.Count; i++)
            {
                if (changes[i].Phase == WeatherPhase.Raining && changes[i - 1].Phase != WeatherPhase.Raining)
                {
                    Assert.That(changes[i - 1].Phase, Is.EqualTo(WeatherPhase.Warning));
                    Assert.That(changes[i].Time - changes[i - 1].Time, Is.EqualTo(3f).Within(0.11f));
                }
            }
        }

        [Test]
        public void RainStops_WithoutWarning_AndTheCloudsLinger()
        {
            var weather = new WeatherMachine(Settings(), 3);
            TickUntil(weather, WeatherPhase.Raining);
            TickUntil(weather, WeatherPhase.Clear);
            Assert.That(weather.Level, Is.EqualTo(WeatherLevel.Clear));
            Assert.That(weather.Darkness, Is.GreaterThan(0.9f));
            weather.Tick(6f);
            Assert.That(weather.Darkness, Is.EqualTo(0f));
        }

        [Test]
        public void FalseAlarms_FollowTheSetting()
        {
            var settings = new WeatherSettings(new FloatRange(1f, 2f), new FloatRange(1f, 2f), 2f, 0.35f, 0f,
                1f, 1f, 1f, 1f, true, 1);
            var weather = new WeatherMachine(settings, 11);
            int warnings = 0;
            int falseAlarms = 0;
            var previous = weather.Phase;
            weather.Changed += (phase, level) =>
            {
                if (phase == WeatherPhase.Warning) warnings++;
                if (phase == WeatherPhase.Clear && previous == WeatherPhase.Warning) falseAlarms++;
                previous = phase;
            };
            while (warnings < 2000)
            {
                weather.Tick(0.5f);
            }
            Assert.That(falseAlarms / (float)warnings, Is.InRange(0.32f, 0.38f));
        }

        [Test]
        public void FalseAlarms_CanThunder()
        {
            var weather = new WeatherMachine(Settings(falseAlarm: 1f, drizzle: 0f, rain: 0f, downpour: 1f), 5);
            TickUntil(weather, WeatherPhase.Warning);
            Assert.That(weather.Thunder, Is.True);
            Assert.That(weather.Forecast, Is.EqualTo(WeatherLevel.Clear));
            weather.Tick(4.05f);
            Assert.That(weather.Phase, Is.EqualTo(WeatherPhase.Clear));
        }

        [Test]
        public void DrizzleWarnings_NeverThunder()
        {
            var weather = new WeatherMachine(Settings(drizzle: 1f, rain: 0f, downpour: 0f), 5);
            for (int i = 0; i < 20; i++)
            {
                TickUntil(weather, WeatherPhase.Warning);
                Assert.That(weather.Thunder, Is.False);
                TickUntil(weather, WeatherPhase.Clear);
            }
        }

        [Test]
        public void Weights_PickTheRainLevel()
        {
            var weather = new WeatherMachine(Settings(drizzle: 0f, rain: 0f, downpour: 1f), 4);
            for (int i = 0; i < 20; i++)
            {
                TickUntil(weather, WeatherPhase.Warning);
                Assert.That(weather.Thunder, Is.True);
                TickUntil(weather, WeatherPhase.Raining);
                Assert.That(weather.Level, Is.EqualTo(WeatherLevel.Downpour));
                TickUntil(weather, WeatherPhase.Clear);
            }
        }

        [Test]
        public void IntensityChange_KeepsItRainingAtAnotherLevel()
        {
            var weather = new WeatherMachine(Settings(change: 1f), 9);
            TickUntil(weather, WeatherPhase.Raining);
            var first = weather.Level;
            var changes = new List<(WeatherPhase Phase, WeatherLevel Level)>();
            weather.Changed += (phase, level) => changes.Add((phase, level));
            while (changes.Count == 0)
            {
                weather.Tick(0.1f);
            }
            Assert.That(changes[0].Phase, Is.EqualTo(WeatherPhase.Raining));
            Assert.That(changes[0].Level, Is.Not.EqualTo(first));
        }

        [Test]
        public void ZeroWeights_NeverRain()
        {
            var weather = new WeatherMachine(Settings(drizzle: 0f, rain: 0f, downpour: 0f), 4);
            var changes = Record(weather, 600f);
            Assert.That(changes, Is.Empty);
            Assert.That(weather.Phase, Is.EqualTo(WeatherPhase.Clear));
        }

        [Test]
        public void LargeStep_MatchesSmallSteps()
        {
            var big = new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 21);
            var small = new WeatherMachine(Settings(falseAlarm: 0.3f, change: 0.3f), 21);
            big.Tick(60f);
            for (int i = 0; i < 600; i++)
            {
                small.Tick(0.1f);
            }
            Assert.That(big.Phase, Is.EqualTo(small.Phase));
            Assert.That(big.Level, Is.EqualTo(small.Level));
            Assert.That(big.PhaseTimeLeft, Is.EqualTo(small.PhaseTimeLeft).Within(1e-3f));
        }

        [Test]
        public void TickZero_ChangesNothing()
        {
            var weather = new WeatherMachine(Settings(), 2);
            weather.Tick(5f);
            float left = weather.PhaseTimeLeft;
            float darkness = weather.Darkness;
            weather.Tick(0f);
            Assert.That(weather.PhaseTimeLeft, Is.EqualTo(left));
            Assert.That(weather.Darkness, Is.EqualTo(darkness));
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.WeatherMachineTests --output Logs/test-results-editmode.xml`
Expected: non-zero exit; `error CS0246` for `WeatherMachine` in the Editor log.

- [ ] **Step 4: Implement `WeatherPhase` and `WeatherMachine`**

`Tick` consumes `dt` exactly: while time remains, advance by `min(remaining, PhaseTimeLeft)`, update `Darkness` for that span, and transition when `PhaseTimeLeft` reaches 0 — so one large step makes the same transitions as many small ones. Random draws happen only at transitions, always in this order, from one `System.Random(seed)`:

```text
start                 → Clear, PhaseTimeLeft = ClearTime.Roll
Clear ends            → if every rain weight is 0: new Clear spell (no Changed event)
                        else apparent = weighted pick of Drizzle/Rain/Downpour
                             Thunder  = apparent is Rain or Downpour
                             Forecast = NextDouble() < FalseAlarmChance ? Clear : apparent
                             → Warning, PhaseTimeLeft = WarningTime
Warning ends          → Forecast == Clear ? Clear (ClearTime.Roll) : Raining at Forecast (RainTime.Roll)
Raining ends          → if NextDouble() < IntensityChangeChance and another level has weight > 0:
                             Level = weighted pick among the other levels, RainTime.Roll, still Raining
                        else Clear, Level = Clear, ClearTime.Roll        (no warning)
Darkness              → Warning: rises linearly to 1 by the end of the warning
                        Raining: 1
                        Clear: falls by dt / CloudLingerTime toward 0
Thunder               → false outside Warning
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.WeatherMachineTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"`.

- [ ] **Step 6: Commit, push, open the PR**

```bash
git add Assets/Scripts/Runtime/Weather Assets/Tests/EditMode/WeatherMachineTests.cs Assets/Tests/EditMode/WeatherMachineTests.cs.meta
git commit -m "feat(weather): add the seeded weather state machine with warnings and false alarms"
git push -u origin feat/weather-machine
```

---

### Task 4: Wetness and embarrassment — branch `feat/rider-status`

**Files:**
- Create: `Assets/Scripts/Runtime/Player/StatusMeter.cs`
- Test: `Assets/Tests/EditMode/StatusMeterTests.cs`

**Interfaces:**
- Consumes: `StatusTuning`, `WeatherLevel` (task 1).
- Produces:

```csharp
namespace ItRained.Player
{
    public sealed class StatusMeter
    {
        public StatusMeter(StatusTuning tuning, float wetLimit, float embarrassmentLimit);
        public float Wetness { get; }              // 0–100, never decreases
        public float Embarrassment { get; }        // 0–100, never decreases
        public float WetLimit { get; }
        public float EmbarrassmentLimit { get; }
        public bool IsSoaked { get; }              // Wetness >= WetLimit
        public bool IsEmbarrassed { get; }         // Embarrassment >= EmbarrassmentLimit
        public void Tick(float dt, WeatherLevel weather, float speed, bool coatOn);
    }
}
```

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/rider-status`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/StatusMeterTests.cs`

```csharp
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests
{
    public sealed class StatusMeterTests
    {
        private static StatusMeter Meter(float wetLimit = 70f, float embarrassmentLimit = 60f) =>
            new StatusMeter(new StatusTuning(), wetLimit, embarrassmentLimit);

        [Test]
        public void Wetness_GrowsAtTheGddRate()
        {
            var meter = Meter();
            meter.Tick(1f, WeatherLevel.Downpour, 16f, false);
            Assert.That(meter.Wetness, Is.EqualTo(14.76f).Within(1e-3f));
        }

        [Test]
        public void Raincoat_Blocks92Percent()
        {
            var meter = Meter();
            meter.Tick(10f, WeatherLevel.Rain, 0f, true);
            Assert.That(meter.Wetness, Is.EqualTo(3.2f).Within(1e-3f));
        }

        [Test]
        public void Embarrassment_GrowsOnlyUnderTheCoat_WhenTheRainIsLight()
        {
            var meter = Meter();
            meter.Tick(2f, WeatherLevel.Clear, 10f, true);
            Assert.That(meter.Embarrassment, Is.EqualTo(6f).Within(1e-3f));
            meter.Tick(10f, WeatherLevel.Rain, 10f, true);
            meter.Tick(10f, WeatherLevel.Clear, 10f, false);
            Assert.That(meter.Embarrassment, Is.EqualTo(6f).Within(1e-3f));
        }

        [Test]
        public void Stats_NeverDecrease_AndStopAt100()
        {
            var meter = Meter(wetLimit: 100f);
            meter.Tick(20f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.Wetness, Is.EqualTo(100f));
            meter.Tick(20f, WeatherLevel.Clear, 0f, false);
            Assert.That(meter.Wetness, Is.EqualTo(100f));
        }

        [Test]
        public void Soaked_OnceWetnessReachesTheLimit()   // 40 / 9 = 4.44 s
        {
            var meter = Meter(wetLimit: 40f);
            meter.Tick(4.4f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.IsSoaked, Is.False);
            meter.Tick(0.1f, WeatherLevel.Downpour, 0f, false);
            Assert.That(meter.IsSoaked, Is.True);
        }

        [Test]
        public void Embarrassed_OnceEmbarrassmentReachesTheLimit()   // 25 / 3 = 8.33 s
        {
            var meter = Meter(embarrassmentLimit: 25f);
            meter.Tick(8.3f, WeatherLevel.Clear, 0f, true);
            Assert.That(meter.IsEmbarrassed, Is.False);
            meter.Tick(0.1f, WeatherLevel.Clear, 0f, true);
            Assert.That(meter.IsEmbarrassed, Is.True);
        }

        [Test]
        public void TickZero_ChangesNothing()
        {
            var meter = Meter();
            meter.Tick(1f, WeatherLevel.Rain, 5f, false);
            float wetness = meter.Wetness;
            meter.Tick(0f, WeatherLevel.Downpour, 16f, false);
            Assert.That(meter.Wetness, Is.EqualTo(wetness));
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.StatusMeterTests --output Logs/test-results-editmode.xml`
Expected: non-zero exit; `error CS0246` for `StatusMeter`.

- [ ] **Step 4: Implement `StatusMeter`:** each stat adds `rate × dt` from `StatusTuning.WetPerSecond` / `EmbarrassmentPerSecond` and is clamped to `StatusTuning.MaxValue`.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.StatusMeterTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"`.

- [ ] **Step 6: Commit, push, open the PR**

```bash
git add Assets/Scripts/Runtime/Player/StatusMeter.cs Assets/Scripts/Runtime/Player/StatusMeter.cs.meta Assets/Tests/EditMode/StatusMeterTests.cs Assets/Tests/EditMode/StatusMeterTests.cs.meta
git commit -m "feat(status): track wetness and embarrassment against the level limits"
git push -u origin feat/rider-status
```

---

### Task 5: Raincoat — branch `feat/raincoat-change`

**Files:**
- Create: `Assets/Scripts/Runtime/Player/RaincoatChange.cs`
- Test: `Assets/Tests/EditMode/RaincoatChangeTests.cs`

**Interfaces:**
- Consumes: `RaincoatTuning` (task 1); `BikeMotion.Lane`, `BikeMotion.IsStopped` (task 2).
- Produces:

```csharp
namespace ItRained.Player
{
    public sealed class RaincoatChange
    {
        public RaincoatChange(RaincoatTuning tuning, bool startWorn = false);
        public bool IsWorn { get; }
        public bool IsChanging { get; }                  // also what locks the bike
        public float Progress { get; }                   // 0–1 of the current change
        public event Action<bool> Completed;             // IsWorn after the change
        public static bool CanChange(BikeMotion bike);   // bike.Lane == 0 && bike.IsStopped
        public void Tick(float dt, bool holding, bool canChange);
    }
}
```

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/raincoat-change`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/RaincoatChangeTests.cs`

```csharp
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests
{
    public sealed class RaincoatChangeTests
    {
        private const float Dt = 0.02f;

        private static void Hold(RaincoatChange raincoat, float seconds, bool holding = true, bool canChange = true)
        {
            int steps = Mathf.RoundToInt(seconds / Dt);
            for (int i = 0; i < steps; i++)
            {
                raincoat.Tick(Dt, holding, canChange);
            }
        }

        [Test]
        public void PuttingOn_Takes4SecondsOfHolding()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 3.9f);
            Assert.That(raincoat.IsWorn, Is.False);
            Assert.That(raincoat.Progress, Is.EqualTo(0.975f).Within(0.01f));
            Hold(raincoat, 0.12f);
            Assert.That(raincoat.IsWorn, Is.True);
        }

        [Test]
        public void TakingOff_Takes2SecondsOfHolding()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning(), startWorn: true);
            Hold(raincoat, 1.9f);
            Assert.That(raincoat.IsWorn, Is.True);
            Hold(raincoat, 0.12f);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void Releasing_ResetsTheProgress()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 3f);
            Hold(raincoat, Dt, holding: false);
            Assert.That(raincoat.Progress, Is.EqualTo(0f));
            Assert.That(raincoat.IsChanging, Is.False);
            Hold(raincoat, 3f);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void Holding_DoesNothingUnlessTheBikeCanChange()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 5f, canChange: false);
            Assert.That(raincoat.IsChanging, Is.False);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void HoldingBeforeTheBikeStops_StartsAsSoonAsItStops()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 1f, canChange: false);
            Hold(raincoat, 4.02f);
            Assert.That(raincoat.IsWorn, Is.True);
        }

        [Test]
        public void HoldingThroughCompletion_DoesNotStartTheOppositeChange()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 4.02f);
            Hold(raincoat, 3f);
            Assert.That(raincoat.IsWorn, Is.True);
            Assert.That(raincoat.IsChanging, Is.False);
            Hold(raincoat, Dt, holding: false);
            Hold(raincoat, 2.02f);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void Completed_ReportsTheNewState()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            bool? reported = null;
            raincoat.Completed += worn => reported = worn;
            Hold(raincoat, 4.02f);
            Assert.That(reported, Is.True);
        }

        [Test]
        public void CanChange_OnlyAtTheCurb_WhenStopped()
        {
            var tuning = new BikeTuning();
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 0f)), Is.True);
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 0.4f)), Is.True);    // centre still in the curb lane
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 0.6f)), Is.False);   // centre over the line, in lane 1
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 1f)), Is.False);
            var moving = new BikeMotion(tuning, 0f);
            moving.Tick(1f, true, false, 0f);               // 3 m/s
            Assert.That(RaincoatChange.CanChange(moving), Is.False);
        }

        [Test]
        public void TickZero_ChangesNothing()
        {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 1f);
            float progress = raincoat.Progress;
            raincoat.Tick(0f, true, true);
            Assert.That(raincoat.Progress, Is.EqualTo(progress));
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.RaincoatChangeTests --output Logs/test-results-editmode.xml`
Expected: non-zero exit; `error CS0246` for `RaincoatChange`.

- [ ] **Step 4: Implement `RaincoatChange`**

```text
if !holding: cancel (Progress = 0, IsChanging = false); mustRelease = false; return
if !canChange: cancel; return
if !IsChanging: if mustRelease: return; IsChanging = true
Progress += dt / (IsWorn ? TakeOffTime : PutOnTime)
if Progress >= 1: IsWorn = !IsWorn; cancel; mustRelease = true; Completed(IsWorn)
```

`Tick(0, …)` adds no progress.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.RaincoatChangeTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"`.

- [ ] **Step 6: Commit, push, open the PR**

```bash
git add Assets/Scripts/Runtime/Player/RaincoatChange.cs Assets/Scripts/Runtime/Player/RaincoatChange.cs.meta Assets/Tests/EditMode/RaincoatChangeTests.cs Assets/Tests/EditMode/RaincoatChangeTests.cs.meta
git commit -m "feat(raincoat): hold E at the curb to put the raincoat on or take it off"
git push -u origin feat/raincoat-change
```

---

### Task 6: Level outcome and stars — branch `feat/level-run`

**Files:**
- Create: `Assets/Scripts/Runtime/Core/RunOutcome.cs`, `StarRating.cs`, `LevelRun.cs`
- Test: `Assets/Tests/EditMode/LevelRunTests.cs`

**Interfaces:**
- Consumes: `StatusMeter` (task 4).
- Produces:

```csharp
namespace ItRained.Core
{
    public enum RunOutcome { Playing, Won, Soaked, Embarrassed, Late }

    public static class StarRating
    {
        public static int Count(float timeLeft, float timeLimit, float wetness, float wetLimit,
            float embarrassment, float embarrassmentLimit, StarTuning stars);
    }

    public sealed class LevelRun
    {
        public LevelRun(float distance, float timeLimit, StarTuning stars);
        public float TimeLeft { get; }
        public float DistanceLeft { get; }
        public RunOutcome Outcome { get; }
        public int Stars { get; }                // 0 until Won
        public void Tick(float dt, float distanceTravelled, StatusMeter status);
    }
}
```

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/level-run`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/LevelRunTests.cs`

```csharp
using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;

namespace ItRained.Tests
{
    public sealed class LevelRunTests
    {
        private static StatusMeter Dry() => new StatusMeter(new StatusTuning(), 70f, 60f);

        private static StatusMeter Soaked()
        {
            var meter = new StatusMeter(new StatusTuning(), 40f, 60f);
            meter.Tick(10f, WeatherLevel.Downpour, 0f, false);       // 90 ≥ 40
            return meter;
        }

        private static StatusMeter SoakedAndEmbarrassed()
        {
            var meter = new StatusMeter(new StatusTuning(), 40f, 25f);
            meter.Tick(10f, WeatherLevel.Downpour, 0f, false);
            meter.Tick(10f, WeatherLevel.Clear, 0f, true);           // 30 ≥ 25
            return meter;
        }

        [Test]
        public void ReachingTheDistanceInTime_Wins()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(60f, 800f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Won));
            Assert.That(run.TimeLeft, Is.EqualTo(60f));
        }

        [Test]
        public void RunningOutOfTime_IsLate()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(120f, 799f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Late));
        }

        [Test]
        public void ALimitReachedOnTheFinishLine_StillLoses()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(60f, 800f, Soaked());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Soaked));
        }

        [Test]
        public void WetnessIsCheckedBeforeEmbarrassment()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(1f, 10f, SoakedAndEmbarrassed());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Soaked));
        }

        [Test]
        public void FinishingAsTheTimeRunsOut_Wins()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(120f, 800f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Won));
        }

        [Test]
        public void TheOutcomeIsFinal()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(120f, 100f, Dry());
            run.Tick(1f, 800f, Dry());
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Late));
        }

        [Test]
        public void Stars_AreZeroUntilWon_ThenCounted()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(10f, 100f, Dry());
            Assert.That(run.Stars, Is.EqualTo(0));
            run.Tick(50f, 800f, Dry());
            Assert.That(run.Stars, Is.EqualTo(3));
        }

        [Test]
        public void TickZero_ChangesNothing()
        {
            var run = new LevelRun(800f, 120f, new StarTuning());
            run.Tick(0f, 0f, Dry());
            Assert.That(run.TimeLeft, Is.EqualTo(120f));
            Assert.That(run.Outcome, Is.EqualTo(RunOutcome.Playing));
        }

        [TestCase(30f, 30f, 20f, 3)]      // 25 % of the time left, both stats under half
        [TestCase(24f, 30f, 20f, 3)]      // exactly 20 % still earns the star
        [TestCase(23.9f, 30f, 20f, 2)]
        [TestCase(30f, 35f, 20f, 2)]      // wetness exactly half of 70 is not below half
        [TestCase(30f, 30f, 30f, 2)]      // embarrassment exactly half of 60 is not below half
        [TestCase(10f, 50f, 40f, 1)]
        public void StarRating_FollowsGddSection5_6(float timeLeft, float wetness, float embarrassment, int stars)
        {
            Assert.That(StarRating.Count(timeLeft, 120f, wetness, 70f, embarrassment, 60f, new StarTuning()), Is.EqualTo(stars));
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.LevelRunTests --output Logs/test-results-editmode.xml`
Expected: non-zero exit; `error CS0246` for `LevelRun`, `RunOutcome`, `StarRating`.

- [ ] **Step 4: Implement `RunOutcome`, `StarRating`, `LevelRun`**

`LevelRun.Tick` does nothing once `Outcome` is not `Playing`. Otherwise: `TimeLeft = max(0, TimeLeft − dt)`, `DistanceLeft = max(0, distance − distanceTravelled)`, then the first match wins: `status.IsSoaked` → `Soaked`; `status.IsEmbarrassed` → `Embarrassed`; `DistanceLeft == 0` → `Won` and `Stars = StarRating.Count(…)`; `TimeLeft == 0` → `Late`. `StarRating.Count` = 1 + (`timeLeft + 1e-4f >= stars.TimeShare × timeLimit` ? 1 : 0) + (`wetness < stars.StatShare × wetLimit && embarrassment < stars.StatShare × embarrassmentLimit` ? 1 : 0); the 1e-4 tolerance keeps exactly 20 % from failing on float rounding.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.LevelRunTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"`.

- [ ] **Step 6: Commit, push, open the PR**

```bash
git add Assets/Scripts/Runtime/Core Assets/Tests/EditMode/LevelRunTests.cs Assets/Tests/EditMode/LevelRunTests.cs.meta
git commit -m "feat(session): decide the level outcome and count stars"
git push -u origin feat/level-run
```

---

### Task 7: Level and tuning assets — branch `feat/level-assets`

**Files:**
- Create: `Assets/Scripts/Editor/ItRained.Editor.asmdef`, `Assets/Scripts/Editor/LevelSeeder.cs`
- Create (by running the seeder): `Assets/Data/Tuning/GameTuning.asset`, `Assets/Data/Levels/Level01.asset` … `Level07.asset`
- Test: `Assets/Tests/EditMode/TestAssets.cs`, `Assets/Tests/EditMode/LevelAssetTests.cs`
- Delete: `.gitkeep` in `Assets/Scripts/Editor/`, `Assets/Data/Levels/`, `Assets/Data/Tuning/`

**Interfaces:**
- Consumes: `LevelConfig.Configure`, `GameTuning`, `WeatherSettings` constructor, `FloatRange` (task 1).
- Produces:

```csharp
namespace ItRained.EditorTools
{
    public static class LevelSeeder
    {
        [MenuItem("It Rained/Data/Create Missing Level Assets")]
        public static void CreateMissingAssets();   // creates absent assets only, never overwrites a tuned one
    }
}

namespace ItRained.Tests
{
    public static class TestAssets
    {
        public static LevelConfig[] Levels();       // Assets/Data/Levels, ordered by Number
        public static GameTuning Tuning();          // Assets/Data/Tuning/GameTuning.asset
    }
}
```

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c feat/level-assets`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/TestAssets.cs` and `LevelAssetTests.cs`

```csharp
using System.Linq;
using ItRained.Core;
using UnityEditor;

namespace ItRained.Tests
{
    public static class TestAssets
    {
        public static LevelConfig[] Levels() =>
            AssetDatabase.FindAssets("t:LevelConfig", new[] { "Assets/Data/Levels" })
                .Select(guid => AssetDatabase.LoadAssetAtPath<LevelConfig>(AssetDatabase.GUIDToAssetPath(guid)))
                .OrderBy(level => level.Number)
                .ToArray();

        public static GameTuning Tuning() =>
            AssetDatabase.LoadAssetAtPath<GameTuning>("Assets/Data/Tuning/GameTuning.asset");
    }
}
```

```csharp
using System.Linq;
using NUnit.Framework;

namespace ItRained.Tests
{
    public sealed class LevelAssetTests
    {
        [Test]
        public void ThereAreSevenLevels_NumberedOneToSeven()
        {
            Assert.That(TestAssets.Levels().Select(level => level.Number), Is.EqualTo(new[] { 1, 2, 3, 4, 5, 6, 7 }));
        }

        [Test]
        public void WarningTimes_StayBetween2And5Seconds()          // GDD §5.2
        {
            Assert.That(TestAssets.Levels().Select(level => level.Weather.WarningTime), Is.All.InRange(2f, 5f));
        }

        [Test]
        public void FalseAlarms_StayBetween10And35Percent()         // GDD §5.2
        {
            Assert.That(TestAssets.Levels().Select(level => level.Weather.FalseAlarmChance), Is.All.InRange(0.1f, 0.35f));
        }

        [Test]
        public void Limits_StayWithin1To100()
        {
            foreach (var level in TestAssets.Levels())
            {
                Assert.That(level.WetLimit, Is.InRange(1f, 100f));
                Assert.That(level.EmbarrassmentLimit, Is.InRange(1f, 100f));
            }
        }

        [Test]
        public void TheFirstTwoLevels_UseFixedSeeds()                // GDD §10
        {
            var levels = TestAssets.Levels();
            Assert.That(levels[0].Weather.FixedSeed, Is.True);
            Assert.That(levels[1].Weather.FixedSeed, Is.True);
        }

        [Test]
        public void EveryLevel_HasATitleAnIntroADistanceAndATime()
        {
            foreach (var level in TestAssets.Levels())
            {
                Assert.That(level.Title, Is.Not.Empty);
                Assert.That(level.Intro, Is.Not.Empty);
                Assert.That(level.Distance, Is.GreaterThan(0f));
                Assert.That(level.TimeLimit, Is.GreaterThan(0f));
            }
        }

        [Test]
        public void GameTuning_Exists()
        {
            Assert.That(TestAssets.Tuning(), Is.Not.Null);
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.LevelAssetTests --output Logs/test-results-editmode.xml`
Expected: exit code 6; `ThereAreSevenLevels_NumberedOneToSeven` fails with an empty list, `GameTuning_Exists` fails with null.

- [ ] **Step 4: Create the editor assembly and `LevelSeeder`**

`Assets/Scripts/Editor/ItRained.Editor.asmdef`:

```json
{
    "name": "ItRained.Editor",
    "rootNamespace": "ItRained.EditorTools",
    "references": [
        "ItRained"
    ],
    "includePlatforms": [
        "Editor"
    ],
    "excludePlatforms": [],
    "allowUnsafeCode": false,
    "overrideReferences": false,
    "precompiledReferences": [],
    "autoReferenced": true,
    "defineConstraints": [],
    "versionDefines": [],
    "noEngineReferences": false
}
```

`CreateMissingAssets` makes `GameTuning.asset` with `ScriptableObject.CreateInstance<GameTuning>()` (its defaults are the GDD values), then for each row below creates `Level0N.asset` with `CreateInstance<LevelConfig>()` + `Configure(…)`, skipping any path that already exists, and ends with `AssetDatabase.SaveAssets()`. The level data is GDD §6 plus development plan §4.3; the intro lines other than level 3 are draft copy the designer replaces in task 3.3:

| # | Title | Intro | Distance (m) | Time (s) | Wet limit | Embarrassment limit | Traffic (veh/s) | Clear (s) | Rain (s) | Warning (s) | False alarm | Drizzle : rain : downpour | Intensity change | Seed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Sáng thứ Hai đi làm | Tám giờ vào làm. Trời trong xanh… chắc không sao đâu. | 800 | 120 | 70 | 60 | 0.8 | 25–35 | 30–40 | 5 | 0.10 | 0 : 1 : 0 | 0 | fixed |
| 2 | Đi phỏng vấn | Phỏng vấn lúc chín giờ. Ướt nhẹp mà bước vào phòng là coi như xong. | 1000 | 110 | 40 | 50 | 1.0 | 15–25 | 20–30 | 4 | 0.10 | 1 : 2 : 1 | 0.10 | fixed |
| 3 | Đi hẹn hò | Hẹn 7 giờ ở quán cà phê. Trùm áo mưa kín mít lúc trời tạnh là hết cơ hội. | 1000 | 100 | 60 | 25 | 1.0 | 10–20 | 10–20 | 4 | 0.15 | 3 : 1 : 0 | 0.20 | random |
| 4 | Giờ tan tầm | Tan tầm, đường kẹt cứng. Xe phía sau chẳng ai nhường ai. | 1200 | 120 | 60 | 50 | 2.0 | 15–25 | 15–25 | 4 | 0.15 | 1 : 2 : 1 | 0.15 | random |
| 5 | Cơn rào bất chợt | Trời Sài Gòn chiều nay đổi mặt nhanh hơn người yêu cũ. | 1300 | 110 | 50 | 50 | 1.4 | 10–15 | 10–20 | 2 | 0.10 | 0 : 1 : 2 | 0.20 | random |
| 6 | Đón người yêu | Đón người yêu lúc sáu giờ. Mây đen dọa hoài mà chẳng chịu mưa. | 1500 | 130 | 45 | 35 | 1.5 | 10–20 | 10–20 | 3 | 0.35 | 1 : 2 : 1 | 0.15 | random |
| 7 | Bão về | Bão về. Lần này trời chơi thật. | 1800 | 150 | 55 | 60 | 1.8 | 8–15 | 10–20 | 2 | 0.25 | 1 : 1 : 2 | 0.40 | random |

Every level: clouds linger 6 s. Fixed seeds: level 2 uses seed 2; level 1 uses the smallest seed from 1 up whose first warning is real (check `WeatherMachine.Forecast` at the first warning in a throwaway loop) — write that seed in the PR description.

- [ ] **Step 5: Run the seeder**

Run: `unity run . -- -executeMethod ItRained.EditorTools.LevelSeeder.CreateMissingAssets -logFile Logs/seeder.log`
Expected: exit code 0; `Assets/Data/Tuning/GameTuning.asset` and `Assets/Data/Levels/Level01.asset` … `Level07.asset` exist, each with a `.meta`.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `unity test . --mode EditMode --filter ItRained.Tests.LevelAssetTests --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"`.

- [ ] **Step 7: Commit, push, open the PR**

```bash
git rm -q Assets/Scripts/Editor/.gitkeep Assets/Data/Levels/.gitkeep Assets/Data/Tuning/.gitkeep
git add Assets/Scripts/Editor Assets/Data Assets/Tests/EditMode/TestAssets.cs Assets/Tests/EditMode/TestAssets.cs.meta Assets/Tests/EditMode/LevelAssetTests.cs Assets/Tests/EditMode/LevelAssetTests.cs.meta
git commit -m "feat(level): seed the tuning and the seven level assets from the GDD"
git push -u origin feat/level-assets
```

---

### Task 8: Balance simulator — branch `test/balance-sim`

**Files:**
- Create: `Assets/Tests/EditMode/Balance/RiderInput.cs`, `IRiderPolicy.cs`, `RiderPolicies.cs`, `SimResult.cs`, `BalanceSim.cs`
- Test: `Assets/Tests/EditMode/Balance/BalanceTests.cs`
- Modify: `Docs/development_plan.md` §6 (record the simulator's results)

**Interfaces:**
- Consumes: everything from tasks 1–7, including `TestAssets.Levels()` and `TestAssets.Tuning()`.
- Produces:

```csharp
namespace ItRained.Tests.Balance
{
    public struct RiderInput
    {
        public bool Throttle;
        public bool Brake;
        public float Steer;             // −1 (toward the curb) … +1 (outward)
        public bool HoldRaincoat;
    }

    public interface IRiderPolicy
    {
        RiderInput Decide(BikeMotion bike, WeatherMachine weather, RaincoatChange raincoat);
    }

    public sealed class SimResult
    {
        public RunOutcome Outcome;
        public float TimeLeft;
        public float Wetness;
        public float Embarrassment;
        public int Stars;
    }

    public static class BalanceSim
    {
        public static SimResult Run(LevelConfig level, GameTuning tuning, IRiderPolicy policy, int seed,
            bool ignoreLimits = false, float dt = 0.05f);
    }

    public static class RiderPolicies
    {
        public static readonly IRiderPolicy MiddleLaneNoStops;   // lane 1, full throttle, never touches the coat
        public static readonly IRiderPolicy OuterLaneNoStops;    // lane 2, full throttle, never touches the coat
        public static readonly IRiderPolicy Careful;             // see step 4
    }
}
```

- [ ] **Step 1: Branch** — `git switch master && git pull --ff-only && git switch -c test/balance-sim`

- [ ] **Step 2: Write the failing tests** — `Assets/Tests/EditMode/Balance/BalanceTests.cs`

```csharp
using System.Linq;
using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests.Balance
{
    [Category("Balance")]
    public sealed class BalanceTests
    {
        private static readonly int[] Seeds = Enumerable.Range(1, 20).ToArray();

        [Test]
        public void MiddleLaneNoStops_IsLateFromLevel3()   // GDD §6, on time alone
        {
            foreach (var level in TestAssets.Levels().Where(level => level.Number >= 3))
            {
                var outcomes = Seeds.Select(seed =>
                    BalanceSim.Run(level, TestAssets.Tuning(), RiderPolicies.MiddleLaneNoStops, seed, ignoreLimits: true).Outcome);
                Assert.That(outcomes, Has.None.EqualTo(RunOutcome.Won), $"Level {level.Number}");
            }
        }

        [Test]
        public void ACarefulRider_WinsEveryLevelOnMostSeeds()
        {
            foreach (var level in TestAssets.Levels())
            {
                int wins = Seeds.Count(seed =>
                    BalanceSim.Run(level, TestAssets.Tuning(), RiderPolicies.Careful, seed).Outcome == RunOutcome.Won);
                Assert.That(wins, Is.GreaterThanOrEqualTo(12), $"Level {level.Number}: {wins} of 20");
            }
        }

        [Test, Explicit("Writes Logs/balance-report.md; run on demand")]
        public void WriteReport()
        {
            // For each level × {Careful, OuterLaneNoStops, MiddleLaneNoStops} × Seeds: win rate,
            // mean time left, mean wetness, mean embarrassment, mean stars — one Markdown table.
        }
    }
}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `unity test . --mode EditMode --filter ItRained.Tests.Balance --output Logs/test-results-editmode.xml`
Expected: non-zero exit; `error CS0246` for `BalanceSim` and `RiderPolicies`.

- [ ] **Step 4: Implement the simulator and the policies**

`BalanceSim.Run` builds `BikeMotion(tuning.Bike)` in lane 0, `WeatherMachine(level.Weather, level.Weather.FixedSeed ? level.Weather.Seed : seed)`, `RaincoatChange(tuning.Raincoat)`, `StatusMeter(tuning.Status, ignoreLimits ? float.MaxValue : level.WetLimit, ignoreLimits ? float.MaxValue : level.EmbarrassmentLimit)` and `LevelRun(level.Distance, level.TimeLimit, tuning.Stars)`, then repeats until the outcome is decided, in this order:

```text
input = policy.Decide(bike, weather, raincoat)
raincoat.Tick(dt, input.HoldRaincoat, RaincoatChange.CanChange(bike))
bike.IsLocked = raincoat.IsChanging
bike.Tick(dt, input.Throttle, input.Brake, input.Steer)
weather.Tick(dt)
status.Tick(dt, weather.Level, bike.Speed, raincoat.IsWorn)
run.Tick(dt, bike.Distance, status)
```

`Careful` wants the coat when a warning thunders, or when it is raining at `Rain` or `Downpour`. While `IsWorn` differs from what it wants, it steers toward lane position 0 at full speed, brakes once `Lane == 0`, and holds E once `CanChange` is true; it keeps holding while `IsChanging`; otherwise it steers back to lane position 2 at full throttle. Every policy steers with `Steer = clamp(3 × (target − LanePosition), −1, 1)`, and 0 within 0.05 of the target. Implement `WriteReport` to write the table described in its comment.

- [ ] **Step 5: Run the tests and record the findings**

Run: `unity test . --mode EditMode --filter ItRained.Tests.Balance --output Logs/test-results-editmode.xml`, then the explicit report: `unity test . --mode EditMode --filter ItRained.Tests.Balance.BalanceTests.WriteReport --output Logs/test-results-balance.xml`
Expected: the simulator runs; `MiddleLaneNoStops_IsLateFromLevel3` fails for levels 3 and 4 (development plan §6.1), and `ACarefulRider_WinsEveryLevelOnMostSeeds` may fail for levels 5–7 (§6.2). These are design findings, not code bugs: do not tune numbers in this PR. Copy `Logs/balance-report.md` into the PR description and development plan §6, then mark each failing test `[Ignore("<level>: <finding> — development_plan.md §6")]` so the suite stays green until the designer retunes the levels in task 3.3.

- [ ] **Step 6: Run the whole suite**

Run: `unity test . --mode EditMode --output Logs/test-results-editmode.xml`
Expected: exit code 0, `failed="0"` (ignored balance tests are reported as skipped).

- [ ] **Step 7: Commit, push, open the PR**

```bash
git add Assets/Tests/EditMode/Balance Assets/Tests/EditMode/Balance.meta Docs/development_plan.md
git commit -m "test(tests): add a balance simulator for the seven levels"
git push -u origin test/balance-sim
```
