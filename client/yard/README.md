# Forge yard

The first place that shows the look of the game: a forge, a water wheel with its gears, a
trip hammer, belts and a castle wall. Everything in it is made by the scripts in `make/`;
nothing is downloaded. What moves here moves by itself and is not part of the simulation.

Build it once, and again after a change in `make/` (needs numpy, scipy and Pillow; about a minute):

    mkdir -p client/yard/made/textures
    python3 client/yard/make/tex.py client/yard/made/textures
    python3 assets/yard/banners.py client/yard/made/textures
    python3 assets/yard/yard.py client/yard/made
    python3 client/tools/build.py
    godot --headless --path client --import

- `made/` is too large for git and is ignored.
- `tools/standin/yard/solids.txt` holds what the player bumps into. `yard.py` writes it; commit it.
- Node names must not end in a word that Godot's importer acts on, such as `wheel` or `col`.

## The fixed walk

`res://game/walk.tscn` moves the eyes along the same path of 30 seconds, past the first line, and quits. It counts
frames, not time. Made for Forward+; without a graphics card use Mesa's lavapipe:

    export VK_ICD_FILENAMES=<path>/lvp_icd.json
    xvfb-run -s "-screen 0 1280x720x24" godot --path client --audio-driver Dummy \
        --resolution 960x540 --fixed-fps 24 --write-movie walk.avi res://game/walk.tscn

With `-- --pictures=FOLDER` and no `--write-movie` it saves eight fixed moments.
