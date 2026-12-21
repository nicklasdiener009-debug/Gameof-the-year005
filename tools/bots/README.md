# Bots, and a small server to try them on

    python3 -m pytest .                          fast tests, about half a minute
    python3 -m pytest . --slow                   also plays the whole first stage and runs 25 crashing players, a minute more
    python3 leavers.py ../../content/data        every command at every moment on four connections
    python3 udp.py ../../content/data            the stand-in server on a real UDP port

Needs only Python, and pytest for the tests.

| File | What it is |
|---|---|
| `standin.py` | A small stand-in for the game server. It takes the commands of `docs/plan/INTERFACES.md`. It will be thrown away once the real server can take its place. |
| `client.py` | What a bot sees and does: `view`, `send`, `answers`, `events`. For the real server, write one more class with these four parts on top of the client core. |
| `brain.py` | A bot that plays stage 1 from the content data: first by hand, then with lines of machines, belts and shafts. |
| `net.py` | Client and server ends of a connection over packets that may get lost. |
| `leavers.py` | Workers that crash at a planned moment, forget everything and come back, in a simulated network made of `tools/netsim`. |
| `record.py` | Records a game as its list of commands, and plays it again to the same end. |
| `film.py` | Turns a recorded game into a short film from above. Needs Pillow and ffmpeg; not covered by the tests. |
| `udp.py` | The same over real sockets. |

## What it showed (2026-12-21, on the content of that day)

- One bot finishes stage 1 in 11.2 hours of game time: 5.4 hours of building, and the rest waiting for two single lines. It never stops to think, so this is a lower limit for one player who builds each line once. No item was copied or lost.
- 80 planned crashes on each of four connections, one for almost every command, the first and second time, at five moments: nothing copied, lost or done twice, and every bot was back within 1.3 seconds.
- 25 players in one world, each crashing six times, on three connections: the same result.
- Taking away any one of three rules is noticed: the welcome tells the last command number, a repeated command is not carried out again, and packets of a connection that was given up are ignored.

## Limits

- The stand-in has no walls, storeys, turned machines, splitters, lifts, pipes, carts or removal, and no second product on a chest. Everything the drafts leave open is a guess in `ASSUMED` at the top of `standin.py`.
- The client gets the whole small world several times a second. The real game sends a mirror.
- One bot plays stage 1 alone. Several bots in one team don't share work yet.
- The test map has a place for every basic ore each 70 m, which is kinder than the real world.
