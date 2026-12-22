"""The first check with the real server, client core and network: two players, one factory."""
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import alone
import gaps
import many
import pair
import pytest
import real
import together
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


def test_the_player_program_is_tidy():
    for words in (["fmt", "--check"], ["clippy", "--all-targets", "--locked", "--quiet", "--", "-D", "warnings"]):
        subprocess.run(["cargo", *words], cwd=real.ROOT / "tools/player", env=real.environment(), check=True)
