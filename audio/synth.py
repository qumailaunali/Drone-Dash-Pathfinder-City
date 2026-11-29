"""Tiny chiptune synthesizer (numpy). Generates the ORIGINAL theme "Rooftop Hop"
and all sound effects, so the game needs no third-party audio assets."""
import wave
import numpy as np

SR = 44100


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.004, d=0.06, s=0.6, r=0.03):
    e = np.full(n, s, dtype=np.float32)
    a, d, r = min(n, int(a * SR)), int(d * SR), min(n, int(r * SR))
    d = min(d, n - a)
    e[:a] = np.linspace(0, 1, a, endpoint=False)
    e[a:a + d] = np.linspace(1, s, d, endpoint=False)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def tone(freq, dur, wave="square", duty=0.5, vol=0.5, slide=None, vib=0.0, **env_kw):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    f = np.linspace(freq, slide, n) if slide else np.full(n, float(freq))
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 5.5 * t))
    ph = np.cumsum(f) / SR
    fr = ph % 1.0
    if wave == "square":
        y = np.where(fr < duty, 1.0, -1.0)
    elif wave == "triangle":
        y = 4 * np.abs(fr - 0.5) - 1
    elif wave == "noise":
        y = np.random.default_rng(int(freq)).uniform(-1, 1, n)
    else:
        y = np.sin(2 * np.pi * ph)
    return (y * env(n, **env_kw) * vol).astype(np.float32)


def seq(*parts, gap=0.0):
    g = np.zeros(int(gap * SR), np.float32)
    out = []
    for p in parts:
        out += [p, g]
    return np.concatenate(out)


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n, np.float32)
    for p in parts:
        out[:len(p)] += p
    return out


# --------------------------------------------------------------------------
# Sound effects
# --------------------------------------------------------------------------
def _sq(m, dur, **k):
    return tone(midi_hz(m), dur, "square", **k)


def make_sfx():
    return {
        "click": seq(_sq(84, 0.035, duty=0.25, vol=0.35), _sq(91, 0.04, duty=0.25, vol=0.3)),
        "hover": tone(1400, 0.022, "triangle", vol=0.18, d=0.01, s=0.3),
        "select": seq(_sq(76, 0.06, duty=0.25, vol=0.3), _sq(83, 0.08, duty=0.25, vol=0.3)),
        "place": mix(tone(220, 0.14, "triangle", vol=0.6, slide=90), tone(300, 0.06, "noise", vol=0.2, d=0.03, s=0.1)),
        "start": seq(*[_sq(m, 0.07, duty=0.25, vol=0.3) for m in (72, 76, 79, 84)]),
        "takeoff": mix(tone(180, 0.42, "square", duty=0.125, vol=0.22, slide=720, d=0.3, s=0.5),
                       tone(5, 0.42, "noise", vol=0.08, a=0.2, d=0.1, s=0.5)),
        "land": tone(620, 0.32, "square", duty=0.125, vol=0.2, slide=220),
        "move": tone(midi_hz(79), 0.035, "triangle", vol=0.18, d=0.02, s=0.2),
        "pickup": seq(_sq(83, 0.06, vol=0.3), _sq(88, 0.2, vol=0.3, d=0.15, s=0.3)),
        "success": seq(*[_sq(m, 0.085, duty=0.25, vol=0.3) for m in (72, 76, 79, 84)],
                       _sq(88, 0.4, duty=0.25, vol=0.3, vib=0.01, d=0.3, s=0.4)),
        "fail": seq(_sq(67, 0.12, vol=0.3), _sq(64, 0.12, vol=0.3),
                    tone(midi_hz(60), 0.5, "square", vol=0.3, slide=90)),
        "battery": seq(_sq(88, 0.08, vol=0.3), _sq(88, 0.08, vol=0.3), gap=0.06),
        "bonus": seq(*[tone(midi_hz(m), 0.045, "triangle", vol=0.45) for m in (84, 88, 91, 96, 100)]),
        "blocked": mix(tone(110, 0.16, "square", vol=0.25, slide=70), tone(9, 0.1, "noise", vol=0.12)),
        "swoosh": tone(3, 0.35, "noise", vol=0.12, a=0.15, d=0.1, s=0.4, r=0.1),
    }


# --------------------------------------------------------------------------
# Music: "Cloud Drift" - original, soft and calm (C major, 88 BPM, 16 bars).
# Gentle sine/triangle tones, warm pad chords, soft kick, no harsh square waves.
# --------------------------------------------------------------------------
BPM = 88
R = None
LEAD = [  # (midi, beats) - slow, singable pentatonic melody
    (76, 2), (79, 1), (81, 1), (79, 3), (76, 1), (72, 2), (74, 1), (76, 1), (74, 4),
    (76, 2), (79, 1), (84, 1), (81, 3), (79, 1), (76, 2), (74, 1), (72, 1), (72, 4),
    (81, 2), (84, 1), (81, 1), (79, 4), (76, 2), (79, 1), (76, 1), (74, 4),
    (72, 1), (74, 1), (76, 2), (79, 2), (81, 2), (79, 2), (76, 1), (74, 1), (72, 4),
]
CHORDS = ["C", "Am", "F", "G", "C", "Am", "F", "C", "F", "C", "Am", "G", "F", "C", "G", "C"]
TRIADS = {"C": (48, [60, 64, 67]), "Am": (45, [57, 60, 64]), "F": (41, [53, 57, 60]), "G": (43, [55, 59, 62])}


def _place(buf, start_beat, sig):
    i = int(start_beat * 60 / BPM * SR)
    end = min(len(buf), i + len(sig))
    buf[i:end] += sig[:end - i]


def _soft(m, dur, vol, a=0.03, r=0.25):
    """Warm 'bell' tone: sine + a little triangle, slow attack, long release."""
    f = midi_hz(m)
    return (tone(f, dur, "sine", vol=vol, a=a, d=0.3, s=0.55, r=r)
            + tone(f, dur, "triangle", vol=vol * 0.25, a=a, d=0.2, s=0.4, r=r))


def make_music():
    beat = 60 / BPM
    total = int(64 * beat * SR)
    lead, pad, bass, arp, drums = (np.zeros(total, np.float32) for _ in range(5))
    b = 0.0
    for m, d in LEAD:
        if m is not None:
            _place(lead, b, _soft(m, d * beat, 0.16))
        b += d
    kick = tone(110, 0.18, "sine", vol=0.25, slide=50, d=0.15, s=0.1)
    shaker = tone(13, 0.05, "noise", vol=0.015, a=0.01, d=0.03, s=0.2)
    for bar, ch in enumerate(CHORDS):
        root, tri = TRIADS[ch]
        for m in tri:                                   # pad: held chord, fades in
            _place(pad, bar * 4, tone(midi_hz(m), beat * 4, "sine", vol=0.045, a=0.6, d=0.5, s=0.8, r=0.6))
        for k in (0, 2):                                # bass: two soft notes per bar
            _place(bass, bar * 4 + k, tone(midi_hz(root), beat * 1.8, "triangle", vol=0.16, a=0.02, d=0.3, s=0.6, r=0.3))
        for k, idx in enumerate([0, 1, 2, 1, 0, 1, 2, 1]):  # gentle plucked arpeggio
            _place(arp, bar * 4 + k * .5, tone(midi_hz(tri[idx] + 12), beat * .45, "sine", vol=0.035, d=0.15, s=0.2, r=0.1))
        _place(drums, bar * 4, kick)
        _place(drums, bar * 4 + 2, kick)
        for k in range(4):
            _place(drums, bar * 4 + k + .5, shaker)
    left = bass + drums + pad * 1.1 + lead * 0.95 + arp * 1.2
    right = bass + drums + pad * 0.9 + lead * 1.05 + arp * 0.8
    st = np.stack([left, right], axis=1)
    return st / (np.abs(st).max() + 1e-6) * 0.6


def to_int16(a):
    return (np.clip(a, -1, 1) * 32767).astype(np.int16)


def write_wav(path, stereo):
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(to_int16(stereo).tobytes())
