"""Ink, paint and light on top of Skia."""
import math, skia
import numpy as np
from .geom import spline, normals, V

def col(c, a=1.0):
    if isinstance(c, str):
        c = c.lstrip('#'); r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    else: r, g, b = c[:3]
    return skia.Color(int(r), int(g), int(b), int(255 * max(0, min(1, a))))
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t):
    a = rgb(a) if isinstance(a, str) else a; b = rgb(b) if isinstance(b, str) else b
    return tuple(x + (y - x) * t for x, y in zip(a, b))
def paint(c, a=1.0, blur=0, blend=None, shader=None):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend is not None: p.setBlendMode(blend)
    if shader is not None: p.setShader(shader)
    return p
def poly(pts, closed=True):
    return skia.Path.Polygon([skia.Point(float(x), float(y)) for x, y in pts], closed)
def smooth_path(pts, closed=True, n=10): return poly(spline(pts, closed, n), closed)
def op(a, b, kind):
    try: return skia.Op(a, b, {'-': skia.kDifference_PathOp, '&': skia.kIntersect_PathOp, '+': skia.kUnion_PathOp}[kind])
    except RuntimeError: return a

def ink(c, pts, w, color, a=1.0, taper=(0.25, 0.25), minw=0.15, dense=False, n=10):
    """Pressure-sensitive line: thin at the ends, full in the middle."""
    L = np.asarray(pts, float) if dense else spline(pts, n=n)
    if len(L) < 2: return
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(L, axis=0).T))]); T = s[-1] or 1; u = s / T
    p = np.ones(len(L))
    if taper[0] > 0: p = np.minimum(p, np.sin(np.clip(u / taper[0], 0, 1) * math.pi / 2))
    if taper[1] > 0: p = np.minimum(p, np.sin(np.clip((1 - u) / taper[1], 0, 1) * math.pi / 2))
    W = (w / 2 * (minw + (1 - minw) * p))[:, None]; N = normals(L)
    c.drawPath(poly(np.vstack([L + N * W, (L - N * W)[::-1]])), paint(color, a))
    for e, r in ((L[0], W[0, 0]), (L[-1], W[-1, 0])): c.drawCircle(float(e[0]), float(e[1]), float(r), paint(color, a))

def outline(c, pts, w, color, light=(-0.5, -0.8), a=1.0):
    """Closed contour, heavier on the side facing away from the light."""
    L = np.asarray(pts, float)
    keep = np.hypot(*(L - np.roll(L, 1, 0)).T) > 1e-4; L = L[keep]
    if len(L) < 3: return
    d = np.roll(L, -1, 0) - np.roll(L, 1, 0); d /= np.maximum(np.hypot(*d.T)[:, None], 1e-9)
    N = np.stack([d[:, 1], -d[:, 0]], 1)
    area = np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1])
    if area < 0: N = -N
    lx = np.array(light) / math.hypot(*light)
    W = w * (0.72 - 0.42 * (N @ lx))
    k = 5; W = sum(np.roll(W, i) for i in range(-k, k + 1)) / (2 * k + 1); W = W[:, None]
    p = skia.Path(); p.addPath(poly(L + N * W * .6)); q = poly((L - N * W * .4))
    p.addPath(q); p.setFillType(skia.PathFillType.kEvenOdd)
    c.drawPath(p, paint(color, a))

def shape(c, pts, fill, line=None, lw=3.2, shade=None, sh=(9, 7), rim=None, soft=0, grad=None):
    """One painted part: fill, form shadow on the far side of the light, optional rim, contour."""
    P = poly(pts); c.drawPath(P, paint(fill))
    c.save(); c.clipPath(P, True)
    if grad:
        b = P.getBounds()
        c.drawRect(b, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(b.left(), b.top()), skia.Point(b.left(), b.bottom())], [col(grad[0], grad[1]), col(grad[2], grad[3])])))
    if shade is not None:
        S = skia.Path(P); S.offset(-sh[0], -sh[1]); D = op(P, S, '-')
        c.drawPath(D, paint(shade, 1, blur=soft))
    if rim is not None:
        S = skia.Path(P); S.offset(rim[1], rim[2]); c.drawPath(op(P, S, '-'), paint(rim[0], rim[3]))
    c.restore()
    if line is not None: outline(c, pts, lw, line)
    return P

def limb(c, pts, fill, line, lw=3.2, shade=None, sh=(6, 4), outer=None):
    """Tube that may fold over itself at a joint: contour comes from a fatter copy, so inner bends never pinch."""
    if outer is not None: c.drawPath(poly(outer), paint(line))
    P = poly(pts)
    try: P = skia.Simplify(P)
    except Exception: pass
    c.drawPath(P, paint(fill))
    if shade is not None:
        c.save(); c.clipPath(P, True); S = skia.Path(P); S.offset(-sh[0], -sh[1]); c.drawPath(op(P, S, '-'), paint(shade)); c.restore()
    return P

def glow(c, x, y, r, color, a=1.0, blend=skia.BlendMode.kPlus, falloff=((0, 1), (.25, .45), (.6, .12), (1, 0))):
    sh = skia.GradientShader.MakeRadial(skia.Point(float(x), float(y)), float(r), [col(color, a * k) for _, k in falloff], [p for p, _ in falloff])
    c.drawCircle(float(x), float(y), float(r), skia.Paint(AntiAlias=True, Shader=sh, BlendMode=blend))
