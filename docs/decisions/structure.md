# Structure

Made by the project structure thread. None of these is a decision of the person.

**2026-12-21, Rust for simulation, server and client core.** One code runs in the server, in the client's copy of the factory and in the bots, so they cannot differ. The engine only draws and takes input. Other way: everything inside the engine, which ties us to it and makes tests without a screen harder.

**2026-12-21, the engine can be replaced.** The person asked for the choice to move to Unreal later. Rules in `docs/plan/STRUCTURE.md`, checked by `tools/ci/check.py engine`. A good moment to look at it again: stages 1 and 2 and a first sword fight are playable.

**2026-12-21, 60 steps a second, factories every third step.** Duels need the fine steps, factories don't. All times in the content are multiples of 50 ms.

**2026-12-21, machines and belts are computed at their events.** Exact, and about 1 ms per tick for 40,000 machines (`docs/proofs/`). Far factories run the same code in long stretches. Other way: simpler rules for far factories, which would need proof that they never drift.

**2026-12-21, clients compute their own team's factory themselves.** Traffic does not grow with the factory. Strangers get only what they can see.

**2026-12-21, a ledger decides about every item that changes worlds.** Two independent models found no copy and no loss, as long as nothing leaves a server before it is on disk.

**2026-12-21, large files in GitHub release packs, not in Git LFS.** The free allowance of 10 GB downloads a month would be used up by a few fresh checkouts.

**2026-12-21, one thread merges, with its own train.** GitHub's own merge queue is only for organizations.
