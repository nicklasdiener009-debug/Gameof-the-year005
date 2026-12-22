# Fights and raids: the experiments behind the numbers

Throwaway models. The numbers go into the game, the code does not. The newest of each kind counts.

| Folder | What | State |
|---|---|---|
| `fair/` | **Fights:** visible wind-up, commitment, a guard that always holds, no lucky kills | current |
| `raid2/` | **Raids:** signing up for any full hour, portals, walls with upkeep, one key part | current; its fight curve is still a placeholder |
| `blade/` | Freely steered blades with body shapes, wounds, healing, weapon parts, several fighters | replaced by `fair/`; unfinished, kept for its numbers on treatment and weapon parts, which must be measured again on the game's own fight code |
| `raid/` | Declared raids with a core that stops a factory | replaced by `raid2/` |

`blade/` in short: with an equal enemy at 30 ms, the slower player fell to 43% at 150 ms, 39% at 200 ms and 35% at 250 ms (1,000 fights each, margin about 3 points). Showing the enemy 50 ms ahead gave 48% at 200 ms in an earlier version. Treatment is tested for doing what the data says, not for being fun.
