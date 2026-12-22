# Working in this repository

Read `docs/status.md`, then the part of `docs/plan/STRUCTURE.md` about your area. Change only the folders your area owns.

- **Before a pull request:** `python3 tools/ci/check.py` must be green on exactly what you push. Never skip or loosen a check.
- **Everything here is public.** No personal details, chat texts, tokens or paths of our own machines, in files, commit messages or pull requests. Assets only when their licence allows sharing the files themselves.
- **Never push to main.** Only the builds and merging thread merges.
- **Pull request ready?** Send its number to the thread "Speed up tests and merging". It merges what is green and complete. Not ready yet: open it as a draft.
- **Something new to see?** Put a clip (mp4) or picture made from the game in the project's shared folder and name it in the pull request, for the person's progress page.
- **Only model scripts, texts or engine scripts changed?** Keep them in a pull request without code: that one is checked in a minute. `check.py --since origin/main` runs only what your commits can affect.
- **A new number** (protocol, command, message, save section): take it first with `take.sh` in the project's shared folder, `builds/numbers/`, so that no two branches use the same.
- **Simulation crates:** whole numbers only, no clock, no hash maps, no random numbers except `ff-base`. The check enforces it.
- **Crates of different areas never use each other.** `tools/ci/dependencies.toml` is the rule.
- **Interfaces** in `docs/plan/INTERFACES.md`: a change needs its owner, a new version and the areas that use it.
- **Balance numbers, items and recipes** are data in `content/`, never code.
- **Engine code only draws and takes input.** No game rule in `client/`; originals in formats every engine imports (`docs/plan/STRUCTURE.md`).
- **Large files** (over 1 MB) don't go into git; see `docs/plan/QUALITY.md`.
- **Done** means merged, working with two players, with evidence: a test, a measurement or a clip.
- Two failed tries, then another plan.
- Decisions go in `docs/decisions/<area>.md`, one dated paragraph each. A handover goes in `docs/handovers/<area>.md` and replaces the last one.
- Our own names, art, sounds and texts. Nothing copied from other games.
