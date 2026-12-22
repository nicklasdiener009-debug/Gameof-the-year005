"""Builds the forge yard in the painted style: one glTF file with a part for everything that moves,
and a plan with lights, belts and movements. Everything comes from our own scripts.

    python3 assets/yard/yard.py FOLDER

x east, y up, z south, in metres from the yard's middle. Second and third UV hold the distance to
the nearest edges of a piece, for the worn edges of the painted material. Shapes: world and look area.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import kit
kit.ST.update(bevel=2.3, heavy=1.25, shingle=1.6)
from guild import arch
from kit import *
from kit import BASE
from gltf import Gltf
OUT = Path(sys.argv[1]); CR = 1.
BASE["iron"] = ("iron", (.50, .52, .58)); BASE.update(paver=("stone", (.44, .42, .40)), oak=("wood", (.50, .50, .51)), pale=("wood", (.66, .66, .64)), dark=("wood", (.30, .29, .29)), shingle=("stone", (.21, .285, .41)), red_shingle=("wood", (.36, .215, .20)), stone=("stone", (.62, .62, .66)), ore=("stone", (.40, .235, .18)), brick=("stone", (.47, .28, .235)), plaster=("plaster", (.82, .78, .70)))
A = np.array; pi = math.pi
G = Gltf(); H = {"lights": [], "fx": [], "belts": [], "moves": {}}
def crook(P):
    """Old buildings lean and sag a little; everything in one place moves together, so joints stay closed."""
    x, y, z = P.T; h = np.clip(y, 0, None); xc, hw = -8.3, 5.3; ins = np.clip(1-((x-xc)/hw)**2, 0, 1)*(z > -12); sag = .30*ins*np.clip((h-3.4)/3, 0, 1)*np.clip((8.2-h)/1, 0, 1)
    top = np.clip(h-9.6, 0, None); tw = np.sin(x*.7+1)*(z < -14)
    return np.stack([x+CR*(.10*np.sin(h*.55+z*.3)*np.clip(h/4, 0, 1)+.022*top**2*np.sign(tw)*(z < -14)+.05*np.clip(h-6, 0, None)**1.5*(z > -12)*(np.abs(x-xc) < 2)*(np.abs(z+4.4) < 1.8)), y-CR*sag+CR*.16*top*(z < -14), z+CR*.07*np.sin(h*.6+x*.45)*np.clip(h/4, 0, 1)], 1).astype(np.float32)
def emit(name, M, dirt=.45, tile=9., pos=(0, 0, 0), warp=False):
    """Adds a mesh. A `tile` cuts it in squares, so that only what is in view is drawn."""
    parts = {}
    for m, P, Q, T, U, C, I in M.pack(dirt):
        E = C[:, 3:] if C.shape[1] > 3 else np.full((len(C), 4), 9.); C = C[:, :3]
        if m not in ("water", "glow", "fall"):
            if name in ("forge", "drive"):
                soot = .72*np.exp(-(((P[:, 0]+8.3)/2.3)**2+((P[:, 1]-3.2)/2.6)**2+((P[:, 2]+2.7)/1.9)**2)) + .55*np.exp(-(((P[:, 0]+8.3)/1.5)**2+((P[:, 1]-8.6)/1.1)**2+((P[:, 2]+4.4)/2.)**2))
                C = C*(1-np.clip(soot, 0, .85))[:, None]
            if tile:
                n_ = .5+.5*np.sin(P[:, 0]*1.7+np.sin(P[:, 2]*2.1))*np.sin(P[:, 2]*1.3+P[:, 1]); w_ = np.clip(1-P[:, 1]/(.25+1.1*n_), 0, 1)*(.75 if m == "stone" else .45)*(P[:, 1] > .05); C = C*(1-w_[:, None])+C*A([.55, .72, .38])*w_[:, None]
        P = crook(P) if warp else P
        C = np.c_[np.clip(C / 2, 0, 1), np.ones(len(C))]
        mid = P[I].mean(1); key = np.floor(mid[:, [0, 2]] / tile).astype(int) if tile else np.zeros((len(I), 2), int)
        for k in np.unique(key, axis=0):
            J = I[(key == k).all(1)]; used, J = np.unique(J, return_inverse=True); J = J.reshape(-1, 3)
            parts.setdefault(tuple(k), []).append((m, P[used], Q[used], T[used], U[used], C[used], J, E[used]))
    for k, surfaces in parts.items(): G.node(name if not tile else f"{name}_{k[0]}_{k[1]}".replace("-", "m"), surfaces, pos)
    print(f"{name:14s} {M.tris():8d} triangles in {len(parts)}")
def move(name, M, pos, axis, turns, dirt=None):
    emit(name, M, dirt=dirt, tile=0, pos=[float(v) for v in pos]); H["moves"][name] = {"axis": axis, "turns": turns}
AX = rot(0, 0, -pi/2); AZ = rot(pi/2)          # y-axis -> x ; y-axis -> z
light = lambda p, c, e, r: H["lights"].append({"p": list(map(float, p)), "c": c, "e": e, "r": r})
fx = lambda k, p, s, a=1., c=(1, 1, 1): H["fx"].append({"k": k, "p": list(map(float, p)), "s": s, "a": a})

# ---- forge building: x -13..-3.6, z -8..0
B = Mesh(); X0, X1, Z0, Z1 = -13., -3.6, -8., 0.; ey = 3.9; ry = 7.2; zc = (Z0 + Z1) / 2
masonry(B, X0, X1, 0, 2.6, Z0, .55); B.box("plaster", (X1 - X0, 1.4, .3), ((X0+X1)/2, 3.3, Z0))
sideR = rot(0, pi/2, 0); masonry(B, -Z1, -Z0, 0, 1.15, 0, .5, R=sideR, o=(X0, 0, 0)); masonry(B, -Z1+3.4, -Z0, 0, 1.15, 0, .5, R=sideR, o=(X1, 0, 0))
B.box("plaster", (.22, 2.6, 4.4), (X1, 2.4, Z0+2.3)); B.box("plaster", (.22, 2.6, Z1-Z0), (X0, 2.4, zc))
for z in (Z0+.1, Z0+2.3, Z0+4.5): B.box("oak", (.30, 2.9, .28), (X1, 2.55, z), jitter=.012)
for a, b in (((X1, 1.2, Z0+.2), (X1, 3.8, Z0+2.2)), ((X1, 1.2, Z0+4.4), (X1, 3.8, Z0+2.4))): B.beam("oak", a, b, .28, .20)
posts = (X0+.15, -9.9, -6.7, X1)
for x in posts:
    B.box("stone", (.62, .5, .62), (x, .25, Z1), bevel=.04, jitter=.015); B.box("oak", (.34, ey-.5, .34), (x, (ey+.5)/2, Z1), bevel=.03, jitter=.014)
    B.box("iron", (.37, .09, .37), (x, .75, Z1)); B.box("iron", (.37, .09, .37), (x, 3.1, Z1))
    for s in (-1, 1):
        if X0 < x + s*.9 < X1: q = np.linspace(0, 1, 6); [B.beam("oak", (x + s*(.12+.95*(1-math.cos(u*pi/2))), 2.6+1.15*math.sin(u*pi/2), Z1), (x + s*(.12+.95*(1-math.cos(v*pi/2))), 2.6+1.15*math.sin(v*pi/2), Z1), .2, .2) for u, v in zip(q, q[1:])]
[B.box("oak", ((X1-X0+.8)/8+.02,  .34, .34), ((X0+X1)/2+(k-3.5)*(X1-X0+.8)/8,  ey, Z1)) for k in range(8)]; B.box("oak", (X1-X0+.8, .3, .3), ((X0+X1)/2, ey, Z0), bevel=.03)
for x in np.linspace(X0, X1, 5):
    B.box("oak", (.26, .30, Z1-Z0+1.), (x, ey+.2, zc)); B.box("oak", (.24, ry-ey-.3, .24), (x, (ry+ey)/2, zc))
    for s in (-1, 1): B.beam("oak", (x, ey-.12, zc+s*4.7), (x, ry-.26, zc), .2, .24); B.beam("oak", (x, ey+.5, zc+s*.2), (x, ey+1.5, zc+s*2.3), .15)
for s in (-1, 1):
    d = A([0, -(ry-ey), s*4.75]); L = np.linalg.norm(d); d /= L; a, b = (X0-.6, ry+.18, zc), (X1+.6, ry+.18, zc)
    c_ = A([(X0+X1)/2, ry+.14, zc]); [B.beam("dark", c_+A([o, -.12, 0]), c_+A([o, -.12, 0])+d*L, (X1-X0+1.15)/12+.01, .06) for o in ((np.arange(12)+.5)/12-.5)*(X1-X0+1.15)]; shingles(B, a, b, d, L+.2, "shingle")
[B.box("oak", ((X1-X0+1.3)/8+.02,  .16, .30), ((X0+X1)/2+(k-3.5)*(X1-X0+1.3)/8,  ry+.30, zc)) for k in range(8)]
masonry_gable = [B.box("plaster", (.18, .42, 2*4.3*(1-(k+1.0)/7.6)), (X1-.05, ey+.35+k*.44, zc)) for k in range(7)]
for k in range(1, 6): B.beam("oak", (X1+.08, ey+.2, zc+(k-3)*1.35), (X1+.08, ey+.2+(ry-ey-.3)*(1-abs(k-3)*1.35/4.6), zc+(k-3)*1.35), .2, .16)
B.box("oak", (.2, .24, 9), (X1+.08, ey+.2, zc))
# furnace, tapered brick with bands
F = (-8.3, 0, -4.4); round_wall(B, F, 1.75, 0, .7, "stone", w=.55)
mouth = lambda a, y: abs((a - pi/2 + pi) % (2*pi) - pi) < .40 and y < 1.62
round_wall(B, F, 1.6, .7, 5.2, "brick", h=.20, w=.42, taper=.14, hole=mouth); B.lathe("darkstone", [(1.2, 1.9), (.8, 5.2), (.5, 5.2)], F, n=24); B.lathe("darkstone", [(1.0, .7), (1.0, 2)], F, n=20, arc=2*pi)
round_wall(B, F, 1.02, 5.2, 8.5, "brick", h=.20, w=.40, taper=.05); round_wall(B, F, .98, 8.5, 8.85, "stone", h=.35, w=.5)
for y, r in ((2.15, 1.41), (3.1, 1.28), (4.2, 1.13), (7.5, .93), (8.2, .90)): B.ring("iron", (F[0], y, F[2]), r+.02, .12, .05, n=40); [bolt(B, (F[0]+(r+.02)*math.cos(a), y, F[2]+(r+.02)*math.sin(a)), along((math.cos(a), 0, math.sin(a))) @ A([[0,1,0],[1,0,0],[0,0,-1.]]), .035) for a in np.arange(16)*pi/8]
arch(B, "stone", 1.5, 1.15, 0, (F[0], 1.28, F[2]+1.45), .5, .30, n=6, legs=False, key="iron")
for s in (-1, 1): [B.box("stone", (.3, .3, .5), (F[0]+s*.74, .85+.3*k, F[2]+1.45), bevel=.03) for k in range(2)]
B.box("iron", (1.5, .08, .55), (F[0], .72, F[2]+1.75)); B.lathe("glow", [(0, .72), (.62, .74), (.55, .95), (.3, 1.12), (0, 1.18)], (F[0], 0, F[2]+.85), n=14); B.box("glow", (1.1, 1.0, .05), (F[0], 1.25, F[2]+.55))
for _ in range(16): B.box("coal", rng.uniform(.12, .22, 3), (F[0]+rng.uniform(-.6, .6), .82+rng.uniform(0, .10), F[2]+1.35+rng.uniform(-.1, .35)), rot(*rng.uniform(0, 3, 3)), bevel=.04, jitter=.02)
light((F[0], 1.35, F[2]+2.2), [1, .42, .12], 9, 9); light((F[0], 1.6, F[2]+3.6), [1, .5, .2], 3, 7); fx("flame", (F[0]-.15, 1.35, F[2]+1.3), .95); fx("flame", (F[0]+.25, 1.25, F[2]+1.4), .7)
[fx("smoke", (F[0]+.25*k+.05*k*k, 9.1+.8*k, F[2]-.1*k), 1.3+.62*k, .85*(1-k/9)) for k in range(9)]
# bellows driven by a rod
bx = -5.75; B.box("oak", (1.5, .08, 1.05), (bx, 1.0, -4.4)); B.beam("oak", (bx-.7, 1.12, -4.4), (bx+.75, 1.85, -4.4), 1.05, .08)
for k in range(7): u = k/6; B.beam("hide", (bx-.66, 1.08+.03*k, -4.4), (bx+.66-.05*(k%2), 1.06+u*.68, -4.4), .98-.1*(k%2), .05)
B.rod("iron", (bx-.75, 1.05, -4.4), (bx-1.4, 1.0, -4.4), .07); [B.box("oak", (.16, 1, .16), (bx+q, .5, -4.4+s*.45)) for q in (-.6, .6) for s in (-1, 1)]; B.rod("iron", (bx+.65, 1.85, -4.4), (bx+.65, 4.6, -4.4), .035)
# anvil, tools, quench tub
B.lathe("dark", [(.34, 0), (.31, .55), (0, .55)], (-10.6, 0, -1.6), n=20); B.box("iron", (.42, .12, .26), (-10.6, .61, -1.6)); B.box("iron", (.26, .14, .17), (-10.6, .74, -1.6)); B.box("steel", (.62, .15, .22), (-10.6, .88, -1.6), bevel=.02); B.lathe("steel", [(.10, 0), (.07, .2), (0, .42)], (-10.29, .89, -1.6), AX, 16, smooth=True)
B.box("glow", (.40, .04, .05), (-10.55, .98, -1.6)); light((-10.5, 1.3, -1.4), [1, .5, .15], 1.2, 3); barrel(B, (-11.8, 0, -1.2), .7, .42)
for k, x in enumerate(np.arange(-5.9, -4.0, .33)): B.rod("pale", (x, 1.9, Z0+.42), (x, 2.7, Z0+.42), .02, 8); B.box("iron", (.18, .12, .08) if k % 2 else (.05, .30, .05), (x, 2.75, Z0+.42))
emit("forge", B, warp=True)

# ---- drive: shaft along x at y=4.75,z=-2.2... wheel at x=9.6
D = Mesh(); sy, sz = 4.6, -4.4; wx = 9.4
def bearing(M, x, y=sy, z=sz, ground=True):
    if ground:
        for s in (-1, 1): M.beam("oak", (x, 0, z+s*1.0), (x, y-.2, z+s*.22), .24); 
        M.box("oak", (.26, .24, 1.5), (x, y*.42, z)); M.box("stone", (.6, .3, .55), [(x, .1, z-1.05), (x, .1, z+1.05)], bevel=.04)
    M.box("iron", (.26, .20, .62), (x, y-.22, z)); M.lathe("brass", [(.15, -.14), (.24, -.14), (.24, .14), (.15, .14)], (x, y, z), AX, 20); [bolt(M, (x, y-.10, z+s*.26), None, .04) for s in (-1, 1)]
S1 = Mesh(); S1.rod("oak", (-5.4, 0, 0), (wx+1.0, 0, 0), .15, 16)
for x in np.arange(-4.6, wx, 1.3): S1.ring("iron", (x, 0, 0), .17, .09, .03, AX, 20)
for x in (-2.6, 2.4, 6.4): bearing(D, x)
S1.add(gear(.95, .24, 26), (-5.1, 0, 0), AX)
# big gear + pinions up front
S1.add(gear(1.5, .30, 44, spokes=8), (4.3, 0, 0), AX); S2 = Mesh(); S2.add(gear(.62, .34, 18, "oak", 4), (0, 0, 0), AX @ rot(0, .1, 0)); S2.rod("iron", (-1.3, 0, 0), (1.3, 0, 0), .085, 14); move("pinion", S2, (4.3, sy-2.29, sz), "x", -44/18)
for x in (3.2, 5.4): D.box("oak", (.28, sy-2.4, .5), (x, (sy-2.5)/2, sz)); D.lathe("brass", [(.09, -.16), (.17, -.16), (.17, .16), (.09, .16)], (x, sy-2.29, sz), AX, 18)
# crown gear pair turning the drive toward the viewer (axis z)
S1.add(gear(1.05, .24, 30, spokes=6), (.6, 0, 0), AX); S3 = Mesh(); S3.add(gear(1.25, .24, 36, spokes=6), (0, 0, sz+1.25+.2), AZ @ rot(0, .04, 0)); S3.rod("oak", (0, 0, sz+.7), (0, 0, -.1), .13, 16)
for z in (-2.45, -.35):
    for s in (-1, 1): D.box("oak", (.26, sy+.35, .26), (-.4+s*.95, (sy+.35)/2, z), jitter=.012); D.box("stone", (.55, .3, .55), (-.4+s*.95, .1, z), bevel=.04)
    D.box("oak", (2.5, .28, .26), (-.4, sy-.32, z)); D.lathe("brass", [(.13, -.14), (.24, -.14), (.24, .14), (.13, .14)], (-.4, sy, z), AZ, 20); D.box("oak", (2.7, .26, .24), (-.4, sy+.45, z))
S3.add(gear(.8, .26, 24, spokes=5), (0, 0, -.05), AZ); move("cross_shaft", S3, (-.4, sy, 0), "z", 30/36)
# trip hammer: cam wheel below
cy = sy-.8-.55-.13; S4 = Mesh(); S4.add(gear(.5, .26, 15, spokes=4), (0, 0, -.05), rot(0, 0, .2) @ AZ)
S4.rod("iron", (0, 0, -1.2), (0, 0, 1.25), .09, 14); S4.lathe("oak", [(0, -.2), (.34, -.2), (.34, .2), (0, .2)], (0, 0, .72), AZ, 24); [S4.ring("iron", (0, 0, .72+s*.15), .36, .05, .03, AZ, 24) for s in (-1, 1)]
for a in np.arange(4)*pi/2+.35: S4.box("iron", (.36, .16, .22), (math.cos(a)*.42, math.sin(a)*.42, .72), rot(0, 0, a), bevel=.03)
move("camshaft", S4, (-.4, cy, 0), "z", -30/36*24/15)
hx, hz = 1.9, .72; ha = .16; piv = A([.95, 1.62, hz])
D.box("oak", (.3, 2.3, .28), [(.95, 1.15, hz-.42), (.95, 1.15, hz+.42)], jitter=.01); D.rod("iron", (.95, 1.62, hz-.62), (.95, 1.62, hz+.62), .07); D.box("oak", (.32, .26, 1.3), (.95, 2.35, hz)); D.beam("oak", (.95, .1, hz-1.3), (.95, 1.9, hz-.5), .2); D.beam("oak", (.95, .1, hz+1.3), (.95, 1.9, hz+.5), .2)
S5 = Mesh(); piv0, piv, ha = piv, A([0., 0, 0]), 0.
d = A([math.cos(ha), math.sin(ha), 0]); S5.beam("oak", piv-d*1.25, piv+d*2.1, .24, .28, bevel=.03); [S5.box("iron", (.10, .33, .29), piv+d*q, along(d)) for q in (-1.15, -.3, .3, 1.0, 1.55)]
hp = piv+d*2.0; HR = along(d); S5.box("steel", (.44, .95, .46), hp-HR[:, 1]*.22, HR, bevel=.04); S5.box("iron", (.50, .10, .52), hp+HR[:, 1]*.05, HR)
move("hammer", S5, piv0, "z", 0, dirt=.15); hp = piv0 + A([math.cos(.16), math.sin(.16), 0])*2.0
ax_ = hp[0]+.12; D.lathe("dark", [(.55, 0), (.52, .62), (0, .62)], (ax_, 0, hz), n=22); [D.ring("iron", (ax_, y, hz), .56, .09, .03, n=28) for y in (.15, .5)]; D.box("steel", (.62, .36, .50), (ax_, .80, hz), bevel=.04); D.box("glow", (.46, .10, .12), (ax_, 1.03, hz), bevel=.02); light((ax_+.2, 1.5, hz+.6), [1, .48, .15], 3.2, 5); fx("spark", (ax_, 1.12, hz), 1.1)
# bellows crank from the end of the shaft, chain hoist
D.ring("iron", (-5.45, sy, sz), .34, .08, .3, AX); chain(D, (-1.9, sy+.3, -.35), (-1.9, 1.9, -.35)); D.tube("iron", [(-1.9, 1.9, -.35), (-1.9, 1.78, -.35), (-1.82, 1.66, -.35), (-1.9, 1.57, -.35), (-2.0, 1.63, -.35)], .025); D.box("oak", (1.4, .2, .2), (-1.6, sy+.45, -.35))
# ---- water wheel
wr, wy = 3.15, 2.55; W = Mesh()
for s in (-1, 1):
    W.lathe("oak", [(wr-.34, -.05), (wr, -.05), (wr, .05), (wr-.34, .05), (wr-.34, -.05)], (0, s*.62, 0), n=56); W.ring("iron", (0, s*.69, 0), wr-.02, .035, .07, n=56); W.ring("iron", (0, s*.69, 0), wr-.27, .035, .05, n=56)
    for a in np.arange(8)*pi/4: W.box("oak", (wr-.5, .12, .20), (math.cos(a)*(wr/2), s*.62, math.sin(a)*(wr/2)), rot(0, -a, 0)); W.box("iron", (.4, .03, .24), (math.cos(a)*(wr-.42), s*.70, math.sin(a)*(wr-.42)), rot(0, -a, 0)); bolt(W, (math.cos(a)*(wr-.42), s*.72, math.sin(a)*(wr-.42)), None if s > 0 else rot(pi), .04)
    W.lathe("iron", [(.15, -.1), (.46, -.1), (.46, .1), (.15, .1)], (0, s*.64, 0), n=28)
W.lathe("oak", [(wr-.36, -.6), (wr-.36, .6)], n=56); W.lathe("dark", [(wr-.40, .6), (wr-.40, -.6)], n=56)
for a in np.arange(28)*2*pi/28: W.box("pale", (.46, 1.20, .045), (math.cos(a)*(wr-.15), 0, math.sin(a)*(wr-.15)), rot(0, -a+.55, 0), bevel=.008)
for a in np.arange(8)*pi/4+pi/8: W.beam("dark", (math.cos(a)*.5, -.6, math.sin(a)*.5), (math.cos(a)*(wr-.4), .6, math.sin(a)*(wr-.4)), .09)
S6 = Mesh(); S6.add(W, (0, 0, 0), AX); S6.add(gear(1.35, .26, 40, spokes=6), (-1.45, 0, 0), AX); S6.rod("oak", (-1.9, 0, 0), (1.5, 0, 0), .19, 18); move("mill", S6, (wx, wy, sz), "x", -16/40)
S1.add(gear(.55, .26, 16, spokes=4), (wx-1.45, -.02, 0), AX @ rot(0, .18, 0)); move("main_shaft", S1, (0, sy, sz), "x", 1)
for x in (wx-2.0, wx+1.45): masonry(D, x-.45, x+.45, -.6, wy-.32, sz, .9, h=.34); D.box("oak", (.8, .2, .9), (x, wy-.24, sz)); D.lathe("brass", [(.19, -.2), (.33, -.2), (.33, .2), (.19, .2)], (x, wy, sz), AX, 22)
# flume
fy = wy+wr+.18; q0, q1 = sz-9.5, sz-.3
D.box("oak", (1.3, .09, q1-q0), (wx, fy, (q0+q1)/2)); [D.box("oak", (.09, .52, q1-q0), (wx+s*.65, fy+.2, (q0+q1)/2)) for s in (-1, 1)]; [D.box("oak", (1.6, .12, .14), (wx, fy+.5, z)) for z in np.arange(q0+.3, q1, 1.4)]; [D.box("oak", (.10, .7, .13), (wx+s*.74, fy+.2, z)) for s in (-1, 1) for z in np.arange(q0+.3, q1, 1.4)]
for z in np.arange(sz-9, sz-3.4, 2.7): [D.beam("oak", (wx+s*1.1, -.4, z), (wx+s*.6, fy, z), .22) for s in (-1, 1)]; D.beam("oak", (wx-1, 1.2, z), (wx+.75, fy-.6, z), .14); D.box("oak", (2.0, .2, .22), (wx, fy-.14, z))
Q = Mesh()
v, u = np.meshgrid(np.linspace(q0, q1, 30), np.linspace(-.6, .6, 6), indexing="ij"); Q.grid("water", np.stack([wx+u, fy+.27+0*u, v], 2), np.stack([u/3, v/3], 2))
for k in range(17):
    c0 = rng.uniform(-.54, .54); hw_ = rng.uniform(.05, .15); a0, a1 = rng.uniform(0, .25), rng.uniform(.65, 1.); u, t = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(a0, a1, 14)); g_ = np.sin(np.pi*(t-a0)/(a1-a0+.02))**.5
    Q.grid("fall", np.stack([wx+c0+u*hw_*g_, fy+.27-1.45*t**2-.05*t+.02*(1-u*u), q1+(.90+.02*k/4)*t+.05*(1-u*u)*g_], 2), np.stack([u*.2+k*.3, t*.9+k*.17], 2), np.array([1., 1.05, 1.08])*rng.uniform(.75, 1.1))
fx("mist", (wx-.1, fy-.85, q1+1.1), 1.2, .5); fx("mist", (wx-.4, .1, sz+3), 2.4, .5); fx("mist", (wx-.3, .2, sz+1.6), 2.0, .4)
emit("water", Q, dirt=None)
emit("drive", D)

# ---- belts: the goods on them move, so they are not in the mesh
K = Mesh()
def run(goods, *points, **more):
    for a, b in zip(points, points[1:]): belt(K, a, b, None, **more)
    H["belts"].append({"goods": goods, "points": [list(map(float, p)) for p in points]})
def g_bloom(M, p, R): M.box("glow", (.46, .17, .24), p+R@A([0, .09, 0]), R, bevel=.03); M.box("coal", (.30, .03, .20), p+R@A([.03, .185, 0]), R, bevel=.01)
# Ore into the furnace, glowing iron from the furnace to the hammer, bars away from it.
run("ore", (16., 1., 5.4), (-2.45, 1., 5.4)); run("ore", (-3.2, 1., 4.75), (-8.2, 1., -1.6))
run("bloom", (-6.75, 1., -2.55), (-4.55, 1., 1.75), w=.8); run("bloom", (-4., 1., 2.35), (2.35, 1., 2.35), w=.8)
run("bars", (3.2, 1.1, .72), (6.6, 1.1, .72), (16.5, 5.6, 2.6)); run("gears", (-11.6, .95, 8.6), (-6.4, .95, 6.4))
K.box("oak", (1.5, .3, 1.5), (-3.0, .85, 5.35)); K.lathe("iron", [(0, 0), (.62, 0), (.62, .06), (0, .06)], (-3.0, 1.0, 5.35), n=32)
K.box("oak", (1.1, .3, 1.1), (-4.4, .85, 2.3)); K.lathe("iron", [(0, 0), (.5, 0), (.5, .06), (0, .06)], (-4.4, 1.0, 2.3), n=28); K.box("oak", (.9, .3, .9), (2.75, .85, 2.35)); K.box("iron", (.8, .05, 1.1), (2.95, 1.0, 1.75))
[light(p, [1, .45, .14], 1.3, 3.2) for p in ((-5.6, 1.5, -.4), (-2.6, 1.5, 2.4), (.6, 1.5, 2.4))]; arch(K, "stone", 1.0, .75, .55, (-7.05, .55, -3.15), .35, .22, rot(0, .47, 0), n=5)
emit("belts", K)
for name, make in (("ore", g_ore), ("bars", g_bars), ("gears", g_gear), ("bloom", g_bloom)):
    for k in range(3 if name == "ore" else 1): N = Mesh(); make(N, A([0., 0, 0]), np.eye(3)); emit(f"goods_{name}_{k}", N, dirt=None, tile=0)

# ---- props
S = Mesh()
for p in ((-11.9, 0, .9), (-12.6, 0, 1.2), (-12.2, 0, 1.75), (6.2, 0, 7.1), (5.4, 0, 7.5)): barrel(S, p, r=.34*rng.uniform(.95, 1.05))
barrel(S, (-12.25, .97, 1.2), .8, .30); barrel(S, (4.55, .33, 7.35), .95, .34, rot(0, .5, 0) @ AX)
for p, s, y in (((-12.3, 0, 2.0), .95, .1), ((-11.2, 0, 2.3), .85, -.2), ((-12.0, .95, 2.1), .75, .5), ((7.3, 0, 7.3), .85, .3), ((2.8, 0, -7.8), 1., .1), ((3.9, 0, -7.6), .9, .4), ((3.3, 1.0, -7.7), .8, -.3)): crate(S, p, s, y, "pale" if rng.random() < .5 else "oak")
n = 420; a = rng.uniform(0, 2*pi, n); r = 1.55*np.sqrt(rng.random(n)); h = 1.05*(1-(r/1.6)**1.25); S.box("coal", rng.uniform(.10, .30, (n, 3)), np.stack([1.6+r*np.cos(a)*1.25, h*rng.uniform(.75, 1, n), -6.6+r*np.sin(a)*.9], 1), np.stack([rot(*q) for q in rng.uniform(0, 3, (n, 3))]), bevel=.05, jitter=.03, var=.35)
n = 260; a = rng.uniform(0, 2*pi, n); r = 1.2*np.sqrt(rng.random(n)); h = .8*(1-(r/1.25)**1.25); S.box("ore", rng.uniform(.12, .32, (n, 3)), np.stack([11.6+r*np.cos(a), h*rng.uniform(.75, 1, n), 2.2+r*np.sin(a)*.9], 1), np.stack([rot(*q) for q in rng.uniform(0, 3, (n, 3))]), bevel=.05, jitter=.03, var=.35)
for x, z in ((X1, Z1+.35), (-9.9, Z1+.35), (2.4, sz+.6)): p = A([x, 2.75, z]); lantern(S, p); S.beam("iron", (x, 3.12, z-.3), (x, 3.12, z+.02), .03); S.rod("iron", (x, 3.05, z), (x, 3.13, z), .012, 6); light(p+[0, .1, .1], [1, .62, .26], 1.6, 5)
for i in range(16): y = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3][i]; k = [0, 1, 2, 3, 4, 5, 0, 1, 2, 3, 4, 0, 1, 2, 3, 1][i]; S.rod("oak", (-14.8, .2+y*.34, -1.6+k*.4+y*.2), (-14.8-3.2, .2+y*.34, -1.6+k*.4+y*.2), .19, 14)
emit("props", S)

# ---- castle wall behind
C = Mesh(); cz = -18.; gx = 1.
for a, b in ((-26., gx-2.1), (gx+2.1, 26.)):
    masonry(C, a, b, 0, 6.2, cz, .9, h=.42, w=.85); masonry(C, a, b, 6.2, 6.5, cz, 1.2, h=.3, w=.9)
    for x in np.arange(a+.6, b-.3, 1.75): masonry(C, x-.5, x+.5, 6.5, 7.5, cz+.25, .45, h=.33, w=.5)
masonry(C, gx-2.1, gx+2.1, 4.3, 6.5, cz, .9, h=.42, w=.8); [C.box("stone", (.42, .62, 1.05), (gx+2.0*math.cos(a), 2.5+2.0*math.sin(a), cz+.05), rot(0, 0, a-pi/2), bevel=.04) for a in np.linspace(.08, pi-.08, 13)]
for x in np.arange(gx-1.8, gx+1.9, .4): C.box("oak", (.12, 4.4, .12), (x, 2.4+1.0, cz-.2)); 
for y in (1.9, 2.7, 3.5): C.box("iron", (3.9, .10, .14), (gx, y, cz-.15))
for tx in (gx-3.9, gx+3.9, -23., 23.):
    round_wall(C, (tx, 0, cz), 2.0, 0, 9.4, h=.42, w=.8, taper=.02); round_wall(C, (tx, 0, cz), 2.25, 9.4, 9.9, h=.5, w=.8); [C.box("stone", (.75, 1.0, .4), (tx+2.05*math.cos(a), 10.4, cz+2.05*math.sin(a)), rot(0, -a-pi/2, 0), bevel=.04, jitter=.015) for a in np.arange(9)*2*pi/9]
    for a in np.arange(22)*2*pi/22: p = lambda f: A([tx+(2.35*(1-f)+.05)*math.cos(a), 11.2+4.0*f, cz+(2.35*(1-f)+.05)*math.sin(a)]); [C.beam("red_shingle", p(f), p(f+.13), .62*(1-f)+.05, .04) for f in np.linspace(0, .88, 9)]
    C.rod("iron", (tx, 15.0, cz), (tx, 17.4, cz), .04); cloth(C, "cloth", 1.6, .7, (tx+.85, 17.3, cz), None, .15, seed=tx); [C.box("void", (.16, 1.1, .1), (tx, y, cz+2.0-.02*y)) for y in (3.2, 6.6)]
for i, x in enumerate((gx-3.9, gx+3.9)): cloth(C, "ban0", 1.55, 3.1, (x, 8.6, cz+2.25), None, .05, seed=i); C.rod("oak", (x-.95, 8.65, cz+2.22), (x+.95, 8.65, cz+2.22), .05)
for i, x in enumerate((-15.5, -10.2, 11.5, 16.5)): cloth(C, "ban%d" % (1 if i % 2 else 0), 1.3, 2.6, (x, 5.8, cz+.62), None, .05, seed=i+4); C.rod("oak", (x-.8, 5.85, cz+.6), (x+.8, 5.85, cz+.6), .045)
for x in (gx-1.6-.9, gx+1.6+.9): light((x, 3.0, cz+2.4), [1, .55, .2], 4, 7); fx("flame", (x, 3.1, cz+2.3), .55); C.rod("iron", (x, 2.2, cz+2.3), (x, 2.75, cz+2.3), .03); C.lathe("iron", [(.04, 0), (.15, .22)], (x, 2.7, cz+2.3), n=10)
emit("castle", C, warp=True)

# ---- paving, laid on the earth of the world
Y = Mesh(); Pp, Sz, Rr = [], [], []
for gx_ in np.arange(-13, 15, .56):
    for gz_ in np.arange(-15, 12.5, .50):
        px, pz = gx_+rng.uniform(-.02, .02)+.28*(round(gz_/.5) % 2), gz_+rng.uniform(-.018, .018); d = math.hypot(px*.62, (pz+1)*.8)
        if abs(px-wx) < 3.25 and pz < .4 or rng.random() < np.clip((d-6.5)/4.2, .02, 1) and abs(px-1) > 1.9: continue
        Pp.append((px, -.052+rng.uniform(-.006, .006), pz)); Sz.append((rng.uniform(.51, .55), .14, rng.uniform(.45, .49))); Rr.append(rot(rng.uniform(-.012, .012), rng.uniform(-.035, .035), rng.uniform(-.012, .012)))
Y.box("paver", Sz, Pp, np.stack(Rr), bevel=.045, jitter=.016, var=.26); emit("paving", Y, dirt=None, tile=7)
# ---- stone sides of the two wheel channels. The land falls to the bed over 2 m on each side:
# broad slabs lie over that. x of the middle, half width, from north to south
V = Mesh(); SIDES = []
for x, half, north, south in ((wx, 1.55, -17.2, .2), (31.4, 1.85, 23., 41.)):
    for s_ in (-1, 1):
        masonry(V, -south, -north, -.9, .28, 0, .5, R=sideR, o=(x+s_*half, 0, 0), h=.34, w=.7)
        out = 3.2 - half - .25; mid = half + .25 + out/2
        for z in np.arange(north+.5, south, 1.1): V.box("stone", (out, .22, 1.05), (x+s_*mid, -.075+rng.uniform(-.008, .008), z), rot(0, rng.uniform(-.015, .015), 0), bevel=.05, jitter=.02)
        SIDES += [((x+s_*mid-out/2, -1, north), (x+s_*mid+out/2, .03, south)), ((x+s_*half-.25, -1, north), (x+s_*half+.25, .28, south))]
emit("channel", V, dirt=None)

# ---- what the player bumps into: low corner, high corner, in metres
SOLID = [((X0-.3, 0, Z0-.3), (X1+.3, 4, Z0+.3)), ((X0-.3, 0, Z0), (X0+.3, 4, Z1-1.2)), ((X1-.3, 0, Z0), (X1+.3, 4, Z0+4.7))]
SOLID += [((x-.32, 0, Z1-.32), (x+.32, 3.9, Z1+.32)) for x in posts] + [((F[0]-1.6, 0, F[2]-1.6), (F[0]+1.6, 9, F[2]+1.6)), ((-6.6, 0, -5), (-4.9, 1.8, -3.8))]
SOLID += [((-11., 0, -1.9), (-10.2, 1, -1.3)), ((-12.25, 0, -1.65), (-11.35, .7, -.75)), ((-5.1, 0, 1.6), (-3.7, 1.1, 3.0)), ((2.3, 0, 1.2), (3.4, 1.1, 2.8)), ((-4.1, 0, 1.85), (2.4, 1.2, 2.85))]
SOLID += [((-6.75+2.2*k/9-.6, 0, -2.55+4.3*k/9-.3), (-6.75+2.2*k/9+.6, 1.2, -2.55+4.3*k/9+.3)) for k in range(10)]
SOLID += [((x-.15, 0, sz-1.2), (x+.15, sy, sz+1.2)) for x in (-2.6, 2.4, 6.4)] + [((x-.15, 0, sz-.25), (x+.15, sy-2, sz+.25)) for x in (3.2, 5.4)]
SOLID += [((-.4+s_*.95-.2, 0, z-.2), (-.4+s_*.95+.2, 5, z+.2)) for s_ in (-1, 1) for z in (-2.45, -.35)]
SOLID += [((.75, 0, hz-.6), (1.15, 2.5, hz+.6)), ((hp[0]-.45, 0, hz-.58), (hp[0]+.7, 1.0, hz+.58)), ((wx-2.5, -1, sz-3.3), (wx+2., 5.8, sz+3.3))]
SOLID += SIDES
SOLID += [((-3.7, 0, 4.75), (11.8, 1.12, 6.05)), ((3.1, 0, .05), (6.7, 1.2, 1.4))] + [((6.6+k, max(0, .3+.45*k-.4) if k > 4 else 0, .6+.19*k-.7), (7.6+k, 1.7+.45*k, .8+.19*k+.7)) for k in range(10)]
SOLID += [((-3.2-k*.5-.65, 0, 4.75-k*.635-.7), (-3.2-k*.5+.15, 1.12, 4.75-k*.635+.1)) for k in range(10)] + [((-11.6+k*.52-.2, 0, 8.6-k*.22-.75), (-11.6+k*.52+.72, 1.1, 8.6-k*.22+.6)) for k in range(10)]
SOLID += [((-13., 0, .5), (-10.7, 1.7, 2.8)), ((5.0, 0, 6.7), (7.8, .95, 7.9)), ((3.9, 0, 6.9), (5.1, .7, 7.8)), ((2.2, 0, -8.4), (4.4, 1.7, -7.1)), ((.2, 0, -7.6), (3.0, .7, -5.6)), ((10.7, 0, 1.4), (12.5, .55, 3.0)), ((-18.1, 0, -1.9), (-14.7, 1.3, .8))]
SOLID += [((a, 0, cz-.6), (b, 7.4, cz+.6)) for a, b in ((-26, gx-2.1), (gx+2.1, 26))] + [((gx-2.1, 1.0, cz-.4), (gx+2.1, 7, cz+.4))] + [((tx-q, 0, cz-w), (tx+q, 15, cz+w)) for tx in (gx-3.9, gx+3.9, -23., 23.) for q, w in ((2.0, .9), (1.45, 1.45), (.9, 2.0))]
# x east, y up, z north, whole millimetres
(Path(__file__).resolve().parents[2] / "tools/standin/yard/solids.txt").write_text("".join("%d %d %d %d %d %d\n" % tuple(round(v*1000) for v in (a[0], a[1], -b[2], b[0], b[1], -a[2])) for a, b in SOLID))

# ---- fire and smoke for Unreal: loose squares that the material moves. The first coordinate is the corner,
# the second a number of its own for each square. They stand where they will rise, for the size of the whole.
for name, count, high, side in (("fire", 28, 1.6, .5), ("smoke", 22, 8.5, 4.)):
    own = np.repeat((np.arange(count)+.5)/count, 4); corner = np.tile(A([[0., 0], [1, 0], [1, 1], [0, 1]]), (count, 1)); n = 4*count
    P = np.c_[(corner[:, 0]*2-1)*side, own*high+corner[:, 1]*.2, (own-.5)*side]; I = (np.arange(count)[:, None, None]*4+A([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
    G.node("fx_"+name, [(name, P, np.tile([0., 0, 1], (n, 1)), np.tile([1., 0, 0, 1], (n, 1)), corner, np.ones((n, 4)), I, np.c_[own, np.zeros((n, 3))])])

OUT.mkdir(exist_ok=True, parents=True); G.write(OUT / "yard.glb"); (OUT / "yard.json").write_text(json.dumps(H)); print(len(G.blob)/1e6, "MB")
