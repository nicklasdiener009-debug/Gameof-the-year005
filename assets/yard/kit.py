"""Builds meshes from simple parts: bevelled blocks, turned shapes, tubes, gears. y is up, metres."""
import json, math, numpy as np
rng = np.random.default_rng(11); TILE = {"wood": 1.6, "stone": 1.8, "iron": .9, "plaster": 2.4, "cloth": .5, "leather": .8, "ground": 7., "grass": 5., "water": 3.}
BASE = {"oak": ("wood", (1, .95, .88)), "dark": ("wood", (.52, .43, .37)), "pale": ("wood", (1.25, 1.12, .92)), "shingle": ("wood", (.60, .60, .62)), "red_shingle": ("wood", (.95, .50, .38)), "stone": ("stone", (1, .97, .92)), "darkstone": ("stone", (.55, .54, .55)), "brick": ("stone", (.92, .50, .36)), "redstone": ("stone", (.98, .74, .58)),
        "iron": ("iron", (.62, .62, .64)), "steel": ("steel", (1, 1, 1)), "brass": ("brass", (1, 1, 1)), "coal": ("stone", (.09, .09, .10)), "ore": ("stone", (.72, .37, .25)), "plaster": ("plaster", (1, 1, 1)), "leather": ("leather", (1, 1, 1)), "hide": ("leather", (.55, .5, .5)), "rope": ("cloth", (.62, .48, .30)), "canvas": ("cloth", (.80, .72, .56)), "red": ("cloth", (.48, .07, .08)), "blue": ("cloth", (.10, .19, .36)), "green": ("cloth", (.13, .30, .17)), "mail": ("mail", (1, 1, 1))}
def rot(ax=0, ay=0, az=0):
    ca, sa, cb, sb, cc, sc = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    return np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
def along(d):
    """Rotation that turns x into direction d."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); u = np.array([0, 1., 0]) if abs(d[1]) < .95 else np.array([0, 0, 1.]); z = np.cross(d, u); z /= np.linalg.norm(z); return np.stack([d, np.cross(z, d), z], 1)
# unit block: 24 corners, faces, rounded edges
FACES = [(ax, s) for ax in range(3) for s in (1, -1)]; C24 = []; 
for ax, s in FACES:
    a, b = [(1, 2), (2, 0), (0, 1)][ax]
    for q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        c = [0, 0, 0]; c[ax] = s; c[a] = q[0]; c[b] = q[1]; C24.append((tuple(c), ax, s, a, b))
CI = {}
for i, (c, ax, *_ ) in enumerate(C24): CI[(c, ax)] = i
TRI = []
def tri(i, j, k):
    p = [np.array(C24[q][0]) * .9 + .1 * np.eye(3)[C24[q][1]] * C24[q][2] for q in (i, j, k)]
    n = np.cross(p[1] - p[0], p[2] - p[0]); TRI.append((i, k, j) if n @ sum(p) > 0 else (i, j, k))      # Godot: clockwise is the front
for f in range(6): tri(4*f, 4*f+1, 4*f+2); tri(4*f, 4*f+2, 4*f+3)
for a1 in range(3):
    for a2 in range(a1 + 1, 3):
        a3 = 3 - a1 - a2
        for s1 in (1, -1):
            for s2 in (1, -1):
                def cc(s3): c = [0, 0, 0]; c[a1] = s1; c[a2] = s2; c[a3] = s3; return tuple(c)
                p, q, r, s = CI[(cc(1), a1)], CI[(cc(-1), a1)], CI[(cc(-1), a2)], CI[(cc(1), a2)]; tri(p, q, r); tri(p, r, s)
for x in (1, -1):
    for y in (1, -1):
        for z in (1, -1): tri(*[CI[((x, y, z), a)] for a in range(3)])
NF = 12; TRI = np.array(TRI); TRI[NF:] += 24;      # the rounded edges use their own copy of the corners, marked as edge
CS = np.array([c[0] for c in C24], float); CN = np.zeros((24, 3)); CT = np.zeros((24, 3)); UAX = [c[3] for c in C24]; VAX = [c[4] for c in C24]
for i, c in enumerate(C24): CN[i, c[1]] = c[2]
ST = {"bevel": 1., "heavy": 1., "shingle": 1.}      # style: rounder edges, thicker timber and iron, larger shingles
FU = np.array([[(1 if c[0][c[3]] > 0 else -1), (1 if c[0][c[4]] > 0 else -1)] for c in C24])
class Mesh:
    def __init__(s): s.d = {}
    def put(s, mat, P, Nn, T, UV, C, I):
        if C.shape[1] == 3: C = np.c_[C, np.full((len(C), 4), 9.)]
        k = s.d.setdefault(mat, []); k.append((P.astype(np.float32), Nn.astype(np.float32), T.astype(np.float32), UV.astype(np.float32), C.astype(np.float32), I.astype(np.int32)))
    def tint(s, m, n, v=.13): base, col = BASE[m]; return base, np.clip(np.array(col)[None] * (1 + rng.uniform(-v, v, (n, 1))) * (1 + rng.uniform(-v * .25, v * .25, (n, 3))), 0, 4)
    def box(s, m, size, pos, R=None, bevel=.012, jitter=0., var=.13):
        size = np.atleast_2d(np.array(size, float)); pos = np.atleast_2d(np.asarray(pos, float)); n = max(len(size), len(pos)); size = np.broadcast_to(size, (n, 3)); pos = np.broadcast_to(pos, (n, 3)); base, col = s.tint(m, n, var); bevel = bevel * ST["bevel"]
        if ST["heavy"] != 1 and base in ("wood", "iron"):
            so = np.sort(size, 1); g = (so[:, 2] > 2.6 * so[:, 1]) & (so[:, 1] > .07) & (so[:, 1] < .5); size = np.where(g[:, None] & (size < so[:, 2:] * .999), size * ST["heavy"], size)
        R = np.broadcast_to(np.eye(3) if R is None else np.asarray(R), (n, 3, 3)); hs = size / 2; b = np.minimum(bevel, hs.min(1) * .6)[:, None, None]
        L = CS[None] * hs[:, None] - CS[None] * b * (1 - np.abs(CN[None]))
        if jitter: 
            j = rng.uniform(-jitter, jitter, (n, 2, 2, 2, 3)); ii = (CS > 0).astype(int); L = L + j[:, ii[:, 0], ii[:, 1], ii[:, 2]]
        P = np.einsum("nij,nkj->nki", R, L) + pos[:, None]; Nn = np.einsum("nij,kj->nki", R, CN); tl = TILE.get(base, .9)
        g = size.argmax(1); UV = np.empty((n, 24, 2)); T = np.empty((n, 24, 4)); off = rng.random((n, 6, 2)); e = np.eye(3)
        ua, va = np.array(UAX), np.array(VAX); sw = va[None] == g[:, None]; U = np.where(sw, va[None], ua[None]); V = np.where(sw, ua[None], va[None])
        UV[..., 0] = np.take_along_axis(L, U[..., None], 2)[..., 0] / tl + np.repeat(off[..., 0], 4, 1); UV[..., 1] = np.take_along_axis(L, V[..., None], 2)[..., 0] / tl + np.repeat(off[..., 1], 4, 1)
        T[..., :3] = np.einsum("nij,nkj->nki", R, e[U]); T[..., 3] = 1
        hu = (hs - b[:, 0])[:, ua] ; hv = (hs - b[:, 0])[:, va]; E = np.stack([hu * (1 + FU[:, 0]), hu * (1 - FU[:, 0]), hv * (1 + FU[:, 1]), hv * (1 - FU[:, 1])], 2); two = lambda a: np.concatenate([a, a], 1); C = np.concatenate([np.repeat(col[:, None], 48, 1), np.concatenate([E, E * 0], 1)], 2)
        s.put(base, two(P).reshape(-1, 3), two(Nn).reshape(-1, 3), two(T).reshape(-1, 4), two(UV).reshape(-1, 2), C.reshape(-1, 7), (TRI[None] + 48 * np.arange(n)[:, None, None]).reshape(-1, 3)); return s
    def beam(s, m, a, b, w, h=None, **k): a, b = np.asarray(a, float), np.asarray(b, float); return s.box(m, (np.linalg.norm(b - a), h or w, w), (a + b) / 2, along(b - a), **k)
    def lathe(s, m, prof, pos=(0, 0, 0), R=None, n=24, squash=(1, 1), smooth=False, arc=2 * math.pi, var=.06):
        prof = np.array(prof, float); base, col = s.tint(m, 1, var); R = np.eye(3) if R is None else R; th = np.linspace(0, arc, n + 1); tl = TILE.get(base, .9); rows = []; seg = np.diff(prof, axis=0); L = np.r_[0, np.cumsum(np.hypot(*seg.T))]
        nr = np.stack([seg[:, 1], -seg[:, 0]], 1); nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-9)[:, None]
        if smooth: vn = np.r_[nr[:1], (nr[:-1] + nr[1:]), nr[-1:]]; vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]; st = [(k, k + 1, vn[k], vn[k + 1]) for k in range(len(seg))]
        else: st = [(k, k + 1, nr[k], nr[k]) for k in range(len(seg))]
        ou = rng.random(2); P, Q, T, U, I = [], [], [], [], []; E = []; c = 0; sx, sz = squash; rm = max(prof[:, 0].max(), .02); rep = max(1, round(arc * rm / tl)) / arc
        for a, b, na, nb in st:
            for k, nn in ((a, na), (b, nb)):
                r_, y = prof[k]; ll = 9. if smooth else float(np.hypot(*(prof[b] - prof[a]))); e4 = [9., 9., 9., 9.]
                if not smooth: e4[0] = (0. if k == a else ll) if prof[a][0] > .02 else 9.; e4[1] = (0. if k == b else ll) if prof[b][0] > .02 else 9.
                E.append(np.tile(e4, (n + 1, 1))); P.append(np.stack([r_ * np.cos(th) * sx, np.full(n + 1, y), r_ * np.sin(th) * sz], 1)); q = np.stack([nn[0] * np.cos(th) / sx, np.full(n + 1, nn[1]), nn[0] * np.sin(th) / sz], 1); Q.append(q / np.linalg.norm(q, axis=1)[:, None])
                T.append(np.stack([-np.sin(th), 0 * th, np.cos(th), 1 + 0 * th], 1)); U.append(np.stack([th * rep + ou[0], np.full(n + 1, L[k] / tl + ou[1])], 1))
            i = np.arange(n); A, B = c + i, c + n + 1 + i; I += [np.stack([A, A + 1, B], 1), np.stack([A + 1, B + 1, B], 1)]; c += 2 * (n + 1)
        T = np.concatenate(T); T[:, :3] = T[:, :3] @ R.T; P = np.concatenate(P) @ R.T + np.asarray(pos, float); s.put(base, P, np.concatenate(Q) @ R.T, T, np.concatenate(U), np.c_[np.repeat(col, len(P), 0), np.concatenate(E)], np.concatenate(I)); return s
    def rod(s, m, a, b, r, n=12, **k): a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); return s.lathe(m, [(0, 0), (r * .9, 0), (r, r * .1), (r, L - r * .1), (r * .9, L), (0, L)], a, along(b - a) @ np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.]]), n, **k)
    def ring(s, m, c, r, w, t, R=None, n=28, **k): return s.lathe(m, [(r - t, -w/2), (r, -w/2), (r, w/2), (r - t, w/2), (r - t, -w/2)], c, R, n, **k)
    def tube(s, m, pts, r, n=8):
        pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; base, col = s.tint(m, 1); u = np.cross(t[0], [0, 1, .01]); u /= np.linalg.norm(u); P, Q, T, U = [], [], [], []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; th = np.linspace(0, 2 * np.pi, n + 1); rr = np.broadcast_to(r, len(pts))
        for i, p in enumerate(pts): u = u - (u @ t[i]) * t[i]; u /= np.linalg.norm(u); v = np.cross(t[i], u); q = np.cos(th)[:, None] * u + np.sin(th)[:, None] * v; P.append(p + rr[i] * q); Q.append(q); T.append(np.c_[np.repeat(t[i][None], n + 1, 0), np.ones(n + 1)]); U.append(np.stack([np.full(n + 1, L[i] / .3), th / 6.283], 1))
        i, j = np.meshgrid(np.arange(len(pts) - 1), np.arange(n), indexing="ij"); a = (i * (n + 1) + j).ravel(); I = np.concatenate([np.stack([a, a + n + 1, a + 1], 1), np.stack([a + 1, a + n + 1, a + n + 2], 1)]); P = np.concatenate(P); s.put(base, P, np.concatenate(Q), np.concatenate(T), np.concatenate(U), np.repeat(col, len(P), 0), I); return s
    def grid(s, mat, P, UV, col=(1, 1, 1), flip=False):
        a, b = P.shape[:2]; du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(dv, du) * (-1 if flip else 1); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]; t = du / np.maximum(np.linalg.norm(du, axis=2), 1e-9)[..., None]; i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"); k = (i * b + j).ravel(); I = np.concatenate([np.stack([k, k + 1, k + b], 1), np.stack([k + 1, k + b + 1, k + b], 1)]); C = np.broadcast_to(np.asarray(col, float), P.shape)
        s.put(mat, P.reshape(-1, 3), n.reshape(-1, 3), np.concatenate([t, np.ones((a, b, 1))], 2).reshape(-1, 4), UV.reshape(-1, 2), C.reshape(-1, 3), I[:, ::-1] if flip else I); return s
    def add(s, o, pos=(0, 0, 0), R=None, scale=1.):
        R = np.eye(3) if R is None else R; pos = np.asarray(pos, float)
        for m, l in o.d.items():
            for P, Q, T, U, C, I in l: t = T.copy(); t[:, :3] = T[:, :3] @ R.T; s.put(m, P * scale @ R.T + pos, Q @ R.T, t, U, C, I)
        return s
    def tris(s): return sum(len(i[5]) for l in s.d.values() for i in l)
    def pack(s, dirt=None):
        out = []
        for m, l in s.d.items():
            o = 0; I = []
            for q in l: I.append(q[5] + o); o += len(q[0])
            P, Q, T, U, C = (np.concatenate([q[k] for q in l]) for k in range(5))
            if dirt is not None and m not in ("ground", "grass", "leaf", "needle", "blade", "water"): C = np.c_[C[:, :3] * (1 - dirt * np.exp(-np.maximum(P[:, 1:2], 0) / .55)), C[:, 3:]]
            out.append((m, P, Q, T, U, C, np.concatenate(I)))
        return out
# ---- pieces
def bolt(M, p, R=None, r=.03): M.lathe("iron", [(0, 0), (r, 0), (r, r * .5), (r * .6, r * .9), (0, r)], p, R, 8, smooth=False)
def gear(r, w, teeth, m="oak", spokes=6, band=True, hole=.16):
    M = Mesh(); k = np.arange(teeth) * 2 * np.pi / teeth; M.lathe(m, [(r * .74, -w/2), (r, -w/2), (r, w/2), (r * .74, w/2), (r * .74, -w/2)], n=48); R = np.stack([rot(0, -a, 0) for a in k]); p = 2 * np.pi * r / teeth
    M.box("pale" if m == "oak" else m, (p * 1.05, w * .8, p * .5), np.stack([np.cos(k) * (r + p * .4), 0 * k, np.sin(k) * (r + p * .4)], 1), R, bevel=.014)
    for a in np.arange(spokes) * np.pi * 2 / spokes: M.box(m, (r * .72, w * .62, max(.09, r * .13)), (math.cos(a) * r * .45, 0, math.sin(a) * r * .45), rot(0, -a, 0))
    M.lathe(m, [(0, -w * .8), (hole * 1.9, -w * .8), (hole * 1.9, w * .8), (0, w * .8)], n=20)
    if band:
        for s in (-1, 1): M.ring("iron", (0, s * w * .5, 0), r * .985, .03, r * .06, n=48); M.ring("iron", (0, s * w * .72, 0), hole * 2, .06, .05, n=20)
        for a in k[::2]:
            for s in (-1, 1): bolt(M, (math.cos(a) * r * .86, s * w * .5, math.sin(a) * r * .86), None if s > 0 else rot(math.pi), .022)
    return M
def barrel(M, p, h=.95, r=.34, R=None, m="oak"):
    R = np.eye(3) if R is None else R; p = np.asarray(p, float); f = lambda y: r * (.80 + .2 * math.sin(math.pi * y / h))
    for k in range(16):
        a = k * math.pi / 8; ys = np.linspace(0, h, 7); ww = [2 * f(y) * math.tan(math.pi / 16) * .985 for y in ys]; c = BASE[m][1]; t = rng.uniform(.8, 1.15); P = np.stack([[np.array([f(y), y, w * s]) @ rot(0, a, 0).T for s in (-.5, .5)] for y, w in zip(ys, ww)]) @ R.T + p; UV = np.stack([[(y / 1.6 + k * .37, s * .1 + k * .13) for s in (-.5, .5)] for y in ys]); M.grid("wood", P, UV, np.array(c) * t)
    for y in (.04, h - .04): M.lathe(m, [(0, y), (f(y) * .96, y), (f(y) * .96, y + .012), (0, y + .012)], p, R, 16)
    for y in (.08, .28, .67, .87): M.ring("iron", p + R @ np.array([0, y * h, 0]), f(y * h) + .012, .05, .016, R, 24)
def crate(M, p, s=.8, yaw=0, m="pale"):
    R = rot(0, yaw, 0); q = np.asarray(p, float) + np.array([0, s/2, 0]); w = s / 5
    for ax in range(3):
        for sg in (-1, 1):
            for k in range(5): d = [s * .97] * 3; d[ax] = .025; a, b = [i for i in range(3) if i != ax]; d[b] = w * .95; o = np.zeros(3); o[ax] = sg * (s/2 - .03); o[b] = (k - 2) * w; M.box(m, d, q + R @ o, R, bevel=.006)
    for x in (-1, 1):
        for z in (-1, 1): M.box("oak", (.07, s, .07), q + R @ np.array([x * (s/2 - .02), 0, z * (s/2 - .02)]), R)
    for x in (-1, 1):
        for y in (-1, 1): M.box("oak", (.07, .07, s), q + R @ np.array([x * (s/2 - .02), y * (s/2 - .02), 0]), R); M.box("oak", (s, .07, .07), q + R @ np.array([0, y * (s/2 - .02), x * (s/2 - .02)]), R)
def masonry(M, x0, x1, y0, y1, z, d=.5, m="stone", h=.30, w=.62, hole=None, mortar=True, R=None, o=(0, 0, 0)):
    """A wall of separate stones, facing z."""
    S, Pp = [], []; y = y0; r = 0; R = np.eye(3) if R is None else R; o = np.asarray(o, float)
    while y < y1 - .05:
        hh = min(h * rng.uniform(.85, 1.15), y1 - y); x = x0 - rng.uniform(0, w * .5)
        while x < x1:
            ww = w * rng.uniform(.6, 1.3); a, b = max(x, x0), min(x + ww, x1); x += ww
            if b - a < .06 or (hole and hole((a + b) / 2, y + hh / 2)): continue
            S.append((b - a - .018, hh - .018, d + rng.uniform(-.03, .05))); Pp.append(((a + b) / 2, y + hh / 2, z))
        y += hh
    M.box(m, S, np.array(Pp) @ R.T + o, R, bevel=.03, jitter=.012, var=.17)
    if mortar and not hole: M.box("darkstone" if m != "brick" else "darkstone", (x1 - x0 - .06, y1 - y0 - .06, d - .06), R @ np.array([(x0 + x1) / 2, (y0 + y1) / 2, z]) + o, R)
def round_wall(M, c, r, y0, y1, m="stone", h=.34, w=.6, taper=0., hole=None):
    y = y0; S, Pp, Rr = [], [], []
    while y < y1 - .04:
        hh = min(h * rng.uniform(.88, 1.12), y1 - y); q = r - taper * (y - y0); n = max(8, round(2 * math.pi * q / w)); a0 = rng.random() * 6.28
        for k in range(n):
            a = a0 + k * 2 * math.pi / n
            if hole and hole(a % (2 * math.pi), y): continue
            S.append((2 * math.pi * q / n - .015, hh - .015, .34 + rng.uniform(-.03, .04))); Pp.append((c[0] + math.cos(a) * (q - .15), c[1] + y + hh/2, c[2] + math.sin(a) * (q - .15))); Rr.append(rot(0, -a - math.pi / 2, 0))
        y += hh
    M.box(m, S, Pp, np.stack(Rr), bevel=.03, jitter=.012, var=.17); M.lathe("darkstone", [(r - .08, y0), (r - .08 - taper * (y1 - y0), y1), (0, y1)], c, n=24) if not hole else None
def shingles(M, a, b, down, L, m="shingle", w=.24, row=.27):
    """Covers a slope: ridge from a to b, `down` is the unit direction of the slope."""
    q_ = ST["shingle"]; w, row = w * q_, row * q_; a, b, down = (np.asarray(v, float) for v in (a, b, down)); u = b - a; W = np.linalg.norm(u); u /= W; n = np.cross(u, down); n = n if n[1] > 0 else -n; S, Pp, Rr = [], [], []
    for r in range(int(L / row) + 1):
        x = -rng.uniform(0, w)
        while x < W:
            ww = w * rng.uniform(.7, 1.25); c = x + ww / 2; x += ww
            if not -.05 < c < W + .05: continue
            tl = rng.uniform(-.03, .03); dd = down * math.cos(.10 + tl) + n * math.sin(.10 + tl) * -1 + 0 * n; dd = down * math.cos(.09) - n * -.0 ; q = np.stack([dd, np.cross(u, dd) * (1 if np.cross(u, dd)[1] > 0 else -1), u], 1); q[:, 2] = np.cross(q[:, 0], q[:, 1])
            S.append((row * 1.75, .028 * q_ ** 1.3, ww - .012)); Pp.append(a + u * c + down * (r * row + row * .55 + rng.uniform(-.025, .025)) + n * (.05 + rng.uniform(0, .018))); lift = rot(0, 0, .075 + tl * .5); Rr.append(q @ lift)
    M.box(m, S, Pp, np.stack(Rr), bevel=.010 * q_, jitter=.006 * (q_ - 1), var=.20)
def belt(M, a, b, goods, w=1.0, feet=True):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; R = along(d); side = R[:, 2]; up = R[:, 1]
    for s in (-1, 1): M.box("oak", (L, .24, .09), (a + b) / 2 + side * s * (w/2 + .10) + up * .03, R); [M.box("iron", (.10, .27, .11), a + d * t + side * s * (w/2 + .10) + up * .03, R, bevel=.006) for t in np.arange(.15, L, 1.6)]
    n = int(L / .3)
    for i in range(n): c = a + d * (i + .5) * L / n - up * .075; M.rod("pale", c - side * w/2, c + side * w/2, .058, 10); [bolt(M, c + side * s * (w/2 + .145), along(side * s) @ np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.]]), .04) for s in (-1, 1)]
    k = int(L / .12) + 2; t = np.linspace(0, 1, k); sag = -.012 * np.abs(np.sin(t * n * math.pi)); P = np.stack([[a + (b - a) * q + side * s * w * .47 + up * (.0 + g) for s in np.linspace(-1, 1, 4)] for q, g in zip(t, sag)]); UV = np.stack([[(q * L / .8, s * w * .5 / .8) for s in np.linspace(-1, 1, 4)] for q in t]); M.grid("leather", P, UV, (1.5, 1.4, 1.3), flip=True)
    for q in np.arange(.4, L, .8): [bolt(M, a + d * q + side * s * w * .38 + up * .0, R, .02) for s in (-1, 1)]
    if feet:
        for q in np.arange(.5, L, 2.2):
            c = a + d * q
            for s in (-1, 1): f = c + side * s * (w/2 + .10); M.beam("oak", (f[0] + side[0] * s * .16, 0, f[2] + side[2] * s * .16), (f[0], f[1] - .05, f[2]), .15)
            if c[1] > .7: M.beam("dark", c + side * (w/2 + .2) - [0, c[1] * .55, 0], c - side * (w/2 + .2) - [0, c[1] * .55, 0], .10)
            if c[1] > 1.8: M.beam("dark", c + side * (w/2 + .15) - [0, c[1] * .5, 0], c - side * (w/2 + .12) - [0, .3, 0], .08)
    q = .45
    while goods and q < L - .3: goods(M, a + d * q + up * .02, R); q += rng.uniform(.75, .95)
def g_ore(M, p, R): n = 7; M.box("ore", rng.uniform(.14, .30, (n, 3)), p + np.stack([rng.uniform(-.28, .28, n), rng.uniform(.08, .22, n), rng.uniform(-.3, .3, n)], 1), np.stack([rot(*rng.uniform(0, 3, 3)) for _ in range(n)]), bevel=.05, jitter=.03, var=.3)
def g_coal(M, p, R): n = 8; M.box("coal", rng.uniform(.12, .26, (n, 3)), p + np.stack([rng.uniform(-.28, .28, n), rng.uniform(.07, .2, n), rng.uniform(-.3, .3, n)], 1), np.stack([rot(*rng.uniform(0, 3, 3)) for _ in range(n)]), bevel=.04, jitter=.03, var=.3)
def g_bars(M, p, R): [M.box("steel", (.62, .09, .13), p + R @ np.array([0, .05 + .1 * (k > 2), (k % 3 - 1) * .17 + .05 * (k > 2)]), R, bevel=.025) for k in range(5)]
def g_gear(M, p, R): M.add(gear(.27, .09, 14, "brass", 4, False, .05), p + np.array([0, .06, 0]), rot(0, rng.uniform(0, 3), 0))
def g_plank(M, p, R): [M.box("pale", (.70, .045, .16), p + R @ np.array([rng.uniform(-.02, .02), .03 + .05 * (k // 4), (k % 4 - 1.5) * .175]), R, bevel=.006) for k in range(12)]
def chain(M, a, b, r=.035):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); n = int(L / (r * 3.2)); R = along(b - a); th = np.linspace(0, 2 * np.pi, 13)
    for i in range(n): q = np.stack([np.cos(th) * r * 2.1, np.sin(th) * r * 1.1, 0 * th], 1) @ (rot(math.pi / 2 * (i % 2)).T) @ R.T; M.tube("iron", a + (b - a) * (i + .5) / n + q, r * .38, 6)
def lantern(M, p): p = np.asarray(p, float); M.lathe("iron", [(0, .30), (.05, .29), (.12, .22), (.12, .20), (0, .20)], p, n=8); M.lathe("iron", [(0, -.02), (.12, -.02), (.12, .02), (0, .02)], p, n=8); [M.rod("iron", p + [.1 * math.cos(a), 0, .1 * math.sin(a)], p + [.1 * math.cos(a), .21, .1 * math.sin(a)], .009, 6) for a in np.arange(4) * math.pi / 2 + .78]; M.lathe("glow", [(.06, .03), (.075, .10), (.06, .19)], p, n=8) if "glow" in BASE else None
BASE["glow"] = ("glow", (1, 1, 1))
def cloth(M, tex, w, h, p, R=None, wave=.06, nx=14, ny=24, seed=0):
    R = np.eye(3) if R is None else R; v, u = np.meshgrid(np.linspace(0, 1, ny), np.linspace(0, 1, nx), indexing="ij"); z = wave * np.sin(u * 9 + v * 3 + seed) * (.25 + v) + wave * .6 * np.sin(v * 7 + seed * 2); P = np.stack([(u - .5) * w * (1 - .04 * v), -v * h, z], 2) @ R.T + np.asarray(p, float); UV = np.stack([u, v], 2); c = (.42, .06, .06) if tex == "cloth" else (.5, .5, .5); M.grid(tex, P, UV, c); M.grid(tex, P, UV, c, flip=True)
def knight(helm="great", color="red", metal="steel", weapon="halberd", shoulders="round"):
    M = Mesh(); L = M.lathe; up = lambda a, b: along(np.subtract(b, a)) @ np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.]])
    for s in (-1, 1):
        x = s * .115; M.tube("mail", [(x, .92, 0), (x * 1.15, .52, .02), (x * 1.25, .12, 0)], [.10, .075, .055]); L(metal, [(.052, 0), (.075, .22), (.082, .34), (.066, .40)], (x * 1.23, .10, .0), n=16, smooth=True); L(metal, [(0, .09), (.05, .075), (.082, .02), (.086, -.03), (.07, -.06)], (x * 1.17, .50, .035), up((0, 0, 0), (0, .25, 1)), 16, smooth=True); L(metal, [(.07, 0), (.10, .22), (.104, .30)], (x * 1.1, .57, 0), n=16, smooth=True)
        M.box("leather", (.10, .09, .27), (x * 1.25, .05, .05), bevel=.035); M.box(metal, (.095, .05, .17), (x * 1.25, .10, .09), rot(.25), bevel=.025)
    L("mail", [(.215, .62), (.18, .92), (.16, 1.0)], n=28, squash=(1, .72), smooth=True); L(metal, [(.15, .98), (.165, 1.06), (.205, 1.22), (.215, 1.34), (.19, 1.44), (.10, 1.50), (.085, 1.53)], n=32, squash=(1, .74), smooth=True); L("leather", [(.166, .97), (.178, .97), (.178, 1.03), (.166, 1.03)], n=28, squash=(1, .76)); M.box("brass", (.07, .07, .02), (0, 1.0, .135))
    for sg in (-1, 1):
        v, u = np.meshgrid(np.linspace(0, 1, 14), np.linspace(-1, 1, 11), indexing="ij"); wd = np.where(v < .55, .125 + .03 * np.sin(v * 3.1), .15 + .05 * (v - .55)); y = 1.45 - v * .87; bulge = np.interp(y, [.55, .98, 1.22, 1.36, 1.46], [.185, .142, .168, .165, .12]); z = sg * (bulge * np.sqrt(1 - (u * .62) ** 2) + .012 + .012 * np.sin(u * 7) * v); P = np.stack([u * wd, y, z], 2); M.grid({"red": "ban0", "blue": "ban1", "green": "ban2"}[color], P, np.stack([(u * sg + 1) / 2, v * .92 + .02], 2), flip=sg > 0); M.grid({"red": "ban0", "blue": "ban1", "green": "ban2"}[color], P - [0, 0, sg * .006], np.stack([(u + 1) / 2, v], 2), flip=sg < 0)
    hands = {-1: (-.40, 1.02, .16), 1: (.37, 1.12, .20)} if weapon else {-1: (-.31, .86, .04), 1: (.31, .86, .04)}
    for s in (-1, 1):
        sh, h = np.array([s * .225, 1.38, 0]), np.array(hands[s]); el = (sh + h) / 2 + [s * .07, -.09, -.05]; M.tube("mail", [sh, (sh + el) / 2 + [s * .01, 0, 0], el], [.075, .066, .055]); M.tube("mail", [el, h], [.052, .04]); L(metal, [(.05, 0), (.066, .10), (.058, .22)], el * .15 + h * .85, up(h, el), 14, smooth=True); L(metal, [(0, .07), (.045, .055), (.066, .01), (.06, -.03)], el, up(sh, el * 2 - sh + [s * .2, 0, -.2]), 14, smooth=True)
        if shoulders == "round": [L(metal, [(0, .10), (.06, .088), (.115, .03), (.125, -.03 - .04 * 0)], sh + np.array([s * .02 * k, .02 - .055 * k, 0]), rot(0, 0, -s * (.55 + .22 * k)), 18, smooth=True) for k in range(3)]
        else: L("leather", [(0, .085), (.07, .075), (.12, .01), (.13, -.07)], sh, rot(0, 0, -s * .7), 18, smooth=True); [bolt(M, sh + [s * .1 * math.cos(a), .02, .1 * math.sin(a)], rot(0, 0, -s * 1.2), .014) for a in np.linspace(-1.2, 1.2, 5)]
        M.box("leather", (.075, .10, .085), h, bevel=.03); [M.box(metal, (.08, .022, .05), h + [0, .035 - .025 * k, .025 + .01 * k], bevel=.008) for k in range(3)]
    L("mail", [(.15, 1.47), (.10, 1.54), (.088, 1.60)], n=24, squash=(1, .85), smooth=True)
    if helm == "great":
        L(metal, [(.112, 1.52), (.122, 1.60), (.124, 1.72), (.118, 1.80), (.07, 1.845), (0, 1.85)], n=28, squash=(1, 1.12)); [M.box("void", (.088, .013, .03), (s * .055, 1.715, .128), rot(0, s * .42, 0), bevel=.002) for s in (-1, 1)]; M.box("brass", (.022, .30, .014), (0, 1.67, .141), bevel=.004); M.box("brass", (.20, .02, .014), (0, 1.742, .134), bevel=.004)
        for s in (-1, 1): [M.box("void", (.010, .010, .02), (s * (.03 + .018 * i), 1.64 - .022 * j, .134 - .004 * i), bevel=.001) for i in range(3) for j in range(3)]
        L("brass", [(.127, 1.525), (.127, 1.545), (.120, 1.55)], n=28, squash=(1, 1.12))
    elif helm == "kettle":
        L("mail", [(.10, 1.56), (.108, 1.66), (.105, 1.74)], n=24, smooth=True); L("void", [(.075, 1.62), (.09, 1.68), (.075, 1.74)], (0, 0, .03), n=16, smooth=True); L(metal, [(.20, 1.725), (.202, 1.73), (.125, 1.765), (.122, 1.81), (.08, 1.87), (0, 1.89)], n=32, smooth=False); L("leather", [(.127, 1.768), (.13, 1.768), (.13, 1.79), (.126, 1.79)], n=28)
    else:
        L(metal, [(.108, 1.54), (.115, 1.68), (.112, 1.78), (.07, 1.86), (0, 1.885)], n=28, squash=(1, 1.1), smooth=True); L(metal, [(0, .19), (.02, .185), (.075, .07), (.105, 0)], (0, 1.685, .06), up((0, 0, 0), (0, -.12, 1)), 20, smooth=True); [M.box("void", (.06, .012, .02), (s * .045, 1.735, .128), rot(0, s * .5, 0), bevel=.002) for s in (-1, 1)]
        M.tube(color, [(0, 1.87, -.02), (0, 1.97, -.06), (0, 1.99, -.17), (0, 1.90, -.27), (0, 1.76, -.31)], [.02, .045, .055, .045, .012], 10)
    if weapon == "halberd":
        x, z = hands[1][0], hands[1][2]; M.rod("oak", (x, .02, z), (x, 2.35, z), .019, 10); M.box("steel", (.20, .26, .014), (x + .12, 2.08, z), bevel=.006); M.box("steel", (.16, .05, .014), (x - .09, 2.10, z), rot(0, 0, .3), bevel=.006); L("steel", [(.022, 0), (.03, .08), (.012, .22), (0, .34)], (x, 2.22, z), n=6, squash=(1, .4)); L("iron", [(.026, 1.88), (.026, 2.24)], (x, 0, z), n=10)
    if weapon in ("halberd", "sword"): sword(M, (-.25, 1.0, .02), rot(.35, 0, math.pi + .12), "brass", "leather", scale=.9, sheath=True)
    return M
BASE["red_gem"] = ("gem", (1.3, .05, .06)); BASE["blue_gem"] = ("gem", (.06, .25, 1.4)); BASE["void"] = ("void", (1, 1, 1))
def sword(M, p, R=None, guard="brass", grip="leather", blade="long", pommel="disc", scale=1., sheath=False, gem=None, parts=None):
    """Origin at the guard, blade along +y. `parts` spreads the pieces apart."""
    R = np.eye(3) if R is None else R; p = np.asarray(p, float); e = parts or 0; at = lambda y: p + R @ np.array([0, y * scale, 0]); s = scale; Lb = {"long": .82, "broad": .70, "curved": .74}[blade]; wd = {"long": .027, "broad": .040, "curved": .030}[blade]
    if sheath: M.box("leather", np.array([.07, .78, .03]) * s, at(.42), R, bevel=.012); M.box(guard, np.array([.076, .07, .036]) * s, at(.80), R, bevel=.01)
    else:
        ys = np.linspace(0, 1, 16); w = wd * np.where(ys < .8, 1 - .22 * ys, (1 - .22 * .8) * np.sqrt(np.maximum(0, 1 - ((ys - .8) / .2) ** 1.6))); cx = -.12 * ys ** 2 if blade == "curved" else 0 * ys; t = .0065
        for sg in (-1, 1): prof = [(-1, 0), (-.34, t), (-.22, t * .45), (.22, t * .45), (.34, t), (1, 0)]; P = np.stack([[np.array([cx[i] + a * w[i], ys[i] * Lb + e * 1.0 + .01, sg * b * (1 if ys[i] < .8 else 1 - (ys[i] - .8) * 4)]) for a, b in prof] for i in range(16)]); M.grid("steel", P * s @ R.T + p, np.stack([[(ys[i] * 1.4, a * .1) for a, b in prof] for i in range(16)]), flip=sg < 0)
    g = [[.23, .026, .028], [.09, .034, .036]]; M.box(guard, np.array(g[0]) * s, at(0), R, bevel=.008 * s); M.box(guard, np.array(g[1]) * s, at(0), R, bevel=.01 * s); [M.lathe(guard, [(0, .02), (.014, .014), (.02, 0), (.014, -.014), (0, -.02)], at(0) + R @ np.array([q * .118 * s, 0, 0]), R, 12, smooth=True) for q in (-1, 1)]
    M.lathe(grip, [(.012 * s, 0), (.017 * s, -.06 * s), (.013 * s, -.17 * s)], at(-.015 - e * .75), R, 14, squash=(1, .75), smooth=True); [M.ring(guard if k in (0, 8) else "rope", at(-.018 - .019 * k - e * .75), .0172 * s, .005 * s, .004 * s, R, 14) for k in range(9)]
    q = at(-.215 - e * 1.55); Q = R @ rot(math.pi / 2)
    if pommel == "disc": M.lathe(guard, [(0, .017 * s), (.02 * s, .017 * s), (.033 * s, .009 * s), (.033 * s, -.009 * s), (.02 * s, -.017 * s), (0, -.017 * s)], q, Q, 20)
    else: M.lathe(guard, [(0, .034 * s), (.02 * s, .026 * s), (.031 * s, 0), (.02 * s, -.026 * s), (0, -.034 * s)], q, R, 8)
    if gem: [M.lathe(gem, [(0, .024 * s), (.010 * s, .019 * s), (.013 * s, .015 * s)], q, R @ rot(math.pi / 2 * k), 10) for k in (1, -1)]
