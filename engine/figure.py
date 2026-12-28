"""A fighter's body (engine/body.py) turned into one sculpted, inked drawing (engine/sculpt.py).

Built the way an animator is taught to: ribcage, pelvis and a spine that bends between them; trapezius running into the shoulder; a deltoid that
caps the arm and follows it; chest and back muscles that stretch with the arm; biceps, forearm and calf that swell as the joint closes.
Volumes and bone lengths never change from drawing to drawing, so parts stay on model from every side and in every pose.
A design is art/NAME.fighter.json: colours, build, garments, hair, face, loose cloth."""
import math, json, functools
import numpy as np, skia
from .draw import paint
from .body import V, frame
from .sculpt import Sculpt, Decals, TEX
from . import acting
UNIT = lambda v: v / (np.linalg.norm(v) + 1e-9)
@functools.lru_cache(None)
def design(fn): return json.load(open(fn))

# ---------------------------------------------------------------- flat drawing tools
NA = 18; TH = np.linspace(0, 2 * math.pi, NA, endpoint=False); CS = np.stack([np.cos(TH), np.sin(TH)], 1)
def rings(C, A, B): return C[:, None] + A[:, None] * CS[None, :, :1] + B[:, None] * CS[None, :, 1:]
def silhouette(cam, P):
    import shapely; q, d = cam.proj(P); return shapely.union_all(shapely.convex_hull(shapely.multipoints(np.concatenate([q[:-1], q[1:]], 1))))
def biggest(g):
    import shapely; P = [q for q in shapely.get_parts(g) if q.geom_type == 'Polygon']; return max(P, key=lambda q: q.area) if P else None
def loops(g):
    import shapely; return [np.array(q.exterior.coords)[:-1] for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and q.area > 1]
def path(L):
    p = skia.Path()
    for P in L: p.addPoly([skia.Point(float(a), float(b)) for a, b in P], True)
    return p
def resample(P, step, closed=True):
    Q = np.vstack([P, P[:1]]) if closed else P; s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    if s[-1] < 1e-3: return P
    n = max(4 if closed else 3, int(s[-1] / step)); u = np.linspace(0, s[-1], n, endpoint=not closed); return np.stack([np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], 1)
def ink(c, P, w, color, closed=True, taper=(0, 0), seed=0, lean=(.5, .8)):
    """A pen line with weight: heavy on the shadow side, thin toward the light, tapering where asked."""
    if len(P) < 2: return
    P = resample(P, max(2.2, w * .9), closed); n = len(P)
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T = T / (np.hypot(*T.T)[:, None] + 1e-6); N = np.stack([T[:, 1], -T[:, 0]], 1)
    if closed and np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)) < 0: N = -N
    s = np.arange(n) * 2.2; k = .78 + .34 * np.clip(N @ np.array(lean), -.8, 1) + .16 * np.sin(s / 23 + seed) * np.sin(s / 61 + seed * 2.1) if closed else np.full(n, 1.)
    if not closed:
        u = np.linspace(0, 1, n)
        if taper[0]: k = k * np.clip(u / taper[0], .08, 1) ** .7
        if taper[1]: k = k * np.clip((1 - u) / taper[1], .08, 1) ** .7
    h = (w * .5 * k)[:, None]; a, b = P + N * h, P - N * h
    if closed: p = path([a, b[::-1]]); p.setFillType(skia.PathFillType.kEvenOdd); c.drawPath(p, paint(color)); q = paint(color); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(max(.6, w * .45)); q.setStrokeJoin(skia.Paint.kMiter_Join); c.drawPath(path([P]), q)
    else: c.drawPath(path([np.vstack([a, b[::-1]])]), paint(color))
def shade_path(p, dx, dy): S = skia.Path(p); S.offset(float(dx), float(dy)); return S
def smooth(P, n=8, closed=False):
    """Catmull-Rom through points."""
    P = np.asarray(P, float); m = len(P)
    if m < 3: return P
    Q = np.vstack([P[-1], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = Q[i:i + 4]; t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + ([] if closed else [P[-1:]]))
def pen(c, P, w, color, taper=(.3, .5), sm=True):
    """One pen stroke: thin, full, thin."""
    P = smooth(P, 8) if sm else np.asarray(P, float); T = np.gradient(P, axis=0); N = np.stack([T[:, 1], -T[:, 0]], 1); N /= np.hypot(*N.T)[:, None] + 1e-9; u = np.linspace(0, 1, len(P)); k = np.ones(len(P))
    if taper[0]: k *= np.clip(u / taper[0], .10, 1) ** .7
    if taper[1]: k *= np.clip((1 - u) / taper[1], .10, 1) ** .7
    h = (w * .5 * k)[:, None]; c.drawPath(path([np.vstack([P + N * h, (P - N * h)[::-1]])]), paint(color))
def fill(c, P, color, sm=True): c.drawPath(path([smooth(P, 6, True) if sm else np.asarray(P, float)]), paint(color))

# ---------------------------------------------------------------- the face, drawn flat in head units: x to their left, y up, 1 = skull radius
class Face:
    S = TEX / 2; UP = -.42
    def __init__(s, c, k, D, E): s.c, s.k, s.D, s.E = c, k, D, E
    def at(s, P): P = np.asarray(P, float); return np.stack([(P[:, 0] * .5 + .5) * TEX, (.5 - (P[:, 1] - s.UP) * .5) * TEX], 1)
    def ink(s, P, w, color=None, taper=(.3, .5)): pen(s.c, s.at(smooth(P, 8)), w * s.S, color or s.D['line'], taper, False)
    def shape(s, P, color, sm=True): fill(s.c, s.at(smooth(P, 6, True) if sm else P), color, False)
    def draw(s):
        D, E, k = s.D, s.E, s.k; skin = D['colors']['skin']; line = D['line']; sn, kn = E['snarl'], E['knit']
        for g in (-1, 1): s.eye(g, E)
        lift = .02 * sn; s.ink([(.02, -.60), (.075, -.755 + lift), (-.015, -.79 + lift)], .020, line, (.7, .35)); s.shape([(.075, -.755 + lift), (-.02, -.79 + lift), (.03, -.83 + lift), (.10, -.79 + lift)], skin[1])
        if kn > .3: [s.ink([(g * .065, -.055), (g * (.085 + .02 * kn), -.12), (g * .075, -.12 - .10 * kn)], .017 * kn, line, (.4, .5)) for g in (-1, 1)]
        if sn > .45:
            q = (sn - .45) / .55; [s.ink([(g * .035, -.375 - .055 * i), (g * (.10 + .02 * i), -.345 - .06 * i)], .013 * (.4 + .6 * q), line, (.4, .6)) for g in (-1, 1) for i in (0, 1)]      # the nose wrinkles
            [s.ink([(g * .155, -.735), (g * .27, -.80 - .02 * q), (g * .335, -.90 - .05 * q)], .015 * (.4 + .6 * q), line, (.6, .6)) for g in (-1, 1)]                               # cheeks pulled up by the lip
        s.mouth(E)
        if E['scuff']: [s.ink([(-.62 + x, -.74 + y), (-.46 + x, -.66 + y)], .020, '#a8403a', (.4, .4)) for x, y in ((0, 0), (.02, -.08), (-.03, .09))]
        if E['sweat'] > .5:
            for x, y, r in ((.56, -.74, .058), (-.60, -.68, .050)): t = np.linspace(0, 2 * math.pi, 24); O = np.stack([x + r * .8 * np.sin(t) * np.sin(t / 2) ** 1.2, y + r * 1.5 * np.cos(t)], 1); s.shape(O, '#e8f4fb' if k == 0 else '#b9c4dc', False); pen(s.c, s.at(np.vstack([O, O[:2]])), .010 * s.S, line, (0, 0), False)
    def eye(s, g, E):
        D, c, k = s.D, s.c, s.k; an, wo, sq = E['anger'], E['worry'], E['squint']; x0, y0 = D.get('eyeat', (.40, -.36)); w, h0 = D.get('eyesize', (.235, .155)); op = E['open'] * (1 - max(0, E['wink'] * g)); h = h0 * max(op, .02); tilt = (D.get('slant', .20) + an * .16 - wo * .22); line = D['line']; shut = op < .16
        f = lambda P: np.stack([g * (x0 + np.asarray(P, float)[:, 0] * w), y0 + np.asarray(P, float)[:, 1] * h + np.asarray(P, float)[:, 0] * w * tilt], 1)
        top = np.array([(-1.0, -.30), (-.72, .48), (-.10, .92), (.52, .74), (1.02, .06)]); bot = np.array([(.80, -.62), (.25, -1.0), (-.45, -.92), (-.90, -.55)]); bot[:, 1] += sq * np.array([.30, .62, .58, .25]); T, B = smooth(top, 8), smooth(bot, 8); O = np.vstack([T, B]); white = '#fbf8f4' if k == 0 else '#c9c0d2'
        if shut:                                                                          # a shut eye is one bold curve; forced shut, it bends down and creases
            ti = E['tight']; C = [(-.95, -.02), (-.35, -.17 + .30 * ti), (.35, -.15 + .28 * ti), (1.10, .10 - .16 * ti)]; F = lambda P: np.stack([g * (x0 + np.asarray(P)[:, 0] * w), y0 - .03 + np.asarray(P)[:, 1] * h0 + np.asarray(P)[:, 0] * w * tilt * .7], 1); ti > .6 or s.ink(F(C), .058, line, (.30, .30))
            if ti > .6: s.ink(F([(1.12, .42), (.35, .16), (-.90, -.16)]), .062, line, (.35, .10)); s.ink(F([(-.90, -.16), (.15, -.30), (.95, -.62)]), .040, line, (.10, .5)); [s.ink(F(q), .016, line, (.5, .6)) for q in ([(1.20, .02), (1.60, .10)], [(1.10, -.22), (1.50, -.36)], [(-.45, -.72), (.10, -.88), (.60, -1.02)])]
        else:
            p = path([s.at(f(O))]); c.drawPath(p, paint(white)); c.save(); c.clipPath(p, True); hh = h0 * min(1, max(op, .3))
            t = np.linspace(0, 2 * math.pi, 40); gx, gy = E['gx'] * .22 * g, E['gy'] * .2; r = D.get('iris_size', .115) * E['iris']; cx, cy = g * (x0 - .06 * w) + gx * w * g, y0 + .03 * h0 * (1 - sq) + gy * h0; el = lambda a, b, dx=0, dy=0: np.stack([cx + dx * r + a * r * np.cos(t), cy + dy * r + b * r * np.sin(t)], 1); pu = .82 + .18 * E['iris'] if E['iris'] > .8 else .80
            s.shape(el(1.0, 1.32), line, False); s.shape(el(.86, 1.18), D['iris'] if k == 0 else D['irisD'], False); c.save(); c.clipPath(path([s.at(el(.86, 1.18))]), True); s.shape(el(1.3, .9, 0, .78), D['irisD'], False); c.restore(); s.shape(el(.40 * pu, .58 * pu, 0, .05), '#120c14', False); s.shape(el(.26, .32, -.36, .50), '#ffffff', False)
            c.restore()
            # upper lid: a thick wedge, heaviest at the outer corner; the lower lid is only suggested
            u = np.linspace(0, 1, len(T)); th = (np.interp(u, [0, .2, .7, 1], [.012, .034, .050, .020]))[:, None]; A = f(T); up = A + th * np.array([g * .25, 1.0]); tail = f([(1.30, .18 if op > .5 else -.2)]); s.shape(np.vstack([A, tail, up[::-1]]), line, False)
            s.ink(f(B[4:-6]), .017 + .010 * sq, line, (.4, .5)); s.ink(f([(-.62, 1.22), (-.05, 1.60), (.55, 1.42)]) if op > .5 else f([(-.5, 2), (0, 2.4), (.5, 2.2)]), .012, line, (.5, .5))
            if sq > .35: q = f([(-.50, -1.0), (.05, -1.0), (.60, -.8)]) - [0, .075]; s.ink(q, .013 * min(1, sq * 1.6), line, (.5, .5))
        # brow: a blade that presses on the eye in anger and lifts at the inner end in pain
        ey = -.05 * (op < .6) + .05 * max(0, op - 1) / .26
        q = np.array([(-.30, .165 - .115 * an + .19 * wo), (-.10, .215 - .04 * an + .055 * wo), (.16, .290 - .035 * wo), (.36, .235 - .02 * an - .13 * wo)]) + [0, E['up'] * .10 + ey]; q[:, 0] += x0; bt = np.array([.085, .090, .062, .0]) * D.get('brow', 1); b0 = np.stack([g * q[:, 0], y0 + q[:, 1]], 1); b1 = b0 + np.stack([bt * 0, bt], 1); O = np.vstack([smooth(b0, 8), smooth(b1, 8)[::-1]]); bc = D['browc']; s.shape(O + 0, line, False)
        if bc != line: m = O.mean(0); I = np.vstack([smooth(b0 + np.stack([bt * 0, bt * .16], 1), 8), smooth(b1 - np.stack([bt * 0, bt * .16], 1), 8)[::-1]]); s.shape(m + (I - m) * [.95, 1], bc, False)
    def mouth(s, E):
        y = -.985; line = s.D['line']; white = '#fbf8f4' if s.k == 0 else '#c9c0d2'; red = '#b0454c' if s.k == 0 else '#6e2434'; dark = '#4a1520'; f = lambda P: np.asarray(P, float) + [0, y]; T, B = np.array(E['top']), np.array(E['bot']); gap = float((T - B)[:, 1].max()); c = s.c; low = B[:, 1].min()
        if gap < .035:
            s.ink(f((T + B) / 2), .025, line, (.25, .25)); s.ink(f([(-.05, -.10), (.05, -.10)]), .014, line, (.5, .5))
            if T[4, 1] > .035: s.ink(f([(T[4, 0] - .02, T[4, 1] + .045), (T[4, 0] + .02, T[4, 1]), (T[4, 0] + .012, T[4, 1] - .05)]), .016, line, (.4, .4))
            return
        t, b = smooth(T, 8), smooth(B, 8); O = f(np.vstack([t, b[::-1]])); p = path([s.at(O)]); c.drawPath(p, paint(dark)); c.save(); c.clipPath(p, True); cl = E['clench']
        if E['tongue'] > .3: s.shape(f([(-.15, low - .02), (-.09, low + .095), (0, low + .115), (.09, low + .095), (.15, low - .02), (0, low - .1)]), red)
        inset = lambda e, q: e * [.93, 1] + [e[:, 0].mean() * .07, 0] + [0, q]; mid = (t + b) / 2
        if cl > .35: s.shape(f(np.vstack([inset(t, .05), inset(b, -.05)[::-1]])), white, False); s.ink(f(inset(mid, .006)), .018, line, (.12, .12)); w = np.ptp(T[:, 0]); [s.ink(f([(x, np.interp(x, t[:, 0], t[:, 1])), (x, np.interp(x, b[:, 0], b[:, 1]))]), .008, '#b9a9b4' if s.k == 0 else '#8a7c98', (.1, .1)) for x in T[:, 0].mean() + np.array([-.27, -.10, .10, .27]) * w]
        else:
            if E['teeth'] > .01: s.shape(f(np.vstack([inset(t, .06), (inset(t, 0) - [0, E['teeth']])[::-1]])), white, False)
            if E['lower'] > .01: s.shape(f(np.vstack([inset(b, -.06), (inset(b, 0) + [0, E['lower']])[::-1]]) * [.9, 1]), white, False)
        c.restore(); pen(c, s.at(np.vstack([O, O[:2]])), .024 * s.S, line, (0, 0), False); s.ink(f([(-.05, low - .055), (.05, low - .055)]), .014, line, (.5, .5))

# ---------------------------------------------------------------- the figure
class Figure:
    def __init__(s, fn): s.D = design(fn); s.col = s.D['colors']; s.art = Decals()
    def build(s, cam, S, cloth=None, look=None, time=0): s.cam, s.S, s.cloth, s.look = cam, S, cloth or {}, look or {}; return s
    def sheet(s, name, lo, hi, per, key, fn):
        """Costume art for one form, drawn on (degrees round, metres along)."""
        def go(c, k):
            X = lambda P: np.stack([(np.asarray(P, float)[:, 1] / 360 + .5) * TEX, (np.asarray(P, float)[:, 0] - lo) / (hi - lo) * TEX], 1)
            def shape(P, color, line=None, w=.0045, sm=False):
                Q = X(smooth(P, 8, True) if sm else P); c.drawPath(path([Q]), paint(s.col[color][k]))
                if line:                                                                # an even outline, although the sheet is stretched round the form
                    q = paint(s.D['line']); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w); q.setStrokeJoin(skia.Paint.kRound_Join); c.save(); c.scale(TEX / per, TEX / (hi - lo)); c.drawPath(path([X(P) * [per / TEX, (hi - lo) / TEX]]), q); c.restore()
            def stroke(P, w=.004, color=None, taper=(.25, .5), sm=True):
                # width stays right although a sheet is stretched round the limb
                P = np.asarray(P, float); P = smooth(P, 8) if sm else P; M = np.stack([P[:, 1] / 360 * per, P[:, 0]], 1); T = np.gradient(M, axis=0); N = np.stack([T[:, 1], -T[:, 0]], 1); N /= np.hypot(*N.T)[:, None] + 1e-9; u = np.linspace(0, 1, len(M)); q = np.ones(len(M))
                if sm and taper[0]: q *= np.clip(u / taper[0], .12, 1) ** .7
                if sm and taper[1]: q *= np.clip((1 - u) / taper[1], .12, 1) ** .7
                A, B = M + N * (w * .5 * q)[:, None], M - N * (w * .5 * q)[:, None]
                Q = X(np.stack([np.vstack([A, B[::-1]])[:, 1], np.vstack([A, B[::-1]])[:, 0] / per * 360], 1))
                for d in (-TEX, 0, TEX): c.drawPath(path([Q + [d, 0]]), paint(color or s.D['line']))
            fn(c, k, shape, stroke)
        return s.art.paint(name, key, go)
    # ------------------------------------------------------------ body
    def sculpt(s):
        G = s.G = Sculpt(); D, S = s.D, s.S; J, R = S['J'], S['R']; s.B = {**dict(muscle=1., chest=1., arm=1., leg=1.), **D.get('build', {})}; s.C = lambda n: s.col[n][:2]
        s.torso(G, J, R); s.legs(G, J, R); s.arms(G, J, R); s.head(G, J, R); s.loose(G)
        return G
    def torso(s, G, J, R):
        D, B = s.D, s.B; Pv, Ch = R['pelvis'], R['chest']; F, U, L = Ch; top, mid, hip = J['top'], J['mid'], J['hip']; m, q = B['muscle'], B['chest']
        lay = s.sheet('torso', -.14, .56, .82, 0, s.torso_art); G.group('torso', *s.C(D['torsofill']), soft=B.get('soft', .030), thr=.02, cast=.30, per=.82, layer=lay, mat='torso')
        G.frame_torso(hip, top, Pv, Ch, .46, (.15, .11), -.14, .56)
        rc = top - U * .150; G.cone(rc + U * .055 - F * .004, rc - U * .085, .128 * q, .108 * q, .03, F, .80)                                          # ribcage
        G.cone(mid + Ch[1] * .06, hip + Pv[1] * .03, .100 * B.get('waist', 1), .104 * B.get('waist', 1), .09, UNIT(Pv[0] + F), .80)                       # waist
        for g, k in ((1, 'L'), (-1, 'R')):
            sh, el = J[k + 'sh'], J[k + 'el']; arm = UNIT(el - sh); up = max(0, arm @ U); pull = sh - top - L * g * .185
            a = top - U * .118 + F * .058 * q + L * g * .046; b = top - U * (.105 - .05 * up) + F * (.056 + .02 * max(0, arm @ F)) * q + L * g * .098 + pull * .3
            G.cone(a, b, .058 * q * (.75 + .25 * m), (.050 - .010 * up) * q * (.75 + .25 * m), .018, F, .66)                                              # pectoral: thins as the arm lifts
            G.cone(sh - U * .09 - L * g * .035 - F * .018, mid + U * .05 + L * g * .060 - F * .01, .052 * q, .046, .05, F, .85)                             # latissimus
            G.cone(top + U * .062 + L * g * .020 - F * .016, sh + U * (.002 + .012 * up) - L * g * .030 - F * .010, .046 * (.7 + .3 * m), .036 * (.7 + .3 * m), .05)       # trapezius
        G.group('neck', *s.C('skin'), parent='torso', at=J['neck'] - U * .05, k=.05 if D['torsofill'] == 'skin' else .0, reach=getattr(s, 'neckreach', (.05, .10)), soft=.02, thr=.10, cast=.22, per=.3)
        G.cone(top + U * .0 - F * .012, J['neck'] + R['head'][1] * .02 - F * .004, .054 * B.get('neck', 1), .047 * B.get('neck', 1), .02)
        for g in (1, -1): G.cone(J['neck'] + R['head'][1] * .03 + R['head'][2] * g * .040 - R['head'][0] * .01, top + F * .034 + L * g * .010 + U * .005, .014, .012, .02)
        for i, b in enumerate(D.get('belts', [])):
            h, half, extra, f = b['at'], b['h'], b.get('r', .0), b['fill']; X = Pv if h < .14 else Ch; c = hip + Pv[1] * h if h < .14 else top + U * (h - .46); G.group(f'belt{i}', *s.C(f), soft=.008, thr=.02, cast=.12, per=.7, layer=s.sheet(f'belt{i}', -half * 1.2, half * 1.2, .7, 0, functools.partial(s.wrap_art, half, b.get('folds', 3))))
            G.frame_limb(c, c + X[1], X[0]); G.G[-1]; g = len(G.G) - 1; G.D[12, g, 3], G.D[13, g, 3] = -half * 1.2, half * 1.2; G.drum(c, X[1], X[2], half, .118 * B.get('waist', 1) + extra, .096 * B.get('waist', 1) + extra, min(half * .9, .022))
        if 'scarf' in D: s.scarf(G, J, R, D['scarf'])
        if 'collar' in D:
            q = D['collar']; c = top + U * (.040 + q.get('up', 0)) - F * .008; X = UNIT(U * .9 + R['head'][1] * .3 - F * .10); A = UNIT(L - X * (L @ X)); G.group('collar', *s.C(q['fill']), parent='torso', at=top, k=.02, reach=(.1, .2), soft=.02, thr=.02, cast=.2); G.drum(c, X, A, q.get('h', .045), q.get('r', .072), q.get('r', .072) * 1.02, .008, q.get('flare', .18))
    def scarf(s, G, J, R, q):
        """Two loose turns of cloth, lower in front, that ride on the shoulders."""
        Ch = R['chest']; F, U, L = Ch; f = q['fill']
        for i, (up, r, t, dip) in enumerate(((.050, .074, .034, .030), (.012, .094, .036, .050))):
            G.group(f'scarf{i}', *s.C(f), soft=.016, thr=.05, cast=.16, crease=1.); n = 14; a = np.linspace(0, 2 * math.pi, n + 1); c = J['top'] + U * up - F * .006; P = [c + F * math.cos(x) * r * .92 + L * math.sin(x) * r * 1.06 - U * (dip * max(0, math.cos(x)) ** 1.5 - .012 * math.sin(2 * x + i * 2)) for x in a]; T = [t * (1 + .16 * math.sin(3 * x + i * 2.1) + .16 * max(0, math.cos(x))) for x in a]
            for j in range(n): G.cone(P[j], P[j + 1], T[j], T[j + 1], .012, U, .92)
    def wrap_art(s, half, n, c, k, shape, stroke):
        for i in range(n): y = half * (-.62 + 1.24 * (i + .5) / n); a = 40 * (i % 2) + 30 * i; stroke([(y - half * .25 * (1 if i % 2 else -1), -178 + a), (y, -95 + a), (y + half * .22 * (1 if i % 2 else -1), -10 + a), (y + half * .05, 60 + a)], .0042, taper=(.3, .4))
    def torso_art(s, c, k, shape, stroke):
        D = s.D
        for q in D.get('patches', []):
            P = np.array(q['at'], float); P = P if q.get('sharp') else smooth(P, 8, True); shape(P, q['fill'], q.get('ink', 1), .0050 * q.get('ink', 1))
            if q.get('chest'):                                                          # muscles seen on bare skin: only the lines that matter
                sk = s.col['skin'][1]; c.save()
                stroke([(.395, 0), (.36, 1), (.325, 0)], .0040); stroke([(.262, 0), (.215, 1), (.17, 0)], .0036); stroke([(.300, 4), (.288, 14), (.296, 25)], .0034, taper=(.3, .4)); stroke([(.300, -4), (.288, -14), (.296, -25)], .0034, taper=(.3, .4)); stroke([(.232, 3), (.228, 12), (.235, 20)], .0030); stroke([(.232, -3), (.228, -12), (.235, -20)], .0030); stroke([(.432, 3), (.442, 14), (.446, 26)], .0034, taper=(.4, .5)); stroke([(.432, -3), (.442, -14), (.446, -26)], .0034, taper=(.4, .5)); c.restore()
        for q in D.get('seams', []): stroke(q['at'], .0044 * q.get('w', .7), s.col[q['color']][k] if 'color' in q else None, (.2, .5))
    # ------------------------------------------------------------ arms
    def arms(s, G, J, R):
        D, B = s.D, s.B; Ch = R['chest']; U = Ch[1]; q0 = D['arm']; m, z = B['muscle'], B['arm']; thick = q0.get('cloth', 0); f = q0['fill']; same = f == D['torsofill']
        for q, g in (('R', -1), ('L', 1)):
            a, e, w = J[q + 'sh'], J[q + 'el'], J[q + 'wr']; out = Ch[2] * g; T, T2 = UNIT(e - a), UNIT(w - e); front = -s.S['pole'][q + 'arm']; bend = math.acos(max(-1, min(1, T @ T2))) / math.pi; front = UNIT(front - T * (front @ T)); side = np.cross(T, front); flex = min(1, bend * 1.7); lift = max(0, T @ U)
            L1 = np.linalg.norm(e - a); at = lambda t, o=0, d=front: a + (e - a) * t + d * o; r = lambda x: (x * z) * (1 if thick else 1) + thick
            G.group('up' + q, *s.C(f), parent='torso', at=a - out * .02, k=.060 if same else .045, reach=(.075, .150), soft=B.get('soft', .02) * .8, thr=.02, cast=.26, per=.30, layer=s.sheet('up' + q0['fill'], -.08, .30, .30, 0, s.upper_art), mat='torso' if thick and same else f); G.frame_limb(a, a + T, front, -.08, .30)
            cap = UNIT(out * .85 + U * .25 - T * .2); G.cone(a + cap * .006 + T * .010, at(.44, .004, UNIT(out + front * .2)), r(.057 * (.86 + .14 * m)), r(.036), .02)          # deltoid wraps the shoulder and points into the arm
            G.cone(at(.05), at(.98), r(.046), r(.034), .03)
            G.cone(at(.34, .016 + .010 * flex), at(.72, .010 + .006 * flex), r(.034 + .010 * flex * m), r(.028 + .004 * flex), .022)                                             # biceps rises as the elbow closes
            G.cone(at(.22, -.016), at(.66, -.012), r(.036 + .004 * m), r(.028), .024)                                                                                            # triceps
            if thick: G.ruck(q0.get('fold', .004), 4., .10, .92, .22, 0., 1.)
            G.group('fore' + q, *s.C(f), parent='up' + q, at=e, k=.030, reach=(.05, .11), soft=.016, thr=.02, cast=.22, per=.28, layer=s.sheet('fore' + f, 0, .30, .28, 0, s.fore_art), mat='torso' if thick and same else f); fr2 = UNIT(front - T2 * (front @ T2)); G.frame_limb(e, e + T2, fr2, 0, .30); at2 = lambda t, o=0, d=fr2: e + (w - e) * t + d * o
            sd = np.cross(T2, fr2); G.cone(e, at2(.42), r(.036), r(.038), .02); G.cone(at2(.10, .012, sd * -g), at2(.44, .006, sd * -g), r(.035 + .003 * m), r(.030), .022); G.cone(at2(.35), at2(1.0), r(.036), r(.0265), .03, np.cross(T2, sd), .90); G.cone(at2(.0, -.008), at2(.12, -.010), r(.031), r(.030), .02)
            if thick: G.ruck(q0.get('fold', .004), 4., .10, .06, .20, 0., 0.)
            if 'wrap' in q0:
                t0, t1, extra, wf = q0['wrap']; G.group('band' + q, *s.C(wf), soft=.012, thr=.02, cast=.18, per=.24, layer=s.sheet('band' + wf, 0, .30, .24, 0, functools.partial(s.band_art, t0 * .26, t1 * .26, q0.get('bands', 6)))); G.frame_limb(e, e + T2, fr2, 0, .30); G.cone(at2(t0 + .06), at2(.55), r(.0385) + extra, r(.0355) + extra, .02); G.cone(at2(.5), at2(t1 - .05), r(.0365) + extra, r(.0265) + extra + q0.get('flare', 0), .02)
            if 'cuff' in q0: h, rr, wf = q0['cuff']; G.group('cuff' + q, *s.C(wf), soft=.01, thr=.02, cast=.12); G.drum(at2(1 - h / .26 - .03), T2, fr2, h, rr, rr * .92, .008, .10)
            s.hand(G, q, g, e, w, fr2, R)
    def upper_art(s, c, k, shape, stroke):
        if s.D['arm'].get('cloth'): [stroke(P, .0036) for P in ([(.24, -60), (.20, -10), (.17, 30)], [(.27, 70), (.235, 30), (.215, -5)], [(.06, 150), (.10, 175), (.13, 200)])]
        else: stroke([(.118, 95), (.150, 62), (.185, 40)], .0040, taper=(.35, .6)); stroke([(.118, -95), (.150, -62), (.185, -40)], .0040, taper=(.35, .6)); stroke([(.235, 60), (.262, 40), (.275, 10)], .0034, taper=(.5, .4))
    def fore_art(s, c, k, shape, stroke):
        if s.D['arm'].get('cloth'): [stroke(P, .0036) for P in ([(.02, 40), (.06, 0), (.10, -30)], [(.03, -50), (.08, -70), (.13, -75)])]
        else: stroke([(.035, 70), (.075, 48), (.12, 36)], .0036, taper=(.35, .6)); stroke([(.02, 165), (.04, 180), (.025, 197)], .0036, taper=(.4, .4))
    def band_art(s, a, b, n, c, k, shape, stroke):
        for i in range(n): y = a + (b - a) * (i + .4) / n; d = .010 * (1 if i % 2 else -.75); stroke([(y - d, -185), (y - d * .3, -90), (y + d, 0), (y + d * .3, 90), (y - d, 180)], .0032, taper=(.02, .02)); 
    def hand(s, G, q, g, e, w, pole, R):
        """Palm, knuckles and five jointed fingers; each finger curls on its own, so a hand can lock, brace, claw, splay, point or hang loose."""
        D = s.D; F = UNIT(w - e); gr, spr, pt, wb = s.S['grip'][0 if q == 'R' else 1]; Ch = R['chest']; up = Ch[1] - F * (F @ Ch[1]); up = UNIT(up) if np.linalg.norm(up) > .25 else UNIT(Ch[0] * -(F @ Ch[1]) - F * (F @ (Ch[0] * -(F @ Ch[1])))); X0 = UNIT(np.cross(F, up)); inn = X0 if X0 @ (Ch[2] * -g) > 0 else -X0; k = D.get('hand', 1.0) * 1.22; back = UNIT(up * .86 - inn * .5); X = UNIT(-inn - back * (back @ -inn)); fl = D.get('handfill', 'skin')
        wb = math.radians(wb); F, back = F * math.cos(wb) + back * math.sin(wb), back * math.cos(wb) - F * math.sin(wb)
        G.group('hand' + q, *s.C(fl), parent=None if 'wrap' in D['arm'] or 'cuff' in D['arm'] else 'fore' + q, at=w, k=.02, reach=(.03, .07), soft=.009, thr=.02, cast=.14, per=.3); C = lambda f, x=0, b=0: w + (F * f + X * x + back * b) * k
        G.cone(C(.004), C(.030, 0, .002), .024 * k, .029 * k, .02, back, .80); G.cone(C(.058, -.020, .002), C(.056, .021, 0), .0235 * k, .0205 * k, .016); G.cone(C(.03, -.012, -.004), C(.03, .014, -.004), .025 * k, .022 * k, .02)
        for i_, (off, ln, rr, fan) in enumerate(((-.0305, .94, 1.04, -.30), (-.0100, 1.03, 1.06, -.09), (.0110, .98, 1.02, .11), (.0300, .84, .92, .34))):
            gf = min(1, max(0, gr + gr * (1 - gr) * (-.55, -.10, .25, .55)[i_])) * (1 - pt * (i_ == 0)); lat = (fan * (.22 + spr) - fan * .22 * gf) * (1 - .8 * gf); Fd = UNIT(F * math.cos(lat) + X * math.sin(lat)); op = 1 - .10 * (1 - gf); p = C(.066, off, .004 + .003 * (1 - abs(i_ - 1.3) * .6) * (1 - gf)); a = -.10 * gf - .16 * spr * (1 - gf); hook = spr * gf * (1 - gf) * 1.6                       # a claw bends at the middle joint and lifts at the knuckle
            for i, (Ln, r1, r2) in enumerate(((.036, .0128, .0125), (.027, .0125, .0116), (.021, .0114, .0092))):
                a += (gf * 1.52 + (1 - gf) * .13) * (1 if i else .86) + hook * (.7 if i == 1 else .2 if i else -.6); n = p + (Fd * math.cos(a) - back * math.sin(a)) * Ln * ln * k * (1 + .10 * (1 - gf)); G.cone(p, n, r1 * k * rr * op, r2 * k * rr * op, .0028); p = n
        p = C(.018, -.026, -.010); P = [p]
        for v, Ln in zip((F * .75 - X * (.55 + .55 * spr) - back * .35, F * (.85 - .55 * gr) + X * .55 * gr - back * .75 * gr - X * (.25 + .55 * spr) * (1 - gr), F * (.8 - .75 * gr) + X * 1.2 * gr - back * .15 * gr), (.032, .031, .026)): p = p + UNIT(v) * Ln * k; P.append(p)
        for i, (r1, r2) in enumerate(((.019, .0155), (.0150, .0140), (.0140, .0105))): G.cone(P[i], P[i + 1], r1 * k, r2 * k, .006 if i else .012)
    # ------------------------------------------------------------ legs
    def legs(s, G, J, R):
        D, B = s.D, s.B; q0 = D['leg']; f = q0['fill']; Pv = R['pelvis']; hip = J['hip']; bag, z, m = q0.get('baggy', 0), B['leg'], B['muscle']; wd = B.get('waist', 1)
        G.group('seat', *s.C(f), soft=.026, thr=.02, cast=.26, per=.8); G.cone(hip + Pv[1] * .055, hip + Pv[1] * .0, .106 * wd + bag * .05, .112 * wd + bag * .10, .04, Pv[0], .80)
        if bag: G.cone(hip - Pv[2] * .045 - Pv[1] * .045 - Pv[0] * .012, hip + Pv[2] * .045 - Pv[1] * .045 - Pv[0] * .012, .104, .104, .06)                  # loose cloth bridges the seat
        else: [G.cone(hip + Pv[2] * g * .060 - Pv[1] * .02 - Pv[0] * .030, hip + Pv[2] * g * .070 - Pv[1] * .055 - Pv[0] * .026, .072 * B.get('seat', 1), .066 * B.get('seat', 1), .05) for g in (1, -1)]
        for q, g in (('R', -1), ('L', 1)):
            h, k, a = J[q + 'hp'], J[q + 'kn'], J[q + 'an']; pole = s.S['pole'][q + 'leg']; T, T2 = UNIT(k - h), UNIT(a - k); fr = UNIT(pole - T * (pole @ T)); fr2 = UNIT(pole - T2 * (pole @ T2)); bend = math.acos(max(-1, min(1, T @ T2))) / math.pi; at = lambda t, o=0, d=fr: h + (k - h) * t + d * o; at2 = lambda t, o=0, d=fr2: k + (a - k) * t + d * o; r = lambda x: x * z
            G.group('thigh' + q, *s.C(f), parent='seat', at=h, k=.15 if bag else .08, reach=(.16, .30) if bag else (.13, .24), soft=.026, thr=.02, cast=.28, per=.55, layer=s.sheet('thigh' + q, 0, .46, .60, round(bend * 6), functools.partial(s.thigh_art, round(bend * 6) / 6)), mat=f, crease=.6); G.frame_limb(h, h + T, fr, 0, .46)
            if bag:
                G.cone(at(.07), at(.52, .004), r(.088), r(.102 + bag * .25), .04); G.cone(at(.48, .002), at(.98, .004), r(.102 + bag * .25), r(.082 + bag * .22), .04); G.cone(at(.62, -.020), at(.92, -.026), r(.080), r(.066 + bag * .3), .04); G.ruck(.0050, 2.3, .16, .86, .22, 3.14, .6 + g)
            else:
                G.cone(at(.05), at(.95), r(.084), r(.056), .04); G.cone(at(.22, .020), at(.70, .016), r(.070 + .004 * m), r(.050), .035); G.cone(at(.25, -.022), at(.75, -.012), r(.064), r(.044), .035); G.cone(at(.94, .008), at(1.0, .010), r(.050), r(.046), .02); G.ruck(.0024, 4., .10, .05, .12, 0., .6 + g)
            G.group('shin' + q, *s.C(f), parent='thigh' + q, at=k, k=.050 if bag else .035, reach=(.09, .18), soft=.024, thr=.02, cast=.24, per=.45, layer=s.sheet('shin' + q, 0, .46, .55, round(bend * 6), functools.partial(s.shin_art, round(bend * 6) / 6)), mat=f, crease=.45); G.frame_limb(k, k + T2, fr2, 0, .46)
            if bag:
                end = q0.get('gather', .62); G.cone(k, at2(end * .55, -.008), r(.082 + bag * .22), r(.092 + bag * .45), .04); G.cone(at2(end * .55, -.008), at2(end * .86, -.010), r(.092 + bag * .45), r(.074 + bag * .30), .03); G.cone(at2(end * .86, -.008), at2(end * 1.02, -.004), r(.072 + bag * .3), r(.052), .02); G.ruck(.0060, 2.6, .16, .50, .20, 3.0, 2.1 - g)
            else: G.cone(k, at2(1.), r(.052), r(.036), .03); G.cone(at2(.14, -.020), at2(.42, -.016), r(.050 + .004 * m), r(.038), .035); G.cone(at2(.05, .008), at2(.75, .004), r(.042), r(.032), .03)
            t0, extra, wf = q0['shaft']; G.group('shaft' + q, *s.C(wf), soft=.016, thr=.02, cast=.2, per=.32, layer=s.sheet('shaft', 0, .46, .32, 0, functools.partial(s.band_art, t0 * .44 + .012, .44, q0.get('bands', 4))), mat='shaft'); G.frame_limb(k, k + T2, fr2, 0, .46)
            if t0 > .4: G.cone(at2(t0), at2(1.), .050 * z + extra, .040 + extra, .02)
            else: G.cone(at2(t0 + .02, -.006), at2(.45, -.012), .056 * z + extra, .052 * z + extra, .02); G.cone(at2(.42, -.012), at2(1.), .052 * z + extra, .036 + extra, .03)
            if q0.get('cuff'): G.group('top' + q, *s.C(q0['cuff']), soft=.01, thr=.02, cast=.12); G.drum(at2(t0 + .03, -.006), T2, fr2, .020, .064 * z + extra, .066 * z + extra, .010, -.10)
            s.foot(G, q, a, R[q + 'foot'])
    def thigh_art(s, bend, c, k, shape, stroke):
        if s.D['leg'].get('baggy'):
            w = .0050; stroke([(.02, 62), (.10, 40), (.19, 30)], w, taper=(.15, .7)); stroke([(.03, 95), (.13, 78), (.26, 72)], w, taper=(.15, .7)); stroke([(.03, -120), (.12, -95), (.20, -88)], w, taper=(.15, .7))
            stroke([(.44, -28), (.37, -48), (.28, -56)], w, taper=(.2, .7)); stroke([(.43, 40), (.34, 58), (.24, 60)], w, taper=(.2, .7))
            if bend > .15: stroke([(.45, 150), (.40, 110), (.385, 62)], w * 1.1, taper=(.1, .7)); stroke([(.45, -150), (.41, -112), (.395, -70)], w * 1.1, taper=(.1, .7)); stroke([(.41, 170), (.36, 130), (.33, 100)], w, taper=(.1, .7)); stroke([(.45, 95), (.37, 72), (.27, 80)], w, taper=(.15, .7)); stroke([(.45, -100), (.38, -84), (.30, -92)], w, taper=(.15, .7))
            stroke([(.06, 10), (.15, 22), (.22, 12)], w, taper=(.4, .6))
        else:
            w = .0042; stroke([(.02, 70), (.07, 35), (.10, 5)], w, taper=(.15, .7)); stroke([(.05, 85), (.13, 60), (.22, 52)], w, taper=(.2, .7))
            if bend > .15: stroke([(.45, 140), (.415, 100), (.40, 60)], w, taper=(.1, .7)); stroke([(.45, -140), (.415, -100), (.40, -60)], w, taper=(.1, .7)); stroke([(.43, -35), (.405, 0), (.43, 35)], w, taper=(.5, .5))
    def shin_art(s, bend, c, k, shape, stroke):
        if s.D['leg'].get('baggy'):
            w = .0050; e = s.D['leg'].get('gather', .62) * .44
            for a, l, d in ((-150, .10, 14), (-100, .13, -10), (-52, .09, 12), (-8, .12, -8), (38, .08, 10), (84, .13, -14), (130, .10, 8)): stroke([(e + .005, a), (e - l * .5, a + d * .4), (e - l, a + d)], w, taper=(.1, .75))
            if bend > .15: stroke([(.01, 150), (.05, 105), (.07, 60)], w * 1.1, taper=(.1, .7)); stroke([(.01, -150), (.05, -108), (.075, -66)], w * 1.1, taper=(.1, .7))
    def foot(s, G, q, a, Rf):
        F, U, L = Rf; k = s.D.get('foot', 1.); b = a - U * .075; P = lambda f, u, l=0: b + F * f * k + U * u * k + L * l * k; r = lambda x: x * k
        G.group('boot' + q, *s.C('boot'), parent='shaft' + q, at=a, k=.035, reach=(.05, .10), soft=.012, thr=.02, cast=.2, mat='boot' if s.C('boot') != s.C(s.D['leg']['shaft'][2]) else 'shaft'); G.cone(a + U * .02, P(-.004, .046), r(.040), r(.042), .02); G.cone(P(-.022, .040), P(.0, .036), r(.036), r(.040), .02); G.cone(P(.02, .058), P(.110, .034), r(.040), r(.036), .03); G.cone(P(.105, .034, .006), P(.165, .030), r(.040), r(.030), .03, U, .86)
        G.group('sole' + q, *s.C('sole'), soft=.008, thr=.02, cast=0.); G.cone(P(-.020, .008), P(.10, .008), r(.044), r(.049), .02, U, .32); G.cone(P(.10, .008), P(.168, .010), r(.049), r(.034), .02, U, .32)
    # ------------------------------------------------------------ head and hair
    def head(s, G, J, R):
        D = s.D; M = R['head']; F, U, L = M; r = s.r = .106 * D.get('headsize', 1); c0 = J['head']; E = s.look if 'top' in s.look else acting.face(acting.vector({**({} if 'mood' in s.look else D.get('face', {})), **s.look})); P = lambda f, u, l=0: c0 + (F * f + U * u + L * l) * r; jaw = E['jaw']; key = json.dumps(E, sort_keys=True); j = D.get('jaw', 1.)
        lay = s.art.paint('face', key, lambda c, k: Face(c, k, D, E).draw()); G.group('head', *s.C('skin'), soft=.034, thr=-.14, cast=0., per=2 * r, layer=lay, crease=.0, mat='skin'); G.frame_head(c0, M, r, Face.UP)
        G.cone(P(-.10, .10, -.06), P(-.10, .10, .06), .92 * r, .92 * r, .10 * r)                                                                             # skull
        G.cone(P(.26, -.02, -.10), P(.26, -.02, .10), .64 * r, .64 * r, .25 * r)                                                                             # brow
        G.cone(P(.30, -.45, -.12), P(.30, -.45, .12), .55 * r, .55 * r, .25 * r)                                                                             # cheeks
        G.cone(P(.36, -.66), P(.64, -1.17 - jaw), .46 * r, .155 * r * j, .20 * r)                                                                             # muzzle to chin
        for g in (1, -1): G.cone(P(-.02, -.62 - jaw * .5, .52 * g), P(.60, -1.18 - jaw, .07 * g), .155 * r * j, .12 * r, .22 * r)                                  # jaw line
        G.cone(P(.80, -.34), P(.97, -.70), .035 * r, .055 * r, .13 * r); G.cone(P(.78, -.95), P(.80, -1.02), .10 * r, .09 * r, .10 * r)                        # nose, lips
        for g in (1, -1): G.group('ear' + 'RL'[g > 0], *s.C('skin'), parent='head', at=P(-.02, -.35, .8 * g), k=.02, reach=(.02, .05), soft=.008, thr=.05, cast=0., mat='skin', per=.10, layer=s.sheet('ear', 0, .05, .10, 0, s.ear_art)); G.frame_limb(P(-.06, -.05, .90 * g), P(-.02, -.52, .84 * g), UNIT(L * g * .9 + F * .45)); G.D[13, len(G.G) - 1, 3] = 1.; G.cone(P(-.06, -.14, .90 * g), P(.0, -.48, .84 * g), .155 * r, .085 * r, .02, UNIT(L * g * .9 + F * .5), .45)
        G.hd = tuple(tuple(map(float, v)) for v in (P(-.12, .1), F, U)); s.hair(G, J, M, P, r)
    def ear_art(s, c, k, shape, stroke): stroke([(.010, 62), (.006, 5), (.014, -48), (.026, -52)], .0022, taper=(.3, .4)); stroke([(.020, 40), (.026, -8), (.036, 6)], .0022, taper=(.3, .4)); shape([(.012, 30), (.012, -30), (.030, -20), (.030, 14)], 'skin') if k else None
    def strands(s, c, k, shape, stroke):
        if 'sweep' in s.D: [stroke([tuple(p) for p in q[:-1]], q[-1], taper=(.75, .15)) for q in s.D['sweep']]; return      # hair pulled back into a tie: strokes drawn on the skull
        for a, h0, h1, d in ((-150, .108, .035, 10), (-118, .100, .050, -8), (-84, .106, .030, 8), (-52, .112, .062, -10), (-22, .114, .066, 7), (14, .112, .058, -8), (44, .114, .064, 9), (78, .104, .036, -8), (112, .108, .046, 8), (146, .100, .030, -9), (176, .106, .040, 6)): stroke([(h0, a + d), ((h0 + h1) / 2, a + d * .2), (h1, a)], .0030, taper=(.5, .6))
    def hair(s, G, J, M, P, r):
        """A skull cap and a few big locks. Locks melt together at the root and only separate toward the tips."""
        D = s.D; hc = s.col['hair']; w0, sway = s.S.get('wind', V(0, 0, 0)), s.S.get('sway', V(0, 0, 0)); clk = s.S.get('clock', 0); gl = hc[2] if len(hc) > 2 else None
        front_ = lambda q: 1 if len(q) > 4 and q[4] == 2 else 2 if q[1][0] > .2 or abs(q[0][2]) > .7 and q[1][1] < -.4 else 0         # 0 spikes thrown back, 1 locks lying over the skull, 2 fringe
        G.group('cap', *hc[:2], soft=.022, thr=.05, cast=0., gloss=gl, mat='hair', per=6 * r, layer=s.sheet('cap', -.10, .14, .62, 0, s.strands)); G.frame_limb(P(-.16, .1), P(-.16, .1) + M[1], M[0], -.10, .14); q = D.get('cap', 1.); G.cone(P(-.16, .20, -.05), P(-.16, .20, .05), 1.0 * r * q, 1.0 * r * q, .1 * r); G.cone(P(-.40, .05), P(-.52, -.45), .72 * r * q, .46 * r * q, .3 * r)
        for i, (rt, tp, wd, *o) in enumerate(sorted(D['hair'], key=front_)):
            tier = front_([rt, tp, wd, *o]); fringe = tier > 0; a, b = P(*(np.array(rt) * (1 if fringe else .80))), P(*tp); ln = np.linalg.norm(b - a); lag = (sway * (.7 + .3 * math.sin(i * 1.7)) + w0 * (.6 + .4 * math.sin(i * 2.3 + clk))) * ln * D.get('hairlag', .1); n = np.linalg.norm(lag); lag = lag * min(1, .7 * ln / (n + 1e-9)); b = a + UNIT(b + lag - a) * ln; bow = o[0] if o else (0, .2, 0); m = (a + b) / 2 + (M[0] * bow[0] + M[1] * bow[1] + M[2] * bow[2]) * ln - lag * .3; out = (a + b) / 2 - J['head']
            if tier == 1:                                                               # laid on the skull: root sunk in, belly and tip riding just above it
                def lay(p, lift): p = np.array(p, float); t = min(1, max(0, (.2 - p[1]) / .65)); c0 = np.array([-.16 - .36 * t, .2 - .65 * t, 0]); R = (1 - .46 * t) * q; d = p - c0; return P(*(c0 + d / (np.linalg.norm(d) + 1e-9) * (R + lift)))
                mid = (np.array(rt) + tp) / 2; a, b, h = lay(rt, -.10), lay(tp, wd * .70) + lag * .35, lay(mid, wd * .22); m = 2 * h - (a + b) / 2; out = h - P(-.16, .2)
            ax = UNIT(out); d = UNIT(b - a); ax = UNIT(ax - d * (ax @ d))
            if i == 0 or tier != was: G.group(('back', 'over', 'fringe')[tier], *hc[:2], parent='cap', at=P(.45, 1.0) if tier == 2 else P(-.35, .9) if tier else P(-.45, .30), k=(.042, .020, .040)[tier], reach=(.05, .10) if fringe else (.10, .17), soft=.014, thr=.02, cast=(0., .05, 0.)[tier], gloss=gl, mat='hair', crease=.35 if tier == 2 else 0.)
            was = tier
            G.tuft(a, m, b, wd * r, 0.004 if fringe else .0025, ax, o[2] if len(o) > 2 else .62, tip=(1.35, 1.5, 1.5)[tier], root=(.74, .78, .8)[tier]); G.lock()
    # ------------------------------------------------------------ loose cloth
    def across(s, C, T, ph):
        """Which way a ribbon's width points. It leans and ripples but always shows its face to the camera, as an animator would cheat it, so it never pinches to a thread."""
        UNIT = lambda v: v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9); q = np.cross(T, UNIT(s.cam.pos - C)); w = np.hanning(17)[1:-1]; q = np.stack([np.convolve(np.pad(q[:, i], 7, 'edge'), w / w.sum(), 'valid') for i in range(3)], 1); q = UNIT(q - T * (q * T).sum(1)[:, None]); a = (.75 * np.sin(ph))[:, None]; return q * np.cos(a) + np.cross(T, q) * np.sin(a)
    def loose(s, G):
        cam = s.cam
        for n, X in s.cloth.items():
            q = next(c for c in s.D['cloth'] if c['name'] == n); X = np.asarray(X, float); k, m = X.shape[:2]; f = s.col[q['fill']]; ln = s.col[q['lining']] if 'lining' in q else f
            if q.get('tuft'):
                # a bound tail of hair: a few thick locks laid side by side, each ending in its own point
                n_ = 13; Q = np.linspace(0, len(X[0]) - 1, n_); C = np.stack([np.interp(Q, np.arange(len(X[0])), X[0][:, i]) for i in range(3)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.linspace(0, 1, n_); w = np.interp(u, np.linspace(0, 1, len(q['width'])), q['width']); H = s.S['R']['head']; sd = np.cross(T, H[1]) + H[2] * .02; sd /= np.linalg.norm(sd, axis=1)[:, None]; nn = np.cross(T, sd)
                G.group(n, *f[:2], soft=.012, thr=.02, cast=.12, gloss=f[2] if len(f) > 2 else None, mat='hair', crease=0.)
                for x, y, k_, end, curl in q.get('locks', ((0, 0, 1, 1, 0), (.62, .25, .72, .86, .5), (-.62, .2, .74, .93, -.5), (.1, -.62, .66, .74, .9), (-.25, .62, .6, .66, -.9))):
                    m_ = max(5, int(round(n_ * end))); v = np.linspace(0, 1, m_); pt = lambda A: np.stack([np.interp(v * end, u, A[:, i]) for i in range(3)], 1); ww = np.interp(v * end, u, w); fan = ww * (1 + .9 * v ** 3); O = pt(C) + pt(sd) * (fan * x + .030 * curl * v ** 4)[:, None] + pt(nn) * (fan * y)[:, None]; r = ww * k_ * np.clip((1 - v) / .42, 0, 1) ** .75 * .80 + .0012
                    for i in range(m_ - 1): G.cone(O[i], O[i + 1], r[i], r[i + 1], .0035); G.lock(new=i == 0, t=(.20 + .42 * v[i] ** 2, .20 + .42 * v[i + 1] ** 2))
                if 'tie' in q: G.group(n + 'tie', *s.C(q['tie']), soft=.01, thr=.05, cast=.05); G.drum(C[1], T[1], sd[1], .015, w[1] * 1.16 + .004, w[1] * 1.16 + .004, .006)
                continue
            if k == 1:
                C = smooth(X[0], 5); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; u = np.linspace(0, 1, len(C)); w = np.interp(u, np.linspace(0, 1, len(q['width'])), q['width'])[:, None]; ph = u * q.get('twist', 2.2) + s.S.get('clock', 0) * .5; side = s.across(C, T, u * 5 * q.get('twist', 1) - s.S.get('clock', 0) * .5); nn = np.cross(T, side); v = np.linspace(-1, 1, 11); Y = np.stack([C + side * w * a + nn * w * (.17 * math.cos(a * 4.2) * (.4 + u[:, None])) for a in v], 0)
            else: Y = np.stack([smooth(X[:, j], 5) for j in range(m)], 1); Y = np.stack([smooth(Y[i], 4) for i in range(len(Y))], 0)
            L_ = q['length']; bd = q.get('band'); G.sheet(Y if k == 1 else Y[::-1], f[0], f[1], ln[0], ln[1], thr=q.get('thr', .05), folds=q.get('creases', ()), real=(float(np.linalg.norm(np.diff(Y[:, Y.shape[1] * 2 // 3], axis=0), axis=1).sum()), L_), band=(s.col[bd[0]][0], bd[1], bd[2]) if bd else None)
    # ------------------------------------------------------------ paint
    def draw(s, c, sun, tint=None, only=None):
        """sun: direction toward the light in the world. tint: flat colours for impact drawings, (fill, line, rim)."""
        m = s.cam.F / max(.2, float(s.cam.proj(s.S['J']['mid'])[1])); W = max(1.0, min(5.2, m * .0052)); sun = UNIT(np.asarray(sun, float)); way = UNIT(s.cam.pos - s.S['J']['mid']); key = UNIT(sun + way * s.D.get('fill', .62) + V(0, .12, 0)); im = s.sculpt().render(s.cam, key, s.D['line'], s.D.get('rim'), W, max(1.2, m * .006), s.art, tint)
        if im: c.drawImage(im[0], im[1], im[2])
