"""Renders a ride on the bike the way the game plays its engine, to judge the engine loops by ear without Unity.

Run from the repository root, after build_sfx.py:  python RawAssets/Audio/engine_preview.py <output folder>
For each candidate (A: the synthesized loops the game uses; B: the recorded Honda Monkey) it writes
  <candidate>_ride.wav          25 s: idle, pull away through the four gears to top speed, cruise, roll off, brake, idle
  <candidate>_idle_loop.wav     the idle loop twice over, to hear its seam
  <candidate>_running_loop.wav  the running loop twice over

The ride is LiveMix.TickEngine and AudioMix.Gear / Rpm / RunShare / ShiftGain ported line for line, with AudioMix's
default numbers below: change a number in AudioMix.cs, change it here. The speed follows BikeTuning.
"""
import os
import sys

import numpy as np
import soundfile as sf

from build_sfx import OUT, RATE

# AudioMix
GEAR_TOP_SPEEDS = (0.35, 0.59, 0.81, 1.0)
DOWNSHIFT = 0.8
IDLE_RPM, SHIFT_RPM, CLUTCH_RPM, REV_SPEED = 1400, 5500, 2600, 9000
IDLE_LOOP_RPM, RUN_LOOP_RPM = 1400, 4000
CROSSFADE_RPM = (1800, 2800)
SHIFT_TIME, SHIFT_DIP = 0.25, 0.35
IDLE_VOLUME, MAX_VOLUME, THROTTLE_BOOST, FADE_SPEED, GEAR_SHIFT_VOLUME = 0.25, 0.55, 0.1, 1.0, 0.35
# BikeTuning, m/s and m/s²
TOP_SPEED, ACCELERATION, COASTING, BRAKING = 16, 3, 1, 8

FRAME = 1 / 60
SECONDS = 25
GAIN = 1 / (MAX_VOLUME + THROTTLE_BOOST)   # the preview's master volume: flat out plays the loop as it is in its file
CANDIDATES = {"A_synth": ("EngineIdleLoop", "EngineLoop"), "B_recorded": ("EngineIdleLoopRecorded", "EngineLoopRecorded")}


def toward(value, target, step):
    return min(value + step, target) if value < target else max(value - step, target)


def gear_for(gear, speed):
    while gear < len(GEAR_TOP_SPEEDS) - 1 and speed > GEAR_TOP_SPEEDS[gear]:
        gear += 1
    while gear > 0 and speed < GEAR_TOP_SPEEDS[gear - 1] * DOWNSHIFT:
        gear -= 1
    return gear


def ride():
    """Per frame: idle volume, running volume, idle pitch, running pitch; and the times of the gear changes."""
    metres, engine, gear, shift_left, rpm = 0.0, 0.0, 0, 0.0, IDLE_RPM
    frames, shifts = [], []
    for frame in range(int(SECONDS / FRAME)):
        t = frame * FRAME
        throttle = 3 <= t < 13          # 3 s idling, then the throttle held: top speed after 5.3 s, cruising until 13 s
        brake = t >= 18                 # rolling off for 5 s, then the brake to a stop
        metres = toward(metres, TOP_SPEED if throttle else 0, FRAME * (ACCELERATION if throttle else BRAKING if brake else COASTING))
        speed = metres / TOP_SPEED

        engine = toward(engine, min(1, IDLE_VOLUME + (MAX_VOLUME - IDLE_VOLUME) * speed + (THROTTLE_BOOST if throttle else 0)), FADE_SPEED * FRAME)
        new_gear = gear_for(gear, speed)
        if new_gear == gear:
            shift_left = max(0, shift_left - FRAME)
        else:
            gear, shift_left = new_gear, SHIFT_TIME
            shifts.append(t)
        rpm = toward(rpm, max(IDLE_RPM, CLUTCH_RPM if throttle else 0, SHIFT_RPM * speed / GEAR_TOP_SPEEDS[gear]), REV_SPEED * FRAME)
        volume = engine * (1 + (SHIFT_DIP - 1) * shift_left / SHIFT_TIME)
        run = min(1, max(0, (rpm - CROSSFADE_RPM[0]) / (CROSSFADE_RPM[1] - CROSSFADE_RPM[0])))
        frames.append((volume * np.sqrt(1 - run), volume * np.sqrt(run), rpm / IDLE_LOOP_RPM, rpm / RUN_LOOP_RPM))
        if frame % 30 == 0:
            print(f"  {t:5.1f} s  {metres:5.1f} m/s  gear {gear + 1}  {rpm:5.0f} rpm  {rpm / 120:4.1f} bangs/s")
    assert len(shifts) == 6 and gear == 0, "up through the four gears and back down"
    return np.array(frames), shifts


def clip(name):
    return sf.read(os.path.join(OUT, name + ".wav"))[0]


def play(loop, volume, pitch):
    """The loop as an AudioSource plays it: volume and pitch per sample."""
    position = np.cumsum(pitch) % len(loop)
    i = position.astype(int)
    return volume * (loop[i] * (1 - (position - i)) + loop[(i + 1) % len(loop)] * (position - i))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    frames, shifts = ride()
    samples = np.arange(int(SECONDS * RATE)) / RATE
    idle_volume, run_volume, idle_pitch, run_pitch = (np.interp(samples, np.arange(len(frames)) * FRAME, column) for column in frames.T)
    clunk = clip("GearShift")
    for name, (idle, run) in CANDIDATES.items():
        idle, run = clip(idle), clip(run)
        x = play(idle, idle_volume, idle_pitch) + play(run, run_volume, run_pitch)
        for t in shifts:
            x[int(t * RATE): int(t * RATE) + len(clunk)] += GEAR_SHIFT_VOLUME * clunk
        sf.write(os.path.join(folder, name + "_ride.wav"), np.clip(x * GAIN, -1, 1), RATE, subtype="PCM_16")
        sf.write(os.path.join(folder, name + "_idle_loop.wav"), np.tile(idle, 2), RATE, subtype="PCM_16")
        sf.write(os.path.join(folder, name + "_running_loop.wav"), np.tile(run, 2), RATE, subtype="PCM_16")
        print(name, "written")


if __name__ == "__main__":
    main(sys.argv[1])
