"""An open rehearsal stage for built characters: painted wall, window light, floor, contact shadows, camera."""
import math, random, skia
import numpy as np
from .geom import V, lerp, clamp
from .draw import paint, glow, col, poly, smooth_path, mix, ink
from .talk import camera
from .lounge import G, pot_plant, dab, leaf
SMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear); X0, X1, Y0, Y1 = -24, 24, -17, 7; U = 78; PLATES = dict(room=(U, .86, 3.0), props=(U, .95, 1.6))
def room(c, r):
    R = lambda x0, y0, x1, y1, p: c.drawRect(skia.Rect(x0, y0, x1, y1), p if isinstance(p, skia.Paint) else paint(p)); R(X0, Y0, X1, -1.9, G((0, Y0), (0, -1.9), '#c98a5a', '#e2a86c', '#efc389')); c.save(); c.scale(.05, .05); dab(c, r, 0, -170, 480, 110, ['#f2c78d', '#dda066', '#f7d49c', '#cf8f5a'], 420, 26, .10); c.restore()
    c.drawCircle(-1, -7.2, 6.4, paint('#f6d79f', .55)); c.drawCircle(-1, -7.2, 4.9, paint('#fbe6b8', .55))                            # painted sun on the wall
    for x in (-21, -14.2, 13.6, 20.4):
        R(x - 2.3, -14.6, x + 2.3, -4.4, '#7c4630'); 
        for i in (0, 1):
            for j in range(3): a, b = x - 2.05 + i * 2.1, -14.3 + j * 3.3; R(a, b, a + 2.0, b + 3.1, G((0, b), (0, b + 3.1), '#fff8ea', '#fdeecb'))
        c.save(); c.clipRect(skia.Rect(x - 2.05, -14.3, x + 2.1, -4.6)); c.scale(.05, .05); dab(c, r, x * 20, -120, 34, 26, ['#cfd57f', '#e4e4a0', '#b5c468'], 34, 13, .5); c.restore(); R(x - .06, -14.6, x + .06, -4.4, '#7c4630'); R(x - 2.6, -4.5, x + 2.6, -4.1, '#a0623f')
    R(X0, -2.35, X1, -1.9, '#8a4e33'); R(X0, -2.35, X1, -2.25, '#d9945f'); R(X0, -1.9, X1, Y1, G((0, -1.9), (0, Y1), '#c17d4f', '#a9633e', '#7b4030'))
    for i in range(16): y = -1.9 + (i / 16) ** 1.7 * 9; R(X0, y, X1, y + .015 + .004 * i, paint('#6d3626', .55)); [R(q, y, q + .03, y + .1 + .09 * i, paint('#6d3626', .4)) for q in [r.uniform(X0, X1) for _ in range(7)]]
    for x in (-17, -9.5, 17.5, 25): c.drawPath(poly([(x, -1.7), (x + 4, -1.7), (x + 7.5, 5), (x + 1.8, 5)]), paint('#ffe2a4', .26, blur=.25))
def props(c, r):
    R = lambda x0, y0, x1, y1, p: c.drawRect(skia.Rect(x0, y0, x1, y1), paint(p)); c.save(); c.translate(-18.2, -.9); c.scale(.045, .045); pot_plant(c, r, 0, 0, 1.55, 40); c.translate(805, 0); pot_plant(c, r, 0, 0, 1.75, 46); c.restore()
    for x in (-11.4, 11.6): s = 1 if x < 0 else -1; ink(c, [(x, -.9), (x, -8.4)], .16, '#3b2a2c', taper=(0, 0)); [ink(c, [(x, -2.2), (x + d, -.8)], .13, '#3b2a2c', taper=(0, 0)) for d in (-1, 0, 1)]; c.save(); c.translate(x, -8.7); c.rotate(24 * s); c.drawRoundRect(skia.Rect(-.9, -.95, .9, .95), .2, .2, paint('#4a3638')); c.drawRoundRect(skia.Rect(-.68, -.75, .68, .75), .12, .12, paint('#fff1c4')); c.restore(); glow(c, x, -8.7, 4.6, '#ffdc92', .5, skia.BlendMode.kScreen)
def build(name):
    res, par, blur = PLATES[name]; s = skia.Surface(int((X1 - X0) * res), int((Y1 - Y0) * res)); c = s.getCanvas(); c.clear(0); c.scale(res, res); c.translate(-X0, -Y0); globals()[name](c, random.Random(5)); img = s.makeImageSnapshot(); q = skia.Surface(img.width(), img.height()); q.getCanvas().clear(0); q.getCanvas().drawImage(img, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur, skia.TileMode.kClamp))); return name, bytes(q.makeImageSnapshot().encodeToData()), par
class Stage:
    def __init__(s, shot, plates): from .cast import Actor; s.shot, s.pl = shot, plates; s.act = {k: Actor(a['char']) for k, a in shot['actors'].items()}; r = random.Random(8); s.motes = [(r.uniform(-14, 14), r.uniform(-10, 0), r.uniform(.012, .04), r.uniform(0, 6.3)) for _ in range(50)]
    def draw(s, c, f, P):
        from .play import persp, ground
        W, H = s.shot['size']; q, (x, y, w) = camera(s.shot, f); z = W / w; t = f / s.shot['fps']; close = clamp((26 - w) / 14)
        def view(par=1.0): k = z * lerp(1, .90, (1 - par) * 5); c.translate(W / 2, H / 2); c.scale(k, k); c.translate(-x * par, -(-4.2 + (y + 4.2) * par))
        for n in ('room', 'props'): img, par = s.pl[n]; c.save(); view(par); b = close * (7 if n == 'room' else 4) / z; c.drawImageRect(img, skia.Rect(X0, Y0, X1, Y1), SMP, skia.Paint(ImageFilter=skia.ImageFilters.Blur(b, b, skia.TileMode.kClamp)) if b * z > .3 else skia.Paint()); c.restore()
        c.save(); view(); who = sorted((k for k in s.act if k in P), key=lambda k: P[k]['z']); at = {}
        for k in who:
            p = P[k]; a = s.act[k]; K = persp(p['z']) * a.k0; g = (p['x'] * persp(p['z']), ground(p['z'])); at[k] = (g, K)
            for sd in 'LR': o = p['feet'][sd][0]; c.drawOval(skia.Rect.MakeXYWH(g[0] + (o[0] - .62) * K, g[1] + (o[2] * .10 - .10) * K, 1.24 * K, .26 * K), paint('#3a1420', .34 * clamp(1 + o[1]), blur=.09))
            c.drawPath(poly([(g[0] - .7 * K, g[1]), (g[0] + .7 * K, g[1]), (g[0] + 2.9 * K, g[1] + 1.05 * K), (g[0] + 1.3 * K, g[1] + 1.15 * K)]), paint('#4a1c22', .16, blur=.22))
        for k in who:
            soft = k in q.get('soft', []); soft and c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(8 / z * 1.0, 8 / z * 1.0))); s.act[k].draw(c, P[k], *at[k]); soft and c.restore()
        for mx, my, r, ph in s.motes: b = .32 + .3 * math.sin(t * .9 + ph); c.drawCircle(mx + .5 * math.sin(t * .25 + ph) + t * .05, my + .3 * math.sin(t * .33 + ph * 2), r, paint('#fff1c4', b, blur=.012))
        glow(c, -9, -10, 15, '#ffe0a0', .16, skia.BlendMode.kScreen); c.restore(); full = skia.Rect(0, 0, W, H)
        c.drawRect(full, skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [col('#ffc070', .20), col('#5a3050', .20)]))); c.drawRect(full, skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, H * .46), W * .68, [col('#1c0a10', 0), col('#1c0a10', 0), col('#1c0a10', .34)], [0, .6, 1])))
        a, b = s.shot.get('fade', [0, 0]); N = s.shot['frames']; dk = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0)
        if dk > 0: c.drawRect(full, paint('#0d0608', dk * dk * (3 - 2 * dk)))
