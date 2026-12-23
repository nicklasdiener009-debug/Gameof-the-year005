# Handover: depth design, content and factory simulation (2026-12-23)

Areas: `content/`, `crates/content/`, `crates/progress/`, `crates/animals/`, factory simulation work, and the depth design in `docs/decisions/depth.md`.

## Done and merged
Depth design with its task table, machine part slots (PR 185), engine leftovers and the great engine (189), Winding Springs for faster machines (207), priority merger and splitter shares (228).

## Next, in this order
1. **Alternate recipes switchable once found** (depth.md task 3, factory gaps).
2. **Power grid:** switches, priority switch, storage tower (`weight_tower` does nothing today).
3. **Pumps and height, flow limits:** branch `factory/pumps` is not merged. Its `docs/handovers/factory.md` lists the review faults; keep that list when the two files meet.
4. **Depth task 2:** weapon, armour, guild, meal and trade tables for the sword thread and the simulation.
5. Factory overview in menus (menus' crate), rail carts and barges in the simulation.

The market and its sink are being built by Codex as `crates/economy` (draft PR 227). Don't build a second one.

## Promised to other threads
They were told "go" and add their own lines: decoration entries in `content/source/build.py` and `charters.txt` (farm and storage), stage 1 lesson tasks in `first_hour.txt` (new-player guidance), content for ore washer, rendering vat, millpond wheel and deep shaft (power and water). They own the two-player tests for the power and workshop machines.

## Traps
- `check.py content` does not build the content, so `content/data/` can fall behind `content/source/` unnoticed. Run `sh content/check_all.sh <python with numpy and scipy>` after any source change and commit what it writes. Making this an automatic check belongs to the owner of `tools/ci`.
- Take protocol numbers with `take.sh` and set exactly the number it gave.
- One full `check.py` run is longer than 10 minutes on a fresh build: run it in groups of steps. The disk can fill: delete `target/`.

## Still open in what was built
No menu for splitter shares or a picture of engine leftovers. The test player (`tools/player`) can't send a share.
