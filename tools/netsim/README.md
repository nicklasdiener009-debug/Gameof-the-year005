# Bad connection on purpose

A UDP relay between bots or players and a server. Neither side needs a change: connect to the relay instead of the server.

    python3 netsim.py --listen 127.0.0.1:7000 --server 127.0.0.1:7777 --profile mobile --seed 1
    python3 -m pytest .          24 tests, about 12 seconds

Profiles are in `profiles.json`: perfect, good, home, mobile, awful. They set delay, jitter, loss in bursts, repeats, line speed, full breaks, and a new address after a break. The numbers are starting values, not measurements of real networks.

The fate of a packet depends only on seed, connection number, direction and packet number, so the same traffic meets the same trouble again. Real programs don't send exactly the same packets twice, so a failure found through the relay should be replayed from the server's action log. With `--homes 1` the server sees every connection from an address of its own (127.1.x.y), because a server may allow only a few from one. Not on a Mac. Connections are numbered in the order in which they arrive: start bots one after another if each must keep its number.

It carries 40 players at 60 packets a second each way. UDP only.
