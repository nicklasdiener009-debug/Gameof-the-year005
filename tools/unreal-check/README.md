# Does the Unreal version work?

    python3 tools/unreal-check/check.py --project unreal --engine "<folder with Engine in it>" --out <folder>
    python3 -m pytest tools/unreal-check          the judge itself, two seconds, without an engine

Runs after `unreal/make.py library compile assets`, usually at the build station. It leaves `checks.json`:

| Check | Passed when |
|---|---|
| library plays | the Rust library is loaded and the game runs |
| yard loads | the yard stands, every piece has its mesh and a material of ours |
| walks | input given like a player's moves the body 5 m, and the eyes follow |
| builds | with the keys: takes a floor in hand, places it where the game says it may stand, and takes it away again |
| nothing broken in the log | no error of ours, no crash |
| frame time | the fixed walk at 1920 x 1080: 16.6 ms in the middle, 25 ms for 99 of 100 frames, on a real graphics card |

Any other test named `FactoryFighter.*` appears under its own name. A check is "passed", "failed" or "not measured". A test that didn't run, a missing report, a hang and too few frames are red. The exit code of the engine is not used. Without a graphics card the frame time is "not measured", never passed.

On a shared computer (`FF_HOME` is set) the engine starts only when `room()` of `unreal/make.py` agrees, which waits for enough free memory. If it does not, everything is "not measured".

The tests are in `unreal/Source/FFTests`; the stopwatch there is started with `-FFMeasure=<file>`. It writes the times of the frame, of three threads and of the graphics chip; a red result names the slowest part. `-FFProfileAt=30` puts the table of what the chip did into the log after 30 seconds. Every run gets a fresh copy of `Config/DefaultGameUserSettings.ini`, because the game keeps its settings when it ends.

**State:** the judge is tested on made-up engines. The C++ and the engine's options have not run in the real one yet.

**To come:** placing a machine on a real server while `ff-player` watches as second player. It waits for clicking in `FFPlayer` and for a server with the real map.
