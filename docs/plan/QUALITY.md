# Budgets, large files, checks and merging

## Budgets (starting values)

Test world: 5 teams, 20 players and during a raid 20 visitors*, 20 sites, 40,000 machines, 85,000 belts. Raised if players build larger. *The number of visitors is not decided.

| Budget | Limit | Where it comes from |
|---|---|---|
| Server tick (50 ms available), 99% of ticks | 15 ms | leaves room for slow machines and bursts |
| - belts and machines | 3 ms | measured 0.7 to 1.1 ms in the proof, pipes and power included |
| - pipe limits, height, long shafts, sorting | 2 ms | guess; the simple version costs under 0.05 ms |
| - players, duels, animals (3 steps) | 4 ms | guess |
| - network and all else | 6 ms | guess |
| Worst tick, also while saving | 40 ms | a player notices more |
| Frame on a middle-class PC | 16.6 ms, 99% under 25 ms | 60 pictures a second on a PC; the reference machine is still to be chosen |
| - client core inside the frame | 2 ms | guess |
| Traffic per player, average | 64 kbit/s down | mirroring makes it independent of factory size |
| Traffic per player, during a raid | 256 kbit/s down | a visitor's view of a busy site: about 3,900 events/s x 3 bytes = 95 kbit/s if all of it is visible |
| One site, sent when you come near | 100 kB | measured 63 kB of moving state, uncompressed; layout comes on top |
| Joining a game | 5 MB, 10 s on 10 Mbit/s | guess |
| Alarm from home to a player in another world | 1 s | guess |
| Leaving or entering a trip | 1 s | guess; one or two disk writes and a new connection |
| One extraction round, 24 players (not decided) | 5 ms of a tick, 200 MB | guess; no factories |
| Save of the test world | 25 MB | moving state measured at 1.3 MB; layout estimated at 5 MB; rest is reserve |
| Server memory | 2 GB | guess |

A budget check runs on every change with a factory of 10,000 machines and compares with main on the same machine in the same run, because shared machines vary; every night measures the whole test world. Over the limit fails. More than 10% slower than main fails too, after the measurement has been repeated.

## Large files

GitHub's own large-file storage includes 10 GB of storage and [10 GB of downloads a month](https://docs.github.com/en/billing/reference/product-usage-included), and [downloads by automatic checks count too](https://docs.github.com/en/billing/concepts/product-billing/git-lfs). With 1 GB of assets, ten fresh checkouts would use that up, and then it is switched off until the next month.

For now packs stay in the project's shared folder, `packs/<name>-<number>/`, because a release of a public repository is open to everybody. Once the person agrees to that, they are attached to a GitHub release of this repository, which has [no total size or download limit, under 2 GiB a file](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

- `assets/assets.json` lists every file: path, sha256, size, pack, source, author, licence, changes made. The check fails on a missing licence or one that is not on the allowed list.
- `tools/assets fetch [group]` downloads only the groups you need and checks each sha256. Simulation, server and content threads fetch nothing.
- Packs are never changed, only added, so an old commit always finds its files.
- A check refuses any file above 1 MB in git.

## Checks

| | When | Contents | Limit |
|---|---|---|---|
| Fast | every change | format and lints, forbidden dependencies, no floating point in the simulation, unit tests, content check, golden files, all old saves, 3 replays, two-player test, budget check, client builds | 10 minutes |
| Slow | nightly and before risky merges | servers and ledger killed at random moments during trips, long replays on 1 and 4 threads, random commands, 25 bots on bad connections, crash and restore, progress check with hours per stage, 8 game hours | 2 hours |

Risky means: simulation, messages, saves, or an interface version.

**Same result on every change:** a new build replays the recorded games. If a change alters results on purpose, the pull request says so and records them again. The reviewer checks that the difference is the intended one.

**Where they run:** the repository is public, so [GitHub's standard machines are free](https://docs.github.com/en/billing/concepts/product-billing/github-actions). `.github/workflows/checks.yml` runs the fast checks on every pull request and on main, divided over several machines (`MACHINES` in `check.py`) so that they stay well under ten minutes; `fast checks` is green only when all are. Threads run the same `tools/ci/check.py` before they push. The nightly set runs on GitHub too.

**Everything here can be read by anyone,** also after it is deleted. No names, addresses, chat texts, tokens or folders of our own machines. Assets only when their licence allows sharing the files themselves. The `secrets` check looks for what a pattern can find; the author and the reviewer look for the rest.

## Merging

GitHub's [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) is only for repositories of an organization. So the builds and merging thread is the queue:

1. An area thread opens a pull request with green fast checks and, where the rules ask for it, an independent review.
2. `tools/ci/train` takes the waiting ones in order, puts up to 5 together on top of main and runs the fast checks on that exact combination.
3. Green: it merges them one by one through the pull requests, giving GitHub the exact commit it expects each time. Afterwards the contents of main must be identical to what was tested.
4. Red: it halves the group to find the culprit, sends that one back and carries on with the rest.
5. Main moved meanwhile: start again at 2.
6. Main red: the train stops for everything except the fix.

Only this thread merges, and only when the check `fast checks` is green on the exact commit.

**Independent review** means a fresh helper that gets the change and the task, not the author's reasoning, and tries to break it. Needed for simulation, networking, saving and security.
