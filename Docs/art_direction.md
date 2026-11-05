# Art direction — Mưa Ơi Đừng Rơi

Phase 2, task 1. The GDD (§8) sets low-poly flat colour; this brief turns that into rules every asset follows.
**Status: draft, waiting for the designer's approval of the brief and the test piece.**

## 1. Style statement

A Saigon side street in the rainy season, seen from a motorbike seat: narrow tube houses shoulder to shoulder, loud
shop signs, tarp awnings and tangled power lines, built from chunky low-poly blocks in flat colour. Shapes are simple
and slightly wider than life so they read at 16 m/s; the colour is warm and saturated in the sun and drains to grey
blue as the storm comes, so the sky itself is the weather warning. Nothing is textured: every surface is one flat
palette colour, and wetness comes only from shading (shine on the road, darker values, rain streaks).

## 2. Game frame

| | |
|---|---|
| Player fantasy | Weaving through a Saigon afternoon shower, trying to stay dry and not look silly |
| Camera | First person at 1.3 m eye height, FOV 60 → wider at speed; the street scrolls toward the camera |
| Engine | Unity 6000.4, URP (Mobile renderer for the Web), WebGL 2 |
| Native view | 1280 × 720 to 1920 × 1080 in a browser tab |
| What the player reads | The lane ahead and the curb (right), the sky colour, the mirrors, the hands and raincoat sleeves |

## 3. Visual system

- **Shape language.** Boxes and slabs with chamfer-free hard edges; a building is 4 m wide (or 3–6 m for variety),
  3 to 5 floors, with a strong horizontal rhythm: shop sign, awning, balconies, window hoods.
- **Silhouettes.** The roofline steps up and down from house to house; signs and awnings stick out toward the road so
  the street edge reads in the corner of the eye. Vehicles are boxes whose size says the type (motorbike, car, bus).
- **Values.** Road dark, walls light, signs saturated mid-values. The rider's lane must always be the darkest large
  shape on screen, so traffic (lighter, saturated) stands out against it.
- **Edges.** No outlines, no normal maps; the light's facets give the shape.
- **Detail budget.** Detail sits at the ground floor (shops, people, stools, carts), where the eye is; upper floors are
  windows and balconies only.
- **Variation.** No two neighbouring houses share wall colour, height and sign colour all at once (the test shot of
  four identical houses reads as a terrace row, not a Saigon street).
- **Motion.** Rain is long thin streaks; tarp awnings and wires do not animate (budget); people under awnings get a
  single idle pose.
- **Exclusions.** Photographic textures, readable real brand names or logos, normal or detail maps, outlines, bloom.
  Signs carry made-up shop names in Vietnamese (TextMeshPro or baked into the palette as blocks, never a real brand).

## 4. Palette

`Assets/Art/Textures/Palette.png`: 256 × 256, 8 × 8 px swatches, 8 per row, row 0 at the top; unused cells are
magenta so a wrong UV shows at once. Point filter, no mipmaps, uncompressed, sRGB. Every prop uses the shared
`Assets/Art/Materials/Palette.mat` (URP Lit, smoothness 0.15, GPU instancing) and picks colours by UV.

| # | Role | Hex | # | Role | Hex |
|---|---|---|---|---|---|
| 0 | Wall cream | `E8DCC4` | 16 | Asphalt dry | `4A4A4F` |
| 1 | Wall yellow | `E9C46A` | 17 | Asphalt wet | `2B2C31` |
| 2 | Wall mint | `9CC9B4` | 18 | Lane line white | `E6E6E1` |
| 3 | Wall pink | `E4A9A0` | 19 | Curb | `9C9890` |
| 4 | Wall blue grey | `8FA7B5` | 20 | Sidewalk tile | `B5A58F` |
| 5 | Concrete stain | `7D7A72` | 21 | Tree green | `4F8A3C` |
| 6 | Window dark | `2E3440` | 22 | Tree dark | `2F5B2A` |
| 7 | Metal / shutter grey | `A3A8AD` | 23 | Power line black | `1C1C1E` |
| 8 | Sign red | `D1392B` | 24 | Sky clear | `8EC9EE` |
| 9 | Sign yellow | `F2C230` | 25 | Sky overcast | `9AA3AB` |
| 10 | Sign blue | `2F6DB5` | 26 | Sky storm | `4B5560` |
| 11 | Sign green | `2E9E5B` | 27 | Dusk orange | `F29E5C` |
| 12 | Tarp blue | `3A7CA5` | 28 | Night navy | `1E2A44` |
| 13 | Tarp orange | `E07A2F` | 29 | Raincoat blue | `2F80D1` |
| 14 | Plastic stool red | `C8312A` | 30 | Raincoat yellow | `F5C518` |
| 15 | Wood brown | `7A5233` | 31 | Skin | `C98E6B` |

The sky swatches set the camera background and fog colours; `WeatherLook` blends clear → overcast → storm with the
darkness value it already computes. Vehicles reuse sign colours (red, blue, green, yellow) and the window dark.

## 5. Lighting by time of day

One directional light (the sun) and flat ambient light; `WeatherLook` dims both toward storm darkness on top of these.

| Preset | Sun angle (elevation, from) | Sun colour | Ambient | Sky at clear | Levels |
|---|---|---|---|---|---|
| Morning | 25°, east (behind-left) | `FFE8C8` × 1.0 | `B8C8D8` | Sky clear | 1, 2 |
| Noon | 70°, overhead | `FFFFFF` × 1.1 | `C8D0D8` | Sky clear | 4 |
| Afternoon | 40°, west (ahead-right) | `FFE0B0` × 1.0 | `C0C0C8` | Sky clear | 5 |
| Sunset | 8°, west, straight ahead | `F29E5C` × 0.9 | `8A7A88` | Dusk orange | 3 |
| Night | street lamps only, sun off | lamps `FFD9A0` | `283048` | Night navy | 6, 7 |

The level mapping is a draft: level 3's intro says "7 o'clock at the café", which fits sunset, while GDD §8 only says
the time changes per level with night on levels 6–7. Confirm before task 4 (weather visuals).

## 6. Technical contract

| | |
|---|---|
| Triangles | ≤ 150 k visible; one 50 m street segment ≤ 25 k; a house ≤ 600; a vehicle ≤ 400 (bus 800); hands and bike ≤ 3 k |
| Draw calls | ≤ 150 SRP batches; the street shares one material (`Palette.mat`) |
| Textures | `Palette.png` only for props; UI atlas ≤ 1024 × 1024; nothing else above 512 |
| Rain | ≤ 3,000 particles (Low quality: half) |
| Scale and axes | 1 unit = 1 m, Y up; FBX exported at scale 1 with "apply transform", no embedded materials |
| Pivots | Houses: bottom centre of the facade, facade facing +Z (rotate −90° on Y for the right-hand side of the street). Vehicles: centre of the footprint at road level. Props: base centre |
| Layers | Everything off the road on `Decoration` (the mirror camera skips it) |
| Folders | Sources `RawAssets/<Group>/*.blend` (Git LFS); exports `Assets/Art/Models/<Group>/`; prefabs `Assets/Prefabs/<Group>/`; bought or downloaded packs `Assets/ThirdParty/<Pack>/` until copied in |
| Names | `PascalCase` noun, variant last: `TubeHouse4mTall`, `AwningTarpOrange`, `StoolPlastic` |

## 7. Asset list

Source: **made** (Blender, by us), **CC0** (licence and URL recorded here before import), **bought** (store licence
recorded). Status: planned / greybox / final.

| Group | Asset | Count | Source | Licence | Status |
|---|---|---|---|---|---|
| Street | Tube house, 3 widths × 3 heights | 9 | made | ours | test piece (`TubeHouseTest`) |
| Street | Shop sign boards | 4 | made | ours | planned |
| Street | Tarp awnings, blue and orange | 2 | made | ours | planned |
| Street | Power pole and wire bundles | 2 | made | ours | planned |
| Street | Road, curb, sidewalk, lane lines (in the segment) | 1 kit | made | ours | greybox |
| Props | Café stools, low table, food cart, potted plant, motorbike parked | 5 | made | ours | planned |
| Props | Street tree | 2 | made | ours | planned |
| People | Sheltering pedestrian (one idle pose, two colourways) | 2 | made or CC0 | — | planned |
| Traffic | Motorbike, car, bus | 3 | made | ours | greybox boxes |
| Player | Handlebar, speedometer, two side mirrors, hands, raincoat sleeves blue and yellow | 1 kit | made | ours | greybox |
| UI | Wet and embarrassment icons, star, raincoat bar | 4 | made (vector) | ours | planned |
| VFX | Rain streaks, splash, lightning flash, visor drops | 4 | made | ours | greybox rain |

## 8. Reference photos

Links only: no copyrighted image goes into the repository. Collect 20–30, each with what it shows.

| Search for | What to look at |
|---|---|
| "nhà ống Quận 3 mặt tiền" | House widths, balcony rhythm, how roofs step |
| "phố Sài Gòn mưa chiều" | Sky colour before and during a shower, wet road shine |
| "người trú mưa dưới hiên Sài Gòn" | People sheltering, how crowded the awnings get |
| "dây điện chằng chịt Sài Gòn" | Wire bundles, poles, how dense |
| "mái hiên bạt quán cà phê vỉa hè" | Tarp colours and slopes, stools, tables |
| "xe ôm công nghệ áo mưa" | Ride-hailing raincoat colours (avoid the brand logos) |
| "Bình Thạnh hẻm lớn" | Side-street width, sidewalk clutter |

| # | Link | Shows |
|---|---|---|
| 1 | | |

## 9. Approval

| Item | Approved by | Date |
|---|---|---|
| This brief | | |
| Test piece `Prefabs/Environment/TubeHouseTest.prefab` in the scene | | |
