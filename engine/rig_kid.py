"""Pip: layered 2D rig. The head is a turnable 2.5D construction, so any angle between is drawn, not swapped."""
import math, skia
import numpy as np
from .geom import V, lerp, clamp, rot, norm, spline, tube, smooth
from .draw import *
from .space import V3, unit, proj, axes, wrap, TILT
from .hand import draw_hand, hull, CIR

C = dict(skin='#f6c8a4', skin_sh='#d9907c', skin_ln='#8a4236', coat='#f3b52f', coat_sh='#cf7f2a', coat_ln='#7a3d1c', coat_in='#7d431f',
         hair='#7c3527', hair_sh='#542034', hair_ln='#33122a', hair_hi='#b65b36', scarf='#2f9c95', scarf_sh='#1f6a7a', scarf_ln='#123f52', scarf_st='#d9efdc',
         boot='#d6483f', boot_sh='#962d45', boot_ln='#4f1630', sole='#f2dfc0', leg='#3e4a78', leg_sh='#2c3260', leg_ln='#1a1c40', iris='#3f8f83', iris_d='#173f4d', white='#fffaf0')
RX, RY = 88.0, 83.0

def facing(yaw):
    """-1..1: how far the face is turned to a side; returns to 0 as the head goes round the back."""
    return clamp(math.sin(yaw) / .72, -1, 1) * smooth((math.cos(yaw) + .75) / .6)

class Head:
    def __init__(s, p):
        s.c = p['head']; s.roll = p['roll']; s.cy, s.sy = math.cos(p['yaw']), math.sin(p['yaw']); s.cp, s.sp = math.cos(p['pitch']), math.sin(p['pitch'])
        k = p['stretch']; s.kx, s.ky = RX * (1 + (1 - k) * .5), RY * (1 + (k - 1) * .7); s.yaw = wrap(p['yaw']); lim = math.radians(56); ab = abs(s.yaw); cheat = ab if ab < lim else lim + .23 * (1 - math.exp(-(ab - lim) / .23)); s.away = smooth((-s.cy + .10) / .45); s.prof = smooth((abs(s.sy) - .84) / .14) * (1 - s.away); s.jaw = p['face']['m_open'] if 'face' in p else 0.0;
        e = math.copysign(lerp(cheat, ab, s.away), s.yaw); s.tc, s.ts = math.cos(e), math.sin(e)      # the eye never slides to the very edge of a cartoon profile
        s.pitch = p['pitch']
    def turn(s, x, y, z):
        x, z = x * s.tc + z * s.ts, -x * s.ts + z * s.tc
        return x, y * s.cp - z * s.sp, y * s.sp + z * s.cp
    def flat(s, x, y): return s.c + rot(V(x * s.kx, y * s.ky), s.roll)
    def on(s, x, y, lift=1.0):
        """Point on the face surface (x right, y down, unit sphere) -> screen."""
        r = x * x + y * y; z = math.sqrt(max(0.0, 1 - r)) if r < 1 else 0.0
        X, Y, Z = s.turn(x * lift, y * lift, z * lift)
        if s.prof > 0 and y > -.6: X += (1 if s.sy > 0 else -1) * s.prof * (contour(y) - math.sqrt(max(0, 1 - y * y)) * abs(s.ts) - .012) * math.exp(-(x / .30) ** 2)      # features ride the drawn contour
        return s.flat(X, Y)
    def depth(s, x, y): return s.turn(x, y, math.sqrt(max(0, 1 - x * x - y * y)))[2]
    def many(s, pts, lift=1.0): return [s.on(x, y, lift) for x, y in pts]

# face contour seen from the side: (height, how far forward)
PROFILE = np.array([(-.70, .74), (-.45, .885), (-.25, .92), (-.08, .905), (.02, .895), (.09, .915), (.15, .965), (.205, .995), (.26, .975), (.31, .915), (.37, .90), (.44, .905), (.50, .895), (.57, .865), (.66, .845), (.75, .815), (.84, .74), (.93, .60), (1.0, .42)])
_PY = np.linspace(-.70, 1.0, 120); _C = spline(PROFILE, n=14); _PX = np.interp(_PY, np.maximum.accumulate(_C[:, 0]), _C[:, 1])
def contour(y): return float(np.interp(y, _PY, _PX))

def nose_tip(p): return Head(p).on(0, .20, 1.13) + V(0, -7)

def skull(H):
    t = np.linspace(0, 2 * math.pi, 180, endpoint=False); d = facing(H.yaw); sg = 1 if H.sy > 0 else -1; out = []
    g = lambda a, c, w: math.exp(-((a - c + math.pi) % (2 * math.pi) - math.pi) ** 2 / (2 * w * w))
    for a in t:
        r = 1.0 + .055 * (g(a, .62, .34) + g(a, math.pi - .62, .34)) - .035 * g(a, math.pi / 2, .3)
        if d > 0: r += d * (-.055 * g(a, -.10, .26) + .045 * g(a, .55, .3))
        else: r += -d * (-.055 * g(a, math.pi + .10, .26) + .045 * g(a, math.pi - .55, .3))
        y = math.sin(a) * r; j = 1 - .17 * smooth((y - .25) / .75)                    # jaw tapers to a soft chin
        X = math.cos(a) * r * j + .07 * d * smooth((y - .1) / .8); Y = y * .98 + .02
        if H.prof > 0 and X * sg > 0 and -.7 < Y < 1.0: X = lerp(X, sg * contour(Y) * min(1, abs(X) / max(.25, contour(Y) * .55)), H.prof)
        out.append(H.flat(X, Y + .055 * H.jaw * smooth((Y - .35) / .5)))
    return out

def hair_mass(H, h, back):
    """Outer bob silhouette; lower points trail behind the head."""
    d = facing(H.yaw); e = V(h[0] / RX, h[1] / RY)
    lo = 1.02 + .06 * H.away if back else .96 + .13 * H.away
    P = [(-.60 - .10 * d, lo + .02, 1), (-.90 - .16 * d, lo - .02, 1.0), (-1.13 - .11 * d, lo - .22, .85), (-1.15 - .06 * d, .22, .4), (-1.10, -.30, .1), (-.80, -.82, 0), (-.28, -1.12, 0), (.28, -1.12, 0),
         (.80, -.82, 0), (1.10 - .05 * max(0, d), -.30, .1), (1.14 - .09 * d, .22, .4), (1.12 - .14 * d, lo - .22, .85), (.90 - .16 * d, lo - .02, 1), (.60 - .10 * d, lo + .02, 1)]
    pull = lambda x, y: 1 - .27 * H.prof * smooth((y + .6) / .6) if x * H.sy > 0 else 1.0      # in profile the bob sits behind the cheek
    pts = [H.flat(x * pull(x, y) + e[0] * w, y + e[1] * w) for x, y, w in P]
    return spline(pts, True, 9)

TP = dict(stretch=1.0)
BANG = [(-.62, -.05), (-.50, -.42), (-.40, -.16), (-.20, -.46), (-.05, -.20), (.14, -.48), (.30, -.24), (.44, -.45), (.60, -.10)]
def face_opening(H, h):
    e = V(h[0] / RX, h[1] / RY) * .35
    def pr(x, y):
        r = x * x + y * y; z = math.sqrt(max(0, 1 - r)); X, Y, Z = H.turn(x, y, z)
        return H.flat(lerp(X, 1.4 if H.sy >= 0 else -1.4, max(smooth((.42 - Z) / .42), smooth((H.away - .3) / .5))), Y)     # hidden points slide off the far side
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
    if H.depth(cx, cy) < .20 + .25 * H.prof: return
    op_ = F['open'] * (1 - p['blink']) * (1 - .20 * max(0, p['eye'][1]) + .07 * max(0, -p['eye'][1])); happy = F['happy']; o = max(0, op_)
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
    F = p['face']; y = -.225 - .10 * (F['brow'] + F['brow_asym'] * side) + .05 * p['blink']
    if H.depth(.36 * side, y) < .1 + .30 * H.prof or H.away > .45: return
    pts = [(.21 * side, y - .015 - .10 * F['brow_tilt']), (.35 * side, y - .06), (.53 * side, y + .025 + .04 * F['brow_tilt'])]
    ink(c, H.many(pts, 1.03), 6.6, C['hair_sh'], taper=(.45, .6), minw=.35)

def mouth(c, H, F):
    if H.depth(0, .5) < -.02: return
    w, s, o, r = F['m_w'] * (1 + .55 * H.prof), F['m_smile'], F['m_open'], F['m_round']; y0 = .50; x0 = .0
    xs = np.linspace(-1, 1, 21); cor = y0 - .055 * s - .05 * H.prof - .035 * F['m_skew'] * xs; b = 1 - np.abs(xs) ** 2.2
    top = cor + (.075 * s - .085 * r * o) * b; bot = cor + (.075 * s + (.27 - .10 * r) * o) * np.sqrt(np.maximum(0, 1 - np.abs(xs) ** 2.4)) if o > .02 else top
    X = x0 + xs * w; T = H.many(zip(X, top)); B = H.many(zip(X, bot))
    if o > .04:
        P = poly(T + B[::-1]); c.drawPath(P, paint('#6e1f36')); c.save(); c.clipPath(P, True)
        ty = float(np.mean(cor)) + .075 * s + .27 * o
        c.drawPath(poly([H.on(x0 + math.cos(a) * w * .62, ty + .02 + math.sin(a) * .095) for a in np.linspace(0, 6.283, 24)]), paint('#e8756f'))
        if r < .5:
            c.drawPath(poly(T + [q + V(0, 6.5 + 2 * o) for q in T[::-1]]), paint('#fff6ea'))
        c.drawPath(poly([q + V(0, -30) for q in T] + [q + V(0, 3.2) for q in T[::-1]]), paint('#3d0f27', .35))
        c.restore(); outline(c, T + B[::-1], 2.6, C['skin_ln'])
    else: ink(c, T, 3.6, C['skin_ln'], dense=True, taper=(.3, .3), minw=.3)
    lp = [(x0 + k * w * .42, float(np.max(bot)) + .055 + .012 * (1 - k * k)) for k in np.linspace(-1, 1, 7)]
    if H.prof < .6: ink(c, H.many(lp), 2.0, C['skin_sh'], .75, taper=(.5, .5))
    if s > .5:
        for sd, cr in ((-1, float(cor[0])), (1, float(cor[-1]))): ink(c, H.many([(x0 + sd * (w + .012), cr - .03), (x0 + sd * (w + .035), cr + .005), (x0 + sd * (w + .02), cr + .035)]), 2.4, C['skin_ln'], .8)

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
    seen = H.depth(0, .2) > .06
    n = [H.on(-.045, .235, 1.06), H.on(.0, .20, 1.14), H.on(.05, .245, 1.08)] if abs(H.yaw) < .22 else [H.on(0, .13, 1.06), H.on(.0, .20, 1.17), H.on(-.01 * np.sign(H.yaw), .265, 1.05)]
    if seen and H.prof < .3 and H.away < .1: c.drawCircle(*map(float, H.on(0, .22, 1.08)), 8, paint('#ee7a64', .45 * (1 - H.prof), blur=4))
    if H.prof > .5: ink(c, [H.on(-.17 , .215), H.on(-.13, .245), H.on(-.07, .25)], 2.4, C['skin_ln'], .75 * smooth((H.prof - .5) / .4), taper=(.5, .3))      # nostril
    if seen and H.prof < .5: ink(c, n, 3.0, C['skin_ln'], .9)
    # front hair = bob silhouette minus the face opening
    M = hair_mass(H, h, False); O = poly(op_pts); HM = op(poly(M), O, '-')
    c.drawPath(HM, paint(C['hair'])); c.save(); c.clipPath(HM, True)
    S = skia.Path(HM); S.offset(-10, -8); c.drawPath(op(HM, S, '-'), paint(C['hair_sh'], .8, blur=.8))
    hl = [(x, -.70 + .10 * math.cos(x * 9) * .5 + .16 * x * x) for x in np.linspace(-.62, .62, 25)]
    T = Head(dict(TP, yaw=math.sin(H.yaw) * .75, pitch=H.pitch, roll=H.roll, head=H.c)); up = T.many(hl, 1.06); lo = T.many([(x, y + .10 + .05 * math.sin(x * 23)) for x, y in hl], 1.06)
    c.drawPath(poly(up + lo[::-1]), paint(C['hair_hi'], .8))
    for x0, x1, y1 in ((-.10, -.50, -.40), (.0, -.20, -.44), (.08, .14, -.46), (.16, .44, -.44)): ink(c, H.many([(x0, -.93), ((x0 + x1) / 2 + .02 * np.sign(x1), -.74), (x1, y1)], 1.05), 2.2, C['hair_ln'], .5 * (1 - H.away), taper=(.6, .3))
    if H.away > .02:
        for x in (-.72, -.42, -.12, .16, .45, .74): ink(c, [H.flat(x * .22, -.98), H.flat(x * .9, -.35), H.flat(x * 1.1, .25), H.flat(x * 1.12, .72) + h * .6], 2.4, C['hair_ln'], .42 * H.away, taper=(.5, .7))
    e = h * .8
    for x, l in ((-1.02, .30), (-.84, .44), (-.66, .26), (.86, .34), (1.0, .24)): b = H.flat(x - .1 * facing(H.yaw), .93 + .1 * H.away) + e; ink(c, [b, b + rot(V(3, -l * 45), H.roll), b + rot(V(4, -l * 90), H.roll)], 3.0, C['hair_ln'], .55, taper=(.05, .9))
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
    a, k = L['ankle'], L['ang']; la, lf = axes(L['face']); ca, sa = math.cos(k), math.sin(k); shin = unit(L['knee'] - a)
    def pt(F, S, U):
        w = lf * (F * ca - U * sa) + la * S; return V(a[0] + w[0], a[1] + TILT * a[2] + F * sa + U * ca + .30 * w[2])
    foot = [(24 + 13.5 * math.cos(t), 11.5 * math.sin(t)) for t in np.linspace(-1.57, 1.57, 9)] + [(-7 + 11 * math.cos(t), 10.5 * math.sin(t)) for t in np.linspace(1.57, 4.71, 9)]
    ground = [pt(F, S, 23) for F, S in foot]; body = np.vstack([ground, pt(23, 0, 12) + CIR * 11.5, pt(-5, 0, 9) + CIR * 13, pt(7, 0, 7) + CIR * 12])
    top = proj(a + shin * 27); mid = proj(a + shin * 8); shaft = lambda g: poly(tube([top, lerp(top, mid, .5), mid + V(0, 6)], [16.5 + g, 14.5 + g, 14.5 + g], cap_start=False))
    up = np.array(ground) - V(0, 5.5); H = hull(body); P = op(poly(H), shaft(0), '+'); U = op(poly(hull(np.vstack([up, body[len(ground):]]))), shaft(0), '+'); O = skia.Path(P); st = paint(C['boot_ln']); st.setStyle(skia.Paint.kStroke_Style); st.setStrokeWidth(5.6); st.setStrokeJoin(skia.Paint.kRound_Join)
    c.drawPath(O, st); c.drawPath(P, paint(C['sole'])); c.save(); c.clipPath(P, True); st.setStrokeWidth(3.2); c.drawPath(U, st); c.drawPath(U, paint(C['boot'])); c.clipPath(U, True); S = skia.Path(U); S.offset(-6, -6); c.drawPath(op(U, S, '-'), paint(C['boot_sh']))
    hl = pt(25, -3, 3); c.drawOval(skia.Rect(float(hl[0]) - 6, float(hl[1]) - 2.2, float(hl[0]) + 3, float(hl[1]) + 1.6), paint('#ffb39c', .75)); c.restore()
    n = unit(np.append(top - mid, 0))[:2]; n = V(-n[1], n[0]); q = top - (top - mid) * .22; ink(c, [q - n * 15, q + V(0, 3), q + n * 15], 2.4, C['boot_ln'], .8)

def leg(c, L):
    a, k, b = proj(L['hip']), proj(L['knee']), proj(L['ankle']); ctr = [a, lerp(a, k, .6), k, lerp(k, b, .5), b]; W = [19, 17, 14.5, 13, 12]
    limb(c, tube(ctr, W), C['leg'], C['leg_ln'], shade=C['leg_sh'], sh=(6, 3), outer=tube(ctr, [w + 2.6 for w in W])); boot(c, L)

def arm(c, A, behind=False):
    s3, e3, w3 = A['sh'], A['el'], A['wr']; fore = unit(w3 - e3); s, e, w = proj(s3), proj(e3), proj(w3); fill = mix(C['coat'], C['coat_sh'], .35) if behind else C['coat']
    e1 = unit(np.cross(fore, V3(0, 0, 1))) if abs(fore[2]) < .97 else V3(1, 0, 0); e2 = np.cross(fore, e1); ang = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    ring = lambda at, r: np.array([proj(at + (e1 * math.cos(t) + e2 * math.sin(t)) * r) for t in ang]); toward = fore[2] > .22
    if not toward: draw_hand(c, A['hand'], C)
    ctr = [s, lerp(s, e, .55), lerp(e, (s + w) / 2, .14), lerp(e, w, .5), w]; W = [17, 17.5, 17.5, 18, 20]; cuff = lambda g: poly(hull(ring(w3, 20 + g)))
    c.drawPath(cuff(2.8), paint(C['coat_ln'])); c.drawPath(poly(tube(ctr, [x + 2.8 for x in W], cap_end=False)), paint(C['coat_ln']))
    for q in (s, e): c.drawCircle(*map(float, q), 20, paint(C['coat_ln']))
    P = op(poly(tube(ctr, W, cap_end=False)), cuff(0), '+')
    for q in (s, e): P = op(P, poly(q + CIR * 17.2), '+')
    c.drawPath(P, paint(fill)); c.save(); c.clipPath(P, True); S = skia.Path(P); S.offset(-6, -6); c.drawPath(op(P, S, '-'), paint(C['coat_sh']))
    for back, lw, al in ((9.5, 2.2, .55),):
        R = ring(w3 - fore * back, 18.8); z = np.array([(e1 * math.cos(t) + e2 * math.sin(t))[2] for t in ang]); i = int(np.argmin(z)); R = np.roll(R, -i, 0); z = np.roll(z, -i); v = R[z > -.05]
        if len(v) > 3: ink(c, v, lw, C['coat_ln'], al, taper=(.1, .1), dense=True)
    d = (s + w) / 2 - e; f = math.hypot(*d) / ARMH
    if f > .35:                                                                   # sleeve folds gather inside the bend
        q = norm(d)
        for k in (-.35, .35): ink(c, [e + q * 17, e + q * 9 + rot(q, 1.57) * k * 9, e + q * 1 + rot(q, 1.57) * k * 24], 2.4, C['coat_ln'], .5 * f, taper=(.1, .8))
    c.restore()
    if toward: c.drawPath(poly(hull(ring(w3 + fore, 16.5))), paint(C['coat_in'])); outline(c, hull(ring(w3, 20)), 2.4, C['coat_ln']); draw_hand(c, A['hand'], C)
ARMH = 43.0

RING = [('n', 2, 18, 15, 0), ('n', 17, 36, 24, 0), ('h', -78, 45, 38, 0), ('h', -40, 48, 41, .15), ('h', 0, 55, 47, .45), ('h', 48, 66, 58, 1)]
class Coat:
    """Solid of revolution with an oval section; every seam, button and pocket sits on its surface and turns with it."""
    def __init__(s, p): s.p = p; s.st = p['stretch']; s.wd = 1 + (1 - s.st) * .8; s.h = proj(p['hip3']); s.br = p['breath'] * .7
    def ring(s, i):
        k, y, rx, rz, w = RING[i]; p = s.p; l = p['lean']; yaw = lerp(p['body'], p['hips'], i / 5)
        c = p['neck'] + rot(V(0, y), l) if k == 'n' else s.h + rot(V(0, y * s.st), l * (1 - w)) + p['hem'] * w
        return c, (rx + (s.br if i == 2 else 0)) * s.wd, rz * s.wd, yaw
    def at(s, u, phi):
        i = min(4, int(u)); t = u - i; a, b = s.ring(i), s.ring(i + 1); c, rx, rz, yaw = (lerp(a[j], b[j], t) for j in range(4)); X, Z = rx * math.sin(phi), rz * math.cos(phi)
        d = -X * math.sin(yaw) + Z * math.cos(yaw); return c + rot(V(X * math.cos(yaw) + Z * math.sin(yaw), TILT * d), s.p['lean'] * (1 - u / 5)), d
    def edge(s, i, sg): c, rx, rz, yaw = s.ring(i); return c + rot(V(sg * math.hypot(rx * math.cos(yaw), rz * math.sin(yaw)), 0), s.p['lean'] * (1 - i / 5))
    def hem(s, n=15):
        c, rx, rz, yaw = s.ring(5); w = math.hypot(rx * math.cos(yaw), rz * math.sin(yaw)); return [c + V(-w * math.cos(t), 12.5 * math.sin(t)) for t in np.linspace(0, math.pi, n)]
    def line(s, c, phi, u0, u1, w, a, taper=(0, 0), bow=0.0):
        Q = [s.at(u, phi + bow * math.sin((u - u0) / (u1 - u0) * math.pi)) for u in np.linspace(u0, u1, 9)]; d = np.mean([q[1] for q in Q]); a *= clamp(d / 10)
        if a > .02: ink(c, [q[0] for q in Q], w, C['coat_ln'], a, taper=taper)
    def across(s, c, u, p0, p1, w, a, sag=0.0):
        Q = [s.at(u + sag * math.sin(math.pi * k), lerp(p0, p1, k)) for k in np.linspace(0, 1, 13)]; run = [q[0] for q in Q if q[1] > 0]
        if len(run) > 3: ink(c, run, w, C['coat_ln'], a, taper=(.1, .1))
    def button(s, c, u, phi, r=5.6):
        q, d = s.at(u, phi); q2, _ = s.at(u, phi + .02); sq = clamp(d / 34, 0, 1)
        if sq > .12: c.save(); c.translate(*map(float, q)); c.scale(sq ** .7, 1); c.drawCircle(0, 0, r, paint(C['coat_ln'])); c.drawCircle(-.5, -.7, r * .72, paint('#fff0cf')); c.restore()

def coat(c, p):
    K = Coat(p); L = [K.edge(i, -1) for i in range(6)]; R = [K.edge(i, 1) for i in range(5, -1, -1)]; hem = K.hem()
    P = np.vstack([spline(L, n=8), hem[1:-1], spline(R, n=8)]); path = shape(c, P, C['coat'], None, shade=C['coat_sh'], sh=(16, 5), soft=.6, grad=('#ffe07a', .28, C['coat_sh'], .30)); c.save(); c.clipPath(path, True)
    for phi, u0, a in ((-1.15, 3.9, .5), (-.36, 4.3, .35), (.62, 4.2, .35), (1.2, 4.0, .5), (2.0, 4.2, .4), (2.75, 4.35, .35), (-2.7, 4.3, .35), (-2.0, 4.1, .45)): K.line(c, phi, u0, 5.2, 3, a, taper=(.8, .1))
    for phi in (-1.57, 1.57): K.line(c, phi, 1.6, 5.2, 1.6, .35)
    K.line(c, .17, .2, 5.25, 2.8, .85); K.line(c, -.06, .2, 5.25, 1.6, .4)
    for sg in (-1, 1):                                                              # patch pockets
        q, d = K.at(4.2, .74 * sg)
        if d > 6: a = clamp(d / 14); K.line(c, .50 * sg, 4.08, 4.62, 2.6, .8 * a); K.line(c, 1.0 * sg, 4.08, 4.62, 2.6, .8 * a); K.across(c, 4.62, .50 * sg, 1.0 * sg, 2.6, .8 * a, .05); K.across(c, 4.06, .45 * sg, 1.05 * sg, 4, .85 * a, .06)
    q, d = K.at(3.3, math.pi)                                                       # half belt and vent on the back
    if d > 0: a = clamp(d / 14); K.across(c, 3.12, math.pi - .72, math.pi + .72, 2.6, .8 * a); K.across(c, 3.46, math.pi - .72, math.pi + .72, 2.6, .8 * a); K.line(c, math.pi, 3.5, 5.25, 2.6, .8); K.line(c, math.pi, 1.1, 3.1, 1.5, .4)
    c.restore(); outline(c, P, 3.6, C['coat_ln']); ink(c, [q + V(0, -7) for q in hem[2:-2]], 1.8, C['coat_ln'], .45)
    for u in (2.42, 3.3, 4.12): K.button(c, u, .055)
    for sg in (-1, 1): K.button(c, 3.29, math.pi + .58 * sg, 4.6)

def hood(c, p):
    a, f = axes(p['body']); n, l = p['neck'], p['lean']; o = -30; cx = f[0] * o; w = lerp(42, 34, abs(f[0])); q = lambda x, y: n + rot(V(cx + x * w, y), l) + p['hair'] * .12; b = clamp(-f[2] * 1.4)
    P = spline([q(.35, -8), q(-.35, -10), q(-.95, 0), q(-1.02, 18), q(-.6, 36 + 8 * b), q(0, 42 + 14 * b), q(.6, 36 + 8 * b), q(1.02, 18), q(.95, 0)], True, 8); path = shape(c, P, C['coat'], C['coat_ln'], 3.4, shade=C['coat_sh'], sh=(9, 9))
    if b > .05: ink(c, [q(-.72, 10), q(-.35, 27), q(0, 31), q(.35, 27), q(.72, 10)], 2.6, C['coat_ln'], .7 * b); ink(c, [q(0, 32), q(.02, 53)], 2, C['coat_ln'], .5 * b)

def scarf_tail(c, p):
    S = p['scarf']; P = tube(S, [9, 12, 13.5, 14, 14.5], cap_end=False, cap_start=True, n=5); path = shape(c, P, C['scarf'], C['scarf_ln'], 3, shade=C['scarf_sh'], sh=(5, 5))
    L = spline(S, n=5); d = np.gradient(L, axis=0); d /= np.hypot(*d.T)[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1); c.save(); c.clipPath(path, True)
    for i in (-9, -5): ink(c, [L[i] - N[i] * 16, L[i] + N[i] * 16], 4.2, C['scarf_st'], taper=(0, 0))
    c.restore()
    for k in np.linspace(-.8, .8, 5): b = L[-1] + N[-1] * 14 * k; ink(c, [b, b + d[-1] * 11 + V(0, 1)], 4.4, C['scarf_ln'], taper=(0, .2)); ink(c, [b, b + d[-1] * 10], 2.4, C['scarf'], taper=(0, .2))

def scarf_wrap(c, p):
    n, l = p['neck'], p['lean']; s = math.sin(p['body']) * 4; q = lambda x, y: n + rot(V(x + s, y), l)
    P = spline([q(-36, -3), q(-22, -17), q(0, -20), q(22, -17), q(36, -3), q(27, 16), q(0, 23), q(-27, 16)], True, 8); path = shape(c, P, C['scarf'], C['scarf_ln'], 3.4, shade=C['scarf_sh'], sh=(6, 9))
    ink(c, [q(-34, 0), q(-10, 11), q(12, 10), q(34, -1)], 2.6, C['scarf_ln'], .75); ink(c, [q(-16, 17), q(4, 18), q(22, 10)], 2, C['scarf_ln'], .5)

def draw(c, p):
    A = p['arms']; cb = math.cos(p['body']); tail_back = cb > -.12; rank = lambda a: .3 * a['sh'][2] + .25 * a['el'][2] + .45 * a['wr'][2]
    order = sorted(A.values(), key=rank); back = [a for a in order if rank(a) <= -12]; front = [a for a in order if rank(a) > -12]; over = [a for a in front if a['wr'][2] > (0 if a['sh'][2] > -16 else 30) and a['wr'][1] < p['neck'][1] + 62]; front = [a for a in front if not any(a is o for o in over)]
    if tail_back: scarf_tail(c, p); hood(c, p)
    for a in back: arm(c, a, True)
    h = Coat(p).hem(); m = (h[0] + h[-1]) / 2; w = abs(h[-1][0] - h[0][0]) / 2 - 4; c.drawPath(poly([m + V(w * math.cos(t), 12.5 * math.sin(t) - (14 if math.sin(t) < 0 else 0)) for t in np.linspace(0, 6.283, 30)]), paint(C['coat_in']))
    for l in sorted(p['legs'].values(), key=lambda l: l['hip'][2] + l['ankle'][2]): leg(c, l)
    coat(c, p)
    if not tail_back: hood(c, p)
    for a in front: arm(c, a)
    scarf_wrap(c, p)
    if not tail_back: scarf_tail(c, p)
    head(c, p)
    for a in over: arm(c, a)
