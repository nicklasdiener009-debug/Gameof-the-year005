# Client core

Everything of the client that isn't drawing or input: connection, mirror of the factories, own steps ahead of the server, looking and building. Rust programs use the crate. Engines load a C library and include one header, [include/ff_client.h](include/ff_client.h), which says everything in detail.

## Loading it

`python3 tools/client-core/build.py` builds for this system, `... build.py mac windows linux` for others too. In `target/client-core/`:

| File | For Unreal's `Build.cs` |
|---|---|
| `include/ff_client.h` | `PublicSystemIncludePaths` |
| `Mac/libff_client_core.dylib` (Apple and Intel, macOS 13 on) | `PublicAdditionalLibraries` and `RuntimeDependencies` |
| `Win64/ff_client_core.lib` and `.dll` (64 bit) | `.lib`: `PublicAdditionalLibraries`; `.dll`: `PublicDelayLoadDLLs` and `RuntimeDependencies` |
| `Linux/libff_client_core.so` (glibc 2.17 on) | `PublicAdditionalLibraries` and `RuntimeDependencies` |
| `manifest.json` | version, hash of the header, hash of the source, size and hash of each library |

The content is inside the library. A map pack is not: pass its bytes in `FfOpen.map`. `ff_open` refuses a header of another version. Two builds belong together when their `source_sha256` is the same.

## A frame

    FfOpen how = {sizeof(FfOpen)};              /* no address: a small land without a server */
    FfClient *c = ff_open(FF_CLIENT_VERSION, &how, why, sizeof why);
    /* once: ff_catalogue(c), ff_land(c), and ff_tile(c, column, row) for the tiles in sight */

    ff_send(c, &move);                          /* FF_MOVE, only when the keys change */
    ff_update(c, microseconds);
    const FfFrame *f = ff_frame(c);
    /* f->gone, then f->built: take away and add actors.  f->me.feet: put the camera there. */
    const FfLook *look = ff_look(c, &eye, &direction);   /* draw look->ghost, green if why is 0 */
    if (clicked) ff_click(c);                   /* ff_hold, ff_rotate, ff_back on other keys */
    const FfNear *n = ff_near(c, &eye, 100.0);  /* states of machines, goods on belts */
    /* a good lies at along + (along_next - along) * f->tick_part metres of FfBuilt.points */

With keys instead of single calls, `ff_hands` takes the place of `ff_look` and `ff_click`: give it the keys that are down, and it makes rows, takes away, keeps the ghost in place and sends the wishes. `ff_eyes` says where to put the camera, evened out over steps. [tests/cpp/build_with_keys.cpp](tests/cpp/build_with_keys.cpp) shows both.

Ours is x east, y up, z north, in metres. In Unreal that is `FVector(z, x, y) * 100`, and a quarter turn is 90 degrees of yaw.

[tests/cpp/build_a_belt.cpp](tests/cpp/build_a_belt.cpp) does all this without an engine. Costs with 2,100 machines and 20,300 goods in sight, measured by `src/speed.rs` on one core of a server: `ff_near` 0.4 ms, `ff_update` 0.002 ms.

## Not there yet

Goods and states in factories of other teams (the server doesn't send them), turning shafts in `ff_near`, and places, roads and regions of the map.
