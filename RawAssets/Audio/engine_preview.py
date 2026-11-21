"""Renders a ride on each bike the way the game plays its engine, to judge the engine loops by ear without Unity.

Run from the repository root, after build_sfx.py:  python RawAssets/Audio/engine_preview.py <output folder>
For each bike (Dream, Wave, Cub, Vision) it writes
  <Bike>_ride.wav          25 s: idle, pull away to top speed, cruise, roll off, brake, idle
  <Bike>_idle_loop.wav     the idle loop twice over, to hear its seam
  <Bike>_running_loop.wav  the running loop twice over
and prints what it measured in each ride (the firing rate against the revs, the gear changes).

The ride is LiveMix.TickEngine and EngineProfile.Gear / Rpm / RunShare / ShiftGain ported line for line, with the
numbers of AudioMix and of each bike's EngineProfile below (AudioWiring's starting values): change a number in an asset,
change it here. The speed follows BikeTuning.
"""
import os
import sys

import numpy as np
import soundfile as sf

from build_sfx import ENGINES, OUT, RATE

# EngineProfile: the class's defaults, the Honda Dream's
DREAM = dict(gear_top_speeds=(0.35, 0.59, 0.81, 1.0), downshift=0.8, idle_rpm=1400, shift_rpm=5500, clutch_rpm=2600,
             rev_speed=9000, crossfade_rpm=(1800, 2800), shift_time=0.25, shift_dip=0.35, volume=1.0,
             cvt=False, cvt_hold_rpm=(5000, 5800), cvt_coast_rpm=4200)
# Data/Audio/<Bike>Engine.asset: what each differs in (the loops' rpm are build_sfx.ENGINES)
PROFILES = {
    "Dream": {},
    "Wave": dict(idle_rpm=1500, shift_rpm=6200, clutch_rpm=3000, rev_speed=12000, crossfade_rpm=(1900, 3000), shift_time=0.2, volume=1.1),
    "Cub": dict(gear_top_speeds=(0.42, 0.74, 1.0), idle_rpm=1200, shift_rpm=4600, clutch_rpm=2200, rev_speed=6500,
                crossfade_rpm=(1500, 2300), shift_time=0.3, volume=0.85),
    "Vision": dict(cvt=True, idle_rpm=1700, rev_speed=6000, crossfade_rpm=(2100, 3200), volume=0.8),
}
# AudioMix
IDLE_VOLUME, MAX_VOLUME, THROTTLE_BOOST, FADE_SPEED, GEAR_SHIFT_VOLUME = 0.25, 0.55, 0.1, 1.0, 0.35
# BikeTuning, m/s and m/s²
TOP_SPEED, ACCELERATION, COASTING, BRAKING = 16, 3, 1, 8

FRAME = 1 / 60
SECONDS = 25
GAIN = 1 / (MAX_VOLUME + THROTTLE_BOOST)   # the preview's master volume: the Dream flat out plays its loop as it is in its file


def toward(value, target, step):
    return min(value + step, target) if value < target else max(value - step, target)


def gear_for(e, gear, speed):
    if e["cvt"]:
        return 0
    tops = e["gear_top_speeds"]
    while gear < len(tops) - 1 and speed > tops[gear]:
        gear += 1
    while gear > 0 and speed < tops[gear - 1] * e["downshift"]:
        gear -= 1
    return gear


def rpm_for(e, gear, speed, throttle):
    if e["cvt"]:
        low, high = e["cvt_hold_rpm"]
        return low + (high - low) * speed if throttle else max(e["idle_rpm"], e["cvt_coast_rpm"] * speed)
    return max(e["idle_rpm"], e["clutch_rpm"] if throttle else 0, e["shift_rpm"] * speed / e["gear_top_speeds"][gear])


def ride(e, idle_loop_rpm, run_loop_rpm):
    """Per frame: idle volume, running volume, idle pitch, running pitch, rpm; and the times of the gear changes."""
    metres, engine, gear, shift_left, rpm = 0.0, 0.0, 0, 0.0, e["idle_rpm"]
    frames, shifts = [], []
    for frame in range(int(SECONDS / FRAME)):
        t = frame * FRAME
        throttle = 3 <= t < 13          # 3 s idling, then the throttle held: top speed after 5.3 s, cruising until 13 s
        brake = t >= 18                 # rolling off for 5 s, then the brake to a stop
        metres = toward(metres, TOP_SPEED if throttle else 0, FRAME * (ACCELERATION if throttle else BRAKING if brake else COASTING))
        speed = metres / TOP_SPEED

        engine = toward(engine, min(1, IDLE_VOLUME + (MAX_VOLUME - IDLE_VOLUME) * speed + (THROTTLE_BOOST if throttle else 0)), FADE_SPEED * FRAME)
        new_gear = gear_for(e, gear, speed)
        if new_gear == gear:
            shift_left = max(0, shift_left - FRAME)
        else:
            gear, shift_left = new_gear, e["shift_time"]
            shifts.append(t)
        rpm = toward(rpm, rpm_for(e, gear, speed, throttle), e["rev_speed"] * FRAME)
        volume = engine * e["volume"] * (1 + (e["shift_dip"] - 1) * shift_left / e["shift_time"])
        low, high = e["crossfade_rpm"]
        run = min(1, max(0, (rpm - low) / (high - low)))
        frames.append((volume * np.sqrt(1 - run), volume * np.sqrt(run), rpm / idle_loop_rpm, rpm / run_loop_rpm, rpm))
    changes = 0 if e["cvt"] else 2 * (len(e["gear_top_speeds"]) - 1)
    assert len(shifts) == changes and gear == 0, "up through the gears and back down; a CVT never changes"
    return np.array(frames), shifts


def clip(name):
    return sf.read(os.path.join(OUT, name + ".wav"))[0]


def play(loop, volume, pitch):
    """The loop as an AudioSource plays it: volume and pitch per sample."""
    position = np.cumsum(pitch) % len(loop)
    i = position.astype(int)
    return volume * (loop[i] * (1 - (position - i)) + loop[(i + 1) % len(loop)] * (position - i))


def bangs(x, start, end):
    """Bangs a second heard between those times: the strongest rhythm of the loudness, 5–80 Hz."""
    envelope = np.abs(x[int(start * RATE): int(end * RATE)])
    envelope = np.convolve(envelope, np.ones(128) / 128, "same")
    spectrum = np.abs(np.fft.rfft((envelope - envelope.mean()) * np.hanning(len(envelope))))
    f = np.fft.rfftfreq(len(envelope), 1 / RATE)
    heard = (f > 5) & (f < 80)
    return f[heard][np.argmax(spectrum[heard])]


def level(x, start, end):
    return 20 * np.log10(np.sqrt(np.mean(x[int(start * RATE): int(end * RATE)] ** 2)))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    samples = np.arange(int(SECONDS * RATE)) / RATE
    clunk = clip("GearShift")
    for bike, (prefix, idle_loop_rpm, run_loop_rpm, _, _) in ENGINES.items():
        e = {**DREAM, **PROFILES[bike]}
        frames, shifts = ride(e, idle_loop_rpm, run_loop_rpm)
        idle_volume, run_volume, idle_pitch, run_pitch, rpm = (np.interp(samples, np.arange(len(frames)) * FRAME, column) for column in frames.T)
        idle, run = clip(prefix + "EngineIdleLoop"), clip(prefix + "EngineLoop")
        x = play(idle, idle_volume, idle_pitch) + play(run, run_volume, run_pitch)
        for t in shifts:
            x[int(t * RATE): int(t * RATE) + len(clunk)] += GEAR_SHIFT_VOLUME * clunk
        x = np.clip(x * GAIN, -1, 1)
        sf.write(os.path.join(folder, bike + "_ride.wav"), x, RATE, subtype="PCM_16")
        sf.write(os.path.join(folder, bike + "_idle_loop.wav"), np.tile(idle, 2), RATE, subtype="PCM_16")
        sf.write(os.path.join(folder, bike + "_running_loop.wav"), np.tile(run, 2), RATE, subtype="PCM_16")

        # what is heard against what the rule asks for: at idle (1–2.5 s) and cruising at top speed (10–12.5 s)
        pulling = frames[int(3 / FRAME): int(8.4 / FRAME), 4]   # the throttle opens at 3 s; top speed at 8.3 s
        falls = int(np.sum(np.diff((np.diff(pulling) < -0.01).astype(int)) > 0))
        early = pulling[int(0.6 / FRAME)]
        print(f"{bike}: gear changes at {', '.join(f'{t:.1f}' for t in shifts) or 'none'} s")
        print(f"  idle    {rpm[int(1.5 * RATE)]:5.0f} rpm = {rpm[int(1.5 * RATE)] / 120:4.1f} bangs/s, heard {bangs(x, 1, 2.5):4.1f}; {level(x, 1, 2.5):5.1f} dB")
        print(f"  cruise  {rpm[int(11 * RATE)]:5.0f} rpm = {rpm[int(11 * RATE)] / 120:4.1f} bangs/s, heard {bangs(x, 10, 12.5):4.1f}; {level(x, 10, 12.5):5.1f} dB")
        print(f"  pulling away: {early:.0f} rpm after 0.6 s, {pulling[-1]:.0f} at top speed ({pulling[-1] / early:.2f} ×); the revs fall {falls} times")
        assert abs(bangs(x, 1, 2.5) - rpm[int(1.5 * RATE)] / 120) < 0.7 and abs(bangs(x, 10, 12.5) - rpm[int(11 * RATE)] / 120) < 0.7, \
            "the ride fires as often as its revs say"


if __name__ == "__main__":
    main(sys.argv[1])
