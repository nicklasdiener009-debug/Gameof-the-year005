# Sound and music: handover, 2026-12-22 (paused)

**On branch `claude/project-thread-108ysf`:** the new sounds (`crates/sound`, 14 tests, `examples/hear.rs`). No pull request yet. The last `check.py --since origin/main` was red in one server test, `course::over_an_awful_line`; this branch changes nothing in the server. The run before it was green in every part but 14 s over the time limit.

**In the shared project folder, `sound/music-and-rain.bundle` (branch `sound-music`):** the live music with its 12 MIT instrument files and rain (`Ear::rain`). `cargo test -p ff-sound` is green; the full check was not run.

**Next, in this order**
1. Run the check again; when green, open the pull request for the new sounds.
2. Second pull request: music and rain. The asset check must accept MIT with a `notice` file. The game must show `crates/sound/data/instruments/NOTICE.txt` in its credits (asked from the menus work).
3. In `crates/client-lib/src/sound.rs`, after the lessons branch is on main: pass region, weather (rain, wind, night), room, raid and fight mood, stage; start the music band; music volume as the last field of `FfHears`.
4. Events for doors, tools, swords, raids, alarms, carts and pipes, then the Unreal module `FFSound`.

Nothing has been judged by ear yet.
