# Fair fights: the rules, the numbers and what the model says

2026-12-22. Replaces the free damage of the steered blades and the three-direction duels. The blade is still steered by hand, but only a committed strike wounds. Every number is in `fair.data.json` and is a starting value. Results come from computer fighters in a model without distance or body shapes. No person has judged whether the blows are readable.

## Rules
1. **Wind-up, then commitment.** Holding winds the weapon up on the side where the blade is. It can still be cancelled or moved to another side, for stamina. Letting go commits: side and height are fixed, and contact follows 450 ms later with a sword.
2. **A guard you can trust.** A guard covers 50 degrees to each side (40 against a thrust). Right side, up in time, stamina left: it always holds. A test tries it for every weapon, side and delay.
3. **Parry.** A guard raised in the last 130 ms opens the attacker for 500 ms and gives a quick answer. The guard must have been down for 350 ms before, so tapping it earns nothing.
4. **No lucky kills.** Damage is fixed per weapon and body part, times 1.4 on an open fighter. There are no dice and no speed lottery. The hardest possible blow takes under 60 of 100 life.
5. **Stamina.** Strikes and held blocks cost it. None comes back while a guard is up. Whoever runs out stands open for 900 ms.
6. **Both strike.** Contacts within 100 ms clash and hurt nobody. Otherwise a hit stops a wind-up, but **never a strike that is already committed**.
7. **Wounds** wear a part down slowly, to 75% at worst: arms make strikes dearer and weaker, legs lengthen recovery, the chest slows breathing.

## Delay: two rules make it fair
- The guard is judged at the moment the blow lands **on the defender's own screen**. The server measures that delay itself.
- Everything that follows starts for **both** fighters at the same step: contact plus the longer of the two delays, at most 300 ms. If each side waits only for the other, one gets free time.

| Slower player's round trip, against 30 ms | Wins |
|---|---|
| 80 / 100 / 150 ms | 48.4 / 51.0 / 52.6% |
| 200 / 250 ms | 52.2 / 49.0% |
| 100 / 200 ms without these rules | 16.0 / 8.4% |
| Fakes 100 / 200 ms extra | 45.8 / 40.4% |

2,000 fights per number, 95% margin at most ±2.2 points. In smaller runs of 1,000: a hit that also stops committed strikes gave the slower player 32%; waiting only for the other's delay gave them 81% at 200 ms. The price is a short wait before the result shows, as long as the slower player's delay, for both.

## Weapons and colours

| | Damage | Wind-up | To contact | Recovery | Costs | A block costs |
|---|---|---|---|---|---|---|
| Sword | 20 | 250 | 450 | 400 | 10 | 11 |
| Axe | 23 | 280 | 545 | 520 | 12 | 18 |
| Fists | 10 | 180 | 400 | 280 | 5 | 7 |

Fists guard only 70% of the zone. Thrusts are in the data file. **Each colour deals 5% more and takes 4% less than the one below.**

## Targets, set before the first run (`targets.md`)

| Target | Result | |
|---|---|---|
| Equal fighters 48 to 52% | 49.8% | pass |
| Skill gap 0.3: 65 to 85%, 0.6: at least 88% | 84.8%, 96.8% | pass |
| Middle fight 15 to 50 s, 4 to 7 hits | 48.7 s, 6.3 | pass, only just |
| First hit wins at most 65%; first to half life still wins 20% | 61%, 24% | pass |
| One colour up 55 to 58%, four at most 80% | 55.8 to 56.6%, 74.5% | pass |
| Axe v sword 45 to 55%, fists v sword 15 to 35% | 52.1%, 25.4% | pass |
| Delay 45 to 55% at 100 and 200 ms, faker at most 55% | see above | pass |
| Every one-trick fighter at most 45% | see below | **3 of 10 miss** |

One-trick fighters: only guards 0%, never guards 2.4%, taps the guard 0.4%, strikes back into every blow 0.1%, waits for parries 11%, runs to the clock 33%, only thrusts 42%. **Missed:** always the same side 48%, always feints 49%, never feints 51%. None of these beats a normal fighter, but they aren't punished either.

## Open
- Two fighters who both only guard never finish: both runs reached the 3 minute limit. Raids end by the clock, a practice duel needs a rule.
- Always the same side makes long fights (80 s in the middle).
- Opening a parried attacker for 750 ms instead of 500 made waiting for parries the best tactic (77%). Keep it at 500.
- Several fighters, distance, armour, healing and swappable weapon parts are not in this model. The older `../blade/` run covers them for freely steered blades and has to be repeated on the game's own fight code.

Run: `./run.sh 2000` (about 2 minutes), `node --test test.mjs`.
