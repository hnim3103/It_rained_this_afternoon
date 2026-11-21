# Player motorbike and a wider view — design

**Status:** design approved in chat by the designer (2026-11-12). Built on `feat/player-bike`: the instrument
cluster, the wider leg shield, FOV 70° → 82° and the view tests. Still open: the designer's look at it in play, the
PlayMode ride and Gate 2's measurement (section 4). Piece 1 of three; the per-level streets and the new sounds get
their own specs.

## 1. Problem

- **The cockpit does not read as a motorbike.** From the seat the player sees a red dashboard block, two mirrors on
  stalks and two hands. `build_player_bike.py` also builds a leg shield, floorboard, fender and forks, but they lie
  steeper below the eye than the camera sees, so nothing connects the dashboard to a bike.
- **The view is too close.** At 60° (72° at top speed) the cockpit fills the lower 40 % of a 16:9 screen and the
  mirrors sit near the screen edges.
- **Widening the view today shows a visual bug.** At 90° the dashboard's cut-off underside is in view and the block
  floats over the road (off-screen renders, 2026-11-12).

## 2. What the camera sees

The cockpit is a child of the camera (`CockpitMount`, 1.30 m under it), so the eye is at (0, 1.30, 0) in the cockpit's
space, looks straight ahead, and lean and crash shake do not change what it sees of the cockpit. With a vertical FOV
of *f*, it sees down to *f*/2 below the horizon: a point at depth *z* is in view when its height is above
1.30 − *z* · tan(*f*/2).

| Vertical FOV | Sees down to | Lowest visible height at z = 0.47 (the cover's rear edge) | at z = 0.86 (the front hub) |
|---|---|---|---|
| 60° (rest before) | 30° | 1.03 m | 0.80 m |
| 70° (rest now) | 35° | 0.97 m | 0.70 m |
| 82° (fast now) | 41° | 0.89 m | 0.55 m |
| 90° (safety margin) | 45° | 0.83 m | 0.44 m |

The handlebar cover's rear lower edge is at 0.915 m, so from 82° the view reaches under it. Before this change that
showed the cover's dark underside as a black band over a leg shield much narrower than the cover. Sideways, a 21:9
screen at 90° sees 67° to each side, far past the mirrors.

## 3. Design

**Instrument cluster** (designer, 2026-11-12: the dial must not stand up to face the rider; reference photos of a
Honda Astrea / Dream, a Wave and Super Cubs, links only). On these bikes the gauge is set flush into the top of the
handlebar cover behind a glass window with a thin chrome rim. So:
- `meter_pod` replaces the upright panel and round dial: a low housing rising out of the cover, its face leaning back
  75° from vertical (it lies in the cover; the rider looks down onto it). The window follows the designer's photo
  from the seat of a Honda underbone (2026-11-12): a large six-sided shield (0.21 × 0.15 m), widest near its far edge
  and narrowing toward the rider, with a chrome rim. The Dream's handlebar cover is dark plastic all round it, as in
  the photo, with the body colour on the leg shield below; the Cub's stays cream.
- `SpeedoDial.png` (512 × 366, `build_speedo_dial.py`) follows the same photo: the speedometer 0–120 km/h over 200°
  in the middle, the odometer under its pivot, the gear positions on the left, the fuel gauge on the right, the
  indicator lamps in a strip along the top.
- The needle pivots at the arc's centre, on the window's centre line; the Dream's `Cockpit._speedoSweep` is 200°, and
  the cockpit prefabs carry the new pivot and axis.
- **Cub** (designer's photo from the seat of a Super Cub, 2026-11-13): its own small TV-shaped window (0.13 × 0.085 m,
  wider at the far edge) with a thick chrome bezel, lying in the top of a wide, low handlebar cover with a soft hump
  (Tarp blue, the palette's nearest to the photo's dark teal), at the Dream's 75° lean. `SpeedoDialCub.png`
  (512 × 335, `build_speedo_dial.py -- --cub`): black, 0–120 km/h over 120° across the top, a white odometer strip
  under the orange needle's pivot; so the sweep is per cockpit (`Cockpit._speedoSweep`, 120° on `CockpitCub`), a fact
  of the dial's art like the needle axis. Round orange indicators on the cover's ends, chrome switch housings, big
  round mirrors (round glass, same render texture) and a black wire basket in front. **It Rained → Art → Build Cub
  Cockpit** (`CockpitCubBuilder`) points `CockpitCub.prefab` at the Cub's face, needle and glass.

**Body** (`build_player_bike.py`): the rider-facing side of the handlebar cover is body-coloured, and the leg shield
is as wide as the cover (0.19 m each side, as on a real Dream), so the bottom of a wide view ends on one body. The
camera looks straight ahead, so the wheel, the floorboard and the rider's lap stay out of view at any FOV up to 90°;
no geometry was added for them. Piece names and pivots are unchanged, so only the meshes changed in the prefabs.

**View** (`Assets/Data/Tuning/CameraTuning.asset` and the class defaults): rest FOV 60° → 70°, fast FOV 72° → 82°.
Eye height and position stay. One camera: a separate cockpit camera would hold the cockpit's size at any FOV but
costs a pass, and Gate 2 left little margin; it is the fallback if the single camera looks distorted.

## 4. Guarding against visual bugs

**Automatic** (`CockpitViewTests`, EditMode, rays against the prefabs' meshes, no rendering): at 90°, the rays along
the bottom edge of the view inside the handlebar cover's width hit the bike, for the Dream and the Cub; and every
arm (bare and poncho, left and right) leaves the frame before its open cut end. It guards against holes in the view; the
flaw before this change was the look, which only the renders and the designer's eye can judge.

**Renders:** `build_player_bike.py -- --preview <dir>` renders the rider's view at 70°, 82°, 90° and 90° in 21:9, for
the bare Dream, both ponchos and the Cub (`--quick`: the bare Dream only).

**Still to do, with the designer:** the look in play (the bike reads as a Dream, both mirrors readable at the fast
FOV, clear space between the mirrors and the screen edges); a ride at top speed in rain with traffic, bare and
coated; the PlayMode tests; then Gate 2's measurement again, since the wider view draws more of the street.

## 5. Out of scope

A body or shadow for the rider outside the first-person view, a second cockpit camera (fallback only), the Wave and
Vision cockpits, camera pitch or head movement, changing the mirrors' render texture.
