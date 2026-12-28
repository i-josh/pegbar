"""Rotoscoping: turns joints marked on film (x, y, confidence for each joint, frame by frame) into a fighter's motion in three dimensions.

For every frame the skeleton of engine/body.py is posed so that, seen by the shot's camera, its joints fall on the marks. Limbs keep their length, feet stay
on the floor, joints stay inside what a body can do, and each frame agrees with its neighbours; a stray mark is outvoted instead of followed.
  shot = {"from", "to", "F", "cam": [[frame, scale, floor y, horizon y, roll], ...], "yaw": 0, "z": 0, "air": [[from, to], ...]}      pts = {frame: {joint: [x, y, conf]}}
  X, cost = fit(shot, pts, S, (1280, 720))      [frames, channels of body.ORDER]; then steady (no jitter), settle (feet pitch and roll), plant (feet hold the floor)
  x, miss = pose({"Lel": (x, y, z), ...}, S)    one pose by hand, for a view too close to trace"""
import math
import numpy as np
from . import body
from .body import ORDER, SIZE, V
COL = {c: i for i, c in enumerate(ORDER)}; N = len(ORDER); D = math.pi / 180
def _rot(F, U, L, b, c, a):
    """body.frame for many poses at once: twist a, bend b, lean c (degrees)."""
    a, b, c = (q[:, None] * D for q in (a, b, c)); F, L = F * np.cos(a) + L * np.sin(a), L * np.cos(a) - F * np.sin(a); F, U = F * np.cos(b) - U * np.sin(b), U * np.cos(b) + F * np.sin(b); U, L = U * np.cos(c) + L * np.sin(c), L * np.cos(c) - U * np.sin(c); return F, U, L
def _dot(a, b): return (a * b).sum(1, keepdims=True)
def _u(a): return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)
def _ik(A, T, l1, l2, pole):
    d = T - A; Dn = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = d / Dn; k = np.clip(Dn / (l1 + l2), 1, 1.05); l1, l2 = l1 * k, l2 * k; Dc = np.clip(Dn, abs(l1 - l2) + .02, (l1 + l2) * .9995); q = _u(pole - n * _dot(pole, n)); x = (l1 * l1 - l2 * l2 + Dc * Dc) / (2 * Dc); return A + n * x + q * np.sqrt(np.maximum(0, l1 * l1 - x * x)), A + n * Dc
def joints(X, S):
    """body.solve for many poses at once, joints only."""
    c = lambda k, i=0: X[:, COL[k, i]]; m = len(X); y = c('yaw') * D; z0 = np.zeros(m); o = np.ones(m); st = lambda *a: np.stack(a, 1); O = st(c('x'), c('y'), c('z')); R = (st(np.cos(y), z0, np.sin(y)), st(z0, o, z0), st(np.sin(y), z0, -np.cos(y))); hip = O + R[1] * c('P', 0)[:, None] + R[0] * c('P', 1)[:, None] + R[2] * c('P', 2)[:, None]
    TB = _rot(*R, c('flip'), z0, z0); TB = _rot(*TB, z0, c('spin'), z0); P = _rot(*TB, c('PR', 0), c('PR', 1), c('PR', 2)); C = _rot(*P, c('C', 0), c('C', 1), c('C', 2)); mid = hip + P[1] * S['spine'] * .42; top = mid + C[1] * S['spine'] * .58; H = _rot(*TB, c('H', 0) + .35 * (c('PR', 0) + c('C', 0)), c('H', 1), c('H', 2)); nk = top + (C[1] * .6 + H[1] * .4) * S['neck']; hd = nk + H[1] * S['head'] * 1.05 + H[0] * S['head'] * .22
    J = dict(hipc=hip, hip=hip - P[1] * .02, top=top, neck=top + C[1] * .045, head=hd, nose=hd + H[0] * .118 - H[1] * .045, Lear=hd + H[2] * .080 - H[1] * .030 - H[0] * .008, Rear=hd - H[2] * .080 - H[1] * .030 - H[0] * .008); Hn = _rot(*TB, .5 * (c('PR', 0) + c('C', 0)), z0, z0)
    for s, g in (('R', -1), ('L', 1)):
        f, u, l, el = (c(s + 'H', i)[:, None] for i in range(4)); sh = top + C[2] * g * S['shw'] - C[1] * .035; T = top + Hn[0] * f + Hn[1] * u + Hn[2] * l; ra = _dot(T - sh, C[1]); sh = sh + C[1] * np.maximum(0, ra) * .12 + C[0] * np.maximum(0, f - .25) * .12 - C[2] * g * np.maximum(0, f - .3) * .08; q = -C[1] + C[2] * g * .55 - C[0] * .45; k = _u(T - sh); a = -g * el * D; q = q * np.cos(a) + np.cross(k, q) * np.sin(a) + k * _dot(k, q) * (1 - np.cos(a)); e, w = _ik(sh, T, S['upper'], S['fore'], q); J[s + 'sh'], J[s + 'el'], J[s + 'wr'] = sh, e, w
        f, u, l, pit, kn = (c(s + 'F', i)[:, None] for i in range(5)); h = hip + P[2] * g * S['hipw'] - P[1] * .02; tum = (np.abs(c('flip')) + np.abs(c('spin')) > 1e-6)[:, None]; rel = [np.where(tum, a, b) for a, b in zip(TB, R)]; base = hip - rel[1] * c('P', 0)[:, None] - rel[0] * c('P', 1)[:, None] - rel[2] * c('P', 2)[:, None]; pt = pit * D; out = g * (8 + kn * .6) * D; Fo = rel[0] * np.cos(out) + rel[2] * np.sin(out); Uf = rel[1] * np.cos(pt) + Fo * np.sin(pt); Ff = Fo * np.cos(pt) - rel[1] * np.sin(pt); sole = base + rel[0] * f + rel[1] * u + rel[2] * l; T = np.where(pt > 0, sole + Fo * .10 - Ff * .10, sole) + Uf * S['ankle']; n = _u(T - h); q = P[0] * (.35 - _dot(n, P[1])) + P[1] * _dot(n, P[0]) + P[2] * g * (.18 + kn / 60); k_, a_ = _ik(h, T, S['thigh'], S['shin'], q); J[s + 'hp'], J[s + 'kn'], J[s + 'an'] = h, k_, a_
    return J
MARKS = ['neck', 'hip', 'nose', 'Lear', 'Rear'] + [s + j for s in 'LR' for j in ('sh', 'el', 'wr', 'hp', 'kn', 'an')]; TRUST = dict(neck=1.2, hip=1., nose=.9, Lear=.6, Rear=.6, Lhp=.6, Rhp=.6, Lsh=.9, Rsh=.9)
REST = {('P', 0): (.84, .14), ('P', 1): (0, .02), ('P', 2): (0, .02), ('PR', 0): (8, 13), ('PR', 1): (0, 9), ('PR', 2): (-6, 26), ('C', 0): (6, 12), ('C', 1): (0, 9), ('C', 2): (0, 24), ('H', 0): (0, 20), ('H', 1): (0, 12), ('H', 2): (0, 34), ('y', 0): (0, .015), ('yaw', 0): (0, 45), ('x', 0): (0, 9), ('z', 0): (0, .10), ('flip', 0): (0, .01), ('spin', 0): (0, .01)}
for s, g in (('R', -1), ('L', 1)):
    for i, q in enumerate(((.26, .26), (-.16, .28), (g * .10, .22), (18, 22))): REST[s + 'H', i] = q
    for i, q in enumerate(((g * .22, .34), (0, .22), (g * .13, .10), (0, .1), (12, 16))): REST[s + 'F', i] = q
LIMIT = {('H', 0): 42, ('H', 1): 28, ('H', 2): 72, ('C', 0): 36, ('C', 1): 26, ('C', 2): 42, ('PR', 1): 30, ('PR', 2): 48}
SPEED = lambda c: {'x': .10, 'z': .03, 'y': .05, 'yaw': 14}.get(c[0], .045 if c[0] == 'P' else (14 if c[1] == 3 else .13) if c[0] in ('RH', 'LH') else (14 if c[1] > 2 else .12) if c[0] in ('RF', 'LF') else 9)
def lens(shot, size, f):
    """The camera of one frame: level, its middle moved to the horizon, as a painter sets up a view."""
    K = np.array([list(k) + [0] * (5 - len(k)) for k in shot['cam']], float); s, fy, hy, roll = (np.interp(f, K[:, 0], K[:, i]) for i in range(1, 5)); F = shot['F']; d = F / s; h = (fy - hy) / s; x0 = (np.interp(f, *zip(*shot['pan'])) if 'pan' in shot else 0.); return body.Camera(V(x0, h, d), V(x0, h, 0), roll, 2 * math.degrees(math.atan(size[1] / 2 / F)), size, (0, hy - size[1] / 2))
def view(q, size):
    """A camera from "eye": [x, y, z], "look", "fov", "roll"."""
    return body.Camera(np.array(q['eye'], float), np.array(q['look'], float), q.get('roll', 0), q.get('fov', 30), size, q.get('shift', (0, 0)))
def camera(shot, size, f): return view(shot['view'], size) if 'view' in shot else lens(shot, size, f)
def fit(shot, pts, S, size, sweeps=4):
    fr = list(range(shot['from'], shot['to'] + 1)); m = len(fr); r0 = np.array([REST.get(c, (0, 1e-6))[0] for c in ORDER], float); sg = np.array([REST.get(c, (0, .01))[1] for c in ORDER], float); r0[COL['yaw', 0]] = shot.get('yaw', 0); r0[COL['z', 0]] = shot.get('z', 0); sg[COL['z', 0]] = shot.get('zs', .10); sp = np.array([SPEED(c) for c in ORDER]); sp[[COL[c] for c in ORDER if c[0] in ('GR', 'GL')]] = 1
    for k, (a, b) in shot.get('rest', {}).items(): n, i = k.split('.'); r0[COL[n, int(i)]] = a; sg[COL[n, int(i)]] = b
    free = [i for i, c in enumerate(ORDER) if c[0] not in ('GR', 'GL', 'flip', 'spin') and not (c[0] in ('RF', 'LF') and c[1] == 3)]; cams = [camera(shot, size, f) for f in fr]; air = [any(a <= f <= b for a, b in shot.get('air', [])) for f in fr]
    M = []
    if len(shot.get('turns', ())) == 3 and shot.get('far'): sg[COL['yaw', 0]] = 18
    for f in fr: p = pts.get(f, {}); M.append([(k, p[k][0], p[k][1], p[k][2] * TRUST.get(k, 1.)) for k in MARKS if k in p and p[k][2] > .12])
    def res(Xs, i, near, w_t):
        J = joints(Xs, S); cam = cams[i]; k = cam.F / np.linalg.norm(cam.pos - V(0, .9, 0)); R = []
        for n, x, y, c in M[i]: q, z = cam.proj(J[n]); R += [(q[:, 0] - x) / k / .022 * c, (q[:, 1] - y) / k / .022 * c]
        nm = len(R); a = Xs; pr = (a - r0) / sg * .32
        if air[i]: pr = pr.copy(); pr[:, COL['y', 0]] *= .02
        R += list(pr[:, free].T); R += [np.maximum(0, -a[:, COL[s + 'F', 1]] + (0)) / .008 for s in 'RL']; R += [np.maximum(0, .06 - J[s + 'an'][:, 1]) / .01 for s in 'RL']
        for k, lim in LIMIT.items(): j = COL[k]; R.append(np.maximum(0, np.abs(a[:, j]) - lim) / 4)
        R.append(np.maximum(0, np.abs(a[:, COL['PR', 2]] + a[:, COL['C', 2]]) - 62) / 5); nt = len(R)
        for nb in near: R += list(((a - nb) / sp * w_t)[:, free].T)
        return np.stack(R, 1), nm, nt
    def newton(x, i, near, w_t, it):
        lam = 1e-2; cost = lambda r, nm: (np.log1p(r[:nm].reshape(-1, 2) ** 2 @ np.ones(2) / 9).sum() * 9 if nm else 0) + (r[nm:] ** 2).sum(); best = None; E = np.zeros((len(free), N)); step = np.array([.4 if sg[j] > 3 else .004 for j in free])
        for a, j in enumerate(free): E[a, j] = step[a]
        for _ in range(it):
            r, nm, _n = res(np.vstack([x[None], x + E]), i, near, w_t); r_ = r[0]; w = np.ones(len(r_)); w[:nm] = np.repeat(1 / np.sqrt(1 + (r_[:nm].reshape(-1, 2) ** 2).sum(1) / 9), 2); Jm = ((r[1:] - r_) / step[:, None]).T * w[:, None]; rv = r_ * w; c0 = cost(r_, nm); A = Jm.T @ Jm; g = Jm.T @ rv; dg = np.diag(A) + 1e-9
            for _t in range(5):
                d = np.linalg.solve(A + np.diag(lam * dg), -g); y = x.copy(); y[free] += d; q, nm, _n = res(y[None], i, near, w_t); c1 = cost(q[0], nm)
                if c1 < c0: x = y; lam = max(1e-4, lam * .3); break
                lam *= 5
            if c1 >= c0 or c0 - c1 < 1e-3 * c0: break
        return x, min(c0, c1)
    # every frame is tried from eight sides on its own; then the run of poses that hangs together best over the whole shot is kept
    turns = shot.get('turns', (0, 45, -45, 90, -90, 135, -135, 180)); K = len(turns); Z = np.zeros((m, K, N)); E0 = np.zeros((m, K))
    for i in range(m):
        h = [q for q in M[i] if q[0] in ('hip', 'neck')]; c = cams[i]
        for k, dy in enumerate(turns):
            x = r0.copy(); x[COL['yaw', 0]] += dy
            if h: d = (c.pos[2] - r0[COL['z', 0]]) / c.F; x[COL['x', 0]] = c.pos[0] + (np.mean([q[1] for q in h]) - c.c[0]) * d
            if len(M[i]) < 5: Z[i, k] = x; E0[i, k] = .002 * dy * dy; continue
            Z[i, k], E0[i, k] = newton(x, i, [], 0, 9)
    few = np.array([len(q) < 5 for q in M]); w = .16 / sp[free]; best = E0[0].copy(); back = np.zeros((m, K), int)
    for i in range(1, m):
        D_ = (Z[i][:, None, free] - Z[i - 1][None, :, free]) * w; T = np.minimum((D_ ** 2).sum(2), 60.) * (.1 if few[i] or few[i - 1] else 1); q = T + best[None]; back[i] = q.argmin(1); best = q.min(1) + E0[i]
    X = np.zeros((m, N)); C = np.zeros(m); k = int(best.argmin())
    for i in range(m - 1, -1, -1): X[i] = Z[i, k]; k = back[i, k]
    good = np.flatnonzero(~few)
    if len(good): X = np.stack([np.interp(np.arange(m), good, X[good, j]) for j in range(N)], 1)
    for q in range(sweeps):
        for i in range(m):
            near = [X[j] for j in (i - 1, i + 1) if 0 <= j < m]; X[i], C[i] = newton(X[i].copy(), i, near, .45 if q < 2 else .30, 4)
    return X, C
def settle(X, S, air=(), fr=None):
    """Feet: a planted sole lies flat, a lifted heel rolls onto the ball, a foot in the air follows the shin. Then a light smoothing."""
    X = X.copy(); w = np.array([.18, .64, .18]); P = np.pad(X, ((1, 1), (0, 0)), 'edge'); X = w[0] * P[:-2] + w[1] * P[1:-1] + w[2] * P[2:]; J = joints(X, S)
    y_ = X[:, COL['yaw', 0]] * D
    for s in 'RL':                                                                      # near the floor means on it; a foot that travels is carried, not dragged
        A = J[s + 'an']; v = np.zeros(len(X)); v[1:] = np.hypot(*(np.diff(A, axis=0)[:, [0, 2]].T)); v[v > .45] = 0; v = np.convolve(np.pad(v, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid'); j = COL[s + 'F', 1]; u = X[:, j]; k = np.clip((u - .03) / .12, 0, 1); X[:, j] = np.maximum(u * k * k * (3 - 2 * k), np.clip((v - .03) * .9, 0, .075))
    J = joints(X, S)
    for s in 'RL':
        a, k, h = J[s + 'an'], J[s + 'kn'], J['hipc']; y = a[:, 1] - S['ankle']; j = COL[s + 'F', 3]; yaw = X[:, COL['yaw', 0]] * D; sh = a - k; fwd = sh[:, 0] * np.cos(yaw) + sh[:, 2] * np.sin(yaw); lean = np.degrees(np.arctan2(-fwd, -sh[:, 1])); up = np.clip((y - .06) / .12, 0, 1)
        ground = np.where(lean > 25, np.clip((lean - 25) * .9, 0, 55), 0); inair = np.clip(lean * .75 + 22, -70, 80); pit = ground * (1 - up) + inair * up; X[:, j] = np.convolve(np.pad(pit, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid'); q = X[:, j] * D
        # the ankle stays where it was marked: move the sole to suit the new pitch
        for i in range(len(X)):
            t = q[i]; du = (.10 * math.sin(t) + S['ankle'] * math.cos(t)) if t > 0 else S['ankle'] * math.cos(t); df = (.10 - .10 * math.cos(t) + S['ankle'] * math.sin(t)) if t > 0 else S['ankle'] * math.sin(t); X[i, COL[s + 'F', 1]] = max(0, X[i, COL[s + 'F', 1]] + S['ankle'] - du); X[i, COL[s + 'F', 0]] -= df
    return X
def pose(want, S, start=None, loose=1., hold=(), turns=40):
    """One body posed by hand: "want" puts named joints at places in the world, {'Lel': (x, y, z)} or (x, y, z, weight); "start" sets channels first, {'yaw': 180, 'C': (20, 0, 10)}. Joint limits hold."""
    x = np.array([REST.get(c, (0, 1e-6))[0] for c in ORDER], float); sg = np.array([REST.get(c, (0, .01))[1] for c in ORDER], float) * loose
    for k, v in (start or {}).items():
        for i, q in enumerate(np.atleast_1d(v)): x[COL[k, i]] = q
    sg[COL['z', 0]] = sg[COL['x', 0]] = sg[COL['y', 0]] = 3.; r0 = x.copy(); free = [i for i, c in enumerate(ORDER) if c[0] not in ('GR', 'GL', 'flip', 'spin', 'RF', 'LF', *hold)]
    T = [(k, np.array(v[:3], float), v[3] if len(v) > 3 else 1.) for k, v in want.items()]; lim = [(COL[c], v) for c, v in LIMIT.items() if c in COL]
    def res(Xs):
        J = joints(Xs, S); R = [(J[k] - v) / .012 * w for k, v, w in T]; R.append((Xs[:, free] - r0[free]) / sg[free] * .55); R += [np.maximum(0, np.abs(Xs[:, [i]]) - v) / 2. for i, v in lim]; return np.concatenate(R, 1)
    st = np.array([1e-3 if ORDER[i][0] in ('x', 'y', 'z', 'P', 'RH', 'LH') and ORDER[i][1] < 3 else .1 for i in free]); lam = 1.; e = (res(x[None])[0] ** 2).sum()
    for _ in range(turns):
        Xs = np.repeat(x[None], len(free) + 1, 0); Xs[np.arange(len(free)) + 1, free] += st; R = res(Xs); A = (R[1:] - R[0]).T / st; H = A.T @ A; g = A.T @ R[0]
        for _ in range(6):
            y = x.copy(); y[free] -= np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-6), g); n = (res(y[None])[0] ** 2).sum()
            if n < e: x, e, lam = y, n, max(1e-4, lam * .3); break
            lam *= 4
    J = joints(x[None], S); return x, {k: float(np.linalg.norm(J[k][0] - v)) for k, v, _ in T}
def steady(X, wide=5, soft=.8, hits=()):
    """Takes out what lasts a frame or two and comes straight back (a stray mark), and keeps what goes somewhere and stays, however fast: a running median, then a light blend.
    hits: rows where a blow is at full stretch. That pose is kept as traced and held for three frames."""
    X = X.copy(); y = COL['yaw', 0]; X[:, y] = np.degrees(np.unwrap(np.radians(X[:, y])))
    if len(X) < wide: return X
    h = wide // 2; pad = lambda A, n: np.concatenate([2 * A[:1] - A[n:0:-1], A, 2 * A[-1:] - A[-2:-n - 2:-1]]); Q = pad(X, h); M = np.median(np.stack([Q[i:len(Q) - 2 * h + i] for i in range(wide)]), 0)
    e = [COL['RH', 3], COL['LH', 3]]; w = min(11, len(X) - 1 + len(X) % 2); w -= 1 - w % 2; g = w // 2; Q = pad(X[:, e], g); M[:, e] = np.median(np.stack([Q[i:len(Q) - 2 * g + i] for i in range(w)]), 0)      # which way an elbow points is a guess on most frames: let it turn slowly
    M[0], M[-1] = np.median(X[:3], 0), np.median(X[-3:], 0); n = 2; k = np.exp(-.5 * (np.arange(-n, n + 1) / soft) ** 2); k /= k.sum(); Q = np.concatenate([M[:1]] * n + [M] + [M[-1:]] * n); M = sum(k[i] * Q[i:len(Q) - 2 * n + i] for i in range(2 * n + 1))
    for h in hits:
        for i in range(max(0, h - 3), min(len(X), h + 4)): u = (1., 1., .7, .25)[abs(i - h)]; M[i] = M[i] * (1 - u) + X[h] * u
    return M
def plant(X, S, low=.055, slow=.045):
    """A foot that rests on the floor stays exactly where it was put until it is lifted."""
    X = X.copy(); m = len(X)
    for s in 'RL':
        A = joints(X, S)[s + 'an']; v = np.zeros(m); v[1:] = np.hypot(*(np.diff(A, axis=0)[:, [0, 2]].T)); down = (A[:, 1] < S['ankle'] + low) & (v < slow) & (np.r_[v[1:], 0] < slow); G = A[:, [0, 2]].copy(); i = 0
        while i < m:
            if not down[i]: i += 1; continue
            j = i
            while j + 1 < m and down[j + 1] and np.hypot(*(A[j + 1, [0, 2]] - A[i:j + 1, [0, 2]].mean(0))) < .16: j += 1
            if j - i >= 3: G[i:j + 1] = np.median(A[i:j + 1, [0, 2]], 0)
            i = j + 1
        d = G - A[:, [0, 2]]; k = np.array([.15, .7, .15]); on = np.abs(d).sum(1) > 0
        for q in range(2): e = np.convolve(np.pad(d[:, q], 1, 'edge'), k, 'valid'); d[:, q] = np.where(on & np.roll(on, 1) & np.roll(on, -1), d[:, q], e)
        y = X[:, COL['yaw', 0]] * D; X[:, COL[s + 'F', 0]] += d[:, 0] * np.cos(y) + d[:, 1] * np.sin(y); X[:, COL[s + 'F', 2]] += d[:, 0] * np.sin(y) - d[:, 1] * np.cos(y)
    return X
class Take:
    """A traced performance, used in place of a body.Track. Story frame f is row f - first."""
    def __init__(s, X, cuts, first=0): s.v, s.first = X, first; s.cuts = sorted(cuts); s.keys = [dict(f=c, cut=True) for c in s.cuts]; s.hits = []; s.t = np.arange(len(X)) + first
    def at(s, t):
        q = min(max(0., t - s.first), len(s.v) - 1); i = int(q); j = min(i + 1, len(s.v) - 1); u = q - i
        if j + s.first in s.cuts: return s.v[i]
        return s.v[i] * (1 - u) + s.v[j] * u
