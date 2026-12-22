"""The judge, tried on made-up engines: it must turn red for every way in which nothing was really tested."""
import json
import platform
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import check as judge  # noqa: E402

GOOD = {name: ("Success", []) for name in judge.TESTS.values()}
SMOOTH = [(16.0, 5.0)] * 1000


def report(tests):
    entries = lambda errors: [{"event": {"type": "Error", "message": e}} for e in errors]
    return json.dumps({"tests": [{"fullTestPath": n, "state": s, "entries": entries(e)} for n, (s, e) in tests.items()]})


def engine(folder, tests=GOOD, frames=SMOOTH, log="LogInit: fine", sleep=0):
    """A program in the place of the editor that leaves what the real one would leave."""
    system = {"Darwin": "Mac", "Windows": "Win64", "Linux": "Linux"}[platform.system()]
    program = folder / "Engine/Binaries" / system / "UnrealEditor-Cmd"
    program.parent.mkdir(parents=True)
    times = "frame_ms,game_thread_ms,graphics_chip_ms\n" + "".join(f"{a},{b},{a - 1}\n" for a, b in frames)
    program.write_text(f"""#!{sys.executable}
import pathlib, sys, time
time.sleep({sleep})
print({log!r})
said = dict(a.split("=", 1) for a in sys.argv if a.startswith("-") and "=" in a)
if "-ReportExportPath" in said and {tests is not None}:
    folder = pathlib.Path(said["-ReportExportPath"]); folder.mkdir()
    (folder / "index.json").write_text("\\ufeff" + {report(tests or {})!r}, "utf-8")
if "-FFMeasure" in said:
    pathlib.Path(said["-FFMeasure"]).write_text({times!r})
sys.exit(3)
""", "utf-8")
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    return folder


def states(tmp_path, card=True, **how):
    minutes = how.pop("minutes", 1)
    result = judge.check(tmp_path / "unreal", engine(tmp_path / "engine", **how), tmp_path / "out", graphics_card=card, minutes=minutes)
    assert json.loads((tmp_path / "out/checks.json").read_text("utf-8")) == result
    return {name: c["state"] for name, c in result["checks"].items()}


def test_all_good_whatever_the_exit_code(tmp_path):
    assert set(states(tmp_path).values()) == {"passed"}


@pytest.mark.parametrize("tests", [None, {}, {**GOOD, "FactoryFighter.Game.Walks": ("Fail", ["no 5 metres"])},
                                   {**GOOD, "FactoryFighter.Game.Walks": ("Success", ["an error all the same"])},
                                   {**GOOD, "FactoryFighter.Game.Walks": ("NotRun", [])},
                                   {k: v for k, v in GOOD.items() if "Walks" not in k}])
def test_no_report_no_tests_or_a_failed_one_is_red(tmp_path, tests):
    found = states(tmp_path, tests=tests)
    assert found["walks"] == "failed" and found["frame time"] == "not measured"


def test_a_failed_test_of_another_area_is_red_under_its_own_name(tmp_path):
    assert states(tmp_path, tests={**GOOD, "FactoryFighter.Menus.Opens": ("Fail", [])})["FactoryFighter.Menus.Opens"] == "failed"


def test_a_program_that_hangs_is_stopped(tmp_path):
    assert states(tmp_path, tests=None, sleep=30, minutes=0.01)["yard loads"] == "failed"


@pytest.mark.parametrize("log", ["LogFFYard: Error: Model hammer is missing", "Fatal error: crash", ""])
def test_errors_of_ours_in_the_log_are_red(tmp_path, log):
    assert states(tmp_path, log=log)["nothing broken in the log"] == "failed"


@pytest.mark.parametrize("frames, state", [([(20.0, 5)] * 1000, "failed"), ([(10.0, 5)] * 970 + [(40.0, 5)] * 30, "failed"),
                                           ([(16.0, 5)] * 500, "failed"), ([], "failed")])
def test_slow_or_too_few_frames_are_red(tmp_path, frames, state):
    assert states(tmp_path, frames=frames)["frame time"] == state


def test_the_start_does_not_count(tmp_path):
    assert states(tmp_path, frames=[(2000.0, 5)] * 2 + SMOOTH)["frame time"] == "passed"


def test_without_a_graphics_card_nothing_is_called_fast(tmp_path):
    assert states(tmp_path, card=False)["frame time"] == "not measured"


@pytest.mark.parametrize("rule, says", [("import sys\ndef room(): sys.exit('only 9% of the memory is free')", "only 9%"),
                                        ("def room(): raise OSError('no such program')", "can't be asked"), (None, "can't be asked")])
def test_without_enough_memory_on_a_shared_computer_the_engine_never_starts(tmp_path, monkeypatch, rule, says):
    monkeypatch.setenv("FF_HOME", str(tmp_path / "home"))
    (tmp_path / "unreal").mkdir()
    if rule:
        (tmp_path / "unreal/make.py").write_text(rule, "utf-8")
    assert set(states(tmp_path).values()) == {"not measured"}
    assert says in (tmp_path / "out/checks.json").read_text("utf-8")
    assert not (tmp_path / "out/tests.log").exists()


def test_the_rule_is_asked_before_each_start(tmp_path, monkeypatch):
    monkeypatch.setenv("FF_HOME", str(tmp_path / "home"))
    (tmp_path / "unreal").mkdir()
    (tmp_path / "unreal/make.py").write_text(
        "from pathlib import Path\ndef room():\n    with open(Path(__file__).parent / 'asked', 'a') as f: f.write('x')\n", "utf-8")
    assert set(states(tmp_path).values()) == {"passed"}
    assert (tmp_path / "unreal/asked").read_text() == "xx"


def test_every_run_starts_with_our_own_settings(tmp_path):
    """The made-up engine spoils its settings file each time, as the real game does when it ends."""
    own = tmp_path / "unreal/Config/DefaultGameUserSettings.ini"
    own.parent.mkdir(parents=True)
    own.write_text("ours", "utf-8")
    program = engine(tmp_path / "engine")
    editor = judge.editor(program)
    lines = editor.read_text("utf-8").splitlines()
    lines.insert(1, f"""import pathlib, sys
used = pathlib.Path(next(a.split("=", 1)[1] for a in sys.argv if a.startswith("-GameUserSettingsINI=")))
with open({str(tmp_path / 'seen')!r}, "a") as f: f.write(used.read_text() + " ")
used.write_text("spoiled")""")
    editor.write_text("\n".join(lines) + "\n", "utf-8")
    judge.check(tmp_path / "unreal", program, tmp_path / "out", graphics_card=True, minutes=1)
    assert (tmp_path / "seen").read_text() == "ours ours " and own.read_text() == "ours"


def test_a_slow_game_says_which_part_is_slow(tmp_path):
    file = tmp_path / "frames.csv"
    file.write_text("frame_ms,game_thread_ms,graphics_chip_ms\n" + "30,5,29\n" * 1000, "utf-8")
    found = judge.judge_frames(file, True)
    assert found["state"] == "failed" and "graphics_chip_ms" in found["why"] and found["graphics_chip_ms"] == 29


def test_the_real_rule_has_the_name_we_call():
    assert "\ndef room():" in (Path(__file__).parents[2] / "unreal/make.py").read_text("utf-8")
