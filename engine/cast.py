"""Builds a full character from a description file and draws it at any angle and pose. Lengths are in head units (half a head tall)."""
import json, math, skia
import numpy as np
from .geom import V, lerp, clamp, smooth, tube, spline
from .draw import poly, paint, ink, mix
from .cel import stroke, LINE
from .solid import Loft, View, knots, wrap, merge, minus
from .cast_head import Head, curve_
from .space import V3, unit, ik3
from . import hand as HD
PI = math.pi; TILT = .10
def spin_y(P, yaw): c, s = math.cos(yaw), math.sin(yaw); P = np.asarray(P, float); return np.stack([P[..., 0] * c + P[..., 2] * s, P[..., 1], P[..., 2] * c - P[..., 0] * s], -1)
# hand position (out, down from the neck, forward), direction, palm, finger curl, spread, thumb. Always for one side; the other mirrors.
ARMS = dict(
    down=((1.02, 2.66, .20), (.03, 1, .16), (-1, 0, -.1), (.34, .42, .5), .06, .4), hips=((1.02, 2.12, .22), (-.8, .35, .45), (-.4, .1, -.9), (.7, .8, .8), .05, .2),
    wave=((1.95, -.62, .45), (.22, -1, .1), (-.1, .1, 1), (.04, .02, .05), .32, .05), cheer=((1.30, -1.25, .30), (.12, -1, .1), (-.2, 0, 1), (.05, .03, .06), .30, .05),
    chin=((.20, .30, 1.06), (-.55, -.75, -.1), (-.3, -.2, -.9), (.45, .95, .95), .05, .45), open=((1.62, 1.35, .86), (.80, -.05, .55), (.1, -.9, .4), (.06, .03, .08), .28, .05),
    point=((1.0, .75, 2.05), (0, -.12, 1), (-.5, .9, 0), (.02, 1, 1), .04, .85), clasp=((.06, 1.72, .98), (-.6, .1, .6), (-.6, .1, -.6), (.55, .6, .6), .05, .5),
    heart=((.10, .95, .80), (-.85, -.35, .05), (-.1, 0, -1), (.12, .1, .14), .12, .3), fists=((1.02, .80, .95), (-.15, -.95, .35), (-.9, 0, -.3), (1, 1, 1), 0, .9), guns=((.74, 1.30, 1.35), (.10, -.10, 1), (-1, .10, .05), (.02, 1, 1), .03, .0), gun_up=((.80, .62, .95), (.12, -.62, .8), (-1, 0, 0), (.02, 1, 1), .03, .0), phone=((.16, 1.18, .98), (-.45, -.65, .30), (-.25, -.15, -1), (.55, .6, .6), .04, .4), rest=((1.25, 1.60, .35), (.55, .10, .75), (0, 1, -.05), (.12, .10, .16), .22, .1), windmill=((1.9, .35, .3), (.9, -.45, .1), (0, 0, 1), (.05, .03, .06), .34, .05), shake=((.25, 1.35, 2.0), (-.05, -.08, 1), (-1, 0, 0), (.25, .3, .3), .05, .2))
class Actor:
    def __init__(s, spec):
        s.d = d = spec if isinstance(spec, dict) else json.load(open(f'cast/{spec}.json')); b = dict(legs=3.7, torso=2.5, shoulders=1, waist=.9, hips=.95, belly=0, arms=1, slim=1, neck=.40) | d.get('body', {}); s.b = b; T = s.T = b['torso']; sh, wa, hi, be = b['shoulders'], b['waist'], b['hips'], b['belly']
        R = [(-1.0, .34, .26, .32), (-.965, .52, .32, .38), (-.92, .78, .37, .42), (-.86, .93, .41, .45), (-.74, .94, .52, .48), (-.58, .88, .58 + be * .4, .46), (-.32, .80 * (.35 + .65 * wa), .50 + be, .38), (-.10, .84 * (.25 + .75 * hi), .50 + be * .9, .48), (.06, .88 * hi, .48 + be * .5, .54), (.20, .84 * hi, .44 + be * .2, .50)]
        s.rings = [(y * T, w * (sh if y < -.5 else 1), f, k) for y, w, f, k in R]; s.torso = Loft(s.rings); t = s.top = d.get('top', {}); hem = t.get('hem', .1); fl = t.get('flare', .05); g = .05
        if hem > .2: hr = np.interp(.06 * T, [r[0] for r in s.rings], [r[1] for r in s.rings]); s.coat = Loft([(y, w + g, f + g, k + g) for y, w, f, k in s.rings if y < .08 * T] + [(lerp(.06 * T, hem, q), hr + g + fl * q ** .8, .52 + be * .6 + g + fl * .7 * q, .56 + g + fl * .8 * q) for q in (.35, .7, 1.0)])
        else: s.coat = Loft([(y, w + g, f + g, k + g) for y, w, f, k in s.rings])
        s.head = Head(d['head'], 1.0); s.height = b['legs'] + T + b['neck'] + 1.75; s.k0 = d.get('height', 1.0)
    def rest(s): return dict(yaw=0.0, head=0.0, pitch=0.0, roll=0.0, lean=0.0, side=0.0, drop=0.0, twist=0.0, feet=None, armL=ARMS['down'], armR=ARMS['down'])
    def draw(s, c, p, at, scale):
        """at: ground point on screen. scale: pixels per head unit."""
        c.save(); c.translate(float(at[0]), float(at[1])); c.scale(scale, scale); lw = .030; d, b, T = s.d, s.b, s.T; yaw = p['yaw']; by = yaw + p.get('twist', 0); SK, SH = s.head.skin, s.head.sh; H_ = s.head
        hip = np.array([0, -b['legs'] - .12 + p.get('drop', 0), 0.0]) + spin_y((p.get('hipx', 0), 0, 0), yaw); la, sd = p.get('lean', 0) * math.sin(by) + p.get('side', 0) * math.cos(by), p.get('lean', 0) * math.cos(by)
        def bend(Q): Q = np.array(Q, float); Q[:, 0] += p.get('cloth', 0) * np.clip((Q[:, 1] + .40 * T) / (.55 * T), 0, 2) ** 1.4; w = np.clip(-Q[:, 1] / T, -.2, 1.5); a = la * np.maximum(w, 0) ** 1.1 * .8; r = Q[:, 1]; return np.stack([Q[:, 0] * np.cos(a) - r * np.sin(a), r * np.cos(a) + Q[:, 0] * np.sin(a) + sd * .25 * np.maximum(w, 0)], 1)
        v = View(by, 0, hip[:2] + V(0, TILT * hip[2]), 1.0, tilt=TILT, bend=bend); skl = lambda Q3: (lambda q, z: np.array([q[0][0], q[0][1], z[0]]))(*v([Q3]))
        def flat3(P): return np.array([P[0], P[1] + TILT * P[2]])
        def shade(P, col_, dx=.09, dy=.05, a=1.0): S = skia.Path(P); S.offset(-dx, -dy); c.save(); c.clipPath(P, True); minus(c, P, S, paint(col_, a)); c.restore()
        def rim(P, col_, a=.8): S = skia.Path(P); S.offset(.045, .03); c.save(); c.clipPath(P, True); minus(c, P, S, paint(col_, a)); c.restore()
        def solid(P, col_, w=1.0, dk=None): stroke(c, P, lw * 1.05 * w); c.drawPath(P, paint(col_)); shade(P, dk or mix(col_, '#241032', .36)); rim(P, mix(col_, '#ffe2ae', .42))
        def bar(J, W): W = np.array(W, float); return poly(tube(J, W, n=8))
        # ---------------------------------------------------------------- legs
        ft = p.get('feet') or {k: (spin_y((sg * .34, 0, 0), yaw), 0.0, 0.0) for k, sg in (('L', 1), ('R', -1))}; bt = d.get('bottom', {}); tc = bt.get('color', '#444'); bare = bt.get('type') == 'legs'; sl = b['slim']; legs = []
        for key, sg in (('L', 1), ('R', -1)):
            fp, fy, tip = ft[key]; hj = hip + spin_y((sg * .36 * b['hips'], .05, 0), yaw); an = spin_y(fp, 0) + np.array([0, -.34, 0]) + spin_y((0, -.30 * math.sin(max(tip, 0)), -.10 * math.sin(max(tip, 0))), yaw + fy); L1 = L2 = (b['legs'] - .27) * .502; kn, an, _ = ik3(hj, an, L1, L2, spin_y((sg * .10, 0, 1), yaw + fy * .6), .05); legs.append((hj[2] + an[2] * .6, key, sg, hj, kn, an, fy, tip))
        def leg(o):
            _, key, sg, hj, kn, an, fy, tip = o; J = [flat3(hj), flat3(kn), flat3(an)]; f = spin_y((0, 0, 1), yaw + fy); f = unit(f * math.cos(tip) + V3(0, 1, 0) * math.sin(tip)); up = V3(0, -1, 0); A = an + V3(0, .16, 0); sc = d.get('shoes', {}); foot = sl * (.92 if b['legs'] < 2.6 else 1)
            heel, ball, toe = (flat3(A + f * x + V3(0, y, 0) * 1) for x, y in ((-.16 * foot, .02), (.34 * foot, .05), (.56 * foot, .07))); side = np.array([1, 0]) * 0
            SP_ = np.vstack([heel + HD.CIR * .17 * foot, ball + HD.CIR * .175 * foot, toe + HD.CIR * .14 * foot, flat3(an + V3(0, -.02, 0)) + HD.CIR * .15 * foot]); shoe = poly(HD.hull(SP_))
            if not bare or 1:
                LP = [J[0], lerp(J[0], J[1], .5), J[1], lerp(J[1], J[2], .45) + (J[1] - lerp(J[0], J[2], .5)) * -.06, J[2]]; full = bt.get('length', 0) >= .95 and not bare
                if not full: P = bar(LP, [.24 * sl, .22 * sl, .165 * sl, .165 * sl, .10 * sl]); solid(P, SK, 1, SH)
            if sc.get('tall'): P = bar([lerp(J[2], J[1], .30), lerp(J[2], J[1], .1), J[2]], [.19 * foot, .175 * foot, .17 * foot]); solid(P, sc.get('color', '#333'))
            solid(shoe, sc.get('color', '#333')); so = skia.Path(shoe); so.offset(0, -.085 * foot); c.save(); c.clipPath(shoe, True); minus(c, shoe, so, paint(sc.get('sole', '#ddd'))); ink(c, [heel + V(-.4, .085) * foot, ball + V(0, .09) * foot, toe + V(.3, .06) * foot], lw * .5, LINE, .0); sc.get('type') == 'sneaker' and s.sneaker(c, sc, flat3, A, an, f, foot, lw); c.restore()
            if not bare:
                if full: fl_ = bt.get('flare', 0); P = bar(LP, [.34 * sl, .30 * sl, .245 * sl, (.225 + fl_ * .4) * sl, (.215 + fl_) * sl])
                else: q = bt.get('length', .5) * 2; P = bar([J[0], lerp(J[0], J[1], q * .5), lerp(J[0], J[1], q)], [.36 * sl, .35 * sl, .34 * sl])
                solid(P, tc); full and bt.get('ragged') and s.ragged(c, J, sl * (.215 + fl_), tc, lw)
                if full: K = J[1]; w = V(.12, 0); ink(c, [K - w, K + V(0, .05), K + w * .6 + V(0, -.02)], lw * .7, LINE, .55); e = lerp(J[2], J[1], .07); ink(c, [e + V(-.17, .01), e + V(0, .05), e + V(.17, .0)], lw * .6, LINE, .6)
        # ---------------------------------------------------------------- arms
        aa = b['arms']; arms = {}
        for key, sg in (('L', 1), ('R', -1)):
            q = p['arm' + key]; m = lambda w: np.array([w[0] * sg, w[1], w[2]], float); S3 = skl((sg * .84 * b['shoulders'], -.875 * T, 0)); tgt = m(q[0]) * np.array([max(aa * b['shoulders'], 1.08) if q[0][0] > 1.2 else max(aa * b['shoulders'], .90) if q[0][0] > .9 else aa * (b['shoulders'] if q[0][0] > .5 else 1), aa, aa]) + np.array([0, -T, 0]); W3 = skl(tgt); pn = p.get('pin' + key); W3 = W3 if not pn else lerp(W3, np.array(pn[1], float), pn[0]); rx = lambda w: spin_y(m(w), by); up_ = clamp((1.9 - q[0][1]) / .7); U, Fo = 1.26 * aa, 1.16 * aa; E3, W3, _ = ik3(S3, W3, U, Fo, rx((.45 + .25 * up_, .35 + .75 * up_, -.85 + .65 * up_)), .04); arms[key] = dict(key=key, sg=sg, S=S3, E=E3, W=W3, d=rx(q[1]), n=rx(q[2]), curl=q[3], spread=q[4], thumb=q[5])
        slv = s.top.get('sleeve', 1); tc_ = s.top.get('color', '#888')
        def arm(a):
            S, E, W = (flat3(a[k]) for k in 'SEW'); w = .19 * sl * (.9 if aa < .8 else 1); J = [S, lerp(S, E, .5), E, lerp(E, W, .5), W]; w *= b.get('armw', 1); KH = b.get('hand', 1) * .0165 * (.80 + .20 * aa) * (1.0 if aa > .8 else .95)
            if slv < .95: solid(merge(bar(J[:3], [w, w * .95, w * .84]), bar(J[2:], [w * .84, w * (.90 if b.get('armw') else .76), w * .52])), SK, 1, SH)
            def hand():
                if p.get('hold') == a['key']: s.phone(c, W, a, lw)
                c.save(); c.scale(KH, KH); HD.draw_hand(c, HD.solve_hand(np.array([W[0], W[1], 0.0]) / KH, a['d'], a['n'], a['sg'], a['curl'], a['spread'], a['thumb']), dict(skin=SK, skin_ln=LINE, skin_sh=SH), lw * .62 / KH); c.restore()
            front = a['d'][2] > .15; 
            if not front: hand()
            if slv >= .95: P = merge(bar(J[:3], [w * 1.38, w * 1.36, w * 1.24]), bar(J[2:], [w * 1.24, w * 1.15, w * 1.02])); solid(P, tc_); u = lerp(W, E, .10); n = V(-(E - W)[1], (E - W)[0]); n = n / max(1e-6, math.hypot(*n)); ink(c, [u + n * w, u, u - n * w], lw * .7, LINE, .7, (.1, .1)); ink(c, [E + n * w * .8, E + V(.02, .03), E - n * w * .1], lw * .7, LINE, .5)
            else: q = slv * 1.8; A = lerp(S, E, min(q, 1)); P = bar([S, lerp(S, A, .5), A], [w * 1.42, w * 1.46, w * 1.42]); solid(P, tc_); n = V(-(A - S)[1], (A - S)[0]); n = n / max(1e-6, math.hypot(*n)); u = lerp(A, S, .10) + (A - S) / max(1e-6, math.hypot(*(A - S))) * .05; ink(c, [u + n * w * 1.3, u + (A - S) * .08, u - n * w * 1.3], lw * .7, LINE, .6, (.1, .1)); s.sleeve_plaid(c, P, S, A, n, w, lw); s.top.get('cuff') and s.cuff(c, S, A, w, solid, lw); s.top.get('stripes') and [ink(c, [lerp(S, A, k) + n * w * 1.3, lerp(S, A, k) - n * w * 1.3], .10, s.top['stripes'], taper=(0, 0)) for k in (.35, .72)]
            if front: hand()
            if a.get('weld'): weld(a)
        BODY = poly(s.coat.cap(lambda a: s.coat.y1, v)[0])
        def weld(a):                                                                  # cloth runs from the shoulder into the sleeve: no ink there, just a seam below
            S, E = flat3(a['S']), flat3(a['E']); w = .19 * sl * 1.38 * (.9 if aa < .8 else 1) * b.get('armw', 1); n = flat3(nb) - S; n = n / max(1e-6, math.hypot(*n)); f = clamp(abs(math.cos(by)) * 1.3 - .15); q = S + n * w * .55; S_ = skia.Path(BODY); c.save(); c.clipPath(BODY, True); c.drawPath(poly(HD.hull(np.vstack([S + V(0, .02) + HD.CIR * w * .84, q + V(0, .05) + HD.CIR * w * .80]))), paint(tc_)); c.restore(); u = unit(np.array([*(E - S), 0]))[:2]; m = V(-u[1], u[0]); m = m if m @ n > 0 else -m; A = S + m * w * 1.02 + u * w * .9; ink(c, [A, A - u * w * .8 + m * w * .10, A - u * w * 1.5 + m * w * .06], lw * .9, LINE, .9, (.0, .8))
        order = {k: ('back' if (a['E'][2] + a['W'][2]) * .5 + a['S'][2] * .6 < -.12 else 'front') for k, a in arms.items()}; top_ = {k: order[k] == 'front' and arms[k]['W'][1] < hip[1] - T + .55 and arms[k]['W'][2] > .2 for k in arms}
        for k in arms: arms[k]['weld'] = order[k] == 'front' and not s.top.get('stripes') and not s.top.get('plaid')
        nb = skl((0, -T - .02, .0)); nt = skl((0, -T - b['neck'], .06)); hp = dict(yaw=p['head'], pitch=p['pitch'], roll=p['roll'] + la * .35, **{k: x for k, x in p.items() if k in FACE}); hat = flat3(nt) + V(0, -.74)
        # ---------------------------------------------------------------- back to front
        H_.draw_back(c, hp, hat); [arm(arms[k]) for k in sorted(arms, key=lambda k: arms[k]['W'][2]) if order[k] == 'back']
        for o in sorted(legs, key=lambda o: o[0]): leg(o)
        def neck():
          N = bar([flat3(nb) + V(0, .16), flat3(nt), flat3(nt) + V(0, -.45)], np.array([.33, .27, .27]) * sl * b.get('neckw', 1)); stroke(c, N, lw * 1.05); c.drawPath(N, paint(SK)); c.save(); c.clipPath(N, True); c.drawPath(poly([flat3(nt) + V(x, y) for x, y in ((-1, -1), (1, -1), (1, .10), (0, .22), (-1, .02))]), paint(SH)); c.restore()
        neck(); s.dress(c, v, solid, lw); [arm(arms[k]) for k in sorted(arms, key=lambda k: arms[k]['W'][2]) if order[k] == 'front' and not top_[k]]
        H_.draw(c, hp, hat, lambda: (neck(), s.dress(c, v, solid, lw))); [arm(arms[k]) for k in arms if top_[k]]; c.restore()
    def phone(s, c, W, a, lw):
        d = a['d'][:2] / max(1e-6, math.hypot(*a['d'][:2])); n = V(-d[1], d[0]); o = W + d * .34; P = poly([o + n * x + d * y for x, y in ((-.19, -.12), (.19, -.12), (.19, .56), (-.19, .56))]); stroke(c, P, lw * 1.6); c.drawPath(P, paint('#2b2b38')); c.drawPath(poly([o + n * x + d * y for x, y in ((.02, .40), (.14, .40), (.14, .50), (.02, .50))]), paint('#6f7590'))
    def cuff(s, c, S, A, w, solid, lw):
        u = (A - S) / max(1e-6, math.hypot(*(A - S))); n = V(-u[1], u[0]); a, b = A - u * .08, A + u * .20; r = w * 1.52; t = np.linspace(-1, 1, 9)[:, None]; bow = .10 * (1 - t ** 2) * u; P = poly(np.vstack([a + n * r * t + bow, (b + n * r * .97 * t + bow)[::-1]])); solid(P, s.top['cuff']); ink(c, np.array([lerp(a, b, .5) + n * r * x + u * .10 * (1 - x * x) for x in (-.9, 0, .5)]), lw * .55, LINE, .6)
    def sneaker(s, c, sc, F, A, an, f, k, lw):
        toe = F(A + f * .60 * k + V3(0, .06, 0)); cap = poly(toe + HD.CIR * .235 * k); c.drawPath(cap, paint(sc.get('sole', '#fff'))); t = np.linspace(2.2, 5.6, 14); ink(c, np.stack([toe[0] + .235 * k * np.cos(t), toe[1] + .235 * k * np.sin(t)], 1), lw * .7, LINE, 1, (0, 0), dense=True)
        side = np.array([-f[2], 0, f[0]]) * .10 * k
        for u in (.12, .24, .36): m = an + f * (u + .02) * k + V3(0, .02 + u * .30, 0) * k; ink(c, [F(m - side + f * .02), F(m + side)], .042, '#fbf6ea', taper=(0, 0))
        b = F(A + f * -.02 * k); ink(c, [b + V(-.6, .075) * k, b + V(.9, .085) * k], lw * .6, LINE, .9, (0, 0))
    def ragged(s, c, J, w, tc, lw):
        e, u = J[2], unit(np.array([*(J[2] - J[1]), 0]))[:2]; n = V(-u[1], u[0]); r = [0, .09, .02, .12, .03, .10, 0]; E = [e + n * w * x + u * (w * .92 * math.sqrt(max(0, 1 - x * x)) * .55 + d) for x, d in zip(np.linspace(-1, 1, 7), r)]; P = poly([e - n * w * .98 - u * .10] + E + [e + n * w * .98 - u * .10]); stroke(c, P, lw * .95); c.drawPath(P, paint(tc)); c.drawPath(poly([e - n * w * .96 - u * .30, e + n * w * .96 - u * .30, e + n * w * .96, e - n * w * .96]), paint(tc))
        ink(c, [e - n * w * .8 - u * .02, e + u * .05, e + n * w * .8 - u * .02], lw * .5, mix(tc, '#ffffff', .5), .9)
    def sleeve_plaid(s, c, P, S, A, n, w, lw):
        q = s.top.get('plaid')
        if not q: return
        c.save(); c.clipPath(P, True); [ink(c, [lerp(S, A, k) + n * w * 1.6, lerp(S, A, k + .04), lerp(S, A, k) - n * w * 1.6], lw * z, q[i], a, (0, 0)) for k, z, i, a in ((.12, 3.4, 1, .5), (.28, .8, 0, .9), (.52, 3.4, 1, .5), (.68, .8, 0, .9))]; [ink(c, [S + n * w * x, A + n * w * x], lw * .8, q[0], .9, (0, 0)) for x in (-.55, .35)]; c.restore()
    def surf(s, c, L, pts, v, w, a=1.0, color=LINE, taper=(.2, .2)):
        """Ink on the clothes, only where it faces us."""
        P = spline(np.array(pts, float), n=6) if len(pts) > 2 else np.linspace(pts[0], pts[1], 14); f = L.face(P[:, 1], v); ok = np.abs(wrap(P[:, 0] - f)) < PI / 2 * .97; i = np.where(ok)[0]
        if len(i) > 3: Q = L.draw_on(P[i[0]:i[-1] + 1], v, .005)[0]; ink(c, Q, w, color, a, taper, dense=True)
    def dress(s, c, v, solid, lw):
        t, T, L = s.top, s.T, s.coat; k = t.get('type', 'tee'); col_ = t.get('color', '#888'); hem = min(t.get('hem', .1), L.y1); nk = -.955 * T; D2 = lambda pts, g=.0: L.draw_on(pts, v, g)
        if k == 'hoodie' and v.cy > -.2: s.hood(c, v, solid, col_)
        body, HL = L.cap(lambda a: hem - .02 * math.cos(3 * a) * (hem > .5), v); P = poly(body); solid(P, col_); F_ = skia.Path(P); F_.offset(-.24, -.02); c.save(); c.clipPath(P, True); minus(c, P, F_, paint('#241032', .13)); c.restore(); c.save(); c.clipPath(P, True)
        if t.get('stripes'):
            for y in np.arange(-.80 * T, hem, .30): A, B = L.cap(lambda a: y, v)[1], L.cap(lambda a: y + .13, v)[1]; c.drawPath(poly(np.vstack([A, B[::-1]])), paint(t['stripes'])); 
            S = skia.Path(P); S.offset(-.09, -.05); minus(c, P, S, paint('#241032', .30))
        if t.get('plaid'):
            q = t['plaid']; ys = np.linspace(nk, hem, 12)
            for a in range(-165, 180, 30): s.surf(c, L, [(math.radians(a + 15), y) for y in ys], v, lw * 3.4, .5, q[1], (0, 0)); s.surf(c, L, [(math.radians(a + 22), y) for y in ys], v, lw * .8, .9, q[0], (0, 0))
            for i, y in enumerate(np.arange(nk + .10, hem, .46)): ink(c, L.cap(lambda a: y, v)[1], lw * 3.4, q[1], .5, (0, 0), dense=True); ink(c, L.cap(lambda a: min(y + .14, hem), v)[1], lw * .8, q[0], .9, (0, 0), dense=True)
        if k in ('jacket', 'flannel'):
            g = t.get('gap', .4); ys = np.linspace(nk, hem, 14); w = lambda y: g * (.55 + .45 * clamp((y - nk) / (.3 * T))) * (1 + .25 * clamp(y / 2)); E = [(w(y), y) for y in ys]; Q, vis = D2(E + [(-a, y) for a, y in E[::-1]]); inn = t.get('inner', '#eee')
            if vis > .04:
                low = .10 * T; I = poly(D2([q for q in E if q[1] < low] + [(w(low), low), (-w(low), low)] + [(-a, y) for a, y in E[::-1] if y < low])[0]); O = poly(Q); c.drawPath(O, paint(s.d.get('bottom', {}).get('color', '#444') if hem > .5 else inn)); hem > .5 and c.drawPath(O, paint('#1a0e20', .25)); c.drawPath(I, paint(inn)); S = skia.Path(O); S.offset(.10, .02); c.save(); c.clipPath(O, True); minus(c, O, S, paint('#3a2038', .30)); c.restore()
                if t.get('tie'): c.drawPath(poly(D2([(.0, nk + .02), (.13, nk + .10), (.06, nk + .22), (.13, -.42 * T), (0, -.30 * T), (-.13, -.42 * T), (-.06, nk + .22), (-.13, nk + .10)], .02)[0]), paint(t['tie']))
                else: s.surf(c, L, [(0, nk + .1), (0, .0)], v, lw * .6, .5)
                for sg in (1, -1):
                    s.surf(c, L, [(sg * a, y) for a, y in E[::3] + E[-1:]], v, lw * 1.0)
                    LP, vs = D2([(sg * w(nk), nk), (sg * (g + .34), nk + .20), (sg * (g + .42), -.62 * T), (sg * (g + .24), -.60 * T), (sg * (g + .02), -.40 * T), (sg * w(-.6 * T), -.60 * T)], .01)
                    if vs > .35 and k == 'jacket': q = poly(LP); c.drawPath(q, paint(mix(col_, '#241032', .22))); stroke(c, q, lw * .75)
            for y in (-.26 * T, -.05 * T): Q1, vs = D2([(g + .10, y)]); vs > .5 and (c.drawCircle(*map(float, Q1[0]), .055, paint(LINE)), c.drawCircle(*map(float, Q1[0]), .038, paint(t.get('button', '#fff'))))
        if k == 'hoodie':
            for sg in (1, -1): s.surf(c, L, [(sg * .62, -.02), (sg * .66, -.20 * T), (sg * .40, -.36 * T)], v, lw * .85, .9)
            s.surf(c, L, [(-.40, -.36 * T), (0, -.365 * T), (.40, -.36 * T)], v, lw * .85, .9)
            for sg in (1, -1): s.surf(c, L, [(sg * .22, nk + .16), (sg * .20, nk + .45), (sg * .25, nk + .72)], v, .055, 1, '#f6ecd9', (0, 0))
            A = L.cap(lambda a: hem - .20, v)[1]; ink(c, A, lw * .8, LINE, .8, (.05, .05), dense=True)
        if k == 'dress':
            r = np.linspace(-PI, PI, 12, endpoint=False)
            for i, a in enumerate(r): s.surf(c, L, [(a, .10 + .15 * (i % 2)), (a * 1.0 + .03, hem * .55), (a, hem - .12)], v, lw * .75, .55, taper=(.6, .3))
            [s.surf(c, L, [(0, nk + .35), (0, -.18 * T)], v, lw * .6, .6)]; [(lambda q: q[1] > .5 and c.drawCircle(*map(float, q[0][0]), .035, paint(t.get('collar', '#fff'))))(D2([(.07, y)])) for y in (-.72 * T, -.56 * T, -.40 * T)]
        if t.get('belt'): y0 = -.20 * T if hem > .5 else -.05; A, B = L.cap(lambda a: y0, v)[1], L.cap(lambda a: y0 + .17, v)[1]; q = poly(np.vstack([A, B[::-1]])); c.drawPath(q, paint(t['belt'])); stroke(c, q, lw * .6)
        for sg in (1, -1): s.surf(c, L, [(sg * 1.35, -.70 * T), (sg * 1.18, -.58 * T), (sg * 1.02, -.52 * T)], v, lw * .75, .55, taper=(.1, .7)); s.surf(c, L, [(sg * 1.30, -.22 * T), (sg * 1.05, -.15 * T), (sg * .80, -.17 * T)], v, lw * .7, .4, taper=(.2, .7))
        c.restore()
        if k == 'flannel':
            for sg in (1, -1):
                Q, vs = D2([(sg * (g - .10), nk + .02), (sg * (g + .10), nk + .44), (sg * (g + .62), nk + .20), (sg * 1.6, nk + .06), (sg * 1.7, nk - .08), (sg * .9, nk - .10)], .03)
                if vs > .3: q = poly(Q); stroke(c, q, lw * .95); c.drawPath(q, paint(mix(col_, '#241032', .10)))
        if k in ('tee', 'hoodie', 'dress'):                                          # neckline
            cc = t.get('collar'); yb = nk + (.02 if k != 'dress' else .04); A = L.cap(lambda a: yb + .10 * max(0, math.cos(a)), v)[1]; ink(c, A, lw * 1.0, LINE, 1, (.1, .1), dense=True)
            if cc:
                for sg in (1, -1):
                    Q, vs = D2([(0, nk + .06), (sg * .25, nk + .38), (sg * .85, nk + .34), (sg * 1.5, nk + .22), (sg * 1.6, nk), (sg * .8, nk - .04)], .02)
                    if vs > .3: q = poly(curve_(Q)); stroke(c, q, lw * .85); c.drawPath(q, paint(cc))
        if k == 'hoodie' and v.cy <= -.2: s.hood(c, v, solid, col_)
    def hood(s, c, v, solid, col_):
        H = Loft([(-s.T - .42, .50, .10, .60), (-s.T - .20, .74, .30, .78), (-s.T + .10, .78, .44, .84), (-s.T + .42, .52, .10, .82), (-s.T + .62, .10, -.40, .66)]); P = poly(H.outline(v)); solid(P, mix(col_, '#241032', .10)); v.cy < -.2 and [s.surf(c, H, [(PI, -s.T - .3), (PI + .05, -s.T + .1), (PI, -s.T + .5)], v, .02, .7)]
FACE = ('gx', 'gy', 'lid', 'low', 'brow', 'sad', 'anger', 'smile', 'open', 'wide', 'blush', 'hx', 'hy', 'cock', 'wink')
