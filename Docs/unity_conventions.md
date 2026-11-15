# Unity Project – Rules for Agents

> This document defines **mandatory rules** for creating, editing or organizing code and assets in this Unity project.
> Agents MUST follow the folder structure, naming rules and code order below. Where a skill's example differs, this
> document wins.
> References: [C# coding conventions (Microsoft)](https://learn.microsoft.com/dotnet/csharp/fundamentals/coding-style/coding-conventions),
> Unity's *Create a C# style guide* e-book.

---

## 1. Folder structure

```
It_rained_this_afternoon/
│
├── Assets/
│   ├── Art/
│   │   ├── Materials/
│   │   ├── Models/          # FBX exported from RawAssets/: vehicles, buildings, props, hands
│   │   ├── Shaders/         # Shader Graphs and HLSL: wet road, rain, visor drops
│   │   ├── Textures/
│   │   ├── UI/              # HUD and menu sprites, icons
│   │   └── VFX/             # particle systems: rain streaks, splashes
│   ├── Audio/
│   │   ├── Music/
│   │   └── SFX/
│   ├── Data/                # ScriptableObject assets
│   │   ├── Levels/          # Level01.asset … Level07.asset (LevelConfig)
│   │   ├── Traffic/         # vehicle types
│   │   └── Tuning/          # GameTuning.asset
│   ├── Fonts/               # TextMeshPro font assets with Vietnamese glyphs
│   ├── Prefabs/
│   │   ├── Environment/     # street segments, buildings, props
│   │   ├── Player/          # bike, hands, mirror
│   │   ├── Traffic/         # motorbike, car, bus
│   │   └── UI/              # HUD, screens
│   ├── Scenes/
│   ├── Scripts/
│   │   ├── Runtime/         # assembly ItRained, one folder per area (table below)
│   │   └── Editor/          # assembly ItRained.Editor: tools, build script, data seeders
│   ├── Settings/            # URP assets, renderers, volume profiles
│   ├── Tests/
│   │   ├── EditMode/        # assembly ItRained.Tests.EditMode
│   │   └── PlayMode/        # assembly ItRained.Tests.PlayMode
│   ├── TextMesh Pro/        # TMP Essential Resources and TMP Settings (Unity's required location)
│   ├── ThirdParty/          # imported packs, kept as imported
│   ├── WebGLTemplates/      # the Web page around the game: ItRainedThisAfternoon/ (Unity's required location)
│   └── InputSystem_Actions.inputactions    # project-wide input actions (Unity's default location)
│
├── RawAssets/               # source files (.blend, .psd, audio masters): Git LFS, never imported
├── Packages/                # manifest.json, packages-lock.json
├── ProjectSettings/
├── Docs/                    # GDD, development plan, plans/, rules
└── .agents/skills/, .claude/skills/
```

Runtime script areas — folder `Assets/Scripts/Runtime/<Area>/`, namespace `ItRained.<Area>`:

| Area | Holds |
|---|---|
| `Core/` | `GameManager`, `LevelConfig`, `GameTuning`, level run and stars, shared types |
| `Player/` | bike motion and controller, wetness and embarrassment, raincoat |
| `Weather/` | weather state machine, weather visuals |
| `Traffic/` | spawner, vehicles, pools |
| `Environment/` | street segments and their recycling |
| `Cameras/` | first-person camera, rear-view mirror (not `Camera/`: that namespace would hide `UnityEngine.Camera`) |
| `UI/` | HUD, screens, menus, player-facing text |
| `Audio/` | rain, thunder, traffic and music mix |
| `Save/` | progress and settings in `PlayerPrefs` |

### File placement rules

- Put files in the **correct folder** for their purpose. Do not create new top-level folders under `Assets/` unless
  truly necessary.
- Imported packs go to `Assets/ThirdParty/<Pack>/` and stay as imported; copy what you change into our folders.
- Source files (Blender, PSD, uncompressed audio) go only in `RawAssets/` and are never referenced by the game.
- Documentation goes in `Docs/`; implementation plans in `Docs/plans/YYYY-MM-DD-<topic>.md`.

---

## 2. Assemblies and namespaces

| Assembly (`.asmdef`) | Folder | Root namespace | References |
|---|---|---|---|
| `ItRained` | `Assets/Scripts/Runtime/` | `ItRained` | `Unity.InputSystem`, `UnityEngine.UI`, `Unity.TextMeshPro`, `Unity.RenderPipelines.Core.Runtime`, `Unity.RenderPipelines.Universal.Runtime` |
| `ItRained.Editor` | `Assets/Scripts/Editor/` | `ItRained.EditorTools` | `ItRained`; Editor platform only |
| `ItRained.Tests.EditMode` | `Assets/Tests/EditMode/` | `ItRained.Tests` | `ItRained`, `UnityEngine.TestRunner`, `UnityEditor.TestRunner`, `nunit.framework.dll`; Editor only |
| `ItRained.Tests.PlayMode` | `Assets/Tests/PlayMode/` | `ItRained.Tests` | `ItRained`, `UnityEngine.TestRunner`, `UnityEditor.TestRunner`, `nunit.framework.dll` |

- Each assembly is created together with its first script; an assembly without scripts only adds a Console warning.
- Namespace = `ItRained.<Area>` matching the folder (`Assets/Scripts/Runtime/Weather/` → `ItRained.Weather`).
- The editor namespace is `ItRained.EditorTools`: a namespace named `ItRained.Editor` would hide `UnityEditor.Editor`.
- `Assets/Scripts/Runtime/AssemblyInfo.cs` grants `InternalsVisibleTo` to `ItRained.Editor` and the test assemblies.
- Unity 6 compiles C# 9: block-scoped namespaces only; no `required` members, no raw string literals.

---

## 3. Coding conventions

### 3.1 Naming

| Type | Convention | Example |
|---|---|---|
| C# file names | `PascalCase`, same as the type | `WeatherMachine.cs` |
| Classes, structs, enums, delegates | `PascalCase` | `LevelConfig` |
| Interfaces | `I` + `PascalCase` | `IRiderPolicy` |
| Methods, properties, events | `PascalCase` | `Crash()`, `Speed`, `CoatChanged` |
| Private fields, including `[SerializeField]` | `_camelCase` | `_warningTime` |
| Parameters, locals | `camelCase` | `deltaTime` |
| Constants, `static readonly` fields | `PascalCase` | `MaxValue` |
| Enum members | `PascalCase` | `WeatherLevel.Downpour` |
| Booleans | `Is` / `Has` / `Can` + … | `IsStopped`, `CanChange` |
| Events | past tense, or `…Changed` | `RainStarted`, `CoatChanged` |
| Assets, prefabs, scenes, folders | `PascalCase`, no spaces | `BusYellow.prefab`, `Level03.asset`, `RainLoop.ogg` |

Notes:
- Identifiers are English. Vietnamese appears only in player-facing text. The GDD's terms map to code as: độ ướt →
  `Wetness`, độ quê → `Embarrassment`, áo mưa → `Raincoat`, làn → `Lane` (0 = curb, 2 = outer), tạnh / lất phất /
  mưa vừa / mưa rào → `Clear` / `Drizzle` / `Rain` / `Downpour`, báo trước → warning, báo động giả → false alarm,
  màn → level, sao → stars.
- Units are metres, seconds and m/s; say which in a trailing comment when a name doesn't (`_coatOnTime; // s`).

### 3.2 Code order

Every C# file MUST be ordered as follows:

```
01. using directives (System first)
02. namespace ItRained.<Area>
03.   /// <summary> one-line docstring of the type (braces on the same line, per .editorconfig)
04.   type declaration (sealed unless designed for inheritance)

05.   constants
06.   static fields
07.   serialized fields (grouped with [Header])
08.   private fields

09.   events
10.   properties
11.   constructors (plain C# classes)

12.   Unity messages in lifecycle order: Awake, OnEnable, Start, Update, FixedUpdate, LateUpdate,
      OnDisable, OnDestroy, then OnValidate, OnDrawGizmos
13.   public methods
14.   private methods
15.   nested types
```

### 3.3 Example

```csharp
using System;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>Fades the rain loop toward the volume of the current rain intensity.</summary>
    public sealed class RainAudio : MonoBehaviour {
        private const float FadeSpeed = 0.5f;   // volume per second

        [Header("References")]
        [SerializeField] private AudioSource _rainLoop;

        [Header("Mix")]
        [SerializeField, Range(0f, 1f)] private float _maxVolume = 0.8f;

        private float _targetVolume;

        public event Action<float> VolumeChanged;

        public float Volume => _rainLoop.volume;

        private void Awake() {
            _rainLoop.volume = 0f;
        }

        private void Update() {
            float volume = Mathf.MoveTowards(_rainLoop.volume, _targetVolume, FadeSpeed * Time.deltaTime);
            if (Mathf.Approximately(volume, _rainLoop.volume)) {
                return;
            }

            _rainLoop.volume = volume;
            VolumeChanged?.Invoke(volume);
        }

        public void SetIntensity(float intensity) {
            _targetVolume = Mathf.Clamp01(intensity) * _maxVolume;
        }
    }
}
```

### 3.4 Unity rules

- **Lifecycle:** cache components in `Awake`, subscribe in `OnEnable`, unsubscribe in `OnDisable`. No
  `GetComponent`, `Find…` or `Camera.main` in `Update`.
- **Inspector:** tunables are `[SerializeField] private` fields (with `Range`, `Min`, `Tooltip`) exposed read-only
  through properties. No public fields on MonoBehaviours or ScriptableObjects.
- **Wiring:** references are assigned in the Inspector or passed in by `GameManager`. No singletons, no
  `FindObjectOfType` / `GameObject.Find` at runtime.
- **Data:** every number a designer might tune — speeds, rates, traffic density and mix, rain amounts, spell
  lengths, distances, camera, audio volumes, quality, hint thresholds — and every player-facing line lives in a
  ScriptableObject asset under `Assets/Data/`, listed in [`development_plan.md`](development_plan.md) §3.1. No `const`
  or literal for such a value in C#: rule classes receive the settings object, MonoBehaviours hold a
  `[SerializeField]` reference to the asset. Adding a new knob means adding a field to the right asset (with its
  default) and to the §3.1 table. Runtime state never writes to a ScriptableObject asset.
- **Rules vs. scene:** game rules (bike motion, weather, wetness and embarrassment, raincoat, level outcome, stars)
  are plain C# classes advanced by `Tick(float dt)` and covered by EditMode tests. MonoBehaviours read input, call
  `Tick(Time.deltaTime)` and show the result.
- **Randomness:** a `new System.Random(seed)` per system, never `UnityEngine.Random`, so a seeded level replays
  exactly (levels 1–2 use fixed seeds).
- **Time:** the level timer and the rules run on scaled time; pausing sets `Time.timeScale = 0`, and `Tick(0)` changes
  nothing.
- **Events:** C# `event Action<…>` between systems; `UnityEvent` only for designer wiring inside prefabs. The HUD
  listens to events for discrete changes and polls values that change every frame (speed, timer).
- **Allocation:** gameplay code allocates nothing per frame — no LINQ, string concatenation or closures in `Update`;
  HUD numbers go through `TMP_Text.SetText("{0}", value)`; vehicles come from a pool.
- **Text:** every player-facing string is TextMeshPro with the project's Vietnamese font asset, never the default
  LiberationSans SDF (it has no Vietnamese diacritics). Player-facing copy lives in data assets or one `GameText`
  class, not in scattered literals. Source files are UTF-8.

### 3.5 Web (WebGL) rules

From [`GDD.md`](GDD.md) §9:

- No `System.Threading`, `Task.Run` or blocking waits; logic runs in `Update`, coroutines or `Awaitable`.
- Saves go through `PlayerPrefs` (IndexedDB in the browser), followed by `PlayerPrefs.Save()`; no `System.IO`.
- Audio starts only after the first click or key press on the title screen. The Web player has no audio effects:
  fades and ducking are done in code by setting `AudioSource` volumes.
- Budgets: at most 3,000 rain particles, one 320×160 RenderTexture shared by the two side mirrors, rendered by one rear camera with a reduced culling mask,
  pooled vehicles, no soft shadows, a download of 30 MB at most.
- Check Web-only behaviour in a Web build, not only in the Editor.

---

## 4. Scenes, prefabs and assets

- Prefab first: scenes are made of prefab instances (`Street`, `Player`, `Hud`, …). Change the prefab, not the
  instance, unless the change belongs to one scene.
- One person edits a given scene at a time (see [`CONTRIBUTING.md`](CONTRIBUTING.md)).
- Agents: before changing a scene, prefab or `.asset`, run `unity status`. With a connected Editor, use
  `unity command` (skill `unity-cli`). Without one, use an editor script in `Assets/Scripts/Editor/` (a `[MenuItem]`,
  or a static method run with `unity run . -- -executeMethod <Class.Method>`). Hand-edit YAML only as a last resort,
  keeping every `fileID` and `guid` intact.
- Import settings for the Web: textures at the smallest size that looks right (UI up to 1024, props up to 512,
  compressed); audio as Vorbis, mono for 3D sounds, music streamed; models without Read/Write unless a script needs it.

---

## 5. `.meta` files

Every file and folder under `Assets/` has a `.meta` (see [`CONTRIBUTING.md`](CONTRIBUTING.md#meta-files)). Prefer
letting Unity write it. When an agent creates a file while Unity is closed, it writes the `.meta` itself with a new
random GUID — 32 lowercase hex characters, from `python -c "import uuid; print(uuid.uuid4().hex)"` or PowerShell
`[guid]::NewGuid().ToString('N')` — and never copies a GUID from another file.

```yaml
# <Folder>.meta
fileFormatVersion: 2
guid: <new guid>
folderAsset: yes
DefaultImporter:
  externalObjects: {}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
```

```yaml
# <Script>.cs.meta
fileFormatVersion: 2
guid: <new guid>
MonoImporter:
  externalObjects: {}
  serializedVersion: 2
  defaultReferences: []
  executionOrder: 0
  icon: {instanceID: 0}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
```

```yaml
# <Assembly>.asmdef.meta
fileFormatVersion: 2
guid: <new guid>
AssemblyDefinitionImporter:
  externalObjects: {}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
```

`userData:`, `assetBundleName:` and `assetBundleVariant:` end with one space, as Unity writes them.

---

## 6. Tests

- EditMode tests (`Assets/Tests/EditMode/`) cover every rule class and the data assets: one test class per rule class,
  named `<Class>Tests`, with test names that read as a sentence (`Brake_StopsFromTheOuterLaneMaxInUnder2Seconds`).
- PlayMode tests (`Assets/Tests/PlayMode/`) cover scene wiring that EditMode cannot reach.
- Where the GDD fixes a rule (rates, raincoat times, star conditions, the 2–5 s warning), tests use its exact numbers;
  per-level values that will be tuned are checked by range, not pinned.
- Run them as described in [`CONTRIBUTING.md`](CONTRIBUTING.md#pull-requests).

---

## 7. Agent checklist before finishing

- [ ] New files are in the correct folder per section 1, with the namespace and assembly of section 2.
- [ ] Names follow section 3.1 and members are ordered per section 3.2.
- [ ] No hard-coded gameplay numbers, no per-frame allocations, no runtime `Find` or singletons.
- [ ] Every new or moved asset has its `.meta` committed with it; no GUID was copied or changed.
- [ ] The Web rules of section 3.5 hold; player-facing text uses the Vietnamese TMP font.
- [ ] EditMode tests pass, and new rules come with tests.
- [ ] Nothing in `RawAssets/` is referenced by the game.
