# Development Plan — It rained this afternoon

> Status (2026-11-22): **Phase 3 built; Phase 4 next.** Phases 0–2 are done and Gate 2 passed (`v0.2.0-slice`);
> Phase 3 is built and merged (PRs #42–#70: the four bikes with their engines and colours, camera control and the release workflow came after), see "Phase 3 status" under its task table. Each phase has its own
> implementation plan — see [`plans/README.md`](plans/README.md).
> Source: [`GDD.md`](GDD.md). Its three diagrams — the decision tree (§3), the 9-script architecture (§9) and the
> 5-phase roadmap (§10) — were lost when the GDD was exported to Markdown; sections 1, 2 and 4 rebuild them from the
> GDD's text. Replace them if the originals differ.
> Estimates assume one part-time developer (about 12 hours a week). The GDD's numbers are starting values; section 8
> lists every rule this plan had to assume.

## 0. Changes to the GDD

Decided with the designer after the GDD was written; where the GDD says otherwise, these win.

| Topic | GDD | Now |
|---|---|---|
| Steering (§4) | Discrete: each press of A or D moves exactly one lane | **Racing-game steering:** holding A or D turns the bike (heading up to 20°) and it straightens by itself on release; it moves sideways at speed × sin(heading), so it never snaps to a lane; the lane under the bike's centre sets the top speed (7 / 11 / 16 m/s), and entering a slower lane still slows the bike at 6 m/s² |
| Mirrors (§4, §7, §9) | One mirror on the handlebar at the top edge of the screen | **Two side mirrors** on stalks at both ends of the handlebar, like a real motorbike: the left one shows the outer lanes behind, the right one the curb side; one rear camera and one 320×160 RenderTexture feed both |
| Hands (§4) | Two hands holding the throttle | Kept, with the speedometer; **holding W twists the right-hand throttle grip back toward the rider**, and it springs back on release |
| Fixed seeds (§10) | Levels 1 and 2 use fixed seeds so every playtest sees the same weather | **Only level 2** is fixed; level 1 is random too, with rain spells of 8–35 s, so even the first level has Saigon showers that are sometimes short, sometimes long |
| Raincoat (§3) | Under the raincoat the rider still gets wetter slowly: 8 % of the rain (0.12 / 0.32 / 0.72 per second) | **A worn raincoat blocks all the rain** (designer, 2026-11-12); while putting it on, the share blocked rises with the progress (half-way on, half the rain gets through), and taking it off stays fully covered until the 2 s finish |
| Player's bike (§4, §8, §10) | One motorbike; different bikes and colours left for later | **The player chooses a classic Vietnamese bike** (Dream, Wave, Vision, Cub) **and its body colour** under Chọn xe in the menu: **look and sound only**, every bike rides with the same `BikeTuning`, so balance is unchanged. Each bike is a cockpit prefab (`Prefabs/Player/Cockpit<Bike>`) carrying the `Cockpit` component, a whole bike for the arrival scenes and its own `EngineProfile`; the list and colours live in `Data/Bikes/BikeCatalog.asset`, the choice in `PlayerPrefs` (`bike`, `bike.colour`). Every cockpit shows the same share of the road (`CockpitViewTests`) |
| Arrival (§3, §7) | The level ends the moment the distance is covered | **A fixed destination per level**: on reaching it the game takes over and parks the bike at the curb (`SessionState.Arriving`, `AutoPark`), then a short story scene shows who waits there reacting to how you arrive (dry / wet / still in the coat on a dry day), then the result. Level 1's scene in Phase 2, levels 2–7 in Phase 3 |
| Level numbers (§6) | The §6 table's time and wet limits | **Tuned with the balance simulator (task 3.3, 2026-11-12):** time limits of level 3 100 → 90 s, level 4 120 → 108 s (so riding only the middle lane is late, as §6 asks), level 5 110 → 115 s, level 7 150 → 160 s; wet limits of levels 3 and 4 60 → 70. Weather per level in section 4.3 |
| Street layout (§8) | Tube houses, tangled power wires, low-stool street cafés (the build added a canal and promenade on the left) | **Like the ride reference in every level** (designer, 2026-11-22): shop houses on both sides of the 3-lane road (lanes 3 m, sidewalks kept at 3.1 m for pulling over), each level's theme only in its house styles, trees and colours; no power poles or wires in the ride, only in the menu's street; sidewalk cafés with wooden chairs, round pedestal tables and potted shrubs |
| Title menu backdrop (§8) | (the build) A slow camera glide down level 1's street | **A still shot like the menu reference** (2026-11-22): the menu's own street (`MenuStreetA`/`B`: the shop houses, poles and wires, no curb trees or lamps), the camera fitted on the reference's kerb, vanishing point and poles (1.28 m up in the outer lane, 67° tall, lens shifted so the horizon sits low), and the parked Cub where the reference stands it, drawn 1.84 × real size as the reference draws it against the street (the scale and the still camera confirmed by the designer, 2026-11-22); its light, storm clouds and rain from `Data/Lighting/Menu.asset`, `SkyMenu` and `CloudStorm` |
| Lane speeds (§5.1) | 7 / 11 / 16 m/s (25 / 40 / 58 km/h) | **25 % faster (designer, 2026-12-21): 8.75 / 13.75 / 20 m/s (31 / 50 / 72 km/h)**, with acceleration 3.75, braking 10, coasting 1.25 and slowing into a slower lane 7.5 m/s² scaled alike, the wetness per m/s 3 → 2.4 %, the loss's ride-in 10 m/s, and every level 25 % longer to the nearest 50 m (1,000 / 1,250 / 1,250 / 1,500 / 1,600 / 1,850 / 2,250 m): each level still takes the same seconds, so the weather and raincoat balance holds (`BalanceTests`). The values here and in section 4 before this row are the old scale |
| Speed feel (§4) | FOV 60° → 72° with speed, tilt up to 8° | **FOV 60° → 76°**, a road buzz on the eye growing with the square of the speed (4 mm at top speed), and **speed lines**: white streaks in a ring at the edges of the view from 60 % of the top speed, up to 70 a second (`SpeedLines`, `CameraTuning` Speed feel) |
| Fun Race (new) | — | **Đua Vui, for children** (designer, 2026-12-21, for a volunteer campaign): `Data/Levels/FunRace.asset` (`LevelConfig` Fun Race on), from its button on the title menu or `?volunteer` in the Web address. The bike rides itself; steering is the only control (A/D or arrows, or on the camera: show both hands to start, tilt them to steer, no calibration, fists, brake or raincoat). It can't be lost: no limit or clock ends it, only the finish line, and the clock and wetness still give 1–3 stars. 800 m, about 40–90 s a ride; light traffic ahead, none from behind, drizzle only; level 1's market scene at the end. The result goes back to the start card after 8 s for the next child; Enter or R restarts at once. Its stars are not saved |
| Windows build and visuals (new) | A Web game | **Also a Windows build** for offline play (2026-12-21): `BuildScript.BuildWindows` → `Builds/Windows/ItRained.exe` (Mono, x64). **Its camera mode runs in the game** (2026-12-21, `NativeHandTracker`): the webcam through `WebCamTexture` and MediaPipe's palm detector and hand landmarker on the GPU through Inference Engine (`com.unity.ai.inference` 2.4.1; ONNX from Unity's BlazeHand sample in `Assets/Data/HandTracking/`, fetched by `fetch_hand_tracker.py`, out of Git), giving the same points as the Web tracker (`BlazeHands`); the build writes the models as `.sentis` into the player's `StreamingAssets/HandModels` and leaves the browser tracker's files out. No browser runs **The PC quality level looks richer** (Windows always uses it, the Web only when picked): 4× MSAA, 4096 px shadows over 80 m (was 60 m), bloom (`Settings/PcLook`), and a speed look blended in from 60 % of the top speed (`Settings/SpeedLook`: vignette 0.22 → 0.4, camera motion blur 0.3, chromatic aberration 0.12), both through `QualityProfile`. **The effects follow Disney's principles of animation:** the lean is a spring that swings about 12 % past and settles (follow-through), a crash punches the FOV out 6° and eases back with the shake (exaggeration), the red crash flash fades slow-out, lightning keeps its held strike, then strikes again weaker and glows away over 0.45 s (timing, slow-out), and speed lines fade and taper in and out over their life (slow in and out) |
| Camera steering (camera-control plan §1) | The tilt of the fist-to-fist line steers | **Turning the bar like a real one steers too** (designer, 2026-12-21): the grip pushed toward the camera looks bigger, so ln(right size ÷ left size) steers, 0.08 straight (dead zone) to 0.3 full, outward when the right grip comes forward; tilt and turn both work and the stronger wins. The calibration records the hands' size ratio held straight, so an off-centre camera reads as straight; the Fun Race has no calibration and takes 0. Off with `HandControlTuning` Turn Steering |
| Offline package (new) | — | **The Web game with the camera, without internet** (2026-12-21): `BuildScript.BuildOffline` (It Rained → Build → Offline) writes the Web build into `Builds/Offline/game` and copies `RawAssets/OfflineKit` beside it: `Play.bat` and `Fun Race (kids).bat` start `serve.ps1`, a PowerShell server on http://localhost:8137 (built into Windows; browsers allow the camera on localhost), and open the browser; Unity's loader unpacks the build itself. The hand tracker's model must be fetched first (`RawAssets/HandTracking/fetch_hand_tracker.py`); the build stops without it |

## 1. Summary

The game ships in about 14 part-time weeks: five phases, two go/no-go gates (GDD §10), then release.

| Phase | Weeks | Delivers | Ends with |
|---|---|---|---|
| 0. Foundation | 1 | Repository and rules (done), Vietnamese font, Web build pipeline, trimmed packages | An empty scene running in the browser |
| 1. Prototype | 2–4 | Core rules with tests, greybox street, weather, raincoat, traffic, debug HUD | **Gate 1:** playtesters want to replay |
| 2. Vertical slice | 5–8 | Level 1 at final quality on the Web: street, hands and mirror, weather visuals, HUD, audio | **Gate 2:** at least 30 FPS on the Web |
| 3. Content | 9–11 | 7 levels, menus and screen flow, saving, time of day, traffic and street life | Feature complete |
| 4. Polish & balance | 12–13 | Balance pass with playtests, feel and audio pass, size and speed pass | Release candidate |
| 5. Release | 14 | Hosting on the game's own page, release build, launch checks | `v1.0.0` |

```mermaid
gantt
    title Roadmap (estimate for one part-time developer)
    dateFormat YYYY-MM-DD
    axisFormat %d/%m
    section 0 Foundation
    Setup, font, Web build               :p0, 2026-11-02, 7d
    section 1 Prototype
    Core rules (plain C# and tests)      :p1a, after p0, 7d
    Greybox ride, weather, traffic       :p1b, after p1a, 10d
    Playtest                             :p1c, after p1b, 4d
    Gate 1 - want to replay?             :milestone, g1, after p1c, 0d
    section 2 Vertical slice
    Level 1 at final quality on the Web  :p2, after g1, 28d
    Gate 2 - 30 FPS on the Web?          :milestone, g2, after p2, 0d
    section 3 Content
    7 levels, menus, saving              :p3, after g2, 21d
    section 4 Polish and balance
    Balance, feel, size                  :p4, after p3, 14d
    section 5 Release
    Hosting and launch                   :p5, after p4, 7d
```

Starting on 2 November 2026, Gate 1 falls around 30 November, Gate 2 around 28 December and the release around
7 February 2027. Saigon's rainy season runs May–November (GDD §8), so a launch timed with the first rains of May would
suit the theme.

## 2. Architecture

### 2.1 The nine core scripts

GDD §9 asks for nine core C# scripts, with every level's numbers in ScriptableObjects. Each MonoBehaviour delegates its
rules to a plain C# class (in brackets) so the rules can be tested in EditMode and replayed by a balance simulator.

| # | Script | Job | Reads | Gives |
|---|---|---|---|---|
| 1 | `LevelConfig` (ScriptableObject) | One asset per level: distance, time limit, wet and embarrassment limits, traffic density, weather settings, title, intro line | — | Numbers for every system |
| 2 | `GameManager` (`LevelRun`, `StarRating`) | Level flow: intro → 3-2-1 → play → result; restart, next level, pause | `LevelConfig`, every system | Begin and reset calls, outcome, stars |
| 3 | `BikeController` (`BikeMotion`) | Throttle, brake, free steering, a top speed set by the lane under the bike, crash penalty; locked while the raincoat changes | Input, `GameTuning` | Speed, lane, distance |
| 4 | `WeatherSystem` (`WeatherMachine`) | Clear → warning → rain, with false alarms, intensity changes and rain that stops without warning | `LevelConfig` weather | Weather level, warning, thunder, darkness |
| 5 | `PlayerStatus` (`StatusMeter`) | Wetness and embarrassment from weather, speed and raincoat | Weather level, speed, raincoat | Both stats, limit reached |
| 6 | `RaincoatController` (`RaincoatChange`) | Hold E at the curb, stopped: 4 s to put on, 2 s to take off | Input, lane, speed | Coat worn, progress, bike lock |
| 7 | `TrafficSpawner` | Vehicles ahead, behind and cutting in, from pools, at the level's density | `LevelConfig`, player position | Vehicles |
| 8 | `TrafficVehicle` | Drives in its lane, follows the vehicle ahead, changes lane at random | Lanes, neighbours | Crash with the player |
| 9 | `Hud` | Everything in GDD §7 | All of the above | — |

```mermaid
flowchart LR
    LC[(LevelConfig)]
    GT[(GameTuning)]
    GM[GameManager]
    W[WeatherSystem]
    BC[BikeController]
    PS[PlayerStatus]
    RC[RaincoatController]
    TS[TrafficSpawner]
    TV[TrafficVehicle]
    HUD[Hud]
    LC --> GM
    GT --> BC
    GT --> PS
    GT --> RC
    GM -->|begin / reset| W
    GM -->|begin / reset| BC
    GM -->|begin / reset| TS
    TS --> TV
    TV -->|crash| BC
    W -->|weather level| PS
    BC -->|speed| PS
    BC -->|lane, stopped| RC
    RC -->|coat worn| PS
    RC -->|lock| BC
    PS -->|limit reached| GM
    BC -->|distance| GM
    GM -->|start / end| HUD
    W -.-> HUD
    BC -.-> HUD
    PS -.-> HUD
    RC -.-> HUD
```

Arrows show data, as in the GDD: `PlayerStatus` takes the rain level, the speed and the bike's position; the HUD
reads everything; `GameManager` calls the HUD when a level starts and ends.

### 2.2 Supporting scripts

Outside the nine: `GameTuning` (global bike, status and raincoat numbers), `FirstPersonCamera`, `RearViewMirror`,
`WeatherVisuals`, `StreetTreadmill` (recycles street segments), `AudioDirector`, the screens (`ScreenFlow`, title, level
select, intro, results, pause), `ProgressStore` (stars and unlocks), `GameText` (Vietnamese copy), and the editor tools
`LevelSeeder` and `BuildScript`.

### 2.3 Decisions

1. **Rules in plain C#, Unity as the view.** `Tick(dt)` classes are deterministic, testable in EditMode, and let a
   simulator check balance without playing (pillar 2: losses must come from decisions, not dice).
2. **One gameplay scene for all seven levels**, configured by `LevelConfig`. Restart resets the systems in place —
   one key, no scene reload on the Web (pillar 4).
3. **Street treadmill.** Three or four reusable 50 m segments leapfrog ahead of the player, who really moves along +Z
   (1,800 m at most, far from floating-point trouble).
4. **Traffic collisions in lane space** (lane position and Z extents), not PhysX: deterministic, cheap on the Web,
   testable, and enough for a straight three-lane road with free steering.
5. **Seeded `System.Random` per system;** level 2 uses a fixed seed (GDD §10; level 1 random, section 0).
6. **uGUI + TextMeshPro** for the HUD and menus: the GDD names TextMeshPro, and uGUI is the safe Web choice.
7. **Input System project-wide actions:** a `Ride` map (Throttle, Brake, Steer axis, Raincoat) and a
   `Session` map (Pause, Restart, Next).
8. **Audio mix in code** (`AudioDirector` sets `AudioSource` volumes): the Web player has no audio effects.
9. **Two side mirrors (§0):** one rear camera renders a 320×160 RenderTexture (the GDD §9 budget) without the decoration
   layer; each mirror on the handlebar shows its half with a flipped U, so one render serves both.

## 3. Rules and numbers

Where each GDD rule lives in code. Values in *italics* are not in the GDD; this plan proposes them.

| Rule | Value | Lives in |
|---|---|---|
| Lane max speed (curb, middle, outer) | 7 / 11 / 16 m/s | `GameTuning` bike |
| Slowing when moving into a slower lane | 6 m/s² | `GameTuning` bike |
| Throttle, brake, coast, steering | *3 m/s², 8 m/s², 1 m/s²; steering turns 60°/s up to 20°, straightens at 90°/s, sideways speed = speed × sin(heading)* — outer lane → curb → coat on takes about 7 s, the top of the GDD's 6–7 s | `GameTuning` bike |
| Raincoat | 4 s on, 2 s off, curb lane only, below 0.5 m/s, released key resets | `GameTuning` raincoat |
| Wetness per second (clear, drizzle, rain, downpour) | 0 / 1.5 / 4.0 / 9.0, +4 % per m/s; a worn raincoat blocks all of it, part-way while putting it on | `GameTuning` status, `RaincoatChange.Cover` |
| Embarrassment per second with the raincoat | 3.0 / 0.4 / 0 / 0 | `GameTuning` status |
| Crash | speed × 0.15, 1 s without control, 1 s immunity, red flash | `GameTuning` bike |
| Stars | finish; at least 20 % of the time left; both stats below half their limits | `StarRating` |
| Distance, time, limits, warning time, traffic density per level | GDD §6 table | `LevelConfig` × 7 |
| Clear and rain spell lengths, rain mix, intensity changes | *section 4.3* | `LevelConfig` weather |
| Traffic speed | ahead 30–80 %, behind 105–125 % of the lane max; a random lane change 15 % every 2–5 s | `LevelConfig` traffic (task 1.7) |
| Vehicle lengths | motorbike 2 m, car 4.5 m, bus 10 m | vehicle type assets |
| Camera | eye at 1.3 m, FOV 70° → 82° with speed, tilt up to 8° while steering | `FirstPersonCamera` |

### 3.1 Tuning data — everything editable without code

Every number above and every other knob the game has lives in a ScriptableObject asset under `Assets/Data/`, edited in
the Inspector. Code only reads these assets; it holds no gameplay constants. Values changed in Play mode stay on the
asset, which makes tuning fast — runtime code never writes to them.

| Asset (type) | Path | Holds (defaults) |
|---|---|---|
| `GameTuning` | `Data/Tuning/GameTuning.asset` | **Bike:** acceleration 3, braking 8, coasting 1 m/s²; lane top speeds 7 / 11 / 16 m/s; slowing into a slower lane 6 m/s²; steering 60°/s up to 20°, straightening at 90°/s, lane width 3 m; road edges −0.35 / 2.35; stop speed 0.5 m/s; crash speed × 0.15, 1 s without control, 1 s immunity. **Status:** wetness per second 0 / 1.5 / 4 / 6, +3 % per m/s (2026-11-23: was 9 and 4 %, which soaked a rider who met an unwarned downpour at speed before they could get the coat on) (a worn raincoat blocks all of it); embarrassment under the coat 3 / 0.4 / 0 / 0. **Raincoat:** 4 s on, 2 s off. **Stars:** time share 20 %, stat share 50 %. **Session:** countdown 3 s, timer turns red under 15 s, storm icon blinks at 2 Hz during a warning |
| `LevelConfig` × 7 | `Data/Levels/Level01–07.asset` | Number, title, intro line, distance, time limit, wet and embarrassment limits; **weather** (clear and rain spell lengths, warning time, false-alarm chance, drizzle : rain : downpour mix, intensity-change chance, cloud linger, fixed seed); **traffic** (density in vehicles/s, share from behind, ahead and behind speed ranges, cut-in interval and chance, motorbike : car : bus mix); lighting preset; tutorial on or off |
| `TrafficTuning` | `Data/Traffic/TrafficTuning.asset` | Spawn 120 m ahead and 40 m behind; 8 m clear around a spawn; following gap 6 m; a random lane change 25 % every 2–4 s and densities 1.0 / 1.3 / 1.3 / 2.6 / 1.8 / 2.0 / 2.3 vehicles/s for levels 1–7 (2026-11-23: 15 % every 2–5 s and 0.8 / 1 / 1 / 2 / 1.4 / 1.5 / 1.8 left the mirrors little to do); horn within 8 m when closing faster than 3 m/s, at most every 4 s; curb riders (bare lane-0 motorbikes) pull over with chance 0.3 within 80 m when rain starts, braking and pulling away at 3 m/s², stand 0.2 lane toward the curb and stop 5–8 s; pool warm-up per vehicle type |
| `VehicleType` × 3 | `Data/Traffic/Motorbike, Car, Bus.asset` | Prefab, length 2 / 4.5 / 10 m, width 0.3 / 0.6 / 0.8 lane, horn sound |
| `WeatherLook` | `Data/Weather/WeatherLook.asset` | Rain particles per second per level 0 / 300 / 900 / 2500, cap 3000; sun and ambient at full darkness 0.25 / 0.45; fog 0.002 → 0.02; wet road smoothness 0.2 → 0.85, wets in 5 s, dries in 20 s; visor drops alpha up to 0.6; lightning × 3 for 0.1 s, thunder 0.5–2 s later |
| `CameraTuning` | `Data/Tuning/CameraTuning.asset` | Eye height 1.3 m; FOV 70° → 82° at top speed; tilt up to 8°, smoothing 0.15 s; crash shake 0.3 s, 0.12 m, 25 Hz; red flash alpha 0.5 over 0.4 s; throttle twist up to 25°, 0.15 s in, 0.1 s back; mirror texture 320 × 160; the arrival scenes' shots (story_plan.md §7): lens 50° arriving, 30° on Minh's close-up, 32–50° on a two-shot (speaker and Minh half the frame apart), 60° in a room; arrival camera 5 m up the road, 0.7 m high, 0.5 m off the curb, pushing in 0.6 m; close-up 2.4 m from Minh, 35° off the line, stepping 15° round anyone within 0.5 m of the sight line; two-shot from 2.8 m across and 1.4 m past Minh at 1.6 m, aimed 1.2 m up; a shot more than 1.5 m away is a cut, nearer eases in 0.45 s; 0.5 m kept in front of the facade |
| `AudioMix` | `Data/Audio/AudioMix.asset` | Rain loop volume per level 0 / 0.3 / 0.6 / 1.0; music 0.7, 0.4 in rain, 0.25 in a downpour, 0.35 paused; traffic bed 0.2 + 0.25 × density; engine volume 0.25 idle → 0.55 at top speed (+0.1 on the throttle); a clunk at 0.35 at a gear change; one `EngineProfile` per bike, by `BikeCatalog` id, the first for a bike without one; raincoat rustle 0.6; rain, traffic, engine and rustle × 0.3 while paused; fade speed 1 per second; thunder 0.9, 0.5–2 s after the lightning; horn 0.6, crash 0.9, phone 0.7, UI click 0.6, dialogue blip 0.4 every 3 letters; and every clip |
| `EngineProfile` × 4 | `Data/Audio/DreamEngine, WaveEngine, CubEngine, VisionEngine.asset` | A bike's two engine loops, the rpm they were recorded at and the crossfade between them, its volume next to the others, and its revs. Dream (the class's defaults), a 4-speed single: gears topping out at 0.35 / 0.59 / 0.81 / 1 of the top speed and going back in under 0.8 of that, idle 1,400 rpm, 5,500 rpm at a gear's top speed, 2,600 rpm held on the throttle from a stop, revs moving 9,000 rpm a second at most, loops at 1,400 and 4,000 rpm crossfaded from 1,800 to 2,800 rpm, a gear change dipping the engine to × 0.35 for 0.25 s. Wave: idle 1,500, 6,200 at a gear's top speed, 3,000 from a stop, 12,000 rpm a second, volume × 1.1. Cub: three gears (0.42 / 0.74 / 1), idle 1,200, 4,600, 2,200, 6,500 rpm a second, volume × 0.85. Vision: a CVT, no gears: the throttle holds 5,000 rpm from a stop to 5,800 at top speed, 4,200 × speed off the throttle, idle 1,700, 6,000 rpm a second, volume × 0.8 |
| `HandControlTuning` | `Data/Tuning/HandControlTuning.asset` | Camera control ([`plans/2026-11-12-camera-control.md`](plans/2026-11-12-camera-control.md) §1): steering dead zone 5°, full at 25°, smoothing 0.08 s; fist ≤ 0.35 and open ≥ 0.65 openness, finger ratio 1.0 curled → 1.9 straight; raised 1.5 hand sizes over the grip; a lost hand kept 0.3 s; away after 1 s, grip held 1 s; calibration 1.5 s within 0.15 hand sizes; practice gestures held 0.6 s, steer 0.5 each way; camera 640 × 480, 30 detections a second |
| `QualityProfile` × 2 | `Data/Tuning/QualityHigh, QualityLow.asset` | Rain particle share 1 / 0.5; visor drops on / off; mirror renders every 1 / 2 frames; shadow distance 60 / 30 m |
| `LightingPreset` × 5 | `Data/Lighting/*.asset` | Sun angle, colour and intensity, ambient, fog colour, sky tint, street lights and headlights on or off |
| `GameTextTable` | `Data/Text/GameText.asset` | Every player-facing line: loss messages, hints, menu and HUD labels (GDD lines verbatim, others marked draft) |
| `TutorialHints` | `Data/Text/TutorialHints.asset` | Level 1 hint steps: text key, when shown, when done (speed above 3 m/s, lane 1 or more, …) |
| Input actions | `Assets/InputSystem_Actions.inputactions` | Key bindings |

Rule classes take the relevant settings object as a constructor or method argument, so tests build them with their
defaults and designers change the asset. The editor seeder (core rules plan, task 7) creates any missing asset with
these defaults and never overwrites one that exists.

## 4. Weather

### 4.1 State machine

```mermaid
stateDiagram-v2
    [*] --> Clear
    Clear --> Warning: clear spell ends
    Warning --> Raining: forecast is rain
    Warning --> Clear: false alarm
    Raining --> Raining: intensity change, no warning
    Raining --> Clear: rain stops, no warning, clouds linger
```

A warning darkens the sky for the level's warning time (2–5 s) and thunders when it looks like rain or a downpour. A
false alarm looks like any other warning — thunder included — because the GDD's signs "can be wrong" (pillar 2).
Rain stops at once, but the sky clears over a few seconds: that is the embarrassment trap.

### 4.2 The player's decision (GDD §3, rebuilt)

```mermaid
flowchart TD
    D["Sky darkens (thunder: rain or downpour)"] --> P[Pull over, put the raincoat on]
    D --> K[Keep riding]
    P --> P1["It rains: dry, paid with about 6.5 s"]
    P --> P2["False alarm: time lost, then +3 embarrassment per second while coated"]
    K --> K1["It rains: wet, up to 8.9 per second in a downpour at 16 m/s"]
    K --> K2["False alarm: the bet paid off"]
    S["Rain stops while coated (no warning)"] --> T["Trap: +3 embarrassment per second until the coat is off"]
```

Four outcomes when rain threatens, one trap when it stops; no branch is free.

### 4.3 Weather per level (tuned in task 3.3)

The `LevelConfig` values after task 3.3 (balance simulator, section 6.4); changed values in bold. Every level keeps
short showers (rain spells from 8 s or less, `LevelAssetTests`).

| Level | Clear spells (s) | Rain spells (s) | Warning (s) | False alarms | Drizzle : rain : downpour | Intensity change | Seed |
|---|---|---|---|---|---|---|---|
| 1 Sáng thứ Hai đi làm | 25–35 | 8–35 | 5 | 10 % | 0 : 1 : 0 | 0 % | random |
| 2 Đi phỏng vấn | 15–25 | 8–35 | 4 | 10 % | 1 : 2 : 1 | 10 % | fixed |
| 3 Đi hẹn hò | **15–25** | 4–25 | 4 | 15 % | 3 : 1 : 0 | 20 % | random |
| 4 Giờ tan tầm | **20–30** | 6–30 | 4 | 15 % | 1 : 2 : 1 | 15 % | random |
| 5 Cơn rào bất chợt | **25–35** | **5–35** | 2 | 10 % | 0 : 1 : 2 | 20 % | random |
| 6 Đón người yêu | **25–35** | **8–35** | 3 | 35 % | 1 : 2 : 1 | 15 % | random |
| 7 Bão về | **25–35** | 8–35 | 2 | 25 % | **0 : 1 : 2** | 40 % | random |

Clear spells got longer on levels 3–7: with the 10–20 s spells a careful rider stopped for every cycle and ran out of
time, and the stop-and-take-off after each rain added up past the embarrassment limits. Level 7 has no drizzle: in a
storm the rain changes between rain and downpour, and drizzle (which the careful rider rides through) soaked every run.

Level 1 keeps the gentlest weather (5 s warnings, Rain only, no intensity changes) but its seed is random (section 0).
Rain spells range from a few seconds to half a minute (Saigon showers, GDD §1): a short one stops
before a coat is on and becomes the embarrassment trap, a long one rewards pulling over.

## 5. Phases and tasks

One task = one branch = one pull request, squash-merged ([`CONTRIBUTING.md`](CONTRIBUTING.md)).

### Phase 0 — Foundation (week 1)

| # | Branch | Deliverable | Done when | Skills |
|---|---|---|---|---|
| 0.1 | — (done) | Git flow, hooks, Conventions check, skills, `AGENTS.md`, folders | — | — |
| 0.2 | `chore/vietnamese-font` | TMP font asset from Be Vietnam Pro (SIL OFL) covering Basic Latin, Latin-1, Latin Extended-A/B, combining marks and U+1EA0–U+1EF9; set as the TMP default | "Ướt như chuột lột!", "Quê độ!", "Trễ giờ! Sếp đang gọi điện..." render without boxes in the Editor and in a Web build | `optimize-text-mesh-pro`, `game-ui-ux` |
| 0.3 | `build/web-build` | Web player settings (Brotli with decompression fallback until hosting is chosen, strip engine code, managed stripping High, exceptions explicitly thrown only, soft shadows off on the `Mobile` quality level the Web uses) applied through the connected Editor, and a first build of an empty scene; `BuildScript` comes with CI in task 2.9 | The empty scene runs in Chrome, Edge and Firefox; the size is noted in the PR | `optimize-web`, `unity-build-pipeline` |
| 0.4 | `chore/trim-packages` (done) | Remove unused packages: Visual Scripting, Version Control (`collab-proxy`), Multiplayer Center, AI Navigation | The project opens headless with no compile errors | `unity-package-management` |
| 0.5 | `chore/unity-pipeline` (done) | Add `com.unity.pipeline` 0.9.1-exp.1 so agents can drive the open Editor with `unity command` | Its runtime assemblies compile only in the Editor; the build report in 0.3 confirms nothing else ships | `unity-cli` |

**Baseline (2026-10-30, first Web build of the empty sample scene):** 10.4 MB build — 4.6 MB data, 6.1 MB wasm, Brotli with decompression fallback. Largest items: Unity splash logo 2.7 MB, Be Vietnam Pro Regular atlas 2.0 MB, URP film-grain textures ~2.5 MB, TMP LiberationSans 1.3 MB — all candidates for task 4.3. No `com.unity.pipeline` assembly ships. Runs in the browser from a plain local server (decompression fallback), checked by the user on 2026-10-30.

### Phase 1 — Prototype (weeks 2–4)

Goal: answer "is it fun?" (`prototype-fast`) with greybox shapes — the read-the-sky, pick-a-lane, coat-or-gamble loop.

| # | Branch | Deliverable | Done when | Skills |
|---|---|---|---|---|
| 1.1 | 8 branches, see the plan | Rules and data in plain C#: `GameTuning`, `LevelConfig` × 7, `BikeMotion`, `WeatherMachine`, `StatusMeter`, `RaincoatChange`, `LevelRun`, `StarRating`, balance simulator — [`plans/2026-10-28-prototype-core-rules.md`](plans/2026-10-28-prototype-core-rules.md) | All EditMode tests pass; the balance report is in `Logs/balance-report.md` and its findings are in section 6 | `unity-csharp-scripting`, `unity-scriptableobjects`, `game-ai`, `procedural-gen` |
| 1.2 | `feat/ride-input` | `Ride` and `Ui` action maps: W/↑ throttle; S/↓/Space brake; A/← steer outward; D/→ steer toward the curb (held); hold E raincoat; Esc pause; R restart; Enter next | Every GDD §4 key works in a test scene | `unity-input-system`, `input-systems` |
| 1.3 | `feat/greybox-ride` | `Main.unity` greybox: three lanes and a curb, recycled 50 m segments, `BikeController`, `FirstPersonCamera` (eye 1.3 m, FOV 60° → 72°, tilt up to 8°) | A level's distance can be ridden at 60 FPS in the Editor; steering drifts smoothly and the top speed follows the lane under the bike | `camera-systems`, `physics-tuning`, `level-design` |
| 1.4 | `feat/weather-greybox` | `WeatherSystem` with placeholder visuals: darker sky and fog, rain particles, a thunder sound, lingering clouds | Testers tell warning, rain and clear apart without the debug HUD | `game-ai`, `audio-design` |
| 1.5 | `feat/status-and-raincoat` | `PlayerStatus`, `RaincoatController` (hold E, progress bar), bike lock during the change | The debug HUD shows both stats rising at the GDD §3 rates | `unity-csharp-scripting` |
| 1.6 | `feat/game-loop` | `GameManager`: 3-2-1, timer, distance, win and lose with the GDD messages, stars, R restart, Enter next, Esc pause; debug HUD | A level plays start → result → restart with one key | `game-ui-ux` |
| 1.7 | `feat/traffic-greybox` | `TrafficSpawner`, `TrafficVehicle` (boxes of 2, 4.5 and 10 m), pools, vehicles ahead, behind and cutting in, crash penalty with a red flash; greybox mirror (320×160 RenderTexture, flipped) | No `Instantiate` after warm-up; vehicles from behind are visible only in the mirror; a crash costs time, never the level | `game-ai`, `performance-optimization`, `camera-systems` |
| 1.8 | `docs/playtest-1` | Gate 1 notes: five testers play levels 1–3 twice each | The gate decision is recorded in this file | `prototype-fast` |

**Gate 1 — keep or kill.** Passed when at least 3 of 5 testers replay a level without being asked, and testers who lose
can say why in terms of their own decision. If it fails: at most one week of tuning (warning times, rates, traffic),
then a retest; if it fails again, rethink the core loop before any art.

### Phase 2 — Vertical slice (weeks 5–8)

Goal: level 1 at final quality, running on the Web.

| # | Branch | Deliverable | Done when | Skills |
|---|---|---|---|---|
| 2.1 | `docs/art-direction` | Style brief: low-poly flat colours, sky palette from clear to dark, Saigon references (tube houses, Vietnamese signs, awnings, power lines), triangle and texture budgets, asset list with sources and licences | Brief approved in `Docs/` | `create-game-assets` |
| 2.2 | `feat/street-segments` | 3–4 modular 50 m street segments (houses, signs, awnings, wires, sidewalk cafés) with the decoration on a layer the mirror skips | A level's street shows no repeated seams at 16 m/s | `level-design`, `create-game-assets`, `performance-optimization` |
| 2.3 | `feat/first-person-bike` | Handlebar, hands, speedometer (km/h, distance left), two side mirrors, blue or yellow raincoat sleeves, hand animations: the right hand twists the throttle while W is held, plus raincoat on and off | Matches GDD §4 and §0; both mirrors readable at 16 m/s | `unity-animation`, `camera-systems` |
| 2.4 | `feat/weather-visuals` | Rain streaks (at most 3,000 particles), visor droplets overlay, fog and light following the darkness, wet road, lightning, lingering clouds | The weather reads at a glance; the Low quality level halves particles and drops the droplets | `shader-programming`, `shader-graph-create-custom-node`, `urp-postprocessing`, `performance-optimization` |
| 2.5 | `feat/hud` | HUD per GDD §7: positions, timer red under 15 s, blinking storm icon, threshold markers, raincoat icon, hint line, raincoat progress, 3-2-1 | Every GDD §7 element present; no per-frame allocations | `game-ui-ux`, `ui-ugui`, `optimize-text-mesh-pro` |
| 2.6 | `feat/audio-core` | Rain loop by intensity, thunder, traffic bed by density, horns, crash, raincoat rustle, music that fades under heavy rain; audio starts on the first click | The mix works in a Web build | `audio-design`, `optimize-audio` |
| 2.7 | `feat/game-feel` | Crash shake and red flash, eased FOV and tilt, raincoat progress feedback | Testers call it smooth and nobody reports motion sickness | `game-feel`, `camera-systems` |
| 2.8 | `feat/tutorial-hints` | Level 1 hints: throttle → steer out → "Mưa rồi! Tấp vào lề (D)" → hold E | New players finish level 1 without outside help | `game-ui-ux` |
| 2.9 | `ci/unity-tests` | GitHub Actions running EditMode tests on every PR (GameCI or `unity test`, Unity licence as a repository secret) | A red test blocks the merge | `unity-cli`, `unity-build-pipeline` |
| 2.10 | `perf/web-slice` | Web development build profiled on a mid-range laptop with integrated graphics; fixes | Gate 2's numbers are met | `optimize-web`, `performance-optimization` |

**Gate 2 — Web performance.** Level 1 with level 4's traffic (2.0 vehicles/s) in a downpour runs at no less than
30 FPS on a mid-range laptop with integrated graphics, and at 60 FPS in normal play; the slice downloads in at most
20 MB (the game's budget is 30 MB). If it fails: cut visual cost — droplets, mirror refresh every other frame, particle
count, shadow distance — before starting Phase 3.

**Gate 2 result (2026-11-09): passed.** Web build (14.2 MB) opened with `?stress`: the `StressTest` level, 2.0
vehicles/s and a downpour from the first seconds, in Chrome on a Dell G15 5511 (16 GB). The integrated-graphics case was
measured by setting Chrome to the laptop's Intel UHD GPU (Windows graphics setting "Power saving"). Readings from the
in-game overlay (`PerfOverlay`) after 19–25 s of the 60 s window; the browser caps the frame rate at the screen's 120 Hz.

| GPU | Quality | Average FPS | 1 % low FPS |
|---|---|---|---|
| Intel UHD (integrated) | High | 46 | **35** |
| Intel UHD (integrated) | Low | 120 (screen cap) | 105 |
| NVIDIA (dedicated) | High | 120 (screen cap) | 105–111 |

It passes on the second clause: Low holds 60 FPS and High stays above 30 in the worst case. High on integrated graphics
has little margin (35 against 30); the next lever is shadows, as High draws about 3× Low's triangles in the Editor
(591 k against 199 k, mostly four shadow cascades over 60 m). Per-frame garbage in the build is gone (the street recycler
and the wheel splashes allocated 72 bytes a frame; both now allocate nothing, with a test).

**Re-measured after the reference restyle (2026-11-22).** Web build of `feat/reference-restyle` (21.3 MB to download:
data 14.6, code 6.5; over the slice's 20 MB, inside the game's 30 MB), opened with `?stress` in headless Firefox on
Fedora, Intel UHD (TGL GT1), the Web default Mobile quality, 60 Hz. `PerfOverlay`, 31 s of downpour over three tries
(the rider soaked before the 60 s window filled): average 59 FPS, 1 % low 30. The browser's own frame times over the
same 126 s: 14 frames slower than 33 ms, none slower than 35 ms, so the slow 1 % are single missed refreshes, not
stalls. The title menu (storm clouds, rain, two-sided shadows) holds 60 FPS, 1 % low 58.

### Phase 3 — Content (weeks 9–11)

| # | Branch | Deliverable | Done when | Skills |
|---|---|---|---|---|
| 3.1 | `feat/screen-flow` | Title (Play, Level select, Settings), level select (7 tiles, stars, locks), level intro (one line, distance, time, two limits), 3-2-1, results (stars, time left, both stats, or the funny reason for losing; Retry, Next), pause (Resume, Restart, Level select) | The whole flow works from the keyboard; R and Enter on the results screen | `game-ui-ux`, `ui-ugui` |
| 3.2 | `feat/save-progress` | `ProgressStore`: versioned JSON in `PlayerPrefs` (best stars per level, unlocked level, settings), then `PlayerPrefs.Save()` | Progress survives a browser reload; corrupt data falls back to defaults | `save-systems` |
| 3.3 | `feat/levels` | Levels 1–7 tuned from GDD §6 and section 4.3: intro lines, seeds, traffic mix | Every level is won by the balance simulator and by a tester | `level-design`, `unity-scriptableobjects` |
| 3.4 | `feat/time-of-day` | Five lighting presets (morning, noon, afternoon, sunset, night for levels 6–7), street lights and headlights at night | Each level's time of day reads at a glance | `urp-postprocessing` |
| 3.5 | `feat/traffic-content` | Final motorbike, car and bus models; ride-hailing drivers in uniform raincoats; riders pulling over at the curb to put raincoats on when rain starts (lane-0 obstacles); horns when closing in; splashes after downpours | Behaviour matches GDD §5.4 and §8 | `game-ai`, `create-game-assets` |
| 3.6 | `feat/sidewalk-life` | People sheltering under awnings, cafés, carts — cheap and skipped by the mirror | Stays within Gate 2's frame budget | `performance-optimization` |
| 3.7 | `feat/settings` | Music and effects volume, quality (High or Low), saved | Settings persist across reloads | `game-ui-ux`, `save-systems` |
| 3.8 | see the plan | Camera control: steer with two hands holding an invisible handlebar, seen by the webcam (MediaPipe Hand Landmarker in a Web Worker); the keyboard keeps working — [`plans/2026-11-12-camera-control.md`](plans/2026-11-12-camera-control.md) | The throwaway test keeps it (30 FPS on Intel UHD with the tracker running); the gestures read reliably in the browser matrix | `prototype-fast`, `input-systems`, `game-ui-ux`, `optimize-web` |

**Phase 3 status (2026-11-15).** Built and merged unless marked open; PR numbers in brackets.

| # | State |
|---|---|
| 3.1 Screens | Menu (title, level select, bike, settings) merged; the HUD and the in-level intro, pause and result screens [#50]; the menu's lighting fix and no tagline [#56] |
| 3.2 Saves | Merged; tests no longer read the player's saved progress [#51] |
| 3.3 Levels | Tuned [#43]; a street of its own per level [#45]; Story v2, its dialogue and theme briefs [#60], poses [#62], Minh's intro monologues [#63]; level 3's colonial old quarter [#61]. **Open:** level 2's fixed seed, with the designer |
| 3.4 Times of day | Done (five presets, lamps at night) |
| 3.5 Traffic | Models merged; the Cub [#47]; curb riders pull over in rain [#55]; green ride-hailing raincoats [#59] |
| 3.6 Street life | The rain-only crowd under the awnings [#59] |
| 3.7 Settings | Volume and quality merged; one volume, not music and effects (there is no music yet) |
| 3.8 Camera control | Spec [#53]; parked by the designer until the game is finished |
| Beyond the table | Sound [#49], the Vietnamese single-cylinder engine with four gears [#57], the arrival scenes (merged), the bike picked in the menu [#48] and its colour [#52], the game's name [#46] |

**Waiting on the designer or hardware:** the Gate 2 re-measure on level 7 at night with the wider view (Intel UHD
laptop); the level 2–7 arrival scene drafts (`story_plan.md` §7); GitHub Actions, which has not started a job since
2026-11-05 (the account's Actions minutes or billing); the Gate 1 table in `playtests/2026-11-05-gate-1.md` is still
blank.

### Phase 4 — Polish & balance (weeks 12–13)

| # | Branch | Deliverable | Done when | Skills |
|---|---|---|---|---|
| 4.1 | `test/balance-pass` | Balance simulator on every level plus two playtest rounds of five testers; tuned assets | The GDD §6 rules hold (section 6); every level has a 3-star route; testers judge at least 80 % of their losses fair | `level-design` |
| 4.2 | `feat/polish-pass` | Feel, audio, transitions, loss lines (the boss's phone ringing) | Playtest feedback items closed | `game-feel`, `audio-design` |
| 4.3 | `perf/web-final` | Final size and speed pass: texture and audio compression, stripping, shader variants | Download at most 30 MB; 60 FPS in normal play, at least 30 FPS in level 4's worst moments | `optimize-web`, `performance-optimization` |
| 4.4 | `fix/<issue>` | Bug bash in Chrome, Edge, Firefox (and Safari if available) | No open blocker | — |

### Phase 5 — Release (week 14)

| # | Branch | Deliverable | Done when | Skills |
|---|---|---|---|---|
| 5.1 | `build/release` | Release settings (decompression fallback off if the host sends `Content-Encoding`), Web template with a Vietnamese loading screen and a responsive canvas, version stamp | The release build is reproducible from `BuildScript` or CI | `optimize-web`, `unity-build-pipeline` |
| 5.2 | `chore/hosting` | The game's own page (GDD: not itch.io or Facebook Instant Games), with the final URL fixed before launch | Loads over HTTPS with the right `Content-Type` and `Content-Encoding` | `optimize-web` |
| 5.3 | — | Launch checks; tag `v1.0.0` | Smoke test passes on the live page | — |

## 6. Balance check from the GDD's numbers

Computed with section 3's values; the balance simulator (plan task 8) repeats this with weather.

### 6.1 Riding the middle lane must be late from level 3 (GDD §6)

Travel time alone, starting from a standstill, with no traffic and no stops (seconds):

| Level | Distance (m) | Limit (s) | Middle lane only | Outer lane only | 55 % outer, 45 % middle |
|---|---|---|---|---|---|
| 1 | 800 | 120 | 74.6 | 52.7 | 62.9 |
| 2 | 1,000 | 110 | 92.7 | 65.2 | 78.0 |
| 3 | 1,000 | 100 | **92.7 — on time** | 65.2 | 78.0 |
| 4 | 1,200 | 120 | **110.9 — on time** | 77.7 | 93.0 |
| 5 | 1,300 | 110 | 120.0 — late | 83.9 | 100.5 |
| 6 | 1,500 | 130 | 138.2 — late | 96.4 | 115.6 |
| 7 | 1,800 | 150 | 165.5 — late | 115.2 | 138.2 |

**Resolved in task 3.3:** the limits of levels 3 and 4 are now 90 s and 108 s, so the middle lane alone is late on every level from 3
(`BalanceTests.MiddleLaneNoStops_IsLateFromLevel3`). **Original finding:** on levels 3 and 4 a rider who never leaves the middle lane and never stops arrives 7–9 s early, so the
rule only holds if traffic or the raincoat costs that time. To make it hold regardless, lower the limits to about 90 s
and 108 s, or lengthen the levels to about 1,100 m and 1,350 m. Decide after the simulator runs.

### 6.2 How many raincoat changes fit

Pulling over from the middle lane, putting the raincoat on and getting back to speed costs about 6.5 s compared with
riding on (4 s standing, 2.5 s braking and accelerating); taking it off costs about 4.5 s; from the outer lane add
about 1.2 s to each. Spare time when 55 % of the distance is ridden in the outer lane:

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Spare time (s) | 57.1 | 32.0 | 22.0 | 27.0 | 9.5 | 14.4 | 11.8 |
| On-and-off cycles that fit (about 11 s each) | 5 | 2.9 | 2.0 | 2.5 | 0.9 | 1.3 | 1.1 |

**Finding:** levels 5–7 last 100–140 s with a weather change every 10–25 s (GDD §3), yet leave room for about one
raincoat cycle. Players must mostly ride through rain or stay coated through dry spells. That is the intended
pressure, but it is tight: the simulator must show that a two-star run exists, and section 4.3's weather values are
the first thing to adjust.

### 6.3 A downpour caught away from the curb

From the outer lane at 16 m/s, a rider needs 0.3 s to react, about 1.5 s to steer into the curb lane (a stopped bike
does not move sideways, so they steer first), about 1.2 s to brake to a stop and 4 s to put the raincoat on: about 7 s from the first sign
of rain, the top of the GDD's 6–7 s.

| Warning (levels) | Rain before covered | Wetness from rain (4/s) | From a downpour (9/s) | Lowest wet limit among those levels |
|---|---|---|---|---|
| 5 s (1) | 2.0 s | 8 | 18 | 70 |
| 4 s (2, 3, 4) | 3.0 s | 12 | 27 | 40 (level 2) |
| 3 s (6) | 4.0 s | 16 | 36 | 45 |
| 2 s (5, 7) | 5.0 s | 20 | 45 | 50 (level 5) |

Figures use the standstill rate; the seconds still spent riding make them a little higher.

**Finding:** on levels 5 and 7, one downpour caught away from the curb costs 82–90 % of the wet limit, and riders
stopping at the curb to put their own raincoats on (GDD §8) can make it worse. Test it at Gate 1; the levers are a
2.5–3 s warning, a lower downpour rate, or fewer downpours. The reverse trap is milder: rain stopping while the rider
is coated in the outer lane costs about 17 embarrassment (1 s to notice, 2.7 s to steer in and stop, 2 s to take the coat off),
66 % of level 3's limit of 25. A faster steering rate (section 3) is the cheapest lever for both.

### 6.4 Balance simulator results (plan task 8)

`Assets/Tests/EditMode/Balance/` plays each level with the real rules and a scripted rider, seeds 1–20, no traffic.
Regenerate with the explicit test `BalanceTests.WriteReport` (writes `Logs/balance-report.md`). Riders: *Careful*
rides the outer lane, pulls over for a thundering warning or Rain and worse, and takes the coat off when it clears;
*coats for drizzle* also covers drizzle and every warning; *no stops* never touches the coat; *time only* ignores both
limits. Levels 1 and 2 use a fixed seed, so their 20 runs are identical.

Results after task 3.3 (raincoat blocks all rain once worn, the cover rising while it goes on; tuned levels; 3★ seeds
= seeds won with three stars):

| Level | Rider | Wins / 20 | Time left (s) | Wetness | Embarrassment | Stars | 3★ seeds | Losses |
|---|---|---|---|---|---|---|---|---|
| 1 | Careful | 20 | 56.7 | 1 | 7 | 3.0 | 20 |  |
| 1 | Careful, coats for drizzle | 20 | 56.7 | 1 | 7 | 3.0 | 20 |  |
| 1 | Outer lane, no stops | 3 | 73.1 | 63 | 0 | 0.4 | 2 | Soaked 17 |
| 1 | Middle lane, no stops | 4 | 67.4 | 64 | 0 | 0.5 | 2 | Soaked 16 |
| 1 | Middle lane, time only | 20 | 45.4 | 85 | 0 | 3.0 | 20 |  |
| 2 | Careful | 20 | 31.0 | 4 | 14 | 3.0 | 20 |  |
| 2 | Careful, coats for drizzle | 20 | 31.0 | 4 | 14 | 3.0 | 20 |  |
| 2 | Outer lane, no stops | 0 | 77.2 | 40 | 0 | 0.0 | 0 | Soaked 20 |
| 2 | Middle lane, no stops | 0 | 76.3 | 40 | 0 | 0.0 | 0 | Soaked 20 |
| 2 | Middle lane, time only | 20 | 17.2 | 100 | 0 | 2.0 | 0 |  |
| 3 | Careful | 18 | 20.3 | 44 | 5 | 1.4 | 1 | Soaked 2 |
| 3 | Careful, coats for drizzle | 6 | 12.1 | 3 | 23 | 0.4 | 0 | Embarressed 13, Late 1 |
| 3 | Outer lane, no stops | 11 | 32.3 | 59 | 0 | 1.2 | 1 | Soaked 9 |
| 3 | Middle lane, no stops | 0 | 20.6 | 67 | 0 | 0.0 | 0 | Late 5, Soaked 15 |
| 3 | Middle lane, time only | 0 | 0.0 | 82 | 0 | 0.0 | 0 | Late 20 |
| 4 | Careful | 18 | 14.0 | 31 | 14 | 1.5 | 1 | Late 1, Soaked 1 |
| 4 | Careful, coats for drizzle | 19 | 7.6 | 8 | 24 | 1.5 | 1 | Late 1 |
| 4 | Outer lane, no stops | 4 | 56.6 | 68 | 0 | 0.4 | 0 | Soaked 16 |
| 4 | Middle lane, no stops | 0 | 53.2 | 70 | 0 | 0.0 | 0 | Soaked 20 |
| 4 | Middle lane, time only | 0 | 0.0 | 100 | 0 | 0.0 | 0 | Late 20 |
| 5 | Careful | 17 | 14.0 | 33 | 16 | 1.1 | 1 | Soaked 3 |
| 5 | Careful, coats for drizzle | 17 | 14.0 | 33 | 16 | 1.1 | 1 | Soaked 3 |
| 5 | Outer lane, no stops | 0 | 74.8 | 50 | 0 | 0.0 | 0 | Soaked 20 |
| 5 | Middle lane, no stops | 0 | 74.1 | 50 | 0 | 0.0 | 0 | Soaked 20 |
| 5 | Middle lane, time only | 0 | 0.0 | 100 | 0 | 0.0 | 0 | Late 20 |
| 6 | Careful | 14 | 26.4 | 24 | 11 | 1.2 | 1 | Soaked 5, Late 1 |
| 6 | Careful, coats for drizzle | 15 | 14.3 | 13 | 20 | 1.2 | 0 | Embarressed 4, Late 1 |
| 6 | Outer lane, no stops | 4 | 71.7 | 36 | 0 | 0.6 | 4 | Soaked 16 |
| 6 | Middle lane, no stops | 0 | 65.4 | 38 | 0 | 0.0 | 0 | Soaked 17, Late 3 |
| 6 | Middle lane, time only | 0 | 0.0 | 85 | 0 | 0.0 | 0 | Late 20 |
| 7 | Careful | 18 | 22.5 | 36 | 19 | 1.4 | 2 | Soaked 2 |
| 7 | Careful, coats for drizzle | 18 | 22.5 | 36 | 19 | 1.4 | 2 | Soaked 2 |
| 7 | Outer lane, no stops | 0 | 112.7 | 55 | 0 | 0.0 | 0 | Soaked 20 |
| 7 | Middle lane, no stops | 0 | 112.0 | 55 | 0 | 0.0 | 0 | Soaked 20 |
| 7 | Middle lane, time only | 0 | 0.0 | 100 | 0 | 0.0 | 0 | Late 20 |

**Findings** (task 3.3, 2026-11-12; the task 8 results before tuning are in Git history):

1. **Targets met.** A careful rider wins at least 14 of 20 seeds on every level and reaches 3 stars on at least one;
   riding only the middle lane is late on levels 3–7. Both balance tests run again and pass.
2. **What changed the most** was the raincoat (section 0): with no leak and partial cover while it goes on, one rain
   spell no longer costs about 25 wetness. Wetness still never dries (GDD §10).
3. **Each level keeps its pressure:** level 2 is lost by anyone who skips the coat (wet limit 40); level 3 punishes
   coating for drizzle (Embarrassed 13 of 20); level 5's losses are downpours (Soaked); level 6 keeps its 35 %
   false alarms, so a careful rider pulls over for many warnings that bring no rain; level 7 is the longest and only the careful rider survives it.
4. **The simulator has no traffic.** Level 4's pressure (2.0 vehicles/s) and every crash's lost time are not in these
   numbers, so real win rates will be lower; Phase 4's playtests (task 4.1) check them.
5. **Rider fix:** the scripted rider used to keep E held after a change and never released it, so it could not start
   the next change (a false alarm clearing mid-change left it coated and stuck). It now lets go of a change it no
   longer wants and releases E between changes, as a player does. Earlier reports were too pessimistic because of it.

## 7. Risks added by this plan

The GDD's own risks (§10) stand; these come from the implementation.

| Risk | Effect | Mitigation |
|---|---|---|
| The Web player has no audio effects | Ducking or filters silently missing in the browser | Mix in code; hear the first Web build (task 0.3) |
| Agents editing scenes or prefabs as raw YAML | Broken references, lost work | Prefab-first scenes; changes through `unity command` or editor scripts (`unity_conventions.md` §4) |
| Browser saves belong to the site (IndexedDB) | Moving the game to another domain loses players' stars | Fix the final URL before launch (task 5.2) |
| Unity run as Administrator on this machine (its log says so) | Files in `Library/` owned by the administrator; permission errors in normal sessions | Run Unity Hub and the Editor as a normal user |
| Beta tooling: Unity CLI 1.0 beta, Pipeline package, Unity skills 0.1 | Commands or skills change under us | The plain editor command in `CONTRIBUTING.md` works without the CLI; review skill updates in their own PR |
| One scene shared by every system | Merge conflicts when two people work at once | One prefab per system, one owner per scene |

## 8. Open questions and assumptions

| # | Question | Assumed in this plan | Decide by |
|---|---|---|---|
| 1 | Is the rider protected while putting the raincoat on, and while taking it off? | Partly while putting it on (the cover rises with the progress), fully while taking it off (until the 2 s finish) | Decided (2026-11-12) |
| 2 | Does the 4 % per m/s speed factor also apply under the raincoat? | Moot: a worn raincoat lets no rain through (section 0); while putting it on, the uncovered share grows with speed like bare rain | Decided |
| 3 | Can a false alarm thunder? | Yes: a false alarm looks like any warning (pillar 2) | Gate 1 |
| 4 | Does an intensity change get a warning? | No: "lất phất bỗng thành rào" | Gate 1 |
| 5 | Does crash immunity run from the crash or from when control returns? | From the crash, 1 s (GDD wording); raise it if chained crashes show up | Gate 1 |
| 6 | Do vehicles from behind run into a slower player in their lane? | No: they brake and honk; crashes happen when someone changes lane into a gap that is too small (GDD §4 mirror rule) | Task 1.7 |
| 7 | "Speed drops to 15 %" — of what? | 15 % of the speed at impact | Task 1.1 |
| 8 | A limit reached, the finish crossed or time running out on the same frame | Limits win (wet before embarrassed), then the finish, then the clock | Task 1.1 |
| 9 | Throttle, brake, coast and steering values | Section 3 | Gate 1 |
| 10 | Weather spells, rain mix and intensity changes per level | Section 4.3 | Task 3.3 |
| 11 | Levels 3–4 time limits versus the GDD §6 rule | Unchanged until the simulator runs (section 6.1) | Task 1.1 |
| 12 | Final name of the game (GDD open question) | *It rained this afternoon* (designer, 2026-11-13): the product name and the menu title; code namespaces stay `ItRained` | Decided |
| 13 | Where the game's own page is hosted | Unknown; Brotli with decompression fallback works on any host | Task 5.2 |
| 14 | The GDD's three lost diagrams | Rebuilt in sections 1, 2 and 4 | Before task 1.1 |

## 9. Later (outside v1)

From GDD §10: endless mode and leaderboards; touch controls for mobile web; other cities (Hà Nội, Đà Nẵng); outfits,
raincoat colours and other bikes.
