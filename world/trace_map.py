"""Temporary: says after each line of the map's building what every array holds, to find where two computers differ."""
import collections
import pathlib
import sys
import zlib

import numpy as np

import build_map

HERE = pathlib.Path(__file__).resolve().parent
visits = collections.Counter()
before = {}
seen = collections.Counter()


def crc(value):
    if isinstance(value, np.ndarray) and value.dtype != object:
        return zlib.crc32(np.ascontiguousarray(value))
    if isinstance(value, (float, np.floating)):
        return float(value).hex()
    if isinstance(value, (list, tuple)):
        return zlib.crc32(repr(value).encode())


def say(frame):
    code = frame.f_code
    where = (code.co_filename, code.co_name, frame.f_lineno)
    visits[where] += 1
    if visits[where] > 2:
        return
    for name, value in list(frame.f_locals.items()):
        found = crc(value)
        key = (code.co_name, name)
        if found is not None and before.get(key) != found:
            before[key] = found
            print(f"TRACE {pathlib.Path(where[0]).name}:{where[2]} {code.co_name} {name} {found}")


def trace(frame, event, arg):
    if pathlib.Path(frame.f_code.co_filename).parent != HERE or frame.f_code.co_name.startswith("<") or frame.f_code.co_filename == __file__:
        return None
    if event == "call":
        seen[frame.f_code] += 1
        if seen[frame.f_code] > 3:
            return None
    seen[frame] += 1
    if seen[frame] > 3000:
        frame.f_trace_lines = False
        return None
    if event in ("line", "return"):
        say(frame)
    return trace


sys.argv = ["build_map.py", sys.argv[1]]
sys.settrace(trace)
build_map.main()
