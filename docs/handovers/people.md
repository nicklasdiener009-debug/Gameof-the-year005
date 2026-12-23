# Handover: characters and their movement (2026-12-23)

Branch `claude/project-thread-bqo7s8`, not yet a pull request. It holds the module FFPeople (bodies from a pack,
own arms, and `FFStandIns`, moving stand-ins that replace `FFOthers`).

Next, in order:
1. Read the Unreal compile answer for c1f0135e (builds/answers.md in the shared folder), then open the pull request.
2. When pull request 213 is in main: set `FF_FIGHTS_THERE` to 1 in `FFStandIns.cpp`, compile again.
3. Nothing has been seen running in Unreal yet.

Outside the repository, in the shared folder under `characters/`: `person/` (worker scripts, game files, hair,
`PACK.md`), `clothes/`, `concepts/` (more people, horse and cart, animals).

Open: the worker's clothes look too new; gather, craft, carry and run were never drawn as clips; the pack has
no `motion.bin` yet, so FFPeople draws nothing and the stand-ins do the drawing.
