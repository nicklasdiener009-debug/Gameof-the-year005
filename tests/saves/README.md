# Old saves

Worlds that people play in must open in every later build. These files prove it on every change. They are never changed and never deleted; new ones are added.

- `1.save`, `2.save` and so on: games of the real world. Beside each lie `1.content`, the content of its day, packed, and `1.txt`, what is in the save, for people to read and for the tests to compare.
- `container/`: one file per version of the save file itself (header, table, packing). The world inside is the small stand-in from `crates/save/tests/common`. A test in `crates/save/src/file.rs` loads them.
- `log/`: one action log per log version. `crates/save/tests/log.rs` reads them.

The tests for the real world are in `crates/server/tests/old_saves`:

- With the content of today, each save loads, nobody has lost anything, 1,000 ticks pass, and after saving and loading again it is the same world. Other numbers, new items and new recipes are fine.
- A game that is saved and loaded again and again goes on exactly as one that never stops (`again.rs`), so the log of a killed server replays to the same world.
- With the content of its own day, today's build writes the same bytes. If not, the layout changed without a new version.
- Every version of every section has a save here.
- Damaged and forged saves are refused, without a crash and without much memory.

## A test says that a layout changed

You changed what a part of the world writes, for example a new field. Then:

1. **Raise the version** of that section, and only of that one: in `LAYOUTS` in `crates/world/src/state.rs`, or `PEOPLE_VERSION` in `crates/server/src/game.rs`. Never change version 1 in place any more.
2. **Add a step** for the section to `UPGRADES` in `crates/save/src/upgrade.rs`. It gets the old bytes and gives the new ones, for example with an empty value for the new field. It must not use the types of today, which will change again. It is never deleted.
3. **Keep a save** with the new version, as below.

A section that is new also needs its name in `crates/server/tests/old_saves/keep.rs`. Old saves don't have it, so its reader must do without.

## Keeping another save

    cargo test -p ff-server --test old_saves record -- --ignored

It plays the script in `crates/server/tests/old_saves/play.rs`, checks that every kind of state is there, and writes the next number. Together the three files have about 80 kB. When something new can be saved, add it to the script and to the list in `record.rs` first.

Also needed when the newest `.content` can't be read any more, because the format of the content changed.

## A test says that something is gone

An item that a save holds is no longer in the content. Old worlds would not open. Put it back, or say in `content/renames.json` what it becomes. **The game does not read that file yet**: whoever needs it first adds it to `Content::renumber` in `crates/content`. Machines, belts, buildings, recipes, stages and unlocks can't be removed either, and the openings of a machine keep their order, because belts lead to them by number. `tools/ci/old_worlds.py` compares the content with main, so it also knows what no save here holds.
