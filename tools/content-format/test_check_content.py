"""python3 -m unittest test_check_content"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from check_content import check

EXAMPLE = Path(__file__).parent / "example"


class CheckContent(unittest.TestCase):
    def problems_after(self, file, change):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "content"
            shutil.copytree(EXAMPLE, root)
            entries = json.loads((root / file).read_text())
            change(entries)
            (root / file).write_text(json.dumps(entries))
            return " | ".join(check(root)[1])

    def test_example_is_correct(self):
        self.assertEqual(check(EXAMPLE)[1], [])

    def test_optional_machine_fields_are_accepted(self):
        def change(machines):
            wheel, tower = machines[4], machines[1]
            wheel.update(source="fuel", min_w=0, max_w=20000, needs=[{"item": "water", "per_min": 30}],
                         fuels=[{"item": "charcoal", "duration_ms": 4000,
                                 "leaves": [{"item": "slag", "amount": 1, "per_fuel": 4}]}],
                         tiers=[{"name": "Second", "stage": "settlement", "speed_pct": 150, "power_pct": 100,
                                 "key_part": "iron_bar", "build_cost": [{"item": "log", "amount": 5}]}])
            for kind, flow in (("belt", "in"), ("belt", "out"), ("pipe", "in")):
                wheel["ports"].append({"id": f"{kind}_{flow}", "kind": kind, "flow": flow,
                                       "pos_cm": [0, 0, 0], "facing": "north"})
            del tower["extracts"], tower["extract_per_min"]
            tower.update(kind="power_storage", stores_kj=5000, max_in_w=4000, max_out_w=8000)
            tower["ports"] = [{"id": f, "kind": "shaft", "flow": f, "pos_cm": [0, 0, 0], "facing": "north"}
                              for f in ("in", "out")]
        self.assertEqual(self.problems_after("machines/basics.json", change), "")

    def test_the_shared_mistakes_are_refused(self):
        """mistakes.json: the loader of the game has to refuse every one of them, too (crates/content)."""
        for m in json.loads((EXAMPLE.parent / "mistakes.json").read_text("utf-8")):
            with self.subTest(m["mistake"]), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "content"
                shutil.copytree(EXAMPLE, root)
                before = (root / m["file"]).read_text("utf-8")
                if "text" in m:
                    after = before.replace(m["text"], m["by"], 1)
                else:
                    entries = place = json.loads(before)
                    for step in m["at"][:-1]:
                        place = place[step]
                    if "to" in m:
                        place[m["at"][-1]] = m["to"]
                    else:
                        del place[m["at"][-1]]
                    after = json.dumps(entries)
                self.assertNotEqual(before, after)
                (root / m["file"]).write_text(after, "utf-8")
                self.assertIn(m["names"], " | ".join(check(root)[1]))

    def test_mistakes_are_named(self):
        cases = [
            ("recipes/basics.json", lambda d: d[0].update(duration_ms=6010), "multiple of 50"),
            ("recipes/basics.json", lambda d: d[0].update(duration_ms=6000.0), "whole number"),
            ("recipes/basics.json", lambda d: d[0].update(colour="red"), "not a field"),
            ("recipes/basics.json", lambda d: d[0]["inputs"][0].update(item="logg"), "'logg' is not in items"),
            ("recipes/basics.json", lambda d: d[1].update(machines=["water_hammer"]), "belt port"),
            ("recipes/basics.json", lambda d: d[0].update(machines=["chest"]), "can't run recipes"),
            ("recipes/basics.json", lambda d: d[1]["outputs"].append(dict(d[1]["outputs"][0])), "more than once"),
            ("items/basics.json", lambda d: d[0].pop("stack"), "stack"),
            ("items/basics.json", lambda d: d.append(dict(d[0])), "already exists"),
            ("items/basics.json", lambda d: d[0].update(id="Iron"), "snake_case"),
            ("items/basics.json", lambda d: d[0].pop("raw"), "raw: true"),
            ("machines/basics.json", lambda d: d[0].pop("extracts"), "needs extracts"),
            ("machines/basics.json", lambda d: d[2]["ports"].pop(), "no shaft port in"),
            ("machines/basics.json", lambda d: d[2].update(speed_curve=[[50, 40], [90, 90]]), "[100, 100]"),
            ("transports/basics.json", lambda d: d[0].update(per_min=70), "divide 1200"),
            ("regions/basics.json", lambda d: d[0]["resources"].pop(0), "lacks the basic"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][0][0].update(kind="own"), "must be one of hold"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][0][0].pop("amount"), "amount: is missing"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][1][0].update(to=["smeltr"]), "'smeltr' is not in machines"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][0][0].update(item="logg"), "'logg' is not in items"),
            ("unlocks/basics.json", lambda d: d[1].update(tasks=d[1]["tasks"] * 20), "more than 32"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][1][1].update(machine="chest"), "never come true"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][0].append({"kind": "make", "item": "log", "amount": 1}), "never come true"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][0].append({"kind": "by_hand", "item": "log", "amount": 1}), "never come true"),
            ("unlocks/basics.json", lambda d: d[1]["tasks"][0].append({"kind": "feed", "machine": "chest", "item": "log"}), "never come true"),
            ("clocks/basics.json", lambda d: d[0].update(at_m=[1]), "exactly 2"),
            ("clocks/basics.json", lambda d: d[0].update(region="moon"), "'moon' is not in regions"),
            ("clocks/basics.json", lambda d: d[0]["goods"][0].update(item="water"), "must be solid"),
            ("unlocks/basics.json", lambda d: d[1]["gives"].pop("machines"), "no unlock gives"),
            ("unlocks/basics.json", lambda d: d[1].pop("order"), "needs an order"),
            ("recipes/basics.json", lambda d: d[0]["outputs"][0].update(by_product=True), "main product"),
            ("machines/basics.json", lambda d: d[4].update(source="fuel", fuels=[{"item": "log", "duration_ms": 50, "leaves": [{"item": "slag", "amount": 1, "per_fuel": 4}]}]), "burnt fuels need 1 belt"),
            ("machines/basics.json", lambda d: d[4].update(needs=[{"item": "water", "per_min": 9}]), "running supplies need 1 pipe"),
            ("machines/basics.json", lambda d: d[4].update(min_w=1, max_w=2), "average"),
            ("machines/basics.json", lambda d: d[5].update(kind="power_storage"), "needs stores_kj"),
            ("machines/basics.json", lambda d: d[2].update(tiers=[{"name": "II", "stage": "settlement", "speed_pct": 90, "power_pct": 90, "build_cost": [{"item": "log", "amount": 1}]}]), "faster than"),
            ("machines/basics.json", lambda d: d[2].update(tiers=[{"name": "II", "stage": "settlement", "speed_pct": 150, "power_pct": 150, "key_part": "heart", "build_cost": [{"item": "log", "amount": 1}]}]), "'heart' is not in items"),
            ("items/basics.json", lambda d: d[7].update(rarity="epic"), "'epic' is not in rarities"),
            ("rarities/basics.json", lambda d: d[0].update(color="grey"), "must be a colour"),
            ("rarities/basics.json", lambda d: d[1].update(order=1), "same order"),
            ("structures/basics.json", lambda d: d[0]["upkeep"][0].update(item="water"), "must be solid"),
            ("structures/basics.json", lambda d: d[1]["boxes_cm"][0].update(to=[-200, 400, 30]), "no room"),
            ("structures/basics.json", lambda d: d[1]["boxes_cm"][0].update(to=[-60, 401, 30]), "out of size_cm"),
            ("structures/basics.json", lambda d: d[1]["boxes_cm"].extend(d[1]["boxes_cm"] * 11), "more than 32"),
            ("structures/basics.json", lambda d: d[1].update(boxes_cm=[]), "at least 1"),
            ("structures/basics.json", lambda d: d[1]["leaf_cm"].update(to=[60, 0, 5]), "leaf has no room"),
            ("structures/basics.json", lambda d: d[1]["leaf_cm"].update(to=[60, 250, 31]), "leaf reaches out"),
            ("structures/basics.json", lambda d: d[1].pop("boxes_cm"), "a leaf needs boxes_cm"),
            ("structures/basics.json", lambda d: d[0].pop("health"), "only makes sense with health"),
            ("machines/basics.json", lambda d: d[5].pop("upkeep_range_cm"), "no storage has"),
            ("balance/raids.json", lambda d: d[0].update(value=1), "outside"),
        ]
        for file, change, expected in cases:
            with self.subTest(expected=expected, file=file):
                self.assertIn(expected, self.problems_after(file, change))


if __name__ == "__main__":
    unittest.main()
