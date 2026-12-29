"""Light and power, drawn new for every frame: a beam with a burning head, a splash of light, a glowing nerve to run on.

Used from a .keys file, in the order things lie, back to front:
  fx nerve v=100 ground=0:520,40:505           the ground rushing by at v a frame; ground = frame:height
  fx beam head=0:1095,119:783 y=283 w=17       a beam from the left edge to its head
  fx dusk c=5a6aa8 to=39406e a=0:.2,90:.5      evening over everything below it in the list; a= how much, may move
  fx lamp p=300,420 r=260 a=.6                 a flame and the light it throws on what is near. p=x,y|x,y|... has one place a frame
  fx sweep p=1150,300 at=40 turn=120 a=.6      a lighthouse beam, lit on frame 40, once round in 120 frames
  fx splash at=24 p=560,520 s=1 v=100          bursts on frame 24 and is left behind at v a frame. The nerve gives way under it
  fx snow n=120 v=2.4 lean=-.35 seed=1 near=1     falling snow; near=1: the few big soft flakes that pass by the lens. dx=0,-3,-6 how far the picture has run, a value a frame
  fx aurora y=250 h=210 a=.8 c=6cf0b0 to=8a6cf0    northern lights, hanging from y upwards
Shapes are cut like an effects animator cuts them, hard edged and hot in the middle; the glow comes after."""
import math, skia
import numpy as np
from .draw import paint, poly, col
PLUS = skia.BlendMode.kPlus
def noise(x, seed, oct=2):
    """Smooth 1D noise, about -1 to 1."""
    x = np.asarray(x, float); out = 0
    for o in range(oct): t = x * 2 ** o + seed * 17.3 + o * 51; i = np.floor(t); u = t - i; u = u * u * (3 - 2 * u); h = lambda k: np.modf(np.abs(np.sin(k * 127.1 + seed * 3.7) * 43758.5453))[0] * 2 - 1; out = out + (h(i) * (1 - u) + h(i + 1) * u) * .55 ** o
    return out / 1.4
def track(s, f):
    """frame:value,frame:value -> the value at f"""
    if ':' not in s: return float(s)
    q = [[float(v) for v in k.split(':')] for k in s.split(',')]; return float(np.interp(f, *zip(*q)))
def ribbon(x, up, dn): up, dn = (np.broadcast_to(v, np.shape(x)) for v in (up, dn)); return poly(np.vstack([np.stack([x, up], 1), np.stack([x, dn], 1)[::-1]]))
def sliver(a, b, w, bend=0):
    """A stroke that is pointed at both ends, fattest a third of the way."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; n = np.array([-d[1], d[0]]) / max(1e-6, np.hypot(*d)); t = np.linspace(0, 1, 9)[:, None]; m = a + d * t + n * bend * np.sin(t * math.pi); h = np.sin(t ** .7 * math.pi) * w / 2; return poly(np.vstack([m + n * h, (m - n * h)[::-1]]))

def flame(hx, y, r, back, n, seed):
    """The head of a comet: a blunt nose and a sheaf of tongues streaming back, no two alike."""
    g = np.random.default_rng(seed); t = np.linspace(0, 1, 26); h = r * np.sqrt(np.clip(t * 5.5, 0, 1)) * (1 - t) ** 1.25 * 1.12; x = hx - back * .8 * t; P = poly(np.vstack([np.stack([x, y - h], 1), np.stack([x, y + h], 1)[::-1]])); P.setFillType(skia.PathFillType.kWinding)
    for k in range(n):
        u = g.uniform(-1, 1); x0 = hx - r * (.25 + 1.0 * u * u) - g.uniform(0, back * .3); y0 = y + u * r * .74; l = back * g.uniform(.3, .85) * (1.1 - .5 * abs(u)); q = sliver((x0 + r * .4, y0), (x0 - l, y0 + u * r * g.uniform(.1, .75)), r * g.uniform(.2, .46), u * r * g.uniform(-.25, .1))
        P.addPath(q)
    return P
def beam(c, f, o, S):
    hx, y, w = track(o['head'], f), track(o['y'], f), float(o.get('w', 17)); d = f // 2; x = np.arange(-60, hx - 50, 6.); run = x + f * 46; fat = 1 + .16 * np.sin(x / 210 + f * .5); near = 1 + .5 * np.clip((x - hx + 330) / 280, 0, 1)
    up = y - w * fat * near * (.95 + .5 * noise(run / 60, 3, 3)); dn = y + w * fat * near * (.95 + .5 * noise(run / 66, 8, 3)); body = ribbon(x, up, dn); head = flame(hx + 30, y, w * 2.7, 290, 34, d); mid = flame(hx + 14, y, w * 1.7, 240, 26, d + 40); hot = flame(hx + 2, y, w * 1.25, 215, 24, d + 80)
    halo = ribbon(x, y - w * 2.2, y + w * 2.2)
    for p, b, a in ((halo, 40, .55), (head, 46, .75)): c.drawPath(p, paint('#d00c34', a, b))                      # red air round it
    for p, b, a in ((body, 13, .6), (head, 18, .55)): c.drawPath(p, paint('#ff1030', a, b, PLUS))
    for k in range(3):                                                                 # arcs that leap off it and fall back
        life = 7 + 2 * k; j, b = divmod(f + 3 * k, life); r = np.random.default_rng(int(j) * 13 + k); l = r.uniform(170, 330); a = r.uniform(-40, hx - 330) - b * 24; s = r.choice([-1, 1]); t = np.linspace(0, 1, 30); u = np.interp(t, [0, r.uniform(.2, .45), r.uniform(.6, .8), 1], [0, 1, r.uniform(.35, .8), 0])
        q = np.stack([a + l * t, y + s * (w * .6 + r.uniform(24, 58) * u * (.75 + .25 * b / life) + 9 * noise(t * 7, k + j * 3, 3) * np.sin(t * math.pi))], 1); z = (4 + 7 * np.abs(noise(t * 4, j + k))) * np.sin(t * math.pi) ** .4 * (1 - .75 * b / life); n = np.gradient(q, axis=0); n = np.stack([-n[:, 1], n[:, 0]], 1) / np.hypot(*n.T)[:, None]
        p = poly(np.vstack([q + n * z[:, None] / 2, (q - n * z[:, None] / 2)[::-1]])); c.drawPath(p, paint('#ff1030', .9, 8, PLUS)); c.drawPath(p, paint('#ff2234')); c.drawPath(p, paint('#ff6a60', .45, 1))
    c.drawPath(body, paint('#fb1428', 1, 1.6)); c.drawPath(head, paint('#fb1428', 1, 1.2)); th = ribbon(x, y - w * .55 * near * (1 + .6 * noise(run / 70, 5, 3)), y + w * .55 * near * (1 + .6 * noise(run / 64, 6, 3))); c.drawPath(th, paint('#ff4040', .85, 3)); c.drawPath(mid, paint('#ff5a4c', 1, 4))
    k = np.clip(noise(run / 95, 11) * 1.5 + .4, 0, 1) ** .6; core = ribbon(x, y - w * .4 * k * (1 + .5 * noise(run / 22, 2, 3)), y + w * .4 * k * (1 + .5 * noise(run / 25, 4, 3))); c.drawPath(core, paint('#ff8a80', 1, 5)); c.drawPath(core, paint('#ffd8d0', 1, .7))
    c.drawPath(hot, paint('#ffa595', 1, 7)); c.drawPath(hot, paint('#fff0e6', 1, .8)); c.drawPath(flame(hx - 6, y, w * .8, 110, 8, d + 9), paint('#ffffff', 1, 4))
    r = np.random.default_rng(5)                                                       # flecks torn off and left behind
    for k in range(34):
        life = r.integers(9, 18); b = r.integers(0, life); s = r.choice([-1, 1]); q = r.uniform(.25, 1); j = (f + b) // life; g = np.random.default_rng(int(j) * 97 + k); u = ((f + b) % life) / life; px = g.uniform(-20, hx) - u * 150; py = y + s * (w * 1.4 + g.uniform(4, 80) * (.4 + .6 * u)); l = g.uniform(8, 38) * q; p = sliver((px, py), (px + l, py + g.uniform(-4, 4)), 6 * q * (1 - u) + 1.4, g.uniform(-3, 3)); c.drawPath(p, paint('#ff1030', .7, 5, PLUS)); c.drawPath(p, paint('#ff2a36'))

def splash(c, f, o, S):
    a = f - int(o['at']); s = float(o.get('s', 1)); px, py = map(float, o['p'].split(',')); v = float(o.get('v', 0)); hold = int(o.get('hold', 0))
    if a < 0 or a > 24: return
    px -= v * max(0, a - hold); r = np.random.default_rng(int(o['at']) + 3); g = 1 - math.exp(-(a + 1.1) / 2.0); fade = float(np.clip(1.25 - a / 11, 0, 1)); gy = lambda x: S_ground(S, f, x)
    c.save(); y0 = py; X = np.linspace(-60, 1340, 90); c.clipPath(ribbon(X, gy(X) + 2, 999.), True)                      # rings lie on the nerve
    for k, lag in enumerate((0, 2.2, 5)):
        b = a - lag
        if b < 0: continue
        R = (120 + 48 * b) * s; al = float(np.clip(1.1 - b / 11, 0, 1)); t = np.linspace(0, 2 * math.pi, 90); m = (15 + 4 * b ** .5) * s * al; e = lambda q, j: np.stack([px + (R + q * m * (.8 + .5 * noise(t * 3 + j, k + 2))) * np.cos(t), y0 + 8 + .23 * (R + q * m * 1.9 * (.8 + .5 * noise(t * 3 + j, k + 7))) * np.sin(t)], 1); p = poly(e(1, 0)); h = poly(e(-1, 4)); p.addPath(h); p.setFillType(skia.PathFillType.kEvenOdd)
        c.drawPath(p, paint('#30c8ff', .7 * al, 9, PLUS)); c.drawPath(p, paint('#4fe2ff', .85 * al)); 
    c.restore()
    if fade > 0:
        c.drawOval(skia.Rect.MakeXYWH(px - 190 * s, y0 - 90 * s * g, 380 * s, 120 * s * g), paint('#1f9cff', .55 * fade, 34, PLUS)); P, Q = [], []
        for k in range(46):
            e = r.uniform(-1, 1); th = math.radians(-92 + 62 * e + r.normal(0, 11)); l = s * (70 + 190 * r.random() ** 2) * (1.0 + (k % 9 == 0) * r.uniform(.5, 1.1)) * g * (1 - .3 * e * e) * (.45 + .55 * min(1, fade * 1.4)); w = s * r.uniform(10, 38) * (1.25 if k % 9 == 0 else 1) * min(1, fade * 1.15) ** .8; b = px + (e * 88 + r.uniform(-24, 24)) * s; d = np.array([math.cos(th), math.sin(th)]); n = np.array([-d[1], d[0]]); B = np.array([b, y0 + 4])
            P.append(poly([B - n * w / 2, B + d * l * .5 - n * w * .22, B + d * l, B + d * l * .45 + n * w * .3, B + n * w / 2])); Q.append(poly([B - n * w * .28, B + d * l * .72, B + n * w * .28]))
        for p in P: c.drawPath(p, paint('#28b4ff', .5 * fade, 11, PLUS))
        for p in P: c.drawPath(p, paint('#86e6ff', min(1, fade * 3)))
        for p in Q: c.drawPath(p, paint('#f2fdff', min(1, fade * 3)))
        c.drawPath(poly([(px + 150 * s * x * (.5 + .5 * g), y0 + 17 * s * y) for x, y in ((-1, 0), (-.6, -1.5), (-.3, -1), (0, -2.4), (.35, -1.1), (.6, -1.6), (1, 0), (.5, .9), (0, .7), (-.5, 1))]), paint('#d8f8ff', fade, 5, PLUS))
    for k in range(110):                                                                # drops
        th = math.radians(-90 + r.normal(0, 42)); sp = r.uniform(18, 84) * s; d0 = r.uniform(0, 2.5); z = r.uniform(.3, 1); q = r.uniform(-90, 90) * s; b = a - d0; life = r.uniform(9, 20)
        if b <= 0 or b > life: continue
        k1 = (1 - math.exp(-b * .16)) / .16; e = math.exp(-b * .16); x = px + q + math.cos(th) * sp * k1; y = y0 + math.sin(th) * sp * k1 + .55 * b * b; u = np.array([math.cos(th) * sp * e, math.sin(th) * sp * e + 1.1 * b]); u *= min(1.3, 46 * z / max(3, np.hypot(*u))); p = sliver((x, y), (x + u[0], y + u[1]), (1.6 + 3.8 * z * z) * (1 - (b / life) ** 2) + .8); c.drawPath(p, paint('#30b8ff', .7, 5, PLUS)); c.drawPath(p, paint('#c4f3ff'))

def S_ground(S, f, x):
    """Where the top of the nerve is: a slow swell, and a dip that travels away under every splash."""
    o = next((q.o for q in S.layers if getattr(q, 'kind', '') == 'nerve'), None)
    if o is None: return np.asarray(x) * 0. + 560
    x = np.asarray(x, float); y = track(o['ground'], f) + 7 * np.sin(x / 520 + f * .09) + track(o.get('tilt', '0'), f) * (x - 640) / 640
    for q in S.layers:
        if getattr(q, 'kind', '') == 'splash':
            a = f - int(q.o['at'])
            if -2 <= a < 18: px = float(q.o['p'].split(',')[0]) - float(q.o.get('v', 0)) * max(0, a - int(q.o.get('hold', 0))); m = float(q.o.get('s', 1)) * min(1, (a + 3) / 3) * max(0, 1 - a / 18); y = y + m * (20 * np.exp(-((x - px) / 120) ** 2) - 9 * np.exp(-((np.abs(x - px) - 210 - 12 * max(a, 0)) / 80) ** 2))
    return y
def nerve(c, f, o, S):
    v = float(o.get('v', 100)); G = lambda pts, cs: skia.GradientShader.MakeLinear([skia.Point(*pts[0]), skia.Point(*pts[-1])], [col(k) for k in cs], [(p[1] - pts[0][1]) / (pts[-1][1] - pts[0][1]) for p in pts])
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, 540)], [col(k) for k in ('#01061c', '#030c30', '#06185a')])))
    r = np.random.default_rng(12)
    for k in range(17):                                                                # far fibres, almost lost in the dark
        z = r.uniform(.05, .16); x = (r.uniform(0, 1900) - f * v * z) % 1900 - 300; h = r.uniform(200, 620); t = np.linspace(0, 1, 14); y = r.uniform(-80, 260) + h * t; q = x + 60 * noise(t * 2, k) + (t - .5) * r.uniform(-190, 190); w = r.uniform(5, 26) * (1 + .4 * noise(t * 4, k + 30)); c.drawPath(ribbon_v(q, y, w), paint('#1444a4', .1 + .7 * z, 13))
    for k in range(5):
        z = .1 + .04 * k; x = np.linspace(-40, 1320, 60); y = 330 + 34 * k + 46 * np.sin((x + f * v * z) / (260 + 40 * k) + k * 2) ; w = 7 + 5 * noise((x + f * v * z) / 200, k); c.drawPath(ribbon(x, y - w, y + w), paint('#1550b8', .1, 9))
    x = np.linspace(-40, 1320, 120); y = S_ground(S, f, x); top = lambda a, b: ribbon(x, y + a, y + b); X = x + f * v
    c.drawPath(top(-2, 4), paint('#38b8ff', .8, 26, PLUS)); y0 = float(y.mean()); body = ribbon(x, y, y * 0 + 800); c.drawPath(body, paint('#0a56cc', 1, 0, None, G([(0, y0), (0, y0 + 28), (0, y0 + 90), (0, y0 + 230)], ('#38c8ff', '#1a9cf4', '#0c66da', '#0844ac')))); c.save(); c.clipPath(body, True)
    for k in range(3):                                                                 # broad light running along the top of it
        h = np.clip(noise(X / (330 - 50 * k), 20 + k) * 1.6 + .25, 0, 1); d = 16 + 17 * k; c.drawPath(ribbon(x, y + d - 7 * h, y + d + 8 * h), paint('#5fe6ff', .62 - .16 * k, 4))
    c.save(); c.translate(-f * v, 0); c.drawPaint(skia.Paint(Shader=skia.PerlinNoiseShader.MakeFractalNoise(.0045, .045, 3, 5), ColorFilter=skia.ColorFilters.Matrix([2.2, 0, 0, 0, -.6, 2.2, 0, 0, 0, -.6, 2.2, 0, 0, 0, -.6, 0, 0, 0, 0, .2]), BlendMode=skia.BlendMode.kOverlay)); c.restore()
    r = np.random.default_rng(4)
    for k in range(26): z = r.uniform(.7, 1.25); l = r.uniform(80, 330); a = (r.uniform(0, 2100) - f * v * z) % 2100 - 400; d = r.uniform(8, 210); yy = float(S_ground(S, f, a + l / 2)) + d; c.drawPath(sliver((a, yy), (a + l, yy), 2 + 5 * r.random()), paint('#58ccff', .42 * (1 - d / 330), 1.6))
    for k, per in enumerate((1010, 1730)):                                             # rings of the sheath, lit from inside
        a = (900 + 640 * k - f * v) % per - 160; q = np.linspace(0, 1, 12); yy = y0 - 6 + q * 260
        for off, w, al in ((0, 60, .28), (-28, 9, .55), (26, 7, .5)): c.drawPath(ribbon_v(a + off - 16 * np.sin(q * 2.4) + 3 * noise(q * 5, k), yy, w * (.8 + .3 * noise(q * 6, k + 4))), paint('#46d8ff', al, 5))
    for k in range(7):                                                                 # threads inside, in two bundles
        h = k // 4; z = .62 + .22 * h; X2 = x + f * v * z; yy = y0 + 122 + 46 * h + 24 * np.sin(X2 / (290 - 70 * h) + h * 2) + (5 + 4 * h) * (k % 4 - 1) * (1 + .9 * np.sin(X2 / 330 + k)) + 3 * noise(X2 / 120, k); w = .9 + 1.5 * np.abs(noise(X2 / 90, k + 5)); c.drawPath(ribbon(x, yy - w - 2, yy + w + 2), paint('#2aa8ff', .4, 5)); c.drawPath(ribbon(x, yy - w, yy + w), paint('#4cc4ff', .75))
    b = next((q.o for q in S.layers if getattr(q, 'kind', '') == 'beam'), None)
    if b: hx = track(b['head'], f); yy = float(S_ground(S, f, hx - 40)); c.drawOval(skia.Rect.MakeXYWH(hx - 190, yy + 3, 300, 20), paint('#ff86d8', .85, 7)); c.drawOval(skia.Rect.MakeXYWH(hx - 120, yy + 6, 180, 9), paint('#ffc0ea', .8, 3)); c.drawPath(top(1, 9), paint('#c060ff', .35, 4))
    c.restore(); e = 2.2 + 1.2 * noise(X / 140, 9); c.drawPath(top(-1, 6), paint('#6fe4ff', .8, 3)); c.drawPath(ribbon(x, y - e * .6, y + e), paint('#b8f6ff'))
def ribbon_v(x, y, w): w = np.broadcast_to(w, np.shape(y)); return poly(np.vstack([np.stack([x - w / 2, y], 1), np.stack([x + w / 2, y], 1)[::-1]]))

class Fx:
    def __init__(s, kind, o):
        if kind not in KINDS: raise ValueError(f'no effect called {kind}: ' + ', '.join(KINDS))
        s.kind, s.o, s.name, s.sheet, s.keys = kind, o, 'fx ' + kind, [], {}
    def draw(s, c, f, S): KINDS[s.kind](c, f, s.o, S)
def dusk(c, f, o, S):
    """Evening over all that is painted so far."""
    a = track(o.get('a', '.5'), f); y0, y1 = (float(v) for v in o.get('y', '0,720').split(',')); w = np.array([255.] * 3); mix = lambda q: '#%02x%02x%02x' % tuple(int(round(v)) for v in w + (np.array([int(q[i:i + 2], 16) for i in (0, 2, 4)]) - w) * a)
    c.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kMultiply, Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [col(mix(o.get('c', '5a6aa8'))), col(mix(o.get('to', o.get('c', '5a6aa8'))))])))
def spot(p, f):
    q = p.split('|')
    if len(q) == 1: return tuple(float(v) for v in p.split(','))
    return tuple(float(v) for v in q[min(f, len(q) - 1)].split(','))
def lamp(c, f, o, S):
    """A flame and what it lights: warm on whatever is near, brightest at the glass, never quite steady."""
    x, y = spot(o['p'], f); r, a = float(o.get('r', 260)), track(o.get('a', '.6'), f); n = 1 + .05 * float(noise(f / 5., 4)) + .03 * float(noise(f / 1.7, 9)); h = o.get('c', 'ff9e42')
    for R, k, m in ((r * n, a, skia.BlendMode.kColorDodge), (r * 1.5 * n, a * .42, skia.BlendMode.kScreen), (r * .26 * n, a * .8, skia.BlendMode.kScreen)):
        d = .55 if m == skia.BlendMode.kColorDodge else 1; c.drawPaint(skia.Paint(BlendMode=m, Shader=skia.GradientShader.MakeRadial(skia.Point(x, y), R, [col('#' + h, min(1, k * v * d)) for v in (1, .52, .17, 0)], [0, .3, .65, 1])))
def sweep(c, f, o, S):
    """The beam of a lighthouse going round: long when it lies across the picture, a flare when it looks at us."""
    x, y = (float(v) for v in o['p'].split(',')); g = f - float(o.get('at', 0)); a = track(o.get('a', '.6'), f)
    if g < 0 or a <= 0: return
    t = 2 * math.pi * g / float(o.get('turn', 120)) + math.radians(float(o.get('from', 60))); on = min(1, g / 14); L, h = float(o.get('l', 1500)), o.get('c', 'ffe9b0')
    for k in (0, math.pi):
        u = math.cos(t + k); toward = max(0, math.sin(t + k)); X = x + L * u; d = L * .010 + abs(u) * L * .05 + toward * L * .035; rise = -toward * L * .012
        for w, q, b in ((1.5, .34, 9), (.8, .5, 3)):
            p = poly(np.array([(x, y - 2), (X, y + rise - d * w), (X, y + rise + d * w), (x, y + 2)])); s = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kScreen, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, b), Shader=skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(X if abs(X - x) > 1 else x + 1, y)], [col('#' + h, a * on * q * v) for v in (1, .45, 0)], [0, .45, 1])); c.drawPath(p, s)
        flare = toward ** 14; c.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kScreen, Shader=skia.GradientShader.MakeRadial(skia.Point(x, y), 34 + 170 * flare, [col('#' + h, a * on * v * (.45 + .55 * flare)) for v in (1, .3, 0)], [0, .3, 1])))

def snow(c, f, o, S):
    """Every flake keeps its own size, speed and sway; the near ones are large, quick and out of focus."""
    near = o.get('near', '0') != '0'; r = np.random.default_rng(int(o.get('seed', 1))); n = int(o.get('n', 120)); v = float(o.get('v', 2.4)); lean = float(o.get('lean', -.35)); D = [float(q) for q in o.get('dx', '0').split(',')]; run = D[min(f, len(D) - 1)]
    x, y, z, ph, w = (r.random(n) for _ in range(5)); z = .55 + .45 * z if near else z ** 1.6 * .6; s = v * (.7 + 1.9 * z); W, H = 1440, 860
    X = (x * W + lean * s * f + run * (.3 + z) + (6 + 10 * z) * np.sin(f / (17 + 14 * w) + ph * 6.28)) % W - 80; Y = (y * H + s * f) % H - 70; soft = paint('#f6f8ff', .5, 3.2) if near else paint('#f4f7ff', .82, .5)
    for a, b, q in zip(X, Y, z): c.drawCircle(float(a), float(b), float(3.5 + 5 * q if near else 1.1 + 3.4 * q), soft)
def aurora(c, f, o, S):
    """Curtains of light: each hangs along a slow curve and is brightest at its lower hem."""
    y0, h, a = float(o.get('y', 250)), float(o.get('h', 210)), track(o.get('a', '.8'), f); lo, hi = o.get('c', '6cf0b0'), o.get('to', '8a6cf0')
    c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kScreen, ImageFilter=skia.ImageFilters.Blur(7, 3)))
    for k, (dy, q, z) in enumerate(((-46, .55, .7), (0, 1., 1.))):
        x = np.arange(-80, 1370, 9.); t = f / 24; y = y0 + dy + 44 * np.sin(x / 260 + t * .16 + k * 2.1) + 20 * np.sin(x / 97 - t * .23 + k); g = np.clip(.55 + .6 * noise(x / 170 + t * .10, 5 + k, 2), 0, 1); u = h * z * (.55 + .6 * np.clip(.5 + noise(x / 60 + t * .22, 9 + k, 2), 0, 1.2))
        for xx, yy, gg, uu in zip(x, y, g, u):
            if gg < .03: continue
            p = skia.Paint(BlendMode=skia.BlendMode.kPlus, Shader=skia.GradientShader.MakeLinear([skia.Point(0, float(yy)), skia.Point(0, float(yy - uu))], [col('#' + lo, 0), col('#' + lo, float(a * q * gg)), col('#' + lo, float(a * q * gg * .45)), col('#' + hi, float(a * q * gg * .28)), col('#' + hi, 0)], [0, .10, .34, .66, 1])); c.drawRect(skia.Rect.MakeLTRB(float(xx), float(yy - uu), float(xx + 9.4), float(yy)), p)
    c.restore()
KINDS = {'beam': beam, 'splash': splash, 'nerve': nerve, 'dusk': dusk, 'lamp': lamp, 'sweep': sweep, 'snow': snow, 'aurora': aurora}
