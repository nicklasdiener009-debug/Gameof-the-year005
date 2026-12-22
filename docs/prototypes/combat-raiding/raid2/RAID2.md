# Raid hours: rules and what the simulation says

2026-12-22, version 4. Replaces `../raid/`. New in version 4: rule 7 rewards half a team that goes out almost fully, and robbing only the open mines counts less, so that somebody can stay at home. New since version 2: a key part is worth almost nothing (it stays cheap), a sack holds half an hour of goods instead of a quarter, and the fight curve and fight length come from `../fair/`. Numbers are in `raid2.data.json` and are starting values. Results come from simulated players, not people. How much an extra person counts in a fight, and how wounds carry over, are still guesses.

## Rules
1. **Sign up** for the next full hour until 5 minutes before. At least half of the active members must be online and agree (two in a team of 2 to 4, one if alone). After that it binds: logging off does not close the base. Raiding starts in stage 3, after 30 hours of play.
2. **Matching:** same stage, team size at most 1 apart, similar skill, another world. You raid one team, a different team raids you. The same pair meets at most once in 7 days.
3. **The hour:** the portal stays open and everyone comes and goes. Raiders arrive at the visitor gate and break a wall, or empty the open mines outside it, which is quick but pays little. They leave through a **raid camp 400 m from the site**.
4. **Loot:** one key part per team per day, only tier 3 and up. The machine drops one tier and keeps running. Each raider can also carry one sack of goods, limited by value.
5. **Death** abroad sends you home. You can defend but not rejoin that raid. A defender who dies is out for 10 minutes. Whoever is still abroad at the end loses what they carry.
6. **A guard on a standing wall** who is outnumbered stays up and drops stones, which cuts the raiders' speed to 35%. This is what makes one guard worth leaving behind.
7. **Reward for leaving:** up to 10% more machine speed (tier 4 and up) for 3 played days. **With half the team out it is already 7%**, all of it needs everybody. Out means 5 minutes, or dead over there. Somebody who never attacked the base itself (60 blows against walls, half a sack or a key part) counts 60%. Days without play don't count.
8. **Disconnecting** drops a carried part at once; the body stays 5 minutes. No portal within 20 seconds of a hit.

## 1. Who goes, who stays (equal teams, best mix)

| Team of 4 | On average away | All four away | Raids on the wall that win |
|---|---|---|---|
| No alarm | 3.9 | 93% | 76% |
| Tripwire and geese | 2.4 | 13% | 12% |
| Great bell | 2.8 | 25% | 13% |
| Mirror tower too | 3.3 | 62% | 20% |
| Best three tools | 3.6 | 73% | 23% |

- **What a guard is worth:** how often a base loses a key part when raiders of the same number come to its wall (`node guard.mjs`).

| No alarm / great bell | Nobody home | One at home | Two at home |
|---|---|---|---|
| Two players | 82 / 36% | 24 / 9% | |
| Three players | 81 / 37% | 29 / 12% | 21 / 11% |
| Four players | 81 / 40% | 34 / 15% | 26 / 13% |

- **Two players:** the next best split costs them 0.06 hours of progress or less, so leaving a guard is a choice and no duty. With an alarm they do it in 6 to 30% of raids (before: 0 to 1%), without one in 5%. **So both still go most of the time.** A solo player always goes.
- Teams of 3 and 4 have a real choice with one to three tools. Without any alarm nearly everybody goes: a reason to build the first one.
- **Bases are really attacked now.** Before, solo players and pairs mostly emptied open mines: only 2 to 4% and 10 to 28% of their raids went for a wall when the victim had an alarm. Now it is 39 to 64% and 53 to 59%.
- From version 2, not computed again: **without a reward for leaving, 99% of teams stay home** and nobody raids. Rule 7 matters more than any alarm.
- Also from version 2: if the exit is the far visitor gate instead of a camp, wall raids win 9 to 13%.
- **Time:** four raiders break a fed wall in 10 minutes (three 11:46, two 14:17, one 20), a neglected one in 2 to 4. The way back takes 5:27 to 9:37, on average 7:37. So a called-back raider arrives in time only if the alarm comes when the wall is first hit.

**Tools and counters** (4 raiders against 1 guard and 3 who return; raiders win 41% with no tools)

| Tool | Not countered | Countered by |
|---|---|---|
| Tripwire and geese | 21% | wire cutters, soft boots: 30% |
| Great bell | 15% | felt for the clapper: 30% |
| Mirror tower | 21% | smoke pot: 33% |
| Clockwork guard | 34% | winding key: 39% |
| Portcullis, false key part | 41%, 40% | iron wedge, touchstone: 41%, 42% |
| Dogs, homing stone | add nothing measurable to a bell | marrow bone; any hit breaks the stone |
| All nine | 8% | 17% |

The model draws a chance for each tool. In the game there are no dice: each tool has a fixed reach and one thing that beats it (`docs/decisions/raids.md`), so these percentages are only a first guess.

The bell, tower, dogs, portcullis, clockwork guard and false part had **no counter in the design**, so I invented the ones above. **A site should hold at most three defence tools**, or late raids die out. The grappling hook is not simulated: let it carry one person in, but never a key part out.

## 2. Walls (for the content data)

| Per 4 m | Health | Eats a day |
|---|---|---|
| Timber palisade | 1,200 | 2 timber beams |
| Mortared | 1,500 | 6 brick, 2 iron straps |
| Iron-bound | 2,400 | 12 brick, 3 steel plate |
| Bastion | 2,800 | 6 cut stone, 1 crucible steel |

A fed wall takes 20% of the damage. Raiders do 10, 14, 17 or 20 health a second with 1 to 4 people, and a third more from stage 4.

**Climb with value.** Add one table to the balance data, `upkeep_by_points`, and count per site: a tier 3 key part is 1 point, tier 4 is 2, tier 5 is 3, in machines, racks and chests alike. Percent of the amounts above, straight lines in between: 0: 60, 5: 100, 10: 170, 20: 285, 40: 480, 80: 810, 160: 1,360, 320: 2,290. Stores less than 250 m apart count as one site, so splitting a store gains nothing. A solo player pays 50%, two 70%, three 85%.

One big site costs 30% more than three small ones. Spread out, a team of 4 pays 2.3 to 8.0% of a day's output and a solo player 1.2 to 3.0%. This assumes 15, 60 and 180 points in stages 3, 4 and 5.

## 3. Fourteen weeks (300 teams, 6 runs)

| | Bonus | Slowdown | Neither |
|---|---|---|---|
| Teams that camp (sign up in under 1 week in 4) | 18% | 11% | 24% |
| Speed of peaceful teams against never raiding, median | 99.3% | 92.7% | 100% |
| Speed of solo teams, median / slowest 5% | 91% / 72% | 87% / 69% | 92% / 70% |
| Hopelessly behind (under 60%) | 0.3% | 0.3% | 0% |
| Key parts lost per team a week, median / busiest 5% | 0.14 / 0.64 | 0.14 / 0.64 | 0.08 / 0.64 |

**Take the bonus.** The slowdown moves only 7 points more teams to raid, and costs peaceful teams 7% of their speed. Theft itself is small: the worst 5% lose 4.6% of their progress, solo teams 5.9%. The rest of the slow 5% is simply the time they spend raiding. Weak teams are not hit harder, because they meet weak teams.

## 4. How many teams are needed (one region)

| Active teams | Matched, all day | 2 to 8 at night | 18 to 23 |
|---|---|---|---|
| 50 | 20% | 3% | 26% |
| 200 | 46% | 14% | 55% |
| 800 | 73% | 33% | 81% |
| 1,600 | 83% | 50% | 89% |

About **800 active teams** give good evenings; nights stay thin even at 1,600. Below that, open raids only every 2nd or 3rd hour (200 teams: 46% becomes 56 or 61%) and show how many teams are waiting. Don't mix stages: more matches, but only 4 in 10 are fair.

## 5. Tricks

| Trick | Result |
|---|---|
| Open, then log off | Blocked: 0.8 to 2.3 hours worse than playing normally |
| Everyone waits outside for the bonus | Blocked: 0.6 to 2.1 hours worse |
| Two friends raid each other | With the 7-day rule they meet in 17% of sign-ups, without it in 75 to 95%. Stolen parts are bound for 7 days |
| Sign up at empty hours for a free bonus | Up to 80% free if every empty hour counts, 18 to 23% if only the first in a row does. **Partly blocked** |
| Hide your strength (20 points) | 2.2 times the parts won. Use the best rating of the last 30 days. **Partly blocked** |
| Move parts away before a raid | Blocked from sign-up to the end |
| Change teams around a raid | Blocked |
| Drop out while carrying, flee through the portal | Blocked by rule 8 |
| Second team | New teams need 30 hours; bound parts slow the trade. **Partly blocked** |
| Camp at the exit | Two camps and 8 safe seconds at the gate. **Not simulated** |

## Problems
1. **A key part is cheap** and stays so: about 16 seconds of a stage 3 team's work. Losing one costs a tier until it is replaced, not hours. The sack is what raiders really go for, so it holds half an hour of goods.
2. **Sacks need a value limit.** One stack of 50 Scribe's Libraries is worth nearly two hours.
3. **Locked and Open Hub hardly matter** (7.3 against 8.0% lost), because pulling takes 90 seconds after a 10-minute wall.
4. **13 of 24 checks against targets pass** (`node check.mjs`). Missed: solo players have no choice and pairs mostly both go; wall raids win too rarely with many alarms, and too often against pairs and threes without one; keen raiders fall further behind than 20%; upkeep in stage 5 is a hair over 8%.

## What this can't tell
How much people enjoy raids, how many machines a team really has, the daily activity curve, and the balance of wall time against way back, which is sharp: at 2,100 health instead of 2,400, all-in was best for an unalarmed team in an earlier run. Real walls will differ, so playtest that first. In a fight each pair duels side by side, an extra person counts as 45 skill points, and wounds carry over.

**Checked against the game's own fight code** (`group.mjs`, `group.txt`): 45 points are too few for open ground and too many for a doorway.

| Smaller side wins, equal skill | 1 v 2 | 2 v 3 | 3 v 4 |
|---|---|---|---|
| Game, open ground | 0% | 0 to 0.5% | 0.5 to 1.5% |
| Game, one at a time, new breath for the winner | 10 to 13% | 18 to 20% | 20 to 25% |
| This model with 45 points | 3% | 10% | 14% |

It hardly matters for raids: with 18 points (doorway) or 200 (open ground) one guard still brings a pair without an alarm from 82 to 83% down to 22 to 25%, and a team of four from 80% to 30 to 36%. A guard mainly wins time: noticing, throwing stones, slowing the ram. The best split of each team was not computed again.

Run: `node equilibrium.mjs 4 bell`, `node sim.mjs 6`, `node abuse.mjs`, `node walls.mjs`, `node check.mjs`, `node --test test.mjs`.
