"""Builds the game's sound effects in Assets/Audio/SFX/ (mono, 16-bit, 32 kHz): cut from CC0 recordings on Freesound,
except the bike's engine and gear pedal, which are synthesized here (engine(), clunk()).

Run from the repository root:  python RawAssets/Audio/build_sfx.py
Needs numpy and soundfile (pip install numpy soundfile). Each source is a Freesound HQ preview, fetched once into the
temp folder; the table below names the sound, its author and the stretch cut from it, and RawAssets/Audio/CREDITS.md
lists the same. Every source is CC0 1.0 (checked on its Freesound page). Loops (names ending in Loop) are made seamless
by crossfading their tail into their head. Docs/GDD.md §8 lists what each sound is for.

Each of the four bikes has its own engine (ENGINES): two loops, each at a known rpm that its EngineProfile pitches from.
The Honda Dream's (a 100 cc air-cooled four-stroke single) is EngineIdleLoop at IDLE_RPM and EngineLoop at RUN_RPM; the
Wave's, the Cub's and the Vision's are the same synthesis with another voice, as <Bike>EngineIdleLoop and
<Bike>EngineLoop. engine_preview.py renders a ride on each, to judge by ear outside Unity. Another candidate, cut from a
recording of a Honda Monkey 50 (the Cub's engine), is built next to them as Engine*Recorded: assign it in an
EngineProfile to try it.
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
IDLE_RPM = 1400   # = DreamEngine Idle Loop Rpm
RUN_RPM = 4000    # = DreamEngine Run Loop Rpm
MONKEY_RPM = 3000  # Freesound 773003 fires 25 times a second (measured): rpm = 120 × that

# Bike id -> (clip prefix, idle loop rpm, running loop rpm, seed, its voice: what engine() changes from the Dream's).
# The rpm are the Idle and Run Loop Rpm of the bike's EngineProfile (AudioWiring's starting values).
ENGINES = {
    "Dream": ("", IDLE_RPM, RUN_RPM, 1, {}),
    # 110 cc, revs higher: a shorter pipe, a raspier and brighter silencer
    "Wave": ("Wave", 1500, 4600, 11, dict(pipe=270, rasp=1.8, top=6500, tick=0.8, thump=0.8)),
    # 50-80 cc, old: a soft putt-putt through a small silencer, loose tappets, an uneven idle
    "Cub": ("Cub", 1200, 3200, 21, dict(pipe=205, rasp=0.5, top=3200, tick=2.4, uneven=1.3, thump=1.5)),
    # 110 cc fuel-injected scooter: an even idle, a big muffler, quiet valves, the whine of the belt drive
    "Vision": ("Vision", 1700, 5000, 31, dict(pipe=180, rasp=0.3, top=1500, tick=0.3, uneven=0.35, whine=0.12)),
}
WHINE_ORDER = 17   # the belt's whine, × the crank's turns: 1.4 kHz at 5,000 rpm

# Freesound id -> (author, title, preview path)
SOURCES = {
    56311: ("Q.K.", "Rain_06.wav", "56/56311_91374-hq.mp3"),
    244053: ("lennyboy", "Thunder.ogg", "244/244053_2971247-hq.mp3"),
    193170: ("netaj", "thunder", "193/193170_3012047-hq.mp3"),
    773003: ("jonatantevaniemi", "honda-monkey-sound-8", "773/773003_16625906-hq.mp3"),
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


def resample(x, speed):
    """Plays x `speed` times faster (pitch and tempo together, as AudioSource.pitch does)."""
    n = int(round(len(x) / speed))
    spectrum = np.zeros(n // 2 + 1, dtype=complex)
    m = min(len(spectrum), len(x) // 2 + 1)
    spectrum[:m] = np.fft.rfft(x)[:m]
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


def cycle_loop(x, crossfade, cycle):
    """loop(), ended where the tail's firing pulses fall on the head's, so the crossfade does not double them."""
    n = int(crossfade * RATE)
    drop = max(range(int(cycle * RATE)), key=lambda s: np.dot(x[:n], x[len(x) - s - n: len(x) - s]))
    return loop(x[: len(x) - drop], crossfade)


def shape(x, response):
    """Filters x by response(frequencies) in the frequency domain: circular, so a seamless loop stays seamless."""
    return np.fft.irfft(np.fft.rfft(x) * response(np.fft.rfftfreq(len(x), 1 / RATE)), len(x))


def ring(f, f0, q):
    """A resonance at f0 Hz (band-pass, gain 1 at f0)."""
    return (1j * f / (f0 * q)) / (1 - (f / f0) ** 2 + 1j * f / (f0 * q))


def decay(f, seconds):
    """An exponential tail of that time constant after every impulse."""
    return 1 / (1 + 2j * np.pi * f * seconds)


def unit(x):
    return x / np.sqrt(np.mean(x ** 2))


def rounded(x):
    """The peaks rounded off at 3.5 × the average level: a loop of sharp bangs is loud enough at the loops' -16 dB."""
    return np.tanh(unit(x) / 3.5)


def engine(rpm, seconds, load, seed, pipe=230, rasp=1.0, top=4500, tick=1.0, uneven=1.0, thump=1.0, whine=0.0):
    """A seamless loop of a 100 cc air-cooled four-stroke single at rpm; load 0 (ticking over) to 1 (pulling).

    The defaults are the Honda Dream; a bike's voice (ENGINES) changes them: pipe, Hz the exhaust pipe's quarter wave
    turns back at; rasp, × the silencer's nasal bands and how hard the pulses overdrive it; top, Hz the silencer muffles
    above; tick, × the tappets; uneven, × how unevenly it fires; thump, × the silencer's low thump; whine, the level of
    a variator belt's whine (0: a geared bike has none).

    One bang every two turns of the crank, each a little early or late and stronger or weaker than the last (a single
    idles unevenly). A bang is a pressure pulse and a gust of gas noise sent down the exhaust: a pipe closed at the
    valve and open at the tail, which rings on the odd harmonics of its quarter wave, then the small steel silencer's
    thump and nasal rasp. On top: the two tappets ticking once a cycle, the intake's gulp, and the whir of the cam chain.
    """
    rng = np.random.default_rng(seed)
    cycle = 120 / rpm
    bangs = int(round(seconds / cycle))
    n = int(round(bangs * cycle * RATE))
    at = (np.arange(bangs) + rng.normal(0, uneven * (0.035 - 0.025 * load), bangs)) * cycle
    strength = np.clip(1 + rng.normal(0, uneven * (0.22 - 0.14 * load), bangs), 0.35, 1.6)

    def train(times, amounts):
        """Impulses at those times, wrapped around the loop."""
        x = np.zeros(n)
        position = (times * RATE) % n
        i = position.astype(int)
        np.add.at(x, i % n, amounts * (1 - (position - i)))
        np.add.at(x, (i + 1) % n, amounts * (position - i))
        return x

    def noise():
        return rng.normal(0, 1, n)

    fire = train(at, strength)
    pulse = shape(fire, lambda f: decay(f, 0.004 - 0.002 * load) - decay(f, 0.0003))
    gust = noise() * shape(fire, lambda f: decay(f, 0.014 - 0.008 * load))
    gas = pulse / np.max(np.abs(pulse)) + (0.10 + 0.14 * load) * gust / np.max(np.abs(gust))
    # the pipe: every round trip comes back inverted from the open end, weaker and duller
    piped = shape(gas, lambda f: 1 / (1 + 0.72 / np.sqrt(1 + (f / 1500) ** 2) * np.exp(-2j * np.pi * f / pipe)))
    exhaust = shape(piped, lambda f: (thump * 0.6 * ring(f, 105, 1) + 0.7 * ring(f, 330, 1.5)
                                       + rasp * ((0.8 + 0.5 * load) * ring(f, 780, 2.5) + (0.4 + 0.6 * load) * ring(f, 1900, 3)))
                    / (1 + (f / top) ** 2))
    # rasp: the pulses of an open throttle overdrive the thin silencer
    drive = np.sqrt(rasp) * (1.2 + 2.0 * load)
    exhaust = np.tanh(drive * exhaust / np.max(np.abs(exhaust)))

    wear = lambda: np.clip(1 + rng.normal(0, 0.3, bangs), 0.2, 2)   # no two ticks alike
    tappets = shape(train(at + 0.31 * cycle, wear()) + train(at + 0.64 * cycle, 0.8 * wear()),
                    lambda f: ring(f, 3600, 5) + 0.6 * ring(f, 5300, 6))
    gulp = shape(noise() * shape(train(at + 0.5 * cycle, strength), lambda f: decay(f, 0.25 * cycle)), lambda f: ring(f, 380, 2))
    turn = np.arange(n) / RATE / cycle * 2   # turns of the crank
    whir = shape(noise(), lambda f: ring(f, 1400, 1.2)) * (1 + 0.5 * np.cos(2 * np.pi * turn))
    # the belt: a tone on whole turns of the crank (seamless), and the hiss of the rubber around it
    belt = unit(np.sin(2 * np.pi * WHINE_ORDER * turn)) + unit(shape(noise(), lambda f: ring(f, WHINE_ORDER * rpm / 60, 25)))
    return rounded(unit(exhaust) + tick * (0.16 - 0.06 * load) * unit(tappets) + (0.10 + 0.15 * load) * unit(gulp)
                   + (0.05 + 0.07 * load) * unit(whir) + whine * (0.3 + 0.7 * load) * unit(belt))


def clunk(seed=4):
    """The gear pedal: the dogs of the gearbox meeting (a thud and a tick), then the pedal springing back."""
    rng = np.random.default_rng(seed)
    n = int(0.16 * RATE)
    t = np.arange(n) / RATE
    hit = np.zeros(n)
    hit[0], hit[int(0.045 * RATE)] = 1, 0.35
    thud = shape(hit, lambda f: ring(f, 160, 3) + 0.5 * ring(f, 420, 4))
    tick = shape(hit, lambda f: ring(f, 2600, 6)) + 0.5 * rng.normal(0, 1, n) * shape(hit, lambda f: decay(f, 0.004))
    return fade((unit(thud) + 0.5 * unit(tick)) * np.exp(-t / 0.05), 0, 0.03)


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


def engines():
    """Every bike's two engine loops, at the same level: how loud each bike is in the game is its EngineProfile's Volume."""
    os.makedirs(OUT, exist_ok=True)
    for prefix, idle_rpm, run_rpm, seed, voice in ENGINES.values():
        save(prefix + "EngineIdleLoop", engine(idle_rpm, 6, load=0, seed=seed, **voice), rms_db=-16)
        save(prefix + "EngineLoop", engine(run_rpm, 5, load=1, seed=seed + 1, **voice), rms_db=-16)


def main():
    os.makedirs(OUT, exist_ok=True)
    save("RainLoop", loop(highpass(cut(source(56311), 60, 82), 80), 2.0), rms_db=-18)
    save("ThunderA", fade(cut(source(244053), 5.0), 0.05, 1.5), peak=0.95)
    save("ThunderB", fade(source(193170), 0.01, 0.8), peak=0.95)
    engines()
    save("GearShift", clunk(), peak=0.6)
    monkey = highpass(cut(source(773003), 0.2, 5.1), 40)   # the other candidate: a real engine, played slower and faster
    save("EngineIdleLoopRecorded", rounded(cycle_loop(cut(resample(monkey, IDLE_RPM / MONKEY_RPM), 0, 7), 0.5, 120 / IDLE_RPM)), rms_db=-16)
    save("EngineLoopRecorded", rounded(cycle_loop(resample(monkey, RUN_RPM / MONKEY_RPM), 0.4, 120 / RUN_RPM)), rms_db=-16)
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


if __name__ == "__main__":
    main()
