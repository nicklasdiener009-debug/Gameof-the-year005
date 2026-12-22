"""Reads what instruments.py needs of a SoundFont 2 file: presets, zones, samples."""
import struct

import numpy as np

INSTRUMENT, SAMPLE, ROOT, FINE = 41, 53, 58, 52


class SoundFont:
    def __init__(self, path):
        self.data = open(path, "rb").read()
        self.parts = {}
        self._walk(12, len(self.data))
        self.sound = np.frombuffer(self.parts["smpl"], "<i2")
        self.heads = [struct.unpack("<20sIIIIIBbHH", r) for r in self._records("shdr", 46)]

    def _walk(self, at, end):
        while at + 8 <= end:
            name, size = struct.unpack("<4sI", self.data[at:at + 8])
            if name == b"LIST":
                self._walk(at + 12, at + 8 + size)
            else:
                self.parts[name.decode()] = memoryview(self.data)[at + 8:at + 8 + size]
            at += 8 + size + size % 2

    def _records(self, part, size):
        p = self.parts[part]
        return [bytes(p[i:i + size]) for i in range(0, len(p), size)]

    def _zones(self, heads, bags, gens, n):
        """The zones of preset or instrument n, each a dictionary; the common one is worked in."""
        first, last = heads[n], heads[n + 1]
        common, out = {}, []
        for b in range(first, last):
            zone = {}
            for g in range(bags[b], bags[b + 1]):
                kind, value = struct.unpack("<Hh", gens[g])
                zone[kind] = value
            if (INSTRUMENT if gens is self._pgen else SAMPLE) not in zone:
                if b == first:
                    common = zone
                continue
            out.append({**common, **zone})
        return out

    def zones(self, bank, number):
        """(zone of the instrument, zone of the preset) for all samples of a preset."""
        self._pgen, igen = self._records("pgen", 4), self._records("igen", 4)
        phdr = self._records("phdr", 38)
        n = next(i for i, r in enumerate(phdr) if struct.unpack("<HH", r[20:24]) == (number, bank))
        at = [struct.unpack("<H", r[24:26])[0] for r in phdr]
        bags = [struct.unpack("<H", r[:2])[0] for r in self._records("pbag", 4)]
        iat = [struct.unpack("<H", r[20:22])[0] for r in self._records("inst", 22)]
        ibags = [struct.unpack("<H", r[:2])[0] for r in self._records("ibag", 4)]
        out = []
        for p in self._zones(at, bags, self._pgen, n):
            for z in self._zones(iat, ibags, igen, p[INSTRUMENT]):
                out.append((z, p))
        return out

