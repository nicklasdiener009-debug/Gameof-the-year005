# Decisions: builds and merging

**2026-12-21, the repository is public.** Decided by the person. So GitHub runs the fast checks on every pull request for free, and the `secrets` check looks for private details. There is no open-source licence: that is a separate choice of the person.

**2026-12-21, GitHub's own building blocks are pinned to an exact commit** in the workflows, so nobody can change them under us.

**2026-12-21, packs and playable versions stay out of GitHub.** Releases and the files of GitHub's checks can be downloaded by others, and publishing the game needs the person's yes. So packs and builds are kept in the project's shared folder.

**2026-12-21, pull requests that are ready together are tested together** on top of main, then merged one by one. Afterwards main must hold exactly the files that were tested.

**2026-12-22, the fast checks run on five machines**, and the server's test programs side by side, because half of the time went to tests that wait for a clock, one after the other. `MACHINES` in `tools/ci/check.py` divides the steps; a test makes sure that each step is on exactly one. Nothing compiles while the server's tests keep time.

**2026-12-22, a pull request runs only the steps that its files can affect** (`AFFECTS` in `tools/ci/check.py`). Only places that no other step reads are listed there, any other place means everything, and a test looks for Rust that reads a file from a listed place. Main and the night always run everything, so a mistake in that list shows within minutes of the merge.

**2026-12-22, numbers that must be unique are handed out**, not chosen: doors and pipes both had protocol 3. A gap in the numbers does no harm.

**2026-12-22, assets under the MIT licence are allowed** when `assets.json` names the file with the whole licence text (`notice`). It lets us share and sell, as long as that text goes along, so the game has to show it too.

**2026-12-23, a free local model works the nights** (`tools/local-ai/`): tests only, one new file per job, a draft
pull request from `local-ai/<job>` that is not merged before Claude has reviewed it. A weak model can't do harm with a
new test file; wider jobs wait until its tests have proved good.

**2026-12-23, the night worker uses a 16 GB card:** same model and file (Qwen4-35B-A3B Q4_K_M), more of it on the
card and a context of 131072, chosen from the card's size at each start. Speculative decoding is off, because an
unattended night must not end in a crash.
