# Plan for test tools and bots

Written 2026-12-21, before the engine choice. Nothing here depends on that choice except the client part of clips (T10) and frame time (T7b). Numbers marked "start" are starting values to correct after the first measurement.

## In short

- One headless server program is the thing we test. Bots talk to it through the same messages as real players.
- Everything a test does comes from a seed or a recorded action log, so every failure can be replayed.
- Fast checks run on every change, in under 10 minutes. Long ones run at night and before risky merges.
- Built and tested already: the content checker (`content-checker/`), the test factory generator (`bigfactory/`), the bad-connection relay (`netsim/`) and the crash model for trips (`crossing-model/`).
- Interfaces are in `structure/INTERFACES.md`, budgets in `structure/QUALITY.md`. If this page and those differ, those win.

## The tests

### 1. Same start, same result
The server can print a hash of the whole simulation state, split by area (belts, machines, power, fluids, players, raids). The test plays a recorded action log and compares hashes:

- twice in a row;
- with 1 worker thread and with many;
- on Linux and on Windows;
- straight through, and with a save and load in the middle;
- near and far: the same factory gives the same hash in both, because both run the same code.

When hashes differ, the tool searches for the first tick and the area where they part, and keeps the log as a new test.

### 2. Bots
A bot is a player without graphics. Behaviours: **builder** (places and connects a line until it delivers), **hauler** (moves items between storages), **leaver** (drops out at random moments, also in the middle of an action, and rejoins), **cheater** (sends impossible actions: too far away, items it doesn't have, someone else's storage, repeated or old messages), later **raider** and **duellist** (T13).

After every run these must hold:

- items made − used − delivered − destroyed = items in the world, for every item;
- after two quiet seconds each bot sees exactly what the server has in its area;
- every cheating action was refused and changed nothing;
- a returning bot is back in play within 5 seconds (start) with its items;
- the server neither crashed nor logged an error.

**Bad connections** come from a small relay between bot and server that delays, loses, repeats and reorders packets by seed. It needs no administrator rights and works on any system.

The relay is built and tested: `netsim/`. Its profiles are good, home, mobile and awful.

### 3. Large test factory and budgets
A generator builds a working factory from the real content and a seed: S = 500 machines, M = 5,000, L = 40,000 machines, spread over 20 sites of 5 teams, with 20 bots and up to 20 visitors.

The limits are in `structure/QUALITY.md` (for example 15 ms per server tick, 64 kbit/s per player, 25 MB per save).

Shared build machines are noisy, so on each change the tool measures the old and the new version side by side in the same run and fails when the new one is over 10% worse. Fixed limits are judged at night on one fixed machine. Every result goes into a history file, so slow creep shows too.

### 4. Old saves
Each time the save version goes up, the last save of the old version is stored for good, with a short summary (items per kind, machines, stage, teams). The test loads every stored save, compares the summary, runs 1,000 ticks, saves and loads again. Stored saves are never changed. A check fails if the save layout changed but the version number did not. Damaged and cut-off saves must give a clear error, never a crash.

### 5. Clips of visible steps
A clip is an action log plus a camera path. The client plays it frame by frame at a fixed step, so a slow machine still gives a smooth clip, and ffmpeg makes an mp4 of 10 to 30 seconds. The same run saves 5 still pictures. A person or Claude looks at them; there is no automatic picture comparison at first, because it fails on every wanted change to the art.

### 6. Trips: items that leave their world
An item can go from home to a raid or the expedition map and back. At every moment it must exist exactly once. Four layers of tests:

1. **On paper, done.** `crossing-model/` tries every order of events for a sword that two players drop, pick up, lose and take home. Home and host can crash between memory and disk, and requests to the ledger can come late, twice or never. With up to 2 crashes it finds no copy and no loss in 111,252 situations. It notices each of four rules that we break on purpose.
2. **With the real code:** the same random steps run in one process against the real trip code, millions of times a night.
3. **With the real programs:** bots make 10,000 trips while home, host and ledger are killed at random moments and connections drop. Afterwards a count over all saves and the ledger must match, for every item and every numbered thing.
4. **Special cases, each its own test:** the plug is pulled during a fight, on the way out, and while the loading screen shows; bags too full on return; a host that is given up and comes back; an old backup of a home world is restored; a new game version starts between leaving and returning; two devices log in as the same player.

### 7. Content
`content-checker/` proves that everything can be made, finds dead ends and jams, and estimates hours. Later a bot plays the first stage in the real simulation, and its totals must match the checker's.

## What runs when

| Fast: every change, under 10 minutes together | Night, and before risky merges |
|---|---|
| build, unit tests, formatting (4 min) | same-result test: 200,000 ticks, all variants, Windows too |
| both content checkers (½ min) | 25 bots for an hour on every connection profile |
| same-result test on S, 5,000 ticks (1 min) | 500 random seeds with random actions |
| one trip to a second server and back; `crossing-model` with 1 crash (¼ min) |  10,000 trips with servers killed at random; `crossing-model` with 2 crashes |
| 4 bots, "home" and "mobile", 2 game minutes (2 min) | L factory against all fixed limits |
| speed on S, old against new (1 min) | all old saves; damaged saves |
| the newest old save of each version (½ min) | clips of the main scenes |

"Risky" means a change to simulation, networking, saving or data formats. A nightly failure becomes the first task of the morning, and its seed or log becomes a fast test where possible.

**Where it runs.** The repository is public, so GitHub's standard machines are free. The fast checks run there on every pull request, and threads run the same command before they push. [QUALITY.md](QUALITY.md) has the details.

## Tasks

Each is meant to merge within a day. "Waits for" names what must be merged first. Files are below `tools/` unless said otherwise. Nobody outside this area edits them.

**T1. Content checker** (built, waits for the repository)
- Goal: prove the content can be finished and estimate hours.
- Files: `content-checker/`. Interfaces: data format 1.
- Checks: its own 35 tests.
- Done: runs on every change to content, and a deliberate mistake turns the check red.

**T2. Fast and nightly check scripts**
- Goal: one command for the fast set and one for the night set, the same for people, threads and GitHub.
- Files: `check/`. The GitHub workflow files belong to builds and merging. Waits for: repository.
- Checks: a failing step fails the whole command; the time of each step is printed.
- Done: the fast set runs on a change and stops at 10 minutes.

**T3. Same-result test**
- Goal: play an action log in all variants of section 1 and compare hashes.
- Files: `replay/`. Interfaces: `ff-server replay` and `hash`, action log. The log counts steps of 1/60 second; 3 steps are one tick. Waits for: first server with a tick.
- Checks: a build with a deliberate random number is caught, and the tool names the right tick and area.
- Done: the small version runs on every change.

**T4. Random action generator**
- Goal: make long valid and half-valid action logs from a seed.
- Files: `replay/fuzz/`. Interfaces: action list. Waits for: T3.
- Checks: the same seed gives the same log; a failing log is shortened automatically.
- Done: 500 seeds pass in a night run.

**T5. Bad-connection relay** (built)
- Goal: delay, loss, repeats, reordering and cuts by seed.
- Files: `netsim/`. Interfaces: UDP.
- Checks: measured delay and loss match the profile within 10%; the same seed makes the same decisions.
- Done: all four profiles work between two test programs.

**T6a. Bot base and builder**
- Goal: a bot that joins, builds a small line and sees it deliver.
- Files: `bots/`. Interfaces: message protocol, content. Waits for: joining and placing on the server.
- Checks: item count and same-view rules of section 2.
- Done: two bots build one line together on every change.

**T6b. Leaver and hauler**
- Goal: drop out at any moment and come back, on every profile.
- Files: `bots/`. Waits for: T5, T6a.
- Checks: nothing lost or doubled in 1,000 drop-outs.
- Done: short version on every change, long one at night.

**T6c. Cheater**
- Goal: send every action in impossible forms.
- Files: `bots/`. Waits for: T6a.
- Checks: all refused, state hash unchanged. A new action without a cheating test fails the check.
- Done: runs on every change. Independent review.

**T7a. Large test factory and server budgets** (generator built; F13 in the foundation plan)
- Goal: generate S, M and L, and measure tick, traffic, save and load.
- Files: `bigfactory/`. Interfaces: content, PlaceMany, `--metrics`. Still to do: turn the list into a save, and measure. Waits for: F3, F5, F7.
- Checks: the factory's output matches the content checker's numbers within 1%; a deliberate slowdown of 20% is caught.
- Done: S on every change, L at night, history kept.

**T7b. Frame time**
- Goal: measure the client on a camera flight over M.
- Files: `bigfactory/client/`. Waits for: engine choice, T7a.
- Checks: five runs differ by less than 5%.
- Done: numbers for the reference PC in the history.

**T8. Old saves**
- Goal: section 4.
- Files: `oldsaves/`; stored saves in the asset packs if above 1 MB. Interfaces: save header. Waits for: first save format.
- Checks: a layout change without a new version number is caught; 1,000 damaged saves give no crash.
- Done: runs on every change. Independent review.

**T9. Near and far give the same state**
- Goal: run the same factory both ways and switch between them at random times.
- Files: `replay/farsim/`. Waits for: far simulation, T7a.
- Checks: hashes are equal after 10 game hours, also after 100 switches.
- Done: S on every change, M at night.

**T10. Clips**
- Goal: section 5.
- Files: `clips/`. Waits for: engine choice, first visible client.
- Checks: two runs give the same frame count and length; the file plays on an iPhone.
- Done: one command turns a log and a camera path into an mp4 and 5 stills.

**T11. Stage bot**
- Goal: a bot plays stage 1 from start to delivery in the real simulation, using the content data only.
- Files: `bots/stage/`. Waits for: T6a, stage 1 content on the server.
- Checks: finishes without help; its production matches the content checker within 5%.
- Done: runs at night for every finished stage.

**T12. Correct the hours**
- Goal: replace the guesses in `assumptions.json` by measured times.
- Files: `content-checker/content_checker/assumptions.json`. Waits for: first playtest with people.
- Checks: the estimate for played stages is within 30% of the real time.
- Done: source of each number written beside it, and `measured` set to true, so wrong hours turn the check red.

**T14. Trips under fire** (test side of F15)
- Goal: section 6, layers 2 to 4.
- Files: `bots/trips/`. Interfaces: INTERFACES section 8, `--metrics` counters for trips. Waits for: F15, T5, T6a.
- Checks: each of the four rules, broken on purpose in a test build, is noticed; no item copied or lost in 10,000 trips.
- Done: one trip on every change, the rest at night. Independent review.

**T15. Changing the team size never pays**
- Goal: the rules in `team-size/README.md` hold on the server.
- Files: `bots/teamsize/`. Waits for: teams and deliveries on the server, and the person's yes to help for small teams.
- Checks: bots try kicking before a delivery, joining late, outsiders working on the land, and splitting up; none pays less than an honest team.
- Done: runs at night.

**T13. Raid and expedition bots**
- Goal: bots play both kinds of risk: raid time between teams, and expeditions on the loot map.
- Files: `bots/raid/`. Interfaces: raid and expedition rules as data. Waits for: T5, T6b, and the person's yes to the details of both modes.
- Checks: loot is in exactly one place after death, time-out, drop-out or a server restart at any moment; a raided factory keeps running; a team that did not allow raids can't be raided.
- Done: short version on every change, 1,000 random raids at night. Independent review.

**Order:** T1 and T2 first, T3 and T5 side by side, then T6a, T4 and T8, then the rest. T3, T5, T6a and T8 can each be a separate thread.

## Risks

- Hashes that differ between Windows and Linux are hard to repair late. T3 must run before the second simulation feature merges. Whole numbers in the simulation prevent most of it.
- Clips without a graphics card may be slow or look different. The engine comparison should measure this.
- The hours are a model. It is set so that Satisfactory comes out at about 100 hours for one player, which is one comparison point. `python3 -m content_checker.study` shows which guesses matter.
