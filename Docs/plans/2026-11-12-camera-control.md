# Camera control — design

**Status:** design approved by the designer (2026-11-12); spec reviewed and approved the same day (section 10 holds
the review's changes); the task list is section 11. Tasks 2–4 are built, with the input choice and first-time guide of section 12 (2026-11-15). Phase 3, task 3.8 ([`../development_plan.md`](../development_plan.md)).

A second way to ride: the webcam watches the player's two hands holding an invisible handlebar. The keyboard stays as
it is and keeps working during camera rides. Levels, rules and stars are the same in both modes.

## 1. Controls

The camera only sees where each hand is and whether it is a fist or open, so every ride action becomes the motion of a
real motorbike (designer, 2026-11-12):

| Action | Keyboard (unchanged) | Camera |
|---|---|---|
| Steer | A / D, held | **Tilt the handlebar.** The angle of the line from the left fist to the right fist: level is straight, right fist lower steers toward the curb, left fist lower steers outward. Analog, with a dead zone |
| Throttle | W, held | **Automatic while both hands are fists** (gripping). A webcam cannot see a wrist twist: it happens along the camera's axis |
| Brake | S / Space, held | **Both hands open**, palms to the camera (the "stop" sign). One open hand does nothing, so a loose grip never brakes |
| Raincoat | E, held (4 s on, 2 s off) | **Both hands raised above the grip height**, held: the player mimes pulling the poncho over their head. Lowering them resets the progress, like letting go of E. The bike coasts meanwhile (no throttle, no brake): stop first, as with S then E |
| Pause | Esc | **No hand in view for 1 s** pauses the ride (also when tracking fails). **Both fists held for 1 s** resumes a pause the hands caused; a pause from Esc resumes from the keyboard only |
| Start the level (intro) | Enter | Enter, or **both fists held for 1 s** |
| Menus, results, arrival scenes | keys and mouse | unchanged |

With only one hand in view (after the 0.3 s below), nothing is pressed: no steer, no throttle, no brake, so the bike
coasts straight.

Both inputs are read every frame and merged: a button is pressed when either source presses it, and the steer with the
larger magnitude wins. So E or Space still work if a gesture misfires.

**Starting values** (all in `HandControlTuning`, tuned in task 1 and playtests):

| Knob | Value |
|---|---|
| Steering dead zone, full steer | 5°, 25° |
| Steer smoothing (time constant) | 0.08 s |
| Fist: openness at most · Open: openness at least | 0.35 · 0.65 (in between: neither, so no throttle and no brake) |
| Openness scale: knuckle-to-tip ratio of a curled · straight finger | 1.0 · 1.9 |
| Raised: palms above the grip height by | 1.5 hand sizes |
| A lost hand keeps the last commands for | 0.3 s |
| No hands before the ride pauses · fists held to start or resume | 1 s · 1 s |
| Calibration: still fists for · "still" means moving less than | 1.5 s · 0.15 hand sizes |
| Camera request · detections per second at most | 640 × 480 · 30 |

**Hand geometry** (C#, `HandPose`): the palm centre is the mean of the wrist and the four knuckles (MediaPipe points
0, 5, 9, 13, 17); the hand size is the wrist-to-middle-knuckle distance (0–9); a finger's ratio is wrist-to-tip over
wrist-to-knuckle, and the openness maps the mean ratio of the four fingers from the curled value (0) to the straight
value (1). Every threshold is in hand sizes or angles, so the player can sit near or far from the camera.

## 2. Player flow

1. **Settings** (menu scene) gets a toggle "Lái bằng camera" (draft). Switching it on opens the **camera setup**
   screen; the choice is saved in `Progress` (key `settings.camera`, default off).
2. **Camera setup** (menu scene, one screen):
   - Before the browser asks: "Game dùng camera để nhìn hai tay bạn. Hình ảnh không rời khỏi máy bạn." (draft)
   - While the tracker loads (about 22 MB the first time, cached after): a progress line.
   - Calibration: "Nắm hai tay như đang cầm tay lái, giữ yên." (draft) with a fill bar; it ends when both fists stay still
     for 1.5 s and records the grip height and the hand size.
   - A small mirrored preview of the camera with the tracked points drawn on it, on this screen only.
3. **Play** with the toggle on: if the camera is not running or not calibrated in this page session, the setup screen
   comes first, then the level loads. Calibration is not saved: people sit differently each time, and it takes 1.5 s.
4. **Riding:** the level 1 hints use camera wording (below); the pause message in camera mode adds "Nắm hai tay để chạy
   tiếp." (draft).
5. **Leaving camera mode** (toggle off) or going back to the title screen stops the camera, so its light goes off. The
   worker and its model stay loaded for the page session, and the browser keeps the permission, so the next Play in
   camera mode only repeats the 1.5 s calibration.

Camera wording for level 1's hints (drafts, `GameTextTable`): throttle "Nắm hai tay như cầm tay lái để chạy", change lane
"Nghiêng tay lái sang trái để ra làn ngoài", pull over "Mưa rồi! Nghiêng phải vào lề, mở hai bàn tay để phanh", hold
raincoat "Giơ hai tay lên ngang mặt và giữ để mặc áo mưa", back to speed "Nắm hai tay lại để chạy tiếp".

## 3. Architecture

```mermaid
flowchart LR
    CAM[Webcam] --> TR["hand-tracker.js (page)"]
    TR -- "frames (ImageBitmap)" --> WK["hand-worker.js (Web Worker): MediaPipe Hand Landmarker"]
    WK -- "21 points × 2 hands" --> TR
    TR -- "88 floats into a C# buffer" --> JSL["HandTracking.jslib"]
    JSL --> WHT[WebHandTracker]
    WHT -- HandFrame --> HG[HandlebarGestures]
    KB[KeyboardRideInput] --> CRI[CameraRideInput]
    HG --> CRI
    CRI -- RideCommands --> GM[GameManager]
    HG -. "away / fists held" .-> GM
```

**Tracker: MediaPipe Hand Landmarker** (Google, `@mediapipe/tasks-vision` 1.2.0, Apache 2.0; designer chose it over
OpenCV, 2026-11-12). It finds up to two hands and 21 points on each, and copes with light, skin tones and backgrounds.
Its calls run synchronously, so it runs in a **Web Worker** with the CPU delegate: Unity keeps the page's main thread,
and the GPU stays free for rendering (Gate 2 left little GPU margin on integrated graphics). The worker is browser
JavaScript beside the build, not a C# thread, so the rule "no threads" (Unity's Web limit) still holds.

**Browser side** (thin: no game logic):

| File | Job |
|---|---|
| `Assets/Scripts/Runtime/Player/HandTracking.jslib` | The bridge, in ES5 (Unity's limit for `.jslib`): start and stop, show the preview, and copy each result into the float buffer C# owns, through the current `HEAPF32` every time (the heap can grow and replace the view) |
| `Assets/StreamingAssets/HandTracking/hand-tracker.js` | Loaded on demand by the bridge. Opens the camera (`getUserMedia`, 640 × 480) into a hidden `<video>`, sends at most 30 frames a second to the worker as `ImageBitmap`s (a frame is skipped while the worker is busy), draws the preview canvas, and writes the results in the layout below |
| `Assets/StreamingAssets/HandTracking/hand-worker.js` | Module worker: `FilesetResolver.forVisionTasks(wasmUrl, true)` (the module build of the runtime, which a module worker can `import()`), `HandLandmarker` in `VIDEO` mode, `numHands: 2`, CPU delegate; `detectForVideo` on each frame |
| `Assets/StreamingAssets/HandTracking/` vendored files | The pinned `vision_bundle.mjs`, `wasm/vision_wasm_module_internal.js` and `.wasm` (the only runtime files a module worker loads; 14.5 MB, needs WebAssembly SIMD, which every target browser has) and `hand_landmarker.task` (float16, 7.8 MB), with their licence and a `NOTICE.md` (source URLs, versions, SHA-256). The `.wasm` and `.task` files go through Git LFS (`.gitattributes`) |

These load only when camera mode starts, never with the game: about 14.6 MB of `.wasm` and 7.8 MB of model, outside
the 30 MB game download, then served from the browser cache.

**Buffer layout** (88 floats, written by `hand-tracker.js`, read by C#):
`[0]` tracker state, `[1]` frame number (+1 per result); then two hand slots of 43 floats: present (0 or 1) and 21
points as x, y. Coordinates are mirrored (the screen's left is the player's left) and measured in image widths on both
axes, so angles are true; slot 0 is the hand further left. MediaPipe's left/right labels are not used: they flip with
mirroring.

**C# side** (`Assets/Scripts/Runtime/Player/`, namespace `ItRained.Player`; rules are plain classes with `Tick(dt)`):

| Type | Job |
|---|---|
| `TrackerState` | Off 0, Loading 1, Running 2, Denied 3, NoCamera 4, Insecure 5, Failed 6: the numbers `hand-tracker.js` writes in `[0]`; Unsupported 7 is set by C# only |
| `HandPose`, `HandFrame` | One hand's 21 points with `PalmCentre`, `Size`, `Openness`; the two hands of one result. Allocated once and refilled |
| `IHandTracker` | `State`, `Start(baseUrl)`, `Stop()`, `ShowPreview(bool)`, `bool Read(HandFrame)` (true when a new result came in) |
| `WebHandTracker` | The `[DllImport("__Internal")]` calls and the `float[88]` buffer; reports `Unsupported` outside a Web player, so the Editor rides on the keyboard |
| `HandCalibration` | Still fists for 1.5 s → `GripHeight`, `HandSize`, `Progress` for the bar |
| `HandlebarGestures` | `Tick(dt, frame, isNew)` → `Commands` (`RideCommands`), `IsAway`, `IsGripHeld`, from the calibration and `HandControlTuning` |
| `CameraRideInput : RideInputSource` | Reads the tracker, ticks the gestures, merges with its `KeyboardRideInput` |
| `HandControlTuning` (ScriptableObject) | Every value in section 1; `Assets/Data/Tuning/HandControlTuning.asset` |

**Changes to existing code:** `Progress.UseCamera`; `MenuChoice.Calibration` (handed from the menu scene to the game
scene, like `MenuChoice.Level`); `MainMenu` gets the toggle and the setup screen (`CameraSetupScreen`, uGUI + TMP);
`GameManager` picks `CameraRideInput` or `KeyboardRideInput` at the start of a level, pauses on `IsAway` while
playing, starts the intro or resumes a hand pause on `IsGripHeld`; `TutorialHints.TextFor` takes the mode;
`GameTextTable` and `MenuText` get the draft lines. `GameManager`'s rules, `BikeMotion` and the balance are untouched:
`BikeMotion` already takes an analog steer.

## 4. When the camera cannot run

| Case | Seen as | Then |
|---|---|---|
| Page not on HTTPS or localhost (no `getUserMedia`) | Insecure | "Camera chỉ chạy trên trang HTTPS." (draft); toggle back off |
| Permission refused | Denied | How to allow the camera in the address bar; toggle back off |
| No camera | NoCamera | "Không tìm thấy camera." (draft); toggle back off |
| Tracker files fail to load, or the worker errors | Failed | A retry button; otherwise toggle back off |
| Hands lost while riding | `IsAway` | The ride pauses; fists resume |
| Editor or a non-Web player | Unsupported | The toggle is hidden |

Nothing crashes the ride: whatever the tracker does, `CameraRideInput` still returns the keyboard's commands.

## 5. Privacy

Frames stay in the browser: the worker reads them and keeps only the points. Nothing is stored, uploaded or sent to
another site; the tracker files come from the game's own host. The camera runs only in camera mode, from the setup
screen until the player goes back to the menu or turns camera mode off.

## 6. Testing

**EditMode** (rules, with hand poses built in the test):
- `HandPoseTests`: `AFist_HasLowOpenness`, `AnOpenHand_HasHighOpenness`, `PalmCentre_IsTheMeanOfWristAndKnuckles`.
- `HandCalibrationTests`: `StillFistsFor1_5Seconds_Calibrate`, `MovingHands_RestartTheHold`, `OpenHands_DoNotCalibrate`.
- `HandlebarGesturesTests`: `LevelFists_RideStraightWithThrottle`, `RightFistLower_SteersTowardTheCurb`,
  `TiltInsideTheDeadZone_DoesNotSteer`, `TiltPastTheFullAngle_SteersFully`, `OpenPalms_BrakeWithoutThrottle`,
  `OneOpenHand_DoesNotBrake`, `RaisedHands_HoldTheRaincoat_AndCoast`, `LoweringTheHands_LetsGoOfTheRaincoat`,
  `AHandLostBriefly_KeepsTheLastCommands`, `NoHandsFor1Second_IsAway`, `FistsHeldFor1Second_IsGripHeld`,
  `TheSamePoseFurtherAway_GivesTheSameCommands`, `TickZero_ChangesNothing`.
- `CameraRideInputTests`: `Merge_PressesWhatEitherSourcePresses`, `Merge_TakesTheStrongerSteer`.
- `ProgressTests`: `CameraSetting_DefaultsOff_AndRoundTrips`; `TutorialHints`: `CameraMode_UsesTheCameraLines`.

**PlayMode** (`FakeHandTracker` replays hand frames): `TiltingRight_MovesTheBikeTowardTheCurb`,
`HandsAway_PauseTheRide_AndFistsResume`, `FistsInTheIntro_StartTheLevel`, `RaisedHandsStoppedAtTheCurb_PutTheCoatOn`.

**By hand, in a Web build:** Chrome, Edge and Firefox (Safari if available): allow and refuse the camera, no camera,
bright, dim and backlit rooms, glasses, different skin tones, a busy background, a second person in view; then Gate 2's
measurement (`?stress`, High and Low, Intel UHD) with camera mode on.

## 7. Risks

| Risk | Mitigation |
|---|---|
| The tracker costs frame rate on integrated graphics | Worker on the CPU, 30 detections a second at most; task 1 measures it first and decides keep or kill |
| Steering feels late or shaky | Smoothing and dead zone in data; a One Euro filter if playtests still find it shaky |
| Tired arms after several levels | Calibrate the grip at chest height; dropping the hands pauses |
| 22 MB the first time camera mode starts | Loaded only then, with a progress line; cached after |
| The hand model's licence | Read the model card before shipping (task 5); MediaPipe's code is Apache 2.0 |
| Players wary of the camera | The privacy line before the browser asks; the camera stops outside camera rides |

## 8. Delivery

One branch and one pull request each, in this order; the task list below this spec details them.

1. **Throwaway test** (`prototype-fast`): the tracker in a development Web build, steering only, with an on-screen
   readout of the tilt, openness and raised state. Keep the feature only if, on the laptop's Intel UHD graphics, the
   game holds at least 30 FPS with the tracker running, steering feels responsive, and the gestures read reliably over
   a 2-minute ride.
2. **Rules:** `HandPose`, `HandFrame`, `HandCalibration`, `HandlebarGestures`, `HandControlTuning` and their EditMode
   tests.
3. **Bridge and input:** the `.jslib`, the two scripts and the vendored files, `WebHandTracker`, `CameraRideInput`, the
   `GameManager` changes and the PlayMode tests.
4. **Screens and words:** the settings toggle, the setup screen, the camera hint and pause lines.
5. **Checks and docs:** the browser matrix and Gate 2 with camera mode on, the model licence, and
   `development_plan.md` (§0 row, §3.1 asset row, task 3.8, §7 risks).

## 9. Out of scope

Menus driven by the hands, a twist throttle, voice commands, saving the calibration, a camera preview while riding,
touch controls (development plan §9), separate stars or balance for camera players.

## 10. Review (2026-11-12)

Checked against the code, the package and the release plan. Changes made above, and what stays to watch:

| # | Finding | Decision |
|---|---|---|
| 1 | `@mediapipe/tasks-vision` 1.2.2 came out on 2026-11-03 and 1.2.3 on 2026-11-11: both younger than two weeks | Pin **1.2.0** (2026-10-27). Move up after a release has stood two weeks, re-checking the SHA-256s |
| 2 | In a module worker the package's loader cannot `importScripts`; it falls back to `import()`, which needs the module build of the runtime | `forVisionTasks(url, true)` and vendor only `vision_wasm_module_internal.{js,wasm}`. That build has no non-SIMD twin: a browser without WebAssembly SIMD reports `Failed` |
| 3 | The raincoat hint said "hands up to the head", which takes the hands out of a 640 × 480 frame: the ride would pause mid-change | The gesture stays at 1.5 hand sizes above the grip (about the chin); the hint says "ngang mặt" (to the face). Task 1 checks that raised hands stay in view |
| 4 | Camera access from inside an `<iframe>` needs `allow="camera"` | The game has its own page (phase 5 plan, Cloudflare Pages), not an iframe. If it is ever embedded, the embed needs that attribute |
| 5 | Unity's Brotli does not cover `StreamingAssets`: the 14.5 MB `.wasm` downloads as is unless the host compresses it | Task 5 checks the host sends `.wasm` compressed and with `application/wasm`, and `.mjs` as JavaScript |
| 6 | The spec cites task 3.8 of the development plan, which did not exist | Added to Phase 3 in the same change |

## 11. Tasks

One branch and one pull request each. Skills: `prototype-fast` (task 1), `input-systems`, `unity-input-system`,
`unity-csharp-scripting`, `unity-scriptableobjects` (tasks 2–3), `game-ui-ux`, `ui-ugui`, `optimize-text-mesh-pro`
(task 4), `optimize-web`, `performance-optimization` (tasks 1 and 5).

### Task 1: throwaway test — branch `test/camera-steering-prototype`, never merged

- [ ] `RawAssets/HandTracking/fetch_hand_tracker.py`: downloads the pinned package and model into
      `Assets/StreamingAssets/HandTracking/`, checks their SHA-256 (the files stay out of Git on this branch).
- [ ] `hand-tracker.js`, `hand-worker.js` and `HandTracking.jslib` as in section 3, buffer layout included.
- [ ] `CameraSteerPrototype`: with `?camera` in the URL, starts the tracker, steers from the tilt (keyboard for the
      rest) and shows a readout: tracker state, detections per second, tilt, each hand's openness, raised.
- [ ] Development Web build; ride level 4 for 2 minutes on the Intel UHD laptop at High and Low, with `?camera`
      and `?stress`.
- [ ] Keep or kill, written into this section: at least 30 FPS with the tracker running, steering feels responsive,
      the gestures (fists, open palms, raised to the face, hands away) read reliably for 2 minutes.

### Task 2: rules — branch `feat/hand-gestures`

- [ ] `HandControlTuning` with the starting values of section 1, its asset, and its row in development plan §3.1.
- [ ] `HandPose`, `HandFrame` (allocated once), `HandCalibration`, `HandlebarGestures`, with the EditMode tests of
      section 6 written first.

### Task 3: bridge and input — branch `feat/camera-ride-input`

- [ ] The vendored files through Git LFS with `NOTICE.md`; `TrackerState`, `IHandTracker`, `WebHandTracker`.
- [ ] `CameraRideInput` (merge with the keyboard), `GameManager`: pick the input, pause on `IsAway`, start or resume
      on `IsGripHeld`; `FakeHandTracker` and the PlayMode tests of section 6.

### Task 4: screens and words — branch `feat/camera-setup`

- [ ] `Progress.UseCamera`, `MenuChoice.Calibration`; the settings toggle; `CameraSetupScreen` (privacy line, loading,
      calibration bar, preview, the section 4 messages); the camera hint and pause lines in `GameTextTable`.

### Task 5: checks and docs — branch `docs/camera-control-checks`

- [ ] The browser matrix of section 6, Gate 2 with camera mode on, the hand model's licence, the host's headers for
      `.wasm` and `.mjs`; development plan §0 row, §3.1, §7 risks.


## 12. Input choice and first-time guide (designer, 2026-11-15)

"In the menu, when the player presses Play, they should choose the input method — especially the camera method, which
should have an FTUE." This replaces the settings toggle of section 2 (steps 1–3); riding, the hints and leaving camera
mode stay as written. Built with tasks 2–4 on `feat/camera-control`.

**Flow.** Play (or a level card) → the first time only, **Chọn cách điều khiển**: *Bàn phím* or *Camera*, saved in
`Progress` (`settings.camera`: −1 not chosen, 0 keyboard, 1 camera). Later Plays go straight on with the saved choice.
Settings gets *Điều khiển: Bàn phím / Camera* (opens the same choice, saves only) and *Xem lại hướng dẫn* (replays the
chosen method's guide, then back to Settings).

- **Keyboard:** a one-screen controls card the first time (`guide.keyboard`), *Bắt đầu* starts the level.
- **Camera:** the setup screen (`CameraSetupScreen`, rules in `CameraSetup`, steps `CameraSetupStep`). The first time
  (`guide.camera`, saved when the guide ends): **Why** (what the camera is for, the privacy line, *Bật camera* or *Dùng
  bàn phím*) → **Asking** (the browser's prompt) → **Loading** (percent) → **Calibrating** (fill bar) → the practice, each
  line ticked off when performed, in order: grip = go, tilt both ways = steer, both palms open = brake, both hands raised
  to the face and held = raincoat, hands out of view = pause, both fists held = resume → **Done**, and the level starts
  with the camera on. Later Plays: Asking → Loading → Calibrating → the level.
- A tracker that cannot run (Denied, NoCamera, Insecure, Failed, Unsupported) shows why (section 4's lines), with *Thử
  lại* (not for Unsupported or Insecure) and *Dùng bàn phím*, which saves the keyboard and goes on with it.

**Changes to sections 1–4.**
- `TrackerState.Asking = 8`: `hand-tracker.js` asks for the camera **before** loading the worker and the tracker files,
  so a player who refuses downloads nothing. The worker downloads the `.wasm` and the model itself to report progress
  (`HandTracking_Progress`), handing them to MediaPipe as a blob URL and a buffer. The buffer layout stays 88 floats.
- `IHandTracker.Start(HandControlTuning)`: the camera size and the detection rate come from the tuning.
- A grip (start, resume, the last practice step) counts only after the hands let go: fists carried over from the
  calibration into the intro start nothing. Fists advance the intro one line at a time, like Enter.
- The hands pause the ride once per absence (`WentAway`): after Esc resumes it, hands still out of view do not pause
  again, so the keyboard can always take over.
- New `HandControlTuning` knobs: practice hold 0.6 s, practice steer 0.5 each way.

**Tracker files.** Git LFS is not installed on the development machine, so the four vendored files stay out of Git
(`Assets/StreamingAssets/HandTracking/.gitignore`); `RawAssets/HandTracking/fetch_hand_tracker.py` fetches them (pinned,
SHA-256 checked) before a Web build, and `.gitattributes` already routes `*.wasm` and `*.task` there through LFS for
when it is. Without them, camera mode reports Failed and offers the keyboard.

**Tests.** EditMode: `CameraSetupTests` (the guide's order, problems, later Plays), `ProgressTests` (the choice and the
guides are saved), the menu lines' glyphs in `GameTextTests`. PlayMode: `MenuInputSceneTests` (the first Play asks; the
camera in the Editor explains and offers the keyboard), `CameraRideSceneTests` (section 6's four).
