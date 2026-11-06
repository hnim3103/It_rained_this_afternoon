# Arrival cutscenes — implementation plan

Design: [`../story_plan.md`](../story_plan.md) §7 (designer, 2026-11-06). Level 1 is built first as the pattern; the
other levels reuse the system with their own data. One task = one branch and one pull request. Rules are plain C#
with EditMode tests; scene behaviour gets PlayMode tests. Every number and line lives in data.

## Target

Every level ends in a short scene at its destination, one of four by outcome — **Victory, Late, Soaked,
Embarrassed**. A loss no longer ends the run on the road: the screen fades and the failure scene plays at the
destination. Shots, always in this order: (1) from inside the destination looking out, the bike rides in from the
left, parks, Minh gets off; (2) a close-up of Minh (helmet on); (3) the dialogue, each line framing its speaker;
optionally (4) a cut to a third place with its own people and lines (Level 1 Soaked: the office).

## Tasks

**A. Outcomes and the scene clock (rules).**
- `ArrivalScene` enum {Victory, Late, Soaked, Embarrassed} replaces `ArrivalReaction` {Perfect, Wet, Coated};
  `ArrivalScenes.For(RunOutcome)` maps the run's outcome to it.
- `CutsceneTimeline` replaces `ArrivalTimeline`. Phases: Fade (losses only) → RideIn (until parked, capped) →
  Dismount → CloseUp → Lines (each line its own time; Enter skips to the next line) → Cut lines, if any → Done.
- `SessionFlow.Arrive()` is also allowed when the run is lost; the result still shows the run's outcome.
- Tests: the mapping; phase order with and without a fade and a cut; line skipping; caps; a lost run arrives.

**B. Scene data.** `LevelStory` gets one `ArrivalSceneData` per outcome, replacing the three lines:
- lines: speaker (a cast index, or Minh), text, seconds;
- a pose per cast member (by name from task D);
- an optional cut: a set prefab, its cast, its lines.

It also gets the inside-camera anchor: a position and yaw in the set's space, looking out. `StorySeeder` writes
level 1's four scenes from story_plan §7. Tests: every level has four scenes; level 1's lines and cut match the plan.

**C. Shots and Minh.**
- `CutsceneDirector` (MonoBehaviour) runs the timeline in the scene: the inside camera while the stand-in bike
  rides in, Minh (or MinhPoncho when the coat is on) seated on it, the dismount to standing beside the bike, the
  close-up, then a shot per line framing the speaker.
- It replaces `ArrivalShot`.
- PlayMode tests: the camera is inside the set looking out at the start, and Minh stands beside the parked bike
  after the dismount.

**D. Poses.**
- A `PoseLibrary` asset holds named poses: rest, arms crossed, hands on hips, pointing, laughing, looking up,
  scolding, smoking.
- Each pose is joint rotations for the 11-part rig, plus a loop between two poses at a period (foot tap, smoking).
- `Poser` applies a pose or loop to a character prefab instance. The cigarette is attached to the boss's right hand.
- EditMode tests: pose blending and loop timing. PlayMode test: a posed boss's forearm has turned.

**E. Dialogue box.**
- A TextMeshPro box with the Vietnamese font: the speaker's name and the line.
- It fades between lines. Enter advances.
- PlayMode test: the box shows each line of a scene in order.

**F. Losing → fade → destination.**
- On a loss the screen fades to black.
- The bike is placed on the curb lane a fixed distance before the spot, then rides in like a win.
- The clock and the meters stay frozen.
- PlayMode test: hitting the wet limit mid-road shows the destination and then the result with the Soaked outcome.

**G. Level 1 polish.**
- The office cut for Soaked.
- The boss's victory pose: arms crossed, tapping his foot, smoking.
- Timing passes in play.

## Models (in progress, background agents)

- Minh with helmet, MinhPoncho, Coworker1 and 2, Cigarette: `RawAssets/Characters/build_cast_level1.py`.
- The OfficeEntrance lobby seen from inside, and OfficeInterior: `RawAssets/Characters/build_boss_office.py` and
  `RawAssets/Destinations/build_office_interior.py`.
