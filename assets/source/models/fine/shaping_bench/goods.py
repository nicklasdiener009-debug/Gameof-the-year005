"""The goods on the bench while it works, for the film: raw south of the tool, shaped north of it. A tool gives the shapes."""
from shaping_bench import laws as l
from parts.shared import *


def line(raw, shaped, single=False, **rule):
    """raw(), shaped() draw a whole good from z 0 to l.LONG along the bench, x across, y up from the bench. single: they draw
    one of its parts, from z -STEP / 2 to STEP / 2. rule: how the tool works, see `good` in moves.py."""
    over = turned(0, 0, pi)             # of the nodes only those of whole shaped goods have their y upwards
    for kind, build in (("raw", raw), ("shaped", shaped)):
        for k in range(-4, 1) if kind == "raw" else range(5):
            name = f"{kind}_{abs(k) + 1}"
            if single and not k:
                for p in range(l.PARTS):
                    with moving(f"{name}_part_{p + 1}", (0, 0, 1.0), runs="good", kind=kind, number=k, part=p, **rule), placed(turn=over):
                        build()
                continue
            with moving(name, (0, 0, 1.0), runs="good", kind=kind, number=k, **rule), placed(turn=over if kind == "raw" else None):
                for p in range(l.PARTS if single else 1):
                    with placed((0, 0, l.STEP * (p + .5) if single else 0)):
                        build()
