#!/usr/bin/env python3
"""Records a bot's game as the list of its commands, and plays it again.

    python3 record.py ../../content/data game.json.gz            play stage 1 and record it
    python3 record.py ../../content/data game.json.gz --stages 2    the first two stages
    python3 record.py ../../content/data game.json.gz --check    play it again and compare the end

The file holds [tick, player, number, command] rows. The start and these rows are the whole
game, as in the action log of docs/plan/INTERFACES.md, so the same file can later be turned into
commands for the real server.
"""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

from brain import StageBot
from client import LocalClient, play
from standin import TICKS, World, tables, test_map


class Recorder(World):
    def __init__(self, *args, **kw):
        self.log = []
        super().__init__(*args, **kw)

    def command(self, name, number, body):
        self.log.append([self.tick, name, number, body])
        return super().command(name, number, body)


def content_hash(folder):
    """Changes when any content file changes."""
    h = hashlib.sha256()
    for f in sorted(Path(folder).rglob("*.json")):
        h.update(str(f.relative_to(folder)).encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def state_hash(world):
    state = [world.tick, world.things, world.players, sorted(world.done), world.delivered, sorted(world.stages_done)]
    return hashlib.sha256(json.dumps(state, sort_keys=True, default=dict).encode()).hexdigest()


RARE = ("rock_oil_seep", "brimstone_vein", "wool_pasture", "madder_field", "woad_field", "silk_cocoon_pasture",
        "oak_log_grove", "oak_log_grove", "iron_ore_vein", "coal_vein")


def the_map(data, stages):
    """Stage 2 needs water, more ore of some kinds and more room. Stage 3 needs ores that are not everywhere."""
    if stages == 1:
        return test_map(data)
    return test_map(data, tiles=11, rivers=200, rich=True, rare=RARE if stages > 2 else ())


def record(folder, stages=1, hours=150):
    data = tables(folder)
    names = sorted(data["stages"], key=lambda s: data["stages"][s]["order"])[:stages]
    world = Recorder(data, the_map(data, stages))
    finished = play(world, [StageBot.through(LocalClient(world, "bot"), data, names)], hours * 3600 * TICKS)
    world.check()
    return {"format": 1, "content": content_hash(folder), "finished": finished, "stages": stages, "players": ["bot"],
            "end_tick": world.tick, "end_state": state_hash(world), "commands": world.log}


def replay(folder, game, every=None, look=None):
    """Plays a recorded game again. Calls look(world) every `every` ticks, if given."""
    if game["format"] != 1 or game["content"] != content_hash(folder):
        raise ValueError("this game was recorded with other content")
    data = tables(folder)
    world = World(data, the_map(data, game["stages"]))
    for name in game["players"]:
        world.join(name)
    rows, k, tick = game["commands"], 0, 0
    while tick < game["end_tick"]:
        stop = min(tick + every, game["end_tick"]) if every else game["end_tick"]
        while k < len(rows) and rows[k][0] <= stop:
            world.advance(rows[k][0])
            world.command(*rows[k][1:])
            k += 1
        world.advance(stop)
        tick = stop
        if look:
            every = look(world) or every
    return world


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("content")
    ap.add_argument("file")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stages", type=int, choices=(1, 2), default=1)
    o = ap.parse_args()
    if o.check:
        game = json.loads(gzip.decompress(Path(o.file).read_bytes()))
        same = state_hash(replay(o.content, game)) == game["end_state"]
        print("the same end" if same else "RED: the replay ended differently")
        return 0 if same else 1
    game = record(o.content, o.stages)
    Path(o.file).write_bytes(gzip.compress(json.dumps(game, separators=(",", ":")).encode(), mtime=0))
    print(f"{len(game['commands'])} commands, {game['end_tick'] / TICKS / 3600:.1f} hours, finished: {game['finished']}, {Path(o.file).stat().st_size:,} bytes")
    return 0 if game["finished"] else 1


if __name__ == "__main__":
    sys.exit(main())
