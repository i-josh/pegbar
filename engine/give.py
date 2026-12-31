"""One person hands a thing to another in one shot: `2 miso gives parcel to bo`.

Both are seen from the side, face to face. The engine looks for one place that the near hand of each can reach, bends whoever has to come down or forward, and only as far as
needed; the one holds it out, the other's hand comes, opens and closes on it, for a moment both have it, then the first lets go. The thing is drawn once, by whoever is further back
while both hands are on it, and it neither jumps, nor changes its size, nor turns over when it changes hands."""
import math, re
from types import SimpleNamespace as NS
import numpy as np
from .arms import pose
OUT, HAS, SHUT, OPEN, GONE, DRAW, HOME, END = 22, 30, 37, 44, 64, 48, 74, 78        # frames from the start: held out; the other hand is there; it has closed; the first opens; is back; the second draws it in; has it at the side; upright again
CUP = (.26, .24, .26, .30, .04, 16, .40, .20)                                           # a hand that is about to take something, or has just let it go
ROOM = 90.                                                                             # between the two of them, in the picture: less, and the hands cover what they do
ease = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., u)))
def grip(C, p, bow, f, hand='r'):
    """Where a thing in the hand of C is held, in the picture, with the arm in pose p and the back bent by bow; and how large it is drawn."""
    A = C.actor; a = A.arms; J, F, _, _ = a.joints(hand, p, 90); u = (J[2] - J[1]) / max(1e-9, np.linalg.norm(J[2] - J[1])); g = a.view(J[2] - u * 4 + (np.array((35., 2., 9.)) @ F) * a.size)
    S = A.S; S.bow, S.settle = bow, C.gait.settle[f]
    try: x, y = S.lean(C.gait.phase[f])(g[0], g[1])
    finally: S.bow = S.settle = 0.
    return np.array([C.px[f] + C.dir * C.s * x, C.y + C.s * y]), C.s * g[3]
def reach(C, M, bow, f, shape='grip', up=-.25):
    """The arm that puts the grip of C at M, and how much of its length that takes."""
    h = np.array([.16, .35, .65]); L = (C.actor.arms.upper + C.actor.arms.fore) * C.s; e = [9., 9.]
    for _ in range(16):
        p = pose(h, (.45, .85, -.35), (-.08, up, 1), (-1, 0, -.12), shape); n = float(np.linalg.norm(h))
        if n > 1.6: break
        e = M - grip(C, p, bow, f)[0]
        if abs(e[0]) + abs(e[1]) < .3: break
        h = h + np.array([0, e[1], e[0] * C.dir]) / L * .9
    return p, float(np.linalg.norm(h)) if abs(e[0]) + abs(e[1]) < 2 else 9.
def meet(A, B, f):
    """The place where both hands can be, and how far each bends for it; None if there is none."""
    front = lambda C: C.px[f] + C.dir * C.actor.half * .84 * C.s; sh = lambda C: C.y + C.actor.arms.sh[1] * C.s; a, b = front(A), front(B); low, high = max(sh(A), sh(B)), min(sh(A), sh(B)); best = None; apart = .10 * (A.actor.arms.size * A.s + B.actor.arms.size * B.s) * 60
    if (b - a) * A.dir < ROOM: return None
    for i in range(5):
        x = a + (b - a) * (.1 + .2 * i)
        for y in np.linspace(low - .35 * (low - high) - 14, low + 44 * A.s, 5):
            M = np.array([x, y]); Q = []
            for C, up in ((A, -.25), (B, .05)):
                q = None
                for bow in np.arange(0, .37, .04):
                    p, n = reach(C, M - (C.dir * apart, 0), bow, f, up=up)
                    if .45 < n < .93: q = (3 * bow + max(0, n - .85) * 4, bow, p); break
                Q.append(q)
            if None in Q: continue
            c = Q[0][0] + Q[1][0] + abs(y - low - 12) / 120
            if best is None or c < best[0]: best = (c, M, Q)
    return best and NS(M=best[1], bow={A.who: best[2][0][1], B.who: best[2][1][1]}, apart=apart)
def settle(S, Fault):
    """Before anybody is drawn: whether it can be done, and where."""
    G = S.give; A, B = S.cast[G.who], S.cast[G.to]; t = G.t; say = f'{G.who} gives {G.item} to {G.to}'
    if A.body != 'side' or B.body != 'side' or A.dir == B.dir or (B.px[t] - A.px[t]) * A.dir < 0:
        l, r = (A, B) if A.px[t] < B.px[t] else (B, A); raise Fault(f'"{say}" is seen from the side, face to face; let {l.who} stand facing right and {r.who} facing left')
    if S.size in ('far', 'close'): raise Fault(f'"{say}" is {"too small to be seen in a far shot" if S.size == "far" else "wider than a close shot"}; make it wide, full or medium')
    if t + GONE + 4 > S.n: raise Fault(f'"{say}" takes 3s; begin it by {max(0, S.n - GONE - 4) / 24:.1f}s, or make the shot {(t + GONE + 4) / 24:.1f}s long')
    for C in (A, B):
        f = next((f for f in range(t, min(S.n, t + END)) if C.gait.settle[f] < 1), None)
        if f is not None: raise Fault(f'{C.who} is still walking or sets off while "{say}" goes on, at {f / 24:.1f}s; both have to stand from {t / 24:.1f}s to {(t + END) / 24:.1f}s')
    m = meet(A, B, t)
    if not m:
        x0 = B.px; d0 = abs(B.px[t] - A.px[t])
        for k in sorted(range(-40, 41), key=abs):
            B.px = [v - x0[t] + (round(x0[t] / 12.8) + k) * 12.8 for v in x0]
            if (B.px[t] - A.px[t]) * A.dir > .8 * (A.actor.half * A.s + B.actor.half * B.s) and meet(A, B, t): x = B.px[t] / 12.8; B.px = x0; raise Fault(f'{G.who} and {G.to} stand too {"far apart" if abs(x * 12.8 - A.px[t]) < d0 else "close"} for "{say}"; put {G.to} at {x:.0f}')
        B.px = x0; raise Fault(f'{G.who} and {G.to} cannot reach each other; cut, and let {G.to} hold the {G.item} in the next shot')
    G.M, G.bow = m.M, m.bow; order = list(S.cast); G.over = t + (SHUT if order.index(G.to) < order.index(G.who) else OPEN + 3); A.gives = B.takes = G
    G.pose = {}
    for C, up in ((A, -.25), (B, .05)):
        at = lambda s, d: reach(C, m.M - (C.dir * (m.apart + d * C.s * C.actor.arms.size), 0), m.bow[C.who], t, s, up); off = next((q[0] for d in (46, 36, 26, 16) if .42 < (q := at(CUP, d))[1] < .95), at(CUP, 8)[0]); G.pose[C.who] = dict(grip=at('grip', 0)[0], open=at(CUP, 6)[0], off=off)
    a, b = G.bow[A.who], G.bow[B.who]; A.bend = [(t - 1, 0.), (t + OUT, a), (t + OPEN + 2, a), (t + GONE + 8, 0.)]; B.bend = [(t + 6, 0.), (t + HAS, b), (t + DRAW, b), (t + END, 0.)]
def marks(C, t, base):
    """What the near arm does: marks for an Act."""
    p = C.actor and (C.gives or C.takes).pose[C.who]
    return [(t + OUT, p['grip'], OUT), (t + OPEN, p['open'], 6), (t + OPEN + 9, p['off'], 9), (t + GONE + 6, base, 17)] if C.gives else [(t + HAS - 4, p['off'], 20), (t + HAS + 3, p['open'], 7), (t + SHUT + 1, p['grip'], 5), (t + HOME, base, HOME - DRAW)]
def eyes(C, D, G):
    """Where C looks while the thing changes hands: at it, and then at D. A look the page asks for in that time comes first."""
    t = G.t; mood = C.mood; first = C.gives; far = lambda X: (X.px[t] + X.dir * X.actor.half * .3 * X.s, X.y - X.actor.eye * X.s); e = far(C)
    if any(v in ('looks', 'glances') and t - 6 <= u <= t + END for u, v, q in C.acts): return
    def to(p): a = math.atan2(p[1] - e[1], abs(p[0] - e[0])); return (.3 * math.cos(a), max(-.9, min(.9, 1.1 * math.sin(a))))
    thing, face_ = to(G.M + (0, 30 * C.s)), to(far(D)); a, b, c, d = (t + 2, t + 9, t + SHUT, t + SHUT + 6) if first else (t + 7, t + 14, t + DRAW + 6, t + DRAW + 12)
    def m(f):
        q = dict(mood(f)); g = q.get('gaze', (0., 0.)); u, v, w = ease((f - a) / (b - a)), ease((f - c) / (d - c)), 1 - ease((f - t - END - 14) / 8); q['gaze'] = tuple(g[i] + (thing[i] + (face_[i] - thing[i]) * v - g[i]) * u * w for i in (0, 1)); return q
    C.mood = m
def passed(S, Fault):
    """When both are planned: where the thing is on every frame, who draws it, and how it hangs."""
    G = S.give; A, B = S.cast[G.who], S.cast[G.to]; t = G.t; A.hold, B.hold = {}, {}
    for f in range(S.n):
        a, za = grip(A, A.arms['r'].at(f), A.bow(f), f); b, zb = grip(B, B.arms['r'].at(f), B.bow(f), f); w = ease((f - t - HAS) / (OPEN - HAS)); at = a + (b - a) * w; z = za + (zb - za) * ease((f - t - DRAW) / 26); sw = A.dir * A.swing[f] * (1 - w) + B.dir * B.swing[f] * w
        C, own, zo = (A, a, za) if f < G.over else (B, b, zb); C.hold[f] = C.prop.prop.moved((at[0] - own[0]) * C.dir, at[1] - own[1], z / zo, C is B); C.swing[f] = sw * C.dir; C.hold[f].at_ = at
    eyes(A, B, G); eyes(B, A, G)
    G.touch = max(float(np.hypot(*(grip(A, A.arms['r'].at(f), A.bow(f), f)[0] - grip(B, B.arms['r'].at(f), B.bow(f), f)[0]))) for f in range(t + SHUT, t + OPEN - 5))
def check(S, L):
    """What is wrong with the thing as it stands in the drawing L of the shot: there twice or not at all, a jump, another size, hands that do not meet."""
    G = S.give; bad = []; seen = {}; who = f = None; flip = False; say = f'{G.who} gives {G.item} to {G.to}'
    for l in L:
        q = l.split()
        if not q: continue
        if q[0] == 'layer': who, flip, f = q[1], False, None
        elif q[0] == 'mirror': flip = True
        elif q[0] == 'key': m = re.fullmatch(r'k(\d+)', q[1]); f = int(m[1]) if m else None
        elif f is not None and who in (G.who, G.to) and len(q) > 2 and re.match('[lr]p_', q[1]) and ' : ' in l: P = np.array([[float(v) for v in p.rstrip('!').split(',')[:2]] for p in l.split(' : ')[1].split()]); seen.setdefault(f, {}).setdefault(who, []).append(np.abs(P - (1280 if flip else 0, 0)))
    n = next((f for f in range(S.n) if len(seen.get(f, {})) != 1), None)
    if n is not None: return [f'{n}: "{say}": the {G.item} is {"there twice" if len(seen.get(n, {})) > 1 else "gone"}']
    B = [np.concatenate(next(iter(seen[f].values()))) for f in range(S.n)]; X = np.array([(b.min(0) + b.max(0)) / 2 for b in B]); H = np.array([np.ptp(b[:, 1]) for b in B]); z = S.cast[G.who].s; a, b = max(1, G.t - 1), min(S.n - 1, G.t + END + 6)
    kick = [(float(np.hypot(*(X[f + 1] - 2 * X[f] + X[f - 1]))), f) for f in range(a, b)]; k = max(kick)
    if k[0] > 10 * z: bad.append(f'{k[1]}: "{say}": the {G.item} jumps {k[0]:.0f}')
    k = max((float(abs(H[f + 1] - H[f])), f) for f in range(a, b))
    if k[0] > 7 * z: bad.append(f'{k[1]}: "{say}": the {G.item} changes its size at once')
    if G.touch > 45 * z: bad.append(f'{G.t + SHUT}: "{say}": the hands are {G.touch:.0f} apart')
    return bad
