"""Two players of one team, one factory, the real rules, no server: stage 1 in under a minute.

    python3 tools/bots/pair.py

Anna has the workshop, builds the rows of machines and walks along them. Bert makes what hands
can make, puts the extractors on the ore, brings raw goods and barley. They talk by looking at
the same plan, as two people who play together would.

Each player is written as if alone. `Turns` lets one of them act at a time, always in the same
order, and moves the time only when both wait, so every game with the same content is the same.
"""
import threading

from alone import FURTHEST, HOUR, SECOND, Alone
from real import ROOT, Broken, build
from standin import amounts, tables
from works import Works


class Turns:
    """One world for several players that each think they are the only one who waits."""

    def __init__(self, world):
        self.world, self.step = world, 0
        self.turn = threading.Condition()
        self.waiting, self.now, self.names, self.wrong = {}, None, [], None

    def ask(self, **what):
        """With a real connection an answer takes time, and then the world has gone on."""
        back = self.world.ask(**what)
        if isinstance(back, dict):
            self.step += back.get("waited", 0)
        return back

    def wait(self, steps, **until):
        me = threading.current_thread().name
        self.waiting[me] = (self.step + int(steps), until or None)
        self.pass_on(me)
        return self.waiting.pop(me)

    def pass_on(self, me):
        """Somebody else may act; if all wait, the time goes on until one of them can."""
        with self.turn:
            self.choose()
            self.turn.notify_all()
            self.turn.wait_for(lambda: self.now == me or self.wrong)
            if self.wrong:
                raise SystemExit

    def choose(self):
        ready = lambda: next((n for n in self.names if n not in self.waiting or isinstance(self.waiting[n], bool)), None)
        while self.names and (name := ready()) is None:
            end = min(self.waiting[n][0] for n in self.names)
            back = self.world.ask(wait=max(0, end - self.step), any=[self.waiting[n][1] for n in self.names])
            self.step += back["waited"]
            if self.step > FURTHEST:
                raise Broken("this takes for ever")
            for i, n in enumerate(self.names):
                if i in back["hit"] or self.waiting[n][0] <= self.step:
                    self.waiting[n] = i in back["hit"]
        self.now = name if self.names else None

    def play(self, games):
        """`games` are functions by name. Ends when all have ended, or with the first mistake."""
        def seat(name, game):
            with self.turn:
                self.turn.wait_for(lambda: self.now == name or self.wrong)
            try:
                if not self.wrong:
                    game()
            except SystemExit:
                return
            except BaseException as e:
                self.wrong = self.wrong or e
            with self.turn:
                self.names.remove(name)
                try:
                    if not self.wrong:
                        self.choose()
                except BaseException as e:
                    self.wrong = e
                self.turn.notify_all()

        self.names = list(games)
        threads = [threading.Thread(target=seat, args=game, name=game[0], daemon=True) for game in games.items()]
        self.now = self.names[0]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if self.wrong:
            raise self.wrong


class Plan:
    """What both know."""

    def __init__(self):
        self.claimed, self.cells, self.mills, self.wells = {}, [], [], {}
        self.stands = self.over = False


class Partner(Works):
    def __init__(self, world, data, name, plan, **more):
        super().__init__(world, data, name, **more)
        self.plan_, self.name = plan, name
        self.cells, self.mills, self.wells = plan.cells, plan.mills, plan.wells
        self.delivery = amounts(data["stages"]["settlement"]["delivery"])

    def by_hand_now(self, item, known):
        """Can hands make this today, from the ground up?"""
        if any(d["item"] == item for d in self.deposits):
            return True
        recipe = self.by_hand.get(item)
        return bool(recipe) and recipe["id"] in known and all(self.by_hand_now(i, known) for i in amounts(recipe["inputs"]))

    def pay(self, helper):
        """One share of the next unlock. Anna takes what needs her machines first, Bert only what hands can make."""
        seen = self.look()["unlocked"]
        steps = sorted((u for u in self.d["unlocks"].values() if u["how"] == "milestone" and u["stage"] == "settlement"), key=lambda u: u["order"])
        known = {r for u in seen for r in self.d["unlocks"][u]["gives"].get("recipes", ())}
        for u in (u for u in steps if u["id"] not in seen and all(n in seen for n in u.get("needs", ()))):
            wants = {i: n - sum(k for (who, what), k in self.plan_.claimed.items() if what == (u["id"], i) and who != self.name)
                     for i, n in self.w.ask(player=self.me, wants=u["id"]).items()}
            wants = {i: n for i, n in wants.items() if n > 0 and (not helper or self.by_hand_now(i, known))}
            if not wants:
                continue
            item = min(wants, key=lambda i: (self.by_hand_now(i, known) != helper, i))
            n = min(100, wants[item])
            self.plan_.claimed[self.name, (u["id"], item)] = n
            self.obtain(item, n)
            self.do("GiveForUnlock", unlock=u["id"], item=item, amount=n)
            del self.plan_.claimed[self.name, (u["id"], item)]
            if u["id"] in self.look()["unlocked"]:
                self.hours(f"unlocked {u['id']}")
            return
        self.w.wait(10 * SECOND)

    def unlock_all(self, helper, last="great_foundations"):
        while last not in self.look()["unlocked"]:
            self.pay(helper)

    def anna(self):
        self.unlock_all(False)
        runs, _ = self.needs(self.delivery)
        for group, side, row, slot in self.rows(self.plan(runs, 2)):
            self.build_group(group, side, row, slot)
            self.cells += group
            self.hours("cells for " + ", ".join(c.recipe["id"] for c in group))
        self.plan_.stands = True
        while not self.finished():
            self.round()
            self.deliver(self.delivery)
            self.hours(f"still to deliver {self.w.ask(player=self.me, wants=None)}")
        self.plan_.over = True
        self.add_up()

    def bert(self):
        self.unlock_all(True)
        self.extractors()
        idle, before = 0, None
        while not self.plan_.over:
            self.fetch()
            self.round()
            fed = [sum(c.fed.values()) for c in self.cells]
            idle, before = (idle + 1 if fed == before and self.plan_.stands else 0), fed
            if idle > 40:
                raise Broken(self.standstill())

    def round(self):
        """Anna sees to goods made by machines, Bert to raw goods. Both feed horses, if they have barley."""
        mine = [c for c in self.cells if any((i in self.raw) == (self.name == "bert") for i in c.fed)]
        stops = [(c.front, "feed", c) for c in mine]
        if self.name == "anna":
            stops += [(c.back, "take", c) for c in self.cells]
        else:
            stops += [(at, "horse", m) for m, at in self.mills]
        for (x, z), what, it in sorted(stops, key=lambda s: (s[0][0] > self.home[0], s[0][1], s[0][0], s[1] != "take")):
            self.to_aisle(x, z)
            if what == "feed":
                self.feed(it)
            elif what == "take":
                for chest in it.outs:
                    self.take_all(chest)
            else:
                self.fuel(it)
        if not stops:
            self.w.wait(10 * SECOND)

    def wanted(self, cell, item):
        """The other one brings the rest."""
        return super().wanted(cell, item) if (item in self.raw) == (self.name == "bert") else 0


def play(say=print):
    world = Alone(build())
    try:
        turns, plan, data = Turns(world), Plan(), tables(ROOT / "content/data")
        anna, bert = (Partner(turns, data, name, plan, say=lambda what, name=name: say(f"{what}  ({name})")) for name in ("anna", "bert"))
        turns.play({"anna": anna.anna, "bert": bert.bert})
        return turns.step / HOUR, anna, bert
    finally:
        world.close()


if __name__ == "__main__":
    hours, *players = play()
    for p in players:
        print(f"{p.name}: " + ", ".join(f"{what} {t / HOUR:.1f}" for what, t in p.time.most_common()))
    print(f"the first stage after {hours:.1f} hours")
