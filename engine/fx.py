"""Hand-animated effects: smears, impact stars, dust, debris, shock rings, cracks, auras, speed lines. Each is redrawn from a
seed, on twos where an animator would, and lives in the world so the camera can move round it.
  {"f": 40, "kind": "dust", "at": [x, y, z], "n": 14, "size": 1, "dir": [1, .2, 0], "life": 30}"""
import math
import numpy as np, skia, shapely
from .body import V
from .draw import paint
from .figure import path, loops, ink, smooth, UNIT, shade_path, resample
R_ = lambda *k: np.random.RandomState(abs(hash(tuple(int(q * 97) for q in k))) % (2 ** 31))
def dust(c, cam, e, a, l2):
    """Cel smoke: one bumpy mass, a lit side and a shaded side, eaten away by holes."""
    n, life, sz = int(e.get('n', 14) * 1.7), e.get('life', 30), e.get('size', 1.); k = a // 2 * 2; u = k / life
    if u >= 1: return
    r = R_(e['f'], *e['at']); d = np.array(e.get('dir', [0, .35, 0]), float); spread = e.get('spread', 1.); P, S, W = [], [], []
    for i in range(n):
        t = r.uniform(0, 2 * math.pi); v = V(math.cos(t), 0, math.sin(t)) * r.uniform(.3, 1) * spread * 1.6 + d * r.uniform(.5, 1.7); v[1] = abs(v[1]) * r.uniform(.2, 1.2) + r.uniform(0, .25); go = 1 - math.exp(-k / 24 * 3.2); lag = r.uniform(0, .25); w = max(0, min(1, (u - lag) / (1 - lag))); g = min(1, k / 24 * 6 + .4) * (1 + w * .7) * max(0, 1 - max(0, w - .35) / .65) ** .8
        P.append(np.array(e['at'], float) + v * go * sz + V(0, .20 * k / 24 * sz, 0) + V(-.25, 0, 0) * k / 24); S.append(r.uniform(.10, .30) * sz * g); W.append(w)
    q, dd = cam.proj(np.array(P)); R = np.array(S) * cam.F / dd; ids = [i for i in np.argsort(-dd) if R[i] > 2.5 and dd[i] > .8]
    if not ids: return
    R = np.minimum(R, 300); T = np.linspace(0, 2 * math.pi, 16, endpoint=False); C16 = np.stack([np.cos(T), np.sin(T)], 1)
    def puff(i, shift=(0, 0), k_=1.):                                                    # a round heart with smaller rounds along its edge
        o = r0[i]; c0 = q[i] + np.array(shift) * R[i]; L = [shapely.Polygon(c0 + C16 * R[i] * .80 * k_)]
        for b in range(8): th = b / 8 * 2 * math.pi + o + k * .02 * (1 if i % 2 else -1); L.append(shapely.Polygon(c0 + np.array([math.cos(th), math.sin(th) * .92]) * R[i] * .72 * k_ + C16 * R[i] * k_ * (.34 + .12 * math.sin(b * 2.4 + o))))
        return shapely.union_all(L)
    r0 = r.uniform(0, 6, n); col = e.get('colors', ['#f3d3b6', '#cf9f97', '#fff0d2']); B = {i: puff(i) for i in ids}; G = shapely.union_all(list(B.values())); A = 1 if u < .55 else max(0, 1 - (u - .55) / .45) ** .7; lay = A < .99
    if lay: c.saveLayerAlpha(None, int(255 * A))
    for i in ids:
        p = path(loops(B[i])); c.drawPath(p, paint(col[0])); s = path(loops(puff(i, l2 * .34, .92))); c.save(); c.clipPath(p, True); c.clipPath(s, skia.ClipOp.kDifference, True); c.drawPath(p, paint(col[1])); c.restore(); c.save(); c.clipPath(p, True); c.clipPath(shade_path(p, *(-l2 * R[i] * .13)), skia.ClipOp.kDifference, True); c.drawPath(p, paint(col[2])); c.restore()
    if e.get('line', 1): [ink(c, l, max(.8, min(2.6, float(np.median(R[ids])) * .03)), '#9a6a6c') for l in loops(G) if len(l) > 6]
    if lay: c.restore()
def debris(c, cam, e, a, l2):
    r = R_(e['f'], *e['at'], 7); sz = e.get('size', 1.); t = a / 24; d = np.array(e.get('dir', [0, 0, 0]), float)
    for i in range(e.get('n', 16)):
        th = r.uniform(0, 7); sp = r.uniform(.6, 2.8) * sz; v = V(math.cos(th) * sp, r.uniform(1.5, 6) * sz ** .5 * e.get('up', 1), math.sin(th) * sp) + d * r.uniform(.5, 1.4); g = 9.8 * e.get('g', .8); p = np.array(e['at'], float) + v * t - V(0, .5 * g * t * t, 0); s = r.uniform(.02, .10) * sz; sh = r.uniform(.6, 1.2, 7); w = r.uniform(-14, 14); fl = t * 1.0
        if p[1] < .02:
            if t > 1.6: continue
            p[1] = .03; w = 0
        q, z = cam.proj(p); 
        if z < .3: continue
        k = float(cam.F / z) * s; T = np.linspace(0, 2 * math.pi, 7, endpoint=False); O = q + np.stack([np.cos(T + w * t) * sh, np.sin(T + w * t) * sh * .8], 1) * k; pp = path([O]); c.drawPath(pp, paint('#a57c7c')); c.save(); c.clipPath(pp, True); c.clipPath(shade_path(pp, *(l2 * k * .7)), skia.ClipOp.kDifference, True); c.drawPath(pp, paint('#5c4058')); c.restore(); k > 3 and ink(c, O, max(1, min(3.5, k * .09)), '#33202e')
        if a < 7 and k > 2: q0, _ = cam.proj(p - (v - V(0, g * t, 0)) * .06); ink(c, np.array([q0, q]), k * .35, '#c9a294', False, (.95, 0))
def star(c, cam, e, a, l2):
    """The hit: a white burst with torn points, then a coloured shell, then sparks."""
    if a > 9: return
    q, z = cam.proj(np.array(e['at'], float)); m = float(cam.F / z) * e.get('size', 1.); r = R_(e['f'], a // 1, 3); col = e.get('color', '#ff9a3c'); hit = e.get('dir2')
    def burst(n, r0, r1, fill, al=1):
        th = np.sort(r.uniform(0, 2 * math.pi, n)); P = []
        for i, t in enumerate(th): L = r1 * r.uniform(.45, 1.25); w = r.uniform(.04, .10); P += [(t - w - .12, r0 * r.uniform(.7, 1.)), (t, L), (t + w + .12, r0 * r.uniform(.7, 1.))]
        P = np.array(sorted(P)); c.drawPath(path([q + np.stack([np.cos(P[:, 0]) * P[:, 1], np.sin(P[:, 0]) * P[:, 1]], 1) * m]), paint(fill, al))
    if a < 5: burst(13, .16 - .02 * a, [.75, .95, .80, .5, .3][a], col, .95); burst(11, .12 - .02 * a, [.60, .72, .50, .3, .15][a], '#fffbe9')
    if a < 3: c.drawCircle(*map(float, q), m * (.62 + a * .2), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(*map(float, q)), m * (.62 + a * .2), [skia.Color(255, 236, 190, 120), skia.Color(255, 180, 90, 0)])))
    r = R_(e['f'], 5)
    for i in range(e.get('sparks', 16)):
        t = r.uniform(0, 7); s = r.uniform(.5, 1.5); f = lambda b: (1 - math.exp(-b * .45)) * s * 1.25; b = a + .6
        if f(b) - f(max(0, b - 2)) > .02: x0, x1 = f(max(0, b - 2.2 * r.uniform(.5, 1))), f(b); g = np.array([math.cos(t), math.sin(t)]); ink(c, np.array([q + g * x0 * m, q + g * (x0 + x1) / 2 * m, q + g * x1 * m]) + [0, .004 * b * b * m], max(1.5, m * .022 * (1 - a / 11)), '#fff3cf' if i % 3 else col, False, (.7, .3))
def ring(c, cam, e, a, l2):
    """A pressure wave: a torn hoop, flat on the ground or facing along dir."""
    life = e.get('life', 14)
    if a > life: return
    u = 1 - (1 - a / life) ** 2.4; rad = e.get('size', 3.) * (.12 + u); n = UNIT(np.array(e.get('normal', [0, 1, 0]), float)); x = UNIT(np.cross(n, V(.3, .2, 1))); y = np.cross(n, x); T = np.linspace(0, 2 * math.pi, 90, endpoint=False); r = R_(e['f'], a // 2); w = .10 * (1 - a / life) * e.get('size', 3.) ** .6; j = 1 + .05 * np.sin(T * 9 + r.uniform(0, 6)) * np.sin(T * 4 + r.uniform(0, 6)); f = lambda s: np.array(e['at'], float) + (np.cos(T)[:, None] * x + np.sin(T)[:, None] * y) * (rad * s * j)[:, None]; A, da = cam.proj(f(1 + w)); B, db = cam.proj(f(1 - w * (.6 + .5 * np.sin(T * 6 + a))))
    if min(da.min(), db.min()) < .2: return
    p = path([A, B]); p.setFillType(skia.PathFillType.kEvenOdd); c.drawPath(p, paint(e.get('color', '#fff2d6'), .85 * (1 - a / life) ** .6))
def crack(c, cam, e, a, l2):
    r = R_(e['f'], *e['at']); s = e.get('size', 1.5) * min(1, (a + 1) / 3); at = np.array(e['at'], float); at[1] = .004; n = 11; hub = []
    for i in range(n):
        t = i / n * 2 * math.pi + r.uniform(-.2, .2); P = [at]; L = r.uniform(.5, 1.1)
        for j in range(5):
            t += r.uniform(-.45, .45); P.append(P[-1] + V(math.cos(t), 0, math.sin(t)) * s * L / 5)
            if j == 0: hub.append(P[-1])
            if j == 2: q, z = cam.proj(np.array([P[-1], P[-1] + V(math.cos(t + .8), 0, math.sin(t + .8)) * s * .22, P[-1] + V(math.cos(t + 1.1), 0, math.sin(t + 1.1)) * s * .4])); z.min() > .3 and ink(c, q, min(9, float(cam.F / z[0]) * .025), '#3d2436', False, (0, .9))
        q, z = cam.proj(np.array(P))
        if z.min() > .3: ink(c, q + [0, 2], min(16, float(cam.F / z[0]) * .05), '#e6b89f', False, (0, .9)); ink(c, q, min(14, float(cam.F / z[0]) * .045), '#33202e', False, (0, .9))
    q, z = cam.proj(np.array(hub)); z.min() > .3 and c.drawPath(path([q]), paint('#4a2e40', .85))
def aura(c, cam, e, a, l2, S):
    """Flame round a body, redrawn on twos: tongues that climb and tear off."""
    k = a // 2; r = R_(e['f'], k); J = S['J']; pw = min(1, a / 8) * min(1, max(0, (e.get('life', 60) - a) / 8)) * e.get('size', 1.)
    if pw <= 0: return
    col = e.get('colors', ['#ff7a1f', '#ffc24a', '#fff4c4']); bones = [('hip', 'top'), ('top', 'head')] + [(s + x, s + y) for s in 'RL' for x, y in (('sh', 'el'), ('el', 'wr'), ('hp', 'kn'), ('kn', 'an'))]
    for lay, (rad, col_, al) in enumerate(((.25, col[0], .62), (.17, col[1], .72), (.10, col[2], .8))):
        G = []
        for a_, b_ in bones:
            q, z = cam.proj(np.array([J[a_], J[b_]])); m = float(cam.F / z.mean()); G.append(shapely.LineString(q).buffer(m * rad * pw * .8))
            for i in range(3 if lay < 2 else 1):
                u = r.rand(); p = q[0] * (1 - u) + q[1] * u; h = m * rad * pw * r.uniform(1.2, 3.4) * (1 + .8 * (a_ in ('top', 'hip'))); w = m * rad * pw * r.uniform(.45, .8); s = r.uniform(-.5, .5); G.append(shapely.make_valid(shapely.Polygon(smooth([p + [-w, 0], p + [-w * .7 + s * h * .3, -h * .45], p + [s * h * .5, -h], p + [w * .5 + s * h * .2, -h * .4], p + [w, 0], p + [0, w * .8]], 5, True))))
                if lay == 0 and r.rand() < .35: t = p + [s * h * .9, -h * r.uniform(1.2, 1.7)]; G.append(shapely.Polygon(t + np.array([[0, -w * .6], [w * .25, 0], [0, w * .4], [-w * .2, 0]])))
        p = path(loops(shapely.union_all(G))); c.drawPath(p, paint(col_, al))
def bolts(c, cam, e, a, l2, S=None):
    r = R_(e['f'], a // 2); at = np.array(e['at'], float); q, z = cam.proj(at); m = float(cam.F / z) * e.get('size', 1.)
    if a >= e.get('life', 12): return
    for i in range(e.get('n', 6)):
        t = r.uniform(0, 7); P = [q + r.normal(0, .06 * m, 2)]; L = m * r.uniform(.5, 1.3) / 7
        for _ in range(7): t += r.uniform(-.8, .8); P.append(P[-1] + np.array([math.cos(t), math.sin(t)]) * L)
        ink(c, np.array(P), m * .045, e.get('color', '#7fe6ff'), False, (.1, .7)); ink(c, np.array(P), m * .018, '#ffffff', False, (.1, .7))
def glow(c, cam, at, size, color, a=.8):
    q, z = cam.proj(np.asarray(at, float)); r = float(cam.F / z) * size; rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)); c.drawCircle(*map(float, q), r, skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kPlus, Shader=skia.GradientShader.MakeRadial(skia.Point(*map(float, q)), max(1, r), [skia.Color(*rgb, int(255 * a)), skia.Color(*rgb, int(90 * a)), skia.Color(*rgb, 0)], [0, .35, 1])))
def smear(c, cam, P, w, color, core='#fffaf0', a=.9, seed=0):
    """The arc a fast fist or foot leaves: a tapering brush stroke with dry, split ends. P: path in the world, oldest first."""
    q, z = cam.proj(np.asarray(P)); m = cam.F / z; L = float(np.hypot(*np.diff(q, axis=0).T).sum())
    if z.min() < .25 or L < 8: return
    Q = smooth(q, 5); n = len(Q); u = np.linspace(0, 1, n); T = np.gradient(Q, axis=0); T /= np.hypot(*T.T)[:, None] + 1e-6; N = np.stack([T[:, 1], -T[:, 0]], 1); W = np.interp(u, np.linspace(0, 1, len(m)), m) * w; r = np.random.RandomState(seed)
    for lo, hi, st, cl, al in ((-1, 1, .0, color, a * .62), (-.55, .75, .22, color, a * .8), (-.1, .55, .38, core, a)):
        s = u >= st; v = (u[s] - st) / (1 - st); h = (W[s] * v ** .8)[:, None]; c.drawPath(path([np.vstack([Q[s] + N[s] * h * hi, (Q[s] + N[s] * h * lo)[::-1]])]), paint(cl, al))
    for i in range(6): o = r.uniform(-1.05, 1.1); st = r.uniform(0, .35); s = (u >= st) & (u <= st + r.uniform(.35, .65)); s.sum() > 2 and ink(c, Q[s] + N[s] * (W[s] * u[s] ** .5 * o)[:, None], float(W.mean() * .10 + 1), core if i % 2 else color, False, (.6, .5))
def speed(c, size, f, kind, at=None, ang=0, color='#fff6e6', dens=1., a=.8, dark=False):
    """Streaks across the frame, redrawn every drawing. radial: they rush from `at`; pan: they stream along `ang`."""
    W, H = size; r = R_(f, 11); 
    if kind == 'radial':
        x, y = at; D = math.hypot(W, H)
        for i in range(int(70 * dens)): t = r.uniform(0, 2 * math.pi); r0 = D * r.uniform(.24, .46); w = r.uniform(.002, .014); g = lambda q, d: (x + math.cos(q) * d, y + math.sin(q) * d); c.drawPath(path([np.array([g(t, r0), g(t - w, D * 1.1), g(t + w, D * 1.1)])]), paint(color, a * r.uniform(.4, 1)))
    else:
        d = np.array([math.cos(ang), math.sin(ang)]); n = np.array([-d[1], d[0]])
        for i in range(int(46 * dens)): p = np.array([W / 2, H / 2]) + n * r.uniform(-.62, .62) * W * .8 + d * r.uniform(-.7, .7) * W; L = r.uniform(.12, .6) * W; ink(c, np.array([p - d * L / 2, p, p + d * L / 2]), r.uniform(1.5, 9), color, False, (.5, .5)) if r.rand() < a else 0
def slam(c, size, at, f, bg, fg):
    """The background of an impact drawing: ink thrown out from the point of contact."""
    W, H = size; r = R_(f, 17); c.drawRect(skia.Rect(0, 0, W, H), paint(bg)); x, y = at; D = math.hypot(W, H)
    for i in range(64):
        t = r.uniform(0, 2 * math.pi); w = r.uniform(.006, .05); r0 = D * r.uniform(.10, .34); P = [(t, r0)]; 
        for j in range(5): P.append((t + w * (.4 + j * .18) * r.uniform(.6, 1.2), r0 + (D * 1.1 - r0) * (j + 1) / 5))
        for j in range(4, -1, -1): P.append((t - w * (.4 + j * .18) * r.uniform(.6, 1.2), r0 + (D * 1.1 - r0) * (j + 1) / 5))
        c.drawPath(path([np.array([(x + math.cos(q) * d, y + math.sin(q) * d) for q, d in P])]), paint(fg))
KINDS = dict(dust=dust, debris=debris, star=star, ring=ring, crack=crack, bolts=bolts)
