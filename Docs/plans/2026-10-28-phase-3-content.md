# Phase 3 — Content Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The whole game: title, level select, intro, results and pause screens; saved stars and unlocks; all seven levels tuned; five times of day; final traffic and street life; settings — feature complete for Phase 4's balance pass.

**Architecture:** Screens are uGUI prefabs driven by a `ScreenFlow` stack that sits above `SessionFlow` (Phase 1). Progress and settings are one versioned JSON document in `PlayerPrefs` behind `ProgressStore`. Level tuning stays in the `LevelConfig` assets, checked by the balance simulator; times of day are `LightingPreset` ScriptableObjects referenced by each level.

**Tech Stack:** Unity 6000.4.7f1, uGUI + TextMeshPro, `PlayerPrefs` (IndexedDB on the Web), JsonUtility, URP Volumes, Unity Test Framework.

**Spec:** [`Docs/GDD.md`](../GDD.md) §5.6, §6, §7, §8; [`Docs/development_plan.md`](../development_plan.md) Phase 3 and §4.3, §6.

## Global Constraints

- Starts after Gate 2 is passed and tagged `v0.2.0-slice`.
- Every screen works from the keyboard alone (arrow keys / W-S to move, Enter to confirm, Esc to go back), with the first button focused when it opens (skill `game-ui-ux`).
- New numbers in this phase (curb riders, horns, lighting, screen timings, default settings) go into the settings assets of development plan §3.1 — `TrafficTuning`, `LightingPreset`, `GameTuning`, `GameTextTable` — never into C# constants.
- Saves: one key, `"progress.v1"`, JSON; `PlayerPrefs.Save()` after every write; unreadable or newer data falls back to defaults without throwing (skill `save-systems`).
- Unlock rule (GDD §5.6): winning level N unlocks level N + 1; the best star count per level is kept.
- New player-facing copy goes into `GameText`, Vietnamese, marked `// draft` until approved.
- Frame budget and download budget of Gate 2 still hold; task 6 re-measures.

## Review Focus

1. **A save from an older or newer version** must load or fall back, never crash. Tests: `ProgressStoreTests.UnknownVersion_FallsBackToDefaults`, `CorruptJson_FallsBackToDefaults` (task 2).
2. **A worse result overwriting a better one** (2 stars after 3). Test: `ProgressStoreTests.BestStarsNeverDecrease` (task 2).
3. **Esc on every screen** — back from level select to title, pause from play, resume from pause; never two screens accepting input. Test: `ScreenFlowTests.OnlyTheTopScreenTakesInput` (task 1).
4. **Next on the last level** (level 7) has nowhere to go. Test: `ScreenFlowTests.NextAfterLevel7_ReturnsToLevelSelect` (task 1).
5. **Time of day not reset on restart** (a night level leaving street lights on in a morning level). Test: `LightingPresetTests.ApplyingAPreset_SetsEveryValue` (task 4).

---

## File Structure

| File | Responsibility |
|---|---|
| `Runtime/UI/ScreenFlow.cs`, `ScreenId.cs` | Screen stack and transitions |
| `Runtime/UI/Screens/{Title,LevelSelect,LevelIntro,Results,Pause,Settings}Screen.cs` + prefabs in `Prefabs/UI/` | One component per screen |
| `Runtime/Save/ProgressData.cs`, `ProgressStore.cs` | Saved document and its storage |
| `Runtime/Core/LightingPreset.cs`, `Assets/Data/Lighting/*.asset` | Time-of-day presets |
| `Runtime/Traffic/CurbStopper.cs` | Riders pulling over to put raincoats on |
| `Runtime/Environment/SidewalkLife.cs` | People sheltering, cafés, carts |
| `Assets/Data/Levels/Level01–07.asset` | Tuned levels |

---

### Task 1: Screens and flow — branch `feat/screen-flow`

**Interfaces:**

```csharp
namespace ItRained.UI
{
    public enum ScreenId { Title, LevelSelect, LevelIntro, Playing, Pause, Results, Settings }

    public sealed class ScreenFlow
    {
        public ScreenId Top { get; }
        public int SelectedLevel { get; }                 // 1–7
        public void Open(ScreenId screen);                // push
        public void Back();                               // pop; from Title does nothing
        public void PlayLevel(int number);                // → LevelIntro → (Enter) Playing
        public void ShowResults();                        // Playing → Results
        public void Next(int unlockedUpTo);               // Results → next level's intro, or LevelSelect after level 7
        public void Retry();                              // Results / Pause → Playing (same level, restart in place)
    }
}
```

Screens (GDD §7): Title (Chơi, Chọn màn, Cài đặt; the first click unlocks audio), Level select (7 tiles: number, title, 0–3 stars, lock icon), Level intro (the intro line, distance, time, wet limit, embarrassment limit; Enter to start), 3-2-1 (from `SessionFlow`), Results (win: stars, time left, both stats; loss: the `GameText` reason; buttons Chơi lại (R), Màn tiếp (Enter, only after a win)), Pause on Esc (Tiếp tục, Chơi lại, Về chọn màn).

- [ ] **Step 1: Write the failing tests** — `ScreenFlowTests`: `StartsOnTheTitle`, `PlayLevel_GoesThroughTheIntro`, `Esc_FromPlaying_Pauses_AndBackResumes`, `OnlyTheTopScreenTakesInput`, `Next_GoesToTheNextLevelsIntro`, `NextAfterLevel7_ReturnsToLevelSelect`, `LockedLevels_CannotBePlayed`.
- [ ] **Step 2:** Run to verify they fail; implement `ScreenFlow`; build the six screen prefabs in the Editor (uGUI, `ui-ugui`), each with a `CanvasGroup` that `ScreenFlow` enables only for `Top`; wire `GameManager` so `Playing` starts or restarts the session.
- [ ] **Step 3:** Run the tests; check the whole flow by keyboard only.
- [ ] **Step 4:** Commit and PR — `feat(ui): add title, level select, intro, results and pause screens`.

### Task 2: Saved progress — branch `feat/save-progress`

**Interfaces:**

```csharp
namespace ItRained.Save
{
    [Serializable] public sealed class ProgressData
    {
        public int version = 1;
        public int[] bestStars = new int[7];   // 0–3 per level
        public int unlockedUpTo = 1;           // highest playable level
        public float musicVolume = 0.8f;
        public float sfxVolume = 1f;
        public bool lowQuality;
    }

    public sealed class ProgressStore
    {
        public const string Key = "progress.v1";
        public ProgressStore(IKeyValueStore store);      // PlayerPrefs in the game, a dictionary in tests
        public ProgressData Data { get; }
        public void RecordWin(int level, int stars);     // keeps the best, unlocks level + 1 (max 7), saves
        public void SaveSettings(float music, float sfx, bool lowQuality);
    }

    public interface IKeyValueStore { string Get(string key); void Set(string key, string value); void Save(); }
}
```

- [ ] **Step 1: Write the failing tests** — `ProgressStoreTests`: `NewPlayer_HasOnlyLevel1`, `Winning_UnlocksTheNextLevel`, `BestStarsNeverDecrease`, `Level7_UnlocksNothingFurther`, `SettingsRoundTrip`, `UnknownVersion_FallsBackToDefaults`, `CorruptJson_FallsBackToDefaults`, `EveryWrite_CallsSave`.
- [ ] **Step 2:** Run to verify they fail; implement with `JsonUtility`; `PlayerPrefsStore : IKeyValueStore`; level select reads `Data`, results call `RecordWin`.
- [ ] **Step 3:** Check in a Web build: win level 1, reload the page — level 2 is unlocked and level 1 shows its stars.
- [ ] **Step 4:** Commit and PR — `feat(save): keep stars, unlocks and settings across sessions`.

### Task 3: The seven levels — branch `feat/levels`

- [x] **Step 1:** Run the balance report (core rules plan task 8) on the current assets; paste it into the PR.
- [x] **Step 2:** Tune the assets (through the Inspector or `LevelSeeder`-style editor code, never by YAML) until the targets hold, re-running the report after each change:
  - GDD §6: riding only the middle lane is late on levels 3–7 (development plan §6.1);
  - a `Careful` rider wins at least 12 of 20 seeds on every level, and at least one seed reaches 3 stars;
  - each level's main pressure is visible in the report (level 2: wetness close to its limit; level 3: embarrassment; level 4: crashes; level 5: downpours; level 6: false alarms; level 7: all).
- [ ] **Step 3:** Pick the fixed seeds of levels 1–2 by watching them (level 1: one long, readable rain).
- [ ] **Step 4:** Write the final intro lines with the designer (`GameText` drafts → approved).
- [x] **Step 5:** Turn the ignored balance tests back on (they must pass now) and update `Docs/development_plan.md` §4.3 and §6 with the final numbers.
- [ ] **Step 6:** Commit and PR — `feat(level): tune the seven levels`.

### Task 4: Times of day — branch `feat/time-of-day`

**Interfaces:** `LightingPreset : ScriptableObject` — sun rotation, sun colour and intensity, ambient colour, fog colour, sky tint, street lights on/off, headlights on/off; `void Apply(Light sun, StreetLights lights)`; `LevelConfig` gains `LightingPreset Lighting`.

| Preset | Levels | Sun elevation | Feel |
|---|---|---|---|
| Morning | 1, 2 | 25°, warm white | fresh, long shadows |
| Noon | 3 | 70°, white | flat, bright |
| Afternoon | 4 | 40°, golden | rush-hour haze |
| Sunset | 5 | 8°, orange | dramatic storm sky |
| Night | 6, 7 | moon 30°, blue | street lights and headlights on |

`WeatherLook` darkness multiplies on top of the preset.

- [ ] **Step 1: Write the failing test** — `LightingPresetTests.ApplyingAPreset_SetsEveryValue` (apply Night then Morning: lights off, sun values equal Morning's).
- [ ] **Step 2:** Implement; make the five assets; street lights are emissive lamp meshes plus at most four real point lights near the player (Web budget).
- [ ] **Step 3:** Check every level's look with the user; Gate 2 numbers still hold at night (task 6 measures).
- [ ] **Step 4:** Commit and PR — `feat(level): add five times of day`.

### Task 5: Final traffic and street life — branch `feat/traffic-content`

- [ ] **Step 1: Vehicles** — final motorbike (3 colour variants, some riders in ride-hailing green raincoats when it rains), taxi/car, bus models in the palette style (≤ 3 k, 5 k, 8 k triangles), replacing the greybox prefabs in place.
- [ ] **Step 2: Curb riders** (`CurbStopper`, GDD §8; the numbers are new `TrafficTuning` fields, development plan §3.1): when rain starts, each lane-0 motorbike within 80 m ahead pulls over with probability 0.3, stops 5–8 s to put a raincoat on, then rejoins — they are real obstacles in lane 0. Test: `CurbStopperTests.PullsOverOnlyWhenRainStarts`, `StopsBetween5And8Seconds`.
- [ ] **Step 3: Horns** when a vehicle closes in on the player faster than 3 m/s within 8 m; at most one horn per vehicle per 4 s.
- [ ] **Step 4: Street life** (`SidewalkLife`): people under awnings (more when raining), café stools, carts — instanced, on the `Decoration` layer, ≤ 30 animated figures visible.
- [ ] **Step 5:** Commit and PR — `feat(traffic): final vehicles, curb riders, horns and street life`.

### Task 6: Settings and budget check — branch `feat/settings`

- [ ] **Step 1:** Settings screen: music volume, effects volume, quality (Cao / Thấp); saved through `ProgressStore.SaveSettings`; applied at startup.
- [ ] **Step 2:** Re-run the Gate 2 measurement (Phase 2 task 10) on level 7 at night in a downpour; fix regressions before closing the phase.
- [ ] **Step 3:** Commit and PR — `feat(ui): add volume and quality settings`.
