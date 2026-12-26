"""A ruined mountain temple at sundown: painted sky all the way round, a flagstone court in true perspective, broken columns."""
import math, os
import numpy as np, skia, shapely
from .body import V
from .draw import paint
from .figure import rings, silhouette, loops, path, ink, shade_path, CS, NA, smooth
SUN = V(-.62, .42, -.66); SUN = SUN / np.linalg.norm(SUN); PW, PH, E0, E1 = 6144, 1536, -14., 76.; TEX, SPAN = 3400, 40.
PLATES = {'sky': (2, 0), 'ground': (1, 0)}
def noise(w, h, cells, seed, oct=5, wrap=True):
    rng = np.random.RandomState(seed); out = np.zeros((h, w), np.float32); amp = 1.
    for o in range(oct):
        cx = cells * 2 ** o; cy = max(2, int(cx * h / w)); G = rng.rand(cy + 1, cx + 1).astype(np.float32); G[:, -1] = G[:, 0] if wrap else G[:, -1]; x = np.linspace(0, cx, w, endpoint=False); y = np.linspace(0, cy, h, endpoint=False); xi, yi = x.astype(int), y.astype(int); fx, fy = x - xi, y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = G[yi][:, xi] * (1 - fx) + G[yi][:, xi + 1] * fx; b = G[yi + 1][:, xi] * (1 - fx) + G[yi + 1][:, xi + 1] * fx; out += amp * (a * (1 - fy[:, None]) + b * fy[:, None]); amp *= .5
    return (out - out.min()) / np.ptp(out)
HX = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def ramp(t, stops): X = [a for a, _ in stops]; C = np.array([HX(c) for _, c in stops]); return np.stack([np.interp(t, X, C[:, i]) for i in range(3)], -1)
def png(A): return bytes(skia.Image.fromarray(np.dstack([np.clip(A, 0, 255).astype(np.uint8), np.full(A.shape[:2], 255, np.uint8)]).copy(order='C'), skia.ColorType.kRGBA_8888_ColorType).encodeToData())
def brush(M, dx, dy):
    """Ragged brush edges: pull the picture about by noise."""
    h, w = M.shape[:2]; y, x = np.mgrid[0:h, 0:w]; return M[np.clip(y + dy, 0, h - 1).astype(int), (x + dx).astype(int) % w]
def sky():
    az = np.linspace(-180, 180, PW, endpoint=False); el = np.linspace(E1, E0, PH); sa, se = math.degrees(math.atan2(SUN[0], -SUN[2])), math.degrees(math.asin(SUN[1])); A = np.repeat(ramp(el, [(-14, '#e9a074'), (0, '#f7bf86'), (6, '#f9ac78'), (14, '#e58674'), (26, '#a8658a'), (44, '#5d4a86'), (76, '#2b2f63')])[:, None], PW, 1)
    d = np.hypot(((az - sa + 180) % 360 - 180)[None] * np.cos(np.radians(el))[:, None], (el - se)[:, None]); A += (np.array([255, 214, 140]) - A) * np.clip(np.exp(-(d / 20) ** 1.3) * .8, 0, 1)[..., None]
    n1, n2 = (noise(PW, PH, c, s) - .5 for c, s in ((90, 3), (90, 4))); n3 = noise(PW, PH, 26, 8); st = noise(PW, PH, 5, 5, 6); streak = np.clip((brush(noise(PW, PH, 9, 6, 6), n3 * 200, (n3 - .5) * 60) - .55) * 3, 0, 1) * np.interp(el, [8, 18, 34, 60], [0, 1, .8, 0])[:, None]; A += (np.array([255, 178, 140]) - A) * streak[..., None] * .5
    rng = np.random.RandomState(12); y2 = lambda e: (E1 - e) / (E1 - E0) * PH; k = PH / (E1 - E0)
    def heap(cx, base, w, h, tone, seed):
        nonlocal A
        r = np.random.RandomState(seed); s = skia.Surface(PW, PH); L = []; n = int(26 + w * 1.6)
        for i in range(n): u = r.uniform(-1, 1); top = (1 - abs(u) ** 1.6) * (.55 + .45 * math.sin(u * 5 + seed) ** 2); v = r.rand() ** .7 * top; L.append((cx + u * w, base + v * h, (1.3 + 2.6 * (1 - v * .5) * r.uniform(.6, 1)) * w / 22))
        side = 1 if (sa - cx + 180) % 360 - 180 > 0 else -1
        def mask(ox, oy, g):
            c = s.getCanvas(); c.clear(0)
            for X, Y, R in L:
                for wr in (-PW, 0, PW): c.drawCircle(float((X + 180) / 360 * PW + ox * R * k + wr), float(y2(Y) - oy * R * k), float(R * k * g), paint('#ffffff'))
            c.clipRect(skia.Rect.MakeLTRB(0, y2(base) + 200, PW, PH)); m = s.toarray()[..., 3].astype(np.float32) / 255; return brush(m, n1 * 60, n2 * 60)
        low = np.interp(el, [base - 3, base + 1.5], [0, 1])[:, None]
        m = mask(0, 0, 1) * low; A = A + (HX(tone[0]) - A) * m[..., None] * .96                       # the sun is behind them: dark hearts, burning edges
        for sh, col, a in ((w * .20, tone[1], .85), (w * .075, tone[2], .95)):
            q = m * (1 - np.roll(np.pad(m, ((int(sh * k * .8), 0), (0, 0)))[:PH], -side * int(sh * k * .7), 1)); A = A + (HX(col) - A) * q[..., None] * a
    for i, cx in enumerate(range(-176, 184, 24)): heap(cx + rng.uniform(-8, 8), rng.uniform(4, 8), rng.uniform(13, 22), rng.uniform(9, 24), ('#b0688a', '#dd8a86', '#ffd9a8'), 20 + i)
    for i in range(12): heap(rng.uniform(-180, 180), rng.uniform(1, 3), rng.uniform(16, 26), rng.uniform(4, 8), ('#cf8490', '#eda088', '#ffe2b4'), 60 + i)
    for lv, (b, h, col, lit) in enumerate(((1.0, 8.5, '#b87590', '#e59a90'), (-.5, 6., '#865a86', '#b8708a'), (-2, 3.6, '#54406c', '#7c5078'))):
        rg = noise(PW, 4, 14 + lv * 8, 40 + lv, 7)[1]; top = b + h * (rg ** 1.4); m = np.clip((top[None] - el[:, None]) * k / 2, 0, 1); sl = np.gradient(np.convolve(np.pad(rg, 9, 'wrap'), np.ones(19) / 19, 'valid')); cr = np.clip(((sl * 900)[None] + (n3 - .5) * 3 - (top[None] - el[:, None]) * .5), 0, 1); A = A + ((HX(col) + (HX(lit) - HX(col)) * cr[..., None]) - A) * m[..., None]
    A = A + (HX('#dc9480') - A) * np.interp(el, [-6, -1, 5], [1, .55, 0])[:, None, None]; g = (noise(PW, PH, 700, 9, 2) - .5) * 7; return png(A + g[..., None])
def ground():
    n = TEX; px = n / SPAN; rng = np.random.RandomState(5); s = skia.Surface(n, n); c = s.getCanvas(); c.clear(skia.Color(0x7d, 0x5c, 0x62)); mid = n / 2
    R0 = [0, 1.6, 3.0, 4.6, 6.4, 8.4, 10.6, 13.0]
    for i, (a, b) in enumerate(zip(R0, R0[1:])):                                         # a round court laid in rings
        m = max(1, int(2 * math.pi * b / 1.7)); off = rng.rand()
        for j in range(m):
            t0, t1 = (2 * math.pi * (j + off + q) / m for q in (0, 1)); g = .035
            if i > 4 and rng.rand() < (.12 if i == 5 else .34): continue
            T = np.linspace(t0 + g / max(b, .5), t1 - g / max(b, .5), 10); T2 = np.linspace(t0 + g / max(a, .5), t1 - g / max(a, .5), 10)[::-1]; P = np.vstack([np.stack([np.cos(T), np.sin(T)], 1) * (b - g), np.stack([np.cos(T2), np.sin(T2)], 1) * (a + g * (a > 0))]) * px + mid; P += rng.normal(0, 1.6, P.shape); v = rng.uniform(-1, 1); col = tuple(int(x) for x in np.array([0xb8, 0x8d, 0x86]) + v * np.array([15, 13, 9])); p = path([P]); q = skia.Paint(Color=skia.Color(*col), AntiAlias=True); c.drawPath(p, q)
            c.save(); c.clipPath(p, True); c.clipPath(shade_path(p, 5, 6), skia.ClipOp.kDifference, True); c.drawPath(p, paint('#e0b4a0', .9)); c.restore(); c.save(); c.clipPath(p, True); c.clipPath(shade_path(p, -6, -7), skia.ClipOp.kDifference, True); c.drawPath(p, paint('#7d5766', .8)); c.restore(); ink(c, P, 5, '#4a3040')
            if rng.rand() < .45:                                                         # an old crack
                q0 = P.mean(0) + rng.normal(0, .3 * px, 2); th = rng.uniform(0, 7); W = [q0]
                for _ in range(rng.randint(4, 9)): th += rng.normal(0, .6); W.append(W[-1] + np.array([math.cos(th), math.sin(th)]) * px * .17)
                c.save(); c.clipPath(p, True); ink(c, np.array(W), 4.5, '#5a3a4a', False, (.1, .8)); c.restore()
    for _ in range(2600):                                                                # grass in the joints and all round
        r = SPAN / 2 * math.sqrt(rng.rand()); 
        if r < 7.5 and rng.rand() < .93: continue
        t = rng.uniform(0, 7); x, y = mid + r * px * math.cos(t), mid + r * px * math.sin(t); z = rng.uniform(10, 34); col = ['#8c7a4e', '#6f6348', '#a98a56', '#5c5046'][rng.randint(4)]
        for q in range(5): a = rng.uniform(0, 6.3); ink(c, np.array([[x, y], [x + math.cos(a) * z * .5, y + math.sin(a) * z * .5], [x + math.cos(a + .4) * z, y + math.sin(a + .4) * z]]), 6, col, False, (0, .8))
    A = s.toarray()[..., [2, 1, 0]].astype(np.float32) if s.imageInfo().colorType() == skia.ColorType.kBGRA_8888_ColorType else s.toarray()[..., :3].astype(np.float32); big = noise(n, n, 7, 2, 6, False); yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - mid, yy - mid) / px; A *= (.86 + .28 * big)[..., None]; A = A + (HX('#94705f') * (.8 + .4 * big)[..., None] - A) * np.clip((r - 11 + (big - .5) * 6) / 3, 0, 1)[..., None] * .75; A = A + (HX('#a87a68') - A) * np.clip((r - 14) / 5, 0, 1)[..., None]; return png(A + (noise(n, n, 500, 3, 2, False)[..., None] - .5) * 16)
def build(n): return n, {'sky': sky, 'ground': ground}[n](), 0
# ---------------------------------------------------------------- columns
def columns():
    rng = np.random.RandomState(3); out = []
    for i in range(14):
        a = i / 14 * 2 * math.pi + .22; r = 11.6; h = [5.2, 1.3, 4.4, 5.2, 2.4, .7, 5.2, 3.4, 5.2, 1.0, 4.8, 2.0, 5.2, 3.0][i]; out.append((r * math.cos(a), r * math.sin(a), h, i))
    return out
COLS = columns()
def column(cam, c, x, z, h, i, haze):
    P = V(x, 0, z); d = -cam.view(P + V(0, 1, 0))[2]
    if d < 1.2: return
    rng = np.random.RandomState(i); ys = np.array([0, .30, .30, .42, .42, h * .5, h] + ([h, h + .12, h + .12, h + .42] if h > 5 else [])); rs = np.array([.72, .72, .60, .56, .46, .43, .40] + ([.52, .56, .66, .66] if h > 5 else [])); C = np.array([P + V(0, y, 0) for y in ys]); R = rings(C, V(1, 0, 0)[None] * rs[:, None], V(0, 0, 1)[None] * rs[:, None]); m = cam.F / d; mix = lambda s: '#%02x%02x%02x' % tuple(int(v) for v in HX(s) + (HX('#e8a489') - HX(s)) * haze)
    if h <= 5: R[-1][:, 1] += rng.uniform(-.35, .25, NA); R[-1][:, 1] = np.convolve(np.r_[R[-1][-1, 1], R[-1][:, 1], R[-1][0, 1]], [.25, .5, .25], 'valid')
    g = silhouette(cam, R[:7]); L = cam.R @ SUN; l2 = np.array([L[0], -L[1]]); l2 /= np.linalg.norm(l2); W = max(1., min(6, m * .012))
    for k_, seg in enumerate([R[4:7], R[2:4], R[0:2]] + ([R[7:9], R[9:11]] if h > 5 else [])):
        p = path(loops(silhouette(cam, seg))); c.drawPath(p, paint(mix('#a87a7c'))); c.save(); c.clipPath(p, True); w = rs[4] * m
        if k_ == 0:
            for t in range(NA):
                a, b = seg[0][t], seg[-1][t]; nn = CS[t]
                if nn[0] * (cam.pos[0] - x) + nn[1] * (cam.pos[2] - z) > .4: q = cam.proj(np.array([a, (a + b) / 2, b]))[0]; c.drawPath(path([np.vstack([q, q[::-1] + [w * .13, 0]])]), paint(mix('#7a5268')))
        c.clipPath(shade_path(p, l2[0] * w * 1.15, 0), skia.ClipOp.kDifference, True); c.drawPath(p, paint(mix('#6b4760'), .72)); c.restore(); c.save(); c.clipPath(p, True); c.clipPath(shade_path(p, -l2[0] * w * .14, -l2[1] * w * .08), skia.ClipOp.kDifference, True); c.drawPath(p, paint(mix('#ffd9a6'))); c.restore(); [ink(c, l, W, mix('#3a2436'), seed=i) for l in loops(silhouette(cam, seg))]
    if h <= 5: q = cam.proj(R[6])[0]; (cam.pos[1] > h) and (c.drawPath(path([q]), paint(mix('#d6a892'))), ink(c, q, W, mix('#3a2436')))
class Set:
    def __init__(s, plates): s.sky, s.gr = plates['sky'][0], plates['ground'][0]
    def back(s, c, cam):
        """Sky and floor. Everything here is behind the action."""
        W, H = cam.size; c.clear(skia.Color(0xdc, 0x94, 0x80)); f = -cam.R[2]; az = math.degrees(math.atan2(f[0], -f[2])); el = math.degrees(math.asin(max(-1, min(1, f[1])))); z = cam.F * math.pi / 180 / (PH / (E1 - E0)); up = cam.R @ V(0, 1, 0); c.save(); c.translate(*cam.c); c.rotate(math.degrees(math.atan2(up[0], up[1]))); c.scale(z, z); x = (az + 180) / 360 * PW; y = (E1 - el) / (E1 - E0) * PH; o = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        for k in (-1, 0, 1): c.drawImageRect(s.sky, skia.Rect.MakeXYWH(-x + k * PW, -y, PW + 1, PH), o)
        c.drawRect(skia.Rect.MakeLTRB(-9000, -y - 4000, 9000, -y + 2), paint('#2b2f63')); c.restore()
        e = cam.R @ V(0, 1, 0); u2 = np.array([up[0], -up[1]]); u2 = u2 / (np.linalg.norm(u2) + 1e-9)                        # the plain, from the horizon down
        hz = cam.F * math.tan(math.radians(-el)) if abs(el) < 80 else 0; q = np.array(cam.c) + u2 * hz; t = np.array([-u2[1], u2[0]]); g = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*map(float, q)), skia.Point(*map(float, q - u2 * H * .28))], [skia.Color(0xe6, 0xa2, 0x88), skia.Color(0xa8, 0x7a, 0x68)])); c.drawPath(path([np.array([q + t * 9000, q - t * 9000, q - t * 9000 - u2 * 9000, q + t * 9000 - u2 * 9000])]), g)
        k = SPAN / TEX; o0 = V(-SPAN / 2, 0, -SPAN / 2) - cam.pos; A = cam.R @ np.stack([V(k, 0, 0), V(0, 0, k), o0], 1); M = np.array([cam.F * A[0] - cam.c[0] * A[2], -cam.F * A[1] - cam.c[1] * A[2], -A[2]]); M = M / abs(M[2, 2]) if abs(M[2, 2]) > 1e-9 else M
        if cam.pos[1] > .02: c.save(); c.concat(skia.Matrix(M.flatten().tolist())); c.drawImageRect(s.gr, skia.Rect.MakeWH(TEX, TEX), o); c.restore()
        fog = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*map(float, q + u2 * H * .03)), skia.Point(*map(float, q - u2 * H * .10))], [skia.Color(0xf4, 0xb8, 0x90, 0), skia.Color(0xf0, 0xb0, 0x8c, 200), skia.Color(0xe0, 0x9c, 0x88, 0)], [0, .23, 1])); c.drawPath(path([np.array([q + t * 9000 + u2 * H * .03, q - t * 9000 + u2 * H * .03, q - t * 9000 - u2 * H * .1, q + t * 9000 - u2 * H * .1])]), fog)
    def props(s, cam):
        """(depth, draw) for everything the fighters can pass in front of or behind."""
        L = []
        for x, z, h, i in COLS:
            d = -cam.view(V(x, 1, z))[2]
            if d > 1.2: L.append((d, lambda c, x=x, z=z, h=h, i=i, d=d: column(cam, c, x, z, h, i, min(.62, max(0, (d - 7) / 34)))))
        return L
