"""Estimates the hours a simulated player needs per stage.

For each goal, in order, the player plans the new recipes, builds machines and then waits
for production. More machines mean more building and less waiting; the player picks the
mix that finishes the goal soonest. Machines stay for later goals and keep working while
the player plans and builds. The parts for new machines are made by the machines the player
already has, so a factory can only grow at a certain pace.

Two more things take time. Hauling: prices and the parts for new machines are carried by hand,
one round for every kind of goods and more when it doesn't fit on one, faster and in bigger loads
with a horse, and less often once carts drive by themselves. And goods that are used up and made
again all the time: meals, drinks and what walls eat.

A small team gets help: with every milestone and great delivery the villages can make some more
goods for it, one alone. The player picks what saves the most planning. Such goods need no line,
only a belt from the chest they are brought to, but they come no faster than the villages make them.
"""
import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path

from .checks import reach, timeline
from .flow import Network
from .model import POWER, VILLAGE, Finding

WAITS = [0.05 * 1.25 ** k for k in range(45)]  # hours of production to try, up to about 900
COARSE = 4


@dataclass
class Plan:
    design: float
    explore: float
    build: float                 # includes work by hand
    wait: float
    new: dict
    used: set
    raws: set
    haul: float = 0.0

    @property
    def hours(self):
        return self.design + self.explore + self.build + self.wait + self.haul


@dataclass
class GoalTime:
    goal: str
    stage: str
    design: float
    explore: float
    build: float
    wait: float
    overhead: float
    expedition: float            # only the part that did not fit into waiting for production
    new_machines: int
    machines_total: int
    haul: float = 0.0

    @property
    def hours(self):
        return self.design + self.explore + self.build + self.wait + self.haul + self.overhead + self.expedition


@dataclass
class Estimate:
    goals: list = field(default_factory=list)
    blocked: str | None = None

    def per_stage(self):
        out = {}
        for g in self.goals:
            out[g.stage] = out.get(g.stage, 0) + g.hours
        return out


# Carrying and upkeep are the same for every kind of player. These values count neither.
CHORES = {"walk_m_per_s": 5.0, "bag_places": 40, "haul_metres": 0, "cart_trips_left": 1.0, "wall_pieces": 0, "played_hours_per_day": 1}


def load_assumptions(path=None):
    a = json.loads(Path(path or Path(__file__).with_name("assumptions.json")).read_text(encoding="utf-8"))
    for profile in a["profiles"].values():
        profile.update({k: a[k] for k in CHORES})
    return a


def _plan(c, runs, owned, wait, lead, a, team):
    """New machines per process, and build hours, for `wait` hours of production."""
    new, build = {}, 0.0
    for _ in range(10):  # building takes time in which old machines also work, so repeat until settled
        before, new = new, {}
        for p, x in runs.items():
            proc = c.processes[p]
            if proc.machine is None:
                continue
            left = x * proc.seconds / 3600 - owned.get(p, 0) * (lead + build + wait)
            n = math.ceil(left / wait - 1e-9) if left > 0 else 0
            if n:
                new[p] = n
        build = sum(n ** a["build_exponent"] for n in new.values()) * a["build_sec_per_machine"] / 3600 / team
        if new == before:
            break
    return new, build


def _make(net, demand):
    """Runs that make `demand`; with left-overs if it can't be done without."""
    runs = net.solve(demand)
    return net.solve(demand, strict=False) if runs is None else runs


def effort(c, process):
    """Planning effort of a new recipe: every belt or pipe to route counts, pipes twice.

    One input and one output, both solid, counts as 1. Work by hand has no line to plan.
    """
    p = c.processes[process]
    if process.startswith(VILLAGE):
        return 0.5
    if p.machine is None:
        return 0.0
    links = [i for d in (p.inputs, p.outputs) for i in d if i != POWER]
    return max(1.0, sum(1 if c.items[i].form == "solid" else 2 for i in links) / 2)


def _new_work(c, runs, known, found, a):
    """Minutes one player needs to plan and find what is new in `runs`."""
    raws = {c.processes[p].resource for p in runs} - {None} - found
    return (a["design_min_per_new_recipe"] * sum(effort(c, p) for p in sorted(runs) if (c.processes[p].resource or p) not in known)
            + a["explore_min_per_new_raw"] * len(raws))


def _slowest(c, runs, villages):
    """Hours until the villages have brought the last of what `runs` needs of them."""
    return max((x * c.processes[p].seconds for p, x in runs.items() if p.startswith(VILLAGE)), default=0) / 3600 / villages


def _ask_villages(c, usable, unlocked, goal, used_up, owned, known, found, a, free, villages):
    """Up to `free` goods the villages had better make from this goal on: each time the one that saves the most."""
    chosen, demand = set(), {i: goal.cost.get(i, 0) + used_up.get(i, 0) for i in goal.cost.keys() | used_up.keys()}
    runs = _make(Network(c, usable), demand)
    for p in runs:  # one machine of each new kind of work
        if c.processes[p].machine and p not in owned:
            for i, n in c.parts[c.processes[p].machine].build_cost.items():
                demand[i] = demand.get(i, 0) + n
    runs = _make(Network(c, usable), demand)

    def minutes(runs):  # what comes too late is as bad as what has to be planned
        work = _new_work(c, runs, known, found, a)
        return max(work, 60 * _slowest(c, runs, villages))

    work = minutes(runs)
    while len(chosen) < free:
        names = {VILLAGE + i for p in runs if (c.processes[p].resource or p) not in known for i in c.processes[p].outputs}
        tries = {}
        for name in sorted(n for n in names if n in c.processes and n not in usable | chosen and c.processes[n].needs <= unlocked | {n}):
            with_it = _make(Network(c, usable | chosen | {name}), demand)
            tries[name] = minutes(with_it), with_it
        best = min(tries, key=lambda n: tries[n][0], default=None)
        if best is None or tries[best][0] > work - 1:
            break
        chosen.add(best)
        work, runs = tries[best]
    return chosen


def _haul(c, loads, unlocked, a):
    """Hours one pair of hands needs to carry `loads` home: {item: amount} for each."""
    speed, places, drives = a["walk_m_per_s"], a["bag_places"], bool(c.carts & unlocked)
    for name, mps, slots in c.mounts:
        if name in unlocked:
            speed, places = max(speed, mps), places + slots
    trips = sum(math.ceil(n / (c.items[i].stack * places)) for load in loads for i, n in load.items() if c.items[i].stack)
    return trips * 2 * a["haul_metres"] / speed / 3600 * (a["cart_trips_left"] if drives else 1.0)


def _upkeep(c, goal, unlocked, made, a, team_size, hours):
    """What gets used up in the `hours` a goal is planned to take, and has to be made again."""
    used = {}
    for items in c.fare.values():
        if ready := [i for i in items if i in made]:
            used[ready[0]] = used.get(ready[0], 0) + team_size * hours / c.fare_hours
    if walls := [eats for name, eats in c.walls if name in unlocked]:
        for i, per_day in walls[-1].items():  # the newest kind of wall stands round the base
            if i in made:
                used[i] = used.get(i, 0) + a["wall_pieces"] * per_day * hours / a["played_hours_per_day"]
    return {i: math.ceil(n) for i, n in used.items()}


def _finish(c, net, goal_runs, wait, owned, known, found, a, team, price, unlocked, villages):
    """How the team reaches a goal with `wait` hours of production."""
    material_runs = {}
    for _ in range(4):  # the parts for new machines need machines of their own
        runs = goal_runs.keys() | material_runs.keys()
        raws = {c.processes[p].resource for p in runs} - {None} - found
        design = (a["design_min_per_goal"] + a["design_min_per_new_recipe"] * sum(effort(c, p) for p in sorted(runs) if (c.processes[p].resource or p) not in known)) / 60 / team
        explore = a["explore_min_per_new_raw"] * len(raws) / 60 / team
        hand = sum(x * c.processes[p].seconds for r in (goal_runs, material_runs) for p, x in r.items()
                   if c.processes[p].machine is None and not p.startswith(VILLAGE)) / 3600 / team
        new, build = _plan(c, goal_runs, owned, wait, design + explore + hand, a, team)
        for p in material_runs:
            if c.processes[p].machine and p not in owned and p not in new:
                new[p] = 1
                build += a["build_sec_per_machine"] / 3600 / team
        parts = {}
        for p, n in new.items():
            for i, k in c.parts[c.processes[p].machine].build_cost.items():
                parts[i] = parts.get(i, 0) + n * k
        before, material_runs = material_runs.keys(), _make(net, parts)
        if material_runs.keys() == before:
            break
    # Machines make the parts for more machines, so the factory grows like interest: it takes
    # (machine-hours of parts per new machine) x ln(size after / size before).
    size, added = sum(owned.values()) + team, sum(new.values())
    work = sum(x * c.processes[p].seconds for p, x in material_runs.items() if c.processes[p].machine) / 3600
    growth = work / added * math.log((size + added) / size) if added else 0.0
    haul = _haul(c, (price, parts), unlocked, a) / team
    both = {p: goal_runs.get(p, 0) + material_runs.get(p, 0) for p in goal_runs.keys() | material_runs.keys()}
    wait = max(wait, _slowest(c, both, villages) - design - explore - hand - build)
    return Plan(design, explore, build + hand, wait + max(0.0, growth - build), new, runs, raws, haul)


def _best_plan(c, usable, goal, used_up, unlocked, owned, known, found, a, team, villages):
    net = Network(c, usable)
    goal_runs = _make(net, {i: goal.cost.get(i, 0) + used_up.get(i, 0) for i in goal.cost.keys() | used_up.keys()})
    plans = {}

    def hours(k):
        if k not in plans:
            plans[k] = _finish(c, net, goal_runs, WAITS[k], owned, known, found, a, team, goal.cost, unlocked, villages)
        return plans[k].hours

    # Coarse steps first, then the neighbours of the best one.
    best = min(range(0, len(WAITS), COARSE), key=hours)
    return plans[min(range(max(0, best - COARSE + 1), min(len(WAITS), best + COARSE)), key=hours)]


def estimate(c, a, team_size, team_exponent, expeditions=None):
    """`expeditions`: None, or how much of its playing time the team spends there (see assumptions)."""
    a = {**CHORES, **a}
    if any(c.village.get(team_size, ())):
        c = replace(c, processes=c.processes | c.brought)
    team = team_size ** team_exponent
    est, owned, known, found = Estimate(), {}, set(), set()
    stage_number = {s.id: n for n, s in enumerate(c.stages)}
    trip_hours, books = 0.0, list(c.finds)
    share, start = c.village.get(team_size, (0, 0))
    lucky, helped = set(), set()
    goals_in = {}
    for g in c.goals:
        goals_in[g.stage] = goals_in.get(g.stage, 0) + 1
    planned = {s.id: s.planned_hours for s in c.stages}
    for g, unlocked in timeline(c):
        if expeditions:
            wins = trip_hours * 60 / expeditions["minutes"] * expeditions["success"] * expeditions["finds_per_success"]
            while books and books[0][0] <= stage_number[g.stage] and len(c.finds) - len(books) < int(wins):
                lucky |= books.pop(0)[1]
        if g.delivery:
            g = replace(g, cost={i: math.ceil(n * c.team_share.get(team_size, 1.0)) for i, n in g.cost.items()})
        made, usable = reach(c, unlocked | helped)
        if any(i not in made for i in g.cost):
            est.blocked = g.id
            return est
        used_up = _upkeep(c, g, unlocked, made, a, team_size, planned[g.stage] / goals_in[g.stage])
        villages = c.village_machines[stage_number[g.stage]] if c.village_machines else 1
        free = int(start + share * len(est.goals) + 1e-9) - len(helped)
        if free:
            asked = _ask_villages(c, usable, unlocked, g, used_up, owned, known, found, a, free, villages)
            helped |= asked
            made, usable = reach(c, unlocked | helped)
        plan = _best_plan(c, usable, g, used_up, unlocked, owned, known, found, a, team, villages)
        if lucky:  # a found recipe is only used when it saves more time than learning it costs
            _, more = reach(c, unlocked | helped | lucky, optional=True)
            plan = min(plan, _best_plan(c, more, g, used_up, unlocked | lucky, owned, known, found, a, team, villages), key=lambda x: x.hours)
        for p, n in plan.new.items():
            owned[p] = owned.get(p, 0) + n
        known |= {c.processes[p].resource or p for p in plan.used}   # a better mine on an ore you know needs no new plan
        found |= plan.raws
        away = 0.0
        if expeditions:
            away = expeditions["share"] / (1 - expeditions["share"]) * (plan.hours - plan.wait) * a["overhead"]
            trip_hours += away
        est.goals.append(GoalTime(g.id, g.stage, plan.design, plan.explore, plan.build, plan.wait,
                                  (a["overhead"] - 1) * plan.hours, max(0.0, away - plan.wait), sum(plan.new.values()), sum(owned.values()), plan.haul))
    return est


def check_hours(c, est, tolerance, min_total):
    """Compares the stages with their planned hours."""
    out = []
    if est.blocked:
        return [Finding("error", "HOURS_BLOCKED", est.blocked, "the simulated player can't finish this goal")]
    per = est.per_stage()
    for s in c.stages:
        got = per.get(s.id, 0)
        if abs(got - s.planned_hours) > tolerance * s.planned_hours:
            word = "longer" if got > s.planned_hours else "shorter"
            out.append(Finding("error", "HOURS_OFF", s.id,
                               f"takes about {got:.1f} h, {word} than the planned {s.planned_hours:g} h"))
    total = sum(per.values())
    if min_total and total < min_total:
        out.append(Finding("error", "TOO_SHORT", "whole game", f"takes about {total:.0f} h, less than {min_total:g} h"))
    return out


def check_solo(c, est, longest):
    """One player alone: no stage may take more than `longest` times what is planned for a whole team."""
    if est.blocked:
        return [Finding("error", "HOURS_BLOCKED", est.blocked, "a player alone can't finish this goal")]
    per = est.per_stage()
    return [Finding("error", "SOLO_TOO_LONG", s.id, f"takes one player alone about {per[s.id]:.0f} h, more than {longest:g} times the planned {s.planned_hours:g} h")
            for s in c.stages if per.get(s.id, 0) > longest * s.planned_hours]


def check_team_sizes(smaller, est):
    """The help for small teams never makes a player less in the team the quicker way through the game."""
    totals = {**{n: sum(e.per_stage().values()) for n, e in smaller.items()}, max(smaller, default=0) + 1: sum(est.per_stage().values())}
    return [Finding("error", "SMALLER_IS_QUICKER", f"team of {n}", f"needs about {totals[n]:.0f} h, one more player {totals[n + 1]:.0f} h")
            for n in smaller if totals[n] <= totals[n + 1]]


def check_pace(c, est, longest_unlock, delivery_share, landmarks):
    """No long stretch without something new, and the turning points of the game come at their time."""
    out, now, per, opened = [], 0.0, est.per_stage(), {}
    last = {g.stage: g.id for g in c.goals}
    for goal, g in zip(c.goals, est.goals):
        now += g.hours
        opened |= {name: now for name in goal.unlocks if name not in opened}
        if last[g.stage] == g.goal:
            if g.hours > delivery_share * per[g.stage]:
                out.append(Finding("error", "STEP_TOO_LONG", g.goal,
                                   f"takes about {g.hours:.1f} h, more than {delivery_share:.0%} of its stage"))
        elif g.hours > longest_unlock:
            out.append(Finding("error", "STEP_TOO_LONG", g.goal, f"takes about {g.hours:.1f} h, more than {longest_unlock:g} h"))
    for name, (early, late) in landmarks.items():
        if name not in opened:
            out.append(Finding("error", "LANDMARK", name, "never opens on the way through the game"))
        elif not early <= opened[name] <= late:
            out.append(Finding("error", "LANDMARK", name, f"opens after about {opened[name]:.0f} h, not between {early} and {late} h"))
    return out
