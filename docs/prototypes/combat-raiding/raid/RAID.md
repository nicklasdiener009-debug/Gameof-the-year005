# Raids inside one world: rules and what the simulation says

Status: draft. The person has not confirmed the raid suggestions yet. Every number lives in `raid.data.json`.

**Result.** The suggested rules already stop raids from ruining anyone, but 61% of declared raids never happen and the raider seldom gets out. The improved rules meet all 15 targets, which were written before the first run. One is met only just: recovery time.

## The rules (improved version)
1. A team pays 10 seals to declare a raid on one site. A team earns about 1 seal per day it plays and can hold 30.
2. The server offers three start times, 20 to 56 hours ahead, when both teams usually play. The defender has 12 hours to choose, or the server picks.
3. Both sides gather within 10 minutes. Numbers are equal, at most 5 a side. Only people who were members for 7 days can fight. Someone who is kicked still counts for that raid.
4. The raid lasts 15 minutes. Raiders have one life. They take the core to their raid camp, 450 to 650 m away. The carrier moves at 3.2 m/s; a runner moves at 5.
5. If the carrier falls or disconnects, the core drops. A raider can pick it up within 25 seconds. After that, or if a defender touches it, it goes home and the raid is over.
6. If the core gets out, that site stands still until a new core is placed. The new one costs 40% less. The last working site can't be raided.
7. Afterwards the defender is protected for 7 days after a loss or 4 days after a defence. The same team can't raid them again for 21 days. Declaring a paid raid ends your own protection.
8. The defender gets one free revenge raid, valid for 10 days. It ignores protection and strength, but not the 48-hour gap, and gives no new revenge.
9. Raiders who stay away lose their seals and can't declare for 14 days. If defenders stay away, the raid moves once. The second time they pay a tribute of 35% of a core's cost and keep the core.
10. A team on holiday can rest for 3 days or more: no raids, and its factories stop.
11. A stolen core can't be traded. It can be used in an empty site or taken apart.

```
declared --> slotChosen --> active --> coreCarried <--> coreDropped
   |             |            |            |                 |
   v             v            v            v                 v
cancelled     cancelled    returned     extracted         returned --> ended
```
`extracted` and `returned` settle in the same server event as the gain and the loss, so a crash can't copy a core. A restart of up to 5 minutes pauses the raid; a longer one cancels it and pays the seals back. If a team disbands during a raid, that waits until the raid ends. When two teams declare at once, the first counts and the second pays nothing.

## Results
400 worlds for each column, 14 weeks, about 130 hours per player, seeds not used for tuning. Values are for 4 / 5 teams. **Bold** misses the target.

| Measure | Target | No protection | Suggested | Improved |
|---|---|---|---|---|
| Raids suffered per team per week, median | 0.1 to 0.6 | 0.50 / 0.50 | **0.07 / 0.07** | 0.29 / 0.29 |
| Same, busiest 5% of teams | up to 1.0 | **2.2 / 2.3** | 0.58 / 0.64 | 0.57 / 0.64 |
| Shortest gap, worst 5% of teams | 72 h or more | **0.3 h / 0.2 h** | 72 h / **71 h** | 96 h / 96 h |
| Teams raided at least once | 80% or more | 93% / 93% | **60% / 62%** | 84% / 86% |
| Raids that succeed | 20 to 40% | **53% / 52%** | **12% / 13%** | 29% / 30% |
| Cores stolen with nobody defending | up to 1% | **73% / 72%** | 0 / 0 | 0 / 0 |
| Progress lost to raiding, median | up to 8% | **91% / 93%** | 2% / 2% | 3% / 3% |
| Same, worst 5% of teams | up to 20% | **99.8% / 99.8%** | 8% / 9% | 10% / 11% |
| Time until a new core, median | 12 to 48 h | **114 h / 125 h** | **48.3 h / 48.6 h** | 24 h / 24 h |
| Same, worst 5% | up to 72 h | **1,394 h / 1,491 h** | **97 h / 97 h** | 71.7 h / 71.7 h |
| Hopelessly behind | up to 2% | **69% / 77%** | 0 / 0.1% | 0 / 0 |
| Gap between best and worst team, against no raiding | up to 1.15x | **9.3x / 14.4x** | 1.00x / 1.00x | 1.00x / 1.00x |
| An hour of raiding against an hour of building | 0.4 to 1.1 | **4.7 / 4.3** | **-0.4 / -0.2** | 0.5 / 0.7 |
| Play time spent on raids, median | up to 5% | 3% / 3% | 1% / 1% | 2% / 2% |
| Same, busiest 5% | up to 12% | **14% / 15%** | 5% / 5% | 6% / 7% |

"Hopelessly behind" means ending below 60% of what the same team reaches in the same world without raids. The column without protection is a worst case: real players would adapt or quit.

## Ways to abuse the rules
| Attempt | Suggested | Improved | Fix and evidence |
|---|---|---|---|
| Four teams rotate raids on one | Partly blocked: up to 3 in 7 days | Partly blocked: up to 2 in 7 days; the worst 5% lose 12% | 21-day limit per pair |
| Not defending, to dodge raids | **Works**: no raids at all | No gain: same progress as an honest team | Tribute |
| Picking an awkward start time | **Works**: raids fall to 0.1 a week | Blocked: same raids and progress | Server offers times that suit both |
| Declaring and not coming | **Works**: 0.40 wasted evenings a week | Partly blocked: 0.19 a week | Ban of 14 days |
| Friends raid you to keep others out | Partly blocked: 1 friend covers 26% of the time, 3 friends 78% | **Partly blocked**: 1 friend 34%, 3 friends 91% | Costs seals each time. No full fix |
| Friends farm cores | Blocked: loses seals | Blocked: loses seals | New core always costs at least what a stolen one is worth |
| Taking cores apart in a loop | Blocked | Blocked | Same rule, checked by a test |
| Staying weak to be safe | Costs 47% of progress | Costs 48% of progress | Best strength ever reached counts |
| Small second team as raider | **Works**: it can hand over the core | Blocked for cores | Stolen cores can't be traded; 14-day and stage limits |
| Holding revenge as a threat | **Works**: never expires | Blocked | 10-day limit |
| Adding or kicking members for a raid | **Works** | Blocked | 7-day membership; roster fixed at declaration |

## What should change in the suggestions
1. **Carry the core to a raid camp, not to your own land.** At 3.2 m/s, 15 minutes covers at most 2.9 km without a fight. With land 0.8 to 4 km away (my assumption), 23% of raids ran out of time while winning. A camp lifted success from 13% to 33%.
2. **Offer start times that suit both teams.** Raids that never happen fell from 61% to 28% with this change alone.
3. **Replace "only when enough members are online".** It lets a team dodge every raid. Use the tribute.
4. **Keep the 48-hour gap, but add 7 or 4 days of protection and the 21-day limit per pair.** Also let revenge respect the gap: it caused the shortest gap seen, 23 hours.
5. **Make a replacement core 40% cheaper, and never raid the last working site.** Under the suggested rules the slowest recovery took 503 hours.
6. **Apply these together.** Points 1 and 2 plus a lower online minimum, without 4 and 5, made the worst 5% lose 20%, up from 9%.

"The factory stands still until a new core is placed" can stay.

## Limits
- This tests numbers, not feelings. Fear and fun need a playtest.
- Player habits, seal prices and the fight curve (`simModel.duelWinCurve`) are my assumptions. The measured duel curve still has to replace mine. Steeper and flatter curves met all targets.
- **Factories must keep running while players are offline.** If they stop, 6.5% of teams fall hopelessly behind and a new core takes 145 hours. A cheaper core helped but did not meet every target.
- **Trade must survive a raid.** If raided teams refuse trade for two weeks, raiding always loses. An anonymous market avoids that. I shortened this penalty in the model to 3 days during tuning.
- With half the teams in other time zones, only 71% are ever raided. If every team is aggressive, three targets are missed slightly. Strong home defences make raiding not worth it.
- Core upgrades, walls and guard animals are not modelled separately. Portals have rules and tests, but no simulation. If worlds run on separate servers, a core crossing between them needs a shared transfer record.

## Files
`rules.mjs` (state machine), `sim.mjs`, `abuse.mjs`, `ablation.mjs`, `test.mjs` (26 tests, all pass; 600 random event storms without a lost or copied core or seal), `targets.json`, `results.json`, `abuse-results.json`. Run `node --test test.mjs`.

## Background
- Conan Exiles players [describe](https://forums.funcom.com/t/feedback-on-offline-raiding/208466) needing about 6 hours of attention a day, and a second account used to abuse offline protection. That led to the tribute.
- EVE Online [lets defenders set the hour](https://www.eveonline.com/news/view/upwell-2.0-structures-changes-coming-on-february-13th) and shifts it by up to two hours. Here the defender chooses from times that suit both.
- [An article on snowballing](https://code.tutsplus.com/the-snowball-effect-and-how-to-avoid-it-in-game-design--cms-21892a) recommends help that grows with the deficit over heavy penalties for the leader. That led to the cheaper replacement core.
- The Rust discussions I tried could not be read, so nothing here rests on them.
