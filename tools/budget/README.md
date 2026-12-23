# Budget check

    python3 budget.py --limits limits.json --new "<program>" --old "<the same program from main>"
    python3 -m pytest .        about 15 seconds

Runs two versions of a program in turns on the same machine and fails when the new one is over a fixed limit, or more than the allowed part slower or larger than main. What a program must print and what `limits.json` holds is explained at the top of `budget.py`. The limits belong in the table of `docs/plan/QUALITY.md`.

Every new run is compared with the old run right beside it, because the whole machine may be slower for a while, and the middle of those ratios counts. More pairs are run until the answer is clear. The first version compared the best run of each side. On paper it raised false alarms when the speed of the machine changed for a while, because one side may never have met a fast moment; on one real machine it missed a slowdown of a fifth four times out of four, for a reason not found yet. A failing test now shows all its ratios. Programs should report their own processor time, not clock time. The tests show that a slowdown of a fifth is caught every time, that ten comparisons without a change raise no alarm, and that both still hold for larger slowdowns while twice as many busy programs run as there are cores.

The program to measure is `ff-endure --serve` in `tools/player`: a large factory on the real server with a client for each player, half of them on bad lines. It fails on its own when a player falls out, sees another factory or an item is lost. `limits.json` holds the limits of `docs/plan/QUALITY.md`:

    ff-endure --serve 30 --players 20 --modules 100 --bad-lines      10,000 machines, about 1 minute
    ff-endure --serve 30 --players 40 --modules 196 --bad-lines      39,200 machines, about 3 minutes
    python3 budget.py --limits limits.json --new "<that command>"

**Every change** runs the step `speed` of `tools/ci/check.py`: the first factory, new and main built and run in turns on one machine (`--serve 10 --rounds 3 --again 0`). The fixed limits count, and the middle tick, traffic and save size may be at most 10 % over main. The 99 % tick has only its fixed limit: it moves too much between two runs to compare. **Every night** runs the second factory, the whole test world, against the fixed limits.

Not measured by either: the client's share of a frame, joining, and traffic during a raid.
