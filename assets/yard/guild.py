"""The guild's shapes on top of kit.py: pointed arches, tracery, rose windows, spires, orreries, clock faces."""
import json, math, numpy as np
import kit; from kit import *
from kit import BASE
A = np.array; pi = math.pi; AX = rot(0, 0, -pi/2); AZ = rot(pi/2); SIDE = rot(0, pi/2, 0)
BASE.update(oak=("wood", (.66, .60, .56)), pale=("wood", (.86, .78, .68)), dark=("wood", (.36, .31, .29)), black=("wood", (.13, .12, .12)), bark=("wood", (.42, .33, .27)), straw=("cloth", (.62, .47, .22)),
    shingle=("wood", (.36, .37, .40)), slate=("stone", (.16, .21, .30)), red_shingle=("wood", (.58, .31, .25)), stone=("stone", (.74, .72, .70)), white=("stone", (1.35, 1.30, 1.18)), rough=("stone", (.55, .52, .48)), darkstone=("stone", (.30, .30, .32)), night=("stone", (.17, .18, .21)), redrock=("stone", (.62, .33, .24)), moss=("stone", (.30, .42, .20)),
    brick=("stone", (.62, .33, .25)), ore=("stone", (.50, .24, .16)), plaster=("plaster", (.82, .78, .70)), snow=("plaster", (1.55, 1.62, 1.75)), paver=("stone", (.44, .42, .40)),
    gold=("gold", (1, 1, 1)), enamel=("enamel", (.010, .022, .10)), rust=("iron", (.95, .50, .30)), verdigris=("iron", (.42, .85, .70)),
    # glowing glass and lamps: colour goes straight into light. amber = alive and ours, cold = the Unwound
    amber=("lamp", (1.9, .85, .22)), cold=("lamp", (.45, 1.5, 1.35)), g_red=("lamp", (.42, .018, .012)), g_blue=("lamp", (.018, .06, .46)), g_green=("lamp", (.02, .22, .07)), g_gold=("lamp", (.62, .30, .035)), g_violet=("lamp", (.17, .03, .34)), star=("lamp", (1.9, 1.7, 1.2)),
    c_red=("cloth", (.62, .07, .06)), c_blue=("cloth", (.08, .20, .62)), c_yellow=("cloth", (.95, .62, .08)), c_green=("cloth", (.12, .42, .16)), c_violet=("cloth", (.38, .10, .46)), c_white=("cloth", (.95, .90, .80)))
def xf(p, yaw=0, s=1., tilt=0): R = rot(tilt, yaw, 0) * (np.reshape(s, (1, 3)) if np.ndim(s) else s); return np.c_[R, np.asarray(p, float)].ravel()
class Scene:
    """add(mesh) or add(mesh, instances=[xf(..)]), light(), fx(), save(name, camera, style)."""
    def __init__(s): s.blob = bytearray(); s.H = {"meshes": [], "lights": [], "fx": []}; s.tris = 0
    def add(s, M, inst=None, dirt=.35, shadow=True):
        for m, P, Q, T, U, C, I in M.pack(dirt):
            e = {"mat": m, "nv": len(P), "ni": int(I.size), "shadow": shadow}
            for k, v in (("P", P), ("N", Q), ("T", T), ("U", U), ("C", np.c_[np.clip(C/2, 0, 1), np.ones(len(C))]), ("I", I)): e[k] = len(s.blob); s.blob.extend((v.astype(np.int32) if k == "I" else v.astype(np.float32)).tobytes())
            if inst is not None: e["X"] = len(s.blob); e["nx"] = len(inst); s.blob.extend(A(inst, np.float32).tobytes())
            s.H["meshes"].append(e); s.tris += I.size // 3 * (1 if inst is None else len(inst))
    def light(s, p, c, e, r): s.H["lights"].append({"p": list(map(float, p)), "c": list(c), "e": e, "r": r})
    def fx(s, k, p, size, a=1., c=(1, 1, 1)): s.H["fx"].append({"k": k, "p": list(map(float, p)), "s": size, "a": a, "c": list(c)})
    def save(s, name, pos, look, fov, **style): s.H["cam"] = {"p": list(pos), "t": list(look), "fov": fov}; s.H["style"] = style; open(name+".bin", "wb").write(s.blob); json.dump(s.H, open(name+".json", "w")); print(name, s.tris, "triangles")
def ogive(w, h, n=9, sharp=1.25):
    """Outline of a pointed arch, from the left foot over the point to the right foot: (x, y). w wide, spring line at y=0, point at y=h."""
    r = (w*w/4 + h*h) / w if h > w/2 else None; q = np.linspace(0, 1, n)
    if r is None: a = np.linspace(pi, pi/2, n); L = np.c_[np.cos(a)*w/2, np.sin(a)*h]
    else: cx = -w/2 + r; a0 = pi; a1 = pi - math.asin(min(1, h/r)) if r >= w/2 else pi/2; a = a0 + (a1-a0)*q; L = np.c_[cx + r*np.cos(a), r*np.sin(a)]; L[-1] = (0, h)
    return np.r_[L, (L[:-1]*[-1, 1])[::-1]]
def arch(M, m, w, h, foot, p, d=.35, t=.28, R=None, n=9, legs=True, key=None):
    """Pointed arch of separate stones or bent beams, facing z. foot = height of the upright legs."""
    R = np.eye(3) if R is None else R; p = A(p, float); O = ogive(w, h, n); 
    for a, b in zip(O, O[1:]): M.beam(m, p+R@A([a[0], foot+a[1], 0]), p+R@A([b[0], foot+b[1], 0]), d, t, bevel=.02)
    if legs and foot > 0:
        k = max(1, round(foot/.55)); [M.box(m, (t, foot/k-.012, d), p+R@A([s*w/2, foot*(i+.5)/k, 0]), R, bevel=.02) for s in (-1, 1) for i in range(k)]
    if key: M.box(key, (t*1.1, t*1.5, d*1.25), p+R@A([0, foot+h, 0]), R, bevel=.03)
def panes(M, w, h, foot, p, R=None, cols=("g_red", "g_blue", "g_gold", "g_green"), lead="iron", nx=5, cell=.34, seed=0):
    """Stained glass that fills a pointed opening, with lead bars."""
    R = np.eye(3) if R is None else R; p = A(p, float); O = ogive(w, h, 14); q = np.random.default_rng(seed); top = lambda x: foot+np.interp(-abs(x), O[:14, 0], O[:14, 1]); xs = np.linspace(-w/2, w/2, nx+1)
    for i in range(nx):
        y = 0; a, b = xs[i], xs[i+1]; tp = min(top(a), top(b)); tm = top((a+b)/2); k = max(1, int(tm/cell))
        for j in range(k):
            y0, y1 = tm*j/k, tm*(j+1)/k; c = cols[int(q.integers(len(cols)))]; ya, yb = (min(y1, max(y0, top(a))), min(y1, max(y0, top(b)))) if j < k-1 else (max(y0, top(a)), max(y0, top(b))); V = np.array([[[a, ya, 0], [b, yb, 0]], [[a, y0, 0], [b, y0, 0]]]) @ R.T + p; base, col = BASE[c]; [M.grid(base, V, np.zeros((2, 2, 2)), A(col)*q.uniform(.55, 1.1), flip=f) for f in (False, True)]
            M.beam(lead, p+R@A([a, y0, .01]), p+R@A([b, y0, .01]), .03, .025, bevel=.004)
    for x in xs[1:-1]: M.beam(lead, p+R@A([x, 0, .01]), p+R@A([x, top(x), .01]), .035, .03, bevel=.004)
def rose(M, r, p, m="stone", R=None, petals=12, cols=("g_red", "g_blue", "g_gold"), d=.22, glass=True, seed=1):
    """Round window that is a gear at the same time: twelve petals, twelve teeth."""
    R = np.eye(3) if R is None else R; p = A(p, float); Q = R@AZ; M.ring(m, p, r, d, r*.10, Q, 48); M.ring(m, p, r*.30, d, r*.07, Q, 30); q = np.random.default_rng(seed)
    for k in range(petals):
        a = k*2*pi/petals; c, s = math.cos(a), math.sin(a); M.beam(m, p+R@A([c*r*.28, s*r*.28, 0]), p+R@A([c*r*.92, s*r*.92, 0]), d*.8, r*.05); M.box(m, (r*.13, r*.12, d), p+R@A([c*r*1.05, s*r*1.05, 0]), R@rot(0, 0, a), bevel=.02); e = a+pi/petals; M.ring(m, p+R@A([math.cos(e)*r*.76, math.sin(e)*r*.76, 0]), r*.17, d*.7, r*.03, Q, 18)
        if glass:
            base, col = BASE[cols[k % len(cols)]]; th = np.linspace(a, a+2*pi/petals, 5); V = np.stack([np.c_[np.cos(th)*z, np.sin(th)*z, 0*th] for z in (r*.93, r*.27)]) @ R.T + p; [M.grid(base, V, np.zeros((2, 5, 2)), A(col)*q.uniform(.7, 1.1), flip=f) for f in (False, True)]
    if glass: M.lathe("g_gold", [(0, -.02), (r*.26, -.02), (r*.26, .02), (0, .02)], p, Q, 20)
def spire(M, p, r, h, m="slate", n=8, trim=None, ball=None):
    """Pointed roof with ribs."""
    p = A(p, float); M.lathe(m, [(r, 0), (r*.62, h*.32), (r*.28, h*.68), (.02, h)], p, n=n); M.lathe(m, [(r*1.08, -.08), (r*1.08, .02), (r*.9, .06)], p, n=n)
    if trim:
        for k in range(n): a = k*2*pi/n; pts = [(r, 0), (r*.62, h*.32), (r*.28, h*.68), (.02, h)]; [M.beam(trim, p+A([math.cos(a)*u[0], u[1], math.sin(a)*u[0]]), p+A([math.cos(a)*v[0], v[1], math.sin(a)*v[0]]), max(.05, r*.06)) for u, v in zip(pts, pts[1:])]
    if ball: M.rod(ball, p+[0, h-.1, 0], p+[0, h+r*.7, 0], .025); M.lathe(ball, [(0, -.09), (.065, -.065), (.09, 0), (.065, .065), (0, .09)], p+[0, h+r*.35, 0], n=12, smooth=True)
def pinnacle(M, p, h=1.6, w=.32, m="stone", tip="gold"): p = A(p, float); M.box(m, (w, h*.45, w), p+[0, h*.225, 0], bevel=.02); [M.box(m, (w*.7, h*.10, w*1.15), p+[0, h*.42, 0]), M.box(m, (w*1.15, h*.10, w*.7), p+[0, h*.42, 0])]; M.lathe(m, [(w*.62, 0), (w*.3, h*.25), (.01, h*.52)], p+[0, h*.46, 0], rot(0, pi/4, 0), 4); M.lathe(tip, [(0, -.06), (.05, 0), (0, .06)], p+[0, h*1.0, 0], n=8)
def heart(M, p, s=.22, cage="iron", glow="amber"):
    """The key part: a small lamp in a twelve-ribbed cage. Every machine shows one."""
    p = A(p, float); M.lathe(glow, [(0, -s*.8), (s*.55, -s*.35), (s*.62, 0), (s*.42, s*.45), (0, s*.75)], p, n=12); [M.tube(cage, [p+A([math.cos(a)*s*k*math.sin(t), -s*1.25*math.cos(t), math.sin(a)*s*k*math.sin(t)]) for t in np.linspace(.12, pi-.12, 7) for k in (1.05,)], s*.055, 5) for a in np.arange(6)*pi/3]; [M.lathe(cage, [(0, -.03), (s*.4, -.03), (s*.4, .03), (0, .03)], p+[0, y*s*1.28, 0], n=12) for y in (-1, 1)]
def orrery(M, p, r=1.6, ring="gold", seed=3, tilt=.35):
    """Rings and planets for the highest tier."""
    p = A(p, float); g = np.random.default_rng(seed); M.lathe("star", [(0, -r*.17), (r*.13, -r*.1), (r*.17, 0), (r*.13, r*.1), (0, r*.17)], p, n=20, smooth=True)
    for k, (q, c, s) in enumerate(((.42, "g_red", .05), (.62, "cold", .07), (.82, "g_blue", .085), (1., "amber", .065))):
        R = rot(tilt*math.cos(k*2.1), 0, tilt*math.sin(k*2.1)); M.ring(ring, p, r*q, .035, .03, R, 48); a = g.uniform(0, 6.28); c_ = p+R@A([math.cos(a)*r*q, 0, math.sin(a)*r*q]); M.lathe(c, [(0, -r*s), (r*s*.75, -r*s*.6), (r*s, 0), (r*s*.75, r*s*.6), (0, r*s)], c_, n=16, smooth=True)
    [M.box(ring, (.05, .10, .04), p+A([math.cos(a)*r*1.06, 0, math.sin(a)*r*1.06]), rot(0, -a, 0)) for a in np.arange(24)*pi/12]
def dial(M, p, r, R=None, face="plaster", trim="gold", hand="iron", hour=(11, 53), glow=None):
    """Clock face, facing z. Guild clocks all stopped at seven minutes to twelve."""
    R = np.eye(3) if R is None else R; p = A(p, float); Q = R@AZ; M.lathe(face, [(0, -.05), (r, -.05), (r, .03), (0, .03)], p, Q, 60); M.ring(trim, p, r*1.06, .20, r*.08, Q, 60); M.ring(trim, p, r*.70, .10, r*.025, Q, 60); f = lambda a, q, z=.06: p+R@A([math.sin(a)*q*r, math.cos(a)*q*r, z])
    for k in range(12): a = k*pi/6; M.beam(trim, f(a, .76), f(a, .93), r*.045, .05); 
    for k in range(60): a = k*pi/30; M.beam(trim, f(a, .955), f(a, .985), r*.012, .03, bevel=.002)
    h, m_ = hour; ah, am = (h % 12+m_/60)*pi/6, m_*pi/30; M.beam(hand, f(ah, -.12, .12), f(ah, .50, .12), r*.06, .04); M.beam(hand, f(am, -.15, .16), f(am, .82, .16), r*.04, .04); M.lathe(trim, [(0, 0), (r*.07, 0), (r*.05, .22), (0, .24)], p, Q, 16)
