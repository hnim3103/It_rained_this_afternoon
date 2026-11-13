# It Rained This Afternoon — Agent Rules

Unity 6 (6000.4.7f1), C#, URP, Web (WebGL 2) build. A first-person motorbike game set in a Saigon afternoon rain
(*It rained this afternoon*; working title before: *Mưa Ơi Đừng Rơi*). These rules apply to every agent (Codex, Claude Code, …).
They are a summary — the linked docs are the full source and win on conflict, including over skill examples.

## Git workflow — [`Docs/CONTRIBUTING.md`](Docs/CONTRIBUTING.md)

- **Never commit or push to `master`.** Start every task on a new branch from the latest `origin/master`.
- Branch: `<type>/<kebab-case-description>`, type ∈ `feat fix refactor docs test chore ci build perf`.
- Commit: `<type>(<scope>): <description>` (Conventional Commits). One logical change per commit.
  Scopes: `bike weather status raincoat traffic level session camera mirror ui hud audio vfx shader art input save
  project build tests docs git ci skills deps`.
- Never force-push, rewrite pushed history, or delete remote branches unless the user explicitly asks.
- `.githooks/` enforces these rules (no commits on `master`, branch and commit formats, `.meta` files)
  (`git config core.hooksPath .githooks`). If a hook rejects a commit or push, fix the cause — never bypass it with
  `--no-verify`.
- Commit every asset together with its `.meta`, and delete them together. Never commit `Library/`, `Temp/`, `Logs/`,
  `UserSettings/`, `Builds/` or the generated `.csproj` / `.sln` / `.slnx`.

## Unity project & code — [`Docs/unity_conventions.md`](Docs/unity_conventions.md)

- Files go in the folder their purpose dictates (scripts → `Assets/Scripts/Runtime/<Area>/`, data assets →
  `Assets/Data/`, prefabs → `Assets/Prefabs/<group>/`, tests → `Assets/Tests/`, source art → `RawAssets/`).
- C#: one type per file named after it, namespace `ItRained.<Area>`, `[SerializeField] private` fields named
  `_camelCase`. Naming and member order exactly as in the conventions doc.
- Every tunable number (speeds, rates, traffic density and mix, rain amounts, camera, audio, quality, hints) and every
  player-facing line lives in a ScriptableObject under `Assets/Data/` (list in `Docs/development_plan.md` §3.1), never
  in C#. The GDD's numbers are starting values, not final.
- Game rules are plain C# classes advanced by `Tick(dt)` and covered by EditMode tests; MonoBehaviours only connect
  them to the scene.
- Web build: no threads, no `System.IO` saves (use `PlayerPrefs`), no blocking waits; every player-facing string uses
  TextMeshPro with the project's Vietnamese font.
- Never hand-edit or regenerate a GUID. Move or rename assets in the Editor, or move the `.meta` with the file.
- Scenes, prefabs and `.asset` files: run `unity status` first. With a connected Editor, change them through
  `unity command` (skill `unity-cli`); without one, through an editor script run in batch mode. Hand-edit their YAML
  only as a last resort, and say so.
- A file created outside the Editor needs its `.meta` (templates in the conventions doc, new random GUID) before it
  is committed; the pre-commit hook rejects assets without one.

## Task-specific docs — read before working on the topic

| Topic | Read |
|---|---|
| Game design: rules, numbers, levels, HUD, art, audio | [`Docs/GDD.md`](Docs/GDD.md) (Vietnamese), with the later decisions in [`Docs/development_plan.md`](Docs/development_plan.md) §0 winning over it (free steering, two side mirrors, throttle animation) |
| Roadmap, architecture, phases and gates, balance findings, open questions | [`Docs/development_plan.md`](Docs/development_plan.md) |
| The implementation plan of each phase (bite-sized tasks, one PR each) | [`Docs/plans/README.md`](Docs/plans/README.md) — the plan being executed is the first unfinished one |

## Tests

Unity Test Framework: EditMode tests in `Assets/Tests/EditMode/` (rules and data), PlayMode tests in
`Assets/Tests/PlayMode/` (scene behaviour). With the project closed in the Editor, run them headless:
`unity test . --mode EditMode --output Logs/test-results-editmode.xml` (exit code 6 = failed tests; skill
`unity-cli`). With the Editor open, the project is locked: use Window → General → Test Runner, or ask the user to.

## Skills

**Check the skills before every answer or change about code or Unity.** Before you answer a question, plan, write or
review code, or touch a scene, prefab, asset, package, build or setting, find the matching rows in the table below
and read those skills' `SKILL.md` (and the `references/` they point to when the task needs that depth). Not sure which
applies: read `router` first. Follow them unless this file or a linked doc says otherwise, and say in your answer which
skills you used. If no skill covers the topic, say so and use the official Unity docs instead of memory.

Project skills live in `.agents/skills/` (Codex) with an identical copy in `.claude/skills/` (Claude Code; copies,
not symlinks, because Git on Windows does not create symlinks by default). After adding or updating a skill, sync
both folders in the same commit. Skills written for Unity 6.3 LTS apply to this 6000.4 project; check the Unity docs
when an API differs.

| Work | Skills |
|---|---|
| Not sure which skill applies | `router` |
| Any C# script, MonoBehaviour lifecycle | `unity-csharp-scripting` |
| `LevelConfig`, `GameTuning`, data assets | `unity-scriptableobjects` |
| Controls (W/A/S/D, arrows, hold E) | `unity-input-system`, `input-systems` |
| Bike movement, collisions, jitter | `unity-physics`, `physics-tuning` |
| Weather state machine, traffic behaviour, seeded randomness | `game-ai`, `procedural-gen` |
| First-person camera, rear-view mirror | `camera-systems` |
| Crash flash, FOV and tilt, feedback | `game-feel` |
| HUD, menus, screen flow | `game-ui-ux`, `ui`, `ui-ugui` (editor tools: `ui-uitk`) |
| Vietnamese font, TextMeshPro | `optimize-text-mesh-pro` |
| Rain, thunder and music mix | `audio-design`, `optimize-audio` |
| Wet road, rain, visor drops, sky and fog | `shader-programming`, `shader-graph-create-custom-node`, `urp-postprocessing` |
| Hands and raincoat animation | `unity-animation` |
| Art direction, low-poly assets | `create-game-assets` |
| Level tuning and pacing | `level-design` |
| Stars and unlocked levels | `save-systems` |
| Frame rate, pooling, draw calls | `performance-optimization` |
| Web build size and loading | `optimize-web`, `unity-build-pipeline` |
| Packages, driving the Editor, headless tests and builds | `unity-package-management`, `unity-cli` |
| Greybox prototype, keep or kill | `prototype-fast` |

`unity-cli`, `unity-package-management`, `optimize-*`, `ui`, `ui-ugui`, `ui-uitk`, `urp-postprocessing` and
`shader-graph-create-custom-node` come from Unity's official agent plugin under the Unity Companion License (see the
`LICENSE.md` in each folder); the others come from `gamedev-skills/awesome-gamedev-agent-skills`.
