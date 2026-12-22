# The game's library

The one file that an engine loads. In it: the client core (`ff_`, [ff_client.h](../client-core/include/ff_client.h)), the menus (`ffm_`, [ff_menus.h](../menus/include/ff_menus.h)) and the drawing of the running factories ([ff_game.h](include/ff_game.h)). A test compares what is visible from outside with the headers.

`ffm_open_game` opens the menus on the running game: `src/real.rs` answers what they ask and sends what is clicked. What the client core doesn't tell yet stays empty there: speed, chosen parts, the body, raids, what was done so far.

`src/sound.rs` tells `ff-sound` what stands, runs and walks around the player.

`src/draw.rs` tells `ff-drawing` what stands and moves near the player; `ff-drawing` decides where every good and part is. Only what has a model is drawn.

`python3 tools/client-core/build.py` builds for this system, `... build.py mac windows linux` for others too. In `target/client-core/`:

| File | |
|---|---|
| `include/` | the headers |
| `Mac/libff_game.dylib` | Apple and Intel, macOS 13 on |
| `Win64/ff_game.dll`, `ff_game.lib` | 64 bit |
| `Linux/libff_game.so` | glibc 2.17 on |
| `manifest.json` | versions, hash of the headers, hash of the source, size and hash of each library |

Two builds belong together when their `source_sha256` is the same.

[tests/cpp/engine.cpp](tests/cpp/engine.cpp) loads it as an engine does, opens a game and draws a menu and a chest.
