# The game's library

The one file that an engine loads. In it: the client core (`ff_`, [ff_client.h](../client-core/include/ff_client.h)) and the menus (`ffm_`, [ff_menus.h](../menus/include/ff_menus.h)). A test compares what is visible from outside with the two headers.

`python3 tools/client-core/build.py` builds for this system, `... build.py mac windows linux` for others too. In `target/client-core/`:

| File | |
|---|---|
| `include/` | both headers |
| `Mac/libff_game.dylib` | Apple and Intel, macOS 13 on |
| `Win64/ff_game.dll`, `ff_game.lib` | 64 bit |
| `Linux/libff_game.so` | glibc 2.17 on |
| `manifest.json` | versions, hash of the headers, hash of the source, size and hash of each library |

Two builds belong together when their `source_sha256` is the same.

[tests/cpp/engine.cpp](tests/cpp/engine.cpp) loads it as an engine does, opens a game and draws a menu.
