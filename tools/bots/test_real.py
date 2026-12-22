"""The first check with the real server, client core and network: two players, one factory."""
import subprocess
from collections import Counter
from types import SimpleNamespace

import alone
import many
import pytest
import real
import together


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
