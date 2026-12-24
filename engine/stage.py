"""Set, light and lens: painted parallax layers, multiplane camera, character lighting, final grade."""
import math, random, skia
import numpy as np
from .geom import V, lerp, spline, tube, clamp
from .draw import *
from . import rig_kid
from .performance import fly_at

from .forest import XW, YT, YB
from .space import TILT

LIN = skia.SamplingOptions(skia.FilterMode.kLinear)                              # blurred plates have no detail for cubic filtering to keep
SMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())
class Stage:
    def __init__(s, shot, layers): s.shot = shot; s.L = layers; s.W, s.H = shot['size']; s.R = random.Random(5); s.motes = [(s.R.uniform(-900, 900), s.R.uniform(-560, 10), s.R.uniform(.5, 1.6), s.R.uniform(0, 6.28), s.R.uniform(.6, 1.35)) for _ in range(46)]
    def cam(s, f):
        K = np.array(s.shot['camera'], float); i = int(np.clip(np.searchsorted(K[:, 0], f, 'right') - 1, 0, len(K) - 2)); u = clamp((f - K[i, 0]) / (K[i + 1, 0] - K[i, 0])); u = u * u * u * (u * (6 * u - 15) + 10)
        x, y, z = lerp(K[i, 1:], K[i + 1, 1:], u); t = f / 24; return x + 1.6 * math.sin(t * .9), y + 1.1 * math.sin(t * 1.3 + 1), z
    def view(s, c, cam, p):
        x, y, z = cam; zz = 1.26 + (z - 1.26) * (.35 + .65 * p); c.translate(s.W / 2, s.H / 2); c.scale(zz, zz); c.translate(-x * p, -(-270 + (y + 270) * p))
    @staticmethod
    def own(c, p): c.translate(p['hx'], TILT * p['rz']); c.scale(p['k'], p['k']); c.translate(-p['hx'], 0)      # the character's place in depth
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
        gl = np.interp(f, *zip(*s.shot['prop'].get('glow', [[0, 1], [1, 1]]))); pulse *= float(gl); kk = pose['k']; hx = pose['hx']; gy = TILT * pose['rz']
        c.save(); s.view(c, cam, 1.0); g = clamp(1 - (-20 - fly[1]) / 620); 
        c.save(); c.translate(float(fly[0]), 24); c.scale(1, .16); glow(c, 0, 0, 330, '#ffcf6a', .42 * g * pulse, skia.BlendMode.kPlus); c.restore(); s.own(c, pose)
        for k in 'LR':                                                     # contact shadows shrink as the foot lifts
            l = pose['legs'][k]; a = l['ankle']; h = clamp((-24 - a[1]) / 30); sf = math.sin(l['face']); w = 26 + 12 * abs(sf) - 6 * h; x = float(a[0]) + 8 * sf; y = float(a[2]) * TILT + 3 * math.cos(l['face']); c.drawOval(skia.Rect(x - w, y - 4, x + w, y + 9), paint('#1c2b48', .5 * (1 - .7 * h), blur=3))
        c.save(); c.translate(hx - 16, 5); c.scale(1, .13); c.drawCircle(0, 0, 92, paint('#1c2b48', .42, blur=16)); c.restore(); c.restore()
        held = float(pose['now']['land']['hands']) * clamp((float(gl) - .5) * 2); gloom = clamp(1 - float(gl)) if 'glow' in s.shot['prop'] else 0.0      # the light is a character: the forest dims and warms with it
        if gloom > .01: c.drawRect(skia.Rect(0, 0, W, H), paint('#16224a', .34 * gloom))
        if held > .01: c.save(); s.view(c, cam, 1.0); glow(c, fly[0], fly[1], 640, '#ffb547', .50 * held, skia.BlendMode.kScreen, ((0, 1), (.3, .55), (.65, .16), (1, 0))); c.restore()
        # ---- character on its own cel, then lit as a whole
        zc = cam[2]; ox = int(max(0, min(W - 2, W / 2 + (hx - 235 * kk - cam[0]) * zc))); oy = int(max(0, min(H - 2, H / 2 + (gy - 500 * kk - cam[1]) * zc)))      # only the area the character can occupy
        FW, FH = W, H; W = int(max(2, min(W, FW / 2 + (hx + 235 * kk - cam[0]) * zc) - ox)); H = int(max(2, min(H, FH / 2 + (gy + 45 * kk - cam[1]) * zc) - oy))
        S = skia.Surface(W, H); d = S.getCanvas(); d.clear(0); d.save(); d.translate(-ox, -oy); s.view(d, cam, 1.0); s.own(d, pose); rig_kid.draw(d, pose); d.restore(); cel = S.makeImageSnapshot()
        z = cam[2]; d.save(); d.resetMatrix(); atop = skia.BlendMode.kSrcATop
        d.drawRect(skia.Rect(0, 0, W, H), paint('#4b3c86', .13, blend=atop))
        d.translate(-ox, -oy); s.view(d, cam, 1.0); s.own(d, pose); d.drawRect(skia.Rect(-3000, -210, 3000, 100), skia.Paint(BlendMode=atop, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -210), skia.Point(0, 0)], [col('#33306e', 0), col('#33306e', .32)]))); d.restore()
        def rim(color, dx, dy, blur, a):
            r = skia.Surface(W, H); q = r.getCanvas(); q.clear(0); q.drawImage(cel, 0, 0, skia.SamplingOptions(), skia.Paint(ColorFilter=skia.ColorFilters.Blend(col(color), skia.BlendMode.kSrcIn)))
            q.drawImage(cel, dx * z, dy * z, skia.SamplingOptions(), skia.Paint(BlendMode=skia.BlendMode.kDstOut, ImageFilter=skia.ImageFilters.Blur(blur, blur) if blur else None)); d.drawImage(r.makeImageSnapshot(), 0, 0, skia.SamplingOptions(), skia.Paint(Alphaf=a, BlendMode=atop))
        rim('#ffd99a', -3.4, 2.6, 1.2, .85)
        v = fly - V(pose['hx'] + (pose['head'][0] - hx) * kk, gy + pose['head'][1] * kk); dist = math.hypot(*v); near = clamp(1.25 - dist / 520)
        if near > 0: u = v / max(dist, 1) * -7; rim('#ffd36b', float(u[0]), float(u[1]), 5, .55 * near * pulse)
        d.save(); d.translate(-ox, -oy); s.view(d, cam, 1.0); d.drawCircle(float(fly[0]), float(fly[1]), 0.1 if behind else 270, skia.Paint(BlendMode=atop, Shader=skia.GradientShader.MakeRadial(skia.Point(*map(float, fly)), 270, [col('#ffd873', .50 * pulse), col('#ffb84f', .20 * pulse), col('#ffb84f', 0)], [0, .4, 1]))); d.restore()
        def bug(): c.save(); s.view(c, cam, 1.0); k = 1 + depth / 900; c.translate(*map(float, fly)); c.scale(k, k); s.firefly(c, V(0, 0), t, pulse, land, float(gl)); c.restore()
        if behind: bug()
        if gloom > .01: d.drawRect(skia.Rect(0, 0, W, H), paint('#1a2550', .20 * gloom, blend=atop))
        if held > .01:                                                              # firelight on the face and chest
            d.save(); d.translate(-ox, -oy); s.view(d, cam, 1.0); d.drawCircle(float(fly[0]), float(fly[1]), 330, skia.Paint(BlendMode=atop, Shader=skia.GradientShader.MakeRadial(skia.Point(*map(float, fly)), 330, [col('#ffdc7c', .16 * held), col('#ffc45c', .34 * held), col('#ffb84f', .12 * held), col('#ffb84f', 0)], [0, .30, .65, 1]))); d.restore()
        c.drawImage(S.makeImageSnapshot(), ox, oy); W, H = FW, FH
        # ---- firefly
        if not behind: bug()
        c.save(); s.view(c, cam, 1.0)
        for i, (x, y, r, ph, sp) in enumerate(s.motes):
            q = V(x + 26 * math.sin(t * sp * .6 + ph), y - 14 * t * sp * .5 + 16 * math.sin(t * sp + ph)); glow(c, q[0], q[1], 9 * r, '#ffe39a', .55 * max(0, math.sin(t * sp * 1.3 + ph)), skia.BlendMode.kPlus)
        c.restore(); s.plate(c, 'fore', cam); s.grade(c, f)
    def firefly(s, c, q, t, pulse, land, lit=1.0):
        x, y = map(float, q); glow(c, x, y, 150, '#ffc04a', .36 * pulse); glow(c, x, y + 4, 40 - 14 * land, '#ffd76a', .42 * pulse); fl = math.sin(t * 95) * (1 - .8 * land); c.save(); c.translate(x, y); c.scale(1.45, 1.45); c.translate(-x, -y)
        for sd in (-1, 1): c.save(); c.translate(x, y - 4); c.rotate(sd * (34 + 20 * fl)); c.drawOval(skia.Rect(-3.4, -15, 3.4, 0), paint('#fffbe6', .72)); c.restore()
        c.drawOval(skia.Rect(x - 4.4, y - 7, x + 4.4, y + 1), paint('#5a3328')); c.drawOval(skia.Rect(x - 6, y - 3, x + 6, y + 9.4), paint('#8a4a1c')); c.drawOval(skia.Rect(x - 4.8, y - 1.8, x + 4.8, y + 8.2), paint(mix('#6d5238', '#ffc63a', clamp(lit * 1.15 - .12)))); c.drawOval(skia.Rect(x - 2.6, y + 1.6, x + 2.4, y + 7), paint(mix('#8a6a42', '#fff7c9', clamp(lit * 1.25 - .2))))
        for sd in (-1, 1): ink(c, [(x + sd * 1.5, y - 6), (x + sd * 4, y - 11), (x + sd * 6, y - 12)], 1.5, '#5a3328'); c.drawCircle(x + sd * 2, y - 4.4, 1.3, paint('#ffffff'))
        c.restore()
    def grade(s, c, f):
        W, H = s.W, s.H
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(W, H)], [col('#24447a', .30), col('#ffbd72', .30)])))
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kMultiply, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, H * .5), W * .66, [col('#ffffff'), col('#ffffff'), col('#6c7aa6')], [0, .55, 1])))
        fd = s.shot.get('fade', [0, 0]); N = s.shot['frames']; dk = max(1 - f / fd[0] if fd[0] else 0, 1 - (N - 1 - f) / fd[1] if fd[1] else 0, 0)
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Alphaf=.05, BlendMode=skia.BlendMode.kOverlay, Shader=skia.PerlinNoiseShader.MakeFractalNoise(.7, .7, 2, float(f // 2 % 12), None)))
        if dk > 0: c.drawRect(skia.Rect(0, 0, W, H), paint('#070b18', dk * dk * (3 - 2 * dk)))
