"""A suburban driveway and an open garage where a band clearly rehearses. Drawn live in perspective, so it stays sharp at any zoom."""
import math, random, skia
import numpy as np
from .geom import V, lerp, clamp
from .draw import paint, poly, ink, col, mix
from .cel import stroke
from .play import persp, ground, prop_x, EYE
from .talk import camera
from .solid import minus
PLATES = {}; LN = '#33242e'; LINE_K = 1.0                                             # LINE_K thins the set's lines to match the cast
def build(name): raise KeyError(name)
class Eye:
    """Puts a point of the world (right, up is negative, toward us) on the picture for a camera standing at cx."""
    def __init__(s, c, cx): s.c, s.cx = c, cx
    def __call__(s, x, y, z): k = persp(z); return V(s.cx + (x - s.cx) * k, y * k + ground(z))
    def face(s, pts, fill, w=.05, ln=LN): P = poly([s(*p) for p in pts]); s.c.drawPath(P, fill if isinstance(fill, skia.Paint) else paint(fill)); w and stroke_line(s.c, P, w, ln); return P
    def wall(s, x0, x1, y0, y1, z, fill, w=.05): return s.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], fill, w)
    def floor(s, x0, x1, z0, z1, fill, w=0, y=0): return s.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], fill, w)
    def line(s, a, b, w=.03, color=LN, al=1): ink(s.c, [s(*a), s(*b)], w * (LINE_K if w < .06 else 1), color, al, (0, 0))
    def disc(s, x, y, z, r, fill, w=.05, sx=1): q = s(x, y, z); k = persp(z); R = skia.Rect.MakeLTRB(float(q[0] - r * k * sx), float(q[1] - r * k), float(q[0] + r * k * sx), float(q[1] + r * k)); s.c.drawOval(R, paint(fill)); w and s.c.drawOval(R, skia.Paint(Color=col(LN) if isinstance(col(LN), int) else skia.Color(51, 36, 46), Style=skia.Paint.kStroke_Style, StrokeWidth=w * LINE_K, AntiAlias=True))
    def text(s, t, x, y, z, size, color, bold=True, track=0): k = persp(z) * size; q = s(x, y, z); f = skia.Font(skia.Typeface('Futura', skia.FontStyle.Bold()), 40); c = s.c; c.save(); c.translate(*map(float, q)); c.scale(k / 40, k / 40); c.drawString(t, -f.measureText(t) / 2, 14, f, paint(color)); c.restore()
def stroke_line(c, P, w, ln): c.drawPath(P, skia.Paint(Color=skia.Color(*(int(ln[i:i + 2], 16) for i in (1, 3, 5))), Style=skia.Paint.kStroke_Style, StrokeWidth=w * LINE_K, StrokeJoin=skia.Paint.kRound_Join, AntiAlias=True))
def grad(a, b, *cs): return skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*map(float, a)), skia.Point(*map(float, b))], [col(q) for q in cs]))
def blob(c, x, y, r, sq, fill, seed, w=.05, n=11):
    q = random.Random(seed); t = np.linspace(0, 2 * math.pi, 120, endpoint=False); k = r * (1 + .10 * np.abs(np.sin(t * n / 2 + q.uniform(0, 3))) - .05); P = poly(np.stack([x + k * np.cos(t), y + k * sq * np.sin(t)], 1)); c.drawPath(P, paint(fill)); S = skia.Path(P); S.offset(-.14 * r, -.16 * r); c.save(); c.clipPath(P, True); minus(c, P, S, paint(mix(fill, '#173a3a', .35))); c.restore(); w and stroke_line(c, P, w, LN)
def backdrop(c, cx):
    e = Eye(c, cx); c.drawRect(skia.Rect(cx - 40, -30, cx + 40, 0), grad((0, -14), (0, -2), '#6fbfe6', '#a9dcf0', '#dff1ee'))
    for x, y, r in ((17, -9.6, 1.5), (24, -11, 1.9), (-26, -10, 1.7)): q = cx + (x - cx) * .5; [c.drawCircle(q + dx * r, y + dy * r, r * k, paint('#ffffff', .92)) for dx, dy, k in ((-1.1, .25, .6), (-.3, -.1, .9), (.7, .1, .7), (1.5, .32, .45))]; c.drawRect(skia.Rect(q - 1.5 * r, y + .5 * r, q + 1.9 * r, y + 1.3 * r), paint('#b7e2f1', 0))
    for i, (x, r) in enumerate(((22, 5), (31, 6), (40, 5), (52, 6))): q = e(x, -8, -50); blob(c, q[0], q[1] + 1.2, r * .62, .95, ('#5b9c5a', '#4c8c55')[i % 2], i, .035)
    e.wall(12, 60, 0, -4.6, -22, '#e9dcc2'); [e.line((x, 0, -22), (x, -4.6, -22), .03) for x in np.arange(13.2, 44, 1.2)]; [e.face([(x, -4.6, -22), (x + .6, -5.2, -22), (x + 1.2, -4.6, -22)], '#e9dcc2', .04) for x in np.arange(12, 44, 1.2)]
    e.floor(-60, 60, -22, 30, grad((0, -1.6), (0, 4), '#7fbf5c', '#66aa4d')); [ink(c, [e(x, 0, z), e(x + .1, -.35, z), e(x + .3, 0, z)], .03, '#3f7d3c', .8) for x, z in [(random.Random(i).uniform(14, 34), random.Random(i + 99).uniform(-18, 8)) for i in range(46)]]
def inside(c, cx):
    e = Eye(c, cx); L, R_, T, F, B = -10.4, 8.4, -10.2, -6, -27; c.save(); c.clipPath(poly([e(L, 0, F), e(R_, 0, F), e(R_, T, F), e(L, T, F)]), True)
    e.wall(L - 3, R_ + 3, 0, -13, B, grad(e(0, -11, B), e(0, 0, B), '#6d5a57', '#97796a')); e.face([(L, 0, F), (L, 0, B), (L, -13, B), (L, -13, F)], grad(e(L, 0, F), e(L, 0, B), '#a58674', '#6f5751')); e.face([(R_, 0, F), (R_, 0, B), (R_, -13, B), (R_, -13, F)], grad(e(R_, 0, F), e(R_, 0, B), '#8d7064', '#5d4a48')); e.floor(L, R_, F, B, grad(e(0, 0, F), e(0, 0, B), '#a99c92', '#776a68'))
    e.face([(-6.6, 0, -9), (6.6, 0, -9), (6.6, 0, -24), (-6.6, 0, -24)], '#9c3f3c', .045); e.face([(-6.0, 0, -10), (6.0, 0, -10), (6.0, 0, -23), (-6.0, 0, -23)], '#c9654a', .03); e.face([(-3.4, 0, -13), (3.4, 0, -13), (3.4, 0, -20), (-3.4, 0, -20)], '#e0a85a', .03)
    e.wall(-9.4, -2.6, -5.4, -9.8, B, '#c49a6c'); [e.disc(x, y, B, .05, '#7d5c3e', 0) for x in np.arange(-9, -2.8, .55) for y in np.arange(-9.4, -5.6, .55)]                 # pegboard
    for x, y, kind in ((-8.6, -8.9, 0), (-7.6, -8.9, 1), (-6.3, -8.9, 0), (-5.1, -8.9, 2), (-3.7, -8.9, 1)):
        if kind == 0: e.wall(x - .10, x + .10, y, y + 2.1, B, '#c0453c', .035); e.wall(x - .38, x + .38, y - .2, y + .35, B, '#8f97a3', .035)
        elif kind == 1: e.disc(x, y + .3, B, .40, '#8f97a3', .04); e.disc(x, y + .3, B, .18, '#c49a6c', .03); e.wall(x - .11, x + .11, y + .65, y + 2.3, B, '#8f97a3', .035)
        else: e.face([(x - .2, y, B), (x + .2, y, B), (x + .5, y + 2.0, B), (x - .5, y + 2.0, B)], '#d8c060', .035); e.wall(x - .22, x + .22, y - .55, y, B, '#3c6e8f', .035)
    e.wall(-.9, 3.3, -4.6, -9.8, B, '#f2e3bd'); e.wall(-.7, 3.1, -7.3, -9.6, B, '#d8483f', .03); e.text('THE', 1.2, -9.05, B, .50, '#f2e3bd'); e.text('OVERDUES', 1.2, -8.15, B, .60, '#ffffff'); e.text('LIVE! IN THE GARAGE', 1.2, -6.6, B, .27, '#33242e'); e.text('(QUIETLY)', 1.2, -5.65, B, .36, '#d8483f')
    e.wall(4.6, 9.6, -4.3, -4.6, B, '#b98a5a'); e.wall(4.6, 9.6, -7.2, -7.5, B, '#b98a5a')
    for x, w, h, y, cc in ((4.9, 1.5, 1.2, -4.6, '#c79a62'), (6.6, 1.1, 1.8, -4.6, '#7fa0b8'), (8.0, 1.4, 1.0, -4.6, '#c79a62'), (4.9, 1.0, 1.0, -7.5, '#d3a94a'), (6.2, 1.8, 1.3, -7.5, '#c79a62')): e.wall(x, x + w, y, y - h, B, cc, .04); e.line((x, y - h * .5, B), (x + w, y - h * .5, B), .02, LN, .5)
    # guitar on a stand
    x, z = -4.6, -20; e.line((x, 0, z), (x + .1, -3, z), .09); e.line((x - .8, 0, z), (x, -1.4, z), .07); e.line((x + .8, 0, z), (x, -1.4, z), .07); e.wall(x - .13, x + .17, -3.4, -6.9, z, '#6a4128', .045); e.wall(x - .24, x + .28, -6.8, -7.7, z, '#2c2329', .045); e.disc(x, -1.75, z, 1.02, '#d8483f', .06); e.disc(x + .02, -2.95, z, .80, '#d8483f', .06); e.disc(x + .01, -2.35, z, .72, '#d8483f', 0); e.wall(x - .35, x + .38, -2.5, -2.75, z, '#f4efe2', .03); e.wall(x - .35, x + .38, -1.6, -1.8, z, '#2c2329', .03)
    # drums
    x, z = 3.4, -19; [e.line((x + dx, 0, z), (x + dx * .82, -5.5 + (dx < 0) * .5, z), .08) for dx in (-3.1, 3.2)]
    for dx, y, r in ((-2.6, -5.1, 1.35), (2.7, -5.6, 1.5)): e.disc(x + dx, y, z, r, '#e2b53e', .05, 1); q = e(x + dx, y, z)
    c.save(); c.restore(); e.wall(x - 1.75, x - .25, -3.6, -4.9, z, '#3f86a8', .05); e.wall(x + .25, x + 1.75, -3.6, -4.9, z, '#3f86a8', .05); [e.wall(a, a + 1.5, -4.75, -4.95, z, '#d9dde0', .035) for a in (x - 1.75, x + .25)]; e.wall(x + 1.9, x + 3.7, 0 - .5, -2.5, z, '#3f86a8', .05); e.wall(x + 1.9, x + 3.7, -2.3, -2.55, z, '#d9dde0', .035)
    e.disc(x, -1.95, z, 1.95, '#2c6785', .06); e.disc(x, -1.95, z, 1.62, '#f7f0dc', .045); e.text('THE', x, -2.7, z, .42, '#33242e'); e.text('OVERDUES', x, -2.0, z, .50, '#d8483f')
    e.line((-1.4, 0, -15), (-1.4, -6.1, -15), .08); e.line((-2.1, 0, -15), (-.7, 0, -15), .11); e.line((-1.4, -6.1, -15), (-.6, -6.6, -15), .07); e.disc(-.45, -6.7, -15, .24, '#8f97a3', .045)
    c.drawRect(skia.Rect(cx - 30, -14, cx + 30, 2), grad((0, -9.2), (0, .0), '#1c1230', '#1c1230', '#1c1230') if 0 else skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, -9.3), skia.Point(0, -.4)], [col('#1c1236', .46), col('#1c1236', .06)]))); c.restore()
def front(c, cx):
    e = Eye(c, cx); z = -6; L, R_, T = -10.4, 8.4, -10.2
    for x0, x1, y1 in ((-46, L, -20), (R_, 12.4, -20)): e.wall(x0, x1, 0, y1, z, '#f0dca4', .05); [e.line((x0, y, z), (x1, y, z), .028, '#b8955c', .9) for y in np.arange(-.9, y1, -.9)]
    e.wall(L, R_, T, -20, z, '#f0dca4', .0); [e.line((L, y, z), (R_, y, z), .028, '#b8955c', .9) for y in np.arange(-10.8, -20, -.9)]
    e.wall(L, R_, T + .75, T, z, '#e8e4dc', .05); [e.line((x, T + .75, z), (x, T, z), .03) for x in np.arange(L + 2.7, R_, 2.7)]; e.wall(L - .7, L, 0, T - .7, z, '#fbf8f0', .05); e.wall(R_, R_ + .7, 0, T - .7, z, '#fbf8f0', .05); e.wall(L - .7, R_ + .7, T, T - .7, z, '#fbf8f0', .05); e.wall(12.0, 12.5, 0, -20, z, '#fbf8f0', .05)
    e.wall(10.0, 10.9, -7.0, -8.4, z, '#ffe9a0', .05); e.wall(9.9, 11.0, -8.4, -8.7, z, '#33333f', .04); e.text('412', 10.45, -5.6, z, .62, '#33242e')
    for x in (-17, -27, -37):                                                             # the long side of the house
        e.wall(x - 2.1, x + 2.1, -4.1, -8.9, z, '#fbf8f0', .05); e.wall(x - 1.75, x + 1.75, -4.45, -8.55, z, '#8fb9cc', .04); e.face([(x - 1.75, -4.45, z), (x - .5, -4.45, z), (x + .9, -8.55, z), (x - .3, -8.55, z)], '#b4d4df', 0); e.wall(x - 1.75, x - .9, -4.45, -8.55, z, '#d9776a', .035); e.wall(x + .9, x + 1.75, -4.45, -8.55, z, '#d9776a', .035); e.line((x - 1.75, -6.5, z), (x + 1.75, -6.5, z), .05, '#fbf8f0'); e.wall(x - 2.3, x + 2.3, -3.75, -4.1, z, '#fbf8f0', .045)
        for i, (dx, r) in enumerate(((-1.5, 1.1), (.2, 1.35), (1.7, 1.0))): q = e(x + dx, -.75, z + .6); blob(c, q[0], q[1], r, .8, '#4f9a50', i + int(-x), .05)
    e.floor(-60, 13.6, z + (1.2 if 0 else 0), 30, grad((0, -.6), (0, 4), '#d6cdc2', '#c3b8ad'), 0); [e.line((-60, 0, q), (13.6, 0, q), .03, '#94877e', .9) for q in (1.5, 10)]; [e.line((q, 0, z), (q, 0, 26), .03, '#94877e', .9) for q in (-9.5, 2.2)]; e.line((13.6, 0, z), (13.6, 0, 28), .045, LN)
    p = e(-6.8, 0, 5); c.save(); c.translate(*map(float, p)); c.scale(1, .16); blob(c, 0, 0, 1.3, 1, '#a89c94', 5, 0, 7); c.restore()
    c.drawPath(poly([e(L, 0, z), e(R_, 0, z), e(R_ - .6, 0, z + 1.8), e(L - .6, 0, z + 1.8)]), paint('#5a4a62', .22))
    x, z = 10.6, -4; e.face([(x - .95, 0, z), (x + .95, 0, z), (x + 1.15, -3.3, z), (x - 1.15, -3.3, z)], '#4d7f63', .055); e.wall(x - 1.3, x + 1.3, -3.3, -3.75, z, '#5b9474', .055); e.wall(x - .35, x + .35, -3.75, -3.95, z, '#5b9474', .045); [e.line((x + d, -.3, z), (x + d * 1.15, -3.0, z), .035, LN, .6) for d in (-.5, 0, .5)]
    for i, (x, r) in enumerate(((14.6, 1.5), (16.6, 1.9), (18.9, 1.5))): q = e(x, -1.0, -5); blob(c, q[0], q[1], r, .85, '#4f9a50', i + 20, .05)
def amp(c, cx, q, f):
    x, z = prop_x(q, f), q['z']; e = Eye(c, cx); w, h, d = 1.7, 4.15, 1.5; jig = .03 * math.sin(f * 2.1) * clamp((f - q['at']) / 8); g = e(x, 0, z + .3); c.drawOval(skia.Rect.MakeLTRB(float(g[0] - 2.1), float(g[1] - .16), float(g[0] + 2.3), float(g[1] + .24)), paint('#5a4a62', .30))
    for dx, dz in ((-1.35, -d), (1.35, -d), (-1.35, 0), (1.35, 0)): e.disc(x + dx, -.17, z + dz, .17, '#3a3540', .045)
    y0, y1 = -.34, -h + jig; e.face([(x - w, y1, z), (x + w, y1, z), (x + w, y1, z - d), (x - w, y1, z - d)], '#574d5c'); s = 1 if cx > x else -1; e.face([(x + s * w, y0, z), (x + s * w, y1, z), (x + s * w, y1, z - d), (x + s * w, y0, z - d)], '#2c2532')
    P = e.wall(x - w, x + w, y0, y1, z, '#443a49', .06); e.wall(x - w + .16, x + w - .16, y1 + .16, y1 + .82, z, '#d8c9a4', .045); [e.disc(x + k, y1 + .49, z, .15, '#2c2329', .035) for k in np.linspace(-.95, 1.0, 6)]; e.disc(x - 1.3, y1 + .49, z, .08, '#e8453c', .03)
    G = e.wall(x - w + .16, x + w - .16, y0 - .16, y1 + .98, z, '#b98f56', .045); c.save(); c.clipPath(G, True); a, b = e(x - w, y1, z), e(x + w, y0, z)
    for k in np.arange(-4, 4, .17): ink(c, [V(x + k * persp(z) + (cx - x) * 0, a[1]), V(x + k + 3.6, b[1])], .022, '#8a6636', .8, (0, 0)); ink(c, [V(x + k + 3.6, a[1]), V(x + k, b[1])], .022, '#dcb980', .7, (0, 0))
    c.restore(); e.wall(x - .72, x + .72, y0 - .95, y0 - .45, z, '#2c2329', .04); e.text('BRUTE', x, y0 - .70, z, .42, '#f4efe2')
def cymbal(c, cx, q, f):
    if f < q['at']: return
    x, z, r = prop_x(q, f), q['z'], 1.15; e = Eye(c, cx); a = (x - q['x']) / r; p = e(x, -r, z); k = persp(z) * r; wob = .52 + .10 * math.sin(f * .33); g = e(x, 0, z); c.drawOval(skia.Rect.MakeLTRB(float(g[0] - .8), float(g[1] - .10), float(g[0] + .9), float(g[1] + .16)), paint('#5a4a62', .30)); c.save(); c.translate(*map(float, p)); c.rotate(5 * math.sin(f * .33)); c.scale(k * wob, k)
    c.drawCircle(-.10, 0, 1.0, paint('#7a5a1c')); c.drawCircle(0, 0, 1.05, paint(LN)); c.drawCircle(0, 0, .985, paint('#e9bd45')); [c.drawCircle(0, 0, m, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=.022, Color=skia.Color(150, 105, 30))) for m in (.42, .58, .72, .86)]
    for o in (0, math.pi): t = np.linspace(-.24, .24, 8) + a + o; c.drawPath(poly(np.vstack([[0, 0], np.stack([.96 * np.cos(t), .96 * np.sin(t)], 1)])), paint('#fff3b8', .75))
    c.drawCircle(0, 0, .27, paint(LN)); c.drawCircle(0, 0, .235, paint('#f3d070')); c.drawCircle(0, 0, .06, paint(LN)); c.restore()
class Stage:
    def __init__(s, shot, plates): from .cast import Actor; s.shot = shot; s.act = {k: Actor(a['char']) for k, a in shot['actors'].items()}
    def draw(s, c, f, P):
        W, H = s.shot['size']; q, (x, y, w) = camera(s.shot, f); z = W / w; full = skia.Rect(0, 0, W, H)
        for a, amt, n in s.shot.get('shake', []):
            if 0 <= f - a < n: k = amt * (1 - (f - a) / n) ** 2; x += k * math.sin((f - a) * 2.9); y += k * math.cos((f - a) * 3.7)
        c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-x, -y); soft = clamp((15 - w) / 6) * .05; pr = s.shot['props']
        if soft > .004: c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(soft, soft)))
        for part in (backdrop, inside, front): part(c, x)
        if soft > .004: c.restore()
        e = Eye(c, x); items = [(P[k]['z'], 'act', k) for k in s.act if k in P] + [(p['z'], n, n) for n, p in pr.items()]
        for _, kind, k in sorted(items):
            if kind != 'act': dict(amp=amp, cymbal=cymbal)[kind](c, x, pr[k], f); continue
            p = P[k]; a = s.act[k]; K = persp(p['z']) * a.k0; g = e(p['x'], 0, p['z']); lift = min(-p['feet'][u][0][1] for u in 'LR'); m = (p['feet']['L'][0] + p['feet']['R'][0]) / 2; sp = abs(p['feet']['L'][0][0] - p['feet']['R'][0][0]) / 2; u = V(g[0] + (m[0] - .25) * K, g[1] + .04 * K); r = (1.15 + sp) * K * (1 - .25 * clamp(lift))
            c.drawOval(skia.Rect.MakeLTRB(float(u[0] - r), float(u[1] - .19 * K), float(u[0] + r), float(u[1] + .19 * K)), paint('#5a4a62', .34)); a.draw(c, p, g, K)
        c.restore(); a, b = s.shot.get('fade', [0, 0]); N = s.shot['frames']; dk = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0)
        if dk > 0: c.drawRect(full, paint('#0d0608', dk * dk * (3 - 2 * dk)))
