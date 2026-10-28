# Phase 2 — Vertical Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Level 1 at final quality running in the browser — Saigon street, hands and mirror, readable weather, the GDD's HUD, audio, game feel, the in-level tutorial — passing Gate 2 (at least 30 FPS in the worst case on a mid-range laptop, download within budget), plus CI that runs the tests on every pull request.

**Architecture:** The greybox prefabs of Phase 1 are replaced in place (same prefab names and components), so `GameManager` and the rules do not change. New logic stays in plain C# with EditMode tests: the audio mix (`AudioMix`), the tutorial hints (`HintSequencer`), the HUD's formatting (`HudFormat`). Art follows one style brief and one set of budgets; every heavy element has a Low-quality fallback decided now, not after Gate 2 fails.

**Tech Stack:** Unity 6000.4.7f1, URP (Mobile renderer for Web), Shader Graph, Particle System, uGUI + TextMeshPro, AudioSource (no AudioMixer effects on the Web), GitHub Actions with GameCI, Unity CLI.

**Spec:** [`Docs/GDD.md`](../GDD.md) §4, §7, §8, §9; [`Docs/development_plan.md`](../development_plan.md) Phase 2 and Gate 2.

## Global Constraints

- Starts after Gate 1 is passed and tagged `v0.1.0-prototype`.
- Budgets (checked in task 10): visible triangles ≤ 150 k; draw calls (SRP batches) ≤ 150; rain particles ≤ 3,000; textures — one 256 × 256 colour-palette texture for props, UI atlas ≤ 1024 × 1024, no other texture above 512; audio — music streamed Vorbis quality 0.5, loops compressed-in-memory Vorbis, short SFX ADPCM, all 3D sounds mono; slice download ≤ 20 MB, game ≤ 30 MB.
- Low quality level: rain particles halved, visor droplets off, mirror renders every other frame, shadow distance 30 m (High: 60 m). Both are `QualityProfile` assets (`Data/Tuning/QualityHigh.asset`, `QualityLow.asset`), exist from task 4 on and are tested at Gate 2.
- Every number in this plan is a default in a settings asset (development plan §3.1): visuals in `WeatherLook`, camera feel and shake in `CameraTuning`, the mix in `AudioMix`, quality in `QualityProfile`, hints in `TutorialHints`, copy in `GameTextTable`. The seeder creates missing assets with these defaults; code holds no such constants.
- Art: low-poly, flat colours from the palette texture, no normal maps; every bought or downloaded asset is listed with its licence in `Docs/art_direction.md` and lives under `Assets/ThirdParty/<Pack>/` until copied into our folders.
- Audio and art sources go in `RawAssets/` (Git LFS); exported files go in `Assets/`.
- All scene and prefab edits go through the connected Editor (`unity_conventions.md` §4).
- Player-facing copy: GDD lines verbatim; new lines are drafts marked in `GameText` with `// draft` until the designer approves them.

## Review Focus

1. **Audio before the first click:** browsers block audio until the user interacts; the first sound must wait for a click or key on the title (or the level intro in this phase). Test: `AudioUnlockTests.NothingPlaysBeforeTheFirstInput` (task 6).
2. **Music ducking stuck low** when a downpour ends during a pause or a restart. Test: `AudioMixTests.Restart_RestoresTheMusic` (task 6).
3. **Hints repeating or appearing out of order** after a restart or when the player does the action before the hint. Test: `HintSequencerTests.ADoneStepIsNeverShownAgain` (task 8).
4. **HUD text allocating every frame** (garbage collection stutter on the Web). Test: `HudFormatTests.FormattingAllocatesNothing` (task 5) with `Is.Not.AllocatingGCMemory()`.
5. **Mirror and weather on Low quality** silently left at High cost. Check: the Gate 2 measurement (task 10) runs on both quality levels.

---

## File Structure

| File | Responsibility |
|---|---|
| `Docs/art_direction.md` | Style brief, palette, budgets, asset list with sources and licences |
| `Assets/Art/Textures/Palette.png` | The 256 × 256 colour palette every prop samples |
| `Assets/Art/Models/Street/*`, `Prefabs/Environment/Segment{A,B,C,D}.prefab` | Four modular 50 m street segments |
| `Assets/Art/Models/Bike/*`, `Prefabs/Player/Bike.prefab` | Handlebar, hands, speedometer, two side mirrors, raincoat sleeves |
| `Assets/Art/Shaders/WetRoad.shadergraph`, `VisorDrops.shadergraph` | Wet road; droplets overlay |
| `Assets/Art/VFX/Rain.prefab`, `Splash.prefab`, `Lightning.prefab` | Weather effects |
| `Runtime/Weather/WeatherVisuals.cs` | Replaces `WeatherGreybox`: applies `WeatherLook` to final visuals |
| `Runtime/UI/Hud.cs`, `HudFormat.cs`, `Prefabs/UI/Hud.prefab` | Final HUD; allocation-free text |
| `Runtime/Audio/AudioMix.cs`, `AudioDirector.cs`, `AudioUnlock.cs` | Volume rules; applies them; waits for the first input |
| `Runtime/Cameras/CameraShake.cs` | Crash shake |
| `Runtime/UI/HintSequencer.cs`, `HintBar.cs` | Level 1 tutorial hints |
| `Assets/Scripts/Editor/BuildScript.cs` | `BuildWeb()` for CI and the menu |
| `.github/workflows/tests.yml` | EditMode and PlayMode tests on every pull request |

---

### Task 1: Art direction — branch `docs/art-direction`

- [ ] **Step 1:** Collect 20–30 reference photos of District 1, 3 and Bình Thạnh streets in the rainy season (tube houses, Vietnamese shop signs, tangled power lines, tarpaulin awnings, sidewalk cafés, people sheltering, ride-hailing raincoats) — links only, no copyrighted images in the repo.
- [ ] **Step 2:** Write `Docs/art_direction.md` with the skill `create-game-assets` (art-direction brief template): one-paragraph style statement; the palette (≤ 32 colours: buildings, signs, road, sky for clear / overcast / storm, raincoat blue and yellow); lighting for the five times of day; triangle and texture budgets from the Global Constraints; the asset list (street kit ~25 pieces, 3 vehicles, bike and hands, props, UI icons) with source (made, bought, CC0) and licence per item.
- [ ] **Step 3:** Make `Palette.png` (256 × 256, 8 × 8 px swatches) and one greybox-to-final test piece (a tube house) to approve the look in the scene.
- [ ] **Step 4:** Commit and PR — `docs(art): add the art direction brief and palette`. Done when the user approves the brief and the test piece.

### Task 2: Street segments — branch `feat/street-segments`

- [ ] **Step 1:** Build the street kit (tube houses 4 m wide in 3 heights, awnings, signs, poles and wires, café stools, carts, trees) in Blender → `RawAssets/Street/*.blend`, export FBX → `Assets/Art/Models/Street/` (scale 1, Y up, no materials; one shared `Palette` material).
- [ ] **Step 2:** Assemble `SegmentA–D.prefab` (50 m each, the curb at x = 4.6, decoration on the `Decoration` layer), each ≤ 25 k triangles; mark static-looking parts with GPU instancing on the material.
- [ ] **Step 3:** Point `StreetTreadmill` at the four prefabs (shuffled with the level seed so the sequence repeats per seed).
- [ ] **Step 4:** Check: ride level 1 at 16 m/s — no visible seam or repeated pair within 200 m; Frame Debugger: one SRP batch per material per segment.
- [ ] **Step 5:** Commit and PR — `feat(art): build four Saigon street segments`.

### Task 3: First-person bike — branch `feat/first-person-bike`

- [ ] **Step 1:** Model the handlebar, two hands in gloves, a round speedometer, a mirror on a stalk and raincoat sleeves (blue and yellow variants) → `RawAssets/Bike/`, export to `Assets/Art/Models/Bike/`.
- [ ] **Step 2:** Animate with an Animator (skill `unity-animation`): `Idle`, `Throttle` (development plan §0: while W is held the right hand and the throttle grip twist back toward the rider, up to 25°, easing in over 0.15 s and springing back over 0.1 s on release; blend by throttle 0–1), `Brake`, `CoatOn` (4 s) and `CoatOff` (2 s) driven by `RaincoatChange.Progress` through a `Progress` float parameter, so the animation always matches the bar.
- [ ] **Step 3:** Speedometer: needle angle = km/h × 3.6° (0–70 km/h dial), a small TMP label with metres left. Two side mirrors on stalks at the handlebar ends (development plan §0): each mirror mesh samples its half of `MirrorRT` with U flipped — left half outer lanes, right half curb side.
- [ ] **Step 4:** Sleeves visible exactly when `RaincoatChange.IsWorn` (blend in over the last 0.5 s of `CoatOn`).
- [ ] **Step 5:** Check: the mirror is readable at 16 m/s (a bus behind is recognisable); hands never clip the camera at FOV 72°.
- [ ] **Step 6:** Commit and PR — `feat(bike): add the first-person handlebar, hands, mirror and raincoat sleeves`.

### Task 4: Weather visuals — branch `feat/weather-visuals`

**Interfaces:** `WeatherVisuals : MonoBehaviour { void Apply(WeatherMachine machine, float speed, QualityProfile quality); }` with `QualityProfile : ScriptableObject { float RainShare; bool VisorDrops; int MirrorEveryFrames; float ShadowDistance; }`; wet-road, visor-drop and lightning values are new fields of `WeatherLook`, and it keeps `WeatherLook` (Phase 1) as the single source of numbers.

- [ ] **Step 1: Rain** (`Rain.prefab`): stretched billboards, length scale 0.02 + speed × 0.01, max particles 3000 (High) / 1500 (Low), emission from `WeatherLook.RainPerSecond`, parented to the camera.
- [ ] **Step 2: Wet road** (`WetRoad.shadergraph`, URP Lit): smoothness 0.2 dry → 0.85 wet, darker albedo × 0.7, driven by a global `_Wetness` (0–1) that rises over 5 s of rain and dries over 20 s after it stops.
- [ ] **Step 3: Visor drops** (`VisorDrops.shadergraph` on a full-screen UI `RawImage`): a scrolling droplet texture, alpha 0 → 0.6 with rain level; streaks slide faster with speed; disabled on Low.
- [ ] **Step 4: Sky, fog, lightning:** sky colour and fog colour lerp from the palette's clear to storm colours by `Darkness`; `Lightning.prefab` flashes the directional light to 3× for 0.1 s on thundering warnings, thunder sound 0.5–2 s later (task 6).
- [ ] **Step 5: Splashes** (`Splash.prefab`): small bursts at the wheels of nearby vehicles while `_Wetness > 0.5`, pooled, ≤ 200 particles.
- [ ] **Step 6:** Check on both tiers: warning, rain and lingering clouds read at a glance; the Frame Debugger shows the droplet pass absent on Low.
- [ ] **Step 7:** Commit and PR — `feat(vfx): add rain, wet road, visor drops, lightning and splashes`.

### Task 5: Final HUD — branch `feat/hud`

**Interfaces:**

```csharp
namespace ItRained.UI
{
    public static class HudFormat
    {
        public static void Time(TMP_Text label, float seconds, SessionTuning session);   // "1:05"; red (palette) under session.TimeWarning (15 s)
        public static void Speed(TMP_Text label, float metresPerSecond);       // km/h, whole number
        public static void Distance(TMP_Text label, float metresLeft);         // "350 m"
    }
    public sealed class Hud : MonoBehaviour
    {
        public void Bind(GameManager game);   // subscribes to weather, raincoat and status events; polls time, speed, distance each frame
    }
}
```

Layout (GDD §7; anchors for a 16:9 reference 1920 × 1080, `CanvasScaler` scale-with-screen-size, match 0.5):

| Anchor | Element |
|---|---|
| Top left | Level title; time left (red under 15 s) |
| Top right | Weather icon (clear / drizzle / rain / downpour); storm icon blinking 2 Hz during a warning |
| Bottom left | Wetness and embarrassment bars with a red mark at each level limit; raincoat icon next to embarrassment when worn |
| Bottom centre | Hint line |
| Bottom right | km/h and metres left (also on the 3D speedometer) |
| Centre | Raincoat progress ring; 3-2-1 countdown |

- [ ] **Step 1: Write the failing tests** — `HudFormatTests`: `Time_ShowsMinutesAndSeconds` (65 → "1:05"), `Time_TurnsRedUnder15Seconds`, `Speed_IsKilometresPerHour` (16 m/s → "58"), `FormattingAllocatesNothing` (`Assert.That(() => HudFormat.Time(label, 42f), Is.Not.AllocatingGCMemory())`).
- [ ] **Step 2:** Run to verify they fail; implement with `TMP_Text.SetText("{0}:{1:00}", …)`; build `Hud.prefab` in the Editor; remove `DebugHud` from the scene (keep the prefab behind a debug key, F1).
- [ ] **Step 3:** Run the tests; check at 1280 × 720, 1920 × 1080 and 2560 × 1080 that nothing overlaps the mirror or leaves the screen.
- [ ] **Step 4:** Commit and PR — `feat(hud): add the final HUD`.

### Task 6: Core audio — branch `feat/audio-core`

**Interfaces:**

```csharp
namespace ItRained.Audio
{
    public struct MixState { public WeatherLevel Weather; public bool Paused; public float TrafficDensity; }
    public struct MixLevels { public float Rain; public float Music; public float Traffic; }   // 0–1 target volumes

    [CreateAssetMenu(menuName = "It Rained/Audio Mix")]
    public sealed class AudioMix : ScriptableObject   // Data/Audio/AudioMix.asset
    {
        public float RainVolume(WeatherLevel level);     // Clear 0, Drizzle 0.3, Rain 0.6, Downpour 1.0
        public float Music { get; }                      // 0.7
        public float MusicInRain { get; }                // 0.4
        public float MusicInDownpour { get; }            // 0.25
        public float MusicPaused { get; }                // 0.35
        public float TrafficBase { get; }                // 0.2
        public float TrafficPerDensity { get; }          // 0.25 per vehicle/s (density 2.0 → 0.7)
        public float FadeSpeed { get; }                  // 1 volume per second
        public MixLevels Evaluate(MixState state);
    }
    public sealed class AudioDirector : MonoBehaviour { public void Tick(float unscaledDt, MixState state); }   // moves each source toward its target at AudioMix.FadeSpeed
    public sealed class AudioUnlock : MonoBehaviour { public bool IsUnlocked { get; } }                   // true after the first click or key
}
```

Clips (sources in `RawAssets/Audio/`, CC0 or recorded; list them in `Docs/art_direction.md`): rain loops ×3 intensities, thunder ×3, traffic bed loop, horns ×4, crash ×2, raincoat rustle (4 s and 2 s), music loop, the boss's phone ring.

- [ ] **Step 1: Write the failing tests** — `AudioMixTests`: `RainFollowsTheWeather`, `MusicDucksUnderHeavyRain`, `Restart_RestoresTheMusic` (Downpour → Clear state gives music 0.7), `PauseLowersTheMusic`; `AudioUnlockTests.NothingPlaysBeforeTheFirstInput` (PlayMode).
- [ ] **Step 2:** Implement; thunder plays 0.5–2 s after the lightning; rustle plays during a raincoat change and stops on release; horns from vehicles closing in (Phase 1 task 6).
- [ ] **Step 3:** Check in a Web build: silence until the first key, then the mix behaves as the rules say.
- [ ] **Step 4:** Commit and PR — `feat(audio): add rain, thunder, traffic and music with ducking`.

### Task 7: Game feel — branch `feat/game-feel`

Defaults (skill `game-feel`), all new fields of `CameraTuning` so they are tuned in the Inspector: crash — camera shake 0.3 s, amplitude 0.12 m decaying, 25 Hz noise; red flash alpha 0.5 → 0 over 0.4 s; FOV eases with 0.5 s smoothing; lane tilt eases in 0.15 s, out 0.25 s; a soft thump and 40 ms of controller-free hit pause on crash; raincoat completion — a short rustle stop and the sleeves snap in.

- [ ] **Step 1:** `CameraShake` reading `CameraTuning`, with a test `CameraShakeTests.DiesOutAfterTheShakeTime` (default tuning: offset magnitude 0 after 0.3 s).
- [ ] **Step 2:** Tune with two testers; record before/after notes in the PR.
- [ ] **Step 3:** Commit and PR — `feat(camera): add crash shake and eased FOV and tilt`.

### Task 8: Level 1 tutorial hints — branch `feat/tutorial-hints`

**Interfaces:**

```csharp
namespace ItRained.UI
{
    public enum HintStep { Throttle, ChangeLane, PullOver, HoldRaincoat, BackToSpeed, Done }

    [CreateAssetMenu(menuName = "It Rained/Tutorial Hints")]
    public sealed class TutorialHints : ScriptableObject   // Data/Text/TutorialHints.asset
    {
        public float ThrottleDoneSpeed { get; }        // 3 m/s
        public int OutwardDoneLane { get; }            // 1
        public float FadeTime { get; }                 // 0.2 s
        public string TextFor(HintStep step, GameTextTable text);   // hint lines live in GameTextTable
    }

    public sealed class HintSequencer
    {
        public HintSequencer(TutorialHints hints, GameTextTable text);
        public HintStep Current { get; }
        public string Text { get; }                    // the line for Current, "" when Done
        public void Tick(BikeMotion bike, WeatherMachine weather, RaincoatChange raincoat);
    }
}
```

Steps and copy — the defaults of `TutorialHints` and `GameTextTable` (GDD §7; lines other than PullOver are drafts):

| Step | Shown when | Text | Done when |
|---|---|---|---|
| Throttle | level start | "Giữ W để chạy" | speed > 3 m/s |
| ChangeLane | after Throttle | "Giữ A để ra làn ngoài, nhanh hơn" | lane ≥ 1 |
| PullOver | first warning or rain | "Mưa rồi! Tấp vào lề (D)" | at the curb and stopped |
| HoldRaincoat | at the curb, stopped, coat off | "Giữ E để mặc áo mưa" | coat worn |
| BackToSpeed | coat worn | "Nhìn gương trái trước khi ra làn ngoài" | lane ≥ 1 |

- [ ] **Step 1: Write the failing tests** — `HintSequencerTests`: one test per row (shown when, done when), `ADoneStepIsNeverShownAgain`, `DoingTheActionEarly_SkipsTheStep` (already in lane 1 before the ChangeLane hint).
- [ ] **Step 2:** Implement; `HintBar` fades text in 0.2 s; hints run only on level 1.
- [ ] **Step 3:** Check with one new player: finishes level 1 without outside help.
- [ ] **Step 4:** Commit and PR — `feat(ui): guide level 1 with contextual hints`.

### Task 9: Tests in CI — branch `ci/unity-tests`

**Files:** `.github/workflows/tests.yml`, `Assets/Scripts/Editor/BuildScript.cs`.

- [ ] **Step 1:** Repository secrets: `UNITY_LICENSE` (contents of the `.ulf` licence file), `UNITY_EMAIL`, `UNITY_PASSWORD` (GameCI activation guide).
- [ ] **Step 2:** Workflow on `pull_request` and pushes to `master`: checkout with LFS off for `RawAssets/` (`lfs: false`), cache `Library/` keyed by `Packages/packages-lock.json` and `ProjectSettings/ProjectVersion.txt`, run `game-ci/unity-test-runner@v4` with `testMode: all` and `unityVersion: 6000.4.7f1`, upload the results artifact.
- [ ] **Step 3:** `BuildScript.BuildWeb()` (`[MenuItem("It Rained/Build/Web")]`, also `-executeMethod`): builds the scenes enabled in Build Settings to `Builds/Web`, honours `-buildOutput`, throws when `BuildReport.summary.result != Succeeded` (skill `unity-build-pipeline`). Check locally: `unity build . --target WebGL --execute-method ItRained.EditorTools.BuildScript.BuildWeb`.
- [ ] **Step 4:** Open the PR with a deliberately failing test commit first, confirm the check goes red, drop it, confirm green. Add the **Tests** check to the `master` ruleset.
- [ ] **Step 5:** PR title — `ci(ci): run Unity tests on every pull request`.

### Task 10: Web performance and Gate 2 — branch `perf/web-slice`

- [ ] **Step 1: Measure** — development Web build with the Profiler connected (skill `optimize-web`), on the reference laptop (integrated graphics, Chrome): level 1 with `TrafficSettings.Density` forced to 2.0 and a forced downpour, 60 s, on High and on Low. Record average and 1 % low FPS, SRP batches, triangles, GC allocations per frame, download size.
- [ ] **Step 2: Fix in this order until the gate passes** — draw calls (material sharing, instancing), particles, mirror refresh and culling, shadow distance, texture sizes, then code hot spots found in the Profiler.
- [ ] **Step 3: Gate 2** — pass when the worst case holds ≥ 30 FPS and normal play ≥ 60 FPS on High (or on Low with High still ≥ 30), and the slice download ≤ 20 MB. Record the table in `Docs/development_plan.md` and tag `v0.2.0-slice`.
- [ ] **Step 4:** Commit and PR — `perf(vfx): meet the Gate 2 frame budget on the Web`.
