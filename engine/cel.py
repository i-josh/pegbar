"""Cel drawing: contours with real corners, thick-thin ink, and shadow and light shapes clipped to the part they fall on.
A drawing is text: "x,y x,y x,y! ..." where ! marks a corner. Points are bent by a warp first, then curved, so lines stay clean at every pose."""
import math, functools, skia
import numpy as np
from .geom import spline
from .draw import col, paint, ink, op, poly
LINE = '#120b0c'

@functools.lru_cache(None)
def parse(s, off=(0, 0), k=1.0):
    P, C = [], []
    for t in s.split(): C.append(t.endswith('!')); x, y = t.rstrip('!').split(','); P.append((float(x) * k + off[0], float(y) * k + off[1]))
    return np.array(P), tuple(C)
def curve(P, C, closed=True, n=9):
    ix = [i for i, c in enumerate(C) if c]
    if closed:
        if not ix: return np.vstack([spline(P, True, n), P[:1]])
        r = ix[0]; P = np.vstack([P[r:], P[:r + 1]]); C = list(C[r:]) + list(C[:r]) + [True]
    ix = sorted({0, len(P) - 1} | {i for i, c in enumerate(C) if c}); out = []
    for a, b in zip(ix, ix[1:]): S = spline(P[a:b + 1], n=n); out.append(S if b == ix[-1] else S[:-1])
    return np.vstack(out)
def path(L, closed=True): return poly(L, closed)
def stroke(c, p, w, color=LINE, a=1.0, drop=.30):
    """Contour ink, heavier on the lower right, with crisp corners."""
    q = paint(color, a); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w); q.setStrokeJoin(skia.Paint.kMiter_Join); q.setStrokeMiter(5); q.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, q)
    if drop: c.save(); c.translate(w * drop, w * drop); c.drawPath(p, q); c.restore()

class Pen:
    """Draws parts written in one coordinate frame through one warp."""
    def __init__(s, c, off, warp, k=1.0): s.c, s.off, s.warp, s.k = c, off, warp, k
    def pts(s, d, closed=True, warp=None, n=9): P, C = parse(d, s.off, s.k); return curve((warp or s.warp)(P.copy()), C, closed, n)
    def path(s, d, warp=None): return path(s.pts(d, warp=warp))
    def fill(s, d, color, a=1.0, warp=None, blur=0): p = s.path(d, warp); s.c.drawPath(p, paint(color, a, blur)); return p
    def line(s, d, w=5, taper=(.35, .35), color=LINE, a=1.0, warp=None, minw=.18): ink(s.c, s.pts(d, False, warp), w, color, a, taper, minw, dense=True)
    def part(s, d, color, w=6.5, warp=None, shades=(), rim=None, line=LINE, extra=None, seam=False):
        """fill -> clipped shadow shapes -> rim light -> ink. shades: (drawing, colour, alpha[, blur])"""
        p = s.path(d, warp) if isinstance(d, str) else d; c = s.c; c.drawPath(p, paint(color)); c.save(); c.clipPath(p, True)
        for q in shades: s.fill(q[0], q[1], q[2], warp, q[3] if len(q) > 3 else 0)
        if extra: extra(c)
        if rim: S = skia.Path(p); S.offset(rim[1], rim[2]); c.drawPath(op(p, S, '-'), paint(rim[0], rim[3] if len(rim) > 3 else 1))
        c.restore()
        if w: stroke(c, path(s.pts(d, False, warp), False) if seam else p, w, line)                        # seam: the join to the next part carries no ink
        return p
