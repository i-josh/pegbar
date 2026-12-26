"""An empty sheet of paper. Characters are drawn straight on it, in pen and watercolour, and the grain of the sheet shows through the paint.
Distances are the drawing's own pixels, so an actor's k is usually 1 and the camera's width is a width of paper. The shot's floor is the height they stand at.

  look    on an actor: [first, last, target, amount, reach]   the pupils follow a prop, each eye on its own, so they cross when it comes close
  buzz    a prop with art that flies: path [[frame, x, y, wild], ...]  on [[first, last, actor, bone, x, y, angle], ...]  hide [[first, last], ...]"""
import math, functools
import numpy as np, skia
from . import drawn, act
from .draw import paint
from .stage_garage import camera
PAPER = '#e3e0da'; smooth = act.smooth
def build(n): return n, b'', None
PLATES = {}

@functools.lru_cache(None)
def grain(n=1024):
    """The sheet's tooth lit from the upper left, as a grey tile for soft light."""
    r = np.random.RandomState(8); f = np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]
    def nz(a, b): v = np.fft.ifft2(np.fft.fft2(r.randn(n, n)) * np.exp(-2 * math.pi ** 2 * ((f[1] * a) ** 2 + (f[0] * b) ** 2))).real; return v / v.std()
    h = nz(2.5, 1.9) + .5 * nz(1.2, 1.2) + .4 * nz(5, 1.6); e = np.roll(h, 1, 0) + np.roll(h, 1, 1) - np.roll(h, -1, 0) - np.roll(h, -1, 1); e /= e.std(); v = np.clip(127.5 + 11 * e + 5 * nz(60, 40), 0, 255); return skia.Image.fromarray(np.dstack([v, v, v, np.full_like(v, 255)]).astype('u1').copy(), skia.kRGBA_8888_ColorType)

def route(p, f):
    """Where a flying thing is: a smooth path through its points with a nervous wander on top."""
    K = p['path']; T = [k[0] for k in K]
    if f <= T[0]: q = np.array(K[0][1:3], float); wild = K[0][3]
    elif f >= T[-1]: q = np.array(K[-1][1:3], float); wild = K[-1][3]
    else:
        i = max(j for j in range(len(T)) if T[j] <= f); X = [np.array(K[min(len(K) - 1, max(0, j))][1:3], float) for j in range(i - 1, i + 3)]; u = (f - T[i]) / (T[i + 1] - T[i]); a, b, c, d = X; t0 = max(0, i - 1); v0 = (c - a) / (T[i + 1] - T[t0]) * (T[i + 1] - T[i]); v1 = (d - b) / (T[min(len(K) - 1, i + 2)] - T[i]) * (T[i + 1] - T[i])
        q = (2 * u ** 3 - 3 * u ** 2 + 1) * b + (u ** 3 - 2 * u ** 2 + u) * v0 + (3 * u ** 2 - 2 * u ** 3) * c + (u ** 3 - u ** 2) * v1; wild = K[i][3] + (K[i + 1][3] - K[i][3]) * u
    return q + wild * np.array([math.sin(f * 1.31) + .6 * math.sin(f * 2.17 + 1), math.cos(f * 1.13 + 2) + .6 * math.sin(f * 2.63)])

def spot(shot, F, p, f):
    """Position, tilt and whether it is sitting. Sitting, it belongs to the thing it sits on."""
    for a, b, n, bone, x, y, r in p.get('on', []):
        if a <= f < b: A = drawn.load(shot['actors'][n]['art']); s = F[n]; q = act.pose(A, s).at(bone, np.array([x, y], float)); return (q - A.ground) * (s['face'], 1) * s['k'] + (s['x'], s['y']), r, True
    q = route(p, f); d = route(p, f + 1) - route(p, f - 1); return q, float(np.clip(d[1] * .5, -25, 25)), False

def solve(shot, P):
    """The pupils: each one turns to the target from where that eye is now."""
    fl = shot.get('floor', 0); P = [{n: {**p, 'y': p['y'] + fl} for n, p in F.items()} for F in P]
    for n, A in shot['actors'].items():
        art = drawn.load(A['art']); eyes = [q for q in art.parts if q['kind'] == 'eye'] if isinstance(art.parts, list) else [q for q in art.parts.values() if q['kind'] == 'eye']; done = {}
        for f in range(shot['frames']):
            for a, b, t, amt, *far in A.get('look', []):
                if not a <= f < b: continue
                key = f - f % 2; q = spot(shot, P[key], shot['props'][t], key)[0]; p = P[f][n]; L_ = A['look']; w = amt * smooth(min(1, 1 if any(l[1] == a for l in L_) else (f - a + 1) / 5, 1 if any(l[0] == b for l in L_) else (b - f) / 5)); pose = act.pose(art, p); R = {}
                for E in eyes:
                    c0, r = E['c'], E['r']; b_ = E['bones'].split('+')[-1]; M = pose.M[art.balls[b_][0] if b_ in art.balls else b_]; e = (pose.warp(E['bones'], np.array([c0], float))[0] - art.ground) * (p['face'], 1) * p['k'] + (p['x'], p['y']); d = np.linalg.solve(M[:2, :2], (q - e) * (p['face'], 1)); L = float(np.hypot(*d)); g = d / max(L, 1e-6) * min(1, L / 55) * (far or [1])[0]; base = np.clip((np.array(E['p']) - c0) / ((np.array(r) - E['pr']) * .80), -1, 1); R[E['name']] = tuple(base + (g - base) * w)
                P[f][n] = {**P[f][n], 'look': R}
    return P

class Stage:
    def __init__(s, shot, plates): s.shot = shot; s.art = {k: drawn.load(a['art']) for k, a in shot['actors'].items()}; s.fly = {k: drawn.load(p['art']) for k, p in shot.get('props', {}).items() if 'art' in p}
    def draw(s, c, f, P):
        shot = s.shot; W, H = shot['size']; _, (x, y, w) = camera(shot, f)
        for a, amt, n in shot.get('shake', []):
            if 0 <= f - a < n: q = amt * (1 - (f - a) / n) ** 2; x += q * math.cos((f - a) * 2.9); y += q * .5 * math.cos((f - a) * 3.7)
        z = W / w; c.clear(int('ff' + shot.get('paper', PAPER)[1:], 16)); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-x, -y); back = [n for n, p in shot.get('props', {}).items() if any(a <= f < b for a, b in p.get('behind', []))]
        for n in back: s.buzz(c, n, f, P)
        for n in sorted(s.art, key=lambda n: shot['actors'][n].get('z', 0)): p = P[n]; a = s.art[n]; c.save(); c.translate(p['x'], p['y']); c.scale(p['k'] * p['face'], p['k']); c.translate(-a.ground[0], -a.ground[1]); drawn.draw(c, a, act.pose(a, {**p, 'seed': f // shot.get('boil', 4) % 3}), None, skip=('shadow',)); c.restore()
        for n in s.fly:
            if n not in back: s.buzz(c, n, f, P)
        c.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Shader=grain().makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear)))); c.restore()
        a, b = shot.get('fade', [0, 0]); N = shot['frames']; k = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0)
        if k > 0: c.drawPaint(paint('#14100f', smooth(min(1, k))))
    def buzz(s, c, n, f, P):
        p = s.shot['props'][n]; a = s.fly[n]
        if any(q <= f < r for q, r in p.get('hide', [])): return
        q, r, sit = spot(s.shot, P, p, f if any(u <= f < v for u, v, *_ in p.get('on', [])) else f); k = p.get('k', .2); right = sit or route(p, f + 2)[0] >= route(p, f - 2)[0]; k *= float(np.interp(f, *zip(*p['size']))) if 'size' in p else 1
        c.save(); c.translate(float(q[0]), float(q[1]))
        c.rotate(r); c.scale(k * (1 if right else -1), k); c.translate(-a.ground[0], -a.ground[1])
        for i, w in enumerate(('rest',) if sit else ('up', 'down') if f % 2 else ('down', 'up')):                  # beating wings: this frame's stroke, and the last one still in the eye
            if i: c.saveLayerAlpha(None, 90)
            drawn.draw(c, a, drawn.Pose(a, swap={'wing': w}, seed=f), None if not i else ('wingA' + w[0], 'wingB' + w[0])); i and c.restore()
        c.restore()
