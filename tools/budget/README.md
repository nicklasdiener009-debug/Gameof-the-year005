# Budget check

    python3 budget.py --limits limits.json --new "<program>" --old "<the same program from main>"
    python3 -m pytest .        about 15 seconds

Runs two versions of a program in turns on the same machine and fails when the new one is over a fixed limit, or more than the allowed part slower or larger than main. What a program must print and what `limits.json` holds is explained at the top of `budget.py`. The limits belong in the table of `docs/plan/QUALITY.md`.

Other work on the machine can only make a run slower, so the best run of each side counts, and anything suspicious is measured again before it fails. The tests show that a slowdown of a fifth is caught every time, that ten comparisons without a change raise no alarm, and that both still hold for larger slowdowns while twice as many busy programs run as there are cores.

Not connected yet: it waits for the real simulation (task F13).
