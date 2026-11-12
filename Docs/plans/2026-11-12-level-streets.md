# A street of its own for each level — design

**Status:** draft for the designer's review (2026-11-12). Piece 2 of three asked for on 2026-11-12 ("each level has
its own model following its theme; keep the curb on the right and the river on the left"); piece 1 (the player's bike
and the wider view) is built, piece 3 (new sounds) gets its own spec. The seven themes were agreed in chat the same day.

## 1. Problem

Every level rides the same street: `SegmentA`–`D` (tube houses A–H with Vietnamese signs, SimplePoly City tower
blocks, cafés and stools on the curb side; the canal, its promenade and the far bank's houses on the left) and
`SegmentEnd`, which leaves the gap for the destination set. A Monday-morning ride to the office and a Saturday ride to
Lan's quiet neighbourhood look the same until the last 10 m.

## 2. What stays

- **Layout.** Road and lanes, the curb and sidewalk on the right (facades at x 8 m), the promenade, railing, canal and
  far bank on the left. Power poles, wires and street lamps at their current spacing (the lamps light Sunset and Night).
- **Pipeline.** `StreetSegmentBuilder` assembles a 50 m segment from models and merges it into one `Road` and one
  `Decoration` mesh on `Palette.mat` (plus `SignAtlas.mat`); `StreetTreadmill` pools and places them;
  `SegmentSequence` orders them (it needs at least three kinds). The end segment stays shared: the destination sets
  already make each ending different.
- **Contracts** (`Docs/art_direction.md` §3, §6): palette only, ≤ 25 k triangles per segment, a house ≤ 600, made-up
  Vietnamese shop names, everything off the road on `Decoration`.

## 3. The seven themes

Each theme is a recipe for the builder: which houses stand on the curb side, which signs and shop fronts they carry,
what stands on the sidewalk, what is on the promenade, and what the far bank shows. Three segments per new theme (the
sequence's minimum), each from its own seed; theme 1 keeps its four.

| # | Ride | Curb side (right) | Sidewalk | Promenade and far bank (left) | New models |
|---|---|---|---|---|---|
| 1 | Monday to the office, morning | Today's street: tube houses with shops, shutters half up | Today's stools, carts, parked bikes | Today's | none (`SegmentA`–`D` are theme 1) |
| 2 | Tuesday to the interview | Office blocks and glass shop fronts (bank, phone shop, pharmacy chain), a tower block at the end | Planters, a bus stop shelter, fewer stools | Trimmed trees, benches; far bank: towers | `OfficeBlockA`–`C`, `GlassShopFront`, `BusShelter`, `PlanterBox`, `Bench` |
| 3 | Wednesday date, sunset | Narrow café and boutique houses: flower shop, tea shop, clothes shop, string lights between balconies | Café chairs and small tables, potted plants | Couples' benches, lamp posts; far bank: today's | `CafeHouseA`–`B`, `BoutiqueFront`, `StringLights`, `CafeChairSet`, `FlowerStand` |
| 4 | Thursday rush hour home | A market street: stall row under tarps, fruit and goods crates, a hẻm gate every few houses | Parked bikes packed tight, crates, a sugar-cane cart | Today's; far bank: denser houses | `MarketStallA`–`B`, `CrateStack`, `HemGateSmall`, `CaneJuiceCart` |
| 5 | Friday noon, birthday | Eateries: cơm tấm, bún bò, ốc, a beer shop, with tarp roofs and smoke-blackened fronts | Plastic tables and stools in rows, grills, a drinks cart | Today's | `EateryFrontA`–`B`, `TarpRoofLong`, `Grill`, `DrinkCart` + signs |
| 6 | Saturday to Lan's, dusk | Quiet residential: two-storey houses behind walls and iron gates, bougainvillea, few shops | Trees, a scooter in a yard, a tea-leaf bin | More trees; far bank: low houses | `VillaA`–`C`, `GateWall`, `Bougainvillea`, `StreetTree` |
| 7 | Sunday storm night | Theme 6's houses with lit windows | Storm debris: fallen branches, a toppled stool, a flying plastic bag, flooded gutters | Wind-bent trees | `FallenBranch`, `PlasticBag`, `TreeBent`, `GutterFlood` |

Theme 7 reuses theme 6's houses; its three segments differ in their dressing only. New signs join `SignAtlas.png`
(it has room for 8 today; a second 1024 × 512 page holds 8 more).

## 4. Size and memory — the open risk

The Web build is 14.2 MB (Gate 2) against a 30 MB budget. One merged `Decoration` mesh is about 5 MB on disk; its
share of the compressed download is not measured yet. 6 themes × 3 new segments = 18 more meshes. If each costs
0.8 MB compressed, that is about 14 MB: over the budget with the music and sounds still to come.

**So the first task measures** (a build with one theme 2 segment, compared against today's build report) and picks
one of these before the other themes are built:
- **Under 0.5 MB a segment:** three segments per theme as above.
- **Over:** mesh compression High on the merged meshes, and fewer triangles for distant parts (the far bank and the
  upper floors are already cheap); then, if needed, themes 4–7 share houses and differ in shop fronts and dressing.

Memory in the browser follows from the same numbers (all levels' segments load with the scene); it is checked in the
same build.

## 5. Code changes

- `LevelStory` (it already holds the level's destination and time of day) gets `_streetSegments`: the segment
  prefabs of the level's theme (three, or four for theme 1).
- `StreetTreadmill.Begin` takes the level's segments instead of its own `_segmentPrefabs`, and rebuilds its pool when
  they change from the last level. Test: `StreetTreadmillTests.ANewLevel_ShowsOnlyItsOwnSegments` (EditMode or
  PlayMode, as the existing treadmill tests are).
- `StreetSegmentBuilder`: the hard-coded pools become a `Theme` recipe (houses, signs, shop fronts, sidewalk dressing,
  promenade, far bank, three seeds) and it builds every theme into `Assets/Prefabs/Environment/<Theme>/`. Today's
  street is theme 1 and must come out unchanged (same seeds, same meshes).
- `StorySeeder` ("Seed Level Stories") fills each `LevelStory._streetSegments`.
- No new tuning numbers: the recipes are authoring layout, like today's seeds.

## 6. Order of work (one branch and PR each)

1. Theme recipes in the builder, theme 1 unchanged, the treadmill per level; one theme 2 segment; **measure** (§4).
2. Theme 2 models and segments.
3. Themes 3 and 4.
4. Themes 5 and 6.
5. Theme 7 (dressing only), then a Gate 2 re-measure on level 7 at night.

Each model is a headless Blender script under `RawAssets/<Group>/` like today's houses, with a preview render for the
designer before it goes into a segment.

## 7. Checks

- **Automatic:** every segment ≤ 25 k triangles (the builder already asserts it); each `LevelStory` names at least three
  segments; the treadmill test above; the existing street tests still pass.
- **By eye, with the designer:** a still from the rider's seat in each level, before and after; the street reads as
  its theme in the first 10 seconds.
- **Budget:** the Web build size after each PR, in its description.

## 8. Out of scope

New traffic per level (Phase 3 task 5), the sidewalk crowd that reacts to rain (`SidewalkLife`, same task), music, a
second street layout (crossroads, bridges), changing the destination sets.
