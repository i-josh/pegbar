"""Head, face and hair of a built character. Everything is placed on turnable forms, so any angle can be drawn."""
import math, skia
import numpy as np
from .geom import V, lerp, clamp, spline, smooth
from .draw import poly, paint, ink, mix, col
from .cel import stroke, LINE
from .solid import Loft, View, knots, wrap, merge, cut, minus, disc
PI = math.pi
SKULL = [(-1.0, 0, -.06, .06), (-.985, .20, .16, .28), (-.93, .42, .37, .50), (-.80, .63, .58, .74), (-.55, .80, .76, .93), (-.27, .87, .84, 1.0), (.0, .86, .75, .98), (.22, .85, .77, .87), (.42, .78, .81, .62), (.57, .69, .84, .42), (.70, .60, .78, .24), (.84, .46, .83, -.02), (.94, .30, .78, -.24), (1.0, .06, .62, -.50)]
FACES = dict(oval=(1, 1, 1), round=(1.07, 1.16, .95), square=(1.02, 1.22, 1.0), long=(.93, .98, 1.10), heart=(1.02, .86, 1.0), child=(1.10, 1.14, .92))
HAIRLINE = dict(crop=[(0, -.62), (24, -.60), (46, -.42), (62, -.22), (72, .20), (80, .24), (88, -.08), (102, -.06), (116, .34), (140, .52), (180, .58)], high=[(0, -.80), (28, -.72), (50, -.55), (66, -.22), (76, .12), (84, .14), (92, -.08), (108, .10), (140, .46), (180, .52)], soft=[(0, -.64), (35, -.52), (60, -.22), (78, .10), (95, .10), (115, .40), (150, .56), (180, .60)], bald=[(0, -.70), (50, -.66), (64, -.20), (74, .16), (82, .20), (90, -.08), (102, -.06), (118, .30), (150, .48), (180, .52)], full=[(0, -.42), (35, -.34), (58, .10), (72, .52), (90, .66), (130, .74), (180, .76)])
def disc_(q, r): t = np.linspace(0, 2 * PI, 36, endpoint=False); return np.stack([q[0] + r * np.cos(t), q[1] + r * np.sin(t)], 1)
class Head:
    def __init__(s, d, H):
        s.d, s.H = d, H; w, j, l = FACES[d.get('face', 'oval')]; s.L = l; s.h = d.get('hair', {}); jw = d.get('jaw', 1.0) * j
        s.skull = Loft([(y * (l if y > 0 else 1), a * (w if y < .3 else lerp(w, jw, clamp((y - .3) / .4))), f, b) for y, a, f, b in SKULL])
        t, vol = s.h.get('thick', .08), s.h.get('top', .10); s.shell = Loft([(y * (1 + vol) - (.0 if y > -.5 else 0), a * w + t * min(1, a * 3), f + t * .55 * min(1, a * 3), b + t * min(1, a * 3)) if y < .9 else (y + .001, a * w, f, b) for y, a, f, b in SKULL])
        s.line = knots(s.h.get('line') if isinstance(s.h.get('line'), list) else HAIRLINE[s.h.get('line', 'crop')]); s.eye = dict(size=1.0, gap=.385, y=.02, tall=1.0, color='#4a2a1c', glow='#a8622a', lash=0, **{}) | d.get('eyes', {}); s.nose = dict(size=1.0, len=1.0, up=0.0) | d.get('nose', {}); s.mouth = dict(width=1.0, lip=0, y=.60) | d.get('mouth', {}); s.brow = dict(w=1.0, y=0.0, arch=1.0) | d.get('brows', {})
        s.skin = d.get('skin', '#ab6f52'); s.sh = d.get('skin_shadow') or mix(s.skin, '#6a2436', .34); s.hc = s.h.get('color', '#241a17'); s.hs = mix(s.hc, '#0c0610', .42); s.hl = s.h.get('light') or mix(s.hc, '#d9a878', .30); s.lw = .030 * H
    def view(s, p, at): return View(p['yaw'], p.get('pitch', 0) * .30, at, s.H, p.get('roll', 0), (0, .80))
    def shade(s, c, P, color, dx=.12, dy=.08, a=1.0): S = skia.Path(P); S.offset(-dx * s.H, -dy * s.H); c.save(); c.clipPath(P, True); minus(c, P, S, paint(color, a)); c.restore()
    # ---- locks: tapered pieces of hair rooted on the shell
    def locks(s, v, front):
        out = []
        for q in s.h.get('locks', []):
            for sg in ((1, -1) if q.get('mirror') else (1,)):
                a = math.radians(q['a']) * sg; r = s.shell.at(a, q['y'], q.get('root', -.03))[0]; n = r - np.array([0, q['y'] * .4, 0]); T = r + np.array([q['to'][0] * sg, q['to'][1], q['to'][2]]); bend = np.array([q.get('bend', (0, 0, 0))[0] * sg, *q.get('bend', (0, 0, 0))[1:]]); m = (r + T) / 2 + bend; T = T + np.array([s.sway[0], s.sway[1], 0]) * q.get('loose', 1); R3 = np.array([r, m, T]); Q, z = v(R3)
                if (z[0] * .7 + z[2] * .3 > q.get('z', -.02)) == front: out.append((z[0], Q, q['w'] * s.H, q))
        return [o[1:] for o in sorted(out, key=lambda o: o[0])]
    def lock_shape(s, Q, w, q):
        L = spline(Q, n=10); d = np.gradient(L, axis=0); d /= np.maximum(np.hypot(*d.T)[:, None], 1e-6); N = np.stack([-d[:, 1], d[:, 0]], 1); u = np.linspace(0, 1, len(L)); W = (np.interp(u, [0, .35, .75, 1], [1, 1.02, .55, .02]) if not q.get('blunt') else np.interp(u, [0, .5, .9, 1], [.9, 1, .8, .45]))[:, None] * w / 2; return poly(np.vstack([L + N * W, (L - N * W)[::-1]])), L
    def balls(s, v, front):
        out = []
        for b in s.h.get('balls', []):
            for sg in ((1, -1) if b.get('mirror') else (1,)): Q, z = v(np.array([[b['at'][0] * sg + s.sway[0] * b.get('loose', .4), b['at'][1] + s.sway[1] * .3, b['at'][2]]])); ((z[0] > b.get('z', 0)) == front) and out.append((z[0], Q[0], b['r'] * s.H, b, sg))
        return sorted(out, key=lambda o: o[0])
    def ball_path(s, q, r, b, sg):
        n = b.get('bumps', 0); t = np.linspace(0, 2 * PI, 90, endpoint=False); R_ = r * (1 + (.075 * np.abs(np.sin(t * n / 2 + .7 * sg)) - .04 if n else .012 * np.sin(3 * t + 1))); return poly(np.stack([q[0] + np.cos(t) * R_ * b.get('wide', 1), q[1] + np.sin(t) * R_], 1))
    def drape(s, v, front, sway=0.0):
        """Long hair, a hood or a veil: a sheet hanging from the shell round the back and sides."""
        q = s.h.get('long')
        if not q: return None
        a0 = math.radians(q.get('from', 78)); n = 46; bot, flare = q['to'], q.get('flare', .1); F = float(s.shell.face(np.array(.1), v)); th = np.linspace(a0, 2 * PI - a0, 90); r = wrap(th - F); keep = (np.abs(r) <= PI / 2) if front else np.ones(len(th), bool); idx = np.where(keep)[0]
        if len(idx) < 3: return None
        G = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1); out = []
        for g in G:
            if len(g) < 3: continue
            t = th[g]; e = np.minimum((t - a0) / .5, (2 * PI - a0 - t) / .5).clip(0, 1); yb = bot * (.90 + .10 * e) + q.get('wave', .03) * np.sin(t * q.get('n', 9)); w, cc, d = s.shell.ring(.12, .02); fl = lambda k: 1 + flare * k
            lo = np.stack([w * fl(1) * np.sin(t) + s.sway[0] * 1.6, yb + 0 * t, cc * .6 + d * fl(.6) * np.cos(t)], 1); mi = np.stack([w * fl(.7) * np.sin(t) + s.sway[0] * .7, 0 * t + lerp(.2, bot, .5), cc * .8 + d * fl(.5) * np.cos(t)], 1); up = s.shell.at(t, np.array([min(q.get('root', -.1), s.line(wrap(x)) - .12) for x in t]), .0)
            A, B, C = v(up)[0], v(mi)[0], v(lo)[0]; i = np.argmin(B[:, 0]); 
            if front: E = lambda k: spline(np.array([A[k], B[k], C[k]]), n=8); P = poly(np.vstack([E(0), C, E(-1)[::-1]])); out.append((P, C, B, A))
            else:
                X = np.vstack([A, B, C]); iL, iR = [M[np.argmin(M[:, 0])] for M in (A, B, C)], [M[np.argmax(M[:, 0])] for M in (A, B, C)]; o = np.argsort(C[:, 0]); lowc = C[o]; k = np.linspace(0, len(lowc) - 1, 24).astype(int); P = poly(np.vstack([spline(np.array(iL), n=8), lowc[k], spline(np.array(iR), n=8)[::-1]])); out.append((P, C, B, A))
        return out
    def lock_ink(s, c, Q, w, q, L):
        d = np.gradient(L, axis=0); d /= np.maximum(np.hypot(*d.T)[:, None], 1e-6); N = np.stack([-d[:, 1], d[:, 0]], 1); u = np.linspace(0, 1, len(L)); W = np.interp(u, [0, .35, .75, 1], [1, 1.02, .55, .02])[:, None] * w / 2; k = int(len(L) * q.get('open', .34))
        P = poly(np.vstack([L + N * W, (L - N * W)[::-1]])); c.save(); c.clipPath(P, True); S = skia.Path(P); S.offset(-.06 * s.H, -.05 * s.H); D = S; a = L[k // 2]; b = L[-1]; minus(c, P, S, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*map(float, a)), skia.Point(*map(float, lerp(a, b, .5)))], [col(s.hs, 0), col(s.hs, .85)]))); S = skia.Path(P); S.offset(.04 * s.H, .035 * s.H); minus(c, P, S, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*map(float, a)), skia.Point(*map(float, lerp(a, b, .5)))], [col(s.hl, 0), col(s.hl, .8)]))); c.restore()
        for E in (L + N * W, L - N * W): ink(c, E[k:], s.lw * .85, LINE, 1, (.45, .02), .2, dense=True)
        ink(c, L[k:-len(L) // 5], s.lw * .5, LINE, .6, (.5, .5), dense=True)
    def veil(s, v, at):
        """A wrapped scarf: crown, throat and shoulders in one piece, with a window for the face."""
        if not hasattr(s, 'cowl'): s.cowl = Loft([(.10, .90, .74, 1.02), (.55, .84, .80, .92), (.95, .74, .86, .76), (1.25, .86, .84, .82), (1.55, 1.10, .92, .98), (1.80, 1.16, .96, 1.02)])
        hem = knots([(0, 1.80), (60, 1.62), (110, 1.50), (180, 1.66)]); M = merge(poly(s.shell.outline(v)), poly(s.cowl.cap(hem, v, top=.10)[0])); t = np.linspace(0, 2 * PI, 48, endpoint=False); a, y = 1.02 * np.sin(t) * np.where(np.cos(t) > 0, 1, .92), .22 - np.cos(t) * np.where(np.cos(t) > 0, .74, .76); O, vis = s.skull.draw_on(np.stack([a, y], 1), v, .03); k = smooth(clamp((abs(v.sy) - .50) / .25)) * (v.cy > -.3)
        O = np.array(O); O[:, 0] += math.copysign(.26 * k * s.H, v.sy) * np.interp(np.abs(s.skull.rel(a, y, v)), [.95, 1.08, 1.37, 1.5], [0, .15, .85, 1]) * np.interp(y, [.62, .94], [1, 0]); W = poly(O)     # side on, the opening runs off the front of the face
        return (cut(M, W) if vis > .08 else M), (W if vis > .08 else None)
    def ear(s, c, v, sg, over):
        E = s.d.get('ear', 1.0); Q, z = v(np.array([[sg * .84, .10, -.06]])); side = sg * -v.sy                # 1 when this ear faces us
        if (side > .22) != over: return
        k = max(.34, abs(v.sy)) if side > -.1 else .34; f = (1 if v.sy > 0 else -1) if over else sg; dirn = -f if over else sg; X = lambda P: v.flat(np.array([[sg * .84 * v.cy - .06 * v.sy, .10]]) + np.array(P, float) * np.array([[dirn * k * E, E]]))
        o = curve_(X([(-.16, -.12), (-.10, -.27), (.06, -.32), (.19, -.20), (.18, .02), (.08, .20), (-.05, .27), (-.14, .16)])); P = poly(o); stroke(c, P, s.lw); c.drawPath(P, paint(s.skin)); s.shade(c, P, s.sh, .03, .05)
        if over: ink(c, curve_(X([(-.04, -.15), (.04, -.20), (.11, -.12), (.10, .02), (.02, .08), (.03, .14), (-.05, .15)]), False), s.lw * .62, LINE, .9, (.3, .4), dense=True); ink(c, curve_(X([(.0, -.08), (.05, -.05), (.02, .03)]), False), s.lw * .55, LINE, .8, dense=True)
        if s.d.get('earring') and side > -.5: q = X([(.0, .30)])[0]; r = .062 * s.H; c.drawCircle(*map(float, q), r + s.lw * .4, paint(LINE)); c.drawCircle(*map(float, q), r, paint(s.d['earring'])); c.drawCircle(float(q[0] - r * .3), float(q[1] - r * .3), r * .3, paint('#fff6d8'))
    def nose_ball(s, v):
        k = s.nose['size']; z = float(sum(s.skull.ring(.25)[1:3])); Q, _ = v(np.array([[0, s.nose.get('y', .25), z + .05 * k]])); return Q[0], .155 * k * s.H
    def nose_shape(s, v):
        n = s.nose; k, l = n['size'], n['len']; y0, y1 = -.02, .30 * l; z = float(s.skull.ring(.1)[1] + s.skull.ring(.1)[2]); P = [(0, y0, z - .02), (0, y0 + .10, z + .02 * k), (0, y1 - .10 - n['up'] * .5, z + .17 * k * l), (0, y1 - .02 - n['up'], z + .27 * k * l), (0, y1 + .05 - n['up'] * .6, z + .22 * k), (0, y1 + .105, z + .03)]; Q = v(P)[0]; return Q, v([(.11 * k, y1 + .02, z + .02), (-.11 * k, y1 + .02, z + .02)])[0]
    def draw_back(s, c, p, at):
        v = s.view(p, at); s.sway = (p.get('hx', 0), p.get('hy', 0)); D = s.drape(v, False); parts = [s.lock_shape(Q, w, q)[0] for Q, w, q in s.locks(v, False)] + [s.ball_path(q, r, b, sg) for _, q, r, b, sg in s.balls(v, False)]
        if D and abs(v.yaw) < math.radians(150): parts = [d[0] for d in D] + parts
        for P in parts: stroke(c, P, s.lw * 1.15)
        for P in parts: c.drawPath(P, paint(mix(s.hc, s.hs, .62)))
        [s.ear(c, v, sg, False) for sg in (1, -1) if s.h.get('style') != 'veil']
    def skin_path(s, v):
        F = poly(s.skull.outline(v))
        if s.nose.get('style') == 'ball':
            q, r = s.nose_ball(v); return merge(F, disc(*q, r, 40)) if v.cy > -.3 and abs(v.sy) > .2 else F
        Q, W = s.nose_shape(v)
        if v.cy > -.45 and abs(v.sy) > .2: F = merge(F, poly(curve_(np.vstack([Q, [s.at_(v, (0, .15, .30))]]))))
        return F
    def at_(s, v, p): return v([p])[0][0]
    def draw(s, c, p, at, neck=None):
        v = s.view(p, at); s.sway = (p.get('hx', 0), p.get('hy', 0)); H = s.H; F = s.skin_path(v); stroke(c, F, s.lw * 1.1); c.drawPath(F, paint(s.skin)); s.shade(c, F, s.sh, .10, .075, .8)
        hair = s.h.get('style') != 'none'; veil = s.h.get('style') == 'veil'
        if veil: capP, win = s.veil(v, at)
        elif hair:
            cap, hl = s.shell.cap(s.line, v); capP = poly(cap)
            if s.h.get('line') == 'bald': capP = cut(capP, poly(s.shell.cap(lambda t: -.36 - .10 * math.cos(t) + .045 * math.sin(t * 11), v, .03)[0]), .014 * H * H)
            if s.h.get('curls'): capP = s.curl(capP, cap)
            shp = [(*s.lock_shape(Q, w, q), Q, w, q) for Q, w, q in s.locks(v, True)]
            capP = merge(capP, *[d[0] for d in s.drape(v, True) or []])
            mass = merge(capP, *[o[0] for o in shp])
        if hair: S = skia.Path(capP if veil else mass); S.offset(.02 * H, .085 * H); c.save(); c.clipPath(F, True); c.drawPath(S, paint(s.sh, .9)); c.restore()
        c.save(); c.clipPath(F, True); s.beard(c, v); s.features(c, p, v, F); c.restore(); s.eye.get('style') == 'dot' and s.dot_eyes(c, p, v); s.nose_ink(c, v); s.moustache(c, v, p)
        if neck and v.cy < -.45: neck()                                                # from behind, the neck stands in front of the chin
        if veil:
            stroke(c, capP, s.lw * 1.1); c.drawPath(capP, paint(s.hc)); s.gloss(c, v, capP); c.save(); c.clipPath(capP, True)
            for q in ([(-70, .95), (-30, 1.22), (20, 1.20), (62, .92)], [(-88, 1.12), (-40, 1.46), (24, 1.42), (80, 1.02)], [(100, .5), (120, .95), (150, 1.25)], [(-100, .5), (-120, .95), (-150, 1.25)], [(172, .4), (176, .9), (168, 1.3)]):
                Q, vis = s.cowl.draw_on([(math.radians(a), y) for a, y in q], v); vis > .7 and ink(c, Q, s.lw * .75, LINE, .65, (.4, .5))
            c.restore()
        elif hair:
            stroke(c, mass, s.lw * 1.1); c.drawPath(mass, paint(s.hc)); s.gloss(c, v, mass)
            for d in s.drape(v, True) or []:
                if s.h['long'].get('strands', 1): c.save(); c.clipPath(d[0], True); K = np.linspace(0, len(d[1]) - 1, 8).astype(int)[1:-1]; [ink(c, np.array([lerp(d[3][k], d[2][k], .3), d[2][k], lerp(d[2][k], d[1][k], .8)]), s.lw * .6, LINE, .55, (.5, .5)) for k in K]; c.restore()
            for P, L_, Q, w, q in shp: s.lock_ink(c, Q, w, q, L_)
            for _, q, r, b, sg in s.balls(v, True):
                P = s.ball_path(q, r, b, sg); stroke(c, P, s.lw * 1.1); bc = b.get('color', s.hc); c.drawPath(P, paint(bc)); s.shade(c, P, mix(bc, '#0c0610', .4), .10, .09, .8); S = skia.Path(P); S.offset(.05 * H, .05 * H); c.save(); c.clipPath(P, True); minus(c, P, S, paint(mix(bc, '#e0b080', .3), .8)); c.restore(); o = v([(0, -.45, -.1)])[0][0]
                for k in range(4): a = math.atan2(*(o - q)[::-1]) + (k - 1.5) * .5; ink(c, [q + r * .85 * V(math.cos(a), math.sin(a)), q + r * .42 * V(math.cos(a + .12), math.sin(a + .12))], s.lw * .6, LINE, .6, (.2, .7))
                if b.get('tie'): t = lerp(q, o, r / max(1, math.hypot(*(o - q)))); c.drawCircle(*map(float, t), .10 * H, paint(LINE)); c.drawCircle(*map(float, t), .075 * H, paint(b['tie']))
        if not veil: [s.ear(c, v, sg, True) for sg in (1, -1)]
        if s.d.get('glasses') and v.cy > -.3: s.glasses(c, v, F)
    def moustache(s, c, v, p):
        m = s.d.get('moustache')
        if not m or v.cy < -.2: return
        if m.get('style') == 'horseshoe':
            y = s.mouth['y'] - .17; sm = p.get('smile', 0); o = .30 * p.get('open', 0); w = m.get('w', 1); R_ = [(0, y - .05), (.22 * w, y - .07), (.44 * w, y + .02 - .03 * sm), (.55 * w, y + .20 + o * .5), (.55 * w, y + .44 + o), (.42 * w, y + .46 + o), (.40 * w, y + .20 + o * .5), (.24 * w, y + .09), (0, y + .06)]; Q, vis = s.skull.draw_on(R_ + [(-a, q) for a, q in R_[-2:0:-1]], v, .03)
            if vis > .1: P = poly(curve_(Q)); stroke(c, P, s.lw * .8); c.drawPath(P, paint(m['color'])); s.shade(c, P, mix(m['color'], '#3a1a10', .35), .03, .04, .8)
            return
        w = m.get('w', 1); y = s.mouth['y'] - .10; dy = -.05 * p.get('smile', 0); g = .05; Q, vis = s.skull.draw_on([(0, y - .07), (.16 * w, y - .09), (.36 * w, y + .01), (.52 * w, y + .12 + dy), (.34 * w, y + .13), (.14 * w, y + .09), (0, y + .05), (-.14 * w, y + .09), (-.34 * w, y + .13), (-.52 * w, y + .12 + dy), (-.36 * w, y + .01), (-.16 * w, y - .09)], v, g)
        if vis > .1: P = poly(curve_(Q)); stroke(c, P, s.lw * .8); c.drawPath(P, paint(m['color'])); s.shade(c, P, mix(m['color'], '#3a2a3a', .3), .03, .05, .8)
    def curl(s, P, cap):
        C = np.asarray(cap); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C, axis=0).T))]); n = max(6, int(d[-1] / (.24 * s.H)))
        return merge(P, *[disc(np.interp(d[-1] * (i + .5) / n, d, C[:, 0]), np.interp(d[-1] * (i + .5) / n, d, C[:, 1]), .155 * s.H * (1 + .15 * math.sin(i * 2.3))) for i in range(n)])
    def gloss(s, c, v, P):
        c.save(); c.clipPath(P, True); H = s.H; S = skia.Path(P); S.offset(-.15 * H, -.05 * H); minus(c, P, S, paint(s.hs, .75)); S = skia.Path(P); S.offset(.075 * H, .06 * H); minus(c, P, S, paint(s.hl, .75))
        if s.h.get('style') == 'veil':
            for a, y0, y1 in ((72, -.80, .4), (118, -.7, .5)):
                for sg in (1, -1):
                    Q, vis = s.shell.draw_on([(math.radians(a) * sg, y) for y in np.linspace(y0, y1, 5)], v); vis > .8 and ink(c, Q, s.lw * .7, LINE, .55, (.5, .5))
        elif not s.h.get('curls'):
            for a in s.h.get('part', (-62, -28, 12, 46, 88, 128, 168, -100, -140)):
                a = math.radians(a); y1 = s.line(a) - .10; Q, vis = s.shell.draw_on([(a * .72, -.92), (a * .88, lerp(-.9, y1, .5)), (a, y1)], v, .0); vis > .9 and y1 > -.75 and ink(c, Q, s.lw * .6, LINE, .55, (.6, .5))
        else:
            r = np.random.default_rng(4)
            for _ in range(26):
                a, y = r.uniform(-PI, PI), r.uniform(-.85, .3)
                if y < s.line(a) - .12: Q, vis = s.shell.draw_on([(a - .13, y), (a - .05, y - .09), (a + .08, y - .05), (a + .07, y + .05)], v); vis > .9 and ink(c, Q, s.lw * .6, LINE, .6, (.4, .4))
        c.restore()
    def beard(s, c, v):
        b = s.d.get('beard')
        if not b: return
        f = knots(b['line']); C, _ = s.skull.cap(f, v, .015, below=True); P = poly(C); bc = b.get('color', s.hc); c.drawPath(P, paint(bc, b.get('a', 1))); b.get('a', 1) > .9 and s.shade(c, P, mix(bc, '#0c0610', .35), .10, .10, .7)
    def spot(s, v, a, y, grow=0.0):
        """Where a feature sits. Past the edge it keeps sliding outward, so it leaves round the corner instead of vanishing."""
        q = v(s.skull.at(a, y, grow))[0][0]; r = float(s.skull.rel(a, np.array(y), v)); x = max(0, abs(r) - math.radians(74)); k = v.k * x * .85 * (1 if r > 0 else -1); u = np.array([v.r[0], v.r[1]]); return q + u * k, r
    def features(s, c, p, v, F):
        if v.cy < -.55: return
        H = s.H; e, lw = s.eye, s.lw; g = lambda k, d=0.0: p.get(k, d)
        for sg in (1, -1):                                                          # cheeks
            q, r = s.spot(v, sg * .62, .36)
            if abs(r) < 1.9 and s.d.get('cheek', 1): R_ = .34 * H; B = skia.Color(196, 62, 58); a = .20 + .42 * g('blush') + s.d.get('rosy', 0); c.save(); c.translate(*map(float, q)); c.scale(max(.35, math.cos(min(abs(r), 1.4))), 1); c.drawCircle(0, 0, R_, skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0), R_, [skia.Color(196, 62, 58, int(255 * min(a, .8))), skia.Color(196, 62, 58, int(130 * min(a, .8))), skia.Color(196, 62, 58, 0)], [0, .5, 1]))); c.restore()
        s.mouth_(c, p, v)
        if e.get('style') == 'dot': return
        for sg in (1, -1):
            q, r = s.spot(v, sg * e['gap'], e['y']); 
            if abs(r) > 2.1: continue
            k = .40 + .60 * max(0.0, math.cos(r)); ew, eh = .178 * e['size'] * k, .285 * e['size'] * e['tall']; X = lambda x, y: v.flat((np.stack([x * ew, y * eh], 1))) - v.flat(np.zeros((1, 2))) + q; t = np.linspace(-1, 1, 25); lid, low = g('lid') + .07, g('low'); wide = -min(lid, 0); L_ = clamp(lid)
            U = -(1 - np.abs(t) ** 2.3) ** .55 * (1 + wide * .16); D = (1 - np.abs(t) ** 2.5) ** .60 * .94; D2 = D * (1 - .62 * low) - .0; U2 = U + (D2 * .92 - U) * L_ * .985; tilt = e.get('slant', 0) * t * sg * -.12; u, l = X(t, U2 + tilt), X(t, D2 + tilt)
            if L_ < .94:
                W = poly(np.vstack([u, l[::-1]])); c.save(); c.clipPath(W, True); c.drawPath(W, paint('#efe6dc')); a = np.linspace(0, 2 * PI, 30, endpoint=False); gx, gy = clamp(g('gx') * v.cy ** 0 * 1.0, -1, 1), clamp(g('gy'), -1, 1); ix, iy = .52 * gx, .30 * gy + .02; iw, ih = .44 / (k ** .45) , .62; ci = lambda sx, sy, dx=0, dy=0: poly(X(ix + dx + np.cos(a) * iw * sx, iy + dy + np.sin(a) * ih * sy))
                c.drawPath(ci(1, 1), paint(LINE)); c.drawPath(ci(.86, .91), paint(e['color'])); c.save(); c.clipPath(ci(.86, .91), True); c.drawPath(ci(.9, .55, 0, .36), paint(e['glow'])); c.restore(); c.drawPath(ci(.52, .60, 0, -.03), paint('#120a0b')); S = skia.Path(W); S.offset(0, .075 * H * e['size']); minus(c, W, S, paint('#4a2a35', .28)); c.drawPath(ci(.27, .22, -.13, -.27), paint('#ffffff')); c.drawPath(ci(.13, .10, .15, .26), paint('#ffffff', .7)); c.restore(); ink(c, l, lw * .5, LINE, .8, (.3, .3), dense=True)
            elif 1: pass
            ink(c, u, lw * (1.25 + .35 * e['lash']), LINE, 1, (.14, .14), .4, dense=True)
            if L_ > .15: ink(c, X(t, U + tilt - .03), lw * .5, s.sh, clamp(L_ * 1.3), (.35, .35), dense=True)
            if e['lash']:
                for j, (dx, dy) in enumerate(((.42, -.10), (.36, -.30), (.24, -.42))): i = 12 + sg * (11 - 3 * j); i = max(0, min(24, i)); q0 = u[i]; tip = q0 + X(np.array([sg * dx * 1.0]), np.array([dy * (1 - 1.7 * L_)]))[0] - q; ink(c, [q0, lerp(q0, tip, .5) + V(0, .012 * H), tip], lw * 1.05, LINE, 1, (0, .8), .1)
            if low > .3: ink(c, X(t * .7, .16 + D * 1.0 * (1 - .25 * low)), lw * .45, s.sh, clamp(low - .2), (.4, .4), dense=True)
            # brow
            bq, br = s.spot(v, sg * (e['gap'] + .02), e['y'] - .40 - .02 * s.brow['y'] * 10); kb = .34 + .66 * max(0.0, math.cos(br)); B = s.brow; by = -.11 * g('brow'); T = np.linspace(-1, 1, 13); inner = -sg * T; rise = -.055 * B['arch'] * (1 - T ** 2) + by - .055 * g('sad') * inner + .085 * g('anger') * inner + .035 * inner * .3; Y = lambda x, y: v.flat(np.stack([x * .23 * kb * e['size'], y], 1)) - v.flat(np.zeros((1, 2))) + bq; th = .052 * B['w'] * np.interp(inner, [-1, -.2, .7, 1], [.15, .8, 1, .8]); c.drawPath(poly(np.vstack([Y(T, rise - th), Y(T, rise + th)[::-1]])), paint(s.brow.get('color', mix(s.hc, '#0c0608', .45))))
    def dot_eyes(s, c, p, v):
        """Prime-time cartoon eyes: a white ball, an even outline, a dot for a pupil, and a skin-coloured lid."""
        if v.cy < -.45: return
        H, e, lw = s.H, s.eye, s.lw; g = lambda k: p.get(k, 0.0); a = np.linspace(0, 2 * PI, 44, endpoint=False)
        for sg in ((1, -1) if v.sy > 0 else (-1, 1)):
            r0 = float(s.skull.rel(sg * e['gap'], np.array(e['y']), v)); a0 = sg * e['gap'] - math.copysign(max(0, abs(r0) - 1.22), r0); q = v(s.skull.at(a0, e['y'], .02))[0][0]; r = abs(r0); k = (.72 + .28 * max(0, math.cos(r))) * smooth(clamp((1.78 - r) / .50))     # the far eye stops at the edge of the face and narrows away
            if k < .06: continue
            R_ = .215 * e['size'] * (1 + .10 * max(0, -g('lid'))); X = lambda x, y: v.flat(np.stack([np.asarray(x) * R_ * k, np.asarray(y) * R_ * e['tall']], 1)) - v.flat(np.zeros((1, 2))) + q; ball = poly(X(np.cos(a), np.sin(a))); stroke(c, ball, lw * .85); c.drawPath(ball, paint('#fdfbf5')); c.save(); c.clipPath(ball, True)
            S = skia.Path(ball); S.offset(-.03 * H, -.02 * H); minus(c, ball, S, paint('#8d86a8', .30)); gx, gy = clamp(g('gx'), -1, 1), clamp(g('gy'), -1, 1); pr = .25 / e['size']; pq = X([.10 * -sg * (1 - abs(v.sy)) + .56 * gx], [.50 * gy])[0]; c.save(); c.translate(*map(float, pq)); c.scale(max(k, .5), 1); c.drawCircle(0, 0, pr * R_, paint('#0d0a0c')); c.restore()
            L_, lo = clamp(max(g('lid'), 0) + e.get('heavy', 0) * (1 - clamp(-2 * g('lid'))) + (g('wink') if (sg > 0) == (v.sy < 0) else 0)), clamp(g('low') * .5); t = np.linspace(-1.15, 1.15, 15); cl = mix(s.skin, s.sh, .32)
            if L_ > .02: y = -1 + 1.72 * L_ + (.22 * (L_ - .45)) * (1 - t ** 2) + e.get('slant', 0) * t * sg - .22 * g('anger') * -t * sg * -1; E = X(t, y); c.drawPath(poly(np.vstack([E, X([1.3, -1.3], [-1.4, -1.4])])), paint(cl)); ink(c, E, lw * .9, LINE, 1, (0, 0), dense=True)
            if lo > .02: y = 1 - .95 * lo - .30 * lo * (1 - t ** 2); E = X(t, y); c.drawPath(poly(np.vstack([E, X([1.3, -1.3], [1.4, 1.4])])), paint(cl)); ink(c, E, lw * .75, LINE, 1, (0, 0), dense=True)
            c.restore()
            if e['lash']: [ink(c, [X([sg * math.cos(b)], [-math.sin(b)])[0], X([sg * 1.42 * math.cos(b)], [-1.34 * math.sin(b)])[0]], lw, LINE, 1, (0, .8)) for b in (.45, .85)]
            if e.get('bag'): ink(c, X([-.62, 0, .62], [1.18, 1.36, 1.18]), lw * .55, s.sh, 1, (.4, .4))
            b = s.brow; T = np.linspace(-1, 1, 9); inner = -sg * T; y = -1.62 - .55 * g('brow') - .28 * b['arch'] * (1 - T ** 2) - .30 * g('sad') * inner + .42 * g('anger') * inner + .55 * L_ * .4 - b['y']; y = y - (.45 * g('cock') if sg > 0 else 0); ink(c, X(T * .92, y), .085 * b['w'] * H, b.get('color', mix(s.hc, '#0c0608', .45)), 1, (.35, .35), .45, dense=True)
    def mouth_(s, c, p, v):
        m = s.mouth; g = lambda k: p.get(k, 0.0); o, sm = clamp(g('open'), 0, 1), g('smile'); hw = .34 * m['width'] * (1 + .10 * max(sm, 0) + .18 * g('wide') - .22 * o * (sm < .2)); t = np.linspace(-1, 1, 19); y = m['y'] * s.L ** .5; up = y - .085 * sm * np.abs(t) ** 1.8 + .030 * sm - .03 * o * (1 - t ** 2) + .012 * np.cos(t * PI) * (1 if m['lip'] else 0); prof = (1 - np.abs(t) ** 2.4) ** .8; lo = up + (.36 * o) * prof; th = t * hw
        if abs(float(s.skull.rel(0.0, np.array(y), v))) > 1.75: return
        on = lambda Y: s.skull.draw_on(np.stack([th, Y], 1), v)[0]; U, L = on(up), on(lo); lw = s.lw * (.35 + .65 * clamp(1.5 * np.ptp(U[:, 0]) / (2 * hw * s.H)))
        if m['lip']: P = poly(np.vstack([on(up - .055 * m['lip'] * prof), on(lo + .075 * m['lip'] * prof)[::-1]])); c.drawPath(P, paint(m.get('color', '#8c3032'))); ink(c, on(lo + .075 * m['lip'] * prof)[3:-3], lw * .5, LINE, .8, (.4, .4), dense=True)
        if o > .03: P = poly(np.vstack([U, L[::-1]])); c.save(); c.clipPath(P, True); c.drawPath(P, paint('#43151a')); T = skia.Path(poly(np.vstack([U, on(up + m.get('teeth', .085) * clamp(o * 3) * prof ** (.45 if m.get('teeth') else 1))[::-1]]))); c.drawPath(poly(np.vstack([on(lo - .13 * o * prof ** 2), L[::-1]])), paint('#b9544f')); c.drawPath(T, paint('#fbf7ee')); m.get('teeth') and ink(c, on(up + m['teeth'] * clamp(o * 3) * prof ** .45), lw * .6, LINE, .9, (0, 0), dense=True); c.drawPath(poly(np.vstack([on(lo - .13 * o * prof ** 2), L[::-1]])), paint('#b9544f')); c.restore(); ink(c, L, lw * .8, LINE, 1, (.12, .12), dense=True)
        ink(c, U, lw * .95, LINE, 1, (.18, .18), .3, dense=True)
        if abs(sm) > .25:
            for sg in (1, -1):
                Q, vis = s.skull.draw_on([(sg * hw * 1.03, up[-1] - .05), (sg * hw * 1.12, up[-1]), (sg * hw * 1.03, up[-1] + .045)], v); vis > .9 and ink(c, Q, lw * .7, LINE, clamp(abs(sm)), (.5, .5))
    def nose_ink(s, c, v):
        if v.cy < -.35: return
        if s.nose.get('style') == 'ball':
            q, r = s.nose_ball(v); a = math.atan2(.55, v.sy * 1.6); t = np.linspace(a - 1.95, a + 1.95, 34); B = poly(disc_(q, r)); c.drawPath(B, paint(s.skin)); s.d.get('nose_tint') and c.drawPath(B, paint(s.d['nose_tint'], .35)); s.shade(c, B, s.sh, .045, .045, .8); ink(c, np.stack([q[0] + r * np.cos(t), q[1] + r * np.sin(t)], 1), s.lw * .95, LINE, 1, (.12, .12), .3, dense=True); return
        Q, W = s.nose_shape(v); lw = s.lw; a = abs(v.sy); L = curve_(Q, False); tip = Q[3]; sg = 1 if v.sy >= 0 else -1; n = len(L)
        if a > .12: f = smooth((a - .12) / .25); c.save(); c.clipPath(s.skin_path(v), True); c.drawPath(poly(curve_(np.array([Q[3] + V(-sg * .02 * s.H, .01 * s.H), Q[4], Q[5], W[0 if sg < 0 else 1], lerp(W[0 if sg < 0 else 1], Q[3], .5)]))), paint(s.sh, .8 * f)); c.restore()
        if .12 < a < .93: i = int(n * lerp(.62, .22, clamp((a - .1) / .6))); ink(c, L[i:], lw * .95, LINE, 1, (.5, .25), dense=True)
        if a <= .45: f = 1 - smooth((a - .12) / .3); r = .10 * s.H * s.nose['size']; q = lerp(Q[4], Q[5], .4); f > .02 and ink(c, [q + V(-r, -r * .35), q + V(-r * .5, r * .35), q + V(r * .5, r * .35), q + V(r, -r * .35)], lw * .9, LINE, f, (.4, .4)); f > .02 and c.drawPath(poly(curve_(np.array([q + V(-r * .8, 0), q + V(0, -r * .55), q + V(r * .8, 0), q + V(0, r * .5)]))), paint(s.sh, .55 * f))
        if a > .5: w = W[1 if sg > 0 else 0]; ink(c, [w + V(sg * .05, -.07) * s.H, w + V(-sg * .015, -.01) * s.H, w + V(sg * .04, .045) * s.H], lw * .7, LINE, smooth((a - .5) / .3), (.4, .5))
    def glasses(s, c, v, F):
        G = s.d['glasses']; q = paint(G.get('color', '#2a1c1c')); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(s.lw * 1.5); C = {}
        for sg in (1, -1):
            at, r = s.spot(v, sg * (s.eye['gap'] + .01), s.eye['y'] + .02, .06)
            if abs(r) > 1.42: continue
            k = .30 + .70 * max(0, math.cos(r)); t = np.linspace(0, 2 * PI, 40, endpoint=False); n = 2.0 if G.get('shape', 'round') == 'round' else 3.6; P = poly(v.flat(np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n) * .275 * k, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n) * .29], 1)) - v.flat(np.zeros((1, 2))) + at); C[sg] = (at, k); c.drawPath(P, paint('#fff6e8', .14)); c.drawPath(P, q); side = -sg * v.sy
            if side > -.55: E = v([(sg * .90, .0, -.02)])[0][0]; o1 = lambda x: (v.flat(np.array([[x, -.05]])) - v.flat(np.zeros((1, 2))))[0]; A = at + o1(sg * .27 * k); A2 = at + o1((-1 if v.sy > 0 else 1) * .27 * k); ink(c, [A2 if side > .5 else A, E], s.lw * 1.5, G.get('color', '#2a1c1c'), taper=(0, 0))
        if len(C) == 2: a, b = C[1], C[-1]; o = lambda x: v.flat(np.array([[x, -.02]])) - v.flat(np.zeros((1, 2))); A, B = (a[0] + o(-.27 * a[1]))[0], (b[0] + o(.27 * b[1]))[0]; ink(c, [A, lerp(A, B, .5) + V(0, -.04 * s.H), B], s.lw * 1.4, G.get('color', '#2a1c1c'), taper=(0, 0))
def curve_(P, closed=True, n=9): P = np.asarray(P, float); return spline(P, closed, n)
