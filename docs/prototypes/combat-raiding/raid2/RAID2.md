# Raid hours: rules and what the simulation says

2026-12-21, version 2. Replaces `../raid/`. Numbers are in `raid2.data.json` and are starting values. Results come from simulated players, not people. The fight curve is a placeholder until the steered-blade fights are measured.

## Rules
1. **Sign up** for the next full hour until 5 minutes before. At least half of the active members must be online and agree (two in a team of 2 to 4, one if alone). After that it binds: logging off does not close the base. Raiding starts in stage 3, after 30 hours of play.
2. **Matching:** same stage, team size at most 1 apart, similar skill, another world. You raid one team, a different team raids you. The same pair meets at most once in 7 days.
3. **The hour:** the portal stays open and everyone comes and goes. Raiders arrive at the visitor gate and break a wall, or empty the open mines outside it, which is quick but pays little. They leave through a **raid camp 400 m from the site**.
4. **Loot:** one key part per team per day, only tier 3 and up. The machine drops one tier and keeps running. Each raider can also carry one sack of goods, limited by value.
5. **Death** abroad sends you home. You can defend but not rejoin that raid. A defender who dies is out for 10 minutes. Whoever is still abroad at the end loses what they carry.
6. **A guard on a standing wall** who is outnumbered stays up and drops stones, which cuts the raiders' speed to 30%. This is what makes one guard worth leaving behind.
7. **Reward for leaving:** up to 10% more machine speed (tier 4 and up) for 3 played days, in proportion to how many of the team went out. Days without play don't count.
8. **Disconnecting** drops a carried part at once; the body stays 5 minutes. No portal within 20 seconds of a hit.

## 1. Who goes, who stays (equal teams, best mix)

| Team of 4 | On average away | All four away | Raids on the wall that win |
|---|---|---|---|
| No alarm | 3.1 | 35% | 29% |
| Tripwire and geese | 3.0 | 22% | 14% |
| Great bell | 3.0 | 31% | 16% |
| Mirror tower too | 3.3 | 47% | 15% |
| Best three tools | 3.4 | 62% | 19% |

- Teams of 3 and 4 have a real choice: the next best split costs about 0.03 hours or less. **Two players nearly always both go (83 to 95%), and a solo player always goes.** With no alarm, wall raids on them succeed 74% and 83% of the time.
- **Without a reward for leaving, 99% of teams stay home** and nobody raids. Rule 7 matters more than any alarm.
- If the exit is the far visitor gate instead of a camp, wall raids win 9 to 13%.
- **Time:** four raiders break a fed wall in 10 minutes (three 11:46, two 14:17, one 20), a neglected one in 2 to 4. The way back takes 5:27 to 9:37, on average 7:37. So a called-back raider arrives in time only if the alarm comes when the wall is first hit.

**Tools and counters** (4 raiders against 1 guard and 3 who return; raiders win 38% with no tools)

| Tool | Not countered | Countered by |
|---|---|---|
| Tripwire and geese | 15% | wire cutters, soft boots: 25% |
| Great bell | 9% | felt for the clapper: 25% |
| Mirror tower | 15% | smoke pot: 27% |
| Clockwork guard | 32% | winding key: 36% |
| Portcullis, false key part | 35%, 37% | iron wedge, touchstone: 37%, 39% |
| Dogs, homing stone | add nothing measurable to a bell | marrow bone; any hit breaks the stone |
| All nine | 5% | 12% |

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
| Teams that camp (sign up in under 1 week in 4) | 18% | 10% | 25% |
| Speed of peaceful teams against never raiding, median | 99.5% | 92.7% | 100% |
| Speed of solo teams, median / slowest 5% | 90% / 68% | 86% / 66% | 93% / 67% |
| Hopelessly behind (under 60%) | 0.5% | 0.3% | 0.2% |
| Key parts lost per team a week, median / busiest 5% | 0.14 / 0.86 | 0.15 / 0.86 | 0.09 / 0.77 |

**Take the bonus.** The slowdown moves only 8 points more teams to raid, and costs peaceful teams 7% of their speed. Theft itself is small: the worst 5% lose 6% of their progress, solo teams 8.5%. The rest of the slow 5% is simply the time they spend raiding. A lost raid hour costs about a quarter of an hour of progress. Weak teams are not hit harder, because they meet weak teams.

## 4. How many teams are needed (one region)

| Active teams | Matched, all day | 2 to 8 at night | 18 to 23 |
|---|---|---|---|
| 50 | 21% | 2% | 27% |
| 200 | 46% | 12% | 56% |
| 800 | 73% | 27% | 82% |
| 1,600 | 83% | 48% | 89% |

About **800 active teams** give good evenings; nights stay thin even at 1,600. Below that, open raids only every 2nd or 3rd hour (200 teams: 46% becomes 55 or 60%) and show how many teams are waiting. Don't mix stages: more matches, but only 4 in 10 are fair.

## 5. Tricks

| Trick | Result |
|---|---|
| Open, then log off | Blocked: 0.9 to 1.7 hours worse than playing normally |
| Everyone waits outside for the bonus | Blocked: 0.7 to 1.5 hours worse |
| Two friends raid each other | With the 7-day rule they meet in 17% of sign-ups, without it in 75 to 93%. Stolen parts are bound for 7 days |
| Sign up at empty hours for a free bonus | Up to 80% free if every empty hour counts, about 20% if only the first in a row does. **Partly blocked** |
| Hide your strength (20 points) | Twice the parts won. Use the best rating of the last 30 days. **Partly blocked** |
| Move parts away before a raid | Blocked from sign-up to the end |
| Change teams around a raid | Blocked |
| Drop out while carrying, flee through the portal | Blocked by rule 8 |
| Second team | New teams need 30 hours; bound parts slow the trade. **Partly blocked** |
| Camp at the exit | Two camps and 8 safe seconds at the gate. **Not simulated** |

## Problems
1. **A key part is nearly worthless today.** A Pumped Heart is worth 657, and a team makes about 145,000 an hour in stage 3, so it is 16 seconds of work. My results need it to cost about one hour of progress. If it stays cheap, double the sack to half an hour of goods per raider; the choices then come out about the same.
2. **Sacks need a value limit.** One stack of 50 Scribe's Libraries is worth nearly two hours.
3. **Locked and Open Hub hardly matter** (4.8 against 5.4% lost), because pulling takes 90 seconds after a 10-minute wall.
4. **14 of 24 checks against targets pass** (`node check.mjs`). Missed: solo and duo teams have no real choice; wall raids by teams of 4 win too rarely with alarms; keen raiders fall further behind than 20%; upkeep in stage 5 is a hair over 8%.

## What this can't tell
How much people enjoy raids, how many machines a team really has, the daily activity curve, and the balance of wall time against way back, which is sharp: at 2,100 health instead of 2,400, all-in was best for an unalarmed team in an earlier run. Real walls will differ, so playtest that first. In a fight each pair duels side by side, an extra person counts as 45 skill points, and wounds carry over.

Run: `node equilibrium.mjs 4 bell`, `node sim.mjs 6`, `node abuse.mjs`, `node walls.mjs`, `node check.mjs`, `node --test test.mjs`.
