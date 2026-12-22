"""Makes the sounds of building from sums of dying tones and noise. Nothing is recorded or copied.

    python3 make_sounds.py sounds

Each kind comes in three versions, so that a row of pieces doesn't sound like a machine gun.
"""
import sys
import wave
from pathlib import Path

import numpy as np

RATE = 44100
rng = np.random.default_rng(7)


def silence(seconds):
    return np.zeros(int(seconds * RATE))


def tones(seconds, freqs, fades, loud, bend=0.0):
    """Tones that die out, as in a struck piece of wood or iron. `bend`: how much they start too high."""
    t = np.arange(int(seconds * RATE)) / RATE
    out = np.zeros_like(t)
    for f, fade, a in zip(freqs, fades, loud):
        f = f * rng.uniform(0.97, 1.03)
        turn = 2 * np.pi * f * (t + bend * 0.02 * (1 - np.exp(-t / 0.02)))
        out += a * np.sin(turn + rng.uniform(0, 0.6)) * np.exp(-t / fade)
    return out


def rush(seconds, low, high, fade, start=0.001):
    """Noise between two pitches that swells and dies."""
    n = int(seconds * RATE)
    spectrum = np.fft.rfft(rng.normal(size=n))
    f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum *= 1 / (1 + (f / high) ** 4) * (1 - 1 / (1 + (f / low) ** 4))
    out = np.fft.irfft(spectrum, n)
    t = np.arange(n) / RATE
    return out / np.abs(out).max() * np.exp(-t / fade) * np.minimum(t / start, 1)


def put(whole, part, at, loud=1.0):
    i = int(at * RATE)
    part = part[: len(whole) - i]
    whole[i : i + len(part)] += part * loud


def latch(whole, at, loud):
    """An iron bolt that falls into its place: two hard ticks close together."""
    for when, a in ((at, 0.55), (at + rng.uniform(0.024, 0.032), 1.0)):
        put(whole, tones(0.12, (1720, 2890, 4310, 6650), (0.020, 0.014, 0.010, 0.006), (0.5, 0.45, 0.3, 0.2)), when, a * loud)
        put(whole, rush(0.03, 2500, 9000, 0.004, 0.0003), when, 0.5 * a * loud)


def timber():
    out = silence(0.55)
    put(out, tones(0.5, (74, 118, 187, 296, 455), (0.085, 0.065, 0.045, 0.030, 0.018), (1.0, 0.7, 0.45, 0.28, 0.16), 0.5), 0)
    put(out, rush(0.2, 120, 1400, 0.018), 0, 0.5)
    put(out, rush(0.5, 500, 3500, 0.09, 0.03), 0.01, 0.05)
    latch(out, 0.055, 0.22)
    return out


def heavy():
    out = silence(0.8)
    put(out, tones(0.75, (46, 71, 109, 163, 244), (0.15, 0.11, 0.08, 0.05, 0.03), (1.0, 0.8, 0.5, 0.3, 0.18), 0.6), 0)
    put(out, rush(0.3, 60, 900, 0.03), 0, 0.6)
    put(out, rush(0.7, 700, 4200, 0.14, 0.04), 0.02, 0.07)
    latch(out, 0.075, 0.24)
    return out


def belt():
    out = silence(0.4)
    for k in range(4):
        put(out, tones(0.15, (310, 520, 890), (0.022, 0.016, 0.010), (0.8, 0.5, 0.3)), 0.034 * k, 0.45 + 0.12 * k)
        put(out, rush(0.05, 400, 3000, 0.006), 0.034 * k, 0.3)
    latch(out, 0.15, 0.35)
    return out


def away():
    out = silence(0.6)
    latch(out, 0.0, 0.32)
    put(out, tones(0.4, (132, 205, 330, 540), (0.05, 0.04, 0.03, 0.02), (0.8, 0.6, 0.4, 0.2)), 0.075, 0.7)
    put(out, rush(0.45, 300, 2600, 0.09, 0.03), 0.08, 0.16)
    return out


def turn():
    out = silence(0.12)
    latch(out, 0.0, 0.5)
    put(out, tones(0.08, (640, 1010), (0.012, 0.008), (0.6, 0.4)), 0.026, 0.4)
    return out


def refuse():
    out = silence(0.25)
    put(out, tones(0.2, (150, 236, 371), (0.030, 0.022, 0.014), (1.0, 0.6, 0.3)), 0)
    put(out, tones(0.2, (138, 219), (0.028, 0.02), (1.0, 0.5)), 0.085, 0.8)
    return out


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for make in (timber, heavy, belt, away, turn, refuse):
        for i in range(3):
            sound = np.tanh(make() * 1.3)
            end = min(400, len(sound))
            sound[-end:] *= np.linspace(1, 0, end)
            sound *= 0.8 / np.abs(sound).max()
            with wave.open(str(folder / f"{make.__name__}_{i + 1}.wav"), "wb") as file:
                file.setnchannels(1)
                file.setsampwidth(2)
                file.setframerate(RATE)
                file.writeframes((sound * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
