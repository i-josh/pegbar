"""Arms and hands from any side: one pose in depth, inked as one drawing at whatever angle the body is turned to.

A pose says where the hand is, not which lines to draw, so 'wave' or 'chin' works from the front, three-quarters, the side and behind. The engine finds
the elbow, foreshortens the sleeve, decides what lies in front of the body and what behind it, opens the cuff toward us or hides the hand in it.

  A = Arms(shoulder=(76, -392, 0), upper=74, fore=70, width=(62, 60, 56), coat=('coat', 'coats'), skin=('skin', 'skinsh'))
                                         shoulder: half the width across, height, how far forward; sizes in the character's own units
      far= / farskin=                    the same colours for the arm on the far side;  splay: how far a wide coat holds a hanging arm off;  mitten=1: a mitten for a hand;  size: of the hand;  line: ink inside it
  back, front = A.draw('l', 'wave', turn=35, x, y, s, on='bd')
                                         'l' the character's left arm (at our right from the front), 'r' the right. turn: 0 faces us, 90 to our right, 180 away
                                         on: the item it grows out of. back goes into the drawing before the body, front after it
  marks=dict(chin=(0, -510, 40))     places on this body a pose may touch: across, height, forward. chin and chest are used by the poses of those names
  Arms(..., drape=68)  draw(..., cape='cape')    she wears a cape: it rides on the upper arm, drape= wide, and lifts with it; the forearm comes out below its hem.
  draw(..., hold=Prop(LANTERN, hang=1), swing=8)  a thing in the hand, between palm and fingers. Draw it upright round the place where it is held, 0,0.
                                         It follows the hand; with hang=1 it hangs straight down, swing= degrees off. A.pendulum(act, frames, side) gives the swing
  stroll(S, p, near)                     the arm of a walk S (engine/stride.py) at phase p. In an Act: (0, lambda f: stroll(S, f / 24, True)), then (30, 'wave')
  Act([(0, 'rest'), (20, 'wave', 12), (60, 'rest')], A).at(f)     the pose at frame f: from one to the next in an arc, the wrist late, a little past and back.
                                         The third number is how many frames the change takes; what at() gives goes where a pose name goes
  A.check(act, frames, turn)             hands that jump, hands that go through the body, places the arm cannot reach
  .venv/bin/python -m engine.arms out.png [view]        every hand from the back, the palm and both edges

A pose of your own: pose(hand=(out, down, forward), elbow=(...), point=(...), palm=(...), shape='fist'). All seen from the arm's own side: out is away
from the body, so the same pose serves both arms. hand is where the wrist is, from the shoulder, in arm lengths; elbow is the way it sticks out;
touch='chin' puts the fingertips on a mark of the body instead (hand= is then only used by a body without that mark);
point the way the fingers go (None: straight on from the forearm); palm the way the palm looks."""
import math
import numpy as np
from types import SimpleNamespace
from shapely import geometry as G
from shapely.ops import unary_union
V = lambda *a: np.array(a, float)
def unit(v): return v / max(1e-9, float(np.linalg.norm(v)))
def spin(v, k, a): return v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * (k @ v) * (1 - math.cos(a))
# ---------------------------------------------------------------- hands
# curl of the four fingers (0 straight, 1 closed), spread, thumb: how far it stands off the hand (degrees), how far over the palm, its own bend
SHAPES = dict(relaxed=(.16, .24, .32, .38, .10, 32, .30, .20), open=(.02, .0, .02, .05, .55, 56, .05, .0), flat=(.03, .02, .03, .05, .04, 22, .10, .05), fist=(1, 1, 1, 1, 0, 26, 1.25, .75), point=(.0, .94, 1, 1, 0, 30, 1.15, .7),
              thumb=(1, 1, 1, 1, 0, 84, -.05, -.05), grip=(.62, .66, .70, .74, .02, 46, .95, .35), claw=(.42, .40, .42, .46, .5, 60, .45, .45), pinch=(.50, .30, .20, .14, .22, 40, .95, .30), two=(.0, .02, 1, 1, .42, 24, 1.25, .75), cup=(.30, .28, .30, .34, .04, 36, .55, .25), think=(.34, .80, .88, .92, .0, 62, .25, .10))
FINGERS = ((37., 14., (17.5, 11.5, 9.5), 5.5), (39.5, 4.6, (19.5, 12.5, 10), 5.7), (38., -5., (18, 12, 9.5), 5.5), (34.5, -13.6, (13.5, 9.5, 8.5), 4.8))       # knuckle: along, across; bones; half the thickness
def bones(sh, mitten=False):
    """The joints of a hand: along the fingers, across to the thumb, out of the palm. The wrist is at 0,0,0."""
    out = []; X, Y, Z = np.eye(3)
    if mitten: m = float(np.mean(sh[:4])); sh = (m, m, m, m, 0, min(58, sh[5] + 20)) + tuple(sh[6:])
    for k, (a, l, B, r) in enumerate(FINGERS):
        fan = (sh[4] * (.42, .08, -.24, -.56)[k]) + (.0, 0, 0, 0)[k]; d = X * math.cos(fan) + Y * math.sin(fan); ax = unit(np.cross(d, Z)); J = [V(a, l, 0)]; c = sh[k]
        for b, w in zip(B, (1.42, 1.72, 1.05)): d = spin(d, ax, c * w); J.append(J[-1] + d * b)
        out.append((np.array(J), (r * 1.06, r, r * .95, r * .84)))
    off, over, bend = math.radians(sh[5]), sh[6], sh[7]; d = unit(X * math.cos(off) + Y * math.sin(off) + Z * max(-.2, over) * .55); J = [V(9 + max(0, sh[5] - 50) * .42, 9, 2)]; tuck = unit(-Y * .85 + X * .5 + Z * .1)
    for b, w in zip((17, 13.5, 10) if sh[5] < 70 else (16, 11, 8.5), (0, .5, 1.)): e = unit(d * (1 - w * min(1, max(0, over - .2)) * .8) + tuck * w * max(0, over - .2) * .8 + (X * .5 - Y * .3) * w * bend * .5 + Z * .15 * w * over); J.append(J[-1] + e * b)
    out.append((np.array(J), (9.4, 7.9, 6.7, 5.3))); return out
def pill(P, R):
    """Flesh round a chain of joints, seen flat."""
    B = [G.Point(p).buffer(r, 12) for p, r in zip(P, R)]; return unary_union([unary_union([a, b]).convex_hull for a, b in zip(B, B[1:])])
def curve(S, E, H, r, t):
    """A point a share t of the way from shoulder to elbow on the bend that keys.limb gives a sleeve."""
    la, lb = max(1e-6, np.hypot(*(E - S))), max(1e-6, np.hypot(*(H - E))); a = E + (S - E) * r / la; b = E + (H - E) * r / lb; k = 1 - r / la
    if t <= k: return S + (E - S) * t
    q = (t - k) / (1 - k) * .5; return (1 - q) ** 2 * a + 2 * q * (1 - q) * E + q * q * b
def big(g): return max(getattr(g, 'geoms', [g]), key=lambda q: q.area) if not g.is_empty else g
def strands(g):
    import shapely
    if g.is_empty: return []
    L = [q for q in getattr(g, 'geoms', [g]) if q.geom_type in ('LineString', 'LinearRing')]
    if len(L) > 1: g = shapely.line_merge(shapely.MultiLineString(L)); L = list(getattr(g, 'geoms', [g]))
    return [np.array(q.simplify(.12).coords) for q in L if q.length > 3.2]
def palmside(d, n): return np.cross(d, n)
def flesh(sh, F, at, z, view, mitten=False):
    """A hand as it is seen. F: three directions (along, to the thumb, out of the palm), in depth; at: the wrist. Gives its outline and the lines inside it."""
    H = bones(sh, mitten); W = lambda P: at + (np.asarray(P) @ F) * z; fat = 1.32 if mitten else 1.; parts = []
    palm = [(0, 8.6), (18, 13.5), (35, 14.5), (40, 5), (38, -6), (33, -13.4), (17, -12.6), (0, -8.2)]; C = [(a, l, h) for a, l in palm for h in (-3.6, 4.)]; Q = [view(p) for p in W(C)]
    P0 = unary_union([G.Point(q[:2]).buffer(3.4 * z * q[3], 10) for q in Q]).convex_hull; wrist = pill([view(W(V(-16, 0, 0)))[:2], view(W(V(6, 0, 0)))[:2]], (10.4 * z, 11 * z)); P0 = unary_union([P0, wrist]); parts.append((np.mean([q[2] for q in Q]), 'palm', P0, None))
    for k, (J, R) in enumerate(H):
        q = [view(p) for p in W(J)]; c = [p[:2] for p in q]; r = [v * z * fat * p[3] for v, p in zip(R, q)]; root = G.Point(c[0]).buffer(r[0] * (2. if k == 4 else 1.35)); d = [p[2] for p in q]
        if k == 4: parts.append((np.mean(d[1:]) + 1.5 * z, 'thumb', pill(c, r), root)); continue
        a, b = c[1] - c[0], c[2] - c[1]; bent = sh[k] > .42 or float(a @ b) < .55 * np.hypot(*a) * np.hypot(*b)          # a straight finger is one shape, a bent one folds over itself
        if not bent or mitten: parts.append((np.mean(d), f'f{k}', pill(c, r), root)); continue
        parts.append(((d[0] + d[1]) / 2, f'f{k}', pill(c[:2], r[:2]), root)); parts.append((np.mean(d[1:]) + .3 * z, f'f{k}', pill(c[1:], r[1:]), G.Point(c[1]).buffer(r[1] * 1.12)))
    fold = mitten and np.mean(sh[:4]) > .42                                                  # in a mitten the fingers fold over as one piece
    if fold:
        fs = [p for p in parts if p[1][0] == 'f']; base = unary_union([G.Point(view(W(J[0]))[:2]).buffer(R[0] * z * 1.5) for J, R in H[:4]]).convex_hull; parts = [p for p in parts if p[1][0] != 'f'] + [(float(np.mean([p[0] for p in fs])), 'fold', unary_union([p[2] for p in fs]).convex_hull.buffer(-3 * z).buffer(3 * z), base)]
    q = [view(p) for p in W([H[4][0][0], H[4][0][1] * .9 + H[4][0][0] * .1, (31, 15, 0), (12, 4, 0)])]; web = unary_union([G.Point(p[:2]).buffer(t * z * p[3]) for p, t in zip(q, (7, 5.5, 4, 4))]).convex_hull      # the skin between thumb and hand
    parts.sort(key=lambda p: p[0]); U = unary_union([p[2] for p in parts] + [web]); a, b, e = (1.6, 2.6, 1.) if not mitten else (3.5, 8., 4.5); U = big(big(U.buffer(a * z).buffer(-b * z)).buffer(e * z)); inn = U.buffer(-1.3 * z); L = []
    for i, (_, n, p, root) in enumerate(parts):
        if mitten and n not in ('thumb', 'fold'): continue
        near = unary_union([q[2] for q in parts[i + 1:]] or [G.Point(1e6, 1e6)]); e = p.exterior if hasattr(p, 'exterior') else p.boundary; e = e.intersection(inn).difference(near.buffer(.15))
        if root is not None: e = e.difference(root)
        else: e = e.difference(unary_union([q[3] for q in parts if q[3] is not None] + [q[2] for q in parts if q[1] == 'thumb'] + [wrist.buffer(2 * z)]))
        L += [(n, q) for q in strands(e) if np.hypot(*np.diff(q, axis=0).T).sum() > (7 if n != 'palm' else 12) * z]
    n = view(at + F[2] * 10)[2] - view(at)[2]; grip = [p for p in parts if p[1][0] == 'f' or p[1] == 'fold' or (p[1] == 'thumb' and p[0] > view(W(V(33, 2, 8)))[2])]; over = unary_union([p[2] for p in grip]).intersection(U); roots = unary_union([p[3] for p in grip])
    if n > 6 and not mitten and max(sh[:4]) < .5: L.append(('life', np.array([view(p)[:2] for p in W([(30, 11, 4), (24, 3, 5), (14, .5, 5), (5, 2, 4)])])))
    if n < -5 and not mitten and .1 < np.mean(sh[:4]) < .6: L += [('kn', np.array([view(p)[:2] for p in W([(a - 1.5, l + 2.6, -4), (a + .6, l, -4), (a - 1.5, l - 2.6, -4)])])) for a, l, *_ in FINGERS[1:3]]
    core = unary_union([p[2] for p in parts if p[1] != 'palm'] + [unary_union([G.Point(view(p)[:2]).buffer(3.4 * z) for p in W([c for c in C if c[0] > 15])]).convex_hull]); core = SimpleNamespace(rest=core, over=over, roots=roots); return U, L, core
# ---------------------------------------------------------------- poses
def pose(hand, elbow=(.35, .6, -.7), point=None, palm=(-1, 0, 0), shape='relaxed', rock=0., beat=14, lift=0., touch=None):
    """rock: degrees the forearm swings from side to side about the elbow, beat: frames there and back; lift: how far the shoulder comes up, in arm lengths."""
    return SimpleNamespace(hand=V(*hand), elbow=unit(V(*elbow)), point=None if point is None else unit(V(*point)), palm=unit(V(*palm)), shape=np.array(SHAPES[shape] if isinstance(shape, str) else shape, float), rock=rock, beat=beat, lift=lift, touch=touch, frame=None, phase=0.)
POSES = dict(rest=pose((.13, .965, .08), (.5, 0, -.8), None, (-1, 0, -.15), 'relaxed'), hip=pose((.17, .64, .12), (.80, .0, -.60), (-.50, .66, .56), (-.35, .1, -1), 'fist'), wave=pose((.54, -.30, .20), (.45, .9, -.15), (.10, -1, .06), (0, 0, 1), 'open', rock=15),
             point=pose((.04, .06, .93), (.5, .8, 0), (0, -.02, 1), (-.35, 1, 0), 'point'), aside=pose((.88, .12, .26), (.1, 1, -.3), (1, -.06, .15), (0, .9, .35), 'point'), present=pose((.50, .46, .46), (.3, .9, -.4), (.86, -.12, .5), (.1, -1, .25), 'open'),
             chin=pose((-.38, -.44, .44), (.20, 1, .12), (-.30, -.92, -.12), (-.35, .1, -1), 'think', touch='chin'), chest=pose((-.42, .42, .42), (.75, .7, .1), (-1, -.22, .06), (.0, .1, -1), 'flat'), fist=pose((.16, .02, .52), (.5, .9, -.1), (0, -1, .10), (-.8, 0, -.45), 'fist'),
             thumb=pose((.10, .34, .72), (.45, .85, -.2), (-.62, .06, .8), (-.8, 0, -.62), 'thumb'), hold=pose((-.02, .50, .66), (.5, .8, -.3), (-.2, -.1, 1), (-1, -.05, -.2), 'grip'), stop=pose((.10, .06, .74), (.5, .85, 0), (0, -1, .12), (0, .1, 1), 'flat'),
             shrug=pose((.55, .44, .40), (.1, 1, -.35), (.95, .02, .35), (0, -1, .3), 'open', lift=.10), up=pose((.34, -.90, .10), (.9, .1, -.1), None, (0, 0, 1), 'open'), cheer=pose((.34, -.80, .16), (1, .2, 0), None, (-.3, 0, 1), 'fist'), back=pose((-.30, .72, -.42), (.9, .1, -.5), (-1, .1, 0), (0, 0, -1), 'relaxed'))
def log(R):
    a = math.acos(max(-1, min(1, (np.trace(R) - 1) / 2)))
    if a < 1e-5: return V(0, 0, 0)
    if a > math.pi - 1e-3: M = (R + np.eye(3)) / 2; k = int(np.argmax(np.diag(M))); return unit(M[k]) * a
    return V(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]) * a / (2 * math.sin(a))
def turned(A, B, u):
    """A share u of the way from one frame to the other, the short way round."""
    w = log(A.T @ B); a = float(np.linalg.norm(w))
    if a < 1e-6: return B
    k = w / a; return A @ np.stack([spin(e, k, a * u) for e in np.eye(3)], 1)
def slew(a, b, u):
    """From one place to another in an arc round the shoulder, not straight through it."""
    la, lb = np.linalg.norm(a), np.linalg.norm(b); p, q = unit(a), unit(b); w = math.acos(max(-1, min(1, p @ q))); d = p if w < 1e-4 else (math.sin((1 - u) * w) * p + math.sin(u * w) * q) / math.sin(w) if w < 3.1 else p * (1 - u) + q * u; return d * (la + (lb - la) * u)
def solve(p, ratio=.515):
    """Shoulder, elbow, wrist (in arm lengths, out/down/forward) and the frame of the hand."""
    T = p.hand; D = float(np.linalg.norm(T)); a, b = ratio, 1 - ratio; d = min(max(D, abs(a - b) + .08), .995); u = unit(T); e = p.elbow - u * (p.elbow @ u); e = unit(e) if np.linalg.norm(e) > .05 else unit(np.cross(u, V(0, 0, 1))); c = (a * a + d * d - b * b) / (2 * d); E = u * c + e * math.sqrt(max(0, a * a - c * c)); H = u * d
    if p.frame is None: x = p.point if p.point is not None else unit(H - E); n = unit(p.palm - x * (p.palm @ x)); F = np.stack([x, np.cross(x, n), n], 0)
    else: F = p.frame
    if p.rock:
        k = unit(F[2]); w = math.radians(p.rock) * math.sin(p.phase); H = E + spin(H - E, k, w); F = np.stack([spin(v, k, w * 1.15 + math.radians(p.rock) * .35 * math.sin(p.phase - 1.1)) for v in F], 0)
    return E, H, F, max(0., D - .995)
class Act:
    """What an arm does over a shot."""
    def __init__(s, marks, arms=None, soft=.05): s.fit = lambda p: arms.fit(p) if arms else POSES[p] if isinstance(p, str) else p; s.marks = [(m[0], m[1] if callable(m[1]) else s.fit(m[1]), m[2] if len(m) > 2 else 10) for m in marks]; s.soft = soft
    def raw(s, f):
        k = max([i for i, m in enumerate(s.marks) if m[0] - m[2] <= f] or [0]); t, b, n = s.marks[k]
        room = min(n * .9, s.marks[k + 1][0] - s.marks[k + 1][2] - t) if k + 1 < len(s.marks) else n * .9          # a little past and back, and over before the next change begins
        if not k or f >= t + max(0, room): return b, b, 1., f - t, t
        a = s.marks[k - 1][1]; u = (f - t + n) / n; q = (f - t) / max(1e-6, room); v = u * u * (3 - 2 * u) if u < 1 else 1 + s.soft * room / (n * .9) * math.sin(q * math.pi) * (1 - q); return a, b, v, f - t, t
    def at(s, f):
        a, b, u, since, t = s.raw(f); a0, b0 = a, b; a, b = (s.fit(q(f)) if callable(q) else q for q in (a, b)); o = SimpleNamespace(**b.__dict__); on = min(1, max(0, (since + 5) / 8)); o.rock = b.rock * on; o.phase = 2 * math.pi * (f - t) / max(1, b.beat)
        if a0 is b0: return o
        A, B = solve(SimpleNamespace(**dict(a.__dict__, rock=0))), solve(SimpleNamespace(**dict(b.__dict__, rock=0))); o.hand = slew(A[1], B[1], u); e = slew(unit(A[0] - A[1] * .5), unit(B[0] - B[1] * .5), u); o.elbow = unit(e); o.lift = a.lift + (b.lift - a.lift) * u
        a2, b2, w, *_ = s.raw(f - 2); w = w if a2 is a0 and b2 is b0 else 0.                       # the wrist is late, the fingers later still
        a3, b3, v, *_ = s.raw(f - 3); v = v if a3 is a0 and b3 is b0 else 0.; o.frame = turned(A[2].T, B[2].T, w).T; o.shape = a.shape + (b.shape - a.shape) * min(1, v)
        E, H, F, _ = solve(SimpleNamespace(**dict(o.__dict__, rock=0))); k = unit(H - E); q = lambda P: math.acos(max(-1, min(1, float(P[2][0] @ unit(P[1] - P[0]))))); most = max(math.radians(48), q(A) + (q(B) - q(A)) * u); w = math.acos(max(-1, min(1, float(F[0] @ k))))
        if w > most and w < 3.1: ax = unit(np.cross(k, F[0])); o.frame = np.stack([spin(c, ax, most - w) for c in F], 0)      # late, but never bent further back than a wrist goes
        if a.rock and u < 1: o.rock = max(o.rock, a.rock * (1 - u) ** 2); o.beat = a.beat; o.phase = 2 * math.pi * (f - next(m[0] for m in s.marks if m[1] is a0)) / a.beat
        return o
def stroll(S, p, near=True, shape='relaxed', swing=1., out=.10, bend=0.):
    """The arm of a walk, as a pose. swing: 1 as the walk has it, less for an arm that carries something; bend: radians more at the elbow."""
    k = 1 if near else -1; b, late = S.beat(p) * k * swing, S.beat(p - .07) * k * swing; a, e = S.swing * b + S.back, S.elbow + .22 * b + bend; t = a + e - .34 * (b - late); D = lambda w: V(0, math.cos(w), math.sin(w)); E = D(a) * .515; H = E + D(a + e) * .485 + V(out, 0, 0)
    H = H * min(1., .985 / np.linalg.norm(H)); q = pose(H, (0, 0, -1), D(t) + V(-.03, 0, 0), (-1, 0, -.12), shape); q.elbow = unit(E + V(out * .7, 0, 0)); return q
class Prop:
    """Something to hold: its drawing, upright, held at 0,0."""
    def __init__(s, items, size=1., hang=False, at=(35, 2, 9)): s.items, s.size, s.hang, s.at = items, size, hang, V(*at)
    dx = dy = 0.; k = 1.; flip = False
    def moved(s, dx, dy, k, flip=False):
        """The same thing a little beside the hand, k times as large, or the other way round: on its way from one hand to another (engine/give.py)."""
        q = Prop(s.items, s.size, s.hang, s.at); q.dx, q.dy, q.k, q.flip = dx, dy, k, flip; return q
    def lay(s, n, F, H, view, k, x, y, z, swing=0.):
        from .stride import put
        g = view(H + (s.at @ F) * k); up = view(H + (s.at @ F) * k + F[1] * 20)[:2] - g[:2]; l = float(np.hypot(*up)) / 20
        a, sq = (swing, 1.) if s.hang else (math.degrees(math.atan2(up[0], -up[1])), max(.12, l)); return put(s.items, x + g[0] * z + s.dx, y + g[1] * z + s.dy, s.size * z * g[3] * s.k, n + 'p_', flip=s.flip, turn=a, warp=lambda i, j: (i, j * sq))
# ---------------------------------------------------------------- the arm
class Arms:
    def __init__(s, shoulder=(76, -392, 0), upper=72, fore=68, width=(62, 60, 56), coat=('coat', 'coats'), skin=('skin', 'skinsh'), far=None, farskin=None, inside=None, size=.8, mitten=False, line='inkb', w=2.2, cuff=26, folds=None, web=.8, lens=900., thick=40, splay=0., marks=None, drape=0.):
        s.sh, s.upper, s.fore, s.width, s.coat, s.skin, s.far, s.farskin, s.size, s.mitten, s.line, s.w, s.cuff, s.folds, s.web, s.lens, s.thick, s.splay = shoulder, upper, fore, width, coat, skin, far or coat, farskin or skin, size, mitten, line, w, cuff, folds, web, lens, thick, splay; s.inside = inside or s.far[1]; s.marks = marks or {}; s.drape = drape
    def fit(s, p):
        """A pose made to measure: the fingertips on the mark it touches, the hand held off by a wide coat."""
        p = POSES[p] if isinstance(p, str) else p; L = s.upper + s.fore
        if p.frame is not None: return p
        q = SimpleNamespace(**p.__dict__); low = min(1, max(0, (p.hand[1] - .75) / .2)); q.hand = p.hand + V(s.splay * low, 0, 0)
        if p.touch in s.marks: q.hand = (V(*s.marks[p.touch]) - V(*s.sh) - p.point * 54 * s.size) / L; q.touch = None
        q.splayed = True; return q
    def joints(s, side, p, turn):
        """Shoulder, elbow, wrist and hand frame, turned with the body: across, down, toward us."""
        p = p if getattr(p, 'splayed', 0) else s.fit(p); L = s.upper + s.fore; E, H, F, short = solve(p, s.upper / L); m = V(1 if side == 'l' else -1, 1, 1); a = math.radians(turn); R = lambda v: V(v[0] * math.cos(a) + v[2] * math.sin(a), v[1], v[2] * math.cos(a) - v[0] * math.sin(a)); S = V(s.sh[0], s.sh[1] - p.lift * L, s.sh[2])
        return [R((S + q * L) * m) for q in (V(0, 0, 0), E, H)], np.array([R(f * m) for f in F]), p, short
    def view(s, q): k = 1 + q[2] / s.lens; return V(q[0] * k if s.lens else q[0], s.sh[1] + (q[1] - s.sh[1]) * k, q[2], k)
    def draw(s, side, p, turn=0, x=0, y=0, z=1., on=None, warp=None, front=None, pre='', cape=None, hold=None, swing=0.):
        """Lines for a .keys drawing: (what goes behind the body, what goes in front of it). front= settles which by hand."""
        from .keys import limb
        (S, E, H), F, p, _ = s.joints(side, p, turn); v = z ** .8; n = f'{pre}{side}'; far = S[2] < -.7 * s.sh[0]; coat, skin = (s.far, s.farskin) if far else (s.coat, s.skin); W0 = s.view
        def view(q): a = W0(q); b = warp(a[0], a[1]) if warp else a[:2]; return V(b[0], b[1], a[2], a[3])
        PT = lambda Q, c='': ' '.join(f'{x + a * z:.2f},{y + b * z:.2f}{c}' for a, b in Q); J = [view(q) for q in (S, E, H)]; W = [w * j[3] for w, j in zip(s.width, J)]; u = unit(H - E); R = s.width[2] / 2 + 2.5; e1 = unit(np.cross(u, V(0, 0, 1)) if abs(u[2]) < .98 else np.cross(u, V(0, 1, 0))); e2 = np.cross(u, e1)
        ring = lambda c, r: G.Polygon([view(c + r * (math.cos(t) * e1 + math.sin(t) * e2))[:2] for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)]).buffer(.4); mouth = ring(H + u * 3, R); band = unary_union([mouth, ring(H - u * s.cuff, R)]).convex_hull; out = []; toward = u[2] > .02
        U, L, core = flesh(p.shape, F, H - u * 4, s.size, view, s.mitten); h2 = J[2][:2]; d2 = unit(J[2][:2] - J[1][:2])
        if toward:                                                                          # we look into the sleeve: the hand comes out of the opening
            nn = V(-d2[1], d2[0]); half = G.Polygon([h2 - nn * 400, h2 + nn * 400, h2 + nn * 400 - d2 * 400, h2 - nn * 400 - d2 * 400]); lip = band.difference(mouth.buffer(-1.6)).intersection(half).difference(core.rest.buffer(.5)); tucked = unary_union([lip, G.Point(h2).buffer(.01)]); V2 = U.difference(tucked)
            U2 = big(V2)
            if not U2.is_empty: L = [(k, q) for k, l in L for q in strands(G.LineString(l).intersection(U2.buffer(-.8)))]; U = U2
        hand = [f'      fill {n}hand {skin[0]} w={1.5 * v:.2f} c=ink of={n}arm shade={skin[1]},{6 * z:.1f},{-3 * z:.1f} : {PT(list(U.simplify(.1).exterior.coords)[:-1], "!")}'] + [f'      line {n}h{k} {(1.5 if m != "kn" else 1.1) * v:.2f} c={s.line if m in ("kn", "life") else "ink"} t={".08,.35" if m not in ("kn", "life") else ".4,.6"} in={n}hand : {PT(l, "!" if m not in ("kn", "life") else "")}' for k, (m, l) in enumerate(L)]
        if hold:
            T = hold.lay(n, F, H - u * 4, view, s.size, x, y, z, swing)
            if F[2][2] > 0 and not core.over.is_empty:                                       # the palm is toward us: the fingers close over the thing
                O = [g for g in getattr(core.over, 'geoms', [core.over]) if g.area > 2]; e = [q for g in O for q in strands(g.exterior.difference(core.roots))]
                hand = hand + T + [f'      fill {n}fg{k} {skin[0]} w=0 shade={skin[1]},{4 * z:.1f},{-2 * z:.1f} : {PT(list(g.simplify(.1).exterior.coords)[:-1], "!")}' for k, g in enumerate(O)] + [f'      line {n}fe{k} {1.5 * v:.2f} c=ink t=.05,.05 : {PT(q, "!")}' for k, q in enumerate(e + [c for _, l in L for c in strands(G.LineString(l).intersection(core.over)) if _ not in ("kn", "life")])]
            else: hand = T + hand
        nearer = [a[2] for a in (E, H)]; ahead = front if front is not None else (H[2] - S[2] > -.2 * (s.upper + s.fore) if math.cos(math.radians(turn)) > .5 else max(nearer) - S[2] > .1 * (s.upper + s.fore) if math.cos(math.radians(turn)) < -.5 else S[2] > 0 or (H[2] > 0 and E[2] > 0))
        away = u[2] <= -.3; end = view(H - u * s.cuff)[:2] if away else J[2][:2]; Q = PT([J[0][:2], J[1][:2], end]); own = ahead and on and not (cape and s.drape); run = f' run={coat[1]}' if S[0] < -.45 * s.sh[0] else ''; arm = [f'      limb {n}arm {coat[0]} {Q} {",".join(f"{q * z:.1f}" for q in W)} bend=.42 w={s.w * v:.2f}' + (f' taper=.34 root=.62 cap=0 web={s.web}{run}' if own else '') + f' shade={coat[1]},{9 * z:.1f},{-2 * z:.1f}' + (f' folds={coat[1]},{s.folds}' if s.folds else '') + (f' on={on}' if own else '')]
        a, b = J[0][:2] - J[1][:2], J[2][:2] - J[1][:2]; la, lb = np.hypot(*a), np.hypot(*b); folded = float(unit(a) @ unit(b)) if la > 4 and lb > 4 else -1    # a forearm laid back over the upper arm needs its own edge
        if folded > .1:
            up, fo = pill([J[0][:2], J[1][:2]], (W[0] / 2, W[1] / 2)), pill([J[1][:2], J[2][:2]], (W[1] / 2, W[2] / 2)); over = H[2] + E[2] > S[2] + E[2]; top, low = (fo, up) if over else (up, fo); e = top.exterior.intersection(low.buffer(-1.2)).difference(G.Point(J[1][:2]).buffer(W[1] * .62))
            arm += [f'      line {n}el{k} {s.w * .9 * v:.2f} c=ink t=.05,.4 in={n}arm : {PT(q if np.hypot(*(q[0] - J[1][:2])) > np.hypot(*(q[-1] - J[1][:2])) else q[::-1], "!")}' for k, q in enumerate(strands(e)) if np.hypot(*np.diff(q, axis=0).T).sum() > .5 * W[1]]
        if ahead and cape and s.drape:                                                         # the cape lies on the upper arm to the elbow; the forearm comes out of it
            d = unit(E - S); lift = min(1., max(0., 1 - float(d @ V(0, 1, 0))) / .5); t = .93 - .27 * lift; w1 = s.drape / 2; c3 = S + (E - S) * t; r = min(la, lb) * .42; c = V(*curve(J[0][:2], J[1][:2], J[2][:2], r, t)); sh_ = c - view(c3)[:2]; kk = view(c3)[3]      # the hem slides up the arm as it lifts, and stays on the bend of the sleeve
            f1 = unit(np.cross(d, V(0, 0, 1)) if abs(d[2]) < .98 else np.cross(d, V(0, 1, 0))); f2 = np.cross(d, f1); hem = G.Polygon([view(c3 + w1 * (math.cos(t_) * f1 + math.sin(t_) * f2))[:2] + sh_ for t_ in np.linspace(0, 2 * math.pi, 40, endpoint=False)]).buffer(.3); open_ = d[2] > .02
            M = J[0][:2] + (c - J[0][:2]) * .55; M = V(*curve(J[0][:2], J[1][:2], J[2][:2], r, t * .55)); dw = [s.width[0] * J[0][3], (s.width[0] * .45 + 2 * w1 * .55) * J[0][3], 2 * w1 * kk]; D = limb(SimpleNamespace(W=np.array(dw), opt=dict(bend=.3)), np.array([J[0][:2], M, c]))
            cut = D.difference(hem.buffer(-1)) if open_ else unary_union([D, hem]); fa = pill([J[1][:2] + (J[2][:2] - J[1][:2]) * .45, J[2][:2]], ((W[1] + W[2]) / 4, W[2] / 2)); over = H[2] + 6 > S[2]
            if over: cut = cut.difference(fa)
            root_ = pill([J[0][:2], J[0][:2] + (c - J[0][:2]) * .5], (W[0] / 2 + 2 * s.w * v / z, W[0] / 2 + 2 * s.w * v / z)); dd = unit(c - M); nn = V(-dd[1], dd[0]); front_ = G.Polygon([c + nn * 400, c - nn * 400, c - nn * 400 + dd * 400, c + nn * 400 + dd * 400]); root_ = root_.difference(front_).difference(hem); cut = big(unary_union([cut, root_.difference(fa) if over else root_]).buffer(.05)); lip_ = hem.exterior.intersection(front_); lip_ = lip_.difference(fa) if over else lip_; root = 2.2 - 1.55 * lift ** .6
            back_ = [f'      limb {n}drape {coat[0]} {PT([J[0][:2], M, c])} {",".join(f"{a * z:.1f}" for a in dw)} bend=.3 w={s.w * v:.2f} taper=.3 root={root:.3f} cap=0 whole=0 web={s.web}{run} shade={coat[1]},{9 * z:.1f},{-2 * z:.1f} on={cape}', f'      fill {n}cut {coat[0]} a=0 w=0 : {PT(list(cut.exterior.coords)[:-1], "!")}']
            mouth_ = [f'      fill {n}dh {s.inside} w={s.w * v:.2f} c=ink : {PT(list(hem.simplify(.1).exterior.coords)[:-1], "!")}'] if open_ and d[2] > .06 else []; arm[0] += f' less={n}cut'
            arm = back_ + mouth_ + arm + ([] if open_ else [f'      fill {n}hf {coat[0]} w=0 : {PT(list(hem.simplify(.1).difference(fa if over else G.Point(1e6, 0)).exterior.coords)[:-1], "!")}'] if big(hem.difference(fa)).geom_type == 'Polygon' and hem.difference(fa).geom_type == 'Polygon' else []) + [f'      line {n}hm{k} {s.w * 1.05 * v:.2f} c=ink t=.12,.12 min=.5 : {PT(q, "!")}' for k, q in enumerate([q for q in strands(lip_)] if not open_ else [])]
        if away:                                                                            # seen from behind, the sleeve runs into the cuff along a curve
            cap = ring(H - u * s.cuff, s.width[2] / 2); nn = V(-d2[1], d2[0]); past = G.Polygon([end + nn * 400, end - nn * 400, end - nn * 400 + d2 * 400, end + nn * 400 + d2 * 400])
            arm += [f'      fill {n}end {coat[0]} : {PT(list(cap.buffer(-s.w * v * .4 / z).simplify(.1).exterior.coords)[:-1], "!")}'] + [f'      line {n}en{k} {s.w * v:.2f} c=ink t=0,0 min=1 : {PT(q, "!")}' for k, q in enumerate(strands(cap.exterior.intersection(past)))]
        band_ = [f'      fill {n}cuff {coat[0]} of={n}arm w={s.w * .9 * v:.2f} c=ink shade={coat[1]},{8 * z:.1f},{-2 * z:.1f} : {PT(list(band.simplify(.15).exterior.coords)[:-1], "!")}']; hole = [f'      fill {n}hole {s.inside} w={s.w * .8 * v:.2f} c=ink : {PT(list(mouth.simplify(.1).exterior.coords)[:-1], "!")}'] if u[2] > .06 else []
        out = arm + band_ + hole + hand if toward else hand + arm + band_ if u[2] > -.3 else hand + band_ + arm; return ([], out) if ahead else (out, [])
    def pendulum(s, act, frames, side='l', turn=0, extra=None, period=26, damp=.10):
        """How far a hanging thing swings, in degrees, frame by frame: it is left behind when the hand moves off and swings on when it stops. extra(f): how far the whole figure has moved."""
        X = [s.joints(side, act.at(f), turn)[0][2][0] + (extra(f) if extra else 0) for f in range(frames)]; a = w = 0.; out = []; k = (2 * math.pi / period) ** 2
        for f in range(frames): acc = X[min(f + 1, frames - 1)] - 2 * X[f] + X[max(f - 1, 0)]; w += -k * a - acc * .55 - damp * w; a += w; out.append(max(-32., min(32., -a)))
        return out
    def check(s, act, frames, turn=0, side='l', body=None):
        """What goes wrong over a shot. body: half the width and half the depth of the body at the chest."""
        bad = []; last = None; bw, bd = body or (s.sh[0] * .8, s.thick * .8); L = s.upper + s.fore; T = turn if callable(turn) else lambda f: turn
        for f in range(frames):
            (S, E, H), F, p, short = s.joints(side, act.at(f), 0); tip = H + F[0] * 60 * s.size
            if short > .03: bad.append(f'{f}: the hand cannot get there, {short * L:.0f} too far')
            for nm, q in (('hand', H), ('fingers', tip)):
                if s.sh[1] - 5 < q[1] < s.sh[1] + 1.6 * L and (q[0] / bw) ** 2 + (q[2] / bd) ** 2 < .72: bad.append(f'{f}: the {nm} go into the body' if nm == 'fingers' else f'{f}: the hand goes into the body')
            if math.degrees(math.acos(max(-1, min(1, float(F[0] @ unit(H - E)))))) > 100: bad.append(f'{f}: the wrist is broken')
            if last is not None and max(np.linalg.norm(H - last[0]), np.linalg.norm(tip - last[1])) > .55 * L: bad.append(f'{f}: the hand jumps')
            last = H, tip
        return bad
def sheet(fn, z=2.0):
    """Every hand, from the back, the palm, the thumb's edge and end on."""
    import skia; from .keys import art, Item, trace
    N = list(SHAPES) + ['mitten']; w, h = 190, 220; s = skia.Surface(w * len(N), h * 5); c = s.getCanvas(); c.clear(0xffd9cdbb); C = dict(ink='#1a0f1c', inkb='#4a2230', skin='#cb8a60', skinsh='#a8674a')
    for i, n in enumerate(N):
        for j, F in enumerate(([(0, -1, 0), (1, 0, 0), (0, 0, -1)], [(0, -1, 0), (-1, 0, 0), (0, 0, 1)], [(0, -1, 0), (0, 0, 1), (1, 0, 0)], [(.25, -.2, 1), (1, 0, -.25), (.05, 1, .2)], [(.6, -.75, .3), (-.6, -.62, -.4), (.5, .1, .85)])):
            F = [unit(V(*f)) for f in F]; F[2] = unit(F[2] - F[0] * (F[2] @ F[0])); t = np.cross(F[0], F[2]); F[1] = t if t @ F[1] > 0 else -t; view = lambda q: V(q[0], q[1], q[2], 1 + q[2] / 900); U, L, _ = flesh(SHAPES.get(n, SHAPES['relaxed']), np.array(F), V(0, 0, 0), z, view, n == 'mitten'); o = V(w * i + w / 2, h * j + (180 if j < 3 else 120)); P = lambda q: ' '.join(f'{a + o[0]:.2f},{b + o[1]:.2f}!' for a, b in q)
            D = [Item('fill', 'h', ['skin', 'w=2.4', 'c=ink', 'shade=skinsh,8,-4'], P(list(U.exterior.coords)[:-1]))] + [Item('line', f'l{k}', ['2.2', 'c=ink', 't=.08,.35', 'in=h'], P(l)) for k, (_, l) in enumerate(L)]; art(c, [(d, trace(d)) for d in D], C)
        c.drawString(n, w * i + 8, 16, skia.Font(None, 14), skia.Paint(Color=0xff333333))
    s.makeImageSnapshot().save(fn, skia.kPNG)
if __name__ == '__main__':
    import sys; sheet(sys.argv[1] if len(sys.argv) > 1 else 'out/hands_any_view.png')
