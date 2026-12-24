"""The lounge: a warm, backlit room. Drawn in reference units (1211 wide), painted onto soft-focus plates."""
import math, random, skia
import numpy as np
from .geom import V, lerp, spline, tube
from .draw import paint, ink, poly, mix, col, glow, smooth_path, op
from .cel import Pen, stroke, LINE
X0, X1, Y0, Y1 = -330, 1560, -90, 960
PLATES = dict(room=(1.5, .80, 3.2), props=(2.0, .93, 1.5), near=(1.6, 1.0, 1.3))    # px per unit, parallax, defocus
def G(p0, p1, *cs): return skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], [col(c) for c in cs]))
def R(c, x0, y0, x1, y1, p): c.drawRect(skia.Rect(x0, y0, x1, y1), p if isinstance(p, skia.Paint) else paint(p))
def dab(c, r, x, y, w, h, cs, n, s, a=.4):
    for _ in range(n): u, v = r.gauss(0, .45), r.gauss(0, .45); q = s * r.uniform(.5, 1.5); c.drawOval(skia.Rect(x + u * w - q, y + v * h - q * .7, x + u * w + q, y + v * h + q * .7), paint(r.choice(cs), a))
def leaf(c, r, a, d, L, w, dk, lt):
    d = np.array(d, float); a = np.array(a, float); m = a + d * L * .55 + V(0, -L * .10); e = a + d * L + V(0, L * .12); T = tube([a, m, e], [w * .25, w, w * .8, .4], n=10); P = poly(T); c.drawPath(P, paint(dk)); c.save(); c.clipPath(P, True); S = skia.Path(P); S.offset(w * .5, w * .8); c.drawPath(op(P, S, '-'), paint(lt)); c.restore(); ink(c, [a, m, e], w * .16, mix(dk, '#0c1208', .5), .7, (.1, .6))
def curtain(c, r, x0, x1, sw, y1, lo, hi, dk):
    n = 11
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        def edge(u): return [V(lerp(x0, x1, u) + sw * (max(y, 0) / y1) ** 1.6 * (1 - .15 * u) + 3 * math.sin(y * .012 + i), y) for y in np.linspace(-90, y1, 12)]
        A, B = spline(edge(u0), n=4), spline(edge(u1 + .02), n=4); P = poly(np.vstack([A, B[::-1]])); xa, xb = lerp(x0, x1, u0), lerp(x0, x1, u1); c.save(); c.clipPath(P, True); c.drawPath(P, paint(lo)); M = lerp(A, B, .28); c.drawPath(poly(np.vstack([M, lerp(A, B, .62)[::-1]])), paint(hi, .85, 4)); c.drawPath(poly(np.vstack([lerp(A, B, .80), B[::-1]])), paint(dk, .85, 5))
        for y in range(-90, int(y1), 13): c.drawRect(skia.Rect(xa - 200, y, xb + 200, y + 5), paint(dk, .16))
        c.restore()
def pot_plant(c, r, x, y, s, n=22):
    c.drawPath(poly([(x - 30 * s, y - 44 * s), (x + 30 * s, y - 44 * s), (x + 23 * s, y), (x - 23 * s, y)]), G((x - 30 * s, 0), (x + 30 * s, 0), '#c9764a', '#a4532f', '#7d3b23')); R(c, x - 33 * s, y - 52 * s, x + 33 * s, y - 38 * s, '#b9663f')
    for i in range(n): a = -math.pi / 2 + r.uniform(-1.5, 1.5); leaf(c, r, (x + r.uniform(-14, 14) * s, y - 48 * s), (math.cos(a), math.sin(a)), r.uniform(38, 76) * s, 5.5 * s, r.choice(('#3d5a26', '#4d6c2c', '#2f4a22')), '#92a94a')
def room(c, r):
    R(c, X0, Y0, X1, Y1, G((0, -40), (0, 860), '#f0a04c', '#e8934a', '#cf7840')); dab(c, r, 700, 60, 900, 90, ['#f7b65e', '#f3a852', '#e0883f'], 90, 60, .10)
    R(c, X0, Y0, 92, Y1, G((X0, 0), (92, 0), '#8a5a3e', '#a97a56', '#b98860')); R(c, 92, Y0, 137, Y1, G((92, 0), (137, 0), '#7d4128', '#b5714a', '#6d3320')); R(c, 137, Y0, 420, Y1, G((137, 0), (420, 0), '#7a442f', '#9a5a38', '#b86b3c'))
    # window and the garden outside
    R(c, 372, 140, 1050, 716, '#a35a34'); R(c, 372, 140, 1050, 150, '#e09a55'); R(c, 392, 176, 1022, 690, G((0, 176), (0, 690), '#fdf6ec', '#fdf3e2', '#fbe9c8')); c.save(); c.clipRect(skia.Rect(392, 176, 1022, 690), True); c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(12, 12)))
    dab(c, r, 470, 330, 110, 170, ['#f5ec95', '#eee386', '#f9f2ae'], 150, 26, .45); dab(c, r, 480, 540, 90, 70, ['#c9cf78', '#b5c069', '#dfe08d'], 90, 20, .45); dab(c, r, 965, 570, 70, 90, ['#dfe07e', '#c3cb68', '#aebb5f'], 130, 18, .45); dab(c, r, 990, 640, 60, 40, ['#9aad58', '#b3c066'], 60, 14, .4); dab(c, r, 730, 660, 170, 26, ['#eadfa0', '#d8d592'], 60, 18, .3); c.restore(); c.restore()
    for x0, x1 in ((560, 602),): R(c, x0, 160, x1, 700, G((x0, 0), (x1, 0), '#8a4a2c', '#b26a40', '#8a4a2c'))
    for x in (478, 852): R(c, x, 176, x + 5, 690, '#d2a176')
    R(c, 392, 452, 1022, 461, '#c99467'); R(c, 372, 160, 1050, 178, '#99532f'); R(c, 1012, 160, 1050, 716, G((1012, 0), (1050, 0), '#8a4a2c', '#a5603a')); R(c, 340, 682, 1090, 706, G((0, 682), (0, 706), '#f0ad62', '#b96a3a'))
    # wall art, shelf, books, plant
    c.save(); c.translate(-6, 0); R(c, 158, 282, 240, 372, '#8a4c2f'); R(c, 167, 291, 231, 363, '#dfc9a4'); R(c, 167, 330, 231, 363, '#5f9a94'); c.drawPath(poly([(167, 345), (190, 315), (212, 338), (231, 322), (231, 363), (167, 363)]), paint('#d98a52')); c.restore()
    for y in (268, 372): R(c, X0, y, 128, y + 26, G((0, y), (0, y + 26), '#a7714a', '#6f3e28')); R(c, X0, y + 26, 128, y + 40, paint('#3a1f18', .35, 5))
    R(c, 116, 268, 128, 398, '#8d5a3b'); c.drawPath(poly([(12, 398), (24, 398), (24, 460), (14, 460)]), paint('#35201c')); x = X0 + 10
    while x < 22: w = r.uniform(9, 17); h = r.uniform(48, 68); R(c, x, 372 - h, x + w, 372, r.choice(('#c2583a', '#d9a24d', '#46656a', '#7c3a33', '#e0cfae', '#39424f'))); x += w + 1.5
    for x, h in ((78, 58), (89, 50), (99, 56), (108, 46)): R(c, x, 372 - h, x + 9, 372, r.choice(('#3b3a44', '#59606a', '#8c8a86')))
    pot_plant(c, r, 72, 290 - 22, 1.0, 34); pot_plant(c, r, 52, 372, .55, 16); pot_plant(c, r, -120, 268, .9, 26); curtain(c, r, 236, 384, -14, 760, '#c9722f', '#f0a548', '#8a431f')
    # lamp and side table
    R(c, X0, 596, 142, 640, '#5b2a1e'); R(c, X0, 588, 142, 600, '#8a4a30'); c.drawPath(smooth_path([(20, 592), (14, 575), (34, 560), (44, 560), (62, 575), (58, 592)]), paint('#e8cfa8')); c.drawPath(poly([(-14, 566), (4, 474), (78, 474), (96, 566)]), G((0, 474), (0, 566), '#ffd86e', '#ffe9a0', '#f2b64c')); c.drawPath(smooth_path([(118, 592), (122, 540), (134, 500), (140, 470), (150, 505), (146, 592)]), paint('#4a241b'))
    # sofa back, seen between them and to the left
    c.drawPath(smooth_path([(X0, 616), (-60, 604), (110, 606), (180, 640), (200, 900), (X0, 900)]), G((0, 604), (0, 800), '#ef8d58', '#c9583a', '#8a2f22')); R(c, X0, 865, X1, Y1, '#8a4a2c')
    c.drawPath(smooth_path([(620, 838), (900, 800), (1300, 815), (1560, 840), (1560, 960), (620, 960)]), G((0, 800), (0, 900), '#d3683f', '#9d3a28'))
    curtain(c, r, 988, 1270, 34, 800, '#d9883a', '#f8c26a', '#a55726'); R(c, 1296, Y0, X1, Y1, G((1296, 0), (X1, 0), '#8f5333', '#6d3a26')); R(c, 1288, Y0, 1300, Y1, '#5b2d1c'); R(c, 1360, 250, 1500, 420, '#6b3421'); R(c, 1372, 262, 1488, 408, '#d8b98a'); c.drawCircle(1430, 340, 42, paint('#c8643a')); R(c, 1372, 350, 1488, 408, '#50706a')
    for x, y, k in ((545, 88, 1.0), (693, 82, 1.0), (-70, 60, .9), (1180, 74, 1.0)):
        R(c, x - 2, Y0, x + 2, y - 44 * k, '#4a2a20'); R(c, x - 12 * k, y - 52 * k, x + 12 * k, y - 36 * k, '#5a4238'); glow(c, x, y, 150, '#ffcf70', .55, skia.BlendMode.kScreen); c.drawPath(smooth_path([(x - 22 * k, y - 34 * k), (x - 38 * k, y), (x - 30 * k, y + 34 * k), (x, y + 43 * k), (x + 30 * k, y + 34 * k), (x + 38 * k, y), (x + 22 * k, y - 34 * k)]), paint('#fff0b8', .42)); c.drawOval(skia.Rect(x - 30 * k, y + 18 * k, x + 30 * k, y + 42 * k), paint('#fff6cf', .45)); c.drawOval(skia.Rect(x - 14 * k, y - 28 * k, x + 14 * k, y + 16 * k), paint('#fffdf0'))
def props(c, r):
    c.drawPath(smooth_path([(-30, 690), (-10, 632), (50, 634), (122, 640), (140, 700), (120, 760), (-20, 760)]), G((0, 630), (0, 740), '#b79a74', '#7d6247'))                       # cushion
    for i in range(15): a = lerp(-2.95, -.22, i / 14) + r.uniform(-.06, .06); L = r.uniform(120, 215) * (.72 + .45 * abs(math.sin(a))); leaf(c, r, (1168 + r.uniform(-16, 16), 656), (math.cos(a), math.sin(a)), L, 15, r.choice(('#33491f', '#40591f', '#2a3d1c')), '#8fa03e')
    q = smooth_path([(985, 800), (1040, 700), (1078, 634), (1150, 640), (1215, 652), (1262, 780), (1250, 900), (980, 900)]); c.drawPath(q, G((1000, 640), (1200, 860), '#7d432b', '#5a2c1d', '#3c1a14')); c.save(); c.clipPath(q, True)
    for k in range(6): ink(c, [V(960 + i * 26, 690 + k * 44 + (16 if i % 2 else -12) - i * 3) for i in range(14)], 9, '#9a6038', .55, (0, 0), n=2)
    c.restore(); c.drawPath(smooth_path([(1078, 634), (1150, 640), (1215, 652), (1212, 660), (1150, 649), (1080, 644)]), paint('#d98a52', .8))
    # vase with a flower, and two bottles on the table
    ink(c, [(642, 536), (646, 500), (664, 474), (684, 464)], 5, '#b9804e', taper=(0, 0)); c.drawCircle(685, 465, 16, paint('#ee8a58')); c.drawCircle(681, 460, 9, paint('#f8b078')); v = smooth_path([(626, 536), (658, 536), (656, 556), (678, 596), (682, 640), (664, 694), (620, 694), (604, 640), (608, 596), (630, 556)]); c.drawPath(v, G((604, 0), (682, 0), '#c9a678', '#f0dcb0', '#b88a5c')); c.save(); c.clipPath(v, True); R(c, 600, 598, 690, 628, G((604, 0), (682, 0), '#a5402c', '#cf5e40', '#8a3022')); c.restore()
    for x, w, y, h in ((495, 64, 592, 106), (566, 63, 606, 92)):
        b = skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), 13, 13); c.drawRRect(b, paint('#fff6e2', .50)); c.save(); c.clipRRect(b, True); R(c, x, y + 26, x + w, y + h, G((x, 0), (x + w, 0), '#b9591c', '#f2a03c', '#c9661f')); R(c, x, y + 24, x + w, y + 30, '#ffd487'); R(c, x + 6, y + 6, x + 13, y + h - 8, paint('#ffffff', .55, 1.2)); R(c, x + w - 9, y + 10, x + w - 5, y + h - 10, paint('#ffffff', .30, 1)); c.restore(); R(c, x + w / 2 - 9, y - 14, x + w / 2 + 9, y + 2, paint('#fff6e2', .6)); R(c, x + w / 2 - 15, y - 22, x + w / 2 + 15, y - 14, paint('#fffaf0', .8)); s = paint('#fffaf0', .75); s.setStyle(skia.Paint.kStroke_Style); s.setStrokeWidth(2); c.drawRRect(b, s)
def near(c, r):
    for d in ("-330,752! -200,716 60,712 150,718 188,742 197,800 199,960! -330,960!", "1560,740! 1300,696 1180,702 1118,722 1098,770 1094,960! 1560,960!"):
        n = Pen(c, (0, 0), lambda P: P); left = d.startswith('-'); n.part(d, '#8a2a20', 2.8, shades=[("-330,800 60,770 140,790 165,860 165,960 -330,960" if left else "1560,790 1260,756 1170,770 1140,830 1140,960 1560,960", '#4a1514', .85, 10), ("-330,752 -200,716 60,712 150,718 188,742 150,738 60,732 -200,738" if left else "1560,740 1300,696 1180,702 1118,722 1150,726 1300,716 1560,760", '#d0573c', .9, 3)])
def build(name):
    res, par, blur = PLATES[name]; s = skia.Surface(int((X1 - X0) * res), int((Y1 - Y0) * res)); c = s.getCanvas(); c.clear(0); c.scale(res, res); c.translate(-X0, -Y0); globals()[name](c, random.Random({'room': 4, 'props': 9, 'near': 2}[name])); img = s.makeImageSnapshot()
    if blur: q = skia.Surface(img.width(), img.height()); q.getCanvas().clear(0); q.getCanvas().drawImage(img, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur * res, blur * res, skia.TileMode.kClamp))); img = q.makeImageSnapshot()
    return name, bytes(img.encodeToData()), par

# ---- parts of the set that touch the actors stay sharp and are drawn live
def table(c):
    n = Pen(c, (0, 0), lambda P: P, 2.5)
    n.part("545,770! 575,800 580,850 560,960! 650,960! 628,850 634,800 650,770!", '#221c22', 7); n.part("500,702! 520,698 700,696 876,706 890,716 886,724 700,730 500,726!", '#8a5a3c', 5.5, shades=[("640,696 896,700 896,722 780,722", '#5c3826', .6, 6)]); n.fill("505,701 560,698 640,698 600,706 510,710", '#e0a468', .8, blur=5)
    n.part("440,722! 700,722 884,721 895,727 897,745 895,768 886,775 700,778 440,778!", '#4b3022', 7, shades=[("440,752 896,750 896,780 440,780", '#2b1a16', .8, 8), ("440,722 896,720 896,729 440,731", '#9b6a42', .85, 3), ("770,722 800,722 800,780 770,780", '#7d5232', .35, 14)])
def seat(c, who):
    n = Pen(c, (0, 0), lambda P: P, 2.5); SK, SD = '#ab6f52', '#94553f'
    if who == 'him':
        n.part("370,790! 420,776 500,778 538,790 550,850 552,960! 370,960!", '#7d241c', 6.5, shades=[("370,800 470,800 520,840 520,960 370,960", '#451413', .8, 10)]); return
    if who == 'lap':
        n.part("190,870! 260,836 400,822 510,826 552,840 575,880 580,960! 190,960!", '#252a3e', 7, shades=[("190,880 330,860 470,868 560,900 570,960 190,960", '#171a29', .9, 8)]); n.line("380,842 400,828 420,824", 5); n.line("410,850 460,842 500,848", 4.4); return
    n.part("800,800! 880,792 970,800 996,812! 1002,870 1000,960! 790,960!", '#413640', 7, shades=[("800,800 860,840 960,850 940,960 780,960", '#2c242d', .85, 8)])
    n.part("652,960! 650,850 664,812 690,798 724,804 742,824 748,960!", SK, 6.5, shades=[("690,798 742,824 748,960 712,960 720,860", SD, .8)], rim=('#eba262', 8, 6)); n.part("732,960! 732,850 742,812 770,796 812,802 856,826 884,866 890,960!", SK, 6.5, shades=[("800,802 890,866 890,960 790,960 810,880", SD, .85)], rim=('#eba262', 6, 7))
