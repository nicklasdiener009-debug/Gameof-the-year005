"""The station's own rules, with small programs in place of the engine."""
import json
import subprocess
import sys

import pytest

import station


@pytest.fixture
def place(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "a.txt").write_text("a")
    for words in (["init", "-q", "-b", "main"], ["add", "."],
                  ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "a"]):
        subprocess.run(["git", *words], cwd=source, check=True)

    def go(steps=tuple(station.STEPS), free=0, **programs):
        def table(engine, code, out, kind):
            picture = f"open({str(out / 'film' / '0001.jpg')!r}, 'w').write('x')"
            return {name: [sys.executable, "-c", programs.get(name, picture if name == "film" else "print('fine')")]
                    for name in station.STEPS}
        result = station.station(tmp_path / "engine", tmp_path / "work", str(source), steps=steps, kind="Mac", table=table, free=free)
        assert result == json.loads((tmp_path / "work/out/result.json").read_text())
        return {name: step["state"] for name, step in result["steps"].items()}, result
    return go


def test_all_steps_pass(place, tmp_path):
    states, result = place()
    assert set(states.values()) == {"passed"} and len(result["version"]) == 40 and result["engine"] == "unknown"
    assert "fine" in (tmp_path / "work/out/build.log").read_text()


def test_after_a_failure_the_rest_is_not_run(place):
    states, result = place(build="raise SystemExit(3)")
    assert states == {"build": "failed", "generate": "not run", "test": "not run", "film": "not run"}
    assert result["steps"]["build"]["why"] == "ended with code 3"


def test_a_failed_test_does_not_stop_the_film(place):
    assert place(test="raise SystemExit(1)")[0] == {"build": "passed", "generate": "passed", "test": "failed", "film": "passed"}


def test_a_film_without_pictures_failed(place):
    assert place(film="pass")[0]["film"] == "failed"


def test_too_slow_is_stopped(place, monkeypatch):
    monkeypatch.setitem(station.STEPS, "build", 0.01)
    states, result = place(build="import time; time.sleep(60)")
    assert states["build"] == "failed" and result["steps"]["build"]["why"].startswith("stopped after")


def test_only_the_asked_steps_and_only_the_last_run(place, tmp_path):
    place()
    states, _ = place(steps=("build",))
    assert states == {"build": "passed", "generate": "not run", "test": "not run", "film": "not run"}
    assert not (tmp_path / "work/out/film/0001.jpg").exists()


def test_no_room_no_build(place):
    states, result = place(free=10**18)
    assert set(states.values()) == {"not run"} and "GB free" in result["steps"]["build"]["why"]


@pytest.mark.parametrize("kind", ["Mac", "Linux", "Win64"])
def test_every_system_has_all_commands(kind, tmp_path):
    assert set(station.commands(tmp_path, tmp_path, tmp_path, kind)) == set(station.STEPS)
