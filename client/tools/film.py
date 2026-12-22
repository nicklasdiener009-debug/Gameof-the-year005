#!/usr/bin/env python3
"""Films a scene without a screen or graphics card.

    python3 client/tools/film.py res://factory/test.tscn out.mp4 --seconds 6
    python3 client/tools/film.py res://factory/test.tscn out.png --seconds 2     last picture

Words after -- go to the scene (OS.get_cmdline_user_args). Needs godot 4.8, xvfb and ffmpeg.
--slow uses the full renderer through a software Vulkan driver; the default is the simple one.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CLIENT = Path(__file__).resolve().parents[1]
DRIVER = Path("/opt/lavapipe/lvp_icd.json")


def main():
    argv, extra = sys.argv[1:], []
    if "--" in argv:
        cut = argv.index("--")
        argv, extra = argv[:cut], argv[cut + 1:]
    p = argparse.ArgumentParser()
    p.add_argument("scene")
    p.add_argument("out", type=Path)
    p.add_argument("--seconds", type=float, default=6)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--size", default="1280x720")
    p.add_argument("--slow", action="store_true")
    a = p.parse_args(argv)
    env = dict(os.environ)
    if DRIVER.exists():
        env["VK_ICD_FILENAMES"] = str(DRIVER)
    godot = shutil.which("godot") or sys.exit("godot is not installed")
    if not (CLIENT / ".godot").exists():
        subprocess.run([godot, "--headless", "--path", str(CLIENT), "--import"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "raw.avi"
        way = ["--rendering-method", "forward_plus"] if a.slow else ["--rendering-driver", "opengl3"]
        run = subprocess.run(
            ["xvfb-run", "-a", "-s", f"-screen 0 {a.size}x24", godot, "--path", str(CLIENT), *way,
             "--resolution", a.size, "--write-movie", str(raw), "--fixed-fps", str(a.fps), "--audio-driver", "Dummy",
             "--quit-after", str(round(a.seconds * a.fps)), a.scene, "--", *extra],
            env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        bad = [line for line in run.stdout.splitlines() if "ERROR" in line or "error:" in line.lower()]
        print("\n".join(bad))
        if run.returncode or not raw.exists():
            sys.exit(run.stdout[-3000:])
        a.out.parent.mkdir(parents=True, exist_ok=True)
        if a.out.suffix == ".png":
            how = ["-sseof", "-0.2", "-i", str(raw), "-update", "1"]
        else:
            how = ["-i", str(raw), "-an", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *how, str(a.out)], check=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
