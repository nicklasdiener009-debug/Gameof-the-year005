# Steered blades, version 1: the small first version

2026-12-21. For the playable sword-fight test. Replaces the three fixed swing directions in `../duel/`. All numbers are first guesses from arithmetic, not yet simulated; the simulation in this folder will correct them. The method for hiding delay comes from the fixed-swing simulation and still has to be proven for free blades.

## In one sentence
The mouse says where the blade should go; weight and strength decide how fast it gets there; the server decides what it touched.

## What the player controls (first person)
| Input | Effect |
|---|---|
| Mouse | Moves the **target direction** of the blade, on a ball around the shoulders: yaw -110 to 110 degrees, pitch -70 to 85. The view follows softly, about a third of the blade's movement |
| Left button held | Full strength: fast, costs stamina, can wound. Released: 55% strength, for guarding and small moves |
| Right button held | Brace: 40% speed, but the blade is much harder to push aside |
| Wheel or side button | Arm in or out: pulled back, normal, thrust. A quick push out is a stab |
| W A S D, space | Steps and one short dodge. Turning the body is limited to 240 degrees a second, so nobody spins |

Leave for later: half-swording, grabs, kicks, swappable parts, two weapons, treatment. A feint needs no rule: you simply steer away.

## How the blade moves (server, 60 steps a second, whole numbers)
State: yaw, pitch, reach, their speeds, stamina. Units: angle in 1/100 degree, length in mm, time in steps.
1. Take the difference between target and blade. Accelerate towards it, never above the weapon's limits, and brake in time to stop there.
2. Strength factor = button x stamina (100% down to 60% when empty) x arm health.
3. Move in 4 part-steps, so a fast blade can't jump through a thin one.
4. **Blade meets blade** (closest distance of two line pieces under 40 mm): both lose speed along the push. The share each keeps depends on weight times speed, on bracing, and on where they touch: near the hand is strong, near the tip is weak. The loser's blade is pushed aside.
5. **Blade meets body** (7 capsules: head, chest, stomach, arms, legs): decided by speed at the touching point.

| | Sword | Axe | Fists |
|---|---|---|---|
| Reach from hand | 950 mm | 800 mm | 0 mm |
| Weight | 1.4 kg | 2.2 kg | |
| Acceleration, degrees/s2 | 1500 | 950 | 2600 |
| Top speed, degrees/s | 620 | 560 | 800 |
| 120 degree swing takes about | 0.40 s | 0.50 s | 0.30 s |
| Slowest speed that wounds | 3 m/s | 3 m/s | 2 m/s |
| Full damage at | 11 m/s | 11 m/s | 7 m/s |
| Full damage | 34 | 44 | 10 |

Health per part: head 35, chest 85, stomach 70, arm 60, leg 65. Head or chest at zero means dead. For version 1 show only this: a hurt arm swings weaker (down to 50%), a hurt leg walks slower (down to 50%).

Stamina 100: a full swing costs about 14, a caught blow 6 to 12, back 18 a second after 0.6 s without effort.

## Network
- The client sends per step: `target yaw, target pitch, reach, buttons, move, body turn`. Each packet repeats the last 6 steps. It never sends "I hit".
- Your own blade is shown at once, by running the same rule on the client. The enemy's blade is shown from server data, two updates behind.
- **When a blade reaches a body, the server waits** for the defender's measured delay (starting cap 200 ms) before the wound counts. In that time it checks the attacker's path against the defender's blade **at the step the defender was seeing**. A block that was there on the defender's screen counts.
- The attacker's client covers the wait at the moment of contact: the blade bites and slows, sound and shake start at once, and blood and the reaction of the body come with the server's answer.
- Bodies reacting, falling and swaying are only shown, never sent and never decide anything.

## What the test should let us see
A slider for delay (0, 50, 100, 150, 200 ms round trip) and for lost packets (0, 2, 5%). Show on screen: speed at contact, body part, and whether the wait changed the result. Every number above in one data file.
