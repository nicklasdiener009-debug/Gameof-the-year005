#!/usr/bin/env python3
"""Makes the files Unreal builds the land from: heights, pictures, shapes, water, trees.
An extraction map's buildings, the .ffblocks file beside it, come along for valley.py.

    python3 world/unreal/make_files.py [map pack]      a few seconds after the first time

Reads client/world/maps/world.ffmap unless told otherwise and writes unreal/Data/Made/world, which
stays out of git: it always comes out the same. Needs Rust, numpy, scipy and pillow, no Unreal.
"""
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parents[1] / "unreal/Data/Made/world"


def main(pack):
    if not pack.exists():
        sys.exit(f"{pack} is missing: the map is not in git, see world/README.md")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    jobs = [["cargo", "run", "--release", "--quiet", "--manifest-path", str(HERE / "export/Cargo.toml"), "--", str(pack), str(OUT)],
            [sys.executable, str(HERE / "make_marks.py"), str(OUT)]]
    running = [subprocess.Popen(job, stdout=subprocess.DEVNULL) for job in jobs]
    if any([job.wait() for job in running]):
        sys.exit("something went wrong, see above")
    buildings = pack.with_suffix(".ffblocks")
    if buildings.exists():
        shutil.copy(buildings, OUT / "buildings.ffblocks")
    print(f"{OUT}: {sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()) / 1e6:.0f} MB")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "client/world/maps/world.ffmap")
