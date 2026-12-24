"""Camera, focus, light and grade for the lounge."""
import math, random, skia
import numpy as np
from . import duo, lounge
from .geom import V, lerp, clamp
from .draw import paint, glow, col
from .talk import camera
from .cel import Pen
SMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear); REF = (1513., 1126.)
class Stage:
    def __init__(s, shot, plates):
        s.shot, s.pl = shot, plates; r = random.Random(3); s.motes = [(r.uniform(900, 2700), r.uniform(200, 1700), r.uniform(1.5, 4.5), r.uniform(0, 6.3), r.uniform(.3, 1)) for _ in range(46)]
        n = np.random.default_rng(5).normal(0, 1, (270, 480)); a = np.zeros((270, 480, 4), np.uint8); a[..., :3] = np.clip(128 + n * 26, 0, 255)[..., None]; a[..., 3] = 255; s.grain = skia.Image.fromarray(a, skia.kRGBA_8888_ColorType)
    def draw(s, c, f, P):
        W, H = s.shot['size']; now = P.get('now', P); q, (x, y, w) = camera(s.shot, f); z = W / w; t = f / s.shot['fps']; close = clamp((2900 - w) / 1300)
        def view(par, soft=0): zz = z * lerp(1, .93, 1 - par); c.translate(W / 2, H / 2); c.scale(zz, zz); c.translate(-(REF[0] + (x - REF[0]) * par), -(REF[1] + (y - REF[1]) * par))
        def plate(n, extra=0):
            img, par = s.pl[n]; c.save(); view(par); k = 2.5; p = skia.Paint(AntiAlias=True)
            if extra > .1: p.setImageFilter(skia.ImageFilters.Blur(extra, extra, skia.TileMode.kClamp))
            c.drawImageRect(img, skia.Rect(lounge.X0 * k, lounge.Y0 * k, lounge.X1 * k, lounge.Y1 * k), SMP, p); c.restore()
        def layer(who, blur):
            if q.get('soft') == who: c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur)))
            else: c.save()
        him, her = duo.Him(P['him']), duo.Her(P['her']); plate('room', 9 * close); plate('props', 6 * close)
        c.save(); view(1.0); glow(c, 2020, 900, 1500, '#ffe9b8', .30, skia.BlendMode.kScreen); c.restore()
        reach = P['her']['reach'] > .55
        layer('her', 9); view(1.0); lounge.seat(c, 'her'); duo.her_body(c, her, t, 'back'); duo.her_lock(c, her, t); duo.her_hair_back(c, her, t); duo.her_head(c, her, t); c.restore()
        layer('him', 11); view(1.0); lounge.seat(c, 'him'); duo.him_body(c, him, t, 'back'); lounge.seat(c, 'lap'); duo.him_head(c, him, t); c.restore()
        c.save(); view(1.0); lounge.table(c); c.restore()
        order = [('him', lambda: duo.him_body(c, him, t, 'front')), ('her', lambda: duo.her_body(c, her, t, 'front'))]
        for who, d in (order if reach else order[::-1]): layer(who, 10); view(1.0); d(); c.restore()
        plate('near', 7 * close)
        # window light spilling round the figures, dust in it, then the grade
        c.save(); view(1.0); fl = 1 + .02 * math.sin(t * 2.3) + .012 * math.sin(t * 5.1); glow(c, 1950, 700, 1250, '#ffd48a', .17 * fl, skia.BlendMode.kScreen); glow(c, 60, 1300, 620, '#ffc45e', .22 * fl, skia.BlendMode.kScreen)
        for mx, my, r, ph, a in s.motes: b = a * (.35 + .35 * math.sin(t * .9 + ph)); b > .02 and c.drawCircle(mx + 40 * math.sin(t * .22 + ph) + t * 7, my + 26 * math.sin(t * .31 + ph * 2) - t * 5, r, paint('#fff1c4', b, blur=1.4))
        c.restore(); full = skia.Rect(0, 0, W, H)
        c.drawRect(full, skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [col('#ffb45a', .20), col('#6a3550', .22)])))
        c.drawRect(full, skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, H * .46), W * .68, [col('#1c0a10', 0), col('#1c0a10', 0), col('#1c0a10', .42)], [0, .55, 1])))
        k = f % 7; c.drawImageRect(s.grain, skia.Rect(-k * 31, -k * 17, W * 1.2 - k * 31, H * 1.2 - k * 17), SMP, skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Alphaf=.10))
        a, b = s.shot.get('fade', [0, 0]); N = s.shot['frames']; dk = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0)
        if dk > 0: c.drawRect(full, paint('#0d0608', dk * dk * (3 - 2 * dk)))
