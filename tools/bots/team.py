"""Several bots of one team build one factory, drop out at random moments and come back.

    python3 team.py ../../content/data --bots 4 --stages 2 --crash-hours 0.5
"""
import argparse
import random
from collections import Counter

from brain import StageBot, Team
from client import LocalClient, play
from standin import TICKS, World, tables, test_map

HOUR = 3600 * TICKS
STAGES = ("settlement", "walls")


def team_game(data, bots, stages=1, hours=150, crash_hours=0, seed=1, log=None, habits=(), spread=1):
    """Plays until the stages are done. Bots drop out on average every `crash_hours`, stay away for
    up to ten minutes and forget everything. Gives the world, whether it was finished, and the crashes."""
    places = test_map(data, 11, 200, True) if stages > 1 else test_map(data)
    for place in places:
        place["pos"] = [round(v * spread) for v in place["pos"]]
    world = World(data, places, strict=True)
    team, chance, crashes = Team(habits), random.Random(seed), Counter()

    def seat(name):
        while True:
            game = StageBot.through(LocalClient(world, name), data, STAGES[:stages], log, team)
            end = world.tick + int(chance.expovariate(1 / (crash_hours * HOUR))) if crash_hours else None
            for wait in game:
                yield wait
                if end is not None and world.tick >= end:
                    break
            else:
                return
            game.close()
            crashes[name] += 1
            team.left(name)
            yield TICKS * chance.randint(1, 600)

    finished = play(world, [seat(f"bot{k}") for k in range(bots)], int(hours * HOUR))
    world.check()                 # nothing copied, nothing lost
    return world, finished, crashes


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("content")
    p.add_argument("--bots", type=int, default=2)
    p.add_argument("--stages", type=int, choices=(1, 2), default=1)
    p.add_argument("--crash-hours", type=float, default=0)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--habits", default="", help="yard, horse and kit, joined by commas")
    p.add_argument("--spread", type=float, default=1, help="how many times as far apart the ore places are")
    a = p.parse_args()
    say = lambda what, tick: print(f"{tick / HOUR:6.2f} h  {what}")
    world, finished, crashes = team_game(tables(a.content), a.bots, a.stages, crash_hours=a.crash_hours, seed=a.seed, log=say,
                                         habits=filter(None, a.habits.split(",")), spread=a.spread)
    print(f"{'finished' if finished else 'NOT FINISHED'} after {world.tick / HOUR:.1f} hours, "
          f"{len(world.things)} things built, {sum(crashes.values())} drop-outs")
