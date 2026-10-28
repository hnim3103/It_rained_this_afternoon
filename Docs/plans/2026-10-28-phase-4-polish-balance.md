# Phase 4 — Polish & Balance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A release candidate: levels whose losses feel fair and whose stars are reachable, polished feel and sound, a download of at most 30 MB that holds its frame rate, and no open blocker in the target browsers.

**Architecture:** No new systems. Balance changes happen in the `LevelConfig` and `GameTuning` assets, guarded by the balance tests; polish is tuning of existing components; performance work follows the profiler. Every change still goes through one PR per topic.

**Tech Stack:** Unity 6000.4.7f1, the balance simulator (core rules plan task 8), Unity Profiler with a Web development build, browser DevTools, GitHub Issues for bugs.

**Spec:** [`Docs/GDD.md`](../GDD.md) §2 (pillars), §6 (balance rule), §9 (performance), §10 (risks); [`Docs/development_plan.md`](../development_plan.md) Phase 4 and §6.

## Global Constraints

- Starts when Phase 3 is feature complete.
- Balance targets: GDD §6 holds on levels 3–7; a `Careful` rider wins ≥ 12 of 20 seeds per level; every level has a 3-star route; in playtests ≥ 80 % of losses are judged "my decision" by the tester (pillar 2).
- Performance targets: download ≤ 30 MB; ≥ 60 FPS in normal play and ≥ 30 FPS in level 4's worst moment on a mid-range laptop with integrated graphics (GDD §9).
- No feature work: anything new found here goes to the "Later" list in `Docs/development_plan.md` §9.

## Review Focus

1. **Tuning one level breaks another** — shared `GameTuning` values (rates, raincoat times) affect all seven. Check: the whole balance suite runs on every balance PR, not only the level touched.
2. **A fair-looking loss that the tester calls luck** — usually a missing or late signal (thunder too quiet, darkness too subtle, a vehicle hidden by the bus). Check: each "luck" answer in task 1 gets a signal fix before any number change.
3. **Performance regressions from polish** (extra particles, lights, audio voices). Check: task 3 re-measures after tasks 1–2 are merged.
4. **Browser-specific failures** (Safari audio, Firefox memory above 2 GB). Check: task 4's matrix.
5. **Saves from Phase 3 builds** must still load after tuning (no data-format change is allowed in this phase). Check: `ProgressStoreTests` stay green.

---

### Task 1: Balance pass with playtests — branch `test/balance-pass`

- [ ] **Step 1:** Run the balance report on all levels; open one issue per level that misses a target.
- [ ] **Step 2: Playtest round A** — five new testers, levels 1–7 in order, 45 minutes each; record in `Docs/playtests/<date>-balance-a.md` with the Gate 1 table plus "stars per level" and "level where they stopped".
- [ ] **Step 3:** For each loss judged luck: fix the signal first (louder thunder, earlier darkening, mirror readability); then numbers, smallest change first (warning time → spell lengths → rain mix → limits → time limit).
- [ ] **Step 4: Playtest round B** — five different testers on the tuned build; same record.
- [ ] **Step 5:** Done when every Global Constraints balance target holds in both the simulator and round B. Update `Docs/development_plan.md` §4.3 and §6 with the final numbers.
- [ ] **Step 6:** One PR per level or per shared change — e.g. `fix(level): give level 5 a 3-second warning`.

### Task 2: Feel and audio polish — branch `feat/polish-pass`

- [ ] **Step 1:** List every playtest note about feel or sound in the PR description; fix them in order of how many testers mentioned them.
- [ ] **Step 2:** Loss moments: the boss's phone ring on "Trễ giờ! Sếp đang gọi điện...", a splash on "Ướt như chuột lột!", a short awkward silence on "Quê độ!"; results screen transitions ≤ 0.5 s.
- [ ] **Step 3:** Mix pass on the Web build with headphones and laptop speakers: no clipping in a downpour with traffic density 2.0.
- [ ] **Step 4:** Commit and PR — `feat(audio): polish loss moments, transitions and the mix`.

### Task 3: Final size and speed — branch `perf/web-final`

- [ ] **Step 1:** Release Web build; read the Build Report: list the 20 largest assets.
- [ ] **Step 2:** Reduce in this order (skill `optimize-web`): unused assets in `ThirdParty/`, texture sizes and compression, audio compression and sample rates (skill `optimize-audio`), shader variants (strip unused URP features), managed stripping High with a `link.xml` only if something breaks.
- [ ] **Step 3:** Re-measure the Gate 2 scenario on High and Low, plus level 7 at night; record in `Docs/development_plan.md`.
- [ ] **Step 4:** Done when both performance targets hold. Commit and PR — `perf(build): fit the Web build in 30 MB at the target frame rate`.

### Task 4: Bug bash and browser matrix — branches `fix/<issue>`

- [ ] **Step 1:** Matrix: Chrome, Edge, Firefox (Windows), Safari (macOS if available), each at 1366 × 768 and 1920 × 1080: full playthrough, pause/resume, tab switch mid-level, reload with saved progress, audio after the first click.
- [ ] **Step 2:** One GitHub issue per bug with label `blocker`, `major` or `minor`; fix every `blocker` and `major`, one `fix/<issue>` branch each.
- [ ] **Step 3:** Done when no `blocker` or `major` is open; tag the release candidate `v1.0.0-rc.1`.
