"""Jointed cartoon hand (three fingers and a thumb). Built in depth and inked in 2D, so palm, back, side and fist all come from one rig."""
import math, skia
import numpy as np
from .space import V3, unit, proj, spin
from .geom import lerp, clamp, tube, V
from .draw import *

# position in body space: out from the midline, down from the neck, forward. dir / palm: out, down, forward.
def P(pos, dir, palm, curl, spread=.12, thumb=.4, follow=0.0, osc=0.0, aim=0.0):
    return np.array([*pos, *dir, *palm, *curl, spread, thumb, follow, osc, aim], float)
POSES = {
    'clasp':  P((-1, 58, 45), (-.55, -.25, .8), (-.75, .1, -.45), (.55, .55, .6), .06, .5),
    'cup':    P((5, 50, 66), (-.30, -.10, 1), (-.25, -1, .1), (.26, .22, .26), .10, .30),
    'point':  P((26, 16, 74), (0, -.2, 1), (-.45, .9, 0), (.02, 1.0, 1.0), .04, .85, aim=1.0),
    'wave':   P((72, 10, 76), (.20, -1, .1), (-.15, .1, 1), (.04, .02, .04), .34, .05, osc=1.0),
    'cheeks': P((38, 4, 42), (-.35, -1, 0), (-1, 0, -.35), (.22, .2, .22), .16, .25),
    'hips':   P((56, 98, 4), (-.75, .35, .5), (-.4, .1, -.9), (.75, .8, .8), .05, .2),
    'reach':  P((20, 22, 80), (0, -.25, 1), (-.2, .95, .2), (.12, .10, .14), .26, .15),
    'fists':  P((14, 38, 48), (-.2, -.8, .6), (-.9, 0, -.2), (1.0, 1.0, 1.0), .0, .9),
    'chin':   P((12, 27, 62), (-.62, -.62, .10), (-.30, -.2, -.9), (.45, .95, .95), .05, .45),
    'open':   P((58, 62, 34), (.75, -.1, .5), (.1, -.75, .6), (.05, .02, .06), .30, .05),
}
def relaxed(pos): return P(pos, (0, 1, .15), (-1, 0, -.15), (.34, .40, .48), .05, .35, follow=.6)

SIZE = 1.30
SEG = ((7.2, 6.0, 4.6), (7.8, 6.6, 5.0), (6.8, 5.6, 4.4))
def solve_hand(wrist, d, n, side, curl, spread, thumb):
    """-> joints in depth. side: +1 character's left, -1 right. d along the hand, n out of the palm."""
    d = unit(d); n = unit(n - d * (n @ d)); t = np.cross(d, n) * side; k = SIZE
    m = wrist + d * 9.5 * k; fingers = []
    for i, lat in enumerate((6.4, 0.0, -6.2)):
        a = (1, 0, -1)[i] * spread; u = unit(d * math.cos(a) + t * math.sin(a)); ax = unit(np.cross(u, n)); q = m + d * (6.6 if i == 1 else 5.4) * k + t * lat * k; J = [q]
        c = clamp(curl[i], -.1, 1.05)
        for s, w in zip(SEG[i], (1.25, 1.65, 1.0)): u = spin(u, ax, c * w); q = q + u * s * k; J.append(q)
        fingers.append(np.array(J))
    b = m + t * 6.5 * k - d * 3.5 * k + n * 1.0; u = unit(t * .85 + d * .65); u2 = unit(d * .75 + n * .75 - t * .15); T = [b]
    for s, w in ((7.0, .55), (6.6, 1.0)): u3 = unit(lerp(u, u2, clamp(thumb * w * 1.25))); T.append(T[-1] + u3 * s * k)
    palm = [m + d * x * k + t * y * k + n * z for x, y in ((-6.5, 4.2), (4.6, 6.2), (4.9, -6.0), (-6.5, -4.4)) for z in (-2.2, 2.2)]
    return dict(palm=np.array(palm), fingers=fingers, thumb=np.array(T), n=n, d=d, m=m, wrist=wrist)

def hull(P):
    P = sorted(map(tuple, P)); 
    def half(Q):
        H = []
        for p in Q:
            while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) <= 0: H.pop()
            H.append(p)
        return H
    a, b = half(P), half(P[::-1]); return np.array(a[:-1] + b[:-1])
CIR = np.array([(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)])
def balls(pts, r): return hull(np.vstack([np.asarray(p)[:2] + CIR * r for p in pts]))

def draw_hand(c, H, C, lw=2.5):
    skin, ln, sh = C['skin'], C['skin_ln'], C['skin_sh']; k = SIZE; face = H['n'][2]
    palm = [proj(p) for p in H['palm']]
    def capsule(J, r0, r1, base):
        L = [proj(q) for q in J]
        L2 = [L[0]] + [q for a, q in zip(L, L[1:]) if math.hypot(*(q - a)) > .8]
        def body(g):
            if len(L2) < 2: return poly(L[0] + CIR * (r0 + g))
            path = poly(tube(L2, [r0 + g, (r0 + r1) / 2 + g, r1 + g], n=5))
            for q, r in ((L2[0], r0), (L2[-1], r1)): path = op(path, poly(q + CIR * (r + g)), '+')
            return path
        c.drawPath(body(lw), paint(ln)); B = body(0); c.drawPath(B, paint(skin)); c.save(); c.clipPath(B, True); S = skia.Path(B); S.offset(-2.6, -3.0); c.drawPath(op(B, S, '-'), paint(sh, .62)); c.restore()
        return L
    items = [(float(np.mean(J[1:, 2])), 'f', J) for J in H['fingers']] + [(float(np.mean(H['thumb'][1:, 2])), 't', H['thumb'])]
    pz = float(np.mean(H['palm'][:, 2])); behind = [i for i in items if i[0] < pz - 1.5]; front = [i for i in items if i[0] >= pz - 1.5]
    def fing(i):
        z, kind, J = i; r = (4.9, 4.2) if kind == 'f' else (4.9, 4.4); L = capsule(J, r[0] * k, r[1] * k, 0)
        return L
    for i in sorted(behind, key=lambda i: i[0]): fing(i)
    B = poly(balls(palm, 4.2 * k)); c.drawPath(poly(balls(palm, 4.2 * k + lw)), paint(ln)); c.drawPath(B, paint(skin))
    c.save(); c.clipPath(B, True); S = skia.Path(B); S.offset(-4, -4); c.drawPath(op(B, S, '-'), paint(sh, .6, blur=.6)); c.restore()
    for i in behind:                                                                # open the seam where an extended finger meets the palm
        J = i[2]; a = proj(J[0]); b = proj(J[1])
        if math.hypot(*(b - a)) > 3.5: c.drawPath(balls_path([lerp(a, b, -.35), lerp(a, b, .30)], 4.1 * k), paint(skin))
    for i in sorted(front, key=lambda i: i[0]):
        fing(i); J = i[2]; a = proj(J[0]); b = proj(J[1])
        if math.hypot(*(b - a)) > 3.5: c.drawPath(balls_path([lerp(a, b, -.45), lerp(a, b, .25)], 4.1 * k), paint(skin))
    if face > .55:                                                                  # palm creases
        m = proj(H['m']); d = proj(H['d']); ink(c, [m + V(-d[1], d[0]) * 5.5 + d * 2, m + d * -1, m - V(-d[1], d[0]) * 4.5 + d * 2.5], 1.5, ln, .45 * clamp((face - .55) * 3))
def balls_path(p, r): return poly(balls(p, r))
