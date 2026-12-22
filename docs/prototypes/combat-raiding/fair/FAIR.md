# Fair fights: the rules, the numbers and what the model says

2026-12-22. Replaces the free damage of the steered blades and the three-direction duels. The blade is still steered by hand, but only a committed strike wounds. Every number is in `fair.data.json` and is a starting value. Results come from computer fighters in a model without distance or body shapes. No person has judged whether the blows are readable.

## Rules
1. **Wind-up, then commitment.** Holding winds the weapon up on the side where the blade is. It can still be cancelled or moved to another side, for stamina. Letting go commits: side and height are fixed, and contact follows 500 ms later with a sword.
2. **A guard you can trust.** A guard covers 38 degrees to each side (36 against a thrust). Right side, up in time, stamina left: it always holds. A test tries it for every weapon, side and delay.
3. **Parry.** Whoever already holds a guard can beat against the coming blade. In the last 100 to 110 ms before contact that is a parry: the attacker stands open for 500 ms, and the answer comes quickly. Too early, and the own guard is out of place for 250 ms. Too late, and it was a normal block. Raising the guard at the last moment is no parry any more: the independent review showed that simply raising it early won 67% against fighters who tried to time it.
4. **No lucky kills.** Damage is fixed per weapon and body part, times 1.4 on an open fighter. There are no dice and no speed lottery. The hardest possible blow takes under 60 of 100 life.
5. **Stamina.** Strikes and held blocks cost it. None comes back while a guard is up. Whoever runs out stands open for 900 ms.
6. **Both strike.** Contacts within 100 ms clash and hurt nobody. Otherwise a hit stops a wind-up, but **never a strike that is already committed**.
7. **Wounds** wear a part down slowly, to 75% at worst: arms make strikes dearer and weaker, legs lengthen recovery, the chest slows breathing.

## Delay: three rules make it fair, also against a faked one
- The guard is judged a little after the blow lands, because a slower player sees it later. The server measures that delay itself.
- **Half of the extra time also goes to the faster one.** A guard counts for the own delay plus half the difference to the longer one, each delay capped at 300 ms.
- Everything that follows starts for **both** fighters at the same step: contact plus the longer of the two delays. If each side waits only for the other, one gets free time.

| Against 30 ms, same kind of fighter on both sides | Wins |
|---|---|
| Really has 80 / 100 / 150 ms | 45.0 / 46.8 / 49.3% |
| Really has 200 / 250 ms | 48.8 / 48.4% |
| Without these rules, 100 / 200 ms | 18.9 / 12.4% |
| **Fakes 100 / 200 ms extra** | **50.8 / 49.6%** |

2,000 fights per number, margin at most ±2.2 points.

**Correction, measured in the game's own fight code:** there a guard counts when it held at any moment of the extra time, not only at its end. That is the better rule, because nobody should be hit for lowering the guard right after a block. But it makes the extra time worth more, and half of the difference is then too much: an honest 100 or 200 ms wins only 39 and 34% there, and 40% in this model with that rule. The cure found there is another one: the extra time also has to count for stepping out of a blow, with a share of 90% (`docs/decisions/raids.md`). The table and the text below hold for the older rule.

**The delay must not change within the rhythm of a fight.** The review of this model found a cheat: claim a slow line only while the other one strikes, and drop the claim for the own strikes. That won 58 to 62% for weak fighters, 56% a little above them and 52% for all others. Whoever holds on to the highest delay for three seconds or more ends it (47 to 53% in 12 pairings of 2,000 fights). The game's fight code uses the least delay of at least half a minute instead, so a claim has to be kept up that long; this cheat was not yet tried against it.

**A faked delay wins nothing any more.** Before, it won 60%: whoever pretends to see late gets more time to react, and at 450 ms to contact a little time decides fights. Two changes together cure it. Longer strikes alone were not enough: weak fighters still won 62% by faking, and fists 75%. Strikes take 50 ms longer (fists 85), so extra time is worth little. And half of what a faker claims goes to the other one. Tried for five skills, three weapons and six ways to fight (`node cheat.mjs`, results in `cheat.txt`): faking wins 47 to 52% against the same kind of fighter. A fighter with a trick wins no more than 2 points extra by faking.

The price is small. Players with a really slow connection win 45 to 53% with sword and axe, 44 to 45% with fists or when both are very good.

What did not work: a lower cap on the wait (at 120 ms honest players with 130 ms won 32%, fakers still 60%), and giving **all** of the extra time to the other one too (fakers 50 to 52%, honest players only 40 to 43% at the old speed of strikes).

These are results of the model. The game's own fight code gets the same rules and is measured separately.

## Weapons and colours

| | Damage | Wind-up | To contact | Recovery | Costs | A block costs |
|---|---|---|---|---|---|---|
| Sword | 24 | 250 | 500 | 400 | 10 | 12 |
| Axe | 27 | 280 | 520 | 440 | 12 | 18 |
| Fists | 17 | 180 | 440 | 280 | 5 | 7 |

Fists guard only 70% of the zone. Thrusts are in the data file. **Each colour deals 4% more and takes 3% less than the one below**, counted from Worn.

## Targets, set before the first run (`targets.md`)

| Target | Result | |
|---|---|---|
| Equal fighters 48 to 52% | 50.9% | pass |
| Skill gap 0.3: 65 to 85%, 0.6: at least 88% | 81.0%, 92.6% | pass |
| Middle fight 15 to 50 s, 4 to 7 hits | 46.3 s, 5.3 | pass |
| First hit wins at most 65%; first to half life still wins 20% | 63%, 24% | pass |
| One colour up 55 to 58%, four at most 80% | 55.3 to 58.1%, 70.7% | pass, only just |
| Axe v sword 45 to 55%, fists v sword 15 to 35% | 50.5%, 24.9% | pass |
| Delay 45 to 55% at 100 and 200 ms | 46.8%, 48.8% | pass |
| Someone faking delay at most 55% | 50.8%, 49.6% | pass |
| Every one-trick fighter at most 45% | see below | **2 of 11 miss** |

One-trick fighters: only guards 0%, never guards 9.3%, taps the guard 2.6%, strikes back into every blow 2.5%, waits for parries 7.3%, runs to the clock 25.3%, guards early and never beats 23.8%, always feints 34.9%, only thrusts 43.0%. **Missed:** never feints 53.5%, always the same side 57.4%. Feints cost the computer fighters more than they bring.

## Open
- Two fighters who both only guard never finish: both runs reached the 3 minute limit. Raids end by the clock, a practice duel needs a rule.
- Always the same side makes long fights (65 s in the middle).
- Feints need a better reason to exist.
- Several fighters, distance, armour, healing and swappable weapon parts are not in this model. The older `../blade/` run covers them for freely steered blades and has to be repeated on the game's own fight code.

Run: `./run.sh 2000` (about 2 minutes), `node cheat.mjs 0 2000` (parts 0 to 3), `node --test test.mjs`.
