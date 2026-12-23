"""The first check with the real server, client core and network: two players, one factory."""
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import alone
import endure
import gaps
import loop
import many
import pair
import pytest
import real
import stage
import together
import walls
import works
from real import Broken


def test_two_players_build_a_line_drop_out_and_come_back(tmp_path):
    together.play(tmp_path, real.build())


@pytest.mark.slow
@pytest.mark.parametrize("connection, seed", [("home", 1), ("mobile", 2), ("awful", 1)])
def test_the_same_on_a_bad_line(tmp_path, connection, seed):
    together.play(tmp_path, real.build(), connection, seed)


@pytest.mark.slow
def test_25_players_drop_out_all_the_time(tmp_path):
    many.play(tmp_path, real.build())


def test_one_player_opens_the_workshop_by_the_real_rules():
    """Gathers, makes, builds, loads machines and pays, from an empty bag. Nothing is lost or comes from nowhere."""
    hours, player = alone.play("weaving")
    assert set(player.shop) == {"kiln", "joiner_bench"} and hours < 3


def test_a_line_makes_what_its_recipe_promises():
    """Forester, belt, bench, belt, chest, all turned by one horse mill, paid and built by a player."""
    real, promised = alone.line()
    assert abs(real - promised) <= 0.02 * promised


def test_the_rules_can_make_everything_of_the_first_stage():
    """Content that the simulation can't play yet has to show up here, not in a game."""
    report = gaps.ask()
    first = report["settlement"]
    assert not any(first[what] for what in ("missing", "refused with a liquid", "refused for another reason", "closed unlocks", "undeliverable"))
    print({stage: f"{r['goods'] - len(r['missing'])} of {r['goods']}" for stage, r in report.items()})


def test_a_refused_recipe_closes_what_depends_on_it():
    data = gaps.tables(gaps.ROOT / "content/data")
    everything = {"recipes": set(data["recipes"]), "resources": set(data["resources"])}
    whole = gaps.gaps(data, everything)
    assert not any(r["missing"] or r["closed unlocks"] or r["undeliverable"] for r in whole.values())
    first = gaps.gaps(data, {**everything, "recipes": everything["recipes"] - {"quicklime"}})["settlement"]
    assert {"quicklime", "mortar", "brick_panel", "foundation_course"} <= set(first["missing"])
    assert "great_foundations" in first["closed unlocks"] and "foundation_course" in first["undeliverable"]


@pytest.mark.slow
def test_a_factory_beats_the_workshop():
    """Extractors, long shafts, rows of machines: the whole delivery in half the time of a player without lines."""
    hours, _ = works.play()
    assert hours < 30


@pytest.mark.slow
def test_two_teams_go_through_build_raid_fight_and_rejoin():
    loop.play(say=lambda what: None)


@pytest.mark.slow
def test_two_players_go_on_into_stage_2_and_make_coke_through_a_line_of_pipes():
    assert walls.play("coal_and_coke", say=lambda what: None) < 32


@pytest.mark.slow
def test_two_players_share_a_factory_and_the_same_game_ends_the_same():
    with ThreadPoolExecutor(2) as pool:
        (hours, *players), (again, *others) = pool.map(lambda _: pair.play(), range(2))
    assert hours < 22 and hours == again
    assert [p.time for p in players] == [p.time for p in others]


def test_a_mistake_of_one_player_ends_the_game_for_both():
    def wrong():
        turns.wait(5)
        raise Broken("this is wrong")

    turns = pair.Turns(SimpleNamespace(ask=lambda wait, any: {"waited": wait, "hit": []}))
    with pytest.raises(Broken, match="this is wrong"):
        turns.play({"anna": lambda: turns.wait(1000), "bert": wrong})


@pytest.mark.slow
def test_one_player_finishes_the_first_stage_by_the_real_rules():
    hours, _ = alone.play(stage=True)
    assert hours < 70


@pytest.mark.parametrize("floors, wrong", [
    ({"1": [0, 9, 0]}, None),
    ({"1": [0, 9, 0], "3": [8, 9, 0]}, None),                       # nobody heard whether this one was laid
    ({}, "0 floors"),                                               # a floor is lost
    ({"1": [0, 9, 0], "4": [0, 9, 0]}, "2 floors"),                 # laid twice
    ({"1": [0, 9, 0], "5": [4, 9, 0]}, "1 floors"),                 # another one where one was taken up
    ({"1": [0, 9, 0], "2": [4, 9, 0]}, "is back"),
])
def test_a_wrong_floor_is_noticed(floors, wrong):
    worker = SimpleNamespace(laid=Counter({("Place", (0, 0)): 1, ("Place", (4, 0)): 1, ("Remove", (4, 0)): 1}),
                             open=Counter({("Place", (8, 0)): 1}), taken={2})
    if wrong:
        with pytest.raises(real.Broken, match=wrong):
            many.check_floors([worker], floors)
    else:
        many.check_floors([worker], floors)


def day(**other):
    usual = dict(things=100, machines=50, running=30, save_bytes=10_000, memory_kb=20_000, tick_us=10.0)
    return usual | other


@pytest.mark.parametrize("worse, wrong", [
    (lambda n: {}, None),
    (lambda n: {"tick_us": 10.0 + 30 * (n == 5)}, None),            # one slow day is the machine, not the game
    (lambda n: {"save_bytes": 10_000 + 100 * n}, "the save grows"),
    (lambda n: {"memory_kb": 20_000 + 1000 * n}, "the memory grows"),
    (lambda n: {"tick_us": 10.0 + 2 * n}, "gets slower"),
    (lambda n: {"things": 100 + n}, "keep its size"),
    (lambda n: {"running": 3}, "proves little"),
])
def test_what_gets_worse_day_by_day_is_noticed(worse, wrong):
    found = endure.judge([day(things=50), *(day(**worse(n)) for n in range(8))], grow=1)
    assert [w for w in found if wrong and wrong in w] == found and bool(found) == bool(wrong), found


@pytest.mark.slow
def test_a_workshop_survives_drop_outs_and_power_cuts_of_the_real_server():
    """The first 1.3 hours of play. The whole stage takes a quarter of an hour: `python3 stage.py`."""
    _, report, *_ = stage.play("mobile", drop=10, kill=10, faster=40, seed=4, until="weaving", stage=False)
    assert report["drops"] >= 5 and report["kills"] >= 3 and report["compared"] >= 2, report


@pytest.mark.slow
def test_a_world_stays_healthy_for_many_days():
    endure.play()


@pytest.mark.slow
def test_a_large_factory_stays_within_the_budgets_with_players_on_bad_lines():
    served = f"{endure.program()} --serve 30 --players 20 --modules 100 --bad-lines"
    budget = real.ROOT / "tools/budget"
    subprocess.run([sys.executable, budget / "budget.py", "--limits", budget / "limits.json", "--new", served], check=True)


def test_the_player_program_is_tidy():
    for words in (["fmt", "--check"], ["clippy", "--all-targets", "--locked", "--quiet", "--", "-D", "warnings"]):
        subprocess.run(["cargo", *words], cwd=real.ROOT / "tools/player", env=real.environment(), check=True)
