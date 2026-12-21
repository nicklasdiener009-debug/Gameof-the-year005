#!/usr/bin/env python3
"""Timeline of the first steps, from the test tools' hour estimate. Needs numpy and scipy.
Usage: PYTHONPATH=../test-tools/content-checker first_hours.py [players]"""
import pathlib, sys
from content_checker import hours, load
H = pathlib.Path(__file__).resolve().parent
team = int(sys.argv[1]) if len(sys.argv) > 1 else 4
a = hours.load_assumptions()
c = load.convert(load.read_folder(H/"data", H.parent/"structure/content-format/check_content.py"), a["gather_seconds"])[0]
c.goals = c.goals[:int(sys.argv[2]) if len(sys.argv) > 2 else 12]
t = 0
print(f"{team} player(s), typical speed. Minutes.")
print("starts  ends  plan  find  build  wait  step")
for g in hours.estimate(c, a["profiles"]["typical"], team, a["team_exponent"]).goals:
    e = t + g.hours*60; print(f"{t:6.0f}{e:6.0f}{g.design*60:6.0f}{g.explore*60:6.0f}{g.build*60:7.1f}{g.wait*60:6.1f}  {g.goal}"); t = e
