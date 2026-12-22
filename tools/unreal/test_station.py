"""The station's own rules, with small programs in place of the engine."""
import json
import subprocess
import sys

import pytest

import station


def checks(out, *states):
    """A program that leaves such results behind, as tools/unreal-check does."""
    found = json.dumps({"checks": {str(number): {"state": state} for number, state in enumerate(states)}})
    return f"import pathlib; f = pathlib.Path({str(out / 'check')!r}); f.mkdir(); (f / 'checks.json').write_text({found!r})"


@pytest.fixture
def place(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "a.txt").write_text("a")
    for words in (["init", "-q", "-b", "main"], ["add", "."],
                  ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "a"]):
        subprocess.run(["git", *words], cwd=source, check=True)

    def go(steps=tuple(station.STEPS), **programs):
        def table(engine, code, out):
            picture = f"open({str(out / 'walk' / '0001.jpg')!r}, 'w').write('x')"
            usual = {"walk": picture, "test": checks(out, "passed")}
            return {name: [sys.executable, "-c", programs.get(name, usual.get(name, "print('fine')"))]
                    for name in station.STEPS}
        result = station.station(tmp_path / "engine", tmp_path / "work", str(source), steps=steps, table=table)
        assert result == json.loads((tmp_path / "work/out/result.json").read_text())
        return {name: step["state"] for name, step in result["steps"].items()}, result
    return go


def test_all_steps_pass(place, tmp_path):
    states, result = place()
    assert set(states.values()) == {"passed"} and len(result["version"]) == 40 and result["engine"] == "unknown"
    assert "fine" in (tmp_path / "work/out/compile.log").read_text()


def test_after_a_failure_what_needs_it_is_not_run(place):
    states, result = place(compile="raise SystemExit(3)")
    assert states == {"space": "passed", "models": "passed", "library": "passed", "compile": "failed",
                      "assets": "not run", "test": "not run", "walk": "not run"}
    assert result["steps"]["compile"]["why"] == "ended with code 3"


def test_no_room_no_build(place):
    states, _ = place(space="raise SystemExit(1)")
    assert states.pop("space") == "failed" and set(states.values()) == {"not run"}


def test_a_failed_test_does_not_stop_the_film(place):
    states, _ = place(test="raise SystemExit(1)")
    assert states.pop("test") == "failed" and set(states.values()) == {"passed"}


def test_a_film_without_pictures_failed(place):
    assert place(walk="pass")[0]["walk"] == "failed"


def test_too_slow_is_stopped(place, monkeypatch):
    monkeypatch.setitem(station.STEPS, "compile", 0.01)
    states, result = place(compile="import time; time.sleep(60)")
    assert states["compile"] == "failed" and result["steps"]["compile"]["why"].startswith("stopped after")


def test_only_the_asked_steps_and_only_the_last_run(place, tmp_path):
    place()
    states, _ = place(steps=("compile",))
    assert states.pop("compile") == "passed" and set(states.values()) == {"not run"}
    assert not (tmp_path / "work/out/walk/0001.jpg").exists()


def test_every_step_has_a_command(tmp_path):
    assert set(station.commands(tmp_path, tmp_path, tmp_path)) == set(station.STEPS)


def test_make_py_knows_the_folder_it_may_use(place, tmp_path):
    states, _ = place(space="import os; print(os.environ['FF_HOME'])")
    assert states["space"] == "passed"
    assert (tmp_path / "work/out/space.log").read_text().strip() == str(tmp_path / "work")


@pytest.mark.parametrize("states, expected", [(("passed", "not measured"), "not measured"), (("not measured", "failed"), "failed"),
                                              ((), "not measured"), (("passed", "passed"), "passed")])
def test_only_measured_checks_count_as_passed(place, tmp_path, states, expected):
    found, result = place(test=checks(tmp_path / "work/out", *states))
    assert found["test"] == expected
    assert len(result["checks"]) == len(states)
