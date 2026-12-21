import json
import os
from collections import defaultdict
from pathlib import Path

import pytest

import bigfactory as bf
from content_checker.load import FORMAT_CHECKER, convert, read_folder

# The real content if it is there, else the small example of the format.
CONTENT = Path(os.environ.get("CONTENT", FORMAT_CHECKER.parent / "example"))


@pytest.fixture(scope="module")
def data():
    return read_folder(CONTENT)


@pytest.fixture(scope="module", params=[300, 3000])
def factory(request, data):
    return bf.build(data, request.param, 1)


def test_same_seed_same_file_and_other_seed_other_file(data):
    a, b, c = (bf.text(bf.build(data, 300, s)) for s in (1, 1, 2))
    assert a == b and a != c
    assert json.loads(a)["counts"]["machines"] >= 297


def test_size(factory):
    assert factory["counts"]["machines"] == len(factory["machines"])


def test_every_input_and_output_is_connected_once(data, factory):
    ends = [(n, port) for line in factory["lines"] for n, port in line["from"] + line["to"] if n != "delivery"]
    assert len(ends) == len(set(ends))
    used = defaultdict(set)
    for n, port in ends:
        used[n].add(port)
    for m in factory["machines"]:
        ports = {p["id"]: p for p in data["machines"][m["kind"]]["ports"]}
        assert used[m["n"]] <= set(ports)
        r = data["recipes"].get(m.get("recipe"))
        if r:
            assert len(used[m["n"]]) == len(r["inputs"]) + len(r["outputs"])


def test_machines_make_enough_and_lines_can_carry_it(data, factory):
    c, _ = convert(data)
    for cell in factory["cells"]:
        make = defaultdict(float)
        for m in factory["machines"][slice(*cell["machines"])]:
            p = next(p for p in c.processes.values() if p.machine == f"machines/{m['kind']}"
                     and (not m.get("recipe") or f"recipes/{m['recipe']}" in p.needs)
                     and p.resource == m.get("resource") and (not m.get("fuel") or m["fuel"] in p.inputs))
            for i, n in p.outputs.items():
                make[i] += n * 60 / p.seconds
        for i, flow in cell["flow_per_min"].items():
            assert make[i] >= flow * 0.999, (cell["product"], i)
        assert cell["product"] in make
    limits = {t["id"]: t.get("per_min") or t.get("litres_per_min") for t in data["transports"].values()}
    assert all(x["per_min"] <= limits[x["transport"]] * 1.001 for x in factory["lines"])


def test_machines_do_not_overlap(data, factory):
    boxes = defaultdict(list)
    for m in factory["machines"]:
        (x, _, z), (w, _, d) = m["pos_cm"], data["machines"][m["kind"]]["size_cm"]
        boxes[m["site"]].append((z - d / 2, z + d / 2, x - w / 2, x + w / 2))
    for rows in boxes.values():
        rows.sort()
        for k, a in enumerate(rows):
            for b in rows[k + 1:]:
                if b[0] >= a[1]:
                    break
                assert b[2] >= a[3] or b[3] <= a[2]
