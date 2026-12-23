# Handover: characters and their movement (2026-12-23)

Branch `claude/project-thread-bqo7s8`, with its pull request open. It holds the module FFPeople (bodies from a pack,
own arms, and `FFStandIns`, plain blades for sword fighters over the figures of `FFOthers`).

Next, in order:
1. See the pull request merged (c1f0135e compiled in Unreal without errors).
2. When pull request 213 is in main: set `FF_FIGHTS_THERE` to 1 in `FFStandIns.cpp`, compile again.
3. Nothing has been seen running in Unreal yet.

Outside the repository, in the shared folder under `characters/`: `person/` (worker scripts, game files, hair,
`PACK.md`), `clothes/`, `concepts/` (more people, horse and cart, animals).

Before a pack goes into a build: `FFOthers` (player area) must stop drawing bodies when `AFFPeople::Draws()`, or
everybody is there twice. Lying and reeling fighters are not shown yet.

Open: the worker's clothes look too new; gather, craft, carry and run were never drawn as clips; the pack has
no `motion.bin` yet, so FFPeople draws nothing.
