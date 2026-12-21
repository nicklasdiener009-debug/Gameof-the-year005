"""Small content for tests, in data format 1 tables but without the fields the checker ignores."""


def stacks(d):
    return [{"item": i, "amount": n} for i, n in d.items()]


def item(i, form="solid", **kw):
    return {"id": i, "form": form, **kw}


def recipe(i, machine, seconds, inputs, outputs, by=(), **kw):
    out = [dict(s, **({"by_product": True} if s["item"] in by else {})) for s in stacks(outputs)]
    return {"id": i, "machines": [machine], "duration_ms": int(seconds * 1000), "inputs": stacks(inputs), "outputs": out, **kw}


def machine(i, cost, kind="crafter", **kw):
    return {"id": i, "kind": kind, "build_cost": stacks(cost), **kw}


def unlock(i, how, recipes=(), machines=(), stage="one", cost=None, **kw):
    gives = {k: list(v) for k, v in (("recipes", recipes), ("machines", machines)) if v}
    return {"id": i, "how": how, "stage": stage, "gives": gives, **({"cost": stacks(cost)} if cost else {}), **kw}


def tables(**kinds):
    names = ("items", "recipes", "machines", "transports", "resources", "regions", "stages", "unlocks", "balance")
    return {k: {e["id"]: e for e in kinds.get(k, ())} for k in names}


def good():
    """Two stages: planks and iron, then tarred barrels. Correct in every check."""
    raws = {"wood": "log", "rock": "stone", "vein": "ore"}
    return tables(
        items=[item("log"), item("stone"), item("ore"), item("plank"), item("charcoal"), item("iron"),
               item("slag"), item("slag_brick"), item("barrel"), item("tar", "liquid")],
        resources=[{"id": r, "item": i, "basic": True} for r, i in raws.items()],
        regions=[{"id": "hills", "resources": [{"resource": r} for r in raws]},
                 {"id": "forest", "resources": [{"resource": "wood"}, {"resource": "rock"}]}],
        machines=[machine("wheel", {"log": 20}, "generator", generates_w=40000, source="water"),
                  machine("drill", {"log": 10}, "extractor", extracts=list(raws), extract_per_min=60, power_w=5000),
                  machine("saw", {"log": 10, "stone": 5}, power_w=4000),
                  machine("kiln", {"stone": 20}),
                  machine("cooperage", {"iron": 20, "slag_brick": 5}, power_w=9000)],
        recipes=[recipe("plank", "saw", 6, {"log": 2}, {"plank": 5}),
                 recipe("charcoal", "kiln", 6, {"log": 2}, {"charcoal": 3}),
                 recipe("iron", "kiln", 12, {"ore": 3, "charcoal": 2}, {"iron": 2, "slag": 1}, by=["slag"]),
                 recipe("slag_brick", "kiln", 6, {"slag": 2}, {"slag_brick": 1}),
                 recipe("tar", "kiln", 6, {"log": 2}, {"tar": 5}),
                 recipe("barrel", "cooperage", 20, {"plank": 8, "iron": 4, "tar": 2, "slag_brick": 1}, {"barrel": 1})],
        stages=[{"id": "one", "order": 1, "planned_hours": 3, "delivery": stacks({"plank": 2000, "iron": 500, "slag_brick": 125})},
                {"id": "two", "order": 2, "planned_hours": 3, "delivery": stacks({"barrel": 1000})}],
        unlocks=[unlock("start", "start", ["plank"], ["wheel", "drill", "saw", "kiln"]),
                 unlock("smelting", "milestone", ["charcoal", "iron", "slag_brick"], cost={"plank": 200}, order=1),
                 unlock("cooping", "milestone", ["tar", "barrel"], ["cooperage"], "two", {"iron": 200, "slag_brick": 50}, order=1)])


def large(stages=9, per_stage=20):
    """About as many recipes as a full game: each product needs four earlier ones."""
    items, recipes, unlocks, stage_rows = [item("raw0"), item("raw1"), item("raw2")], [], [], []
    ids = [i["id"] for i in items]
    for s in range(stages):
        new = []
        for k in range(per_stage):
            i = f"p{s}_{k}"
            pick = ids[-1 - k::-7][:4]
            recipes.append(recipe(i, "shop", 4 + k % 5, {p: 1 + n for n, p in enumerate(pick)}, {i: 4 + len(pick) * 2}))
            items.append(item(i, value=1))
            new.append(i)
        for m in range(4):
            unlocks.append(unlock(f"m{s}_{m}", "milestone", new[m::4], stage=f"s{s}", cost={ids[-1 - m % 3]: 100, ids[-3]: 50}, order=m + 1))
        ids += new
        stage_rows.append({"id": f"s{s}", "order": s + 1, "planned_hours": 10, "delivery": stacks({i: 500 for i in new[-4:]})})
    unlocks.append(unlock("start", "start", [], ["shop", "drill", "wheel"], "s0"))
    return tables(items=items, recipes=recipes, unlocks=unlocks, stages=stage_rows,
                  resources=[{"id": f"r{n}", "item": f"raw{n}", "basic": True} for n in range(3)],
                  machines=[machine("wheel", {"raw0": 20}, "generator", generates_w=50000, source="water"),
                            machine("drill", {"raw0": 10}, "extractor", extracts=["r0", "r1", "r2"], extract_per_min=60, power_w=4000),
                            machine("shop", {"raw1": 20}, power_w=8000)])
