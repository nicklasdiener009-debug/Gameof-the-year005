"""Smooth painted textures: a calm tone, a few broad brush marks, almost no grain. Same names and mean colours as the old set. tex2.py OUT [marks]"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
O = sys.argv[1]; K = float(sys.argv[2]) if len(sys.argv) > 2 else 1.; N = 512; rng = np.random.default_rng(8)
fy, fx = np.meshgrid(np.fft.fftfreq(N)*N, np.fft.fftfreq(N)*N, indexing='ij'); sm = lambda a, b, v: (lambda t: t*t*(3-2*t))(np.clip((v-a)/(b-a), 0, 1))
def noise(lo, hi, beta=1.6, ax=1., ay=1.):
    k = np.hypot(fx*ax, fy*ay); a = np.where((k >= lo) & (k <= hi), 1/np.maximum(k, 1)**beta, 0); n = np.real(np.fft.ifft2(a*np.exp(2j*np.pi*rng.random((N, N))))); return (n-n.mean())/n.std()
def strokes(field, n, L, W, ang, spread, lift=.35):
    """Lays n flat brush strokes on the field; every stroke takes one tone from under its middle and fades out along its length."""
    out = field.copy(); hgt = np.zeros((N, N)); R = int(max(L, W)*.75); yy, xx = np.mgrid[-R:R+1, -R:R+1]
    for _ in range(n):
        cy, cx = rng.integers(0, N, 2); a = ang + rng.normal(0, spread); l, w = L*rng.uniform(.6, 1.2)/2, W*rng.uniform(.6, 1.25)/2; u = xx*np.cos(a)+yy*np.sin(a); v = -xx*np.sin(a)+yy*np.cos(a) + .06*l*np.sin(u/l*2+rng.uniform(0, 6))
        bristle = .82+.18*np.sin(v*rng.uniform(.5, .9)+rng.uniform(0, 6)); m = sm(1., .72, np.abs(v)/w)*sm(1., .55, np.abs(u)/l)*bristle*rng.uniform(.45, .85); iy, ix = np.ix_((cy+np.arange(-R, R+1)) % N, (cx+np.arange(-R, R+1)) % N)
        out[iy, ix] = out[iy, ix]*(1-m)+(field[cy, cx]+rng.normal(0, .16))*m; hgt[iy, ix] = hgt[iy, ix]*(1-m*.6)+m*(1-(v/w)**2).clip(0)*lift
    return out, hgt
def save(n, alb, h, rough, metal=0, s=1.):
    Image.fromarray((np.clip(alb, 0, 1)*255).astype(np.uint8)).save(f'{O}/{n}_a.png'); gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*s; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*s; l = np.sqrt(gx**2+gy**2+1)
    Image.fromarray((np.stack([-gx/l, gy/l, 1/l], -1)*127.5+127.5).astype(np.uint8)).save(f'{O}/{n}_n.png'); Image.fromarray((np.clip(np.stack([np.ones((N, N)), rough*np.ones((N, N)), metal*np.ones((N, N))], -1), 0, 1)*255).astype(np.uint8)).save(f'{O}/{n}_o.png')
ramp = lambda cols, t: np.stack([np.interp(t, np.linspace(-1.6, 1.6, len(cols)), np.array(cols)[:, i]) for i in range(3)], -1)
C = .62*K
w = noise(1, 7, 1.4, 5, 1)*.8+noise(1, 3, 1)*.4; t, h = strokes(w*C, 230, 230, 26, 0, .035); save('wood', ramp([(.29, .235, .185), (.41, .335, .26), (.54, .455, .355)], t), h, .72+.04*t, 0, 1.3*K)
w = noise(1, 5, 1.3); t, h = strokes(w*C, 260, 110, 52, .5, .7); save('stone', ramp([(.49, .47, .45), (.60, .57, .52), (.72, .67, .585)], t), h, .84-.03*t, 0, 1.5*K)
w = noise(1, 6, 1.3); t, h = strokes(w*C, 260, 90, 40, .7, .9); save('iron', ramp([(.27, .27, .30), (.38, .385, .41), (.52, .515, .52)], t), h*1.2, .46-.07*t, .92, 1.6*K)
w = noise(1, 4, 1.4); t, h = strokes(w*C, 220, 150, 70, .2, .5); save('plaster', ramp([(.62, .54, .42), (.75, .67, .53), (.86, .79, .65)], t), h, .92, 0, 1.2*K)
Y, X = np.mgrid[0:N, 0:N]; w = noise(1, 6, 1.3, 2, 1); t, h = strokes(w*C, 200, 120, 34, 1.57, .1); weave = np.sin(X/N*2*np.pi*64)*np.sin(Y/N*2*np.pi*64); save('cloth', np.repeat((.80+.07*t+.015*weave)[..., None], 3, 2), h+.25*weave, .93, 0, .8)
w = noise(1, 6, 1.3); t, h = strokes(w*C, 230, 90, 44, .4, 1.2); save('leather', ramp([(.20, .11, .065), (.305, .175, .10), (.43, .26, .155)], t), h, .58-.05*t, 0, 1.2*K)
w = noise(1, 7, 1.2); t, h = strokes(w*C, 420, 80, 34, .3, 1.); save('ground', ramp([(.17, .13, .095), (.28, .215, .15), (.39, .31, .22)], t), h, .92, 0, 1.6*K)
w = noise(1, 8, 1.2); t, h = strokes(w*C, 520, 70, 20, 1.1, .6); save('grass', ramp([(.10, .13, .06), (.20, .235, .095), (.33, .345, .14)], t), h, .95, 0, 1.4*K)

# LEAF: few large leaves, grass in broad blades
from PIL import ImageDraw
def card(n, draw): im = Image.new('RGBA', (512, 512), (58, 66, 32, 0)); draw(ImageDraw.Draw(im)); im.save(f'{O}/{n}.png')
def leaves(d):
    r = np.random.default_rng(3)
    for _ in range(46):
        x, y = np.clip(r.normal(256, 92, 2), 70, 442); l = r.uniform(40, 66); a = r.uniform(0, 6.28); c = r.uniform(.6, 1.2); e = np.array([np.cos(a), np.sin(a)]); f = np.array([-e[1], e[0]]); s = np.linspace(-1, 1, 12); w = .42*l*(1-s**2)**.8
        up = [tuple(np.array([x, y])+e*l*u+f*v) for u, v in zip(s, w)]; dn = [tuple(np.array([x, y])+e*l*u-f*v) for u, v in zip(s, w)]; d.polygon(up+dn[::-1], fill=(int(96*c), int(102*c), int(44*c), 255)); d.polygon(up+[dn[-1], dn[0]], fill=(int(116*c), int(120*c), int(54*c), 255))
def blades(d):
    r = np.random.default_rng(1)
    for _ in range(30): x = r.uniform(90, 420); t = x+r.normal(0, 80); y = r.uniform(30, 300); c = r.uniform(.55, 1.15); m = (x+t)/2-(t-x)*.18; d.polygon([(x-15, 512), (x+15, 512), (m+12, (512+y)/2), (t, y), (m-10, (512+y)/2)], fill=(int(78*c), int(92*c), int(44*c), 255))
card('leaf', leaves); card('blade', blades)
