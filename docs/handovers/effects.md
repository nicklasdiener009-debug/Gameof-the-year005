# Handover: effects and weather (2026-12-22, paused)

This branch holds two pieces of work, neither in a pull request yet.

1. **Weather** (up to commit 06c0b3f): `crates/weather`, `ff_weather`. A fresh reader reviewed it and the faults are repaired.
2. **Effects** (on top): `ff_cover`, the Unreal module `FFEffects`, `Make/effects.py`, the factory's effects.

State of the checks:
- Last full `check.py` on the weather work: red in `rust` (a slip in our own test, since repaired and that test passes) and in `server`
  (`doors::strangers_leave_no_trace`, `wagons::a_route_goes_farther_than_one_sees`; this work does not change that crate; not yet
  tried on main alone).
- The effects work never had a full `check.py`. Its drawing, client and Unreal script tests passed.
- Unreal compiled an earlier state of it (964d916), both targets. Nothing was seen in Unreal.

Next: full check, pull request for weather, then for effects, with an independent review. Then the cost test and pictures on the Mac,
and day, night and fog in the sky after pull request 75.
