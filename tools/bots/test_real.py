"""The first check with the real server, client core and network: two players, one factory."""
import subprocess

import pytest
import real
import together


def test_two_players_build_a_line_drop_out_and_come_back(tmp_path):
    together.play(tmp_path, real.build())


@pytest.mark.slow
@pytest.mark.parametrize("connection, seed", [("home", 1), ("mobile", 2), ("awful", 1)])
def test_the_same_on_a_bad_line(tmp_path, connection, seed):
    together.play(tmp_path, real.build(), connection, seed)


def test_the_player_program_is_tidy():
    for words in (["fmt", "--check"], ["clippy", "--all-targets", "--locked", "--quiet", "--", "-D", "warnings"]):
        subprocess.run(["cargo", *words], cwd=real.ROOT / "tools/player", env=real.environment(), check=True)
