"""Estimates the hours a simulated player needs per stage.

For each goal, in order, the player plans the new recipes, builds machines and then waits
for production. More machines mean more building and less waiting; the player picks the
mix that finishes the goal soonest. Machines stay for later goals and keep working while
the player plans and builds. The parts for new machines are made by the machines the player
already has, so a factory can only grow at a certain pace.
"""
import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path

from .checks import reach, timeline
from .flow import Network
from .model import POWER, Finding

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

    @property
    def hours(self):
        return self.design + self.explore + self.build + self.wait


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

    @property
    def hours(self):
        return self.design + self.explore + self.build + self.wait + self.overhead + self.expedition


@dataclass
class Estimate:
    goals: list = field(default_factory=list)
    blocked: str | None = None

    def per_stage(self):
        out = {}
        for g in self.goals:
            out[g.stage] = out.get(g.stage, 0) + g.hours
        return out


def load_assumptions(path=None):
    return json.loads(Path(path or Path(__file__).with_name("assumptions.json")).read_text(encoding="utf-8"))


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
    if p.machine is None:
        return 0.0
    links = [i for d in (p.inputs, p.outputs) for i in d if i != POWER]
    return max(1.0, sum(1 if c.items[i].form == "solid" else 2 for i in links) / 2)


def _finish(c, net, goal_runs, wait, owned, known, found, a, team):
    """How the team reaches a goal with `wait` hours of production."""
    material_runs = {}
    for _ in range(4):  # the parts for new machines need machines of their own
        runs = goal_runs.keys() | material_runs.keys()
        raws = {c.processes[p].resource for p in runs} - {None} - found
        design = (a["design_min_per_goal"] + a["design_min_per_new_recipe"] * sum(effort(c, p) for p in sorted(runs) if (c.processes[p].resource or p) not in known)) / 60 / team
        explore = a["explore_min_per_new_raw"] * len(raws) / 60 / team
        hand = sum(x * c.processes[p].seconds for r in (goal_runs, material_runs) for p, x in r.items()
                   if c.processes[p].machine is None) / 3600 / team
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
    return Plan(design, explore, build + hand, wait + max(0.0, growth - build), new, runs, raws)


def _best_plan(c, usable, goal, owned, known, found, a, team):
    net = Network(c, usable)
    goal_runs = _make(net, goal.cost)
    plans = {}

    def hours(k):
        if k not in plans:
            plans[k] = _finish(c, net, goal_runs, WAITS[k], owned, known, found, a, team)
        return plans[k].hours

    # Coarse steps first, then the neighbours of the best one.
    best = min(range(0, len(WAITS), COARSE), key=hours)
    return plans[min(range(max(0, best - COARSE + 1), min(len(WAITS), best + COARSE)), key=hours)]


def estimate(c, a, team_size, team_exponent, expeditions=None):
    """`expeditions`: None, or how much of its playing time the team spends there (see assumptions)."""
    team = team_size ** team_exponent
    est, owned, known, found = Estimate(), {}, set(), set()
    stage_number = {s.id: n for n, s in enumerate(c.stages)}
    trip_hours, books = 0.0, list(c.finds)
    lucky = set()
    for g, unlocked in timeline(c):
        if expeditions:
            wins = trip_hours * 60 / expeditions["minutes"] * expeditions["success"] * expeditions["finds_per_success"]
            while books and books[0][0] <= stage_number[g.stage] and len(c.finds) - len(books) < int(wins):
                lucky |= books.pop(0)[1]
        if g.delivery:
            g = replace(g, cost={i: math.ceil(n * c.team_share.get(team_size, 1.0)) for i, n in g.cost.items()})
        made, usable = reach(c, unlocked)
        if any(i not in made for i in g.cost):
            est.blocked = g.id
            return est
        plan = _best_plan(c, usable, g, owned, known, found, a, team)
        if lucky:  # a found recipe is only used when it saves more time than learning it costs
            _, more = reach(c, unlocked | lucky, optional=True)
            plan = min(plan, _best_plan(c, more, g, owned, known, found, a, team), key=lambda x: x.hours)
        for p, n in plan.new.items():
            owned[p] = owned.get(p, 0) + n
        known |= {c.processes[p].resource or p for p in plan.used}   # a better mine on an ore you know needs no new plan
        found |= plan.raws
        away = 0.0
        if expeditions:
            away = expeditions["share"] / (1 - expeditions["share"]) * (plan.hours - plan.wait) * a["overhead"]
            trip_hours += away
        est.goals.append(GoalTime(g.id, g.stage, plan.design, plan.explore, plan.build, plan.wait,
                                  (a["overhead"] - 1) * plan.hours, max(0.0, away - plan.wait), sum(plan.new.values()), sum(owned.values())))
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
