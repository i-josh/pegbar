"""Turnable forms for a drawn character. A form is a stack of elliptical rings; its outline, and anything drawn on its surface, is worked
out for whatever angle it is seen from. Yaw 0 faces the viewer, +90 faces screen right."""
import math
import numpy as np, skia
from .geom import spline, clamp, tube
from .draw import poly, op
def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi
class View:
    """Forward tilt about the form's own shoulders-to-shoulders axis, then the turn."""
    def __init__(s, yaw, pitch=0.0, at=(0, 0), scale=1.0, roll=0.0, pivot=(0, 0), tilt=0.0, bend=None): s.tilt, s.bend = tilt, bend; s.yaw = wrap(yaw); s.cy, s.sy, s.cp, s.sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch); s.at, s.k, s.r, s.pv = np.array(at, float), scale, (math.cos(roll), math.sin(roll)), np.array(pivot, float)
    def __call__(s, P):
        P = np.atleast_2d(np.asarray(P, float)); x, y, z = P.T; y, z = y * s.cp + z * s.sp, z * s.cp - y * s.sp; X = x * s.cy + z * s.sy; Z = z * s.cy - x * s.sy; return s.flat(np.stack([X, y + s.tilt * Z], 1)), Z
    def flat(s, Q):
        if s.bend: Q = s.bend(Q)
        Q = (Q - s.pv) @ np.array([[s.r[0], s.r[1]], [-s.r[1], s.r[0]]]) + s.pv; return Q * s.k + s.at
class Loft:
    """rings: (y, half width, front reach, back reach), top to bottom."""
    def __init__(s, rings, n=10): K = spline(np.array(rings, float), n=n); s.K = K[np.concatenate([[True], np.diff(K[:, 0]) > 1e-6])]; s.y0, s.y1 = s.K[0, 0], s.K[-1, 0]
    def ring(s, y, grow=0.0): y = np.asarray(y, float); w, f, b = (np.interp(y, s.K[:, 0], s.K[:, i]) for i in (1, 2, 3)); return np.maximum(w, 1e-4) + grow, (f - b) / 2, np.maximum((f + b) / 2, 1e-4) + grow
    def at(s, th, y, grow=0.0): w, c, d = s.ring(y, grow); return np.stack(np.broadcast_arrays(w * np.sin(th), np.asarray(y, float), c + d * np.cos(th)), 1) if np.ndim(th) or np.ndim(y) else np.array([[w * math.sin(th), y, c + d * math.cos(th)]])
    def face(s, y, v, grow=0.0): w, _, d = s.ring(y, grow); return -np.arctan2(v.sy / w, v.cy / d)          # surface angle that points at the viewer
    def rel(s, th, y, v): return wrap(th - s.face(y, v))
    def edge(s, y, v, side, grow=0.0): return s.at(s.face(y, v, grow) + side * math.pi / 2, y, grow)
    def ys(s, a=None, b=None, n=34): a = s.y0 if a is None else a; b = s.y1 if b is None else b; return a + (b - a) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    def outline(s, v, a=None, b=None, grow=0.0, n=34): y = s.ys(a, b, n); return np.vstack([v(s.edge(y, v, 1, grow))[0], v(s.edge(y, v, -1, grow))[0][::-1]])
    def draw_on(s, pts, v, grow=0.0):
        """Points (angle, y) on the surface; what has gone round the far side is held at the edge. -> 2D, share visible"""
        P = np.array(pts, float); f = s.face(P[:, 1], v); m = float(P[:, 0].mean()); r = wrap(m - f) + (P[:, 0] - m); q = np.clip(r, -math.pi / 2, math.pi / 2); return v(s.at(f + q, P[:, 1], grow))[0], float(np.mean(np.abs(r) < math.pi / 2))
    def cap(s, line, v, grow=0.0, top=None, n=44, below=False):
        """The visible surface above (or below) a line that runs round the form, e.g. a hairline or a hem. line(angle) -> y"""
        mid = float(np.mean(s.ring(np.linspace(s.y0, s.y1, 9))[2])); y = np.full(n, (s.y0 + s.y1) / 2)
        for _ in range(4): f = s.face(y, v, grow); th = f + np.linspace(-math.pi / 2, math.pi / 2, n); y = np.clip([line(wrap(t)) for t in th], s.y0, s.y1)
        L = v(s.at(f + np.linspace(-math.pi / 2, math.pi / 2, n), y, grow))[0]; e = (s.y1 if below else s.y0) if top is None else top
        R_ = v(s.edge(s.ys(e, y[-1], 26) if not below else s.ys(y[-1], e, 26)[::-1], v, 1, grow))[0][::-1]; L_ = v(s.edge(s.ys(e, y[0], 26) if not below else s.ys(y[0], e, 26)[::-1], v, -1, grow))[0]; return np.vstack([L, R_, L_]), L
def knots(K):
    """A smooth symmetrical function of angle from (degrees, value) knots given for one side."""
    a = np.radians([k[0] for k in K]); b = np.array([k[1] for k in K], float); D = spline(np.stack([a, b], 1), n=8); return lambda t: float(np.interp(abs(t), D[:, 0], D[:, 1]))

# ---------------------------------------------------------------- merging shapes
# Skia's own path boolean sometimes returns a wrong shape without an error, which shows as a one-frame flash. Merges here are exact.
def _geom(p):
    import shapely
    if not isinstance(p, skia.Path): return p
    out, cur = [], []
    for verb, pts in p:
        if verb == skia.Path.kMove_Verb: out.append(cur); cur = [(pts[0].x(), pts[0].y())]
        elif verb == skia.Path.kLine_Verb: cur.append((pts[1].x(), pts[1].y()))
        elif verb in (skia.Path.kQuad_Verb, skia.Path.kConic_Verb, skia.Path.kCubic_Verb): raise ValueError('only straight-edged outlines can be merged')
    out.append(cur); g = shapely.MultiPolygon()
    for q in out:
        if len(q) > 3: h = shapely.make_valid(shapely.Polygon(q)); g = g.symmetric_difference(h) if len(out) > 2 and p.getFillType() == skia.PathFillType.kEvenOdd else g.union(h)
    return g
def _path(g):
    P = skia.Path(); P.setFillType(skia.PathFillType.kEvenOdd)
    for q in getattr(g, 'geoms', [g]):
        if q.geom_type == 'Polygon' and q.area > 1e-9:
            for ring_ in (q.exterior, *q.interiors): P.addPoly([skia.Point(float(x), float(y)) for x, y in np.asarray(ring_.coords)[:-1]], True)
    return P
def merge(*paths): import shapely; return _path(shapely.union_all([_geom(p) for p in paths]))
def cut(a, b, crumb=0.0):
    """a without b. Pieces smaller than crumb are dropped."""
    import shapely; g = _geom(a).difference(_geom(b)); return _path(shapely.MultiPolygon([q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > crumb]))
def disc(x, y, r, n=28): import shapely; t = np.linspace(0, 2 * math.pi, n, endpoint=False); return shapely.Polygon(np.stack([x + r * np.cos(t), y + r * np.sin(t)], 1))
def minus(c, a, b, pt):
    """Paints the part of a outside b. Done by clipping, so it cannot fail."""
    c.save(); c.clipPath(b, skia.ClipOp.kDifference, True); c.drawPath(a, pt); c.restore()
