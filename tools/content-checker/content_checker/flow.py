"""Production maths: how often must each process run to make a set of items?"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

from .model import POWER, VILLAGE


def rates(p):
    """Net change of every item for one run, including power."""
    net = {}
    for i, n in p.outputs.items():
        net[i] = net.get(i, 0) + n
    for i, n in p.inputs.items():
        net[i] = net.get(i, 0) - n
    if p.power_kw:
        net[POWER] = net.get(POWER, 0) - p.power_kw * p.seconds
    return net


MANUAL_PENALTY = 100  # players avoid work by hand once a machine can do it


class Network:
    """The processes a team can use at one moment, ready to be solved for many demands."""

    def __init__(self, content, process_ids):
        self.pids = sorted(process_ids)
        nets = [rates(content.processes[p]) for p in self.pids]
        self.items = sorted({i for n in nets for i in n})
        row = {i: k for k, i in enumerate(self.items)}
        cells = [(row[i], col, x) for col, n in enumerate(nets) for i, x in n.items()]
        r, c, v = zip(*cells) if cells else ((), (), ())
        self.a = csr_matrix((v, (r, c)), shape=(len(self.items), len(self.pids)))
        self.free = np.array([i == POWER or content.items[i].disposable or content.items[i].sellable for i in self.items], dtype=bool)
        self.cost = np.array([
            content.processes[p].seconds * (1 if content.processes[p].machine or p.startswith(VILLAGE) else MANUAL_PENALTY)
            for p in self.pids], dtype=float)

    def _demand(self, demand):
        if any(n > 0 and i not in self.items for i, n in demand.items()):
            return None, 1.0
        scale = max([1.0, *demand.values()])
        return np.array([demand.get(i, 0) / scale for i in self.items]), scale

    def solve(self, demand, strict=True):
        """Runs per process that make `demand` with the fewest machine-seconds, or None.

        strict: nothing may be left over except disposable items and power, because
        left-overs fill the storage and stop the line. Not strict: left-overs are allowed.
        """
        b, scale = self._demand(demand)
        if b is None:
            return None
        if not self.pids:
            return {}
        free = self.free if strict else np.ones_like(self.free)
        kw = {}
        if free.any():
            kw.update(A_ub=-self.a[free], b_ub=-b[free])
        if (~free).any():
            kw.update(A_eq=self.a[~free], b_eq=b[~free])
        x = _run(self.cost, **kw)
        return None if x is None else {p: n * scale for p, n in zip(self.pids, x) if n * scale > 1e-9}

    def leftovers(self, demand):
        """The items that stay over even when the team wastes as little as possible."""
        b, scale = self._demand(demand)
        if b is None:
            return None
        # Minimise the total surplus of items that can't be thrown away.
        waste = np.where(self.free, 0.0, 1.0)
        x = _run(np.asarray(self.a.T @ waste).ravel(), A_ub=-self.a, b_ub=-b)
        if x is None:
            return None
        over = (self.a @ x - b) * waste
        return {i: n * scale for i, n in zip(self.items, over) if n > 1e-7}


def _run(cost, **kw):
    res = linprog(cost, bounds=(0, None), method="highs", **kw)
    if res.status == 2:
        return None
    if res.status != 0:
        raise RuntimeError(f"solver failed: {res.message}")
    return res.x


def makes_from_nothing(content, process_ids):
    """Processes that together create items without any raw resource, or None."""
    pids = sorted(p for p in process_ids if content.processes[p].inputs)
    if not pids:
        return None
    nets = [{i: n for i, n in rates(content.processes[p]).items() if i != POWER} for p in pids]
    items = sorted({i for n in nets for i in n})
    a = np.array([[n.get(i, 0) for n in nets] for i in items], dtype=float)
    # Find runs with no net loss of any item and a total gain of at least 1.
    x = _run(np.ones(len(pids)), A_ub=np.vstack([-a, -a.sum(axis=0)]), b_ub=np.append(np.zeros(len(items)), -1.0))
    return None if x is None else [p for p, n in zip(pids, x) if n > 1e-9]
