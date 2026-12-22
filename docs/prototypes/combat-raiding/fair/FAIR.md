# Fair fights: the rules, the numbers and what the model says

2026-12-22. Replaces the free damage of the steered blades and the three-direction duels. The blade is still steered by hand, but only a committed strike wounds. Every number is in `fair.data.json` and is a starting value. Results come from computer fighters in a model without distance or body shapes. No person has judged whether the blows are readable.

## Rules
1. **Wind-up, then commitment.** Holding winds the weapon up on the side where the blade is. It can still be cancelled or moved to another side, for stamina. Letting go commits: side and height are fixed, and contact follows 450 ms later with a sword.
2. **A guard you can trust.** A guard covers 42 degrees to each side (40 against a thrust). Right side, up in time, stamina left: it always holds. A test tries it for every weapon, side and delay.
3. **Parry.** Whoever already holds a guard can beat against the coming blade. In the last 100 to 110 ms before contact that is a parry: the attacker stands open for 500 ms, and the answer comes quickly. Too early, and the own guard is out of place for 250 ms. Too late, and it was a normal block. Raising the guard at the last moment is no parry any more: the independent review showed that simply raising it early won 67% against fighters who tried to time it.
4. **No lucky kills.** Damage is fixed per weapon and body part, times 1.4 on an open fighter. There are no dice and no speed lottery. The hardest possible blow takes under 60 of 100 life.
5. **Stamina.** Strikes and held blocks cost it. None comes back while a guard is up. Whoever runs out stands open for 900 ms.
6. **Both strike.** Contacts within 100 ms clash and hurt nobody. Otherwise a hit stops a wind-up, but **never a strike that is already committed**.
7. **Wounds** wear a part down slowly, to 75% at worst: arms make strikes dearer and weaker, legs lengthen recovery, the chest slows breathing.

## Delay: two rules make it fair
- The guard is judged at the moment the blow lands **on the defender's own screen**. The server measures that delay itself.
- Everything that follows starts for **both** fighters at the same step: contact plus the longer of the two delays, at most 300 ms. If each side waits only for the other, one gets free time.

| Slower player's round trip, against 30 ms | Wins |
|---|---|
| 80 / 100 / 150 ms | 51.3 / 50.9 / 49.0% |
| 200 / 250 ms | 51.9 / 50.8% |
| 100 / 200 ms without these rules | 23.0 / 18.4% |
| Fakes 100 / 200 ms extra all the time | **59.8 / 56.1%** |

2,000 fights per number, margin at most ±2.2 points.

**Faking a delay pays a little, and the rules can't fully prevent it:** whoever pretends to see late gets more time to guard. Shorter strikes make it far worse (at 400 ms to contact a faker won 86%). So the server takes the lowest delay it measured in the last minutes, which makes switching the fake on and off useless, and somebody whose delay is higher in fights than elsewhere is reported.

In the game's own fight code two more changes were needed. The faster player's release commits a little later (60% of the difference between the delays, about 80 ms at 200 against 30), because the slower one strikes without knowing that the other has already committed. And the longest wait is 400 ms there. Result with equal strong fighters: the faster one wins 54% of 228 fights at 200 ms and 50% of 222 at 250 ms (±6.6), before that 69% and 98%.

## Weapons and colours

| | Damage | Wind-up | To contact | Recovery | Costs | A block costs |
|---|---|---|---|---|---|---|
| Sword | 24 | 250 | 450 | 400 | 10 | 12 |
| Axe | 27 | 280 | 470 | 440 | 12 | 18 |
| Fists | 8 | 180 | 355 | 280 | 5 | 7 |

Fists guard only 70% of the zone. Thrusts are in the data file. **Each colour deals 4% more and takes 3% less than the one below**, counted from Worn.

## Targets, set before the first run (`targets.md`)

| Target | Result | |
|---|---|---|
| Equal fighters 48 to 52% | 51.9% | pass |
| Skill gap 0.3: 65 to 85%, 0.6: at least 88% | 84.6%, 95.9% | pass |
| Middle fight 15 to 50 s, 4 to 7 hits | 53.5 s, 5.3 | **time misses** |
| First hit wins at most 65%; first to half life still wins 20% | 65%, 24% | pass, only just |
| One colour up 55 to 58%, four at most 80% | 55.7 to 59.0%, 68.8% | **one step misses by 1** |
| Axe v sword 45 to 55%, fists v sword 15 to 35% | 53.1%, 19.4% | pass |
| Delay 45 to 55% at 100 and 200 ms | 50.9%, 51.9% | pass |
| Someone faking delay at most 55% | 59.8%, 56.1% | **misses** |
| Every one-trick fighter at most 45% | see below | **2 of 11 miss** |

One-trick fighters: only guards 0%, never guards 7.9%, taps the guard 2.4%, strikes back into every blow 1.4%, waits for parries 4.4%, runs to the clock 24.9%, guards early and never beats 25.9%, always feints 34.3%, only thrusts 44.2%. **Missed:** never feints 54.9%, always the same side 55.2%. Feints cost the computer fighters more than they bring.

## Open
- Two fighters who both only guard never finish: both runs reached the 3 minute limit. Raids end by the clock, a practice duel needs a rule.
- Always the same side makes long fights (72 s in the middle).
- Feints need a better reason to exist.
- Several fighters, distance, armour, healing and swappable weapon parts are not in this model. The older `../blade/` run covers them for freely steered blades and has to be repeated on the game's own fight code.

Run: `./run.sh 2000` (about 2 minutes), `node --test test.mjs`.
