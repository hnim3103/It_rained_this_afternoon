# It rained this afternoon

A first-person motorbike game for the browser: get where you are going on time through a Saigon afternoon rain,
without getting soaked or looking silly in a raincoat. The game is called *It rained this afternoon* (working title before: *Mưa Ơi Đừng Rơi*); the design is in
[`Docs/GDD.md`](Docs/GDD.md) (Vietnamese).

Unity **6000.4.7f1** (Unity 6), C#, URP, Web (WebGL 2) build, keyboard controls.

> Work in progress. The project setup is done; the prototype's core rules are next
> ([`Docs/development_plan.md`](Docs/development_plan.md)).

## Getting started

1. Install **Unity 6000.4.7f1** with **Web Build Support** from Unity Hub, plus Git and Git LFS. Run Unity as a
   normal user, not as Administrator.
2. Clone the repository and set it up once:
   ```bash
   git clone <repository url> It_rained_this_afternoon
   cd It_rained_this_afternoon
   git config core.hooksPath .githooks
   git lfs install --skip-repo
   ```
3. Recommended: let Git merge scenes and prefabs with UnityYAMLMerge
   ([`Docs/CONTRIBUTING.md`](Docs/CONTRIBUTING.md#merging-scenes-and-prefabs)).
4. Add the folder in Unity Hub (Add → Add project from disk) and open it. The first import takes a few minutes.

Before your first change, read [`Docs/CONTRIBUTING.md`](Docs/CONTRIBUTING.md) (branches, commit messages, pull
requests) and [`Docs/unity_conventions.md`](Docs/unity_conventions.md) (folders, naming, code).

## Project layout

| Folder | Contents |
|---|---|
| `Assets/Art/` | Models, materials, textures, shaders, VFX and UI art |
| `Assets/Audio/` | Music and sound effects |
| `Assets/Data/` | ScriptableObject assets: level configs, tuning, vehicle types |
| `Assets/Fonts/` | TextMeshPro font assets with Vietnamese glyphs |
| `Assets/Prefabs/` | Prefabs: `Environment/`, `Player/`, `Traffic/`, `UI/` |
| `Assets/Scenes/` | Scenes |
| `Assets/Scripts/` | `Runtime/` (assembly `ItRained`) and `Editor/` (assembly `ItRained.Editor`) |
| `Assets/Settings/` | URP assets and volume profiles |
| `Assets/Tests/` | EditMode and PlayMode tests |
| `Assets/ThirdParty/` | Imported packs, kept as imported |
| `RawAssets/` | Source files (Blender, PSD, audio masters) in Git LFS; never used by the game |
| `Docs/` | Design, plans and rules |
| `.agents/skills/`, `.claude/skills/` | Agent skills (identical copies) |

## Tests

The EditMode and PlayMode suites run in the Test Runner (Window → General → Test Runner), or headless with the
Unity CLI while the project is closed in the Editor:

```bash
unity test . --mode EditMode --output Logs/test-results-editmode.xml
```

## Documentation

| Read | When |
|---|---|
| [`GDD.md`](Docs/GDD.md) | What the game is: rules, numbers, levels, HUD, art and audio |
| [`development_plan.md`](Docs/development_plan.md) | What gets built when, the architecture, the open questions |
| [`plans/`](Docs/plans/) | The implementation plan being executed, task by task |
| [`CONTRIBUTING.md`](Docs/CONTRIBUTING.md) | Before your first commit |
| [`unity_conventions.md`](Docs/unity_conventions.md) | Where files go, naming, code order, Unity and Web rules |

AI coding agents (Codex, Claude Code) follow [`AGENTS.md`](AGENTS.md).
