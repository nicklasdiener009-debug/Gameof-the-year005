"""Reads a .ffblocks file, as FFBlocksFile.h does: crates/terrain/PACK.md describes it."""


def read(data):
    """(kind, low, high) of every block and (kind, place) of every spot; places are x east, y up, z north in metres."""
    if data[:6] != b"FFBL\1\0":
        raise ValueError("not a .ffblocks file")
    at = 6

    def number():
        nonlocal at
        out = shift = 0
        while True:
            one = data[at]
            at += 1
            out |= (one & 127) << shift
            if one < 128:
                return out
            shift += 7

    def text():
        nonlocal at
        size = number()
        at += size
        return data[at - size:at].decode()

    def corner():
        return tuple(((v >> 1) ^ -(v & 1)) / 1000 for v in (number(), number(), number()))

    kinds = [text() for _ in range(number())]
    blocks, spots = [], []
    for _ in range(number()):
        at += 1
        blocks.append((kinds[data[at - 1]], corner(), corner()))
    for _ in range(number()):
        kind, _ = text(), text()
        at += 1
        spots.append((kind, corner()))
    return blocks, spots
