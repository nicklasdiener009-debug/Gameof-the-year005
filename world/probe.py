"""Temporary: which part of the noise differs between computers."""
import zlib

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.ndimage._filters import _gaussian_kernel1d

import build_map

plan = 20261221
import json
plan = json.load(open(build_map.ROOT / "world/shaped.json")).get("seed", 1)
crc = lambda a: zlib.crc32(np.ascontiguousarray(a))
rng = np.random.default_rng(1)
raw = rng.standard_normal((2048, 2048), dtype=np.float32)
print("normal", crc(raw))
for sigma in (2.5, 3.5, 4.375, 6.0, 9.0):
    k = _gaussian_kernel1d(sigma, 0, int(4 * sigma + .5))
    x = np.arange(-int(4 * sigma + .5), int(4 * sigma + .5) + 1)
    print("kernel", sigma, crc(k), crc(np.exp(-.5 / (sigma * sigma) * x ** 2)))
fixed = (np.arange(512 * 512, dtype=np.float32) % 977 / 977).reshape(512, 512)
print("filter", crc(gaussian_filter(fixed, 3.5, mode="wrap")))
print("std", float((raw / raw.std()).std()).hex(), float(raw.std()).hex())
print("cpu", __import__("platform").processor())
