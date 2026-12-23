# Handover: characters and their movement (2026-12-23)

Branch `claude/project-thread-h8endk` (continues `claude/project-thread-bqo7s8`, pull request 234), with its pull
request open. It holds the module FFPeople (bodies from a pack,
own arms, and `FFStandIns`, moving stand-ins that replace `FFOthers`, including what others hold and wear).

Next, in order:
1. See the pull request merged.
2. When pull request 213 is in main: set `FF_FIGHTS_THERE` to 1 in `FFStandIns.cpp`, compile again.
3. Nothing has been seen running in Unreal yet.

Outside the repository, in the shared folder under `characters/`: `person/` (worker scripts, game files, hair,
`PACK.md`), `clothes/`, `concepts/` (more people, horse and cart, animals). The complete pack is `packs/people-1/`;
`person/src/motion.py` writes its `motion.bin` (walks, run, carry, build, take, crank, gather, craft) and
`person/src/preview.py` films it without the engine (`characters/clips/movements-2026-12-23.mp4`).

Open: the worker's clothes look too new; FFPeople has not yet drawn this pack in Unreal (asked for in the next Mac
round). The movements pass the measurements of `unreal/Make/test_people.py` with the real file, except that the apron
comes within 5 cm of the middle of a thigh (9 cm with the test's own clips); look at it in Unreal.
