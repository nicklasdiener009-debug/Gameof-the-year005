# Handover: depth design, content and factory simulation (2026-12-23, after guild clocks, ore washer and rendering vat)

Areas: `content/`, `crates/content/`, `crates/progress/`, `crates/animals/`, factory simulation work, and the depth design in `docs/decisions/depth.md`.

## Done and merged
Depth design with its task table, machine part slots (PR 185), engine leftovers and the great engine (189), Winding Springs for faster machines (207), priority merger and splitter shares (228).

## Next, in this order
1. **Power grid.** `weight_tower` (`power_storage`) is buildable and does nothing. It needs stored energy per tower (saved), charging from surplus and discharging in `power.rs::weigh`, the same in `tests/common/slow.rs`; then switches and a priority switch. `weigh` runs once a second and also with 0 seconds after shaft changes, so energy must move by elapsed time only.
2. **Millpond wheel** (stores water, gives a surge) on the same storage rule.
3. **Pumps and flow limits** (branch `factory/pumps`, review faults in its copy of this file), then the **deep shaft** (stops unless pumped).
4. **Depth task 2:** weapon, armour, guild, meal and trade tables.
5. Factory overview (menus' crate). Rail carts and barges belong to the farm and storage thread; fractionating tower, pattern loom and clockwork assembler to the late-stage machines thread.

Alternate recipes are earned at guild clocks (`GiveForClock`, `KeepDrawing`). Open: the C interface has no clock list and no menu shows the choices; clock bonuses do nothing yet, so paid bonus changes are refused. The market is `crates/economy`, built by Codex.

## Promised to other threads
They were told "go" and add their own lines: decoration entries in `content/source/build.py` and `charters.txt` (farm and storage), stage 1 lesson tasks in `first_hour.txt` (new-player guidance), They own the two-player tests for the power and workshop machines.

## Traps
- `check.py content` does not build the content, so `content/data/` can fall behind `content/source/` unnoticed. Run `sh content/check_all.sh <python with numpy and scipy>` after any source change and commit what it writes. Making this an automatic check belongs to the owner of `tools/ci`.
- Take protocol numbers with `take.sh` and set exactly the number it gave.
- One full `check.py` run is longer than 10 minutes on a fresh build: run it in groups of steps. The disk can fill: delete `target/`.

## Still open in what was built
No menu for splitter shares or a picture of engine leftovers. The test player (`tools/player`) can't send a share.
