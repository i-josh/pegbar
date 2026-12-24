"""Set, light and lens: painted parallax layers, multiplane camera, character lighting, final grade."""
import math, random, skia
import numpy as np
from .geom import V, lerp, spline, tube, clamp
from .draw import *
from . import rig_kid
from .performance import fly_at

XW, YT, YB = 1500, -900, 260            # half width and vertical extent of every painted layer, in stage units
RES = 1.5
def layer(fn):
    s = skia.Surface(int(2 * XW * RES), int((YB - YT) * RES)); c = s.getCanvas(); c.clear(0); c.scale(RES, RES); c.translate(XW, -YT); fn(c); return s.makeImageSnapshot()

def dabs(c, R, x, y, w, h, colors, n, size, a=.5, ang=0.0, spread=.5):
    """Clustered brush dabs: the painterly texture under everything."""
    for _ in range(n):
        u, v = R.gauss(0, .42), R.gauss(0, .42); px, py = x + u * w, y + v * h; s = size * R.uniform(.5, 1.4)
        k = clamp(.5 + v * .8 + R.uniform(-.25, .25)); i = k * (len(colors) - 1); j = min(int(i), len(colors) - 2)
        c.save(); c.translate(px, py); c.rotate(math.degrees(ang + R.gauss(0, spread))); c.drawOval(skia.Rect(-s, -s * .42, s, s * .42), paint(mix(colors[j], colors[j + 1], i - j), a)); c.restore()

def tree(c, R, x, base, h, w, trunk, leaves, dens=1.0, line=None):
    lean = R.uniform(-.05, .05) * h
    top = V(x + lean, base - h); mid = V(x + lean * .2 + R.uniform(-10, 10), base - h * .5)
    P = tube([V(x, base + 12), mid, top], [w, w * .62, w * .35], cap_end=False, cap_start=False)
    root = [V(x - w * 2.1, base + 14), V(x - w * .9, base - h * .05), V(x, base - h * .12), V(x + w * .9, base - h * .05), V(x + w * 2.1, base + 14)]
    c.drawPath(poly(P), paint(trunk)); c.drawPath(smooth_path(root), paint(trunk))
    c.save(); c.clipPath(poly(P), True)
    for _ in range(int(20 * dens)):
        yy = base - R.random() * h; ink(c, [V(x - w + R.random() * w * 2 + lean * .4, yy), V(x + R.uniform(-w, w), yy - R.uniform(20, 80))], w * .13, mix(trunk, leaves[-1], .35), .5)
    if w > 15: ink(c, [V(x - w * .86, base), mid - V(w * .5, 0), top - V(w * .26, 0)], w * .24, mix(leaves[0], '#ffd99a', .5), .45, taper=(.1, .5))
    c.restore()
    for k in range(4): s = R.choice((-1, 1)); b = lerp(mid, top, R.random()); ink(c, [b, b + V(s * 50, -30), b + V(s * R.uniform(90, 150), -R.uniform(50, 90))], w * .55, trunk, taper=(0, .8))
    for _ in range(int(11 * dens)):
        a = R.random() * 6.283; r = R.random() ** .5; dabs(c, R, x + lean + math.cos(a) * h * .30 * r, base - h * 1.02 + math.sin(a) * h * .20 * r, h * .12, h * .085, leaves, int(46 * dens), h * .026, .8)

def grass(c, R, x0, x1, y, h, cols, n, a=1.0):
    for _ in range(n):
        x = R.uniform(x0, x1); yy = y + R.uniform(-3, 9); k = R.gauss(0, .28); hh = h * R.uniform(.45, 1.2)
        ink(c, [V(x, yy), V(x + k * hh * .35, yy - hh * .6), V(x + k * hh, yy - hh)], h * .13, mix(cols[0], cols[1], R.random()), a, taper=(0, .95), minw=.1, n=4)

def build():
    R = random.Random(11); L = []
    def sky(c):
        c.drawRect(skia.Rect(-XW, YT, XW, YB), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, YT), skia.Point(0, 0)], [col(x) for x in ('#1b2c58', '#2f5478', '#5f8f93', '#e2b98a', '#f4c98e')], [0, .35, .62, .88, 1])))
        for i in range(520): y = R.uniform(YT, 0); t = (y - YT) / -YT; dabs(c, R, R.uniform(-XW, XW), y, 130, 14, [mix('#2a4470', '#e9bd90', t ** 2.2), mix('#4b7488', '#f8dcae', t ** 2)], 3, 60, .07, 0, .1)
        for _ in range(70): c.drawCircle(R.uniform(-XW, XW), R.uniform(YT, -430), R.uniform(.7, 1.9), paint('#fff4d8', R.uniform(.3, .9)))
        glow(c, 330, -330, 520, '#ffdca0', .55, skia.BlendMode.kScreen); 
    def far(c):
        for i in range(34): x = -XW + i * 90 + R.uniform(-30, 30); tree(c, R, x, 4, R.uniform(300, 470), 9, '#5b8390', ['#a8c3ac', '#6d9a9b', '#5a8391'], .55)
        c.drawRect(skia.Rect(-XW, -230, XW, 40), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, -230), skia.Point(0, 30)], [col('#f5d3a0', 0), col('#f5d3a0', .75)])))
    def mid(c):
        for x in (-1380, -1180, -960, -690, -480, -250, 40, 520, 700, 930, 1130, 1370): tree(c, R, x + R.uniform(-25, 25), 14, R.uniform(480, 640), 19, '#2f5a69', ['#79a08a', '#3f7276', '#2c5567'], .95)
        for i in range(44): dabs(c, R, -XW + i * 70, R.uniform(-22, 6), 60, 26, ['#7ba584', '#3e716f', '#2b5563'], 40, 13, .85)
        c.drawRect(skia.Rect(-XW, -160, XW, 40), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, -160), skia.Point(0, 20)], [col('#f0cf9a', 0), col('#f0cf9a', .38)])))
    def ground(c):
        e = spline([(-XW, -34), (-900, -44), (-420, -30), (100, -40), (620, -28), (1100, -42), (XW, -32)], n=20)
        g = poly(list(e) + [(XW, YB), (-XW, YB)]); c.drawPath(g, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -44), skia.Point(0, YB)], [col('#6f9a6c'), col('#2f6660'), col('#17364a')], [0, .4, 1])))
        c.save(); c.clipPath(g, True)
        for _ in range(420): y = R.uniform(-40, YB); t = (y + 40) / 300; dabs(c, R, R.uniform(-XW, XW), y, 70, 7, [mix('#a4bd7c', '#2c5f62', t), mix('#5e8f69', '#1d4452', t)], 7, 17 + 14 * t, .30, 0, .12)
        path = smooth_path([(-XW, -8), (-700, -16), (0, -10), (700, -18), (XW, -8), (XW, 62), (600, 52), (0, 66), (-650, 54), (-XW, 66)]); c.drawPath(path, paint('#c79b72', .92, blur=5)); c.save(); c.clipPath(path, True)
        for _ in range(330): y = R.gauss(22, 26); dabs(c, R, R.uniform(-XW, XW), y, 60, 5, ['#e9c491', '#b98a68', '#8f6a62'], 6, 16, .30, 0, .08)
        for _ in range(90): x, y = R.uniform(-XW, XW), R.uniform(0, 58); s = R.uniform(3, 9); c.drawOval(skia.Rect(x - s, y - s * .4, x + s, y + s * .5), paint('#7d5d5d', .8)); c.drawOval(skia.Rect(x - s, y - s * .5, x + s * .8, y + s * .25), paint('#e0b98f', .9))
        c.restore(); c.restore()
        grass(c, R, -XW, XW, -14, 26, ('#4f8566', '#a5bd78'), 1500); grass(c, R, -XW, XW, 72, 30, ('#25564f', '#5d9166'), 1500)
        for _ in range(60): x, y = R.uniform(-XW, XW), R.choice((-24, 76)) + R.uniform(-6, 5); [c.drawCircle(x + 4.2 * math.cos(k * 1.257), y - 20 + 4.2 * math.sin(k * 1.257), 3.1, paint('#f7e9d2' if x % 2 > 1 else '#e98e7f')) for k in range(5)]; c.drawCircle(x, y - 20, 2.4, paint('#f0b13f'))
    def big(c):
        for x, h, w in ((-1010, 900, 52), (445, 980, 60), (1240, 940, 54)): tree(c, R, x, 2, h, w, '#223f55', ['#5c8a78', '#2f5f68', '#1e4256'], 1.25)
        for i in range(12): x = R.choice((-1010, 445, 1240)) + R.gauss(0, 95); dabs(c, R, x, -12, 46, 24, ['#86ac7b', '#37696a', '#204858'], 70, 12, .9)
    def fore(c):
        for cx in (-900, -760, 700, 860, 1010, -1100): 
            for _ in range(16): k = R.gauss(0, .5); h = R.uniform(170, 330); x = cx + R.gauss(0, 60); ink(c, [V(x, YB + 20), V(x + k * h * .3, YB - h * .6), V(x + k * h, YB - h)], 24, mix('#0d2036', '#183a4c', R.random()), 1, taper=(0, .95), n=5)
        for x0, s in ((-760, 1), (820, -1)):
            for _ in range(70): a = R.random(); q = V(x0 + s * R.gauss(0, 190), YT + 130 + R.gauss(0, 80)); c.save(); c.translate(*map(float, q)); c.rotate(R.uniform(20, 160)); c.drawOval(skia.Rect(-46, -15, 46, 15), paint(mix('#0e2237', '#1c4050', R.random()))); c.restore()
    def blurred(img, s):
        q = skia.Surface(img.width(), img.height()); q.getCanvas().clear(0); q.getCanvas().drawImage(img, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(s, s))); return q.makeImageSnapshot()
    return dict(sky=(layer(sky), .05), far=(blurred(layer(far), 4), .30), mid=(blurred(layer(mid), 1.8), .58), big=(layer(big), .86), ground=(layer(ground), 1.0), fore=(blurred(layer(fore), 13), 1.45))

LIN = skia.SamplingOptions(skia.FilterMode.kLinear)                              # blurred plates have no detail for cubic filtering to keep
SMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())
class Stage:
    def __init__(s, shot, layers): s.shot = shot; s.L = layers; s.W, s.H = shot['size']; s.R = random.Random(5); s.motes = [(s.R.uniform(-900, 900), s.R.uniform(-560, 10), s.R.uniform(.5, 1.6), s.R.uniform(0, 6.28), s.R.uniform(.6, 1.35)) for _ in range(46)]
    def cam(s, f):
        K = np.array(s.shot['camera'], float); i = int(np.clip(np.searchsorted(K[:, 0], f, 'right') - 1, 0, len(K) - 2)); u = clamp((f - K[i, 0]) / (K[i + 1, 0] - K[i, 0])); u = u * u * u * (u * (6 * u - 15) + 10)
        x, y, z = lerp(K[i, 1:], K[i + 1, 1:], u); t = f / 24; return x + 1.6 * math.sin(t * .9), y + 1.1 * math.sin(t * 1.3 + 1), z
    def view(s, c, cam, p):
        x, y, z = cam; zz = 1.26 + (z - 1.26) * (.35 + .65 * p); c.translate(s.W / 2, s.H / 2); c.scale(zz, zz); c.translate(-x * p, -(-270 + (y + 270) * p))
    def plate(s, c, n, cam):
        im, p = s.L[n]; c.save(); s.view(c, cam, p); c.drawImageRect(im, skia.Rect(-XW, YT, XW, YB), LIN if n in ('sky', 'far', 'fore') else SMP); c.restore()
    def draw(s, c, f, pose):
        cam = s.cam(f); t = f / 24; W, H = s.W, s.H
        for n in ('sky', 'far'): s.plate(c, n, cam)
        c.save(); s.view(c, cam, .45)                                                 # light shafts between the trees
        for i, (x, w, a) in enumerate(((260, 60, .16), (80, 34, .11), (420, 90, .13), (-160, 46, .08), (640, 50, .10))):
            a *= .8 + .2 * math.sin(t * .7 + i * 2); q = poly([(x, -700), (x + w, -700), (x + w * 2.4 - 330, 30), (x - 330, 30)])
            c.drawPath(q, skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kScreen, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14), Shader=skia.GradientShader.MakeLinear([skia.Point(0, -700), skia.Point(0, 20)], [col('#ffe2a8', a), col('#ffd9a0', a * .8), col('#ffd9a0', 0)], [0, .6, 1])))
        c.restore()
        for n in ('mid', 'big', 'ground'): s.plate(c, n, cam)
        q3, land = fly_at(pose['now'], pose, f); fly = V(q3[0], q3[1]) + V(1.5 * math.sin(t * 9), 2 * math.sin(t * 7.3)) * (1 - land); depth = float(q3[2]); behind = depth < -10; pulse = (.86 + .14 * math.sin(t * 5.2)) * (1 - .45 * pose['now']['land']['nose'] - .58 * pose['now']['land']['hands'])
        c.save(); s.view(c, cam, 1.0)
        hx = float(pose['hip'][0]); g = clamp(1 - (-20 - fly[1]) / 620); 
        c.save(); c.translate(float(fly[0]), 24); c.scale(1, .16); glow(c, 0, 0, 330, '#ffcf6a', .42 * g * pulse, skia.BlendMode.kPlus); c.restore()
        for k in 'LR':                                                     # contact shadows shrink as the foot lifts
            l = pose['legs'][k]; a = l['ankle']; h = clamp((-24 - a[1]) / 30); sf = math.sin(l['face']); w = 26 + 12 * abs(sf) - 6 * h; x = float(a[0]) + 8 * sf; y = float(a[2]) * .16 + 3 * math.cos(l['face']); c.drawOval(skia.Rect(x - w, y - 4, x + w, y + 9), paint('#1c2b48', .5 * (1 - .7 * h), blur=3))
        c.save(); c.translate(hx - 16, 5); c.scale(1, .13); c.drawCircle(0, 0, 92, paint('#1c2b48', .42, blur=16)); c.restore(); c.restore()
        # ---- character on its own cel, then lit as a whole
        zc = cam[2]; ox = int(max(0, min(W - 2, W / 2 + (hx - 225 - cam[0]) * zc))); oy = int(max(0, min(H - 2, H / 2 + (-500 - cam[1]) * zc)))      # only the area the character can occupy
        FW, FH = W, H; W = int(max(2, min(W, FW / 2 + (hx + 225 - cam[0]) * zc) - ox)); H = int(max(2, min(H, FH / 2 + (45 - cam[1]) * zc) - oy))
        S = skia.Surface(W, H); d = S.getCanvas(); d.clear(0); d.save(); d.translate(-ox, -oy); s.view(d, cam, 1.0); rig_kid.draw(d, pose); d.restore(); cel = S.makeImageSnapshot()
        z = cam[2]; d.save(); d.resetMatrix(); atop = skia.BlendMode.kSrcATop
        d.drawRect(skia.Rect(0, 0, W, H), paint('#4b3c86', .13, blend=atop))
        d.translate(-ox, -oy); s.view(d, cam, 1.0); d.drawRect(skia.Rect(-3000, -210, 3000, 100), skia.Paint(BlendMode=atop, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -210), skia.Point(0, 0)], [col('#33306e', 0), col('#33306e', .32)]))); d.restore()
        def rim(color, dx, dy, blur, a):
            r = skia.Surface(W, H); q = r.getCanvas(); q.clear(0); q.drawImage(cel, 0, 0, skia.SamplingOptions(), skia.Paint(ColorFilter=skia.ColorFilters.Blend(col(color), skia.BlendMode.kSrcIn)))
            q.drawImage(cel, dx * z, dy * z, skia.SamplingOptions(), skia.Paint(BlendMode=skia.BlendMode.kDstOut, ImageFilter=skia.ImageFilters.Blur(blur, blur) if blur else None)); d.drawImage(r.makeImageSnapshot(), 0, 0, skia.SamplingOptions(), skia.Paint(Alphaf=a, BlendMode=atop))
        rim('#ffd99a', -3.4, 2.6, 1.2, .85)
        v = fly - pose['head']; dist = math.hypot(*v); near = clamp(1.25 - dist / 520)
        if near > 0: u = v / max(dist, 1) * -7; rim('#ffd36b', float(u[0]), float(u[1]), 5, .55 * near * pulse)
        d.save(); d.translate(-ox, -oy); s.view(d, cam, 1.0); d.drawCircle(float(fly[0]), float(fly[1]), 0.1 if behind else 270, skia.Paint(BlendMode=atop, Shader=skia.GradientShader.MakeRadial(skia.Point(*map(float, fly)), 270, [col('#ffd873', .50 * pulse), col('#ffb84f', .20 * pulse), col('#ffb84f', 0)], [0, .4, 1]))); d.restore()
        def bug(): c.save(); s.view(c, cam, 1.0); k = 1 + depth / 900; c.translate(*map(float, fly)); c.scale(k, k); s.firefly(c, V(0, 0), t, pulse, land); c.restore()
        if behind: bug()
        c.drawImage(S.makeImageSnapshot(), ox, oy); W, H = FW, FH
        # ---- firefly
        if not behind: bug()
        c.save(); s.view(c, cam, 1.0)
        for i, (x, y, r, ph, sp) in enumerate(s.motes):
            q = V(x + 26 * math.sin(t * sp * .6 + ph), y - 14 * t * sp * .5 + 16 * math.sin(t * sp + ph)); glow(c, q[0], q[1], 9 * r, '#ffe39a', .55 * max(0, math.sin(t * sp * 1.3 + ph)), skia.BlendMode.kPlus)
        c.restore(); s.plate(c, 'fore', cam); s.grade(c, f)
    def firefly(s, c, q, t, pulse, land):
        x, y = map(float, q); glow(c, x, y, 150, '#ffc04a', .36 * pulse); glow(c, x, y + 4, 40 - 14 * land, '#ffd76a', .42 * pulse); fl = math.sin(t * 95) * (1 - .8 * land); c.save(); c.translate(x, y); c.scale(1.45, 1.45); c.translate(-x, -y)
        for sd in (-1, 1): c.save(); c.translate(x, y - 4); c.rotate(sd * (34 + 20 * fl)); c.drawOval(skia.Rect(-3.4, -15, 3.4, 0), paint('#fffbe6', .72)); c.restore()
        c.drawOval(skia.Rect(x - 4.4, y - 7, x + 4.4, y + 1), paint('#5a3328')); c.drawOval(skia.Rect(x - 6, y - 3, x + 6, y + 9.4), paint('#8a4a1c')); c.drawOval(skia.Rect(x - 4.8, y - 1.8, x + 4.8, y + 8.2), paint('#ffc63a')); c.drawOval(skia.Rect(x - 2.6, y + 1.6, x + 2.4, y + 7), paint('#fff7c9'))
        for sd in (-1, 1): ink(c, [(x + sd * 1.5, y - 6), (x + sd * 4, y - 11), (x + sd * 6, y - 12)], 1.5, '#5a3328'); c.drawCircle(x + sd * 2, y - 4.4, 1.3, paint('#ffffff'))
        c.restore()
    def grade(s, c, f):
        W, H = s.W, s.H
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(W, H)], [col('#24447a', .30), col('#ffbd72', .30)])))
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kMultiply, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, H * .5), W * .66, [col('#ffffff'), col('#ffffff'), col('#6c7aa6')], [0, .55, 1])))
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Alphaf=.05, BlendMode=skia.BlendMode.kOverlay, Shader=skia.PerlinNoiseShader.MakeFractalNoise(.7, .7, 2, float(f // 2 % 12), None)))
