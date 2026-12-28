"""Fighters in painted light: the same bodies as engine/figure.py, with carved anatomy, real faces, bare feet, wraps, ropes, shorts and tailored cloth.

Everyone in the shot is sculpted into ONE scene, so a fist sinks behind a forearm, bodies shade each other, and a shadow falls where it should.
A design is art/NAME.fighter.json with "painted": 1 and
  stuff   {colour: [shine, tightness, warmth under the skin, cloth sheen]}       what each colour is made of
  relief  {form: [map, depth]}                                                    carving from engine/anatomy.py; forms are torso up fore thigh shin seat short belt0 band shaft cap
  arm     fill, cloth, wrap [from, to, thickness, colour], cuff, rope [where, colour, colour]
  leg     kind "shorts" (fill, trim, stripe, len, flare) or "trousers" (fill, bag)       foot "bare" or a shoe colour
  facial  brow, eye, nose, jaw, cheek, lip, beard, age: the bones and paint of the face"""
import json, math, functools
import numpy as np, skia
from .body import V
from .draw import paint
from .figure import Figure, UNIT, smooth, path
from .sculpt import Sculpt, Decals, TEX, rgb
from . import acting, anatomy
def blur(c, col, a, sig):
    q = paint(col, a); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sig)) if sig > .3 else None; return q
class PaintFace:
    """A face painted on the form in head units: x to their left, y up, 1 = skull radius. Bone and flesh come from the relief under it."""
    S = TEX / 2; UP = -.42
    def __init__(s, c, D, E): s.c, s.D, s.E, s.F = c, D, E, D['facial']
    def at(s, P): P = np.asarray(P, float); return np.stack([(P[:, 0] * .5 + .5) * TEX, (.5 - (P[:, 1] - s.UP) * .5) * TEX], 1)
    def shape(s, P, col, a=1., soft=0., sm=True): s.c.drawPath(path([s.at(smooth(P, 8, True) if sm else P)]), blur(s.c, col, a, soft * s.S))
    def stroke(s, P, w, col, a=1., soft=0., taper=(.3, .4)):
        P = s.at(smooth(P, 10)); T = np.gradient(P, axis=0); N = np.stack([T[:, 1], -T[:, 0]], 1); N /= np.hypot(*N.T)[:, None] + 1e-9; u = np.linspace(0, 1, len(P)); k = np.clip(u / max(.01, taper[0]), .06, 1) ** .7 * np.clip((1 - u) / max(.01, taper[1]), .06, 1) ** .7; h = (w * s.S * .5 * k)[:, None]; s.c.drawPath(path([np.vstack([P + N * h, (P - N * h)[::-1]])]), blur(s.c, col, a, soft * s.S))
    def draw(s):
        F, D, E = s.F, s.D, s.E; dark = F['dark']; warm = F['warm']; sn = E['snarl']
        # colour zones: warmer nose, cheeks and lips, cooler jaw
        [s.shape([(g * .30, -.42), (g * .55, -.40), (g * .62, -.60), (g * .38, -.68)], warm, .22, .09) for g in (-1, 1)]; s.shape([(-.12, -.45), (.12, -.45), (.14, -.68), (-.14, -.68)], warm, .20, .06)
        if F.get('beard'): s.beard(F['beard'])
        [s.shape([(g * .16, -.18), (g * .30, -.13), (g * .52, -.20), (g * .50, -.34), (g * .30, -.40), (g * .15, -.32)], dark, .34, .05) for g in (-1, 1)]
        for g in (-1, 1): s.eye(g)
        s.stroke([(-.055, -.68), (.0, -.715), (.055, -.68)], .020, dark, .55, .010); [s.stroke([(g * .055, -.672), (g * .10, -.680), (g * .125, -.655)], .034, dark, .85, .008) for g in (-1, 1)]; [s.stroke([(g * .150, -.56), (g * .178, -.62), (g * .150, -.685)], .020, dark, .55, .010) for g in (-1, 1)]
        [s.stroke([(g * .16, -.62), (g * .235, -.74 + .02 * sn), (g * (.285 + .03 * sn), -.90), (g * .275, -1.0)], .018 + .016 * sn, dark, .32 + .40 * sn + .25 * F.get('age', 0), .010, (.2, .6)) for g in (-1, 1)]
        kn = max(E['knit'], .5 * E['anger']); [s.stroke([(g * .050, -.13), (g * .072, -.05), (g * .055, .05 + .03 * kn)], .020 * kn, dark, .7 * kn, .008) for g in (-1, 1)]; sn > .4 and [s.stroke([(g * .03, -.30 - .06 * i), (g * .10, -.27 - .06 * i)], .014, dark, .6 * sn, .006) for g in (-1, 1) for i in (0, 1)]
        if F.get('age'): [s.stroke([(g * .19, -.385), (g * .30, -.455), (g * .43, -.445)], .016, dark, .5 * F['age'], .010) for g in (-1, 1)]; [s.stroke([(g * .53, -.25 - .05 * i), (g * .66, -.21 - .09 * i)], .010, dark, .5 * F['age'], .006) for g in (-1, 1) for i in (0, 1)]; [s.stroke([(-.38, y), (0, y - .02), (.38, y)], .012, dark, .30 * F['age'], .010) for y in (.12, .22)]; [s.stroke([(g * .42, -.56), (g * .48, -.74), (g * .42, -.92)], .022, dark, .40 * F['age'], .02) for g in (-1, 1)]
        s.mouth()
    def eye(s, g):
        F, E = s.F, s.E; dark = F['dark']; an, wo, sq = E['anger'], E['worry'], E['squint']; op = max(0, min(1.35, E['open'] * (1 - max(0, E['wink'] * g)))); x0, y0 = .325, -.268; w, h = F.get('eye', (.150, .062)); tilt = F.get('slant', .10) + .05 * an - .10 * wo
        f = lambda P: np.stack([g * (x0 + np.asarray(P, float)[:, 0] * w), y0 + np.asarray(P, float)[:, 1] * h + np.asarray(P, float)[:, 0] * w * tilt], 1); up = max(.06, op) * (1 - .22 * an)
        T = smooth([(-1., -.32), (-.62, .55 * up - .02), (-.05, .98 * up), (.55, .72 * up), (1.02, .02)], 8); B = smooth([(1.02, .02), (.52, -.60 + .30 * sq), (-.10, -.82 + .42 * sq), (-.68, -.62 + .2 * sq), (-1., -.32)], 8); O = f(np.vstack([T, B]))
        if op > .16:
            p = path([s.at(O)]); s.c.drawPath(p, paint(F.get('white', '#cfc6c0'))); s.c.save(); s.c.clipPath(p, True); cx, cy = g * (x0 - .02 * w) + E['gx'] * .06, y0 + .10 * h + E['gy'] * .03; r = F.get('iris', .064) * (.8 + .2 * E['iris']); t = np.linspace(0, 2 * math.pi, 40); el = lambda q, dx=0, dy=0: np.stack([cx + dx + q * r * np.cos(t), cy + dy + q * r * np.sin(t)], 1)
            s.shape(el(1.), '#140c0a', 1, .004, False); s.shape(el(.82), s.D['iris'], 1, .006, False); s.shape(el(.42), '#050304', 1, 0, False); s.shape(el(.17, -.024, .024), '#fff8f0', .95, 0, False); s.stroke(f(T + [0, -.22]), .050, '#1a0e10', .55, .012, (.02, .02)); s.c.restore()
        lid = f(T); s.stroke(np.vstack([lid[::3], f([(1.22, .12)])]), .034 + .010 * F.get('lash', 0), '#0c0607', 1, .003, (.35, .3)); s.stroke(f(B[::4]), .012, dark, .75, .005); s.stroke(f([(-.75, .95 * up + .30), (-.05, 1.25 * up + .55), (.80, .95 * up + .45)]), .015, dark, .8, .006)
        s.shape(f([(-.95, -.28), (-.80, -.10), (-.78, -.40)]), F['warm'], .8, .004)
        # brow: a mass of hair, pressed down in anger
        bw = F.get('brow', (.070, .075)); y = -.075 - .055 * an + .05 * E['up']; q = np.array([(.105, y - .040 * an + .07 * wo), (.20, y + .018 - .012 * an + .03 * wo), (.36, y + .062), (.52, y + .035), (.60, y - .012)]); lo = q * [g, 1]; th = np.array([bw[0] * .8, bw[0], bw[1] * .85, bw[1] * .5, .008]); hi = lo + np.stack([0 * th, th], 1); s.shape(np.vstack([smooth(lo, 6), smooth(hi, 6)[::-1]]), s.D['browc'], .92, .008, False); r = np.random.RandomState(3)
        for i in range(26): u = r.uniform(.02, .95); a = np.array([np.interp(u, np.linspace(0, 1, 5), v) for v in (lo[:, 0], lo[:, 1])]); k = np.interp(u, np.linspace(0, 1, 5), th); s.stroke([a + [0, k * .1], a + [g * .030, k * .75], a + [g * .055, k * (1.1 - u * .4)]], .009, s.D['browc'], .8, .002)
    def beard(s, q):
        r = np.random.RandomState(8); col = q['color']; a = q.get('a', 1)
        for P, k in ((q.get('lip', []), .85), (q.get('chin', []), .95), (q.get('jaw', []), .45)):
            if P: s.shape(P, col, a * k, .022)
        for i in range(260):
            x = r.uniform(-.62, .62); y = r.uniform(-1.32, -.70)
            if abs(x) < .30 and y > -.78 or (abs(x) < .22 and y > -1.0) or y > -.72 - .1 * abs(x): continue
            s.stroke([(x, y), (x * 1.02 + r.uniform(-.01, .01), y - .035)], .007, col, a * .35, .002)
    def mouth(s):
        E, F = s.E, s.F; y = -.905; k = .92; T, B = np.array(E['top']) * k + [0, y], np.array(E['bot']) * k + [0, y]; gap = float((T - B)[:, 1].max()); lip, dark = F['lip'], F['dark']; fu = F.get('full', .5); t, b = smooth(T, 8), smooth(B, 8)
        up = np.array([(0, .012), (0, .045 + .018 * fu), (0, .040 + .018 * fu), (0, .045 + .018 * fu), (0, .012)]); lo = np.array([(0, -.010), (0, -.050 - .030 * fu), (0, -.062 - .034 * fu), (0, -.050 - .030 * fu), (0, -.010)]); s.shape(np.vstack([smooth(T + up, 8), t[::-1]]), lip, .80, .010, False); s.shape(np.vstack([b, smooth(B + lo, 8)[::-1]]), F.get('lip2', lip), .80, .010, False)
        if gap < .04: s.stroke((T + B) / 2 + [0, .0], .026, '#12070a', .95, .005, (.18, .18)); s.stroke([(-.13, -1.04), (0, -1.055), (.13, -1.04)], .030, dark, .35, .02); return
        p = path([s.at(np.vstack([t, b[::-1]]))]); s.c.drawPath(p, paint('#1c0709')); s.c.save(); s.c.clipPath(p, True); mid = (t + b) / 2; W = np.ptp(T[:, 0]); cx = T[:, 0].mean()
        def row(edge, inner, n, sg):
            s.shape(np.vstack([edge, inner[::-1]]), '#d9d0c4', 1, .003, False)
            for i in range(-n, n + 1): x = cx + W * .92 * i / (2 * n + 1) * (1 - .04 * abs(i)); s.stroke([(x, np.interp(x, edge[:, 0], edge[:, 1]) + .02 * sg), (x, np.interp(x, inner[:, 0], inner[:, 1]))], .008, '#5c4440', .7, .002, (.05, .05))
        if E['clench'] > .35: row(t + [0, -.004], mid + [0, .004], 4, 1); row(b + [0, .006], mid - [0, .008], 4, -1)
        else: E['tongue'] > .3 and s.shape([(cx - .12, B[2, 1] - .02), (cx - .06, B[2, 1] + .09), (cx + .06, B[2, 1] + .09), (cx + .12, B[2, 1] - .02)], '#7a2c30', 1, .01); E['teeth'] > .01 and row(t, t - [0, E['teeth'] + .01], 4, 1); E['lower'] > .01 and row(b, b + [0, E['lower']], 4, -1)
        s.shape(np.vstack([t + [0, .01], (t - [0, .035])[::-1]]), '#0a0304', .65, .012, False); s.c.restore(); s.stroke(np.vstack([t[::4]]), .016, dark, .9, .004); s.stroke(b[::4], .012, dark, .6, .005)
class Painted(Figure):
    neckreach = (.12, .20)
    def __init__(s, fn, art): super().__init__(fn); s.art = art; s.key = s.D['name']; s.C = lambda n: s.col[n][:1] * 2; s.B = {**dict(muscle=1., chest=1., arm=1., leg=1.), **s.D.get('build', {})}; s.mat = {v[0]: s.D['stuff'].get(k, [.05, 10, 0, .1]) for k, v in s.col.items()}; s.lay = {k: (art.relief(f'{s.key}.{v[0]}{v[2:]}', functools.partial(anatomy.get, v[0], *v[2:])), v[1]) for k, v in s.D.get('relief', {}).items()}
    def sheet(s, name, *a): return super().sheet(f'{s.key}.{name}', *a)
    def dress(s, name, lit):
        """Called as each form is started: what it is made of, and its carving."""
        s.G.stuff(*s.mat.get('#%02x%02x%02x' % tuple(round(v * 255) for v in rgb(lit)), [.05, 10, 0, .1])); s.G.D[7, len(s.G.G) - 1, 0] = s.G.mats.setdefault((s.key, tuple(rgb(lit))), len(s.G.mats) + 1); k = name if name in s.lay else name.rstrip('RL'); k in s.lay and s.G.carve(*s.lay[k])
    def into(s, G):
        s.G = G; G.tag = s.key + '.'; G.hook = s.dress; S = s.S; J, R = S['J'], S['R']; s.g0 = len(G.G); s.torso(G, J, R); s.legs(G, J, R); s.arms(G, J, R); s.head(G, J, R); G.hook = None; s.g1 = len(G.G); return G
    # ------------------------------------------------------------ torso
    def torso_art(s, c, k, shape, stroke):
        super().torso_art(c, k, shape, stroke); D = s.D
        for q in D.get('tone', []):                                                       # soft colour on the form
            P = np.array(q['at'], float); lo, hi = -.14, .56; X = np.stack([(P[:, 1] / 360 + .5) * TEX, (P[:, 0] - lo) / (hi - lo) * TEX], 1); c.drawPath(path([smooth(X, 8, True)]), blur(c, q['color'], q.get('a', .5), q.get('soft', 14)))
        for y in D.get('frogs', []):                                                      # knotted cloth buttons
            stroke([(y, -13), (y + .001, -5), (y, 2), (y + .001, 9), (y, 14)], .0065, D['frogc'], (.2, .2)); shape([(y + .006, -1.5), (y + .006, 1.5), (y - .006, 1.5), (y - .006, -1.5)], 'frog', None, sm=True)
    def torso(s, G, J, R):
        super().torso(G, J, R); D, B = s.D, s.B; Pv, Ch = R['pelvis'], R['chest']; hip, top = J['hip'], J['top']
        if 'chain' in D:
            G.group('chain', *s.C(D['chain']), soft=.01, cast=0, crease=0.); n = 16; F, U, L = Ch; P = [top + U * (.030 - .050 * max(0, math.cos(a))) + F * (math.cos(a) * .082 - .010) + L * math.sin(a) * .082 for a in np.linspace(0, 2 * math.pi, n + 1)]; [G.cone(P[i], P[i + 1], .0018, .0018, .001) for i in range(n)]
        if 'skirt' in D:                                                                  # the jacket hangs free below the belt line, split at the sides
            q = D['skirt']; f = q['fill']; sw = s.S.get('sway', V(0, 0, 0)) * .10; n = np.linalg.norm(sw); sw = sw * min(1, .05 / (n + 1e-9))
            for g in (1, -1):
                G.group('skirt' + ('F' if g > 0 else 'B'), *s.C(f), parent='torso', at=hip + Pv[1] * .06, k=.05, reach=(.09, .16), soft=.02, per=.8, layer=-1); ax = UNIT(Pv[1] - Pv[0] * g * .10); lean = 0.
                for q_ in 'RL': k = J[q_ + 'kn'] - J[q_ + 'hp']; lean = max(lean, float(UNIT(k) @ Pv[0]) * g)
                ax = UNIT(ax - Pv[0] * g * max(0, lean) * .62 - sw * 1.2); c = hip - ax * q['len'] * .40 + Pv[1] * .045 + Pv[0] * g * (.028 + .02 * max(0, lean)); G.frame_limb(hip + Pv[1] * .10, hip - Pv[1] * .24, Pv[0], 0, .34); G.drum(c, ax, UNIT(Pv[2] - ax * (Pv[2] @ ax)), q['len'] * .55, .160, .112, .020, -.14)
    # ------------------------------------------------------------ arms
    def arms(s, G, J, R):
        super().arms(G, J, R); D = s.D
        if 'rope' in D['arm']:
            t, a, b, r = D['arm']['rope']; Ch = R['chest']; sway = s.S.get('sway', V(0, 0, 0))
            for q, g in (('R', -1), ('L', 1)):
                A, E = J[q + 'sh'], J[q + 'el']; T = UNIT(E - A); fr = UNIT(np.cross(T, V(.31, .2, .9))); sd = np.cross(T, fr); c = A + (E - A) * t; n = 18; th = np.linspace(0, 2 * math.pi, n + 1); base = lambda x: c + (fr * math.cos(x) + sd * math.sin(x)) * (r + .0035) + T * .008 * math.sin(x + 1); out = UNIT(Ch[2] * g + V(0, .2, 0) - Ch[0] * .35)
                for j, f in enumerate((a, b)):
                    G.group(f'rope{j}{q}', *s.C(f), soft=.006, crease=1., per=.2); W = [base(x) + ((fr * math.cos(x) + sd * math.sin(x)) * math.cos(x * 5 + j * math.pi) + T * math.sin(x * 5 + j * math.pi)) * .0060 for x in th]
                    for i in range(n): G.cone(W[i], W[i + 1], .0072, .0072, .003)
                    o = c + out * (r + .006); d = UNIT(V(0, -1, 0) + out * (.75 if j else .35) + Ch[1] * 0 - sway * 1.6 + s.S.get('wind', 0) * .2); d2 = UNIT(d + V(0, -.5, 0) - sway); m = o + d * .040 + out * .010; e = m + d2 * .055; e = o + UNIT(V(0, -1, 0) + out * .55 - sway * 1.6) * .105; m = (o + e) / 2 + out * .012; H_ = [(1 - u) ** 2 * o + 2 * u * (1 - u) * m + u * u * e + (out * math.cos(u * 15 + j * math.pi) + np.cross(UNIT(e - o), out) * math.sin(u * 15 + j * math.pi)) * .0042 * (1 + u * .5) for u in np.linspace(0, 1, 10)]; [G.cone(H_[i], H_[i + 1], .0056, .0056, .002) for i in range(9)]; [G.cone(H_[-1], H_[-1] + UNIT(UNIT(e - m) + V(.3 * math.cos(z + j), 0, .3 * math.sin(z + j))) * .024, .0036, .0016, .002) for z in (0, 2.1, 4.2)]
    def upper_art(s, *a): pass
    def fore_art(s, *a): pass
    def band_art(s, *a): pass
    def wrap_art(s, *a): pass
    def ear_art(s, c, k, shape, stroke): stroke([(.010, 62), (.006, 5), (.014, -48), (.026, -52)], .0030, s.D['facial']['dark'], (.3, .4)); stroke([(.020, 40), (.026, -8), (.036, 6)], .0030, s.D['facial']['dark'], (.3, .4))
    def hand(s, G, q, g, e, w, pole, R):
        """As figure.hand, but the wrap, the fingers and the nails are their own forms."""
        D = s.D; F = UNIT(w - e); gr, spr, pt, wb = s.S['grip'][0 if q == 'R' else 1]; Ch = R['chest']; up = Ch[1] - F * (F @ Ch[1]); up = UNIT(up) if np.linalg.norm(up) > .25 else UNIT(Ch[0] * -(F @ Ch[1]) - F * (F @ (Ch[0] * -(F @ Ch[1])))); X0 = UNIT(np.cross(F, up)); inn = X0 if X0 @ (Ch[2] * -g) > 0 else -X0; k = D.get('hand', 1.0) * 1.12; back = UNIT(up * .86 - inn * .5)
        rl = s.S.get('palm', (0, 0))[0 if q == 'R' else 1]                                   # turn of the palm about the forearm
        if rl: a = math.radians(rl) * g; back = back * math.cos(a) + np.cross(F, back) * math.sin(a)
        X = UNIT(-inn - back * (back @ -inn)) if not rl else UNIT(np.cross(back, F) * (1 if np.cross(back, F) @ np.cross(back, np.cross(F, back)) >= -2 else 1))
        if rl: X0 = UNIT(np.cross(F, UNIT(up * .86 - inn * .5))); sg = 1 if X0 @ UNIT(-inn - UNIT(up * .86 - inn * .5) * (UNIT(up * .86 - inn * .5) @ -inn)) > 0 else -1; X = UNIT(np.cross(F, back)) * sg
        wb = math.radians(wb); F, back = F * math.cos(wb) + back * math.sin(wb), back * math.cos(wb) - F * math.sin(wb); wrapd = 'wrap' in D['arm']; fl = D.get('handfill', 'skin'); th = .0022 if wrapd else 0
        G.group('hand' + q, *s.C(fl), parent='band' + q if wrapd else 'fore' + q, at=w, k=.02, reach=(.03, .07), soft=.009, per=.3); C = lambda f, x=0, b=0: w + (F * f + X * x + back * b) * k; s.palm = (C(.05), F, back)
        G.cone(C(.004), C(.030, 0, .002), .022 * k + th, .028 * k + th, .02, back, .74); G.cone(C(.058, -.020, .002), C(.056, .021, 0), .0215 * k + th, .0190 * k + th, .014); G.cone(C(.03, -.012, -.004), C(.03, .014, -.004), .024 * k + th, .021 * k + th, .02); G.cone(C(.020, -.018, -.010), C(.042, -.020, -.010), .015 * k + th, .013 * k + th, .012)
        fn = []; tips = []
        for i_, (off, ln, rr, fan) in enumerate(((-.0290, .96, 1.02, -.30), (-.0095, 1.06, 1.04, -.09), (.0105, 1.0, 1.00, .11), (.0285, .82, .90, .34))):
            gf = min(1, max(0, gr + gr * (1 - gr) * (-.55, -.10, .25, .55)[i_])) * (1 - pt * (i_ == 0)); lat = (fan * (.10 + spr) - fan * .10 * gf) * (1 - .8 * gf); Fd = UNIT(F * math.cos(lat) + X * math.sin(lat)); op = 1 - .12 * (1 - gf); p = C(.066, off, .004 + .003 * (1 - abs(i_ - 1.3) * .6) * (1 - gf)); a = -.10 * gf - .16 * spr * (1 - gf); hook = spr * gf * (1 - gf) * 1.6
            for i, (Ln, r1, r2) in enumerate(((.040, .0120, .0110), (.028, .0110, .0100), (.022, .0100, .0076))): a += (gf * 1.52 + (1 - gf) * .10) * (1 if i else .86) + hook * (.7 if i == 1 else .2 if i else -.6); n = p + (Fd * math.cos(a) - back * math.sin(a)) * Ln * ln * k * (1 + .14 * (1 - gf)); (G.cone(p, n, r1 * k * rr * op + (th if i == 0 else 0), r2 * k * rr * op + (th if i == 0 else 0), .0030) if i == 0 and wrapd and gf > .6 else fn.append((p, n, r1 * k * rr * op, r2 * k * rr * op, .0026))); p = n
        p = C(.018, -.026, -.010); P = [p]
        for v, Ln in zip((F * .75 - X * (.55 + .55 * spr) - back * .35, F * (.85 - .55 * gr) + X * .55 * gr - back * .75 * gr - X * (.25 + .55 * spr) * (1 - gr), F * (.8 - .75 * gr) + X * 1.2 * gr - back * .15 * gr), (.034, .032, .027)): p = p + UNIT(v) * Ln * k; P.append(p)
        G.group('fing' + q, *s.C('skin'), parent='hand' + q, at=C(.05), k=.0 if wrapd else .010, reach=(.05, .09), soft=.006, per=.3); [G.cone(*f) for f in fn]; [G.cone(P[i], P[i + 1], r1 * k, r2 * k, .010 if i == 0 else .004) for i, (r1, r2) in enumerate(((.0175, .0135), (.0132, .0118), (.0118, .0084)))]
    # ------------------------------------------------------------ legs
    def legs(s, G, J, R):
        D, B = s.D, s.B; q0 = D['leg']; f = q0['fill']; Pv = R['pelvis']; hip = J['hip']; z, m, wd = B['leg'], B['muscle'], B.get('waist', 1); shorts = q0['kind'] == 'shorts'; bag = q0.get('bag', 0)
        G.group('seat', *s.C(f), soft=.026, per=.8); G.frame_torso(hip, J['top'], Pv, R['chest'], .46, (.15, .11), -.20, .14) if False else G.frame_limb(hip + Pv[1] * .10, hip - Pv[1] * .20, Pv[0], -.02, .30)
        G.cone(hip + Pv[1] * .065, hip + Pv[1] * .0, .108 * wd, .116 * wd, .04, Pv[0], .80); [G.cone(hip + Pv[2] * g * .058 - Pv[1] * .02 - Pv[0] * .034, hip + Pv[2] * g * .068 - Pv[1] * .065 - Pv[0] * .032, .076, .074, .05) for g in (1, -1)]; bag and G.cone(hip - Pv[2] * .04 - Pv[1] * .05, hip + Pv[2] * .04 - Pv[1] * .05, .098, .098, .06)
        for q, g in (('R', -1), ('L', 1)):
            h, k, a = J[q + 'hp'], J[q + 'kn'], J[q + 'an']; pole = s.S['pole'][q + 'leg']; T, T2 = UNIT(k - h), UNIT(a - k); fr = UNIT(pole - T * (pole @ T)); fr2 = UNIT(pole - T2 * (pole @ T2)); at = lambda t, o=0, d=fr: h + (k - h) * t + d * o; at2 = lambda t, o=0, d=fr2: k + (a - k) * t + d * o; r = lambda x: x * z; flex = 1 - max(-1, T @ T2)
            leg = lambda t: (G.cone(at(t), at(.95), r(.070), r(.050), .04), G.cone(at(t, .024), at(.74, .022), r(.062 + .004 * m), r(.049), .035), G.cone(at(t, -.024), at(.80, -.014), r(.058), r(.042), .035), G.cone(at(t, .010, np.cross(T, fr) * -g), at(.66, .006, np.cross(T, fr) * -g), r(.064), r(.050), .035), G.cone(at(.95, .012), at(1.0, .014), r(.044), r(.041), .016))
            calf = lambda e=0: (G.cone(k, at2(1.), r(.047) + e, r(.030) + e, .03), G.cone(at2(.10, -.020), at2(.44, -.022), r(.044 + .005 * m) + e, r(.034) + e, .035), G.cone(at2(.04, .010), at2(.80, .004), r(.038) + e, r(.027) + e, .03), G.cone(at2(.80, -.018), at2(1.0, -.022), r(.014) + e, r(.013) + e, .02))
            if shorts:
                G.group('thigh' + q, *s.C('skin'), parent=None, soft=.026, per=.55); G.frame_limb(h, h + T, fr, 0, .46); leg(.34)
                G.group('short' + q, *s.C(f), parent='seat', at=h, k=.07, reach=(.15, .26), soft=.02, per=.66, layer=s.sheet('short' + q, -.02, .30, .66, 0, functools.partial(s.short_art, g))); G.frame_limb(h, h + T, fr, -.02, .30)
                L = q0['len']; dn = UNIT(T + V(0, -.12, 0) * (1 - abs(T[1])) - s.S.get('sway', V(0, 0, 0)) * .10); x = UNIT(np.cross(dn, fr)); c = h + dn * (L * .5 + .01) + Pv[2] * g * .010; G.drum(c, -dn, x, L * .5, .118 * z, .112 * z, .010, -q0['flare']); G.cone(at(.02), at(.30), r(.096), r(.108), .04)
                G.group('shin' + q, *s.C('skin'), parent='thigh' + q, at=k, k=.040, reach=(.08, .16), soft=.024, per=.45); G.frame_limb(k, k + T2, fr2, 0, .46); calf()
            else:
                G.group('thigh' + q, *s.C(f), parent='seat', at=h, k=.12, reach=(.16, .30), soft=.026, per=.60); G.frame_limb(h, h + T, fr, 0, .46); G.cone(at(.05), at(.52, .004), r(.088), r(.092 + bag * .6), .04); G.cone(at(.48, .002), at(.98, .008), r(.092 + bag * .6), r(.068 + bag), .04); G.cone(at(.60, -.018), at(.92, -.026), r(.076), r(.058 + bag), .04)
                G.group('shin' + q, *s.C(f), parent='thigh' + q, at=k, k=.050, reach=(.09, .18), soft=.024, per=.55); G.frame_limb(k, k + T2, fr2, 0, .46); dn = UNIT(T2 + V(0, -.22, 0) * (1 - abs(T2[1])) - s.S.get('sway', V(0, 0, 0)) * .08); fa = float(np.linalg.norm(a - k)); G.cone(k, k + dn * fa * .55 - fr2 * .012, r(.070 + bag), r(.066 + bag * 1.6), .04); e = q0.get('end', .90)
                if q0.get('gather'): G.cone(k + dn * fa * .5 - fr2 * .012, k + dn * fa * .80 - fr2 * .010, r(.066 + bag * 1.6), r(.062 + bag * 1.3), .03); G.cone(k + dn * fa * .80 - fr2 * .010, a - T2 * .01, r(.060 + bag), .040, .02)
                else: G.drum(k + dn * fa * (e - .14) - fr2 * .006, dn, UNIT(np.cross(dn, fr2)), fa * .16, r(.066 + bag * 1.4), r(.066 + bag * 1.4), .012, .14, .03)
            if 'shaft' in q0:
                t0, extra, wf = q0['shaft']; G.group('shaft' + q, *s.C(wf), soft=.016, per=.30); G.frame_limb(k, k + T2, fr2, 0, .46); G.cone(at2(t0, -.012), at2(.80, -.008), r(.034 + .010 * (1 - t0)) + extra, r(.030) + extra, .02); G.cone(at2(.78, -.008), at2(1.0, -.004), r(.030) + extra, r(.031) + extra, .02)
            s.foot(G, q, a, R[q + 'foot'])
    def short_art(s, g, c, k, shape, stroke):
        q = s.D['leg']; L = q['len'] + .0115; out = 90 * g; t = q['trim']; w = 20
        shape([(-.02, out - w * .8), (-.02, out + w * .8), (L * .62, out + w * .9), (L * .86, out + w * 1.9), (L + .02, out + w * 3.2), (L + .02, out - w * 3.2), (L * .86, out - w * 1.9), (L * .62, out - w * .9)], t, sm=False)
        for a in (0, 360, -360): shape([(L - .013, -190 + a), (L - .013, 190 + a), (L + .05, 190 + a), (L + .05, -190 + a)], t)
        stroke([(L - .013, -178), (L - .013, 0), (L - .013, 178)], .0018, s.D['leg'].get('dark', '#5a3a08'), (.01, .01), False)
    def foot(s, G, q, a, Rf):
        F, U, L = Rf; g = 1 if q == 'L' else -1; k = s.D.get('foot', 1.); b = a - U * .075; P = lambda f, u, l=0: b + F * f * k + U * u * k + L * l * k; r = lambda x: x * k; bare = s.D['leg'].get('foot') == 'bare'
        if bare:
            G.group('boot' + q, *s.C('skin'), parent='shaft' + q, at=a, k=.012, reach=(.05, .09), soft=.012, per=.3); G.cone(a + U * .015, P(.0, .046), r(.031), r(.033), .02); G.cone(P(-.030, .030), P(-.010, .030), r(.029), r(.031), .02); G.cone(P(.01, .054), P(.105, .024), r(.031), r(.023), .03); G.cone(P(.10, .022, -.016 * g), P(.125, .018, -.020 * g), r(.022), r(.019), .02); G.cone(P(.03, .022, .018 * g), P(.115, .015, .024 * g), r(.021), r(.015), .02)
            for i, (l, f, x, w) in enumerate(((-.026, .150, .030, .0135), (-.006, .150, .026, .0095), (.009, .142, .023, .0090), (.022, .132, .020, .0085), (.034, .120, .017, .0085))): G.cone(P(f - .022, .017, l * g), P(f + x - .010, .011, l * g * 1.05), r(w), r(w * .92), .006)
            if 'shaft' in s.D['leg']: G.group('instep' + q, *s.C(s.D['leg']['shaft'][2]), parent='shaft' + q, at=a, k=.02, reach=(.06, .10), soft=.012, per=.3); G.cone(a + U * .02, P(.0, .046), r(.035), r(.037), .02); G.cone(P(.005, .052), P(.066, .036), r(.036), r(.032), .03); G.cone(P(-.028, .032), P(-.010, .032), r(.030), r(.034), .02)
            return
        col = s.D['leg']['foot']; G.group('boot' + q, *s.C(col), parent=None, soft=.012, per=.3); G.cone(P(-.034, .026), P(.0, .026), r(.031), r(.034), .02); G.cone(P(.01, .034), P(.100, .026), r(.037), r(.036), .03); G.cone(P(.095, .026, -.004 * g), P(.150, .022, -.004 * g), r(.036), r(.025), .03, U, .82); G.cone(a - U * .028 - F * .012, a - U * .040, r(.036), r(.036), .02)
        G.group('sole' + q, *s.C(s.D['leg']['sole']), soft=.008); G.cone(P(-.034, .007), P(.09, .007), r(.034), r(.041), .02, U, .24); G.cone(P(.09, .007), P(.152, .008), r(.041), r(.028), .02, U, .24)
    # ------------------------------------------------------------ head
    def head(s, G, J, R):
        D = s.D; M = R['head']; F, U, L = M; r = s.r = .106 * D.get('headsize', 1); c0 = J['head']; E = s.look if 'top' in s.look else acting.face(acting.vector({**D.get('face', {}), **s.look})); P = lambda f, u, l=0: c0 + (F * f + U * u + L * l) * r; w = E['jaw']; key = json.dumps(E, sort_keys=True); Q = D['facial']; j, ch, nz, br = Q.get('jaw', 1.), Q.get('cheek', 1.), Q.get('nose', 1.), Q.get('ridge', 1.); fl = Q.get('slim', .92)
        lay = s.art.paint(s.key + '.face', key, lambda c, k: PaintFace(c, D, E).draw()); G.group('head', *s.C('skin'), parent='neck', at=c0 - U * .8 * r - F * .1 * r, k=.018, reach=(.05, .09), soft=.034, per=2 * r, layer=lay, crease=.0); G.frame_head(c0, M, r, PaintFace.UP)
        G.cone(P(-.30, .16), P(.16, .20), .78 * r, .72 * r, .20 * r, L, fl); G.cone(P(.40, .10, -.14), P(.40, .10, .14), .44 * r, .44 * r, .22 * r)                                       # skull, forehead
        G.cone(P(.24, -.36), P(.36, -.78), .60 * r, .44 * r, .22 * r, L, fl); G.cone(P(.58, -.98), P(.70, -1.18 - w), .27 * r, .165 * r * j, .16 * r)                                           # face, chin
        for g in (1, -1):
            G.cone(P(.72, -.115, .10 * g), P(.56, -.075, .48 * g), .105 * r * br, .095 * r * br, .12 * r); G.cone(P(.58, -.47, .35 * g), P(.28, -.40, .53 * g), .105 * r * ch, .085 * r * ch, .36 * r)                    # brow ridge, cheekbone
            G.cone(P(.0, -.70 - w * .4, .53 * g), P(.62, -1.19 - w, .13 * g), .145 * r * j, .125 * r * j, .20 * r); G.cone(P(-.06, -.35, .60 * g), P(.0, -.70 - w * .4, .53 * g), .15 * r, .145 * r * j, .16 * r)            # jaw
            G.cone(P(.85, -.655, .055 * g), P(.80, -.640, .115 * g), .062 * r * nz, .058 * r * nz, .05 * r)                                                                             # wings of the nose
        G.cone(P(.80, -.17), P(.94, -.42), .062 * r, .070 * r * nz, .10 * r); G.cone(P(.94, -.42), P(1.03, -.60), .068 * r * nz, .088 * r * nz, .05 * r)                                      # nose
        fu = Q.get('full', .5); G.cone(P(.68, -.84, -.09), P(.68, -.84, .09), .205 * r, .205 * r, .10 * r); G.cone(P(.86, -.865, -.055), P(.86, -.865, .055), (.036 + .014 * fu) * r, (.036 + .014 * fu) * r, .06 * r); G.cone(P(.83, -.955 - w * .6, -.05), P(.83, -.955 - w * .6, .05), (.040 + .018 * fu) * r, (.040 + .018 * fu) * r, .06 * r)          # lips
        for g in (1, -1):
            G.group('ear' + 'RL'[g > 0], *s.C('skin'), parent='head', at=P(-.10, -.32, .74 * g), k=.012, reach=(.02, .05), soft=.008, per=.10, layer=s.sheet('ear', 0, .05, .10, 0, s.ear_art)); G.frame_limb(P(-.14, -.04, .80 * g), P(-.06, -.54, .74 * g), UNIT(L * g * .9 + F * .45)); G.D[13, len(G.G) - 1, 3] = 1.; ax = UNIT(L * g * .92 + F * .45); G.cone(P(-.15, -.14, .80 * g), P(-.07, -.46, .74 * g), .165 * r, .090 * r, .02, ax, .34)
            for i in range(5): a0, a1 = (2.6 - i * .95, 2.6 - (i + 1) * .95); e = lambda a: P(-.13 + .15 * math.cos(a) * -1 + .02, -.20 + .19 * math.sin(a), (.83) * g); G.cone(e(a0), e(a1), .030 * r, .030 * r, .02 * r)
            if g > 0 and 'earring' in D or 'earring' in D and D['earring'] == 'both': G.group('ring' + 'RL'[g > 0], *s.C('gold'), soft=.004, crease=0.); o = P(-.05, -.66, .78 * g); [G.cone(o + (F * math.cos(a) + U * math.sin(a)) * .0085, o + (F * math.cos(a + .8) + U * math.sin(a + .8)) * .0085, .0026, .0026, .001) for a in np.arange(0, 6.2, .785)]
        G.hd = tuple(tuple(map(float, v)) for v in (P(-.12, .1), F, U)); getattr(s, 'hair_' + D['hair']['kind'])(G, J, M, P, r)
    def hair_dreads(s, G, J, M, P, r):
        """A faded cut with short locks on top."""
        D = s.D; F, U, L = M; sway, clk = s.S.get('sway', V(0, 0, 0)), s.S.get('clock', 0); q = D['hair']; G.group('fade', *s.C('fade'), soft=.03, per=6 * r, crease=0., mat=s.C('skin')[0], layer=s.sheet('fade', 0, 1.75 * r, 6 * r, 0, s.fade_art)); G.frame_limb(P(-.2, .95), P(-.2, -.8), F, 0, 1.); G.cone(P(-.34, .23), P(.08, .33), .795 * r, .690 * r, .1 * r, L, .93); G.cone(P(-.42, .02), P(-.44, -.30), .66 * r, .50 * r, .3 * r, L, .95); G.cone(P(-.02, .06, -.40), P(-.02, .06, .40), .36 * r, .36 * r, .1 * r)
        for lay_ in range(2):
            G.group(f'locks{lay_}', *s.C('hair'), soft=.004, per=.2, crease=.6); rnd = np.random.RandomState(4 + lay_); n = q.get('n', 34)
            for i in range(n):
                u = (i + .5) / n; a = i * 2.39996 + lay_; rad = .84 * math.sqrt(u); x, y = rad * math.cos(a) * 1.02 - .02, rad * math.sin(a) * .86; h = .28 + math.sqrt(max(.02, .70 - x * x * .62 - y * y)); root = np.array([x, h - .10, y]); fw = max(0, x + .15); d = np.array([.16 + .34 * fw + rnd.uniform(-.34, .34), .80 - .42 * fw + rnd.uniform(-.2, .2), y * 1.1 + rnd.uniform(-.28, .28)]); d /= np.linalg.norm(d); ln = (.40 + .03 * fw) * q.get('len', 1) * rnd.uniform(.8, 1.2); m = root + d * ln * .55; e = m + (d * .55 + np.array([.42, -.75, y * .5]) * .62) * ln * .60; lag = sway * .16 * ln * r; t = .082 * rnd.uniform(.85, 1.15) * r
                A, B, C = P(*root), P(*m) + lag * .4, P(*e) + lag; G.cone(A, B, t * 1.05, t, .0022); G.cone(B, C, t, t * .72, .0022); G.lock(2)
    def fade_art(s, c, k, shape, stroke):
        """The cut goes from hair to bare skin down the side of the head."""
        q = paint(s.C('skin')[0]); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, TEX * .42), skia.Point(0, TEX * .86)], [skia.Color(*[int(v * 255) for v in rgb(s.C('skin')[0])[:3]], a) for a in (0, 235)])); c.drawRect(skia.Rect.MakeWH(TEX, TEX), q)
    def hair_slick(s, G, J, M, P, r):
        """Combed straight back from the brow, grey at the temples."""
        F, U, L = M; G.group('cap', *s.C('hair'), soft=.02, per=.56, crease=.0, mat=s.C('skin')[0], layer=s.sheet('cap', -.10, .12, .56, 0, s.cap_art)); G.frame_limb(P(.94, .30), P(-.94, .10), U, 0, 1.); g = len(G.G) - 1; T = P(-1.1, .14) - P(.98, .34); G.D[12, g, :3] = T; G.D[12, g, 3] = 0; G.D[13, g, 3] = 1.; A = UNIT(U - UNIT(T) * (U @ UNIT(T))); G.D[13, g, :3] = A
        G.cone(P(-.30, .24), P(.20, .36), .835 * r, .640 * r, .16 * r, L, .93); G.cone(P(.22, .50, -.20), P(.22, .50, .20), .46 * r, .46 * r, .2 * r); G.cone(P(-.42, .02), P(-.44, -.36), .68 * r, .46 * r, .3 * r, L, .95); [G.cone(P(.02, .10, .40 * g_), P(-.08, -.16, .46 * g_), .40 * r, .300 * r, .16 * r) for g_ in (1, -1)]
        for i, (f, u, l, e) in enumerate(s.D['hair'].get('loose', ())): sway = s.S.get('sway', V(0, 0, 0)); a = P(f, u, l); b = P(*e) + sway * .02; G.tuft(a, (a + b) / 2 + U * .16 * r, b, .055 * r, .003, L, .5)
    def cap_art(s, c, k, shape, stroke):
        g = s.D['hair'].get('grey')
        if not g: return
        r = np.random.RandomState(5)
        for sg in (-1, 1):
            for i in range(150): a = sg * r.uniform(72, 128); y0 = r.uniform(-.09, .02); l = r.uniform(.05, .11); e = 1 - abs(abs(a) - 100) / 34; c.saveLayerAlpha(None, int(255 * max(.05, e) * .75)); stroke([(y0, a), (y0 + l * .5, a - sg * 4), (y0 + l, a - sg * 5)], .0030, g if i % 3 else '#c9ccd2', (.3, .5)); c.restore()
def scene(figs, cam, light, line='#07080c', ripples=(), W=None):
    """Everyone in one picture. figs: Painted figures already built for this frame."""
    G = Sculpt()
    for f in figs: f.into(G)
    m = max(cam.F / max(.3, float(cam.proj(f.S['J']['mid'])[1])) for f in figs); W = W or max(.7, min(2.6, m * .0030)); by = {f.key: f for f in figs}; rp = []
    for r in ripples: f = by.get(r.get('on')); g = float(f.g0 * 1024 + min([q.g0 for q in figs if q.g0 > f.g0] + [1023])) if f else -1.; rp.append((*r['at'], r['front'], r['amp'], r['len'], r['fall'], g))
    q = {k: tuple(map(float, v)) for k, v in light.items() if k in ('kcol', 'sky', 'gnd', 'r1', 'r2', 'c1', 'c2')}
    for k in ('r1', 'r2'): q[k] = tuple(map(float, UNIT(np.array(q[k]))))
    im = G.render(cam, np.array(light['key'], float), line, None, W, 0, figs[0].art, None, dict(q, brush=light.get('brush', 1.), dab=light.get('dab', 7), ripples=rp)); return im
