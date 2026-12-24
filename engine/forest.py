"""The forest set, painted leaf by leaf. Each plate is built separately so they can be painted in parallel and cached."""
import math, random, skia
import numpy as np
from .geom import V, lerp, spline, tube, clamp, norm
from .draw import *
XW, YT, YB = 1500, -900, 260            # half width and vertical extent of every plate, in stage units
PLATES = dict(sky=(1.0, .05, 0), far=(1.2, .30, 3.4), mid=(1.6, .58, 1.1), big=(2.2, .86, 0), ground=(2.2, 1.0, 0), fore=(1.0, 1.45, 9))      # resolution, parallax, defocus

def dabs(c, R, x, y, w, h, colors, n, size, a=.5, ang=0.0, spread=.5):
    for _ in range(n):
        u, v = R.gauss(0, .42), R.gauss(0, .42); s = size * R.uniform(.5, 1.4); i = clamp(.5 + v * .8 + R.uniform(-.25, .25)) * (len(colors) - 1); j = min(int(i), len(colors) - 2)
        c.save(); c.translate(x + u * w, y + v * h); c.rotate(math.degrees(ang + R.gauss(0, spread))); c.drawOval(skia.Rect(-s, -s * .42, s, s * .42), paint(mix(colors[j], colors[j + 1], i - j), a)); c.restore()

def leaf(c, x, y, L, ang, color, vein=None, a=1.0, fat=.30):
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang)); p = skia.Path(); p.moveTo(-L * .5, 0); p.cubicTo(-L * .25, -L * fat, L * .22, -L * fat * .9, L * .5, 0); p.cubicTo(L * .22, L * fat * .8, -L * .25, L * fat, -L * .5, 0); c.drawPath(p, paint(color, a))
    if vein is not None: q = paint(vein, .55 * a); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(L * .045); c.drawLine(-L * .62, 0, L * .36, 0, q)
    c.restore()

def clump(c, R, x, y, r, pal, n, L, vein=True, sun=(-.55, -.8)):
    """A mass of foliage: dark heart, mid body, lit crown. Leaves are laid back to front and catch light by position."""
    for k in range(int(n * .25)): a = R.random() * 6.283; q = R.random() ** .5 * .8; c.drawCircle(x + math.cos(a) * r * q, y + math.sin(a) * r * .62 * q, r * R.uniform(.12, .26), paint(pal[0], .8))
    for i in range(n):
        t = i / n; a = R.random() * 6.283; q = R.random() ** .5; u, v = math.cos(a) * q, math.sin(a) * q; lit = clamp(.42 + .40 * (u * sun[0] + v * sun[1]) + .25 * t + R.uniform(-.18, .18)); k = lit * (len(pal) - 1); j = min(int(k), len(pal) - 2); col_ = mix(pal[j], pal[j + 1], k - j)
        leaf(c, x + u * r * 1.08, y + v * r * .68, L * R.uniform(.7, 1.3), math.atan2(v * .7 + .35, u) + R.gauss(0, .55), col_, mix(col_, pal[0], .45) if vein and lit > .35 else None)

def trunk(c, R, x, base, h, w, dark, mid, lit, detail=1.0, lean=0.0, moss=None):
    """Rounded, barked and lit from the left, flaring into roots."""
    top = V(x + lean, base - h); m = V(x + lean * .25, base - h * .5); L = [V(x - w * 1.9, base + 10), V(x - w * 1.18, base - h * .035), V(x - w * .92, base - h * .13), V(m[0] - w * .70, m[1]), V(top[0] - w * .52, top[1])]
    Rr = [V(top[0] + w * .52, top[1]), V(m[0] + w * .70, m[1]), V(x + w * .92, base - h * .13), V(x + w * 1.22, base - h * .035), V(x + w * 2.0, base + 10)]
    foot = [V(x + w * 1.0, base + 5), V(x + w * .35, base + 12), V(x - w * .3, base + 6), V(x - w * 1.0, base + 12)]; P = poly(np.vstack([spline(L, n=14), spline(Rr, n=14), spline(foot, n=5)])); c.drawPath(P, paint(mid)); c.save(); c.clipPath(P, True)
    g = [skia.Point(x - w, 0), skia.Point(x + w, 0)]; c.drawRect(skia.Rect(x - w * 3, base - h, x + w * 3, base + 30), skia.Paint(Shader=skia.GradientShader.MakeLinear(g, [col(lit, .75), col(mid, 0), col(dark, .55), col(dark, .95)], [0, .38, .72, 1])))
    for _ in range(int(95 * detail)):                                              # bark plates: a dark furrow with a lit lip
        yy = base - R.random() ** .9 * h; k = (base - yy) / h; ww = w * lerp(.98, .55, k); u = R.uniform(-.95, .95); xx = x + lean * k * k + u * ww; ln = h * R.uniform(.02, .07); wob = lambda: R.gauss(0, w * .05)
        Q = [V(xx + wob(), yy), V(xx + wob(), yy - ln * .5), V(xx + wob(), yy - ln)]; ink(c, Q, w * R.uniform(.05, .10), dark, .75, taper=(.5, .5), n=5); ink(c, [q + V(-w * .055, 1) for q in Q], w * .035, mix(mid, lit, clamp(.75 - u)), .7, taper=(.5, .5), n=5)
    for _ in range(int(3 * detail)): kx, ky = x + R.uniform(-.4, .4) * w, base - h * R.uniform(.2, .75); [c.drawOval(skia.Rect(kx - w * r, ky - w * r * 1.7, kx + w * r, ky + w * r * 1.7), paint(cc, .85)) for r, cc in ((.20, dark), (.13, mid), (.07, dark))]
    if moss:
        for _ in range(int(150 * detail)): q = R.random() ** 2.2; leaf(c, x - w * R.uniform(-.5, 1.7) * (1 - q * .55), base + 8 - q * h * .20, w * .17 * (1 - .4 * q), R.uniform(-2.2, -.9), mix(moss[0], moss[1], R.random()), a=.9)
    c.restore()
    for sg in (-1, 1):
        for k in range(2): b = V(x + sg * w * (1.2 + .3 * k), base - h * .012 + 4 * k); ink(c, [b, b + V(sg * w * .5, 5), b + V(sg * w * (1.1 + .4 * k), 9 + 3 * k)], w * .26, mix(mid, dark, .5 + .3 * sg), taper=(0, .8))
    return m, top

def branch(c, R, a, d, L, w, color, lit, pal=None, leafL=0):
    tip = a + V(math.cos(d), math.sin(d)) * L; mid = lerp(a, tip, .5) + V(0, L * .10); ink(c, [a, mid, tip], w, color, taper=(0, .9)); ink(c, [a + V(0, -w * .25), mid + V(0, -w * .22), lerp(mid, tip, .6)], w * .22, lit, .6, taper=(.1, .8))
    for k in (.45, .7): q = lerp(mid, tip, k); e = q + V(math.cos(d - .6), math.sin(d - .6)) * L * .3; ink(c, [q, lerp(q, e, .5) + V(0, 3), e], w * .4, color, taper=(0, .9)); pal and clump(c, R, *e, L * .20, pal, 36, leafL)
    if pal: clump(c, R, *tip, L * .30, pal, 70, leafL)

def grass(c, R, x0, x1, y, h, cols, n, a=1.0, sp=4):
    B = sorted((y + R.uniform(-sp, sp * 1.8), R.uniform(x0, x1)) for _ in range(n))
    for yy, x in B: k = R.gauss(0, .30); hh = h * R.uniform(.4, 1.25); cc = mix(cols[0], cols[1], R.random()); ink(c, [V(x, yy), V(x + k * hh * .3, yy - hh * .6), V(x + k * hh, yy - hh)], h * .12, cc, a, taper=(0, .95), minw=.08, n=4)

def fern(c, R, x, y, s, pal, n=7):
    for i in range(n):
        d = -math.pi / 2 + lerp(-1.15, 1.15, i / (n - 1)) + R.gauss(0, .06); L = s * R.uniform(.8, 1.1); a = V(x, y); tip = a + V(math.cos(d) * L, math.sin(d) * L * .8 + abs(math.cos(d)) * L * .22); m = lerp(a, tip, .5) + V(0, -L * .13); Q = spline([a, m, tip], n=9); cc = mix(pal[0], pal[1], clamp(.5 - .5 * math.cos(d) + R.uniform(-.2, .2)))
        ink(c, Q, s * .035, mix(cc, pal[0], .4), dense=True, taper=(0, .6))
        for j in range(2, len(Q)):
            t = norm(Q[j] - Q[j - 1]); l = s * .20 * math.sin(math.pi * (j / len(Q)) ** .7) + s * .03
            for sg in (-1, 1): e = Q[j] + (V(-t[1], t[0]) * sg + t * .55) * l * .5; leaf(c, *e, l, math.atan2(*((V(-t[1], t[0]) * sg + t * .55)[::-1])), mix(cc, '#e8f0a8', .10 if sg < 0 else 0), fat=.2)

def mushroom(c, x, y, s, cap, dots=True):
    c.drawPath(smooth_path([(x - s * .16, y), (x - s * .12, y - s * .5), (x + s * .12, y - s * .5), (x + s * .17, y)]), paint('#efe0c4')); ink(c, [(x + s * .10, y - 1), (x + s * .07, y - s * .5)], s * .08, '#b99b84', .8)
    P = smooth_path([(x - s * .5, y - s * .46), (x - s * .36, y - s * .8), (x, y - s * .95), (x + s * .36, y - s * .8), (x + s * .5, y - s * .46), (x, y - s * .38)]); c.drawPath(P, paint(cap)); c.save(); c.clipPath(P, True); S = skia.Path(P); S.offset(-s * .10, -s * .07); c.drawPath(op(P, S, '-'), paint(mix(cap, '#3a1b3c', .5)))
    if dots: [c.drawOval(skia.Rect(x + dx * s - r * s, y - dy * s - r * s * .7, x + dx * s + r * s, y - dy * s + r * s * .7), paint('#fff1dc')) for dx, dy, r in ((-.2, .72, .07), (.08, .82, .06), (.24, .62, .05), (-.02, .58, .055))]
    c.restore()

def stone(c, R, x, y, s):
    P = smooth_path([(x - s, y), (x - s * .8, y - s * .5), (x - s * .1, y - s * .72), (x + s * .7, y - s * .48), (x + s, y)]); c.drawPath(P, paint('#6f7b86')); c.save(); c.clipPath(P, True); S = skia.Path(P); S.offset(-s * .3, -s * .16); c.drawPath(op(P, S, '-'), paint('#3f4d66')); S = skia.Path(P); S.offset(s * .16, s * .15); c.drawPath(op(P, S, '-'), paint('#c3b8a4', .8))
    for _ in range(10): leaf(c, x + R.uniform(-.7, .1) * s, y - s * R.uniform(.45, .72), s * .2, R.uniform(-2, -1), '#7ea25e')
    c.restore()

def wash(c, y0, y1, color, a): c.drawRect(skia.Rect(-XW, y0, XW, y1), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [col(color, 0), col(color, a)])))

def sky(c, R):
    c.drawRect(skia.Rect(-XW, YT, XW, YB), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, YT), skia.Point(0, 0)], [col(x) for x in ('#1b2c58', '#2f5478', '#5f8f93', '#e2b98a', '#f4c98e')], [0, .35, .62, .88, 1])))
    for i in range(520): y = R.uniform(YT, 0); t = (y - YT) / -YT; dabs(c, R, R.uniform(-XW, XW), y, 130, 14, [mix('#2a4470', '#e9bd90', t ** 2.2), mix('#4b7488', '#f8dcae', t ** 2)], 3, 60, .07, 0, .1)
    for _ in range(70): c.drawCircle(R.uniform(-XW, XW), R.uniform(YT, -430), R.uniform(.7, 1.9), paint('#fff4d8', R.uniform(.3, .9)))
    glow(c, 330, -330, 620, '#ffdca0', .60, skia.BlendMode.kScreen)
def far(c, R):
    pal = ['#56808f', '#6d9a9b', '#8fb5a6', '#c0d3b0']
    for i in range(36):
        x = -XW + i * 85 + R.uniform(-30, 30); h = R.uniform(300, 480); w = R.uniform(6, 11); ink(c, [V(x, 6), V(x + R.uniform(-8, 8), -h * .5), V(x + R.uniform(-14, 14), -h)], w * 2, '#5b8390', taper=(0, .4), minw=.35)
        for _ in range(3): s = R.choice((-1, 1)); y = -h * R.uniform(.4, .85); ink(c, [V(x, y), V(x + s * 40, y - 22), V(x + s * R.uniform(70, 110), y - 60)], w * .7, '#5b8390', taper=(0, .8))
        for _ in range(6): clump(c, R, x + R.gauss(0, 60), -h * R.uniform(.82, 1.18), R.uniform(38, 66), pal, 42, 22, False)
    wash(c, -260, 40, '#f5d3a0', .80)
def mid(c, R):
    pal = ['#24505f', '#33666d', '#4d8579', '#86ab83', '#c3cd94']
    for x in (-1380, -1180, -960, -690, -480, -250, 40, 520, 700, 930, 1130, 1370):
        x += R.uniform(-25, 25); h = R.uniform(520, 680); w = R.uniform(17, 24); m, top = trunk(c, R, x, 12, h, w, '#1d4356', '#2f5c69', '#8fa88c', .35, R.uniform(-30, 30))
        for k in range(4): s = R.choice((-1, 1)); branch(c, R, lerp(m, top, R.uniform(-.1, .9)), -math.pi / 2 + s * R.uniform(.7, 1.2), R.uniform(110, 170), w * .7, '#27505f', '#86a58c', pal, 21)
        for _ in range(8): a = R.random() * 6.283; clump(c, R, top[0] + math.cos(a) * h * .24 * R.random() ** .5, top[1] + 10 + math.sin(a) * h * .15, R.uniform(52, 84), pal, 95, 23)
    for i in range(52): clump(c, R, -XW + i * 60, R.uniform(-22, -2), R.uniform(28, 48), ['#2a5663', '#3c6f6f', '#6d9b7c', '#a9c08a'], 46, 16)
    wash(c, -190, 40, '#f0cf9a', .42)
def big(c, R):
    pal = ['#173a4c', '#22525d', '#3b7467', '#7aa073', '#c9cf87']
    for x, h, w in ((-1010, 1000, 58), (452, 1040, 64), (1240, 1000, 56)):
        m, top = trunk(c, R, x, 4, h, w, '#142c44', '#2b4557', '#a08f76', 1.7, R.uniform(-20, 20), ('#3f7056', '#a5b668'))
        for y, s, L in ((-560, -1, 230), (-640, 1, 250), (-470, 1, 150), (-720, -1, 280)): branch(c, R, V(x + s * w * .45, y), -math.pi / 2 + s * 1.05, L, w * .42, '#22394f', '#8f8a78', pal, 27)
        for _ in range(9): clump(c, R, x + R.gauss(0, 210), YT + R.uniform(10, 130), R.uniform(80, 130), pal, 120, 30)
        for _ in range(5): fern(c, R, x + R.choice((-1, 1)) * R.uniform(60, 150), R.uniform(2, 10), R.uniform(46, 74), ('#1f5054', '#7ea56a'))
        for dx, s in ((-92, 21), (-72, 14), (84, 18)): mushroom(c, x + dx, 10, s, '#d8574a')
def ground(c, R):
    e = spline([(-XW, -34), (-900, -44), (-420, -30), (100, -40), (620, -28), (1100, -42), (XW, -32)], n=20); g = poly(list(e) + [(XW, YB), (-XW, YB)])
    c.drawPath(g, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -44), skia.Point(0, YB)], [col('#7ea56f'), col('#2f6660'), col('#14304a')], [0, .4, 1]))); c.save(); c.clipPath(g, True)
    for _ in range(420): y = R.uniform(-40, YB); t = (y + 40) / 300; dabs(c, R, R.uniform(-XW, XW), y, 70, 7, [mix('#a4bd7c', '#2c5f62', t), mix('#5e8f69', '#1d4452', t)], 7, 17 + 14 * t, .30, 0, .12)
    path = smooth_path([(-XW, -8), (-700, -16), (0, -10), (700, -18), (XW, -8), (XW, 62), (600, 52), (0, 66), (-650, 54), (-XW, 66)]); c.drawPath(path, paint('#c2966f', .95, blur=5)); c.save(); c.clipPath(path, True)
    for _ in range(420): y = R.gauss(24, 26); dabs(c, R, R.uniform(-XW, XW), y, 60, 5, ['#e9c491', '#b98a68', '#8f6a62'], 6, 15, .30, 0, .08)
    for y in (12, 40):                                                             # worn cart ruts
        ink(c, [(x, y + 4 * math.sin(x * .006 + y)) for x in range(-XW, XW + 1, 100)], 12, '#8a6560', .30, taper=(0, 0))
    for _ in range(230): x, y = R.uniform(-XW, XW), R.uniform(-6, 60); s = R.uniform(1.4, 7) * (.6 + y / 90); c.drawOval(skia.Rect(x - s, y - s * .35, x + s * 1.1, y + s * .5), paint('#76565a', .75)); c.drawOval(skia.Rect(x - s, y - s * .5, x + s * .8, y + s * .25), paint(mix('#e6c09a', '#a88b86', R.random()), .95))
    for _ in range(150): x, y = R.uniform(-XW, XW), R.uniform(-8, 62); leaf(c, x + 1.5, y + 1.5, 12, R.uniform(0, 3), '#6b4a50', a=.4); leaf(c, x, y, R.uniform(8, 14), R.uniform(0, 3), R.choice(('#d98a43', '#c4583f', '#e3b352', '#9a9a55')), '#7a4636')
    c.restore()
    for _ in range(26): x = R.uniform(-XW, XW); c.save(); c.translate(x, R.uniform(-20, 120)); c.scale(1, .16); c.drawCircle(0, 0, R.uniform(40, 110), paint('#ffe3a0', .20, blur=16)); c.restore()      # light falling through leaves
    c.restore()
    grass(c, R, -XW, XW, -15, 24, ('#4f8566', '#b9c87c'), 2600)
    for _ in range(16): stone(c, R, R.uniform(-XW, XW), R.choice((-12, 72)) + R.uniform(-3, 6), R.uniform(9, 22))
    for _ in range(22): fern(c, R, R.uniform(-XW, XW), -14 + R.uniform(-4, 3), R.uniform(26, 44), ('#33705e', '#a3bf74'))
    grass(c, R, -XW, XW, 73, 30, ('#235249', '#7fab69'), 3000, sp=6)
    for _ in range(14): x = R.uniform(-XW, XW); y = R.choice((-12, 80)); [mushroom(c, x + dx, y + dy, s, R.choice(('#d8574a', '#e08a4b'))) for dx, dy, s in ((0, 0, 17), (15, 3, 11))]
    for _ in range(95):
        x, y = R.uniform(-XW, XW), R.choice((-20, 78)) + R.uniform(-6, 6); s = R.uniform(.8, 1.25); cc = R.choice(('#fbeedd', '#f0998a', '#c9b6ea')); ink(c, [(x, y), (x + 1, y - 10), (x, y - 20 * s)], 1.6, '#4c8059', taper=(0, 0))
        for k in range(5): a = k * 1.257 + x; leaf(c, x + 4 * s * math.cos(a), y - 20 * s + 3.4 * s * math.sin(a), 7.4 * s, a, mix(cc, '#7a5a86', .12 * (math.sin(a) > 0)), fat=.36)
        c.drawCircle(x, y - 20 * s, 2.2 * s, paint('#f3b63f'))
    for _ in range(9): fern(c, R, R.uniform(-XW, XW), 112 + R.uniform(-5, 20), R.uniform(60, 90), ('#143f45', '#4d8a62'))
def fore(c, R):
    for cx in (-900, -760, 860, 1010, -1100): 
        for _ in range(9): k = R.gauss(0, .5); h = R.uniform(170, 330); x = cx + R.gauss(0, 60); ink(c, [V(x, YB + 20), V(x + k * h * .3, YB - h * .6), V(x + k * h, YB - h)], 24, mix('#0d2036', '#183a4c', R.random()), taper=(0, .95), n=5)
        fern(c, R, cx, YB + 6, 260, ('#0c2034', '#1f4a55'), 8)
    for x0 in (-760, 820):
        for _ in range(100): leaf(c, x0 + R.gauss(0, 190), YT + 120 + R.gauss(0, 85), 96, R.uniform(.3, 2.8), mix('#0e2237', '#1f4654', R.random()))

def build(name):
    """-> encoded plate"""
    res, par, blur = PLATES[name]; s = skia.Surface(int(2 * XW * res), int((YB - YT) * res)); c = s.getCanvas(); c.clear(0); c.scale(res, res); c.translate(XW, -YT); globals()[name](c, random.Random({'sky': 11, 'far': 3, 'mid': 7, 'big': 5, 'ground': 21, 'fore': 9}[name])); img = s.makeImageSnapshot()
    if blur: q = skia.Surface(img.width(), img.height()); q.getCanvas().clear(0); q.getCanvas().drawImage(img, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur * res, blur * res))); img = q.makeImageSnapshot()
    return name, bytes(img.encodeToData()), par
