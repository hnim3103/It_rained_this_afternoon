# Story plan — one rainy week in Saigon

Seven levels told as one short story: seven days, seven rides, each ending at a place with someone waiting. This plan
sets the story, what each level looks like, and the models each level needs. **Cutscenes are designed later**; the
arrival reactions below are one-line notes for that design, not scripts.
**Status: approved by the designer (2026-11-05).** Vietnamese lines are still drafts to be rewritten.
The GDD's numbers per level (distance, time, limits, warnings, traffic) do not change.

## 1. The story in one paragraph

Minh, a 25-year-old man, works at him3107 studio, a small game studio, for a boss who notices every minute. Over one rainy week in the
monsoon season Minh rides the same kind of Saigon street every day: Monday late to work, Tuesday to a secret interview
at a bright new company, Wednesday to a first date with Lan at a café, Thursday home through rush hour to a family who
hears the good news, Friday to a friend's birthday through sudden showers, Saturday to pick Lan up under her father's
eye, and Sunday through a storm to bring Lan home to meet the family. Every arrival shows how Minh made it: dry, soaked,
or still wrapped in a poncho on a dry day — and the person waiting reacts.

**Through-lines**
- The **raincoat** is the running joke: the poncho saves you in the rain and embarrasses you in the sun.
- **Lan** appears on Wednesday, Saturday and Sunday; she remembers how Minh looked last time (a callback line, later).
- The **job**: Monday's boss, Tuesday's interview, Thursday's phone call with the offer. Sunday's family toasts it.
- Minh (male) is never seen from the front in play (first person); in arrival scenes Minh is the rider stand-in, face hidden
  by the helmet, so the player stays Minh.

## 2. The seven levels

Time of day uses the presets in `Docs/art_direction.md` §5 (that table's level column is updated by this plan, see §5).

| # | Day and time | Ride (GDD title) | Destination | Who waits | Light |
|---|---|---|---|---|---|
| 1 | Mon 7:40 | Sáng thứ Hai đi làm | him3107 studio, a game studio | Mr Hùng, the boss | Morning |
| 2 | Tue 9:00 | Đi phỏng vấn | Glass lobby of a new tech company | Ms Thảo, interviewer; a receptionist | Morning (brighter, Day sky) |
| 3 | Wed 18:30 | Đi hẹn hò | Garden café with fairy lights | Lan | Sunset |
| 4 | Thu 17:30 | Giờ tan tầm | Family house down a hẻm (alley) | Mum and Grandma at the gate | Afternoon (golden) |
| 5 | Fri 12:00 | Cơn rào bất chợt | Quán nhậu (street eatery) for Tuấn's birthday | Three friends, a cake | Noon |
| 6 | Sat 18:00 | Đón người yêu | Lan's family house | Lan and her strict father | Sunset → dusk |
| 7 | Sun 20:00 | Bão về | Minh's family house again, storm night | The whole family, the dog, Lan riding pillion | Night, storm |

### Level 1 — Monday: late for the boss
- **Intro (draft):** "Tám giờ vào làm. Sếp Hùng đứng cửa điểm danh từng người."
- **Destination:** the existing `OfficeEntrance` (sign: "him3107 studio", designer, 2026-11-06) against a grey office front.
- **People:** Mr Hùng (done: the boss); two colleagues hurrying in.
- **Reactions to design later:** dry — taps his watch, nods; wet — stares at the puddle; poncho on a dry day — stifles a laugh.
- **Street mood:** ordinary morning, light traffic, shop shutters half up.

### Level 2 — Tuesday: the secret interview
- **Intro (draft):** "Phỏng vấn lúc chín giờ. Ướt nhẹp mà bước vào phòng là coi như xong." (existing)
- **Destination:** a glass-fronted lobby with a modern logo wall (sign "CÔNG NGHỆ MÂY XANH", an invented name), a revolving or sliding door, a guard booth.
- **People:** Ms Thảo, a sharp interviewer with a tablet; a receptionist; a security guard holding umbrellas.
- **Reactions:** dry — handshake, "Mời vào"; wet — hands a towel, raised eyebrow; poncho — the guard helps peel it off.
- **Street mood:** cleaner business street, glass and a tower block at the end.

### Level 3 — Wednesday: first date
- **Intro (draft):** "Hẹn 7 giờ ở quán cà phê. Trùm áo mưa kín mít lúc trời tạnh là hết cơ hội." (GDD line; time moved to 18:30 so the sunset fits — confirm)
- **Destination:** a garden café: wooden gate, string lights, plants, small tables with rattan chairs.
- **People:** Lan at a table with two iced coffees; a waiter.
- **Reactions:** dry — she smiles and waves; wet — offers tissues, laughing; poncho — covers her face, can't stop laughing.
- **Street mood:** sunset, street lights flicking on, couples on bikes.

### Level 4 — Thursday: rush hour home, good news
- **Intro (draft):** "Tan tầm, đường kẹt cứng. Mẹ nhắn: về ăn cơm, có canh chua." 
- **Destination:** the mouth of a hẻm (alley) with a green metal gate, a family tube house, a motorbike-crammed front room.
- **People:** Mum in house clothes with a ladle; Grandma on a stool.
- **Reactions:** dry — "Về rồi hả con!"; wet — Mum scolds the wet floor; poncho — Grandma asks if it's raining inside.
- **Story beat:** after the scene, Minh's phone rings: the job offer (a text card, no model).
- **Street mood:** dense rush-hour traffic (GDD's 2.0 vehicles/s), golden low sun, exhaust haze.

### Level 5 — Friday: birthday through sudden showers
- **Intro (draft):** "Sinh nhật thằng Tuấn. Trời Sài Gòn chiều nay đổi mặt nhanh hơn người yêu cũ." 
- **Destination:** a quán nhậu: plastic tables on the sidewalk, a tarp roof, a beer crate stack, a grill smoking.
- **People:** Tuấn in a party hat, two friends, a birthday cake with candles.
- **Reactions:** dry — cheers and clinking glasses; wet — everyone is wet too, they cheer anyway; poncho — they take photos.
- **Street mood:** noon, bright between showers, puddles drying.

### Level 6 — Saturday: picking Lan up
- **Intro (draft):** "Đón Lan lúc sáu giờ. Mây đen dọa hoài mà chẳng chịu mưa." (existing, name added)
- **Destination:** Lan's family house: a neat two-storey house with a folding iron gate, bougainvillea over the wall, a scooter in the yard.
- **People:** Lan ready to go; her father in a singlet, arms crossed, reading glasses on his head.
- **Reactions:** dry — father grunts approval; wet — father hands an old towel, unimpressed; poncho — father lends a nicer raincoat.
- **Street mood:** dusk, quieter residential street, many false-alarm clouds (GDD: 35 % false alarms).

### Level 7 — Sunday: the storm, bringing Lan home
- **Intro (draft):** "Bão về. Lần này trời chơi thật. Cả nhà đang chờ Lan ăn cơm."
- **Destination:** Minh's family house (Level 4's set at night, lights on, a table laid inside).
- **People:** Mum, Dad, Grandma, a little brother, the dog; Lan rides as a pillion passenger (seen in the stand-in shot).
- **Reactions:** dry — the family claps; wet — everyone rushes out with towels; poncho — the little brother asks for a photo.
- **Ending:** a short closing card after the result (designed with the cutscenes).
- **Street mood:** night storm: lamps on, wind-bent trees, a fallen branch at the curb, flooded gutters.

## 3. Models per level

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
