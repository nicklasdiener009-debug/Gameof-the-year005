"""The files of everybody who isn't fighting, before Unreal sees them.

    make(source, target)   source: the pack `people-1`; target: Data/Made/models/people

The bodies stay as they are, as those of the fighters do: x to the body's left, y up, z forward, metres.
Only what the module FFPeople can't do without is looked at, so that a mistake shows here and not in the game.
"""
import shutil
import struct
from pathlib import Path

import turn

BODIES = ("worker", "arms")
FARTHER = ("worker_1", "worker_2")
# What Source/FFPeople/Private/FFBeast can't do without, in every beast_*.glb.
BEAST = {"root", "body", "chest", "neck_1", "neck_2", "head", *(f"hind_{step}_{side}" for step in "abcd" for side in "lr")}


def bones(data):
    """The names of the bones in motion.bin, as Source/FFPeople/Private/FFMoves reads them."""
    if data[:4] != b"FFMO" or struct.unpack_from("<I", data, 4)[0] != 1:
        raise ValueError("motion.bin: not version 1 of our movements")
    many, at, names = struct.unpack_from("<I", data, 8)[0], 16, []
    for _ in range(many):
        long = data[at]
        names.append(data[at + 1:at + 1 + long].decode())
        at += 1 + long + 32
    return names


def make(source, target):
    source, target = Path(source), Path(target)
    missing = [name for name in ("motion.bin", *(f"{b}.glb" for b in BODIES)) if not (source / name).exists()]
    if missing:
        raise FileNotFoundError(f"{source}: {', '.join(missing)}")
    known = set(bones((source / "motion.bin").read_bytes()))
    worn = sorted(f.stem for f in source.glob("*.glb") if f.stem == "guard" or f.stem.endswith("_bare") or f.stem.startswith(("armour_", "sash", "folk_", "player_")))
    for name in (*BODIES, *FARTHER, *worn):
        if not (source / f"{name}.glb").exists():
            continue
        head, _ = turn.read(source / f"{name}.glb")
        joints = {head["nodes"][i]["name"] for i in head["skins"][0]["joints"]}
        if known != joints:
            raise ValueError(f"{name}.glb: other bones than motion.bin: {', '.join(sorted(known ^ joints))}")
    for file in sorted(source.glob("beast_*.glb")):
        head, _ = turn.read(file)
        if missing := BEAST - {head["nodes"][i]["name"] for i in head["skins"][0]["joints"]}:
            raise ValueError(f"{file.name}: without the bones {', '.join(sorted(missing))}")
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    for file in (*source.glob("*.glb"), source / "motion.bin", *(source / "tex").glob("*.png")):
        shutil.copyfile(file, target / file.name)
