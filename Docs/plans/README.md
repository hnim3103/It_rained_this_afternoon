# Implementation Plans

One plan per phase of [`../development_plan.md`](../development_plan.md), in the bite-sized task format of the
superpowers `writing-plans` skill: each task is one branch and one pull request. Phases 0–1 are specified down to test
names and signatures; Phases 2–5 down to deliverables, numbers and checks, and get their remaining test detail when the
previous gate is passed (a gate can change what comes after it).

| Phase | Plan | Starts after | Ends with |
|---|---|---|---|
| 0. Foundation | [`2026-10-28-phase-0-foundation.md`](2026-10-28-phase-0-foundation.md) | setup (done); 0.4 and 0.5 done on their branches | Vietnamese font, first Web build |
| 1a. Core rules | [`2026-10-28-prototype-core-rules.md`](2026-10-28-prototype-core-rules.md) | Phase 0 | Rules, level data, balance simulator |
| 1b. Playable prototype | [`2026-10-28-phase-1-prototype-playable.md`](2026-10-28-phase-1-prototype-playable.md) | 1a | **Gate 1** — `v0.1.0-prototype` |
| 2. Vertical slice | [`2026-10-28-phase-2-vertical-slice.md`](2026-10-28-phase-2-vertical-slice.md) | Gate 1 | **Gate 2** — `v0.2.0-slice` |
| 3. Content | [`2026-10-28-phase-3-content.md`](2026-10-28-phase-3-content.md) | Gate 2 | Feature complete |
| 4. Polish & balance | [`2026-10-28-phase-4-polish-balance.md`](2026-10-28-phase-4-polish-balance.md) | Phase 3 | `v1.0.0-rc.1` |
| 5. Release | [`2026-10-28-phase-5-release.md`](2026-10-28-phase-5-release.md) | Phase 4 | `v1.0.0` |

The plan being executed is the first one in this table whose end is not reached yet: Phase 3 (2026-11-13; its state is
in [`../development_plan.md`](../development_plan.md) under the Phase 3 table).
