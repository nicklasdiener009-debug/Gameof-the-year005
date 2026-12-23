# Handover: checks and merging (2026-12-23, 00:05 UTC)

The thread "Speed up tests and merging" alone merges and owns `tools/ci` and `.github`.

## How to merge
Main is protected: only by pull request, `fast checks` green, up to date with main. Finished pull requests are merged together on the merging branch and tested as one. Scripts (copies in the project files under `builds/`):
- `merging/bundle.sh origin/main N...` puts pull requests together on the current branch (it refuses names and takes out hidden attribution markers). It needs `/tmp/w/` and `~/work/repo` pointing at the checkout.
- `merging/pr.sh "title" "text"` opens the bundle's pull request. Change the branch and session address in both scripts to your own.
- `mac/setup/go.sh` merges what `~/work/bundle.now` names ("number sha") if `fast checks` is green.
- Anything under `unreal/` or a C header: ask the builds thread to compile the bundle first; answers are in `builds/answers.md`.
- Push once per bundle. A new push restarts the checks (6 to 10 minutes).

## Waiting
- **233** (232 lobby test fix, 228 priority merger, and this note): merge when green. Code compiles for Unreal (e82a12e; this note is the only change since).
- **211** raid key parts (a520e797, protocol 22): owner says ready once GitHub is green.
- **223** sorting gate window (4510b004): only after `builds/answers.md` says that head compiles.
- **213** sword fights through the server: conflicts; its owner merges main.
- **230, 231** are green (231 compiled) but nobody has handed them in. **227, 75** are drafts.

## Making checks faster and steadier (next work)
- On 4-core cloud machines the full check now takes over 600 s (up to 1198 s seen). GitHub splits it over five machines and is fine. Measure per step before changing anything.
- `tools/budget` `test_a_fifth_slower_is_caught_every_time` failed by chance locally; no cause yet, its owner wants a failing run's output.
- Sound's test wants a line in `crates/sound/data/events.json` for every new event; add it when a bundle fails on that.
- Every merge conflict so far came from branches that sat behind main: ask owners to merge main right before handing in.
