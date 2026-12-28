"""A fighting body: a 3D skeleton posed by where the hands and feet go, so any camera angle and any foreshortening is right.

World: metres, x right, y up, z toward the default camera. yaw 0 faces +x, 90 faces the camera.
A pose line (art/fight.poses):   pose NAME [like OTHER] key=value ...
  P=hip,fwd,left     pelvis height and offset        PR=lean,roll,twist   pelvis        C=...  chest over pelvis     H=...  head over facing
  RH LH=f,u,l[,elbow]   hand from the shoulder centre, forward is where the body faces however the chest twists; elbow swings it out (degrees)
  RF LF=f,u,l[,pitch,knee]   sole of the foot from the spot the body stands on
  flip= spin=        the whole body tumbling about the pelvis, forward and sideways
  GR GL=grip[,spread,point,bend]   grip 0 open .. 1 fist, fingers fanned 0..1, first finger left straight 0..1, wrist bent back (degrees)
A key: {"f": 40, "pose": "cross", "x": .4, "y": 0, "z": 0, "yaw": 0, "ease": "hit", "flip": 0, "side": "swap"}; the pose is reached AT f.
A key may run instead of pose: {"f": 157, "x": -1.2, "run": {"style": "sprint", "steps": 7, "lean": 30, "hands": "dashA"}} gets from the key before to
x (and z) on real strides, the same ones the drawn characters use (engine/gait.py: any of its styles, walk to sprint, and any of its numbers).
"hands" keeps the arms as that pose has them. The strides carry on into the next key, so a blow can come straight off the last step.
Between standing poses feet never glide: they stay where they are, then step, the one on the way first ("slide": 1 in a key lets them skid; "out" does too).
ease: glide (default, flowing arcs), hit (speeds up all the way into contact), out (explodes away, then floats), even"""
import math, functools
import numpy as np
from . import gait
V = lambda *a: np.array(a, float)
BASE = dict(P=(.9, 0, 0), PR=(0, 0, 0), C=(0, 0, 0), H=(0, 0, 0), RH=(.05, -.5, -.24, 0), LH=(.05, -.5, .24, 0), RF=(0, 0, -.12, 0, 0), LF=(0, 0, .12, 0, 0), flip=(0,), spin=(0,), GR=(1, 0, 0, 0), GL=(1, 0, 0, 0))
ORDER = [(k, i) for k in BASE for i in range(len(BASE[k]))] + [('x', 0), ('y', 0), ('z', 0), ('yaw', 0)]
AHEAD = dict(P=1.1, PR=1.1, C=.55, H=.3)                                               # power starts in the hips: they lead the fist
LOOSE = dict(C=(1.15, .50), H=(1.0, .42), RH=(1.45, .52), LH=(1.45, .52), PR=(1.5, .62))             # how springy each part is: (radians a frame, damping). Arms, chest and head arrive late, pass the pose and settle
@functools.lru_cache(None)
def poses(fn='art/fight.poses'):
    out = {'base': dict(BASE)}
    for n, L in enumerate(open(fn), 1):
        L = L.split('#')[0].strip()
        if not L: continue
        w = L.split(); name = w[1]; p = dict(out[w[3]] if len(w) > 3 and w[2] == 'like' else out['base'])
        for t in w[2:]:
            if '=' not in t: continue
            k, v = t.split('=')
            if k not in BASE: raise ValueError(f'{fn}:{n}: unknown key {k}')
            v = tuple(float(q) for q in v.split(',')); p[k] = v + tuple(BASE[k][len(v):])
        out[name] = p
    return out
def swap(p):
    """The same pose led by the other side."""
    q = dict(p); m = lambda t, i: tuple(-v if j in i else v for j, v in enumerate(t))
    q['RH'], q['LH'], q['RF'], q['LF'], q['GR'], q['GL'] = m(p['LH'], (2,)), m(p['RH'], (2,)), m(p['LF'], (2,)), m(p['RF'], (2,)), p['GL'], p['GR']
    q['P'] = m(p['P'], (2,)); q['spin'] = m(p['spin'], (0,))
    for k in ('PR', 'C', 'H'): q[k] = m(p[k], (1, 2))
    return q
class Shank(gait.Leg):
    """A fighter's leg as the gait engine wants it: from the side, facing right, in units of 1/PX metre."""
    def __init__(s, size):
        l1, l2 = size['thigh'] * PX, size['shin'] * PX; h = (STAND - size['ankle']) * PX; s.l1, s.l2, s.L = l1, l2, l1 + l2; s.hip, s.ank = np.zeros(2), np.array([0., h]); s.side = -1; s.fw = 1; s.toe = None; s.knee = s.bent(s.hip, s.ank); a = size['ankle'] * PX; s.heel, s.ball, s.d = np.array([-.055 * PX, a]), np.array([.10 * PX, a]), np.array([.17 * PX, a]); s.tip = s.ank + s.d
PX, STAND = 220., .93
class Run:
    """Travel from one key to the next on real strides."""
    def __init__(s, k, t0, t1, row0, row1, lib, size):
        w = dict(k['run']); s.t0, s.t1, s.a = t0, t1, dict(zip(ORDER, row0)); s.hold = lib[w['hands']] if w.get('hands') else None; s.hold = swap(s.hold) if s.hold and k.get('side') == 'swap' else s.hold; s.to = k.get('to', {})
        d = np.array([row1[ORDER.index((q, 0))] - s.a[q, 0] for q in 'xz']); s.way = d / max(1e-6, np.hypot(*d)); s.yaw0 = s.a['yaw', 0]; s.yaw = s.yaw0 + (math.degrees(math.atan2(d[1], d[0])) - s.yaw0 + 180) % 360 - 180
        s.first = 'R' if s.a['RF', 0] <= s.a['LF', 0] else 'L'; w['step'] = (t1 - t0) / w['steps']; leg = Shank(size); s.g = gait.Gait(w, [leg, leg], float(np.hypot(*d)) * PX, 1, go=not w.get('stop')); s.hw = size['hipw']; s.sz = size
    def __call__(s, t):
        g = s.g; q = min(max(0., t - s.t0), g.end); a = s.a; out = dict(a); w0 = gait.smooth(q / 5); far = g.body(q) / PX; mid = lambda k, i, v, w=w0: a[k, i] + (v - a[k, i]) * w
        for i, c in enumerate('xz'): out[c, 0] = a[c, 0] + s.way[i] * far
        out['y', 0] = a['y', 0] * (1 - w0); out['yaw', 0] = s.yaw0 + (s.yaw - s.yaw0) * w0; hips = {}
        for m, sd in enumerate((s.first, 'L' if s.first == 'R' else 'R')):
            sg = -1 if sd == 'R' else 1; o, r, _, down = g.foot(m, q); hips[sd] = g.hipat(m, q) / PX; F = (sd + 'F',); w = gait.smooth((q - g.off[m]) / max(1., g.T[m + 1] - g.off[m])) if m < g.n and q > g.off[m] else 0.; pt = math.radians(r); T = o / PX; an = s.sz['ankle']
            f, u = (T[0] - (.10 - .10 * math.cos(pt) + an * math.sin(pt)), an - T[1] - (.10 * math.sin(pt) + an * math.cos(pt))) if r > 0 else (T[0] - an * math.sin(pt), an - T[1] - an * math.cos(pt))
            for i, v in enumerate((f + a[F[0], 0] * (1 - w), max(0., u) + a[F[0], 1] * (1 - w), sg * .055 + (a[F[0], 2] - sg * .055) * (1 - w), r + max(0., a[F[0], 3]) * (1 - w), a[F[0], 4] * (1 - w))): out[F[0], i] = v
        lean, nod, _, _ = g.torso(q); arc = lambda v: math.degrees(math.asin(max(-.42, min(.42, v / (2 * s.hw))))); tw, rl = arc(hips['R'][0] - hips['L'][0]), arc(hips['L'][1] - hips['R'][1])
        out['P', 0] = mid('P', 0, STAND - g.hips(q) / PX); out['P', 1] = mid('P', 1, g.sway(q) / PX); out['P', 2] = mid('P', 2, .010 * rl / 10)
        for k, v in (('PR', (.6 * lean, rl, tw)), ('C', (.4 * lean, -1.2 * rl, -1.7 * tw)), ('H', (nod + .38 * lean, 0, .5 * tw))):
            for i, x in enumerate(v): out[k, i] = mid(k, i, x)
        for i in (0,): out['flip', i] = a['flip', i]; out['spin', i] = a['spin', i]
        for m, sd in enumerate((s.first, 'L' if s.first == 'R' else 'R')):
            sg = -1 if sd == 'R' else 1; th, bend, _, fw = g.swing(m, q); A, B = math.radians(th), math.radians(th + bend)
            if s.hold: h = s.hold[sd + 'H']; v = (h[0] + .05 * fw, h[1] + .025 * math.cos(2 * math.pi * g.u(q)), h[2], h[3]); gr = s.hold['G' + sd]
            else: v = (.29 * math.sin(A) + .26 * math.sin(B) + .06 * fw, -.035 - .29 * math.cos(A) - .26 * math.cos(B), sg * (.235 - .13 * max(0, math.sin(B)) ** 2), 14); gr = BASE['G' + sd]
            v = s.to.get(sd + 'H', v)
            for i, x in enumerate(v): out[sd + 'H', i] = mid(sd + 'H', i, x)
            for i, x in enumerate(gr): out['G' + sd, i] = mid('G' + sd, i, x)
        return np.array([out[c] for c in ORDER])
class Track:
    """Every channel of one actor as a smooth function of time."""
    def __init__(s, keys, fn='art/fight.poses', size=None):
        lib = poses(fn); size = size or SIZE; s.runs = {}; s.slide = []; s.t, rows, s.ease, s.cut = [], [], [], []; st = dict(x=0, y=0, z=0, yaw=0); s.keys = sorted(keys, key=lambda k: k['f'])
        for k in s.keys:
            if 'run' in k:
                st.update({q: k[q] for q in st if q in k}); r = Run(k, s.t[-1], k['f'], rows[-1], [st.get(c, 0) for c, i in ORDER], lib, size); s.runs[len(rows)] = r; st['yaw'] = r.yaw; rows.append(list(r(k['f']))); s.t.append(k['f']); s.ease.append('glide'); s.cut.append(False); s.slide.append(1); continue
            if k['pose'] not in lib: raise ValueError(f"no pose called {k['pose']}")
            p = lib[k['pose']]; p = swap(p) if k.get('side') == 'swap' else p; p = dict(p); st.update({q: k[q] for q in st if q in k})
            for q in ('flip', 'spin'):
                if q in k: p[q] = (k[q],)
            for q, v in k.get('to', {}).items(): p[q] = tuple(v) + tuple(p[q][len(v):])
            rows.append([(p[c][i] if c in BASE else st[c]) for c, i in ORDER]); s.t.append(k['f']); s.ease.append(k.get('ease', 'glide')); s.cut.append(bool(k.get('cut'))); s.slide.append(k.get('slide', k.get('ease') == 'out'))
        s.t = np.array(s.t, float); s.v = np.array(rows, float); n = len(s.t); d = np.zeros_like(s.v); h = np.diff(s.t); dv = np.diff(s.v, axis=0) / np.maximum(h, 1e-6)[:, None]
        for i in range(1, n - 1):                                                       # monotone cubic: flows through in-betweens, stops at extremes
            if s.cut[i] or s.cut[i + 1]: continue
            a, b = dv[i - 1], dv[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; ok = a * b > 0; d[i][ok] = (w1 + w2) / (w1 / a[ok] + w2 / b[ok])
        for i, r in s.runs.items():                                                     # come out of a run at the speed of the run
            if i < n - 1 and not s.cut[i + 1]: v = (r(r.t1) - r(r.t1 - .5)) / .5; k = 3 * dv[i]; d[i] = np.where(v * dv[i] > 0, np.sign(v) * np.minimum(abs(v), abs(k)), 0)
        s.d = d; s.hits = [k['f'] for k in s.keys if 'hit' in k]; s.sim = None; s.lead = np.array([AHEAD.get(c, 0) for c, _ in ORDER])
    def at(s, t):
        """The pose at a moment, with follow-through and breath. Blows still land exactly: near a hit the written pose rules."""
        x = s.steps(t, s.raw(t)); w = min([1.] + [abs(t - h) for h in s.hits]) if s.hits else 1.; near = min([9.] + [abs(t - h) for h in s.hits]); w = min(1, max(0, (near - .6) / 3.4)); w = w * w * (3 - 2 * w)
        if w <= 0: return x
        if s.sim is None: s.settle()
        i = (t - s.t[0]) * 4; j = int(max(0, min(len(s.sim) - 1, i))); q = s.sim[j] if j + 1 >= len(s.sim) or s.broken[j + 1] else s.sim[j] + (s.sim[j + 1] - s.sim[j]) * min(1, max(0, i - j)); return x + (q - x * s.soft) * w
    def steps(s, t, x):
        """Feet on the floor stay put until it is their turn to step."""
        i = int(np.searchsorted(s.t, t, 'right')) - 1; n = len(s.t)
        if i < 0 or i >= n - 1 or s.cut[i + 1] or i + 1 in s.runs or s.slide[i + 1] or t <= s.t[i]: return x
        C = {c: j for j, c in enumerate(ORDER)}; a, b = s.v[i], s.v[i + 1]
        if max(a[C['y', 0]], b[C['y', 0]]) > .02 or any(abs(v[C[q, 0]] % 360) > 1 for v in (a, b) for q in ('flip', 'spin')) or abs(b[C['yaw', 0]] - a[C['yaw', 0]]) > 100: return x
        def spot(v, F): y = math.radians(v[C['yaw', 0]]); f, l = v[C[F, 0]], v[C[F, 2]]; return np.array([v[C['x', 0]] + f * math.cos(y) + l * math.sin(y), v[C['z', 0]] + f * math.sin(y) - l * math.cos(y)])
        h = s.t[i + 1] - s.t[i]; u = (t - s.t[i]) / h; A, B = {F: spot(a, F) for F in ('RF', 'LF')}, {F: spot(b, F) for F in ('RF', 'LF')}; D = {F: float(np.hypot(*(B[F] - A[F]))) for F in A}; go = sum(B[F] - A[F] for F in A); lead = max(A, key=lambda F: A[F] @ go) if np.hypot(*go) > .02 else max(D, key=D.get); both = min(D.values()) > .05; x = x.copy(); y = math.radians(x[C['yaw', 0]]); O = np.array([x[C['x', 0]], x[C['z', 0]]])
        for F in A:
            if max(a[C[F, 1]], b[C[F, 1]]) > .30: continue                                    # a kick is not a step
            z0, z1 = (0, .62) if F == lead else (.38, 1); z0, z1 = (z0, z1) if both else (max(.05, .5 - 5 / h), min(.95, .5 + 5 / h)); z = min(1, max(0, (u - z0) / (z1 - z0))); e = z * z * (3 - 2 * z); p = A[F] + (B[F] - A[F]) * e - O; air = math.sin(math.pi * z)
            x[C[F, 0]] = p[0] * math.cos(y) + p[1] * math.sin(y); x[C[F, 2]] = p[0] * math.sin(y) - p[1] * math.cos(y); x[C[F, 1]] = a[C[F, 1]] + (b[C[F, 1]] - a[C[F, 1]]) * e + min(.11, .32 * D[F]) * air; x[C[F, 3]] = a[C[F, 3]] + (b[C[F, 3]] - a[C[F, 3]]) * e + min(26, 90 * D[F]) * air * (1 - z)
        return x
    def settle(s):
        T = np.arange(s.t[0], s.t[-1] + 1, .25); X = np.array([s.raw(min(t + .9, s.t[-1])) for t in T]); s.soft = np.array([1. if c in LOOSE else 0. for c, _ in ORDER]); w, z = (np.array([LOOSE.get(c, (1, 1))[i] for c, _ in ORDER]) for i in (0, 1)); cuts = {round((t - s.t[0]) * 4) for t, c in zip(s.t, s.cut) if c}
        s.broken = np.zeros(len(T), bool); x = X[0].copy(); v = np.zeros_like(x); out = np.zeros_like(X); col = {c: i for i, c in enumerate(ORDER)}
        for i, t in enumerate(T):
            if i in cuts: x = s.raw(t).copy(); v[:] = 0; s.broken[i] = True
            v += (w * w * (X[i] - x) - 2 * z * w * v) * .25; x = x + v * .25; out[i] = x * s.soft; b = math.sin(t * .20); c = math.sin(t * .20 - .7)     # breath: chest swells, guard follows a beat later
            for k, a in ((('C', 0), -1.3 * b), (('H', 0), .8 * c), (('RH', 1), .010 * c), (('LH', 1), .012 * math.sin(t * .20 - 1.0)), (('P', 0), 0)): out[i, col[k]] += a if k[0] != 'P' else 0
        s.sim = out
    def raw(s, t):
        for r in s.runs.values():
            if r.t0 < t <= r.t1: return r(t)
        near = min([1.] + [(r.t0 - t if t <= r.t0 else t - r.t1) / 3 for r in s.runs.values()])       # nothing leads or trails across the edge of a run
        T = np.clip(np.full(len(ORDER), t, float) + s.lead * max(0., near), s.t[0], s.t[-1]); out = np.zeros(len(ORDER)); k = max(0, int(np.searchsorted(s.t, t, 'right')) - 1)
        nxt = next((i for i in range(k + 1, len(s.t)) if s.cut[i]), None)
        if nxt is not None: T = np.minimum(T, s.t[nxt] - 1.001)
        if s.cut[k]: T = np.maximum(T, s.t[k])
        I = np.clip(np.searchsorted(s.t, T, 'right') - 1, 0, max(0, len(s.t) - 2))
        for i in np.unique(I):
            m = I == i
            if len(s.t) == 1: return s.v[0]
            if s.cut[i + 1]: out[m] = s.v[i][m] if t < s.t[i + 1] else s.v[i + 1][m]; continue
            h = s.t[i + 1] - s.t[i]; u = (T[m] - s.t[i]) / h; a, b = s.v[i][m], s.v[i + 1][m]; e = s.ease[i + 1]
            if e == 'glide': u2, u3 = u * u, u ** 3; out[m] = (2 * u3 - 3 * u2 + 1) * a + (u3 - 2 * u2 + u) * h * s.d[i][m] + (3 * u2 - 2 * u3) * b + (u3 - u2) * h * s.d[i + 1][m]; continue
            u = {'hit': u ** 1.9, 'out': 1 - (1 - u) ** 2.4, 'even': u}[e]; out[m] = a + (b - a) * u
        return out
def frame(lean, roll, twist, B):
    """Turn a (forward, up, left) frame: twist to the left, then bend forward, then lean to the left."""
    F, U, L = B; a, b, c = (math.radians(q) for q in (twist, lean, roll)); F, L = F * math.cos(a) + L * math.sin(a), L * math.cos(a) - F * math.sin(a)
    F, U = F * math.cos(b) - U * math.sin(b), U * math.cos(b) + F * math.sin(b); U, L = U * math.cos(c) + L * math.sin(c), L * math.cos(c) - U * math.sin(c); return np.array([F, U, L])
def around(v, k, a): k = k / (np.linalg.norm(k) + 1e-9); return v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * (v @ k) * (1 - math.cos(a))
def ik(A, T, l1, l2, pole, give=1.05):
    d = T - A; D = np.linalg.norm(d) + 1e-9; n = d / D; full = l1 + l2; k = min(give, max(1, D / full)); l1, l2 = l1 * k, l2 * k; D = min(max(D, abs(l1 - l2) + .02), (l1 + l2) * .9995)
    q = pole - n * (pole @ n); q = q / (np.linalg.norm(q) + 1e-9); x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); return A + n * x + q * math.sqrt(max(0, l1 * l1 - x * x)), A + n * D, q
SIZE = dict(thigh=.45, shin=.44, upper=.29, fore=.26, spine=.46, hipw=.088, shw=.185, ankle=.075, neck=.078, head=.106)
def solve(v, size=SIZE):
    """Channel values -> joints and frames in the world."""
    c = {}
    for (k, i), x in zip(ORDER, v): c.setdefault(k, []).append(float(x))
    S = size; y = math.radians(c['yaw'][0]); O = V(c['x'][0], c['y'][0], c['z'][0]); R0 = np.array([V(math.cos(y), 0, math.sin(y)), V(0, 1, 0), V(math.sin(y), 0, -math.cos(y))])
    hip = O + R0[1] * c['P'][0] + R0[0] * c['P'][1] + R0[2] * c['P'][2]; TB = R0; fl, sp = math.radians(c['flip'][0]), math.radians(c['spin'][0])
    if fl or sp:
        F, U, L = R0; F, U = F * math.cos(fl) - U * math.sin(fl), U * math.cos(fl) + F * math.sin(fl); U, L = U * math.cos(sp) + L * math.sin(sp), L * math.cos(sp) - U * math.sin(sp); TB = np.array([F, U, L])
    Pv = frame(*c['PR'], TB); Ch = frame(*c['C'], Pv); mid = hip + Pv[1] * S['spine'] * .42; top = mid + Ch[1] * S['spine'] * .58; hd = [c['H'][0] + .35 * (c['PR'][0] + c['C'][0]), c['H'][1], c['H'][2]]; Hd = frame(*hd, TB)
    nk = top + (Ch[1] * .6 + Hd[1] * .4) * S['neck']; J = dict(hip=hip, mid=mid, top=top, neck=nk, head=nk + Hd[1] * S['head'] * 1.05 + Hd[0] * S['head'] * .22); R = dict(root=R0, body=TB, pelvis=Pv, chest=Ch, head=Hd); pole = {}
    Hn = frame(.5 * (c['PR'][0] + c['C'][0]), 0, 0, TB); R['hands'] = Hn
    for s, g in (('R', -1), ('L', 1)):
        f, u, l, el = c[s + 'H']; sh = top + Ch[2] * g * S['shw'] - Ch[1] * .035; T = top + Hn[0] * f + Hn[1] * u + Hn[2] * l; raise_ = (T - sh) @ Ch[1]; sh = sh + Ch[1] * max(0, raise_) * .12 + Ch[0] * max(0, f - .25) * .12 - Ch[2] * g * max(0, f - .3) * .08
        q = Ch[1] * -1 + Ch[2] * g * .55 - Ch[0] * .45; q = around(q, T - sh, math.radians(-g * el)); e, w, pp = ik(sh, T, S['upper'], S['fore'], q); J.update({s + 'sh': sh, s + 'el': e, s + 'wr': w}); pole[s + 'arm'] = pp
        # the knee points forward under the body and turns with the leg as it rises, so high kicks never flip it
        f, u, l, pit, kn = c[s + 'F']; h = hip + Pv[2] * g * S['hipw'] - Pv[1] * .02; rel = TB if fl or sp else R0; base = hip - rel[1] * c['P'][0] - rel[0] * c['P'][1] - rel[2] * c['P'][2]; pt = math.radians(pit); out = math.radians(g * (8 + kn * .6))
        Ff = rel[0] * math.cos(out) + rel[2] * math.sin(out); Uf = rel[1] * math.cos(pt) + Ff * math.sin(pt); Ff = Ff * math.cos(pt) - rel[1] * math.sin(pt); sole = base + rel[0] * f + rel[1] * u + rel[2] * l
        ball = sole + (rel[0] * math.cos(out) + rel[2] * math.sin(out)) * .10; T = (ball - Ff * .10 if pt > 0 else sole) + Uf * S['ankle']; n = (T - h) / (np.linalg.norm(T - h) + 1e-9); q = Pv[0] * (.35 - n @ Pv[1]) + Pv[1] * (n @ Pv[0]) + Pv[2] * g * (.18 + kn / 60); k, a, pp = ik(h, T, S['thigh'], S['shin'], q); J.update({s + 'hp': h, s + 'kn': k, s + 'an': a}); R[s + 'foot'] = np.array([Ff, Uf, np.cross(Uf, Ff) * -1]); pole[s + 'leg'] = pp
    lo = min(J['Ran'][1] - .05, J['Lan'][1] - .05, hip[1] - .08, J['head'][1] - .10)
    if lo < 0: J = {q: p - V(0, lo, 0) for q, p in J.items()}                             # nobody sinks into the floor
    return dict(J=J, R=R, pole=pole, grip=(tuple(c['GR']), tuple(c['GL'])), c=c)
class Camera:
    """pos, look in the world; roll in degrees; fov is the vertical angle."""
    def __init__(s, pos, look, roll=0, fov=38, size=(1920, 1080), shift=(0, 0)):
        s.pos = np.asarray(pos, float); b = s.pos - np.asarray(look, float); b /= np.linalg.norm(b); r = np.cross(V(0, 1, 0), b); r /= np.linalg.norm(r) + 1e-9; u = np.cross(b, r); a = math.radians(roll); s.R = np.array([r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a), b]); s.F = size[1] / 2 / math.tan(math.radians(fov) / 2); s.size = size; s.c = (size[0] / 2 + shift[0], size[1] / 2 + shift[1]); s.roll, s.fov = roll, fov
    def view(s, P): return (np.asarray(P, float) - s.pos) @ s.R.T
    def proj(s, P):
        q = s.view(P); d = np.maximum(-q[..., 2], .12); return np.stack([s.c[0] + s.F * q[..., 0] / d, s.c[1] - s.F * q[..., 1] / d], -1), d
    def px(s, P): return s.F / float(s.proj(P)[1])
