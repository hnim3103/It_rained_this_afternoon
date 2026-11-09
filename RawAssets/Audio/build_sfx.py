"""Builds the game's sound effects in Assets/Audio/SFX/ from CC0 recordings on Freesound (mono, 16-bit, 32 kHz).

Run from the repository root:  python RawAssets/Audio/build_sfx.py
Needs numpy and soundfile (pip install numpy soundfile). Each source is a Freesound HQ preview, fetched once into the
temp folder; the table below names the sound, its author and the stretch cut from it, and RawAssets/Audio/CREDITS.md
lists the same. Every source is CC0 1.0 (checked on its Freesound page). Loops (names ending in Loop) are made seamless
by crossfading their tail into their head. Docs/GDD.md §8 lists what each sound is for.
"""
import os
import tempfile
import urllib.request

import numpy as np
import soundfile as sf

RATE = 32000
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Assets", "Audio", "SFX")
CACHE = os.path.join(tempfile.gettempdir(), "itrained_sfx")
CDN = "https://cdn.freesound.org/previews/"

# Freesound id -> (author, title, preview path)
SOURCES = {
    56311: ("Q.K.", "Rain_06.wav", "56/56311_91374-hq.mp3"),
    244053: ("lennyboy", "Thunder.ogg", "244/244053_2971247-hq.mp3"),
    193170: ("netaj", "thunder", "193/193170_3012047-hq.mp3"),
    747916: ("Dmitry_mansurev64", "Scooter engine loop", "747/747916_16197341-hq.mp3"),
    666730: ("polymorpheva", "HCMC_traffic.WAV", "666/666730_1171107-hq.mp3"),
    378351: ("13FPanska_Mikova_Adela", "13FMikovaA_simson klakson.wav", "378/378351_7020243-hq.mp3"),
    434878: ("MicktheMicGuy", "Car Honking", "434/434878_3388578-hq.mp3"),
    151624: ("qubodup", "Clank Car Crash Collision", "151/151624_71257-hq.mp3"),
    592388: ("magnuswaker", "Car Crash (with Glass)", "592/592388_11537497-hq.mp3"),
    344365: ("jourblue", "Cellphone ringing", "344/344365_6201031-hq.mp3"),
    349483: ("ThePacifist", "Vibrating Mobile Phone 2 x 1500ms", "349/349483_827719-hq.mp3"),
    819619: ("Devrath_Joshi", "RAINCOAT_FOLEY_AKG-C414_03", "819/819619_1717655-hq.mp3"),
    326543: ("sqeeeek", "WetFootsteps.wav", "326/326543_4277312-hq.mp3"),
    528561: ("Jummit", "Soft UI Button Click", "528/528561_10360410-hq.mp3"),
    253168: ("suntemple", "SFX UI Button Click", "253/253168_4404552-hq.mp3"),
}


def source(sound_id):
    """The recording as mono floats at RATE."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{sound_id}.mp3")
    if not os.path.exists(path):
        request = urllib.request.Request(CDN + SOURCES[sound_id][2], headers={"User-Agent": "Mozilla/5.0"})
        with open(path, "wb") as f:
            f.write(urllib.request.urlopen(request).read())
    x, rate = sf.read(path, always_2d=True)
    x = x.mean(axis=1)
    # resample in the frequency domain: band-limited, no aliasing
    n = int(round(len(x) * RATE / rate))
    spectrum = np.fft.rfft(x)[: n // 2 + 1]
    return np.fft.irfft(spectrum, n) * (n / len(x))


def cut(x, start, end=None):
    return x[int(start * RATE): None if end is None else int(end * RATE)]


def fade(x, fade_in=0.005, fade_out=0.02):
    x = x.copy()
    a, b = int(fade_in * RATE), int(fade_out * RATE)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def loop(x, crossfade):
    """Equal-power crossfade of the tail into the head so the clip repeats without a seam."""
    n = int(crossfade * RATE)
    p = np.linspace(0, np.pi / 2, n)
    head = x[:n] * np.sin(p) + x[-n:] * np.cos(p)
    return np.concatenate([head, x[n:-n]])


def highpass(x, cutoff):
    """Removes rumble below cutoff (handling noise, wind) in the frequency domain."""
    spectrum = np.fft.rfft(x)
    spectrum[np.fft.rfftfreq(len(x), 1 / RATE) < cutoff] = 0
    return np.fft.irfft(spectrum, len(x))


def onsets(x, count, gap=0.25):
    """The start times of the loudest `count` hits at least `gap` s apart (footsteps)."""
    window = int(0.01 * RATE)
    energy = np.convolve(x ** 2, np.ones(window), "same")
    picked = []
    for i in np.argsort(energy)[::-1]:
        if all(abs(i - j) > gap * RATE for j in picked):
            picked.append(i)
            if len(picked) == count:
                break
    return sorted(max(0, i / RATE - 0.03) for i in picked)


def save(name, x, peak=None, rms_db=None):
    """Peak-normalizes one-shots; loops are set to an RMS level (recordings differ in crest), peaks kept under 0.98."""
    if rms_db is not None:
        x = x * (10 ** (rms_db / 20) / max(1e-9, np.sqrt(np.mean(x ** 2))))
        x = x * min(1.0, 0.98 / np.max(np.abs(x)))
    else:
        x = x * (peak / max(1e-9, np.max(np.abs(x))))
    sf.write(os.path.join(OUT, name + ".wav"), np.clip(x, -1, 1), RATE, subtype="PCM_16")
    print(f"{name}: {len(x) / RATE:.2f} s")


def main():
    os.makedirs(OUT, exist_ok=True)
    save("RainLoop", loop(highpass(cut(source(56311), 60, 82), 80), 2.0), rms_db=-18)
    save("ThunderA", fade(cut(source(244053), 5.0), 0.05, 1.5), peak=0.95)
    save("ThunderB", fade(source(193170), 0.01, 0.8), peak=0.95)
    save("EngineLoop", loop(cut(source(747916), 0.5, 8.3), 0.5), rms_db=-16)
    save("TrafficBedLoop", loop(highpass(cut(source(666730), 2, 34), 60), 2.0), rms_db=-18)
    save("HornHigh", fade(cut(source(378351), 0.38, 1.1), 0.003, 0.08), peak=0.7)
    save("HornLow", fade(source(434878), 0.003, 0.05), peak=0.7)
    clank = source(151624)
    crash = fade(cut(source(592388), 0, 1.4), 0.002, 0.4) * 0.45
    crash[: len(clank)] += clank
    save("Crash", crash, peak=0.9)
    save("RaincoatRustleLoop", loop(highpass(cut(source(819619), 145.25, 156.75), 150), 0.6), rms_db=-20)
    save("PhoneRing", fade(source(344365), 0.005, 0.05), peak=0.6)
    save("PhoneBuzz", fade(source(349483), 0.005, 0.05), peak=0.7)
    steps = source(326543)
    for name, at in zip(("FootstepA", "FootstepB"), onsets(steps, 2)):
        save(name, fade(cut(steps, at, at + 0.32), 0.003, 0.08), peak=0.6)
    save("UiClick", fade(source(528561), 0.001, 0.02), peak=0.5)
    save("TypeBlip", fade(source(253168), 0.001, 0.02), peak=0.35)


main()
