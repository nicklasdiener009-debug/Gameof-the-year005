# Handover: depth design, content and factory simulation (2026-12-23, after the machines that ask for care)

Areas: `content/`, `crates/content/`, `crates/progress/`, `crates/animals/`, factory simulation work, and the depth design in `docs/decisions/depth.md`.

## Done and merged
Depth design with its task table, machine part slots (PR 185), engine leftovers and the great engine (189), Winding Springs for faster machines (207), priority merger and splitter shares (228).

Power grid (weight towers, millpond wheel, shaft clutches with ranks) and pumps with pipe height and the Deep Shaft, both in one pull request with a two-player test each (`power_grid.rs`, `pumps.rs`).

Parts that eat, trays, hoppers, hub bell and engine parts, ovens that warm up, forges that live on their neighbours' heat, and four machines: `Care` in `crates/factory/src/node.rs`, tests `care.rs`, `equal.rs` and `late_machines.rs`.

## Next, in this order
1. Wind that swings (the one part of FACTORY-RULES task 14 not built), and with it the two sails of `source/parts.txt`, which `extras.py` leaves out. The Treadwheel Crane needs a driver first.
2. Pipe flow limits belong to the pipes thread (`flow.rs`); they add to `sharing.rs` too. Valves and a lever to empty a network are not built by anyone.
3. A very long pump line still costs time that grows with the square of its length; `tests/speed.rs` `a_long_line_of_pumps` measures it.
4. **Depth task 2:** weapon, armour, guild, meal and trade tables.
5. Factory overview (menus' crate). Rail carts and barges belong to the farm and storage thread; fractionating tower, pattern loom and clockwork assembler to the late-stage machines thread.

Alternate recipes are earned at guild clocks (`GiveForClock`, `KeepDrawing`). Open: the C interface has no clock list and no menu shows the choices. The market is `crates/economy`, built by Codex.

## Promised to other threads
They were told "go" and add their own lines: decoration entries in `content/source/build.py` and `charters.txt` (farm and storage), stage 1 lesson tasks in `first_hour.txt` (new-player guidance), They own the two-player tests for the power and workshop machines.

## Traps
- `check.py content` builds the content in a copy and compares. When it is red, run `sh content/check_all.sh <python with numpy and scipy>` and commit what it writes.
- Take protocol numbers with `take.sh` and set exactly the number it gave.
- One full `check.py` run is longer than 10 minutes on a fresh build: run it in groups of steps. The disk can fill: delete `target/`.

## Still open in what was built
No menu for splitter shares or a picture of engine leftovers. The test player (`tools/player`) can't send a share.
