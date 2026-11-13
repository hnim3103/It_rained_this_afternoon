# A street of its own for each level — design

**Status:** approved by the designer (2026-11-12); tasks 1–5 of §6 are built; the Gate 2 re-measure is open. Piece 2 of three asked for on 2026-11-12 ("each level has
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
(it had room for 8; it grew to 1024 × 1024 for 16, one texture and material, so no extra draw call).

## 4. Size and memory — measured

The Web build is 14.2 MB (Gate 2) against a 30 MB budget. **Measured 2026-11-12:** a merged `Decoration` mesh is
46 k vertices and 2.5 MB of vertex and index data, which Brotli packs to **0.31 MB**; a `Road` mesh to 0.01 MB.
18 new segments therefore add about 5.8 MB to the download: three segments per theme stands. (The raw buffers were
compressed with `brotli -q 9`; the build uses a higher level, so the real figure is a little lower. A Web build
confirms it when the first theme is in.)

In the browser all levels' segments load with the scene: 23 segments are about 60 MB of mesh memory. A quarter of
each vertex is a tangent the palette material never reads; dropping it is the first cut if memory becomes a problem.

## 5. Code changes

- `LevelStory` (it already holds the level's destination and time of day) gets `_streetSegments`: the segment
  prefabs of the level's theme (three, or four for theme 1).
- `StreetTreadmill.Begin` takes the level's segments (its own `_segmentPrefabs` when the story names none), and
  rebuilds its pool when they change from the last level. Test: `StreetSceneTests.ANewLevelsStreet_ReplacesTheLastLevels`
  (PlayMode), and `StoryTests.EveryLevel_HasAStreetOfItsOwn_OfAtLeastThreeSegments` (EditMode).
- `StreetSegmentBuilder`: the hard-coded pools become a `Theme` recipe (segments and seeds, the levels that ride it,
  curb-side buildings, far bank, trees; shop fronts and dressing join it as the themes need them). It builds every
  theme's segments into `Assets/Prefabs/Environment/` under their own names and, with "It Rained/Art/Assign Level
  Streets", writes each `LevelStory._streetSegments` (not `StorySeeder`: re-seeding the stories would overwrite the
  hand-tuned poses). Today's street is theme 1 and comes out unchanged (same seeds, same meshes: checked).
- No new tuning numbers: the recipes are authoring layout, like today's seeds.

## 6. Order of work (one branch and PR each)

1. Theme recipes in the builder, theme 1 unchanged, the treadmill per level; **measure** (§4). Done.
2. Theme 2 models and segments. Built (`build_office_blocks.py`, `BusinessA`–`C`: 10–14 k triangles each); the
   designer's look is open.
3. Themes 3 and 4. Built, the designer's look open:
   - Theme 3 (`build_cafe_street.py`, `CafeA`–`C`: 22.8–23.4 k triangles). `CafeHouseA`–`B` and `BoutiqueFront`
     between tube houses A and B; string lights 0.8 m out from the first floor (clear of the balcony rails), café
     tables, a flower stand; lamp posts (`PromenadeLamp`, unlit) and benches on the promenade.
     **Rebuilt for Story v2** as the French colonial old quarter (`build_colonial_street.py`, level 3's theme brief in
     `Docs/story_plan.md`), under the same names `CafeA`–`C` (new seeds 151, 157, 163), so `Level03Story` keeps its
     references. `ColonialShophouseA`–`B`, `ColonialVilla` on the curb side, no tube houses; `ColonialCorner`, the
     landmark, opens `CafeC` after a 3 m side-street mouth (`Theme.Landmark`); `PaintedSignBoard` on B's café;
     `OldStreetTree` along the curb and the promenade; string lights under the balconies, café tables, flower stands;
     `FarLowHouseA`–`B` across the canal. About 18–20 k triangles a segment (estimated: not built yet). The café
     houses stay in the project: theme 4 uses `CafeHouseA`–`B`.
   - Theme 4 (`build_market_street.py`, `MarketA`–`C`: 23.2–24.8 k triangles). Fruit and vegetable stalls, crates, a
     cane-juice cart, a `HemGateSmall` among the signed tube houses E–H, both rows without alley gaps. Two changes to
     the recipe: the curb row mixes in `CafeHouseA`–`B` and drops the parked bikes. The tube houses are ~1,400
     triangles each and a parked bike 1,200, so an all-tube-house row with bikes left no budget for the stalls.
     `Theme.ShopFrontCost` (500 for the market) lets a theme with light shop fronts add them closer to the budget.
4. Themes 5 and 6. Built, the designer's look open:
   - Theme 5 (`build_eatery_street.py`, `EateryA`–`C`: 23.3–24.0 k triangles). `EateryFrontA` carries the existing
     `SignComTam`; `EateryFrontB`, a beer-and-snail shop, has a painted board. Both stand among tube houses C, E and
     G. Long tarps over rows of `PlasticTableSet` (92 triangles, against 192 for one of the old stools), grills and
     a drinks cart. Its beer-and-snail shop later got `SignQuanOc` (see the signs below).
   - Theme 6 (`build_villa_street.py`, `ResidentialA`–`C`: 13.8–15.9 k triangles). `VillaA`–`C` behind their front
     walls and gates (folding iron or sliding steel), each with its bougainvillea (part of the villa: only the villa
     knows which stretch of wall is clear of its gate), a scooter in VillaA's yard. `TubeHouseG` is the one shop. A
     light `StreetTree` lines the curb and the promenade. `FarLowHouseA`–`B` and `FarHouseD` across the canal.
     `Theme.Flags` keeps the flags off houses that stand behind walls.
5. Theme 7 (dressing only), then a Gate 2 re-measure on level 7 at night. Built (`build_storm_dressing.py`,
   `StormA`–`C`: 16.3–18.0 k triangles, under level 1's 23.7 k). Theme 6's houses and far bank; the lit windows need
   no model of their own (PaletteNight.mat makes the window swatch glow). `TreeBent` on both sides, all leaning
   toward the canal (one wind), `FallenBranch`, `PlasticBag`, `StoolToppled` and `GutterFlood` (standing water on the
   asphalt against the kerb). Every level now rides its own street; level 1 keeps theme 1.
   **Open:** the Gate 2 re-measure: a Web build opened on level 7 in a downpour, on the integrated-GPU laptop, at High
   and Low. The segments cost less than level 1's, the lamps are the same, so no new cost is expected from the street.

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

## 9. Signs for the level streets (2026-11-12)

`build_signs.py` renders `SignAtlas.png` at 1024 × 1024 (2 × 8 cells) with eight new made-up names, hung by
`StreetSegmentBuilder.HouseSigns` over the painted boards and sign bands of the new houses: `SignNhaThuocAnTam`,
`SignNganHang`, `SignBaoHiem` (OfficeBlockA–C), `SignDienThoai` (GlassShopFront), `SignQuanOc` (EateryFrontB),
`SignCaPheMoc`, `SignTraSen` (CafeHouseA–B), `SignThoiTrang` (BoutiqueFront). The atlas is full again: a ninth sign
needs a third column or a second page. The eight old cells were re-rendered with Liberation Sans Bold (Arial's metrics,
on Linux), no visible change. Every segment was rebuilt, since each bakes its signs' atlas UVs into its merged mesh;
the eatery tarp now hangs from 2.85 m, under the signs. Heaviest segment: `MarketC`, 24.9 k triangles.

