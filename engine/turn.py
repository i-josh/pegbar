"""Heads that turn. Draw a head from the front and from the side; the engine finds the solid both are pictures of, and draws it from any angle between.

In a .keys file, after the props that hold the views (0,0 between the eyes in every one, all at one size, the side view looking to the right):

  solid head 0:h.front 35:h.three 90:h.side axis=-50 skull=face,look:face hair=back,hair neck=neck nose=nosh,no1 eye=wl,wr mouth=m1
  stamp head@22 640,300 0 .8                 the head turned 22 degrees to the right of the paper; everything else as for any stamp
  stamp head@22 640,300 0 .8 only=face,look  just these groups, so that a coat can go between the hair behind and the hair in front

  0: and 90: are needed. Views in between are the artist's corrections: near their angle they are used as drawn. Between two views the engine blends, so a stroke must keep its
  name from view to view (near eye with near eye); one that is in one view only comes and goes at once
  axis    where the head pivots, as an x in the side view (the middle of the skull)
  skull=  hair=  neck=   the parts, each a solid of its own: its groups (g=), then after : the item that is its outline (else every fill that is
          in nothing). Strokes of the first group near the outline stay on the outline as it turns; later groups lie on the surface
  part.cap=cap  part.beard=beard   further parts that lie on the head, each a solid of its own like the hair
  stand.earl=earl:eal              one that stands on the head by itself, an ear or a horn: round its own middle, wherever that is in the two views
  nose    items that stand out from the face
  eye, brow, mouth ...   any other word names a landmark for the check: the items, one per view or a left and a right

A turn that is acted, in one line of a shot. Say where the head looks and from which frame; the wind-up, the ease, the small overshoot, the dip of the head,
the blink on the way and the hair that comes round late are the engine's:

  turn ori 0:h@0 18:h@48 58:g@24/16 shut=s   from frame 18 solid h goes to 48 degrees; from 58 to 24 in 16 frames (else as long as the angle needs), and is solid g
                                             (another mood) once the eyes open again. shut= is a solid with its eyes closed; without it the engine closes the lids
                                             itself (blink=0: never). dip=24 how far the head sinks, breathe=2.5,40 rise and frames of a breath, late=2 frames the hair is behind
  shoot ori 600,300 .594 0-84 only=hair      (in a layer) all its drawings and their timing, on twos (on=1: on ones)
  stamp ori@f12 600,300 0 .594               (in a key) the head as it is on frame 12, for a figure that is drawn anew on every frame

How it is done: at every height the front view gives the width and the side view the depth, so there is an oval; a stroke is a set of points
on those ovals. The nearest drawn view is taken and every point of it goes round with the oval it lies on. What goes behind stops at the edge.

  python -m engine.turn art/NAME.keys              proportions: do the views agree, is the skull deep enough, is the head the same size everywhere
  python -m engine.turn art/NAME.keys head out.keys     a strip of the head at seven angles, to look at"""
import math
import numpy as np
from shapely import geometry as geo, affinity
from shapely.ops import unary_union
PSI = np.radians(np.linspace(-180, 90, 217))

def part_of(o, i):
    for n, (g, hull) in o['parts'].items():
        if i.g in g: return n, g.index(i.g)
    return None, 0
def outline(o, n, prop, trace):
    """The shape of a part in one view, without the locks that stick out of it."""
    g, hull = o['parts'][n]; F = [i for i in prop.values() if i.kind == 'fill' and (i.name in hull if hull else i.g in g and 'in' not in i.opt)]
    if not F: return None
    U = unary_union([geo.Polygon(trace(i)).buffer(0) for i in F]); r = 0 if hull else (U.bounds[2] - U.bounds[0]) * .07; V = U.buffer(-r).buffer(r) if r else U
    return max(getattr(V, 'geoms', [V]), key=lambda q: q.area)
def spans(p, Y):
    x0, y0, x1, y1 = p.bounds; out = []
    for y in Y:
        q = p.intersection(geo.LineString([(x0 - 9, y), (x1 + 9, y)])); out.append((q.bounds[0], q.bounds[2]) if not q.is_empty else (np.nan, np.nan))
    out = np.array(out); ok = ~np.isnan(out[:, 0]); return np.stack([np.interp(Y, Y[ok], out[ok, k]) for k in (0, 1)], 1)
def whole(q):
    """Near its lower end a brim or a hem is only a corner or two: there the last full width above holds."""
    w = q[:, 1] - q[:, 0]; n = len(q); k = n // 2; q = q.copy()
    while k + 1 < n and w[k + 1] > .82 * w[k - 5]: k += 1
    if k > n * .8 and k + 1 < n: q[k - 4:] = q[k - 4]
    return q
def soften(v, n):
    k = np.hanning(n + 2)[1:-1]; q = np.pad(v, n, mode='edge'); return np.convolve(q, k / k.sum(), 'same')[n:-n]

def gap(p, q):
    """How far apart two curves lie, on average: from each point to the nearest of the other."""
    p, q = even(np.asarray(p), 120, False), even(np.asarray(q), 120, False); D = np.hypot(*(p[:, None] - q[None]).transpose(2, 0, 1)); return float(max(D.min(0).mean(), D.min(1).mean()))
def even(q, n, shut):
    if shut and not np.allclose(q[0], q[-1]): q = np.vstack([q, q[:1]])
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); t = np.linspace(0, d[-1], n + 1)[:-1] if shut else np.linspace(0, d[-1], n); return np.stack([np.interp(t, d, q[:, k]) for k in (0, 1)], 1)
def pair(p, q, shut):
    """Which point of curve p becomes which point of curve q: tip goes to tip and notch to notch, in order along the line. Two index lists, equally long."""
    n, m = len(p), len(q); T = lambda w: (lambda d: d / np.maximum(1e-6, np.hypot(*d.T))[:, None])(np.roll(w, -1, 0) - np.roll(w, 1, 0) if shut else np.gradient(w, axis=0)); size = max(np.ptp(p, 0).max(), np.ptp(q, 0).max(), 1)
    C = ((p[:, None] - q[None]) ** 2).sum(2) + (.16 * size) ** 2 * (1 - T(p) @ T(q).T) + 1e-3 * size ** 2; D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0; slow = 1.9
    for k in range(2, n + m + 1): i = np.arange(max(1, k - m), min(n, k - 1) + 1); j = k - i; D[i, j] = np.minimum(np.minimum(D[i - 1, j] + slow * C[i - 1, j - 1], D[i, j - 1] + slow * C[i - 1, j - 1]), D[i - 1, j - 1] + C[i - 1, j - 1])
    i, j, W = n, m, []
    while i and j: W.append((i - 1, j - 1)); v = (D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]); k = v.index(min(v)); i, j = i - (k < 2), j - (k != 1)
    W = np.array(W[::-1], float); d = np.concatenate([[0], np.cumsum(np.abs(np.diff(W, axis=0)).sum(1))]); t = np.linspace(0, d[-1], max(n, m)); W = np.stack([np.interp(t, d, W[:, k]) for k in (0, 1)], 1); g = min(len(W) // 5, 9)      # where one line waits for the other the wait is spread out, or it leaves a nick
    if g > 1: w = np.vstack([2 * W[0] - W[g:0:-1], W, 2 * W[-1] - W[-2:-g - 2:-1]]); K = np.hanning(2 * g + 3)[1:-1]; W = np.stack([np.convolve(w[:, k], K / K.sum(), 'valid') for k in (0, 1)], 1)
    return np.clip(W[:, 0], 0, n - 1), np.clip(W[:, 1], 0, m - 1)
def along(P, t):
    """Curve points P at places that need not be whole numbers."""
    i = np.minimum(t.astype(int), len(P) - 1); j = np.minimum(i + 1, len(P) - 1); f = (t - i)[:, None]; return P[i] * (1 - f) + P[j] * f
def backwards(p, q):
    """Whether open line q was drawn from the other end than p. Each is taken about its own middle: a line that has moved is not a line turned round."""
    p, q = (even(np.asarray(w, float), 24, False) for w in (p, q)); p, q = p - p.mean(0), q - q.mean(0); d = lambda w: float(np.hypot(*(p - w).T).mean()); return d(q[::-1]) < .95 * d(q)
def start(p, q):
    """How far round closed curve q its drawing begins from where p's does, and whether it runs the other way."""
    F = lambda w: np.fft.fft(w[:, 0] + 1j * w[:, 1]); a = even(p, 128, True); c = [np.fft.ifft(F(even(w, 128, True)) * np.conj(F(a))).real for w in (q, q[::-1])]; k = int(np.argmax([v.max() for v in c])); return c[k].argmax() / 128, k == 1

class Part:
    """One solid: an oval at every height."""
    def __init__(s, front, side, axis, nosy, on=None):
        a, b = max(front.bounds[1], side.bounds[1]), min(front.bounds[3], side.bounds[3]); s.Y = np.linspace(a + .4, b - .4, 160); F, S = spans(front, s.Y), spans(side, s.Y) - axis; n = 9 if nosy else 19
        if on: F, S = whole(F), whole(S)
        s.w = np.maximum(1, soften((F[:, 1] - F[:, 0]) / 2, n)); s.c = soften((F[:, 1] + F[:, 0]) / 2, n); zb, zf = soften(S[:, 0], n), S[:, 1]; s.bump = np.zeros(160)
        if nosy:                                                                          # what juts out of the profile for a short stretch is a nose, not a head
            k = int(160 * .27 / 2); q = np.pad(zf, k, mode='edge'); lo = np.array([q[j:j + 2 * k + 1].min() for j in range(160)]); q = np.pad(lo, k, mode='edge'); op = np.array([q[j:j + 2 * k + 1].max() for j in range(160)]); op = np.minimum(soften(op, 21), zf); s.bump = zf - op; zf = op
        if on:                                                                            # hair lies on the head: where a fringe has been cut away the head is still under it
            m = (s.Y > on.Y[0]) & (s.Y < on.Y[-1]); k = np.interp(s.Y, on.Y, on.zf) + 4; low = np.clip(((s.Y - on.Y[0]) / (on.Y[-1] - on.Y[0]) - .5) / .5, 0, 1); low = low * low * (3 - 2 * low); zf = np.where(s.Y > on.Y[0], np.maximum(zf, k * (1 - low) + zf * low), zf); s.w = np.where(m, np.maximum(s.w, np.interp(s.Y, on.Y, on.w) + 4), s.w)
        s.zb, s.zf = zb, np.maximum(soften(zf, n), zb + 2); D = s.zf - zb; s.zc = zb + .45 * D * np.minimum(1, s.w / s.w.max()) ** 2; s.sig = .15 * s.w.max(); s.T = {}; s.open = np.zeros(160)
        if on:                                                                            # a beard or a fringe does not go round the back: it lies on the oval of the head, and its near edge is only an edge
            b = np.interp(s.Y, on.Y, on.zb); d = np.interp(s.Y, on.Y, on.zf) - b; s.open = soften(((s.Y < on.Y[-1]) & (zb > b + .3 * d)).astype(float), 9); s.zb = s.zb + (np.minimum(b, s.zb) - s.zb) * s.open; s.zc = s.zc + (np.interp(s.Y, on.Y, on.zc) - s.zc) * s.open
            for k in ('w', 'c', 'zb', 'zf', 'zc'): setattr(s, k, soften(getattr(s, k), 25))                                                          # no steps from one height to the next: a step here is a nick in every outline
    def table(s, a):
        """Seen from angle a: where each point of each oval lands, and the edges (nose and all)."""
        a = round(a, 3)
        if a not in s.T:
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a)); x = s.c[:, None] + s.w[:, None] * np.sin(PSI); u = np.cos(PSI); z = s.zc[:, None] + np.where(u > 0, (s.zf - s.zc)[:, None], (s.zc - s.zb)[:, None]) * u
            X = x * c + z * d; l = X.argmin(1); r = X.argmax(1); L, R = X.min(1), X.max(1); N = (s.zf + s.bump) * d + s.c * c; s.T[a] = X, l, r, L, np.maximum(R, N * (d > 0) + -1e9 * (d <= 0))
        return s.T[a]
    def gone(s, P, a, b):
        """How far, in degrees, a thing drawn at angle a has gone round behind the edge at angle b."""
        A, B = s.table(a), s.table(b); o = []
        for x, y in P: j = int(np.clip((y - s.Y[0]) / (s.Y[-1] - s.Y[0]) * 159, 0, 159)); l, r = A[1][j], A[2][j]; p = np.interp(x, A[0][j][l:r + 1], np.arange(l, r + 1)); o.append(max(p - B[2][j], B[1][j] - p) * 1.25)
        return min(o)
    def move(s, P, a, b, hold=True, nose=False):
        """Points drawn at angle a, seen from b."""
        A, B = s.table(a), s.table(b); out = P.copy()
        for n, (x, y) in enumerate(P):
            f = float(np.clip((y - s.Y[0]) / (s.Y[-1] - s.Y[0]) * 159, 0, 158.999)); k = int(f); f -= k; d = 0
            for j, m in ((k, 1 - f), (k + 1, f)):
                l, r = A[1][j], A[2][j]; row = A[0][j]; p = float(np.interp(x, row[l:r + 1], np.arange(l, r + 1))); q = min(max(p, B[1][j]), B[2][j]); g = np.arange(217); v = np.interp(q, g, B[0][j]) - np.interp(p, g, row)
                if nose: h = s.bump[j] * math.exp(-((s.w[j] * math.sin(np.interp(p, g, PSI))) / s.sig) ** 2); v += h * (math.sin(math.radians(b)) - math.sin(math.radians(a)))
                if hold:
                    L, R = A[3][j], A[4][j]; e, w = (x - L, B[3][j] - L) if x - L < R - x else (R - x, B[4][j] - R); t = min(1, max(0, (e / (R - L) - .03) / .11)); t = t * t * (3 - 2 * t); t = max(t, s.open[j]) if x - L < R - x or a < 45 else t; v = t * v + (1 - t) * w
                d += m * v
            out[n, 0] = x + d
        return out

def lids(o, D, trace):
    """The same drawing with its eyes closed: skin over the white, and the upper lash laid along the lower edge."""
    D = {n: i for n, i in D.items()}; skin = max((i for n, i in D.items() if i.kind == 'fill' and part_of(o, i)[0] == 'skull' and 'in' not in i.opt and (not o['parts']['skull'][1] or n in o['parts']['skull'][1])), key=lambda i: np.ptp(i.P[:, 0]) * np.ptp(i.P[:, 1]))
    for e in o['marks'].get('eye', []):
        if e not in D: continue
        w = D[e]; q = np.asarray(trace(w), float); x0, x1 = q[:, 0].min(), q[:, 0].max(); y0, y1 = q[:, 1].min(), q[:, 1].max(); wide = x1 - x0; X = np.linspace(x0, x1, 40); s = spans(geo.Polygon(np.stack([q[:, 1], q[:, 0]], 1)).buffer(0), X)[:, 1]
        for n in [n for n, i in D.items() if i.opt.get('in') == e]: del D[n]
        lash = [i for i in D.values() if i.kind == 'line' and i.g == w.g and abs(i.P[:, 0].mean() - (x0 + x1) / 2) < .4 * wide and .6 * wide < np.ptp(i.P[:, 0]) < 1.7 * wide and i.P[:, 1].min() < (y0 + y1) / 2 and i.P[:, 1].mean() > y0 - .6 * (y1 - y0)]
        w = D[e] = w.copy(); w.arg = list(skin.arg); w.opt = {**{k: v for k, v in w.opt.items() if k not in ('shade', 'w')}, **{k: skin.opt[k] for k in ('to', 'from', 'til') if k in skin.opt}}
        if lash: l = max(lash, key=lambda i: float(i.arg[0])); l = D[l.name] = l.copy(); l.P[:, 1] = np.interp(l.P[:, 0], X, s)
    return D
class Look:
    """One acted turn: where the head is on every frame."""
    def __init__(s, words, solids):
        s.opt = dict(dip='24', breathe='0,40', late='2', blink='1'); s.moves = []; s.solids = solids; end = -1
        for w in words:
            if '@' not in w: k, v = w.split('='); s.opt[k] = v; continue
            f, q = w.split(':'); n, q = q.split('@'); a, _, d = q.partition('/'); f, a = int(f), float(a)
            if n not in solids: raise ValueError(f'no solid {n}')
            if not s.moves: s.first = n, a; s.moves.append((f, 0, a, a, n)); continue
            p = s.moves[-1][3]; d = int(d) if d else int(round(7 + abs(a - p) / 5)); 
            if f < end: raise ValueError(f'a turn begins on {f}, before the last has come to rest on {end}')
            s.moves.append((f, d, p, a, n)); end = f + d
        V = solids[s.first[0]].props; s.lo = min(V) if min(V) < 0 else -28; s.hi = max(V)
    def move(s, f): return max((m for m in s.moves if m[0] <= f), key=lambda m: m[0], default=s.moves[0])
    def angle(s, f):
        f0, d, p, a, _ = s.move(f); k = a - p; t = f - f0
        if not d: return a
        n = min(4, k and d * .25) if abs(k) > 25 else 0; back, over = (min(4, abs(k) * .07) * (1 if k > 0 else -1) for _ in (0, 1)); E = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1, max(0, u)))          # wind-up, over the mark, and settle
        if n and t < n: b = p - back * E(t / n)
        elif t < d: q = p - (back if n else 0); b = q + (a + (over if n else 0) - q) * E((t - n) / (d - n))
        else: b = a + (over if n else 0) * (1 - E((t - d) / 5))
        return min(s.hi, max(s.lo, b))
    def going(s, f): f0, d, p, a, _ = s.move(f); return (min(1, max(0, (f - f0) / d)), abs(a - p)) if d else (1., 0.)
    def shut(s, f):
        """The eyes close as a turn gets going, and now and then while nothing happens."""
        if s.opt['blink'] == '0': return False
        f0, d, p, a, _ = s.move(f); t = f - f0
        if d and abs(a - p) >= 20 and t < d: return d * .2 <= t < d * .2 + max(4, d * .24)
        return t - d >= 30 and (t - d) % 66 in range(40, 44) and not any(0 <= m[0] - f < 10 for m in s.moves)
    def who(s, f):
        f0, d, p, a, n = s.move(f); i = s.moves.index((f0, d, p, a, n)); return s.moves[i - 1][4] if i and f - f0 < d * .32 else n
    def drop(s, f): u, k = s.going(f); r, n = map(float, s.opt['breathe'].split(',')); return float(s.opt['dip']) * math.sin(math.pi * u) * min(1, k / 60), r * math.sin(2 * math.pi * f / n)
    def at(s, f):
        """The drawing on frame f: the head, its hair a little behind, the lids."""
        shut = s.shut(f); own = s.opt.get('shut'); S = s.solids[own if shut and own else s.who(f)]; r = lambda b: round(b * 2) / 2; a = r(s.angle(f)); D = dict(S.at(a)); late = int(s.opt['late']); out = {}
        L = {k: S.at(r(s.angle(f - late - k))) for k in (0, 1)}                                # the hair behind the head comes last
        for n, i in D.items():
            p, k = part_of(S.o, i)
            if p == 'hair':
                k = 1 if k == 0 and len(S.o['parts']['hair'][0]) > 1 else 0; i = L[k].get(n)
                if i is None: continue
                q = math.radians((s.angle(f - late - k) - a) * .05); i = i.copy(); i.P = i.P @ np.array([[math.cos(q), math.sin(q)], [-math.sin(q), math.cos(q)]])
            out[n] = i
        while any(i.opt.get('in', n) not in out for n, i in out.items()): out = {n: i for n, i in out.items() if i.opt.get('in', n) in out}
        return lids(S.o, out, S.trace) if shut and not own else out
    def lean(s, f): return s.angle(f) * .03 if s.opt.get('lean', '1') != '0' else 0.
    def lines(s, name, w):
        """shoot: the keys and the exposure sheet of a layer."""
        d, z, r = w[0], float(w[1]), w[2]; x, y = map(float, d.split(',')); a, b = map(int, r.split('-')); on = next((int(q[3:]) for q in w if q.startswith('on=')), 2); only = ' '.join(q for q in w if q.startswith(('only=', 'as='))); L = []; sh = '    sheet on=1'; last = None
        for f in range(a, b, on):
            now = [r_ for g in (f, f - int(s.opt['late']), f - int(s.opt['late']) - 1) for r_ in (round(s.angle(g) * 2),)] + [s.who(f), s.shut(f)] + [round(v * 5) for v in s.drop(f)]
            if now != last: L += [f'    key f{f}', f'      stamp {name}@f{f} {x},{y} 0 {z} {only}']; sh += f' {f} f{f}'; last = now
        return L + [sh]

class Solid:
    def __init__(s, o, props, trace):
        s.o, s.props, s.trace = o, {a: props[n] for a, n in o['views'].items()}, trace
        s.pairs = {}; s.seen = {}
        for a, J in o.get('join', {}).items():
            D = s.props[a] = dict(s.props[a])
            for n, L in J.items():
                q = [np.asarray(trace(D[k]), float) for k in L]; w = q[0]
                for v in q[1:]: _, f, g = min(((np.hypot(*(x[-1] - y[0])), f, g) for f in (1, -1) for g in (1, -1) for x, y in ((w[::f], v[::g]),)), key=lambda t: t[0]); w = np.vstack([w[::f], v[::g]])
                i = D[L[0]].copy(); i.opt = dict(i.opt); i.name = n; i.P = w; i.C = (True,) * len(w); D = s.props[a] = {n if k == L[0] else k: i if k == L[0] else x for k, x in D.items() if k == L[0] or k not in L}
        if 0 not in s.props or 90 not in s.props: raise ValueError('a solid needs a view from the front (0:) and one from the side (90:)')
        s.hull = {a: {n: outline(o, n, p, trace) for n in o['parts']} for a, p in s.props.items()}; s.part = {}
        for n in o['parts']:
            f, d = s.hull[0][n], s.hull[90][n]
            if f is None or d is None: raise ValueError(f'{n} has no outline in the {"front" if f is None else "side"} view')
            s.part[n] = Part(f, d, o['axis'], n == 'skull', s.part.get('skull') if n not in ('skull', 'neck', *o['stand']) else None)
        s.off = {0: 0., 90: o['axis']}
        for a in s.props:                                                                 # a view between was drawn round a middle of its own
            if a in s.off: continue
            n = next(iter(o['parts'])); p = s.part[n]; h = s.hull[a][n]; Y = p.Y[(p.Y > h.bounds[1] + 2) & (p.Y < h.bounds[3] - 2)]; T = p.table(a); m = lambda q: np.interp(Y, p.Y, q); q = spans(h, Y); s.off[a] = float(np.median(q.mean(1) - (m(T[3]) + m(T[4])) / 2))
    def dense(s, i, a):
        """An item of the view drawn at a, as many close points; its corners stay corners."""
        q = np.asarray(s.trace(i), float); shut = i.closed; n = int(np.clip(np.hypot(*np.diff(q, axis=0).T).sum() / 3.5, 6, 300)); e = even(q, max(n, 12) if shut else n, shut)
        for p, c in zip(i.P, i.C):
            if c: e[np.hypot(*(e - p).T).argmin()] = p
        return e
    def match(s, lo, hi):
        """The strokes that views lo and hi share, point for point. Worked out once, halfway between them, so nothing swims while the head turns."""
        if (lo, hi) in s.pairs: return s.pairs[lo, hi]
        V = {}
        for a in (lo, hi):
            V[a] = {}
            for n, i in s.props[a].items():
                i = i.copy()
                if i.kind != 'limb': i.P = s.dense(i, a); i.C = (True,) * len(i.P)
                V[a][n] = i
        m = (lo + hi) / 2; A, B = s.carry(m, lo, V[lo], True), s.carry(m, hi, V[hi], True); I = {}
        for n, i in A.items():
            if n not in B or B[n].kind != i.kind or i.kind == 'limb': continue
            p, q = i.P, B[n].P; r = np.arange(len(q))
            if i.closed:
                t, back = start(p, q); r = r[::-1] if back else r; d = q[r]; L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([d, d[:1]]), axis=0).T))]); r = np.roll(r, -int(np.searchsorted(L[:-1], t * L[-1])))
            elif backwards(p, q): r = r[::-1]
            x, y = pair(p, q[r], i.closed); I[n] = x, y, r
        s.pairs[lo, hi] = V, I; return V, I
    def at(s, b):
        """The drawing at angle b. The drawn views on either side are both carried round to b and blended stroke by stroke, so a turn has no cut in it."""
        if b in s.seen: return s.seen[b]
        V = sorted(s.props); lo = max([a for a in V if a <= b], default=V[0]); hi = min([a for a in V if a >= b], default=V[-1])
        if lo == hi: s.seen[b] = s.carry(b, lo); return s.seen[b]
        u = (b - lo) / (hi - lo); u = u * u * (3 - 2 * u); W, I = s.match(lo, hi); A, B = s.carry(b, lo, W[lo]), s.carry(b, hi, W[hi]); K, O = (A, B) if u < .5 else (B, A); out = {}
        for n, i in K.items():
            if n in O and n in I: x, y, r = I[n]; i.P = along(A[n].P, x) * (1 - u) + along(B[n].P[r], y) * u; i.P = i.P[np.r_[True, np.hypot(*np.diff(i.P, axis=0).T) > .05]]; i.C = (True,) * len(i.P)
            if i.kind == 'limb' or len(i.P) > (2 if i.closed else 1): out[n] = i                                                            # a stroke squeezed to a point at the edge is out of sight
        while any(i.opt.get('in', n) not in out for n, i in out.items()): out = {n: i for n, i in out.items() if i.opt.get('in', n) in out}
        s.seen[b] = out; return out
    def carry(s, b, a, view=None, whole=False):
        """The view drawn at angle a, every item of it carried round to b."""
        if b < 0 and min(s.props) >= 0 and b < -28: raise ValueError(f'nothing is drawn of that side: {b:g} degrees needs a view of its own (-35:NAME)')
        if not -90 <= b <= 90: raise ValueError('a solid turns from -90 to 90')
        out = {}
        for n, i in (view or s.props[a]).items():
            i = i.copy(); i.opt = dict(i.opt); p, k = part_of(s.o, i)
            if p:
                Q = i.P - (s.off[a], 0)
                if not whole and p == 'skull' and i.name not in s.o['parts'][p][1] and s.part[p].gone(Q, a, b) > (12 if 'in' not in i.opt else 1): continue
                i.P = s.part[p].move(Q, a, b, k == 0 or p != next(iter(s.o['parts'])), n in s.o['nose']); d = (i.P - Q).mean(0) - (s.off[a], 0)
                if not whole and p == 'skull' and k and n not in s.o['nose'] and np.ptp(i.P[:, 0]) < .4 * np.ptp(Q[:, 0]) and np.ptp(Q[:, 0]) > 4: continue      # a sliver at the edge reads as dirt
                for q in ('from', 'til'):
                    if q in i.opt: v = [float(t) for t in i.opt[q].split(',')]; i.opt[q] = '%f,%f' % (v[0] + d[0], v[1])
            else: i.P = i.P - (s.off[a], 0)
            out[n] = i
        m = s.o.get('same', {}).get(a)
        if m:
            out = {m.get(n, n): i for n, i in out.items()}
            for n, i in out.items():
                i.name = n
                if 'in' in i.opt: i.opt['in'] = m.get(i.opt['in'], i.opt['in'])
        while True:                                                                       # what lies in something that has gone goes with it
            lost = [n for n, i in out.items() if i.opt.get('in', n) not in out]
            if not lost: return out
            for n in lost: del out[n]

def read(words, props, trace):
    """solid NAME angle:prop ... key=value ..."""
    o = dict(views={}, parts={}, marks={}, nose=[], axis=0., figures=[], stand=[])
    for w in words:
        if '=' not in w: a, n = w.split(':'); o['views'][float(a) if float(a) % 1 else int(a)] = n; continue
        k, v = w.split('=')
        if k == 'axis': o['axis'] = float(v)
        elif k in ('nose', 'figures'): o[k] = v.split(',')
        elif k.startswith('join'): o.setdefault('join', {})[float(k[4:])] = {q.split(':')[0]: q.split(':')[1].split('+') for q in v.split(',')}      # join0=jr:jl+jr : two strokes here that are one stroke in the other views
        elif k.startswith('same'): o.setdefault('same', {})[float(k[4:])] = dict(q.split(':') for q in v.split(','))                                # same90=wr:wl : what this view calls wr the others call wl
        elif k in ('skull', 'hair', 'neck') or k.startswith(('part.', 'stand.')):
            if k.startswith('stand.'): o['stand'].append(k[6:])
            k = k.split('.')[-1]; g, _, h = v.partition(':'); o['parts'][k] = (g.split(','), h.split(',') if h else [])
        else: o['marks'][k] = v.split(',')
    if 'skull' not in o['parts']: raise ValueError('a solid needs its skull=')
    o['parts'] = {k: o['parts'][k] for k in sorted(o['parts'], key=lambda k: k != 'skull')}; return Solid(o, props, trace)

def check(name, S, used=None):
    """What a model-sheet supervisor would circle. Sizes are shares of the head's height, crown to chin."""
    o, bad = S.o, []; sk = {a: h['skull'].bounds for a, h in S.hull.items()}; tops = {a: min(h[n].bounds[1] for n in h if h[n] is not None and n != 'neck') for a, h in S.hull.items()}; H = sk[0][3] - tops[0]; say = lambda t: bad.append(f'{name}: {t}'); lab = lambda a: {0: 'front', 90: 'side'}.get(a, f'{a:g} degree')
    def box(a, m):
        P = [S.trace(S.props[a][n]) for n in o['marks'][m] if n in S.props[a]]; return P
    for a in S.props:
        if a and abs(sk[a][3] - sk[0][3]) > .025 * H: say(f'the chin is {abs(sk[a][3] - sk[0][3]) / H:.0%} of a head {"lower" if sk[a][3] > sk[0][3] else "higher"} in the {lab(a)} view')
        if a and abs(tops[a] - tops[0]) > .035 * H: say(f'the crown is {abs(tops[a] - tops[0]) / H:.0%} of a head {"higher" if tops[a] < tops[0] else "lower"} in the {lab(a)} view')
        for m in (m for m in o['marks'] if m not in ('lip', 'cheek', 'jaw', 'line')):          # those say what an expression moves (engine/face.py); a beard is no landmark
            if m == 'brow' and 'acting' in o['marks']: continue                                # acting=1: drawn for one expression, which may lift the brows from in front
            f, q = box(0, m), box(a, m)
            if not a or not f or not q: continue
            d = np.mean([p[:, 1].mean() for p in q]) - np.mean([p[:, 1].mean() for p in f])
            if abs(d) > .03 * H: say(f'the {m} sits {abs(d) / H:.0%} of a head {"lower" if d > 0 else "higher"} in the {lab(a)} view than in the front view')
            # turn the front view and see where it lands
            f = [S.trace(i) for n, i in S.carry(a, 0).items() if n in o['marks'][m]]; f.sort(key=lambda p: p[:, 0].mean()); q = sorted((p - (S.off[a], 0) for p in q), key=lambda p: p[:, 0].mean())
            # behind a muzzle the eyes lie deeper than the oval, so bignose=1 allows twice as much
            if a > 60: f = f[:1]; q = q[:1]                                               # only the near one shows
            for k, (u, v) in enumerate(zip(f, q)):
                who = m if len(f) == 1 else ('near ' if (k == 0) == (a > 0) else 'far ') + m; d = v[:, 0].mean() - u[:, 0].mean(); wu, wv = np.ptp(u[:, 0]), np.ptp(v[:, 0])
                if abs(d) > (.09 if 'bignose' in o['marks'] else .045) * H: say(f'the {who} is {abs(d) / H:.0%} of a head too far {"right" if d > 0 else "left"} in the {lab(a)} view')
                if a <= 60 and wv > wu * 1.45 and wv - wu > .03 * H: say(f'the {who} is {wv / wu:.1f} times as wide in the {lab(a)} view as a head turned that far would show it')
        if a not in (0, 90):
            for n in ('skull', 'hair'):
                if n not in S.part or S.hull[a][n] is None: continue
                p, h = S.part[n], S.hull[a][n]; lo = max(h.bounds[1], p.Y[0]) + 3; hi = min(h.bounds[3], p.Y[-1]) - 3; Y = np.linspace(lo, hi, 60); T = p.table(a); q = spans(h, Y) - S.off[a]; E = [np.interp(Y, p.Y, T[k]) for k in (3, 4)]; W = np.median(E[1] - E[0]); d = np.median(q[:, 1] - q[:, 0] - (E[1] - E[0])) / W
                if abs(d) > .12: say(f'the {n} is {abs(d):.0%} too {"wide" if d > 0 else "narrow"} in the {lab(a)} view for the front and side it has')
    p = S.part['skull']; v = (p.zf - p.zb).max() / (sk[90][3] - sk[90][1]); f = 2 * p.w.max() / (sk[90][3] - sk[90][1]); nose = p.bump.max() / H
    if v < .66: say(f'the skull is too shallow from the side: {v:.2f} as deep as it is high, people are near .85 and even a slim drawing needs .66')
    if v > 1.25: say(f'the skull is too deep from the side: {v:.2f} times its height')
    if v < f * (.9 if 'bignose' in o['marks'] else .95): say(f'the head is wider ({f:.2f}) than it is deep ({v:.2f})')
    if nose > .085 and 'bignose' not in o['marks']: say(f'the nose sticks out {nose:.0%} of a head (bignose=1 if it is meant to)')
    prev = None; far = {}
    lo, hi = used or (min(S.props), max(S.props))
    for b in range(int(lo), int(math.ceil(hi)) + 1, 3):                          # every step of the turn: does anything jump, or go out like a lamp?
        D = {n: (S.trace(i), i) for n, i in S.at(b).items()}
        if prev:
            for n, (q, i) in D.items():
                if n in prev and i.kind in ('fill', 'line') and i.g != 'neck': g = gap(prev[n][0], q) / H; far[n] = max(far.get(n, (0, 0)), (g, b))
            for one, two, w in ((prev, D, 'vanishes'), (D, prev, 'appears')):
                for n, (q, i) in one.items():
                    if n not in two and i.kind == 'fill' and 'in' not in i.opt and np.ptp(q[:, 0]) > .1 * H: say(f'{n} {w} all at once at {b} degrees')
        prev = D
    for n, (g, b) in far.items():
        if g > .06: say(f'{n} jumps {g:.0%} of a head at {b} degrees')
    R = []
    for n in o['figures']:                                                                # whole figures: head against body
        g = S.figs[n]; hd = [S.trace(i) for i in g.values() if i.kind == 'fill' and 'in' not in i.opt and 'at' not in i.opt and part_of(o, i)[0] not in (None, 'neck')]; al = [S.trace(i) for i in g.values() if i.kind == 'fill' and 'in' not in i.opt and 'at' not in i.opt and i.g != 'prop']
        if hd: R.append((n, (max(p[:, 1].max() for p in al) - min(p[:, 1].min() for p in hd)) / (max(np.ptp(p[:, 1]) for p in hd))))
    for n, r in R[1:]:
        if abs(r / R[0][1] - 1) > .07: say(f'{n} is {r:.1f} heads tall, {R[0][0]} is {R[0][1]:.1f}')
    return bad

def strip(fn, name, out):
    """The head from seven angles, as a .keys file of one frame."""
    import json, os
    L = open(fn).read().split('\nshot ')[0]; A = [0, 15, 30, 45, 60, 75, 90]; L += '\nshot strip\n  layer bg\n    key A\n      fill bgs 5d7f88 : -50,-50! 1330,-50! 1330,770! -50,770!\n'
    for k, a in enumerate(A): L += f'  layer h{k}\n    key A\n      stamp {name}@{a} {170 + 312 * (k % 4) + 150 * (k // 4)},{190 + 350 * (k // 4)} 0 .5\n'
    open(out, 'w').write(L); n = os.path.basename(out)[:-5]; json.dump(dict(title=n, kind='keys', art=out, fps=24, frames=1, size=[1920, 1080], cuts=[{'shot': 'strip', 'from': 0}]), open(f'shots/{n}.json', 'w'), indent=1)
if __name__ == '__main__':
    import sys; from . import keys
    if len(sys.argv) > 3: strip(*sys.argv[1:4])
    else: B = keys.load(sys.argv[1]); r = [q for n, S in B['solids'].items() for q in check(n, S)]; print('\n'.join(r)); print('solids:', len(B['solids']), ' issues:', len(r))
