"""Effects laid on with a dry brush: rings of force, trails behind fast limbs, hairline bursts, spray, sweat. Everything is drawn in picture units (1280 x 720)
so it can be placed by eye over a layout. a = frames since it began, k = 0..1 through its life.
  ring   at, r [from, to], squash, turn, arc [from, to degrees], w, a        burst  at, r, n, spread [from, to]
  spray  at, n, dir, cone, speed, drag       streaks  box [x0, y0, x1, y1], n, ang      trail  points       beads  box, n     puff  at, r"""
import math
import numpy as np, skia
WHITE = (214, 224, 232)
def pen(w, a, col=WHITE, blur=0.):
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=float(max(.35, w)), StrokeCap=skia.Paint.kRound_Cap, Color=skia.Color(*col, int(255 * max(0, min(1, a)))))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def line(c, P, p):
    q = skia.Path(); q.moveTo(*map(float, P[0])); [q.lineTo(*map(float, x)) for x in P[1:]]; c.drawPath(q, p)
def hairs(c, P, w, a, seed, dry=.45, taper=(.3, .3), col=WHITE, body=.30):
    """One stroke of a brush that is running out of paint. P: its path, w: half its width."""
    P = np.asarray(P, float); n = len(P); d = np.gradient(P, axis=0); N = np.stack([-d[:, 1], d[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; u = np.linspace(0, 1, n); T = np.minimum(1, np.minimum((u + .02) / max(1e-3, taper[0]), (1.02 - u) / max(1e-3, taper[1]))) ** .7; r = np.random.RandomState(seed)
    if body: q = np.vstack([P + N * (w * .8 * T)[:, None], (P - N * (w * .8 * T)[:, None])[::-1]]); pa = skia.Path.Polygon([skia.Point(*map(float, x)) for x in q], True); c.drawPath(pa, skia.Paint(AntiAlias=True, Color=skia.Color(*col, int(255 * min(1, a * body))), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(.6, w * .22))))
    m = int(min(46, 6 + w * 1.6)); ph = r.uniform(0, 9, (m, 3))
    for i in range(m):
        o = (i + r.uniform(-.4, .4)) / (m - 1) * 2 - 1; wet = np.sin(u * 7 + ph[i, 0]) * .5 + np.sin(u * 17 + ph[i, 1]) * .3 + np.sin(u * 41 + ph[i, 2]) * .2; on = wet > -1 + dry * (1.15 + .75 * abs(o)); Q = P + N * (o * w * T)[:, None]; s = 0
        while s < n:
            if not on[s]: s += 1; continue
            e = s
            while e < n and on[e]: e += 1
            if e - s > 2: line(c, Q[s:e], pen(w / m * r.uniform(1.2, 3.0), a * r.uniform(.45, 1), col))
            s = e
def ring(c, e, a, k):
    r0, r1 = e.get('r', [20, 200]); g = 1 - (1 - k) ** e.get('snap', 2.6); R = r0 + (r1 - r0) * g; al = e.get('a', .8) * (1 - k) ** e.get('fade', 1.2) * min(1, .4 + a / 2); a0, a1 = e.get('arc', [0, 360]); t = np.radians(np.linspace(a0, a1, 140)); sq = e.get('squash', 1.); tn = math.radians(e.get('turn', 0)); rnd = np.random.RandomState(e.get('seed', 3)); f1, f2 = rnd.uniform(0, 6, 2); rr = R * (1 + .018 * np.sin(t * 3 + f1) + .010 * np.sin(t * 7 + f2)); x, y = rr * np.cos(t) * sq, rr * np.sin(t); P = np.stack([x * math.cos(tn) - y * math.sin(tn), x * math.sin(tn) + y * math.cos(tn)], 1) + np.array(e['at'], float); full = a1 - a0 >= 359
    hairs(c, P, e.get('w', 14) * (.55 + .7 * g) * .5, al, e.get('seed', 3), e.get('dry', .45), (.004, .004) if full else (.35, .35), body=e.get('body', .42))
    if e.get('spokes'):
        for i in range(e['spokes']): q = rnd.uniform(0, 6.28); s0 = rnd.uniform(.12, .55); s1 = s0 + rnd.uniform(.1, .42); d = np.array([math.cos(q), math.sin(q)]); line(c, [np.array(e['at']) + d * R * s0, np.array(e['at']) + d * R * s1], pen(rnd.uniform(.5, 1.6), al * rnd.uniform(.3, .9)))
def burst(c, e, a, k):
    r = np.random.RandomState(e.get('seed', 5)); at = np.array(e['at'], float); R = e.get('r', 120); lo, hi = e.get('spread', [0, 360]); al = e.get('a', .95) * (1 - k) ** .8; g = 1 - (1 - min(1, (a + 1) / 3)) ** 2
    for i in range(e.get('n', 46)): q = math.radians(r.uniform(lo, hi)); L = R * r.uniform(.35, 1) ** 1.2; s1 = L * g * (1 + .25 * k); s0 = s1 * (r.uniform(.25, .6) + .35 * k); d = np.array([math.cos(q), math.sin(q)]); b = d * s1 + np.array([0, 22 * k * k]); P = [at + d * s0, at + (d * s0 + b) / 2 + np.array([-d[1], d[0]]) * r.uniform(-3, 3), at + b]; line(c, P, pen(r.uniform(.6, 2.2) * (1 - .6 * k), al * r.uniform(.4, 1)))
def spray(c, e, a, k):
    r = np.random.RandomState(e.get('seed', 7)); n = e.get('n', 40); at = np.array(e['at'], float); q = np.radians(e.get('dir', 0) + r.normal(0, e.get('cone', 40), n)); v = e.get('speed', 22) * r.uniform(.25, 1.1, n); dr = e.get('drag', .90); G = e.get('g', .55); pos = lambda t: at + np.stack([np.cos(q), np.sin(q)], 1) * (v * (1 - dr ** t) / (1 - dr))[:, None] + np.array([0, G * t * t * .5]) + r0 ; r0 = r.normal(0, e.get('size', 8), (n, 2)); A, B = pos(a + .5), pos(max(0, a - .6)); al = e.get('a', .9) * min(1, (1 - k) * 2)
    for i in range(n): w = r.uniform(.8, 2.6) * e.get('fat', 1); line(c, [B[i], A[i] + 1e-2], pen(w, al * r.uniform(.5, 1)))
def streaks(c, e, a, k):
    r = np.random.RandomState(e.get('seed', 9) + a // 2); x0, y0, x1, y1 = e['box']; g = math.radians(e.get('ang', 0)); d = np.array([math.cos(g), math.sin(g)]); al = e.get('a', .8) * (1 - k) ** .8
    for i in range(e.get('n', 9)): p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)]); L = e.get('len', 110) * r.uniform(.3, 1); hairs(c, p + d * np.linspace(-L / 2, L / 2, 14)[:, None], e.get('w', 5) * r.uniform(.3, 1), al * r.uniform(.4, 1), r.randint(999), .5, (.5, .3))
def trail(c, e, a, k): hairs(c, spline(np.array(e['points'], float)), e.get('w', 26), e.get('a', .55) * (1 - k) ** 1.2, e.get('seed', 11), .35 + .5 * k, (.7, .12), body=.30)
def spline(P, m=16):
    n = len(P); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(n - 1): a, b, c_, d = Q[i:i + 4]; t = np.linspace(0, 1, m, endpoint=i == n - 2)[:, None]; out.append(.5 * (2 * b + (c_ - a) * t + (2 * a - 5 * b + 4 * c_ - d) * t * t + (3 * b - a - 3 * c_ + d) * t ** 3))
    return np.vstack(out)
def beads(c, e, a, k):
    """Drops of sweat hanging in slow time: a dark rim, a lit edge, one small highlight."""
    r = np.random.RandomState(e.get('seed', 13)); x0, y0, x1, y1 = e['box']; fd = min(1, a / 3, (1 - k) * 5); o = np.array(e.get('from', [(x0 + x1) / 2, (y0 + y1) / 2]), float); go = 1 - .9 ** (a + 1)
    for i in range(e.get('n', 26)):
        P = np.array([r.uniform(x0, x1), r.uniform(y0, y1)]); p = o + (P - o) * (.35 + .65 * go) + np.array([0, .012 * a * a * r.uniform(.2, 1) * .3]); s = r.uniform(1.0, 4.2) * e.get('size', 1); c.save(); c.translate(*map(float, p)); c.rotate(float(r.uniform(0, 180))); c.scale(1, float(r.uniform(.6, .95))); c.drawCircle(0, 0, s, skia.Paint(AntiAlias=True, Color=skia.Color(150, 165, 178, int(80 * fd)))); c.drawArc(skia.Rect.MakeLTRB(-s, -s, s, s), 150, 190, False, pen(s * .30, .9 * fd, (238, 244, 250))); c.drawCircle(-s * .3, -s * .35, s * .22, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, int(240 * fd)))); c.restore()
def puff(c, e, a, k):
    r = np.random.RandomState(e.get('seed', 15)); at = np.array(e['at'], float); R = e.get('r', 60)
    for i in range(e.get('n', 14)): q = r.uniform(-math.pi, 0); d = np.array([math.cos(q) * 1.9, math.sin(q) * .55]); p = at + d * R * (.3 + (1 - (1 - k) ** 2) * r.uniform(.4, 1)); c.drawCircle(*map(float, p), float(R * r.uniform(.2, .42) * (.6 + .8 * k)), skia.Paint(AntiAlias=True, Color=skia.Color(176, 188, 200, int(70 * e.get('a', 1) * (1 - k) ** 1.4)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, R * .13)))
KINDS = dict(ring=ring, burst=burst, spray=spray, streaks=streaks, trail=trail, beads=beads, puff=puff)
