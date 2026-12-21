"""python look.py OUT.jpg|OUT.mp4 --models DIR --godot GODOT [--eye ..] [--look ..] things... : pictures and clips from Godot.

A thing is id[:level[:x[:y[:z[:turn]]]]]. x = east, y = north, z = up, in metres.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

a = argparse.ArgumentParser()
a.add_argument("out")
a.add_argument("things", nargs="+")
a.add_argument("--models", required=True)
a.add_argument("--godot", default=os.environ.get("GODOT", "godot"))
a.add_argument("--eye", type=float, nargs=3, default=(-7.5, -9.2, 3.4))
a.add_argument("--look", type=float, nargs=3, default=(-.4, -.6, 2.7))
a.add_argument("--fov", type=float, default=42)
a.add_argument("--size", type=int, nargs=2, default=(1280, 960))
a.add_argument("--seconds", type=float, default=6)
a.add_argument("--yard", default="", help="folder with the pictures of the forge yard, for ground, grass, flames and smoke")
a.add_argument("--open", type=float, default=.6, help="how far lids and doors stand open, how full stores are, 0 to 1")
a.add_argument("--flow", default="", help="goods that run through all machines from south to north, e.g. item_iron_ore,item_iron_bar")
a.add_argument("--flow-ends", type=float, nargs=2, default=(-8, 8), help="where the goods start and end, metres north")
a.add_argument("--orbit", type=float, default=0)
a.add_argument("--turns", type=float, default=1)
a.add_argument("--start", type=float, default=.1, help="turn of the drive shaft in the first picture")
a = a.parse_args()
things = []
for t in a.things:
    p = t.split(":")
    things.append([p[0]] + [float(v or 0) for v in p[1:]] + [0.0] * (6 - len(p)))
work = tempfile.mkdtemp()
scene = dict(models=os.path.abspath(a.models), size=a.size, eye=a.eye, look=a.look, fov=a.fov, orbit=a.orbit,
             turns=a.turns, start=a.start, open=a.open, yard=a.yard and os.path.abspath(a.yard), things=things,
             flow=[f for f in a.flow.split(",") if f], ends=a.flow_ends)
json.dump(scene, open(work + "/scene.json", "w"))
clip = a.out.endswith(".mp4")
frames = round(a.seconds * 24) if clip else 1
client = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "client")
r = subprocess.run(["xvfb-run", "-a", a.godot, "--path", client, "--script", "tools/models/look.gd", "--",
                    work + "/scene.json", work + "/f", str(frames)], capture_output=True, text=True)
made = sorted(glob.glob(work + "/f*.jpg"))
if len(made) != frames or "SCRIPT ERROR" in r.stderr:
    sys.exit(r.stdout[-1500:] + r.stderr[-2500:])
if clip:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", work + "/f%04d.jpg", "-c:v", "libx264",
                    "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out], check=True)
else:
    shutil.copy(made[0], a.out)
shutil.rmtree(work)
