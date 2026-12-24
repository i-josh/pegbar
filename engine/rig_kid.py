"""Pip: layered 2D rig. The head is a turnable 2.5D construction, so any angle between is drawn, not swapped."""
import math, skia
import numpy as np
from .geom import V, lerp, clamp, rot, norm, spline, tube, smooth
from .draw import *

C = dict(skin='#f6c8a4', skin_sh='#d9907c', skin_ln='#8a4236', coat='#f3b52f', coat_sh='#cf7f2a', coat_ln='#7a3d1c', coat_in='#7d431f',
         hair='#7c3527', hair_sh='#542034', hair_ln='#33122a', hair_hi='#b65b36', scarf='#2f9c95', scarf_sh='#1f6a7a', scarf_ln='#123f52', scarf_st='#d9efdc',
         boot='#d6483f', boot_sh='#962d45', boot_ln='#4f1630', sole='#f2dfc0', leg='#3e4a78', leg_sh='#2c3260', leg_ln='#1a1c40', iris='#3f8f83', iris_d='#173f4d', white='#fffaf0')
RX, RY = 88.0, 83.0

class Head:
    def __init__(s, p):
        s.c = p['head']; s.roll = p['roll']; s.cy, s.sy = math.cos(p['yaw']), math.sin(p['yaw']); s.cp, s.sp = math.cos(p['pitch']), math.sin(p['pitch'])
        k = p['stretch']; s.kx, s.ky = RX * (1 + (1 - k) * .5), RY * (1 + (k - 1) * .7); s.yaw = p['yaw']; s.pitch = p['pitch']
    def turn(s, x, y, z):
        x, z = x * s.cy + z * s.sy, -x * s.sy + z * s.cy
        return x, y * s.cp - z * s.sp, y * s.sp + z * s.cp
    def flat(s, x, y): return s.c + rot(V(x * s.kx, y * s.ky), s.roll)
    def on(s, x, y, lift=1.0):
        """Point on the face surface (x right, y down, unit sphere) -> screen."""
        r = x * x + y * y; z = math.sqrt(max(0.0, 1 - r)) if r < 1 else 0.0
        X, Y, Z = s.turn(x * lift, y * lift, z * lift); return s.flat(X, Y)
    def depth(s, x, y): return s.turn(x, y, math.sqrt(max(0, 1 - x * x - y * y)))[2]
    def many(s, pts, lift=1.0): return [s.on(x, y, lift) for x, y in pts]

def nose_tip(p): return Head(p).on(0, .20, 1.13) + V(0, -7)

def skull(H):
    t = np.linspace(0, 2 * math.pi, 72, endpoint=False); d = clamp(H.yaw / .8, -1, 1); out = []
    g = lambda a, c, w: math.exp(-((a - c + math.pi) % (2 * math.pi) - math.pi) ** 2 / (2 * w * w))
    for a in t:
        r = 1.0 + .055 * (g(a, .62, .34) + g(a, math.pi - .62, .34)) - .035 * g(a, math.pi / 2, .3)
        if d > 0: r += d * (-.055 * g(a, -.10, .26) + .045 * g(a, .55, .3))
        else: r += -d * (-.055 * g(a, math.pi + .10, .26) + .045 * g(a, math.pi - .55, .3))
        y = math.sin(a) * r; j = 1 - .17 * smooth((y - .25) / .75)                    # jaw tapers to a soft chin
        out.append(H.flat(math.cos(a) * r * j + .07 * d * smooth((y - .1) / .8), y * .98 + .02))
    return out

def hair_mass(H, h, back):
    """Outer bob silhouette; lower points trail behind the head."""
    d = clamp(H.yaw / .8, -1, 1); e = V(h[0] / RX, h[1] / RY)
    lo = 1.02 if back else .96
    P = [(-.60 - .10 * d, lo + .02, 1), (-.90 - .16 * d, lo - .02, 1.0), (-1.13 - .11 * d, lo - .22, .85), (-1.15 - .06 * d, .22, .4), (-1.10, -.30, .1), (-.80, -.82, 0), (-.28, -1.12, 0), (.28, -1.12, 0),
         (.80, -.82, 0), (1.10 - .05 * max(0, d), -.30, .1), (1.14 - .09 * d, .22, .4), (1.12 - .14 * d, lo - .22, .85), (.90 - .16 * d, lo - .02, 1), (.60 - .10 * d, lo + .02, 1)]
    pts = [H.flat(x + e[0] * w, y + e[1] * w) for x, y, w in P]
    return spline(pts, True, 9)

BANG = [(-.62, -.05), (-.50, -.42), (-.40, -.16), (-.20, -.46), (-.05, -.20), (.14, -.48), (.30, -.24), (.44, -.45), (.60, -.10)]
def face_opening(H, h):
    e = V(h[0] / RX, h[1] / RY) * .35
    def pr(x, y):
        r = x * x + y * y; z = math.sqrt(max(0, 1 - r)); X, Y, Z = H.turn(x, y, z)
        n = math.hypot(X, Y); k = 1.0
        k = lerp(1.0, max(1.0, 1.32 / max(n, .6)), smooth((.42 - Z) / .42))
        return H.flat(X * k, Y * k)
    pts = []
    for i in range(len(BANG) - 1):
        a, b = BANG[i], BANG[i + 1]; tip = a[1] > b[1]
        cx, cy = (a[0] + .02, b[1] * .8 + a[1] * .2) if tip else (b[0] - .13, a[1] * .45 + b[1] * .55)
        for t in np.linspace(0, 1, 8, endpoint=False):
            x = (1 - t) ** 2 * a[0] + 2 * t * (1 - t) * cx + t * t * b[0]; y = (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * cy + t * t * b[1]
            w = clamp((y + .5) / .35); pts.append(pr(x + e[0] * w * .5, y + e[1] * w * .5))
    side = [pr(.60, -.10), pr(.70, .10), pr(.74, .32), pr(.73, .52)]; other = [pr(-.73, .52), pr(-.74, .32), pr(-.70, .10), pr(-.62, -.05)]
    dn = rot(V(0, RY), H.roll); a, b = side[-1], other[0]                         # locks fall straight past the jaw
    pts += list(spline(side + [a + dn * .35 - V(3, 0), a + dn * .9 - V(8, 0)], n=6)) + list(spline([b + dn * .9 + V(8, 0), b + dn * .35 + V(3, 0)] + other, n=6))[:-1]
    return pts

def eye(c, H, side, p):
    F = p['face']; cx, cy = .36 * side, .10; w, h = .165, .225
    if H.depth(cx, cy) < .12: return
    op_ = F['open'] * (1 - p['blink']); happy = F['happy']; o = max(0, op_)
    xs = np.linspace(-1, 1, 17); prof = np.sqrt(np.maximum(0, 1 - np.abs(xs) ** 2.5))
    k = clamp(o / .25); hh = h * o
    shut = cy + .05 + lerp(.055, -.085, happy) * (1 - xs ** 2)
    top = lerp(shut, cy + .02 - hh * prof * (1 - .05 * xs * side), k)
    sq = F['squint'] * .55
    bot = lerp(shut, cy + h * prof * (1 - sq) * min(1, .55 + .45 * o) - sq * .02, k)
    X = cx + xs * w * (1 + .04 * (o - 1))
    T = H.many(zip(X, top)); B = H.many(zip(X, bot)); closed = o < .10
    if not closed:
        P = poly(T + B[::-1]); c.drawPath(P, paint(C['white']))
        c.save(); c.clipPath(P, True)
        g = p['eye']; ix = cx + clamp(g[0], -1, 1) * .066 - side * .085 * p['cross']; iy = cy + .015 + clamp(g[1], -1, 1) * .075 + .035 * p['cross']
        def disc(r, rx=1.0, dx=0, dy=0): return poly([H.on(ix + dx + math.cos(a) * r * rx, iy + dy + math.sin(a) * r * 1.22) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)])
        R = .125
        c.drawPath(disc(R), paint(C['iris_d'])); c.drawPath(disc(R * .87), paint(C['iris']))
        c.save(); c.clipPath(disc(R * .87), True)
        c.drawPath(disc(R * .8, 1, 0, R * .75), paint('#8fe0b4', .75, blur=3)); c.drawPath(disc(R, 1.1, 0, -R * 1.1), paint(C['iris_d'], .55, blur=3)); c.restore()
        c.drawPath(disc(R * .52 * F['pupil']), paint('#10141f'))
        c.drawPath(poly([a + V(0, 9) for a in T] + [a + V(0, -20) for a in T[::-1]]), paint('#7a5a86', .30, blur=2.0))
        c.drawPath(disc(R * .29, 1, -R * .36, -R * .48), paint('#ffffff')); c.drawPath(disc(R * .14, 1, R * .36, R * .42), paint('#ffffff', .85))
        c.restore()
        ink(c, B[4:13], 1.7, C['skin_ln'], .55, dense=True)
    fl = H.on(X[-1 if side > 0 else 0] + side * .05, (top[-1] if side > 0 else top[0]) - .035 * (1 if not happy else -1))
    lid = (T + [fl]) if side > 0 else ([fl] + T)
    ink(c, lid, 6.4 if not closed else 5.2, C['hair_ln'], taper=(.35, .12) if side > 0 else (.12, .35), dense=True, minw=.3)
    if not closed and o > .5: ink(c, H.many([(cx + x * w * .8, cy - hh * math.sqrt(1 - abs(x) ** 2.5 * .7) - .055) for x in np.linspace(-.8, .8, 9)]), 1.6, C['skin_ln'], .5, dense=True)

def brow(c, H, side, p):
    F = p['face']; y = -.225 - .10 * F['brow'] + .05 * p['blink']
    if H.depth(.36 * side, y) < .1: return
    pts = [(.20 * side, y + .02 - .10 * F['brow_tilt']), (.34 * side, y - .055), (.52 * side, y + .015 + .04 * F['brow_tilt'])]
    ink(c, H.many(pts, 1.03), 7.5, C['hair_sh'], taper=(.25, .6), minw=.35)

def mouth(c, H, F):
    w, s, o, r = F['m_w'], F['m_smile'], F['m_open'], F['m_round']; y0 = .50; x0 = .0
    xs = np.linspace(-1, 1, 21); cor = y0 - .055 * s; b = 1 - np.abs(xs) ** 2.2
    top = cor + (.075 * s - .085 * r * o) * b; bot = cor + (.075 * s + (.27 - .10 * r) * o) * np.sqrt(np.maximum(0, 1 - np.abs(xs) ** 2.4)) if o > .02 else top
    X = x0 + xs * w; T = H.many(zip(X, top)); B = H.many(zip(X, bot))
    if o > .04:
        P = poly(T + B[::-1]); c.drawPath(P, paint('#6e1f36')); c.save(); c.clipPath(P, True)
        ty = cor + .075 * s + .27 * o
        c.drawPath(poly([H.on(x0 + math.cos(a) * w * .62, ty + .02 + math.sin(a) * .095) for a in np.linspace(0, 6.283, 24)]), paint('#e8756f'))
        if r < .5: c.drawPath(poly(T + [q + V(0, 6.5) for q in T[::-1]]), paint('#fff6ea'))
        c.restore(); outline(c, T + B[::-1], 2.6, C['skin_ln'])
    else: ink(c, T, 3.6, C['skin_ln'], dense=True, taper=(.3, .3), minw=.3)
    if s > .5:
        for sd in (-1, 1): ink(c, H.many([(x0 + sd * (w + .012), cor - .03), (x0 + sd * (w + .035), cor + .005), (x0 + sd * (w + .02), cor + .035)]), 2.4, C['skin_ln'], .8)

def head(c, p):
    H = Head(p); F = p['face']; h = p['hair']
    shape(c, hair_mass(H, h * 1.15, True), C['hair_sh'], C['hair_ln'], 3.4)
    sk = skull(H); P = shape(c, sk, C['skin'], C['skin_ln'], 3.0)
    c.save(); c.clipPath(P, True)
    S = skia.Path(P); S.offset(-11, -9); c.drawPath(op(P, S, '-'), paint(C['skin_sh'], .62, blur=1.2))
    op_pts = face_opening(H, h)                                                   # shadow the fringe casts on the forehead
    f2 = poly([q + V(3, 10) for q in op_pts]); c.drawPath(op(P, f2, '-'), paint(C['skin_sh'], .72, blur=.8))
    for sd in (-1, 1):
        z = H.depth(.56 * sd, .36)
        if z > .05: q = H.on(.56 * sd, .37); c.save(); c.translate(*map(float, q)); c.scale(max(.35, min(1, z * 1.5)), 1); c.drawCircle(0, 0, 17, paint('#ee6a5c', .55 * F['blush'], blur=7)); c.restore()
    c.restore()
    c.save(); c.clipPath(P, True)
    for sd in (-1, 1): eye(c, H, sd, p)
    mouth(c, H, F); c.restore()
    n = [H.on(-.045, .235, 1.06), H.on(.0, .20, 1.14), H.on(.05, .245, 1.08)] if abs(H.yaw) < .22 else [H.on(0, .13, 1.06), H.on(.0, .20, 1.17), H.on(-.01 * np.sign(H.yaw), .265, 1.05)]
    c.drawCircle(*map(float, H.on(0, .22, 1.08)), 8, paint('#ee7a64', .45, blur=4)); ink(c, n, 3.0, C['skin_ln'], .9)
    # front hair = bob silhouette minus the face opening
    M = hair_mass(H, h, False); O = poly(op_pts); HM = op(poly(M), O, '-')
    c.drawPath(HM, paint(C['hair'])); c.save(); c.clipPath(HM, True)
    S = skia.Path(HM); S.offset(-10, -8); c.drawPath(op(HM, S, '-'), paint(C['hair_sh'], .8, blur=.8))
    hl = [(x, -.70 + .10 * math.cos(x * 9) * .5 + .16 * x * x) for x in np.linspace(-.62, .62, 25)]
    up = H.many(hl, 1.06); lo = H.many([(x, y + .10 + .05 * math.sin(x * 23)) for x, y in hl], 1.06)
    c.drawPath(poly(up + lo[::-1]), paint(C['hair_hi'], .8))
    for x0, x1, y1 in ((-.10, -.50, -.40), (.0, -.20, -.44), (.08, .14, -.46), (.16, .44, -.44)): ink(c, H.many([(x0, -.93), ((x0 + x1) / 2 + .02 * np.sign(x1), -.74), (x1, y1)], 1.05), 2.2, C['hair_ln'], .5, taper=(.6, .3))
    e = h * .8
    for x, l in ((-1.02, .30), (-.84, .44), (-.66, .26), (.86, .34), (1.0, .24)): b = H.flat(x - .1 * H.yaw, .93) + e; ink(c, [b, b + rot(V(3, -l * 45), H.roll), b + rot(V(4, -l * 90), H.roll)], 3.0, C['hair_ln'], .55, taper=(.05, .9))
    for sd in (-1, 1):
        if H.depth(.86 * sd, .1) > -.35: ink(c, [H.on(.80 * sd, -.35, 1.08), H.on(.90 * sd, .1, 1.10), H.on(.84 * sd, .52, 1.10) + e], 2.4, C['hair_ln'], .5, taper=(.5, .5))
    c.restore()
    c.save(); clipm = poly(M); c.clipPath(clipm, True); outline(c, op_pts, 3.0, C['hair_ln']); c.restore(); 
    c.save(); fo = skia.Path(O); fo.setFillType(skia.PathFillType.kInverseWinding); c.clipPath(fo, True); outline(c, M, 3.6, C['hair_ln']); c.restore()
    for sd in (-1, 1): brow(c, H, sd, p)
    q = p['cow']; r = H.on(-.06, -.97, 1.10)                                       # cowlick, the loosest thing on the character
    a = [r + V(-7, 6), r + V(-10, -12) + q * .35, r + V(3, -27) + q * .9]; b = [r + V(3, -27) + q * .9, r + V(4, -11) + q * .4, r + V(9, 6)]
    s = np.vstack([spline(a, n=6), spline(b, n=6)[1:]]); shape(c, s, C['hair']); ink(c, a, 3, C['hair_ln'], taper=(.1, .3)); ink(c, b, 3.4, C['hair_ln'], taper=(.3, .1))

def boot(c, L):
    a, k = L['ankle'], L['ang']; pt = lambda x, y: a + rot(V(x, y), k)
    shin = norm(L['knee'] - a); s = math.atan2(shin[0], -shin[1]); cu = lambda x, y: a + rot(V(x, y), s * .8)
    P = spline([cu(-15, -27), cu(0, -30), cu(16, -27), cu(15, -10), pt(20, 0), pt(33, 5), pt(38, 15), pt(35, 22), pt(8, 23), pt(-15, 22), pt(-19, 10), cu(-15, -8)], True, 7)
    shape(c, P, C['boot'], C['boot_ln'], 3.2, shade=C['boot_sh'], sh=(6, 6))
    ink(c, [pt(-17, 19), pt(8, 20), pt(36, 18)], 5.5, C['sole'], taper=(.1, .1), minw=.6)
    ink(c, [cu(-14, -20), cu(0, -23), cu(15, -20)], 2.4, C['boot_ln'], .8); ink(c, [pt(16, 5), pt(25, 5), pt(30, 9)], 4, '#ffb39c', .75)

def leg(c, L):
    ctr = [L['hip'], lerp(L['hip'], L['knee'], .6), L['knee'], lerp(L['knee'], L['ankle'], .5), L['ankle']]; W = [19, 17, 14.5, 13, 12]
    limb(c, tube(ctr, W), C['leg'], C['leg_ln'], shade=C['leg_sh'], sh=(6, 3), outer=tube(ctr, [w + 2.6 for w in W])); boot(c, L)

def hand(c, A, face):
    """Two drawings blended by use: relaxed when hanging, open when performing."""
    o = clamp(A['w']); d = norm(A['hand'] - A['el']); a = math.atan2(d[1], d[0]); m = A['hand'] + d * 7
    pt = lambda x, y: m + rot(V(x, y * face), a)
    path = poly(spline([pt(-9, -9), pt(4, -11), pt(12, -7), pt(13, 5), pt(4, 11), pt(-9, 9)], True, 6))
    fan = lerp(.10, .30, o); ln = lerp(9, 14, o); curl = lerp(.55, .10, o)
    for i, k in enumerate((-1, 0, 1)):
        b = V(9, k * 6.2); e = b + rot(V(ln * (1.08 if k == 0 else .95), 0), k * fan + curl)
        path = op(path, poly(tube([pt(*b), pt(*lerp(b, e, .55)), pt(*e)], [5.4, 5.2, 4.6], n=5)), '+')
    th = [pt(-3, -7), pt(3, -14 - 2 * o), pt(9 + 2 * o, -17 - 3 * o)]; path = op(path, poly(tube(th, [5.6, 5.2, 4.4], n=5)), '+')
    c.drawPath(path, paint(C['skin_ln'], 1)); st = paint(C['skin_ln']); st.setStyle(skia.Paint.kStroke_Style); st.setStrokeWidth(4.6); st.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(path, st); c.drawPath(path, paint(C['skin']))
    c.save(); c.clipPath(path, True); S = skia.Path(path); S.offset(-4, -4); c.drawPath(op(path, S, '-'), paint(C['skin_sh'], .7, blur=.6)); c.restore()

def arm(c, A, face, behind=False):
    hand(c, A, face)
    s, e, h = A['sh'], A['el'], A['hand']; d = norm(h - e)
    ctr = [s, lerp(s, e, .55), lerp(e, (s + h) / 2, .16), lerp(e, h, .5), h - d * 1]
    W = [17, 17.5, 17.5, 18, 20.5]
    limb(c, tube(ctr, W, cap_end=False), mix(C['coat'], C['coat_sh'], .35) if behind else C['coat'], C['coat_ln'], shade=C['coat_sh'], sh=(6, 6), outer=tube(ctr, [w + 2.8 for w in W], cap_end=False))
    n = V(-d[1], d[0]); w = h - d * 1
    ink(c, [w - n * 20, w + d * 4, w + n * 20], 4.4, C['coat_ln'], taper=(.1, .1), minw=.6); w = h - d * 10; ink(c, [w - n * 18, w + d * 4, w + n * 18], 2, C['coat_ln'], .55)
    b = V(e[0], e[1]); q = norm((s + h) / 2 - e); f = math.hypot(*((s + h) / 2 - e)) / ARMH
    if f > .35:                                                                   # sleeve folds gather inside the bend
        for k in (-.35, .35): ink(c, [b + q * 17, b + q * 9 + rot(q, 1.57) * k * 9, b + q * 1 + rot(q, 1.57) * k * 24], 2.4, C['coat_ln'], .55 * f, taper=(.1, .8))
ARMH = 43.0

def coat_pts(p):
    hip, neck, l, hm = p['hip'], p['neck'], p['lean'], p['hem']; st = p['stretch']; wd = 1 + (1 - st) * .8; up = lambda x, y, w=0: hip + rot(V(x * wd, y * st), l * (1 - w)) + hm * w
    br = p['breath'] * .7
    L = [neck + rot(V(-17, 2), l), neck + rot(V(-34, 17), l), up(-41 - br, -78), up(-45, -40, .15), up(-52, 0, .45), up(-61, 48, 1)]
    R = [up(63, 46, 1), up(55, 0, .45), up(48, -40, .15), up(45 + br, -78), neck + rot(V(38, 15), l), neck + rot(V(20, 2), l)]
    return L, R, up

def coat(c, p):
    L, R, up = coat_pts(p); hem = spline([L[-1], up(-30, 57, 1), up(4, 60, 1), up(38, 56, 1), R[0]], n=8)
    P = np.vstack([spline(L, n=8), hem[1:-1], spline(R, n=8)])
    path = shape(c, P, C['coat'], None, shade=C['coat_sh'], sh=(16, 5), soft=.6, grad=('#ffe07a', .28, C['coat_sh'], .30)); c.save(); c.clipPath(path, True)
    for x, y0, y1, k in ((-28, 4, 60, .5), (-8, 16, 62, .35), (44, 0, 58, .5)): ink(c, [up(x * .8, y0, .5), up(x * .95, (y0 + y1) / 2, .7), up(x * 1.05, y1, 1)], 3, C['coat_ln'], k, taper=(.8, .1))
    ink(c, [p['neck'] + rot(V(16, 6), p['lean']), up(24, -78), up(24, -30, .2), up(23, 10, .5), up(21, 62, 1)], 2.8, C['coat_ln'], .85, taper=(0, 0))
    ink(c, [p['neck'] + rot(V(7, 6), p['lean']), up(14, -78), up(14, -30, .2), up(12, 10, .5), up(10, 62, 1)], 1.6, C['coat_ln'], .4, taper=(0, 0)); c.restore()
    outline(c, P, 3.6, C['coat_ln'])
    ink(c, [q + V(0, -7) for q in hem[2:-2]], 1.8, C['coat_ln'], .45, dense=True)
    for y, w in ((-62, .1), (-28, .25), (6, .5)): q = up(19, y, w); c.drawCircle(*map(float, q), 5.6, paint(C['coat_ln'])); c.drawCircle(float(q[0]) - .5, float(q[1]) - .7, 4.0, paint('#fff0cf'))
    pk = [up(-36, 2, .5), up(-34, 27, .75), up(-6, 29, .75), up(-7, 3, .5)]; ink(c, pk, 2.6, C['coat_ln'], .8, taper=(.1, .1)); ink(c, [up(-39, 1, .5), up(-22, 6, .5), up(-4, 2, .5)], 4, C['coat_ln'], .85)

def hood(c, p):
    n, l = p['neck'], p['lean']; q = lambda x, y: n + rot(V(x, y), l) + p['hair'] * .12
    shape(c, spline([q(14, -4), q(-14, -14), q(-44, -8), q(-58, 14), q(-48, 34), q(-22, 34), q(10, 20)], True, 8), C['coat'], C['coat_ln'], 3.4, shade=C['coat_sh'], sh=(9, 9))

def scarf_tail(c, p):
    S = p['scarf']; P = tube(S, [9, 12, 13.5, 14, 14.5], cap_end=False, cap_start=True, n=5); path = shape(c, P, C['scarf'], C['scarf_ln'], 3, shade=C['scarf_sh'], sh=(5, 5))
    L = spline(S, n=5); d = np.gradient(L, axis=0); d /= np.hypot(*d.T)[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1); c.save(); c.clipPath(path, True)
    for i in (-9, -5): ink(c, [L[i] - N[i] * 16, L[i] + N[i] * 16], 4.2, C['scarf_st'], taper=(0, 0))
    c.restore(); 
    for k in np.linspace(-.8, .8, 5): b = L[-1] + N[-1] * 14 * k; ink(c, [b, b + d[-1] * 11 + V(0, 1)], 4.4, C['scarf_ln'], taper=(0, .2)); ink(c, [b, b + d[-1] * 10], 2.4, C['scarf'], taper=(0, .2))

def scarf_wrap(c, p):
    n, l = p['neck'], p['lean']; q = lambda x, y: n + rot(V(x, y), l)
    P = spline([q(-33, -4), q(-20, -17), q(6, -20), q(31, -14), q(39, 2), q(28, 17), q(4, 23), q(-24, 16)], True, 8); path = shape(c, P, C['scarf'], C['scarf_ln'], 3.4, shade=C['scarf_sh'], sh=(6, 9))
    ink(c, [q(-31, 0), q(-8, 11), q(16, 9), q(36, -3)], 2.6, C['scarf_ln'], .75); ink(c, [q(-14, 17), q(8, 17), q(26, 9)], 2, C['scarf_ln'], .5)

def draw(c, p):
    A = p['arms']; far_front = A['far']['w'] > .45
    scarf_tail(c, p); hood(c, p)
    if not far_front: arm(c, A['far'], 1, True)
    L, R, up = coat_pts(p); c.drawPath(smooth_path([L[-1], up(-28, 36, 1), up(30, 34, 1), R[0], up(30, 58, 1), up(-30, 58, 1)]), paint(C['coat_in']))
    leg(c, p['legs']['far']); leg(c, p['legs']['near'])
    coat(c, p)
    if far_front: arm(c, A['far'], 1)
    if A['near']['w'] <= .3 : arm(c, A['near'], 1)
    scarf_wrap(c, p); head(c, p)
    if A['near']['w'] > .3: arm(c, A['near'], 1)
