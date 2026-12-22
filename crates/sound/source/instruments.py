#!/usr/bin/env python3
"""Makes the instruments of the music, crates/sound/data/instruments/, out of FluidR3_GM.

    python3 crates/sound/source/instruments.py FluidR3_GM.sf2

FluidR3_GM is by Frank Wen and others, under the MIT licence; it is in the Ubuntu package
fluid-soundfont-gm. The low bell is worked out here and not recorded. Needs numpy and scipy.

One wave file per instrument, its notes one after the other; list.json tells where each lies. Every
note is brought to its exact pitch and to one loudness. Notes that are held get a long loop whose
end is blended into its start, plucked ones ring out.
"""
import hashlib
import json
import sys
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt, sosfiltfilt

from sf2 import FINE, ROOT, SAMPLE, SoundFont

SHA256 = "74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0"
OUT = Path(__file__).resolve().parents[1] / "data/instruments"
RATE = 24000
# name: bank, number, notes wanted, kind, most seconds, low pass
WANTED = {
    "lute": (0, 24, [40, 45, 50, 55, 59, 64, 69, 76], "ring", 3.0, 7000),
    "psaltery": (0, 46, [44, 49, 54, 56, 61, 68, 73, 78], "ring", 2.6, 9000),
    "dulcimer": (0, 15, [60, 67, 72, 79, 84], "ring", 2.4, 8000),
    "fiddle": (0, 110, [56, 62, 68, 74, 80, 86], "hold", 1.6, 7000),
    "viol": (0, 42, [37, 43, 49, 55, 61, 67], "hold", 1.8, 5000),
    "recorder": (0, 74, [72, 76, 81, 86], "hold", 1.2, 8000),
    "voices": (0, 52, [39, 45, 51, 57, 63, 69], "hold", 2.4, 4500),
    "pipe": (0, 109, [57], "hold", 2.4, 3500),
    "strings": (0, 48, [31, 37, 43, 49], "hold", 3.0, 3000),
    "frame_drum": (0, 117, [52], "hit", 0.9, 5000),
    "great_drum": (8, 116, [], "hit", 1.6, 3000),
}


def hertz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def pitch_of(x, note):
    """In half tones: where the first harmonics lie, the loud ones counted more."""
    size, off, weights = 1 << 19, 0, 0
    spectrum = np.abs(np.fft.rfft(x * np.hanning(len(x)), size))
    for k in range(1, 7):
        low, high = (int(hertz(note + cents / 100) * k * size / RATE) for cents in (-70, 70))
        peak = low + spectrum[low:high].argmax()
        off += spectrum[peak] * 12 * np.log2(peak * RATE / size / k / hertz(note))
        weights += spectrum[peak]
    return note + off / weights


def to_rate(x, rate, half_tones):
    """At RATE, and higher by so many half tones."""
    # Played `share` times as fast.
    share = Fraction(rate / RATE).limit_denominator(1000)
    x = resample_poly(x, share.denominator, share.numerator)
    at = np.arange(0, len(x) - 3, 2 ** (half_tones / 12))
    i = at.astype(int)
    t = at - i
    a, b, c, d = (np.concatenate([[0], x, [0, 0, 0]])[i + n] for n in range(4))
    return b + t * ((c - a) / 2 + t * (a - 2.5 * b + 2 * c - d / 2 + t * ((d - a) / 2 + 1.5 * (b - c))))


def ring_out(x, note, loop, most):
    """Goes on in the loop of the sound font, ever softer, as fast as it did before."""
    level = np.sqrt(uniform_filter1d(x**2, RATE // 20) + 1e-12)
    from_, to = int(0.3 * RATE), max(int(0.4 * RATE), len(x) - RATE // 20)
    falls = np.polyfit(np.arange(from_, min(to, len(x))) / RATE, 20 * np.log10(level[from_:min(to, len(x))]), 1)[0]
    falls = min(falls, -14.0)
    count = int(most * RATE)
    a, b = loop
    b = min(b, len(x) - 4.0)
    # A whole number of waves, or the end would be out of tune with the start.
    period = RATE / hertz(note)
    a = b - max(round((b - a) / period), 1) * period
    n = np.arange(max(count, len(x)))
    # Between two samples too: such a loop is a few waves long, and rounding would put it out of tune.
    y = np.interp(np.where(n < b, n, a + (n - b) % (b - a)), np.arange(len(x)), x)
    y *= 10 ** (np.maximum(n - b, 0) / RATE * falls / 20)
    y = y[:count]
    end = int(0.4 * RATE)
    y[-end:] *= np.cos(np.linspace(0, np.pi / 2, end)) ** 2
    return y


def hold(x, most):
    """A loop as long as possible, with its end blended into its start."""
    x = x[:int(most * RATE)]
    first = int(min(0.3 * RATE, len(x) * 0.3))
    # Even out the slow swelling, or the loop would be heard as beating.
    slow = np.sqrt(uniform_filter1d(x**2, int(0.09 * RATE)) + 1e-12)
    goal = np.median(slow[first:-int(0.1 * RATE)])
    turn = np.clip((np.arange(len(x)) - first * 0.6) / (first * 0.4), 0, 1)
    x = x * (1 + turn * (np.clip(goal / slow, 0.3, 3) - 1))
    blend = int(min(0.07 * RATE, len(x) * 0.07))
    end = len(x) - int(0.03 * RATE)
    tail = x[end - blend:end]
    best = (-9, 0, 0)
    least = int(min(0.3 * RATE, len(x) * 0.25))
    for start in range(first + blend, end - least):
        head = x[start - blend:start]
        # Longer is better, if it fits as well.
        alike = head @ tail / np.sqrt((head @ head) * (tail @ tail) + 1e-12)
        best = max(best, (alike + 0.04 * (end - start) / len(x), start, alike))
    _, start, alike = best
    alike = max(alike, 0)
    t = np.linspace(0, 1, blend)
    # Keeps the loudness, whether the two are alike or strangers.
    keep = 1 / np.sqrt((1 - t) ** 2 + t**2 + 2 * alike * t * (1 - t))
    x[end - blend:end] = (tail * (1 - t) + x[start - blend:start] * t) * keep
    return x[:end], start, alike


def bell(note):
    """A great bell: hum, prime, minor third, fifth, octave and above, each a pair that beats."""
    dice = np.random.default_rng(11)
    t = np.arange(int(7.0 * RATE)) / RATE
    out = np.zeros(len(t))
    for ratio, loud, lasts in [(0.5, 0.55, 3.2), (1, 1, 2.2), (1.19, 0.6, 1.7), (1.5, 0.28, 1.2), (2, 0.75, 1.3),
                               (2.51, 0.22, 0.7), (3.01, 0.2, 0.5), (4.16, 0.12, 0.3), (5.43, 0.07, 0.2), (6.79, 0.04, 0.12)]:
        for side in (-1, 1):
            f = hertz(note) * ratio * (1 + side * 0.0006)
            out += loud / 2 * np.exp(-t / lasts) * np.sin(2 * np.pi * f * t + dice.uniform(0, 0.6))
    out *= np.minimum(t / 0.004, 1)
    out[-RATE:] *= np.cos(np.linspace(0, np.pi / 2, RATE)) ** 2
    return out


def loudness(x):
    """The loudest 0.3 seconds, with the low part counted less, as ears do."""
    y = sosfilt(butter(1, 110, "high", fs=RATE, output="sos"), x)
    return np.sqrt(uniform_filter1d(y**2, int(0.3 * RATE)).max())


def main():
    source = Path(sys.argv[1])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SHA256, "another version of the sound font"
    font, listing = SoundFont(source), {}
    OUT.mkdir(exist_ok=True)
    made = {"bell": ("ring", [(50, bell(50), None)])}
    for name, (bank, number, notes, kind, most, dull) in WANTED.items():
        zones = {}
        for zone, _ in font.zones(bank, number):
            head = font.heads[zone[SAMPLE]]
            # The left one of a pair; both together would blur.
            if head[9] != 2 and zone[SAMPLE] not in [z[0] for z in zones.values()]:
                zones.setdefault(zone.get(ROOT, head[6]), (zone[SAMPLE], zone))
        notes = notes or [next(iter(zones))]
        takes = []
        for note in notes:
            head = font.heads[zones[note][0]]
            x = font.sound[head[1]:head[2]].astype(float) / 32768
            loop = np.array([head[3] - head[1], head[4] - head[1]]) * RATE / head[5]
            y = to_rate(x, head[5], 0)
            if kind == "hit":
                y = y[:int(most * RATE)]
                y[-1200:] *= np.linspace(1, 0, 1200) ** 2
                takes.append((note, y, None))
                continue
            # Without the strike at the start, where the pitch still moves.
            off = pitch_of(y[int(0.1 * RATE):][:RATE], note) - note
            y = to_rate(y, RATE, -off)
            loop = loop * 2 ** (off / 12)
            y = sosfiltfilt(butter(2, dull, fs=RATE, output="sos"), y)
            start = None
            if kind == "hold":
                y, start, alike = hold(y, most)
                # What goes round is heard longest, so that part has to be exact.
                left = pitch_of(y[start:][:RATE], note) - note
                y, start = to_rate(np.concatenate([y, y[start:start + 8]]), RATE, -left), start * 2 ** (left / 12)
                start, whole = round(start), round((len(y) + 3) - 8 * 2 ** (left / 12))
                y, off = y[:whole], off + left
            else:
                # High strings ring shorter.
                y = ring_out(y, note, loop, most * (1 - 0.4 * notes.index(note) / len(notes)))
            print(f"{name} {note}: was {100 * off:+.0f} cents (the font says {-zones[note][1].get(FINE, 0):+d}), {len(y) / RATE:.2f} s"
                  + (f", loop {(len(y) - start) / RATE:.2f} s, alike {alike:.2f}" if start else ""))
            takes.append((note, y, start))
        made[name] = (kind, takes)
    for name, (kind, takes) in made.items():
        whole, entries, at = [], [], 0
        for note, y, start in takes:
            y = sosfiltfilt(butter(2, 25, "high", fs=RATE, output="sos"), y) if kind != "hold" else y - y.mean()
            y = y / loudness(y)
            entries.append({"note": note, "at": at, "length": len(y), **({"loop": int(start)} if start else {})})
            whole.append(y)
            at += len(y)
        whole = np.concatenate(whole)
        # So that every note is as loud as every other of any instrument.
        scale = 0.95 / np.abs(whole).max()
        with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
            file.setparams((1, 2, RATE, 0, "NONE", ""))
            file.writeframes((whole * scale * 32767).round().astype("<i2").tobytes())
        listing[name] = {"loud": round(1 / scale, 4), "notes": entries}
        print(f"{name}.wav: {(OUT / f'{name}.wav').stat().st_size / 1000:.0f} kB")
    lines = ",\n".join(f' "{n}": {json.dumps(v)}' for n, v in sorted(listing.items()))
    (OUT / "list.json").write_text("{\n" + lines + "\n}\n")


if __name__ == "__main__":
    main()
