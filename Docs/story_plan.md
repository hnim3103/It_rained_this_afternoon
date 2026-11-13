# Story plan — one rainy week in Saigon

Seven levels told as one short story: seven days, seven rides, each ending at a place with someone waiting. This plan
sets the story, what each level looks like, and the models each level needs.

**Status of §1–2 and "Changes from v1" (Story v2): approved by the designer, 2026-11-13.** It answers the designer's
note of 2026-11-13 ("they should get the interview before they go to work"). Decisions the same day: him3107 studio
is Mây Xanh's game studio in its own office (two sets: the tower lobby for the interview, the office for the first
day); titles "Sáng thứ Hai đi chợ" (level 1) and "Ngày đầu đi làm" (level 4); all three light changes (level 2 Noon,
level 5 Afternoon, level 6 a new Dusk preset); level 3's colonial old quarter is built (the six new models). The job
starts on Thursday, two days after the interview. Story v1 was approved on 2026-11-05 and
is in Git history; §3–7 below are still v1 and are marked where v2 makes them stale.
The levels' numbers (distance, time, limits, weather, traffic; `Docs/development_plan.md` §4.3, §6) do not change:
each level keeps its slot and its pressure, and the story moves around them. The scene beats below are intents for
the dialogue writer, not final lines.

## 1. The story in one paragraph

Minh, 25, graduated last year and still has no job; he lives with his family down Hẻm 42, and the family is running
out of patience. **Monday** morning Mum sends him to the market, and when he gets home with the groceries Grandma asks
the two questions of the week: when will he have a job, and when will he bring a girl home? At the gate his phone
buzzes: his old friend Tuấn has passed his CV to Mây Xanh, a tech company, and the interview is tomorrow.
**Tuesday** afternoon he must walk into a glass lobby dry; he gets the job (a card: start Thursday at him3107 studio,
Mây Xanh's game studio, head of studio Mr Hùng). With a job at last, on **Wednesday** he dares to ask out Lan, the
classmate he has liked since university, to a café on an old colonial street at sunset. **Thursday** is his first
day: the morning rush hour, and Mr Hùng counting the minutes at the door. **Friday** after work it is Tuấn's birthday
at a street eatery, through the late-afternoon showers, and Minh owes him a round. **Saturday** evening Minh picks Lan
up for a second date and meets her strict father, under clouds that threaten all evening. **Sunday** night, through
the storm, he rides Lan home to the family dinner: a job and a girl for Grandma, both answered in one week. Every
arrival shows how Minh made it (dry, soaked, or still wrapped in his poncho on a dry day) and the people waiting
react.

**Through-lines**
- The **job**, in a natural order: the tip (Mon) → the interview (Tue) → the offer (Tue, card) → the first day (Thu)
  → thanking Tuấn (Fri) → the family's toast (Sun).
- **Lan**: the first date only once he has a job (Wed) → her father (Sat) → his family (Sun, riding pillion).
- The **family** opens and closes the week: Monday's two questions are both answered on Sunday.
- The **raincoat** is the running joke: it saves you in the rain and makes a fool of you in the sun. Mum's market run
  teaches it (Mon), Lan laughs at it (Wed), Lan's father lends Minh a better one (Sat), and on Sunday everyone is glad
  of it.
- Minh (male) is never seen from the front: first person in play; in arrival scenes, helmet on, visor down.

## 2. The seven levels

| # | Day and time | Ride (title) | Destination | Who waits | Light | Street theme | Pressure, and why the story has it |
|---|---|---|---|---|---|---|---|
| 1 | Mon 7:00 | Sáng thứ Hai đi chợ (new) | Minh's family house, Hẻm 42 | Mum, Grandma | Morning | Morning market | Tutorial: the lowest stakes of the week, only breakfast waits |
| 2 | Tue 13:30 | Đi phỏng vấn | Mây Xanh's glass lobby | Ms Thảo, receptionist, guard | Noon (was Morning) | Glass business street | Wet limit 40: nobody walks into an interview dripping |
| 3 | Wed 18:30 | Đi hẹn hò | Garden café | Lan, a waiter | Sunset | **Colonial old quarter (rebuilt)** | Embarrassment 25: a poncho under a clear sky ends a first date |
| 4 | Thu 7:40 | Ngày đầu đi làm (new; was Giờ tan tầm) | him3107 studio | Mr Hùng; Toàn, Mai inside | Morning (was Afternoon) | Everyday tube-house street at rush hour | 2.0 vehicles/s: the morning rush on day one, and a boss who counts minutes |
| 5 | Fri 17:30 | Cơn rào bất chợt | Quán nhậu, Tuấn's birthday | Tuấn, Khoa, Vy | Afternoon (was Noon) | Eatery street | Sudden downpours, 2 s warnings: the classic after-work Saigon shower |
| 6 | Sat 18:15 | Đón người yêu | Lan's family house | Lan, her father | Dusk (optional new preset; was Sunset) | Quiet villa street | 35 % false alarms and low limits: clouds bluff all evening, and her father judges both the wet and the poncho |
| 7 | Sun 19:00 | Bão về | Minh's family house at night | The whole family, the dog; Lan pillion | Night, storm | Storm night | Everything at once, the longest ride, on the evening that matters most |

### Level 1 — Monday 7:00: home from the market
- **Story beat.** Jobless Minh is sent to the market at dawn ("đi chợ cho mẹ"); Mum and Grandma wait for the groceries
  to cook breakfast. It sets up the week: Grandma's two questions, then Tuấn's text about the interview.
- **Intro idea.** Mum's errand doubles as the tutorial hint: the sky is blue, but Mum told him to take the raincoat
  anyway.
- **Destination.** `FamilyHouse` (sign "HẺM 42"): the alley mouth, the green gate, the crammed front room.
- **Who waits.** Mum at the gate, ladle in hand; Grandma on her stool.
- **Why this slot's pressure fits.** Nothing worse than a scolding is at stake: the gentlest weather and the widest
  limits match a ride home with the vegetables.
- **Outcomes (gist).**
  - Victory: Mum is pleased and needles him ("who will go to the market once you have a job?"); Grandma asks when he
    will bring a girlfriend home. **Card:** the phone buzzes with Tuấn's text: CV sent to Mây Xanh, interview tomorrow
    at 13:30.
  - Late: breakfast has become lunch; Mum hands on hips, Grandma makes do.
  - Soaked: Mum stops him at the door: a wet floor and wet vegetables.
  - Embarrassed: Grandma looks up at the clear sky, then at the poncho (v1 level 4's line fits as it is).
- **Street mood.** The neighbourhood waking up: market stalls, tarps, crates, breakfast smoke.

#### Theme brief — "Chợ sáng": the neighbourhood wakes up
- **Mood.** Busy, friendly, low stakes: the street belongs to the people who live on it.
- **Time and light.** Morning preset: sun 25° from the east, behind-left, warm `FFE8C8`; cool ambient `B8C8D8`; clear
  blue sky (Sky clear 24); long soft shadows ahead; lamps off; a thin haze of cooking smoke.
- **Architecture.** Signed tube houses E–H mixed with café houses, shoulder to shoulder, 2–4 floors, shutters fully up,
  a narrow alley gate every few houses; dense, no gaps.
- **Sidewalk and promenade.** Fruit and vegetable stalls under blue and orange tarps, crate stacks, a cane-juice cart;
  today's promenade, a denser far bank.
- **Destination set.** `FamilyHouse` at the mouth of Hẻm 42.
- **Signature details.** A row of tarps at head height, colour from the produce, alley gates: "market morning" at a
  glance.
- **Palette.** Tarp blue 12, tarp orange 13, wall pink 3, wall mint 2, wood brown 15, tree green 21, sky clear 24.
- **Reuse.** Street theme 4 (`MarketA`–`C`), moved here from level 4; `FamilyHouse`; `Mum`, `Grandma`; prop `Ladle`.
- **New models.** None. Optional: `GroceryBag`, a nylon bag of greens hanging from the stand-in bike's handlebar in the
  arrival shot (≤ 150 triangles).

### Level 2 — Tuesday 13:30: the interview
- **Story beat.** Tuấn's tip from Monday: Minh's first real interview, at Mây Xanh, a tech company in a glass tower.
- **Intro idea.** Today's line with the new time: interview at half past one; walk in soaked and it is over before it
  starts.
- **Destination.** `TechLobby` (sign "CÔNG NGHỆ MÂY XANH"): glass front, logo wall, guard booth.
- **Who waits.** Ms Thảo, the HR interviewer; the receptionist; the guard with the umbrellas.
- **Why this slot's pressure fits.** Wet limit 40, the lowest of the game: a candidate in a soaked shirt in an
  air-conditioned lobby is the loss everyone recognises. Coat early.
- **Outcomes (gist).** v1's four scenes stand (Thảo welcomes him / the guard says she has moved on to the next
  candidate / a towel and "let's do next week" / the guard peels off the poncho). New: Victory ends on the **offer
  card**, moved here from v1 level 4: that evening an email from Mây Xanh: hired, as a developer at him3107 studio,
  Mây Xanh's game studio; start Thursday at 8:00, Mr Hùng will meet him.
- **Street mood.** Clean, cool, a little intimidating: the old neighbourhood left behind.

#### Theme brief — "Kính và tham vọng": glass and ambition
- **Mood.** Cool, orderly, intimidating: a world Minh wants to belong to.
- **Time and light.** Noon preset (moved from Morning): sun 70° overhead, white `FFFFFF` × 1.1, short hard shadows,
  bright ambient `C8D0D8`; lamps off; glare on glass, the hottest hour before the afternoon rain.
- **Architecture.** Glass and blue-grey office blocks: a bank, an insurance office, a pharmacy chain, a phone shop behind
  glass, a tower block at the end; tall, regular, wide plots, few shops.
- **Sidewalk and promenade.** Planter boxes, a bus shelter, benches, trimmed trees; towers on the far bank.
- **Destination set.** `TechLobby`.
- **Signature details.** Repeating window grids and clean sidewalks with hardly a stool: the one street without street
  life.
- **Palette.** Wall blue grey 4, window dark 6, metal grey 7, sign blue 10, wall cream 0, tree dark 22.
- **Reuse.** Street theme 2 (`BusinessA`–`C`, unchanged); `TechLobby`; `Thao`, `Receptionist`, `Guard`; prop `Towel`.
- **New models.** None.

### Level 3 — Wednesday 18:30: the first date
- **Story beat.** Hired the day before, Minh finally asks Lan out: a café on an old colonial street at sunset.
- **Intro idea.** The GDD's line ("Hẹn 7 giờ… trùm áo mưa kín mít lúc trời tạnh là hết cơ hội") with half past six.
- **Destination.** `GardenCafe` (sign "CÀ PHÊ VƯỜN HOA GIẤY").
- **Who waits.** Lan at a table with two iced coffees; a waiter.
- **Why this slot's pressure fits.** Embarrassment limit 25, the lowest: drizzle-heavy weather tempts the coat, and a
  poncho under a clear sky ruins a first date, while a little damp is forgiven.
- **Outcomes (gist).** v1's four scenes stand (she waves / she is on her third coffee / tissues, laughing / she covers
  her face, laughing). Victory may add Lan congratulating him on the job, so the date visibly follows Tuesday.
- **Street mood.** Golden, slow, romantic.

#### Theme brief — "Phố cũ hoàng hôn": the old quarter at sunset (street rebuilt)
- **Mood.** Romantic and nostalgic; the designer's example: "sunset, with many vintage buildings".
- **Time and light.** Sunset preset: sun 8° straight ahead, orange `F29E5C` × 0.9, mauve ambient `8A7A88`, dusk orange
  sky (27); street lamps and string lights on, warm points of light against the low sun.
- **Architecture.** French colonial-era shophouses and small villas (1920s–50s, the Quận 1 and Quận 3 kind): 2–3
  floors, ochre and cream stucco, tall arched openings with green louvred shutters, wrought-iron balconies, mouldings
  and cornices, terracotta tile roofs, a café on a ground floor here and there. Fewer, wider houses and little
  signage: old painted boards, no light boxes.
- **Sidewalk and promenade.** Café chairs and small tables, potted plants, a flower stand, string lights between
  balconies; old lamp posts and benches on the promenade; tall old street trees (dầu, me) in a row.
- **Destination set.** `GardenCafe`, unchanged (its wooden gate and string lights already fit).
- **Signature details.** Yellow walls and green shutters in the orange light, arches, a high canopy of old trees: the
  only street with no tube houses.
- **Palette.** Wall yellow 1, wall cream 0, sign green 11 and tree dark 22 (shutters), tarp orange 13 (roof tiles),
  wood brown 15, metal grey 7 (ironwork), dusk orange 27.
- **Reuse.** From theme 3: `CafeChairSet`, `StringLights`, `FlowerStand`, `PromenadeLamp`, `Bench`; `CafeHouseA`–`B`
  may stay as one house in four. `GardenCafe`; `Lan`, `Waiter`; prop `Phone`.
- **New models** (one Blender script, e.g. `RawAssets/Houses/build_colonial_street.py`; then `CafeA`–`C` rebuilt,
  each ≤ 25 k triangles):

  | Name | What it is | Triangles |
  |---|---|---|
  | `ColonialShophouseA` | 2 floors, ochre; three arched ground-floor openings with green shutters, iron balcony, tile roof | ≤ 1,500 |
  | `ColonialShophouseB` | 3 floors, cream; a café on the ground floor, a long balcony with turned balusters | ≤ 1,500 |
  | `ColonialVilla` | A small two-storey villa behind a low wall and pillared gate, hipped tile roof | ≤ 2,000 |
  | `ColonialCorner` | A rounded corner building with a small domed turret: the one landmark, at the street's end | ≤ 2,500 |
  | `OldStreetTree` | A tall straight trunk with a high faceted canopy over the sidewalk | ≤ 600 |
  | `PaintedSignBoard` | A small painted board fixed flat to a facade (one sign-atlas cell) | ≤ 50 |

### Level 4 — Thursday 7:40: the first day
- **Story beat.** The offer said Thursday, 8:00. The morning rush is at its worst, and Mr Hùng counts the minutes at
  the door. v1's level 1 scenes move here and read even better on a first day.
- **Intro idea.** First day at the studio: eight o'clock sharp, and the whole city is on the road at once.
- **Destination.** `OfficeEntrance` (sign "him3107 studio") and the cut to `OfficeInterior`.
- **Who waits.** Mr Hùng, head of studio; inside, the coworkers Toàn and Mai.
- **Why this slot's pressure fits.** Dense rush-hour traffic (2.0 vehicles/s) is the morning commute; being late on
  the first day is the loss, and the boss is at the door.
- **Outcomes (gist).** The designer's four scenes keep their shape (§7): Victory (the boss concedes: on time in this
  weather, worth the 5-million salary, now a trial salary), Late (inside: "what time is it, docked pay", on day one),
  Soaked (the coworkers laugh at the new guy; the "Minh" line can stay, Hùng has just introduced him), Embarrassed ("a
  private storm over our office"). Only on time does the boss wait at the door.
- **Street mood.** The everyday Saigon street at rush hour: shutters going up, breakfast carts, wires overhead.

#### Theme brief — "Giờ cao điểm": the morning crush
- **Mood.** Crowded, loud, hurried: the city everybody commutes through.
- **Time and light.** Morning preset (as v1 level 1): sun 25° behind-left, warm on the facades, cool ambient; a light
  exhaust haze; lamps off.
- **Architecture.** Today's street: narrow tube houses A–H, 3–5 floors, loud shop signs, tangled power lines, tower
  blocks behind; the densest, most vertical skyline of the week.
- **Sidewalk and promenade.** Stools, food carts, parked bikes packed tight; today's promenade and far bank.
- **Destination set.** `OfficeEntrance` + `OfficeInterior`.
- **Signature details.** Wires and signs at every height, and a wall of bikes in the traffic itself.
- **Palette.** All wall swatches 0–4, sign red 8 and yellow 9, power line black 23, concrete stain 5.
- **Reuse.** Street theme 1 (`SegmentA`–`D`), moved here from level 1; `OfficeEntrance`, `OfficeInterior`; `Boss`,
  `Coworker1`, `Coworker2`; prop `Cigarette`.
- **New models.** None.

### Level 5 — Friday 17:30: Tuấn's birthday
- **Story beat.** The end of Minh's first (short) week; Tuấn, whose tip got him the job, celebrates his birthday at a
  street eatery after work. Minh owes him, and the friends know about the new salary.
- **Intro idea.** Today's line: Saigon's afternoon sky changes faster than an ex.
- **Destination.** `QuanNhau` (sign "QUÁN NHẬU BA TÈO").
- **Who waits.** Tuấn in a party hat, Khoa and Vy.
- **Why this slot's pressure fits.** The late-afternoon shower is Saigon's most familiar weather: sudden downpours with
  2 s warnings. The friends forgive anything except missing the toast.
- **Outcomes (gist).** v1's four scenes (cheers / a three-glass penalty / everyone is wet anyway, cheers / photos).
  Victory gains the job beat: tonight the one with the new job pays.
- **Street mood.** Golden low sun through grill smoke, puddles from the last shower.

#### Theme brief — "Nhậu chiều thứ Sáu": smoke and golden light
- **Mood.** Loud, warm, celebratory: the week is over.
- **Time and light.** Afternoon preset (moved from Noon): sun 40° ahead-right, golden `FFE0B0`, ambient `C0C0C8`;
  grill smoke and steam backlit; lamps off.
- **Architecture.** Eateries in low tube houses with smoke-blackened fronts: cơm tấm, bún bò, a beer-and-snail shop,
  long tarp roofs over the sidewalk.
- **Sidewalk and promenade.** Rows of plastic tables and stools, grills, a drinks cart; today's promenade.
- **Destination set.** `QuanNhau`.
- **Signature details.** Red stools in rows under tarps, smoke in the low sun.
- **Palette.** Plastic stool red 14, tarp blue 12, sign yellow 9, concrete stain 5, wood brown 15.
- **Reuse.** Street theme 5 (`EateryA`–`C`, unchanged); `QuanNhau`; `Tuan`, `Friend1`, `Friend2`; props `BeerGlass`,
  `Phone`.
- **New models.** None. Optional: `BirthdayCake` (≤ 200 triangles; in v1's list, not built yet).

### Level 6 — Saturday 18:15: picking Lan up
- **Story beat.** The second date: Minh picks Lan up at home and meets her father for the first time. The father has
  heard about the new job and wants to see what kind of young man this is.
- **Intro idea.** Today's line: dark clouds threatening all evening, never quite raining.
- **Destination.** `LanHouse`.
- **Who waits.** Lan, ready to go; her father at the gate, arms crossed.
- **Why this slot's pressure fits.** 35 % false alarms and both limits low (wet 45, embarrassment 35): the father
  judges a soaked shirt and a needless poncho alike, so every warning is a real dilemma.
- **Outcomes (gist).** v1's four scenes (a grunt of approval / "six o'clock is six o'clock" / an old towel / his own,
  nicer raincoat). Victory may add the father's question about the new job.
- **Street mood.** Quiet, leafy, a little posh: walls and gates, bougainvillea, a sky that keeps bluffing.

#### Theme brief — "Phố biệt thự chạng vạng": the quiet street at dusk
- **Mood.** Hushed and tense: polite houses, a sky full of bluff.
- **Time and light.** A new **Dusk** preset (data only, optional; otherwise Sunset): the sun just under the horizon, no
  sun disc; ambient purple-grey between `8A7A88` and `283048`; overcast sky with a pink band at the horizon; street
  lamps on and the first windows lit (the night window glow at half). It keeps level 6 apart from level 3's gold.
- **Architecture.** Two-storey villas behind front walls and iron gates, one shop (tube house G), wide gaps, trees.
- **Sidewalk and promenade.** Street trees, a scooter in a yard, a tea-leaf bin; more trees and low houses across the
  canal.
- **Destination set.** `LanHouse`.
- **Signature details.** Bougainvillea over the walls, folding gates, empty sidewalks, lamps coming on.
- **Palette.** Wall cream 0, wall pink 3, sign red 8 (bougainvillea), tree green 21 and dark 22, sky overcast 25,
  night navy 28.
- **Reuse.** Street theme 6 (`ResidentialA`–`C`, unchanged); `LanHouse`; `Lan`, `LanFather`; prop `Towel`.
- **New models.** None (Dusk is a `TimeOfDay` asset).

### Level 7 — Sunday 19:00: the storm, bringing Lan home
- **Story beat.** The Sunday family dinner: Minh brings Lan home (Grandma's Monday wish) and the family toasts the job.
  The storm breaks on the way. Lan rides pillion from her house, so she is on the bike in every outcome (this answers
  v1's open question).
- **Intro idea.** The storm is here, for real this time; the whole family is waiting to eat with Lan.
- **Destination.** `FamilyHouseNight`.
- **Who waits.** Dad, Mum, Grandma, little brother Bi, the dog Lu; Lan gets off the pillion.
- **Why this slot's pressure fits.** The longest ride with every pressure at once, on the evening that matters most.
- **Outcomes (gist).** v1's four scenes (the family claps and Lan greets them / they have eaten and Bi ate his share /
  towels for both / Bi wants a photo). Victory: Grandma's line closes Monday's question. The **closing card** is
  rewritten for the new week (market, interview, date, first day…).
- **Street mood.** Lan's quiet street in a storm, then the lights of home.

#### Theme brief — "Bão đêm": the storm night
- **Mood.** Wild outside, warm at the end: lit windows as the goal.
- **Time and light.** Night preset: sun off, lamps `FFD9A0`, ambient `283048`, night-navy sky (28), lightning; lit
  windows from the night palette's glow.
- **Architecture.** Theme 6's villas with lit windows (the ride starts in Lan's neighbourhood).
- **Sidewalk and promenade.** Bent trees all leaning one way, fallen branches, a toppled stool, flying plastic bags,
  flooded gutters.
- **Destination set.** `FamilyHouseNight`.
- **Signature details.** Everything leaning in the wind, standing water at the kerb, warm windows.
- **Palette.** Night navy 28, sky storm 26, asphalt wet 17, tree dark 22, the window glow.
- **Reuse.** Street theme 7 (`StormA`–`C`, unchanged; Gate 2 was measured on it); `FamilyHouseNight`; `Dad`, `Mum`,
  `Grandma`, `Brother`, `Dog`, `Lan`; props `Towel`, `Phone`.
- **New models.** None.

## Changes from v1

**Why.** In v1 Minh rode to his job on Monday and to an interview at another company on Tuesday; the designer found
that unnatural (2026-11-13). In v2 Minh has no job at the start, so the job comes in its natural order: tip →
interview → offer → first day. On the same day the designer asked for a theme brief per level, good enough to model
from (the "Theme brief" subsections above).

| Level | v1 | v2 | What moves |
|---|---|---|---|
| 1 | Mon, to work: office, Hùng | Mon, home from the market: family house, Mum and Grandma | v1 level 4's story, set and cast come here |
| 2 | Tue 9:00 interview, Morning | Tue 13:30 interview, **Noon** | Gains the offer card (from v1 level 4's Victory) |
| 3 | Wed date, café street | Wed date, **colonial old quarter (street rebuilt)** | Story unchanged |
| 4 | Thu, rush hour home: family, the offer call | Thu, **first day at work: office, Hùng** | v1 level 1's story, set, cast and four scenes come here |
| 5 | Fri 12:00 birthday, Noon | Fri 17:30 birthday, **Afternoon** | Story unchanged; a job beat added |
| 6 | Sat 18:00 pick-up, Sunset | Sat 18:15 pick-up, **Dusk** (optional new preset) | Story unchanged; the father asks about the job |
| 7 | Sun storm, Lan home | Same | Closing card rewritten |

**Assets per level in v2** (all exist unless marked):

| Level | Story content (today's asset) | Destination | Cast | Street segments | Time of day | Sign |
|---|---|---|---|---|---|---|
| 1 | `Level04Story` | `FamilyHouse` | `Mum`, `Grandma` | `MarketA`–`C` (from level 4) | Morning | HẺM 42 |
| 2 | `Level02Story` | `TechLobby` | `Thao`, `Guard`, `Receptionist` | `BusinessA`–`C` | Noon | CÔNG NGHỆ MÂY XANH |
| 3 | `Level03Story` | `GardenCafe` | `Lan`, `Waiter` | `CafeA`–`C` **rebuilt as the colonial street** | Sunset | CÀ PHÊ VƯỜN HOA GIẤY |
| 4 | `Level01Story` | `OfficeEntrance` + `OfficeInterior` | `Boss`, `Coworker1`, `Coworker2` | `SegmentA`–`D` (from level 1) | Morning | him3107 studio |
| 5 | `Level05Story` | `QuanNhau` | `Tuan`, `Friend1`, `Friend2` | `EateryA`–`C` | Afternoon | QUÁN NHẬU BA TÈO |
| 6 | `Level06Story` | `LanHouse` | `Lan`, `LanFather` | `ResidentialA`–`C` | **Dusk (new asset)** or Sunset | 42 |
| 7 | `Level07Story` | `FamilyHouseNight` | `Dad`, `Brother`, `Grandma`, `Mum`, `Dog`, `Lan` (pillion) | `StormA`–`C` | Night | HẺM 42 |

**Art to rebuild.** **Level 3's street changes:** theme 3 becomes the colonial old quarter: the six new models in
level 3's brief, then `CafeA`–`C` rebuilt from them and theme 3's café dressing (≤ 25 k triangles each).
**Levels 1 and 4 swap streets** (theme 4 ↔ theme 1): only `LevelStory._streetSegments` changes, no model. Every other
street, set and character is reused as it is.

**New models.** Required: the six colonial pieces for level 3. Optional: `GroceryBag` (level 1), `BirthdayCake`
(level 5). No new character, no new destination set. One optional new `TimeOfDay` asset (Dusk), which is data.

**For whoever implements it (not this branch).** Levels 1 and 4 trade whole stories: swapping the two `LevelConfig`s'
`_story` references (and the two `Seed(...)` calls in `StorySeeder`) keeps each story's tuned cast positions and the
office cut. Titles, intros, the moved offer card and the closing card change in the level data and the seeder. GDD §6's
titles for levels 1 and 4, and `Docs/art_direction.md` §5's level column (Morning 1 and 4; Noon 2; Afternoon 5;
Sunset 3; Dusk or Sunset 6; Night 7), follow once the designer approves.

**Open for the designer.**
1. **Two buildings, one employer.** The interview is at Mây Xanh's glass tower and the job at him3107 studio, presented
   as Mây Xanh's game studio in its own office (HR at head office, the team elsewhere: common in Saigon). The
   alternative, him3107 studio renting a floor of the glass tower, would make day one reuse `TechLobby` and leave the
   office front unused.
2. **Offer speed.** Interview on Tuesday, start on Thursday: fast, but believable for a small studio with a project in
   a hurry.
3. **Titles.** "Sáng thứ Hai đi chợ" (1) and "Ngày đầu đi làm" (4); "Giờ cao điểm" is the alternative for 4.
4. **Light changes** for levels 2 (Noon), 5 (Afternoon) and 6 (new Dusk) are optional; they spread the week over five
   or six lights instead of three Mornings and two Sunsets.
5. **The colonial street** is the only new art. If it costs too much, level 3 keeps theme 3 and only its light brief
   applies.

## 3. Models per level

**Stale since Story v2 (2026-11-13):** this v1 table numbers the levels as v1 did (office = 1, family house = 4); all
of it is built. v2's new models are listed in level 3's theme brief (§2) and in "Changes from v1".

New models only; the street kit, traffic, people, boss and office entrance already exist. Characters are built like the
boss: **separate body parts with pivots at the joints** so the game can pose them from code, ≤ 2,500 triangles each.
A destination set is placed at the curb at the level's end; ≤ 6,000 triangles.

| # | Destination set | Characters | Level-only props |
|---|---|---|---|
| 1 | Office front (reuse `OfficeEntrance` + a grey office facade) | Mr Hùng (done), 2 colleagues | Time clock, briefcase |
| 2 | `TechLobby`: glass front, logo wall, sliding door, guard booth | Ms Thảo, receptionist, guard | Umbrella stand, potted monstera |
| 3 | `GardenCafe`: wooden gate, string lights, plants, rattan tables | Lan, waiter | Two iced coffees, menu board |
| 4 | `FamilyHouse` + `HemGate` (alley gate, crammed front room) | Mum, Grandma | Ladle, rice cooker, family altar glow |
| 5 | `QuanNhau`: tarp roof, plastic tables, grill, crates | Tuấn, 2 friends | Cake, beer bottles, balloons |
| 6 | `LanHouse`: two storeys, folding iron gate, bougainvillea wall | Lan (reuse), her father | Scooter in the yard |
| 7 | `FamilyHouse` at night (reuse level 4 set, lit windows) | Dad, little brother, the dog (Mum, Grandma, Lan reused) | Storm debris: fallen branch, flying plastic bag |

**Shared work first:** a **character generator** — one Blender script that builds a segmented character from a
description (height, build, skin, hair, clothes colours, accessories) with the boss's joint layout — so the 13 new
characters stay consistent and cost little each.

**Order (each a background agent, as for the street):**
1. Character generator + Lan + Mum (they appear in 2–3 levels each).
2. Destination sets 2–3 (`TechLobby`, `GardenCafe`).
3. `FamilyHouse` + `HemGate`, `QuanNhau`, `LanHouse`.
4. Remaining characters (Thảo, receptionist, guard, waiter, Grandma, Tuấn and friends, Lan's father, Dad, brother, dog).
5. Level props and storm debris.

## 4. What the game needs to show it (code, after the models)

- `LevelConfig` gains a **story section**: the destination set prefab, its sign text, the characters standing at it,
  the time-of-day preset, and the three arrival lines. One `LevelStory` asset per level under `Data/Levels/`.
- **Time of day per level**: a `TimeOfDay` asset per preset (sun angle and colour, ambient colours, sky material,
  street lamps on or off); `WeatherGreybox` darkens from the level's preset instead of the scene's.
- **Destination placement**: the set stands at the curb at `Distance + ParkDistance`; the street segment there leaves a
  gap for it (the builder already makes alley gaps).
- **Night**: street lamps and lit windows for levels 6–7 (an emissive window colour on the palette, lamp lights pooled).
- The arrival scene itself (camera, poses, timing) is designed later, on top of this.

## 5. Changes this plan makes to other documents (once approved)

**Stale since Story v2:** these were v1's changes; v2's (lighting column, GDD titles, level data) are listed in
"Changes from v1".

- `Docs/art_direction.md` §5: level column of the lighting table → Morning 1–2, Sunset 3 and 6, Afternoon 4, Noon 5,
  Night 7.
- `Assets/Scripts/Editor/LevelSeeder.cs` and the level assets: the drafted intros above.
- `Docs/development_plan.md` §0 "Arrival": link to this plan for the per-level destinations.

## 6. Decisions (designer, 2026-11-05)

1. Minh is male.
2. Level 3 is at 18:30, so the date happens at sunset.
3. Company names on signs are invented ("MÂY XANH"); check none collides with a real brand before release. Minh's own company
   is the designer's him3107 studio (2026-11-06).
4. Lan rides pillion in level 7 (a seated passenger on the stand-in bike in the arrival shot).

## 7. Arrival cutscenes (designer, 2026-11-06)

Replaces the placeholder arrival shot. Every level ends in a short scripted scene at its destination, one per
outcome.

**Story v2 note (2026-11-13):** the system below is unchanged, but the level numbers in the scene tables are v1's. In
v2, "Level 1 (Monday, the boss)" becomes **level 4 (Thursday, the first day)**, and "Level 4: Thursday, home for
dinner" becomes **level 1 (Monday, home from the market)**; the job-offer card moves from that scene's Victory to
level 2's. The lines are v1 drafts for the dialogue writer to rework from §2's beats.

**Trigger.** Past an invisible threshold before the destination, the game takes over: the bike rides itself to the
curb (the existing auto-park).

**Outcomes.** Four scenes per level:

| Outcome | When |
|---|---|
| Victory | Arrived in time, under both limits |
| Late | The clock ran out |
| Soaked | The wet meter filled |
| Embarrassed | The embarrassment meter filled |

A loss no longer ends the run on the road: the moment the player loses, the screen fades and that failure scene
plays at the destination, as if Minh arrived that way. If two limits are hit in the same frame, the existing order in
`LevelRun` decides (limits beat the finish line, and the finish line beats the clock).

**Shots, the same order every time.**
1. **From inside the destination, looking out** at the street. The bike enters from the left of the screen (the
   street runs +Z, the camera looks toward −X), parks in the middle, and Minh gets off.
2. **A second angle on Minh**, a medium shot or close-up, for his reaction.
3. **The scripted dialogue.** The people who wait speak in turn. Some scenes then cut to a third place (see the
   Level 1 soaked scene).

**Minh** keeps his helmet on, visor down, in every scene: we see his body and the raincoat, never his face, so the
player stays Minh. This needs one Minh model with a helmet, built with the character kit like the cast.

**Level 1 (Monday, the boss), the pattern for the others:**

| Outcome | Scene |
|---|---|
| Victory | The boss stands at the door, arms crossed, tapping his foot, smoking. Then he concedes: "Thời tiết thế này mà vẫn đến đúng giờ. Đúng là xứng đáng với mức lương 5 triệu!" (Despite this weather you made it on time. You really deserve your 5-million-VND salary!) |
| Late | The door is empty; Minh walks in. Inside the office the boss, standing in the aisle, scolds him: "Mấy giờ rồi hả? Tháng này trừ lương!" |
| Soaked | The door is empty; Minh walks in. Inside the office the coworkers laugh at him, soaked through: "Ha ha! Minh bơi tới công ty à?" |
| Embarrassed | The door is empty; Minh walks in, still in his poncho. Inside the office the boss, hands on hips, asks dryly: "Hôm nay công ty mình có bão riêng à?" (Is there a private storm over our office today?) |

Only on time does the boss wait at the door. On every failure the door is empty: Minh gets off, walks into the
office, and the scene cuts inside, where he walks in by the office door before the lines (designer, 2026-11-06).
So the boss is never both outside and inside.

All lines are drafts in the designer's voice, to be polished later.

### Levels 2–7: draft for review (2026-11-06)

**Status: draft by the developer, waiting for the designer's corrections.** Written on level 1's pattern: the
person waiting greets Minh on time; each failure picks who is there and how they react. Unlike level 1, every scene
plays at its destination: the café, the eatery and the family home are open to the street, so no new interior is
needed. "Empty" names who is missing from the door. Pose names marked * are new (list below).

**Level 2: Tuesday, the interview (Chị Thảo, the receptionist, the guard; tech lobby)**

| Outcome | Who, where, pose | Lines |
|---|---|---|
| Victory | Thảo at the glass door, one hand out (Welcoming*); the guard nods | Thảo: "Đúng giờ ghê! Mời anh vào, mình bắt đầu luôn nhé." |
| Late | Thảo is gone (empty); the guard at the door, arms crossed | Guard: "Chị Thảo vừa phỏng vấn người khác rồi cậu ơi." |
| Soaked | The receptionist holds out a towel (HoldingOut*, towel*); Thảo behind, hands on hips | Receptionist: "Anh lau tạm đi ạ." · Thảo: "…Mình dời sang tuần sau nhé." |
| Embarrassed | The guard reaches to help peel off the poncho (HoldingOut*); Thảo looking up | Guard: "Trời nắng mà cậu mặc áo mưa đi phỏng vấn à?" · Thảo: "Cẩn thận là tốt… nhưng không cần đến thế." |

**Level 3: Wednesday, the first date (Lan, the waiter; garden café)**

| Outcome | Who, where, pose | Lines |
|---|---|---|
| Victory | Lan stands up at her table and waves (Waving*), two iced coffees on it | Lan: "Anh tới rồi! Em gọi sẵn cà phê sữa đá nè." |
| Late | Lan seated, looking at her phone (LookingAtPhone*, phone*); the waiter with a tray | Lan: "Em đợi anh nửa tiếng rồi đó…" · Waiter: "Chị ấy gọi ly thứ ba rồi anh." |
| Soaked | Lan laughing, holding out tissues (HoldingOut*) | Lan: "Trời ơi, ướt hết rồi! Khăn giấy nè anh." |
| Embarrassed | Lan covers her face, laughing (CoveringFaceLaughing*) | Lan: "Trời có mưa đâu anh… ha ha ha!" |

**Level 4: Thursday, home for dinner (Mẹ, Bà nội; family house)**

| Outcome | Who, where, pose | Lines |
|---|---|---|
| Victory | Mẹ at the alley gate, ladle up (Waving*, ladle*); Bà on her stool | Mẹ: "Về rồi hả con! Rửa tay rồi ăn cơm, có canh chua." Then the phone rings: the job offer (a text card). |
| Late | Mẹ, hands on hips; Bà on her stool | Mẹ: "Cơm nguội hết rồi con ơi!" · Bà: "Thôi để bà hâm lại cho." |
| Soaked | Mẹ points at the floor (Scolding) | Mẹ: "Đứng đó! Nước nhỏ ướt hết nhà rồi kìa." |
| Embarrassed | Bà looks up at the sky, then at the poncho (LookingUp) | Bà: "Trong nhà mưa hay sao mà mặc áo mưa vậy con?" |

**Level 5: Friday, Tuấn's birthday (Tuấn, Khoa, Vy; street eatery)**

| Outcome | Who, where, pose | Lines |
|---|---|---|
| Victory | All three raise their glasses at the table (Cheers*, glass*) | Tuấn: "Tới rồi! Dô dô dô!" |
| Late | Tuấn points at three full glasses (Scolding); the others laugh (SeatedLaughing) | Tuấn: "Trễ rồi, phạt ba ly!" · Khoa: "Ba ly, không thương lượng!" |
| Soaked | Everyone cheers anyway (Cheers*) | Vy: "Ướt hết rồi thì nhậu luôn! Dô!" |
| Embarrassed | Khoa and Vy hold up their phones (PhonePhoto*, phone*) | Khoa: "Đứng yên đó, để tụi tao chụp tấm hình!" |

**Level 6: Saturday, picking Lan up (Lan, her father; Lan's house)**

| Outcome | Who, where, pose | Lines |
|---|---|---|
| Victory | The father at the gate, arms crossed, nods; Lan beside him waves (Waving*) | Bố Lan: "Ừm. Chở con bé cẩn thận." · Lan: "Đi thôi anh!" |
| Late | Lan has gone back inside (empty); the father alone at the gate, arms crossed | Bố Lan: "Sáu giờ là sáu giờ. Con bé vào nhà rồi." |
| Soaked | The father holds out an old towel (HoldingOut*, towel*) | Bố Lan: "Lau đi. Đừng để con bé ướt." |
| Embarrassed | The father holds out his own, nicer raincoat (HoldingOut*) | Bố Lan: "Áo đó cũ rồi, lấy cái của bác mà mặc." |

**Level 7: Sunday, the storm, Lan comes home (Bố, Mẹ, Bà nội, Bi, the dog; Lan rides pillion)**

| Outcome | Who, where, pose | Lines |
|---|---|---|
| Victory | The family at the door, clapping (Clapping*); Lan gets off the pillion | Bố: "Về rồi! Cả nhà vỗ tay nào!" · Lan: "Con chào hai bác ạ." Then the closing card. |
| Late | The family already at the table, eating (Seated) | Mẹ: "Cả nhà ăn xong hết rồi…" · Bi: "Em ăn luôn phần anh rồi!" |
| Soaked | Mẹ and Bố rush out with towels (HoldingOut*, towel*) | Mẹ: "Lấy khăn! Lấy khăn mau lên!" |
| Embarrassed | Bi holds up a phone (PhonePhoto*, phone*) | Bi: "Anh hai ơi, cho em chụp hình với!" |

**What this draft needs**
- **New poses (*):** Welcoming, Waving, HoldingOut, LookingAtPhone, CoveringFaceLaughing, Cheers, PhonePhoto,
  Clapping.
- **New props:** a towel, a phone, a beer glass, a ladle.
- **For the Victory scenes of levels 3, 6 and 7:** Lan's seated table pose, the father's nod, and Lan getting off the
  pillion.
- **Open:**
  - level 7 has Lan arrive on the pillion in every outcome; is that right for the failures too?
  - the job-offer card (level 4) and the closing card (level 7) are designed with the cutscenes (§2).

**Build order.** Level 1's four scenes first, as the pattern: the camera shots, Minh's dismount, the cast's poses
and props (the cigarette, the tapping foot), the dialogue box, the office cut. The other six levels follow on the
same system, each with its four scenes written here first.

**Open points**
- The timing of each shot, and whether the player can skip a scene (today Enter skips the arrival).
- Stars and progress are unchanged: only Victory unlocks the next level.
- Scenes for levels 2–7, written per level before each is built.
