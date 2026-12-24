"""Two adults in conversation. HIM faces right, HER faces left; both are drawn at the angle the scene plays in and bent, turned and acted from there."""
import math, skia
import numpy as np
from .geom import V, lerp, clamp, rot, ik, tube, smooth, spline
from .draw import paint, ink, op, poly, mix
from .cel import Pen, stroke, path, curve, LINE
SKIN, SH, RIM = '#ab6f52', '#94553f', '#eba262'
A, B, C_, D = (295.6, 71.0), (1478.3, 189.2), (177.4, 898.8), (1419.1, 898.8)
def turn(P, a, piv): c, s = math.cos(a), math.sin(a); Q = P - piv; return np.stack([Q[:, 0] * c - Q[:, 1] * s, Q[:, 0] * s + Q[:, 1] * c], 1) + piv
def ease(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Body:
    """Posture. The hips stay in the chair; everything above bends over them, and the head rides on the neck."""
    def __init__(s, p, hip, top, neck, center, R, face):
        s.p, s.hip, s.top, s.neck, s.cx, s.R, s.face = p, np.array(hip, float), top, np.array(neck, float), center, R, face
        s.nk = s.torso(s.neck[None])[0] - s.neck
    def torso(s, P):
        w = np.clip((s.hip[1] - P[:, 1]) / (s.hip[1] - s.top), 0, 1.15); a = s.p['lean'] * s.face * w ** 1.25; Q = P - s.hip; c, n = np.cos(a), np.sin(a)
        O = np.stack([Q[:, 0] * c - Q[:, 1] * n, Q[:, 0] * n + Q[:, 1] * c], 1) + s.hip; O[:, 1] -= (s.p['breath'] * 5 + s.p['shrug'] * 26) * ease(w, .35, .95) ; O[:, 0] += s.p['breath'] * 2.5 * s.face * np.sin(np.clip(w, 0, 1) * math.pi); return O
    def head(s, P):
        sq = s.p['squash']; Q = P - s.neck; Q = np.stack([Q[:, 0] * (1 - sq * .5), Q[:, 1] * (1 + sq)], 1) + s.neck
        return turn(Q, (s.p['roll'] + s.p['nod']) * s.face, s.neck) + s.nk
    def ball(s, P, k=1.0):
        """Slide a feature round the skull: turn>0 brings the face toward the viewer, pitch>0 looks down."""
        P = P.copy(); u = np.clip((P[:, 0] - s.cx[0]) / s.R, -.97, .97); v = np.clip((P[:, 1] - s.cx[1]) / s.R, -.97, .97); a = np.arcsin(u) - s.p['turn'] * s.face * .42; b = np.arcsin(v) + s.p['pitch'] * .30
        P[:, 0] += (np.sin(a) - u) * s.R * k; P[:, 1] += (np.sin(b) - v) * s.R * k; return P
    def feat(s, P): return s.head(s.ball(s.jaw(P)))
    def hull(s, P): return s.head(s.jaw(s.bulge(P)))
    def jaw(s, P): return P
    def bulge(s, P): return P
    def neckw(s, P, y0, y1): t = ease(P[:, 1], y0, y1)[:, None]; return s.head(P) * (1 - t) + s.torso(P) * t

def eye(c, pen, B_, up, lo, iris, g, lid, low, look, w=8.5, lash=(), shade=.30, crease=True, white='#e6dad0'):
    """A lid that travels, not an eye that swaps: the opening closes between two drawn curves."""
    U, _ = parse_(up, pen); L, _ = parse_(lo, pen); wide = -min(lid, 0); k = clamp(lid); L2 = lerp(L, U, .30 * low + .10 * k); base = lerp(U, L2, k * .985); base[:, 1] -= wide * 16 * np.sin(np.linspace(0, math.pi, len(base)))
    u = curve(B_.feat(base), (0,) * len(U), False); l = curve(B_.feat(L2), (0,) * len(L), False)
    if k < .93:
        W = path(np.vstack([u, l[::-1]])); c.save(); c.clipPath(W, True); c.drawPath(W, paint(white)); O = np.array([iris[:2]], float); O = O + np.array([[g[0] * iris[4], g[1] * iris[5]]]); t = np.linspace(0, 2 * math.pi, 26, endpoint=False); circ = lambda rx, ry, dx=0, dy=0: poly(B_.feat(O + np.stack([dx + np.cos(t) * rx, dy + np.sin(t) * ry], 1)))
        if look: c.drawPath(circ(iris[2] + 3, iris[3] + 3), paint(LINE)); c.drawPath(circ(iris[2] - 2, iris[3] - 3), paint(look[0])); c.save(); c.clipPath(circ(iris[2] - 2, iris[3] - 3), True); c.drawPath(circ(iris[2] * .95, iris[3] * .55, 0, iris[3] * .62), paint(look[1])); c.restore(); c.drawPath(circ(iris[2] * .56, iris[3] * .60, 0, -iris[3] * .10), paint('#160c0c'))
        else: c.drawPath(circ(iris[2], iris[3]), paint('#150d0e'))
        S = skia.Path(W); S.offset(-3 * B_.face, 27); c.drawPath(op(W, S, '-'), paint('#4a2a35', shade)); c.drawPath(circ(iris[2] * .30, iris[3] * .19, -iris[2] * .02 + 2, -iris[3] * .48), paint('#ffffff')); c.drawPath(circ(iris[2] * .16, iris[3] * .09, iris[2] * .25, iris[3] * .42), paint('#fff3e2', .75)); c.restore(); ink(c, l, w * .42, LINE, .9, (.3, .3), dense=True)
    if crease and k > .12: cr = lerp(U, L2, .06 * (1 - k)); ink(c, curve(B_.feat(cr + np.array([0, -6])), (0,) * len(U), False), 3.6, SH, clamp(k * 1.5), (.35, .35), dense=True)
    ink(c, u, w, LINE, 1, (.18, .10), .35, dense=True)
    for t, dx, dy in lash:
        q = u[int(t * (len(u) - 1))]; e = q + V(dx, dy * (1 - 1.75 * k)); ink(c, [q, lerp(q, e, .55) + V(dx * .10, 2), e], w * .72, LINE, 1, (0, .8), .1)
def parse_(s, pen):
    from .cel import parse
    P, C = parse(s, pen.off, pen.k); return P.copy(), C
def blush(c, B_, at, r, a, color='#a8443a'):
    q = B_.feat(np.array([at], float))[0]; c.drawCircle(float(q[0]), float(q[1]), float(r), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(*map(float, q)), float(r), [skia.Color(168, 62, 52, int(255 * a)), skia.Color(168, 62, 52, int(150 * a)), skia.Color(168, 62, 52, int(45 * a)), skia.Color(168, 62, 52, 0)], [0, .4, .72, 1]), Dither=True))
def arm(c, S, E, H, w, lw=6.5, rim=None, color=SKIN):
    """Upper arm and forearm: two tapered tubes welded at the elbow."""
    d1, d2 = E - S, H - E; up = tube([S, lerp(S, E, .35), lerp(S, E, .7), E], [w[0], w[0] * 1.02, w[1] * 1.04, w[1]], n=8); mid = lerp(E, H, .30); fo = tube([E, mid, lerp(E, H, .65), H], [w[1], w[2], lerp(w[2], w[3], .5), w[3]], n=8); p = op(poly(up), poly(fo), '+')
    stroke(c, p, lw * 1.95, drop=.12); c.drawPath(p, paint(color)); c.save(); c.clipPath(p, True); T = skia.Path(p); T.offset(5, -17); c.drawPath(op(p, T, '-'), paint(SH))
    if rim: T = skia.Path(p); T.offset(*rim[1:]); c.drawPath(op(p, T, '-'), paint(rim[0]))
    c.restore(); return p

# ------------------------------------------------------------------------------------------------ HIM
class Him(Body):
    face_x = 1
    def __init__(s, p): super().__init__(p, (700, 2120), 1050, (690, 1100), (640, 720), 330, 1)
    def jaw(s, P):
        P = P.copy(); w = ease(P[:, 1], 985, 1032) * ease(P[:, 0], 800, 1010); P[:, 1] += 40 * s.p['open'] * w; P[:, 0] -= 10 * s.p['open'] * w; return P
    def bulge(s, P):                                                                 # the nose shortens as he turns to us
        P = P.copy(); w = ease(P[:, 0], 1085, 1190) * (1 - ease(np.abs(P[:, 1] - 850), 60, 130)); P[:, 0] -= 60 * max(0, s.p['turn']) * w; P[:, 1] += 34 * s.p['pitch'] * w; return P
HF = "500,420! 785,452! 812,466 826,498 822,530 806,562! 798,600 795,650 797,690 812,716 846,738 884,744 906,752 908,766 898,788 868,812 828,832! 827,852 836,872 834,888 822,906! 819,924! 812,934 813,948 800,966! 793,992 794,1030 788,1056 772,1074 738,1076 670,1062 597,1038 512,998 440,930 400,840 380,700 420,520"
HAIR = "517,763! 485,765! 432,694 382,652 330,640 296,690 292,745 325,800 380,832 422,846 420,908! 330,832 230,720 165,630 138,540 146,460 180,402 226,378! 211,350 212,320! 222,336 238,346! 252,300 278,262 307,238! 300,268 288,300! 380,240 480,195 560,160 617,123! 610,170 580,212! 660,196 712,162 738,130 738,87! 778,125 820,170 853,240 860,300 846,350 820,392! 866,345 892,290 890,240 868,185! 912,235 946,300 940,360 910,420 862,458 815,467 785,457! 700,456 610,449 520,434! 546,466 550,498 520,545 494,600 494,660 505,710"
def him_head(c, s, t):
    p = s.p; n = Pen(c, A, s.hull); f = Pen(c, A, s.feat)
    def flop(P):                                                                      # the quiff trails the skull
        w = (ease(P[:, 0], 900, 1230) * ease(-P[:, 1], -520, -180))[:, None]; b = (ease(-P[:, 0], -640, -470) * ease(-P[:, 1], -470, -330))[:, None]; P = P + w * np.array([p['hx'], p['hy']]) + b * np.array([p['hx'], p['hy']]) * .4; return s.head(P)
    F = n.part(HF, SKIN, 7, shades=[("380,420 560,420 560,520 512,600 512,700 532,770 470,900 560,985 700,1035 800,1090 380,1090", SH, .55), ("500,430 800,452 822,478 700,474 560,466 540,480", SH, .9)])
    c.save(); c.clipPath(F, True); S = skia.Path(F); q = s.head(np.array([[-19., 2.]]) + s.neck)[0] - s.head(s.neck[None])[0]; S.offset(float(q[0]), float(q[1])); R = op(F, S, '-'); c.clipPath(n.path("772,440 960,440 960,1090 772,1090"), True); c.drawPath(R, paint(RIM)); c.restore()
    c.save(); c.clipPath(F, True); blush(c, s, (930, 840), 120, .34 + .5 * p['blush'])
    f.fill("755,815 790,800 850,803 905,790 880,830 828,850 790,846", SH, .85); f.fill("744,962 780,955 815,952 806,972 780,978", SH, .55)
    # far eye peeks past the bridge
    if p['turn'] > -.45:
        eye(c, f, s, "782,648 787,612 797,594 807,612 812,650", "782,648 786,684 797,712 806,706 812,650", (A[0] + 794, A[1] + 655, 12, 46, 6, 14), (p['gx'], p['gy']), p['lid'], p['low'], None, 6.5, crease=False)
    c.restore()
    by = -30 * p['brow']; sad = p['sad']; ang = p['anger']
    def bw(P): cx = A[0] + 690; u = (P[:, 0] - cx) / 65; P = P.copy(); P[:, 1] += by - 15 * sad * u + 20 * ang * u; return s.feat(P)
    f.fill("788,480! 812,478 826,498 824,522! 806,516 790,508!", LINE, warp=lambda P: s.feat(P + np.array([[0, by * .9 - 6 * sad + 8 * ang]])))
    f.fill("620,598! 624,556 652,508 700,476 748,467! 751,512! 704,524 656,554", LINE, warp=bw)
    eye(c, f, s, "648,684 651,636 668,598 698,576 722,586 735,636", "648,684 660,714 684,732 710,738 727,708 735,636", (A[0] + 694, A[1] + 662, 15, 47, 27, 26), (p['gx'], p['gy']), p['lid'], p['low'], None, 8.5)
    for q in ("630,742 641,730", "644,746 657,732", "659,888 666,880"): f.line(q, 3, color='#7d3b2c')
    if p['low'] > .3: f.line("664,752 692,760 720,752", 3.6, color='#7d3b2c', a=clamp(p['low'] * 1.3 - .3))
    # nose wing and the mouth
    n.line("828,832 806,836 797,828", 4.6, (0, .8))
    o, sm = p['open'], p['smile']; W = 1 + .16 * p['wide']; cx, cy = 819 - 104 * W, 946 - 26 * sm; press = p['press']; q = lambda x, y: (A[0] + x, A[1] + y)
    up = np.array([q(cx, cy), q(cx + 30, cy - 12 + 19 * max(sm, 0) - 3 * o), q(774, 929 + 9 * sm - 4 * press), q(819, 924)]); hd = lambda P: s.head(s.ball(P, .8) if False else P); U = curve(hd(up), (0,) * 4, False)
    if o > .04:
        lo = np.array([q(cx, cy), q(cx + 30, cy + 4 + 44 * o + 12 * max(sm, 0)), q(772, 934 + 62 * o + 8 * sm), q(812 - 9 * o, 930 + 39 * o)]); L = curve(hd(lo), (0,) * 4, False); M = path(np.vstack([U, L[::-1]])); c.save(); c.clipPath(op(F, M, '&') if False else M, True); c.drawPath(M, paint('#4a1719'))
        c.drawPath(path(np.vstack([U, (U + np.array([0, 3 + 11 * clamp(o * 1.6)]))[::-1]])), paint('#f2e8dd')); T = curve(hd(lo + np.array([0, -13 * o])), (0,) * 4, False); c.drawPath(path(np.vstack([T, L[::-1]])), paint('#b0544c')); c.restore(); ink(c, L, 5.4, LINE, 1, (.2, .0), dense=True)
    ink(c, U, 6.2, LINE, 1, (.30, .0), .3, dense=True)
    if sm > .2: cc = hd(np.array([q(cx - 9, cy - 15), q(cx - 5, cy), q(cx + 3, cy + 10)])); ink(c, cc, 4.6 * clamp(sm * 1.4), LINE, clamp(sm * 1.5), (.5, .5))
    # hair, then the ear on top of it
    def lights(cc):
        h = Pen(cc, A, flop); h.fill("225,378 178,405 140,470 130,540 160,640 235,735 420,900 400,870 245,720 178,620 160,540 170,470 205,415 245,372", '#5f4b38'); h.fill("738,87 742,150 780,195 795,240 780,300 800,280 818,235 806,185 772,125", '#5a4534'); h.fill("868,185 905,250 922,310 905,365 860,412 830,440 890,425 935,380 960,300 920,225", '#58432f')
        h.fill("300,280 400,232 520,190 600,150 600,165 510,208 400,250 310,292", '#4a392c', .8); h.fill("170,560 210,640 300,740 292,690 330,640 400,650 480,765 520,765 490,650 545,520 520,440 440,470 330,540 240,560", '#16100f', .55)
        h.fill("440,360 560,362 700,330 820,300 850,340 790,420 700,440 540,425 460,390", '#171110', .5)
    h = Pen(c, A, flop); h.part(HAIR, '#241a17', 7.5, extra=lights)
    for q, w in (("415,348 470,353 545,346 612,332 670,310", 5), ("675,368 708,356 740,335", 4), ("424,389 470,418 520,435", 6), ("400,464 440,458 490,460 530,474", 5), ("210,480 202,510 212,548", 5), ("820,392 790,412 760,418", 5), ("580,212 550,226 525,228", 5), ("288,300 262,328 240,352", 4)): h.line(q, w, color='#0c0707')
    e = Pen(c, A, s.head); e.part("438,832! 400,842 345,808 303,748 292,700 308,660 345,643 388,656 428,694 470,745! 500,800 470,860", SKIN, 0, shades=[("292,700 312,745 350,800 420,845 380,860 280,760", SH, .7), ("318,735 315,690 345,668 385,695 404,738 396,765 412,794 380,790 345,765", '#874c3c', 1)])
    e.line("438,832 400,842 345,808 303,748 292,700 308,660 345,643 388,656 428,694 485,765", 7, (.15, .1)); e.line("316,738 318,692 352,670 388,696 405,738 397,764 412,794 384,792", 5); e.line("362,676 366,696 354,716", 4); e.line("388,706 374,720 368,740", 4); e.line("380,752 392,772 411,793", 4)

def him_body(c, s, t, part):
    p = s.p; T = Pen(c, C_, s.torso); sl = Pen(c, C_, s.torso); SHIRT, DK, LT = '#655b58', '#4e4245', '#c2ab70'
    H = np.array([1090., 1836.]) + np.array([p['hand_x'], p['hand_y']])                # where the clasped hands sit
    if part == 'back':
        # far sleeve and forearm
        Sf = s.torso(np.array([[1060., 1560.]]))[0]; W2 = H + V(128, -66); E, W2, _ = ik(Sf, W2, 225, 105, -1); arm(c, Sf, E, W2, (50, 44, 42, 40), rim=(RIM, -9, 6))
        T.part("712,240! 760,280 826,376! 868,430 892,535 955,630 1016,710! 1000,742! 900,792 798,850! 780,640 760,400", SHIRT, 7, shades=[("800,380 850,470 850,620 890,700 800,860 780,640", DK, .9)], rim=(LT, -17, 10)); T.line("1004,684 910,738 812,792", 4.4)
        # neck
        nw = lambda P: s.neckw(P, 975, 1140); n = Pen(c, C_, nw); n.part("540,-60! 536,60 522,115 486,205! 520,300 640,420 704,480! 730,430 705,365 675,330! 690,270 716,206! 760,120 700,-60", SKIN, 7, shades=[("480,220 560,205 585,200 650,300 690,300 760,190 760,-60 500,-60", SH, .95), ("640,390 672,340 690,360 712,420 704,480", SH, .4)])
        n.line("567,64 574,90 587,117", 5); g = p['gulp']; n.line(f"607,240 {616 + 3 * g},{278 - 20 * g} 631,328", 5)
        T.part("500,150! 470,158 440,190 440,260 560,420 540,220", DK, 0)
        T.part("236,360! 398,250! 470,300 640,390 703,482! 760,500 826,376! 830,480 826,600 812,720 793,860! 790,1190! 190,1190! 175,900 175,700 200,450", SHIRT, 7, shades=[("236,360 398,250 500,420 540,560 470,700 470,860 560,960 420,1000 400,1200 60,1200", DK, .75, 0), ("400,250 520,545 640,400 704,486 700,560 600,540 530,620 470,520 380,330", DK, .9), ("826,376 830,480 812,720 793,860 770,860 800,660 806,500", LT, .0)])
        T.line("700,480 704,560 714,610 711,672", 5); T.line("708,724 700,780 688,840 700,905 696,1000", 5); T.line("480,520 478,560 455,625 428,668", 5)
        for q in ("560,1000 600,1040 680,1052", "520,1090 610,1112 700,1100", "745,985 730,1030 742,1080"): T.line(q, 5)
        T.part("676,332! 690,290 712,244! 770,300 826,376! 818,400 768,404! 786,440 764,482 708,552! 703,482! 722,430 706,370", SHIRT, 6, shades=[("676,332 720,420 703,482 708,552 740,510 742,420 720,360", DK, .85)], rim=(LT, -15, 8)); T.line("806,396 816,440 826,498", 5)
        T.part("400,248! 422,195 455,160 512,150! 488,205! 520,268 580,330 642,384! 526,543! 455,372", '#6b615d', 6.5, shades=[("400,248 455,372 526,543 560,480 510,380 470,280", DK, .7), ("512,150 488,205 440,215 430,190 455,160", LT, .75)]); T.line("488,205 512,250 580,322 642,384", 9, (.2, .3), LT); T.line("642,384 624,430 700,482", 6)
    if part == 'front':
        Sn = s.torso(np.array([[430., 1560.]]))[0]; W1 = H + V(-86, 28); E, W1, _ = ik(Sn, W1, 330, 545, 1); arm(c, Sn, E, W1, (92, 74, 66, 42), rim=('#c98a62', 7, 4))
        T.part("240,362! 192,430 152,585 120,690 92,794! 110,812 146,833! 150,745 250,735 345,762 354,838! 392,824 415,802! 425,680 442,592 400,480 340,392 296,364", SHIRT, 7, shades=[("120,560 160,600 250,470 330,420 440,560 430,820 380,820 380,640 300,600 210,640 180,740 80,800", DK, .0), ("240,362 300,364 250,420 190,560 150,700 170,745 80,800 150,560", DK, .6), ("354,838 345,762 415,800", '#3a3034', 1), ("92,794 146,833 150,745", '#3a3034', 1)], rim=(LT, 13, 9)); T.line("104,734 200,698 312,706 420,768", 4.6); T.line("378,545 392,620 412,700 416,770", 13, (.5, .5), LT)
        hands(c, H, p)
def hands(c, H, p):
    """Clasped: the far hand wraps over the near one. fidget rubs the thumb."""
    fx = 7 * p['fidget']; n = Pen(c, (float(H[0]), float(H[1])), lambda P: P, 1.0); w = Pen(c, n.off, lambda P: P + ease(P[:, 0], -20, 90)[:, None] * np.array([[fx * .25, fx]]))
    n.part("-130,-32! -70,-52 0,-86 70,-92 122,-90 134,-76 128,-62! 80,-50 100,-34 96,-18 84,0 96,30 70,66 40,84 -10,78 -70,66 -130,66!", SKIN, 7, seam=True, shades=[("-130,40 -60,50 0,62 60,40 90,20 90,100 -130,90", SH, .9), ("60,-50 96,-34 84,0 60,-10", SH, .6)])
    w.part("98,-134! 60,-126 6,-112 -22,-86! 20,-92 72,-98 118,-94! 132,-60 126,-24 98,14 70,62 66,84 84,92 98,84! 92,116 100,138 118,142 134,128 142,150 156,156 170,144 196,84 220,26 216,-10 188,-70 168,-118 140,-138", SKIN, 7, shades=[("98,14 70,62 66,84 98,90 110,140 170,144 150,90 160,20 140,-20 126,-24", SH, .55)], rim=(RIM, -8, 5))
    for q in ("98,84 118,40 150,-8", "134,128 152,76 184,20", "118,-94 140,-86 150,-60", "10,-108 50,-112 84,-106"): w.line(q, 5)
    w.part("70,-52! 104,-50 124,-36 118,-20 92,-22 64,-30!", '#b87c5e', 4.6); w.line("104,-46 113,-36 108,-26", 3.4, color='#7d3b2c')
    for q in ("76,72 84,78 92,70", "106,122 116,128 124,118", "148,138 157,143 164,132"): w.line(q, 3.4, color='#7d3b2c')

# ------------------------------------------------------------------------------------------------ HER
class Her(Body):
    def __init__(s, p): super().__init__(p, (2230, 2080), 1200, (2060, 1190), (1990, 840), 330, -1)
    def jaw(s, P):
        P = P.copy(); w = ease(P[:, 1], 1035, 1130) * (1 - ease(P[:, 0], 1960, 2090)); P[:, 1] += 26 * (s.p['open'] - .3) * w; return P
HRF = "540,415! 430,420 330,455 296,520 298,580 270,680 252,760 256,820 276,880 312,936 336,957! 372,964 430,962 524,938 590,905 640,800 650,690 632,630 590,585 560,520"
def her_hair_back(c, s, t):
    p = s.p; h = Pen(c, B, s.head); bun = Pen(c, B, lambda P: s.head(P + np.array([[p['hx'] * .55, p['hy'] * .7]]) * ease(P[:, 0], 2230, 2400)[:, None]))
    HB, HS, HL = '#51301f', '#371f15', '#8a644a'
    bun.part("745,345! 760,290 800,262 860,262 925,280 960,330 992,400 992,460 955,520 905,545 870,532 845,480", HB, 7.5, shades=[("745,345 780,300 850,330 900,360 850,400 880,440 950,420 900,470 960,500 900,560 840,500 800,400", HS, .85)], rim=(HL, -10, 7))
    bun.line("838,276 806,316 804,370", 5); bun.line("928,330 880,362 842,402", 5); bun.line("932,394 898,412 868,426", 5); bun.line("870,532 862,505 868,480", 4)
    h.part("633,322! 660,318 700,325 770,362 830,440 866,530 880,610 868,700 822,782 750,842 690,880 636,896! 600,800 560,600 545,425", HB, 7.5, shades=[("610,425 660,500 750,560 850,600 870,700 760,840 640,900 560,640", HS, .75), ("700,860 770,800 800,740 830,690 860,700 800,800", HL, .35)], rim=(HL, -9, 8))
    h.part("762,362! 812,394 850,428 857,476! 838,486 818,436 778,398", '#24427c', 5.5); h.fill("815,425 832,424 840,440 828,450", '#a83a30')
    h.line("612,425 655,495 745,552 800,590", 5); h.line("740,434 785,448 816,482", 8, (.4, .6), '#a5805c'); h.line("765,573 818,558 850,512", 4.6)
def lockwarp(s):
    p = s.p
    def w(P): k = ease(P[:, 1], 1000, 1560)[:, None]; k2 = ease(P[:, 1], 1250, 1600)[:, None]; return s.head(P) * (1 - k * .55) + (s.torso(P)) * k * .55 + k * np.array([[p['lx'], 0]]) + k2 * np.array([[p['lx2'], 0]])
    return w
def her_lock(c, s, t):
    n = Pen(c, D, lockwarp(s)); n.part("300,-160! 288,-80 288,10 300,95 340,190 360,290 354,400 326,500 275,577! 342,532! 346,590 368,638 402,672! 396,610 420,520 480,450 530,400 552,350 545,280 525,200 560,60 420,-160", '#51301f', 7, shades=[("400,180 560,200 552,350 480,450 430,500 440,400 420,300", '#331c13', .9), ("288,10 300,95 340,190 360,290 354,400 372,400 384,290 366,190 330,90 312,-20", '#7d5a40', .8), ("345,540 368,638 402,672 392,600 380,540", '#7d5a40', .5)])
    n.line("410,262 414,300 404,356", 4); n.line("426,275 428,300 424,318", 4); n.line("372,430 352,486 342,532", 4.6)
def her_head(c, s, t):
    p = s.p; n = Pen(c, B, s.hull); f = Pen(c, B, s.feat); h = Pen(c, B, s.head); HB, HS, HL = '#51301f', '#371f15', '#8a644a'
    F = n.part(HRF, SKIN, 7, shades=[("540,415 430,420 330,455 296,520 300,560 330,490 430,446 546,440", '#c0705a', .7), ("590,585 612,700 610,800 560,900 460,962 640,940 660,700", SH, .55), ("240,560 292,640 262,700 286,790 318,880 336,957 300,960 230,800", RIM, 1)])
    c.save(); c.clipPath(F, True); blush(c, s, (2016, 958), 105, .40 + .45 * p['blush'])
    f.fill("300,715 330,722 368,752 340,776 316,774 296,740", SH, .75)
    c.restore(); by = -30 * p['brow']; sad = p['sad']; ang = p['anger']
    E = (p['gx'], p['gy']); IR = ('#4a2a1c', '#b9661f')
    c.save(); c.clipPath(F, True); eye(c, f, s, "303,650 306,606 322,576 344,566 358,592 362,640", "303,650 306,676 314,692 334,688 354,662 362,640", (B[0] + 333, B[1] + 632, 15, 50, 17, 22), E, p['lid'], p['low'], IR, 7.5, ((.35, -8, -18), (.55, 0, -20), (.78, 8, -17)), crease=False); c.restore()
    eye(c, f, s, "432,650 446,606 478,582 514,594 538,630 546,674", "432,650 436,688 456,710 492,716 526,702 546,674", (B[0] + 478, B[1] + 640, 21, 55, 29, 24), E, p['lid'], p['low'], IR, 10, ((.12, -4, -14), (.40, 8, -24), (.60, 18, -20), (.76, 26, -15), (.97, 36, -5)))
    def bw(cx, inner): return lambda P: s.feat(np.stack([P[:, 0], P[:, 1] + by + (P[:, 0] - B[0] - cx) / 55 * inner * (15 * sad - 18 * ang)], 1))
    f.fill("452,466! 482,455 522,476 550,508 567,550! 530,516 494,486 456,474", LINE, warp=bw(510, 1)); f.fill("307,508! 324,476 352,460 379,461! 377,480 344,484 322,494", LINE, warp=bw(345, -1))
    for q in ("456,740 468,728", "472,742 486,729"): f.line(q, 3, color='#8c3b2c')
    if p['low'] > .3: f.line("450,736 492,742 530,728", 3.6, color='#7d3b2c', a=clamp(p['low'] * 1.3 - .3))
    f.line("343,700 318,702 290,710 299,742 316,773", 5.6, (.5, .3))
    # mouth
    o, sm, wd = p['open'], p['smile'], p['wide']; X = lambda x, y: (B[0] + x, B[1] + y); cr, cl = X(414 + 10 * sm + 8 * wd, 838 - 18 * sm), X(312 - 3 * wd, 820 - 9 * sm); mid = X(366, 826 + 3 * sm)
    up = np.array([cl, lerp(np.array(cl), mid, .5) + V(0, 2 + 3 * sm), mid, lerp(np.array(mid), cr, .5) + V(0, 2 + 4 * sm), cr]); prof = np.array([0, .72, 1, .74, 0]); dep = 74 * o + 1; lo = up + np.stack([np.array([0, 3, 2, -4, 0]), prof * dep + np.array([0, 3, 4, 3, 0]) * sm], 1); lip = lo + np.stack([np.zeros(5), np.array([0, 10, 13, 8, 0])], 1); hd = lambda P: s.head(s.ball(P))
    U, L, Q = (curve(hd(q), (0,) * 5, False) for q in (up, lo, lip)); top = curve(hd(up - np.array([[0, 0], [0, 7], [0, 4], [0, 4], [0, 0]])), (0,) * 5, False)
    M = path(np.vstack([top, Q[::-1]])); c.drawPath(M, paint('#7a2628')); I = path(np.vstack([U, L[::-1]]))
    if o > .05: c.save(); c.clipPath(I, True); c.drawPath(I, paint('#3d1216')); c.drawPath(path(np.vstack([U, (U + np.array([0, 8 + 22 * clamp(o * 1.5)]))[::-1]])), paint('#f3ebe2')); T_ = L - np.array([0, 15 * o]); c.drawPath(path(np.vstack([T_, L[::-1]])), paint('#b0544c', clamp(o * 2 - .6))); c.restore(); ink(c, L, 3.4, LINE, 1, (.2, .2), dense=True)
    ink(c, U, 5.4, LINE, 1, (.2, .2), .3, dense=True); ink(c, Q, 4.6, LINE, 1, (.25, .25), dense=True); ink(c, hd(np.array([V(*cr) + V(3, -11), V(*cr) + V(5, 0), V(*cr) + V(2, 10)])), 5, LINE, 1, (.4, .4)); f.line("352,892 368,896 386,890", 3.6, color='#7d3b2c')
    # ear, earring, side strand, fringe
    e = Pen(c, B, lambda P: s.head(s.ball(P, .3))); e.part("684,712! 712,688 742,688 770,712 774,748 758,792 722,824 690,834!", SKIN, 6.5, shades=[("696,740 720,705 752,720 748,752 720,745 716,775 726,790 700,800", SH, .9)]); e.line("692,752 712,712 742,708 756,732 752,752", 4.6); e.line("752,724 724,726 702,744 708,764 726,776 718,792 684,796", 4.6)
    j = Pen(c, B, lambda P: s.head(s.ball(P, .3)) + np.array([[p['hx'] * -.25, 0]])); j.part("682,820! 692,836 688,856 674,860 660,850 666,834", '#d8b95a', 4.4); j.fill("672,838 682,836 680,846 672,848", '#fff3bd')
    sw = lambda P: s.head(P) + ease(P[:, 1], 1050, 1290)[:, None] * np.array([[p['lx'] * .55, 0]])
    k = Pen(c, B, sw); k.part("632,628! 640,720 632,800 606,890 582,980 579,1040 596,1088! 590,1020 606,970 644,890 668,790 684,690 682,650!", HB, 6, shades=[("660,650 684,690 668,790 644,890 606,970 620,900 650,800", HS, .8)])
    def lt(cc): z = Pen(cc, B, fr); z.fill("245,632 215,570 200,510 212,460 260,395 330,340 420,292 500,268 545,262 480,240 380,270 230,370 170,470 190,560", HL, .9); z.fill("245,632 240,570 270,500 330,450 420,412 540,400 545,430 380,470 280,560", HS, .8); z.fill("633,320 610,350 590,385 575,395 570,360 520,300 580,300", HS, .5)
    def fr(P): w = ((1 - ease(P[:, 0], 1650, 1900)) * ease(P[:, 1], 560, 830))[:, None]; return s.head(P + w * np.array([[p['hx'] * .6, p['hy'] * .3]]))
    z = Pen(c, B, fr); z.fill("300,500 320,470 292,560 306,600 262,600 246,560 270,510", HS)
    z.part("245,632! 206,580 187,510 195,460 240,390 310,330 400,280 480,258 552,257 600,285 633,322! 620,350 592,386 560,404! 562,460 592,540 645,600 690,640 740,662 772,682! 700,690 640,652! 596,590 562,520 541,422! 460,428 380,450 312,488 270,530 246,580", HB, 7.5, extra=lt); z.line("478,288 540,315 572,350 578,386", 5); z.line("358,326 440,316 510,334 552,364", 5); z.line("286,408 350,378 430,362 500,370", 5); z.line("600,470 640,560 720,630 770,660", 4.6)
def her_body(c, s, t, part):
    p = s.p; T = Pen(c, D, s.torso); JK, JD, LP, LD, RT, RD, LT = '#3e5150', '#30403f', '#232a31', '#191d24', '#8e2620', '#5e1717', '#9fa76a'
    if part == 'back':
        Sf = s.torso(np.array([[1800., 1480.]]))[0]; arm(c, Sf, V(1730, 1712), V(1800, 1800), (48, 42, 40, 34), rim=(RIM, 9, 4))
        T.part("690,308! 716,302 752,330 830,360 890,410 925,550! 900,700 880,900 885,1020 1040,1096 1050,1130! 560,1130! 560,900 430,800 378,740 380,680 398,580 440,480 505,405!", JK, 7, shades=[("690,308 760,420 760,600 700,700 740,790 830,800 860,900 885,1020 1040,1096 1050,1140 740,1140 640,900 590,760 640,560 690,430", JD, .8), ("760,420 830,600 830,870 780,900 750,640", JD, .9)], rim=(LT, -12, 9))
        n = Pen(c, D, lambda P: s.neckw(P, 1090, 1290)); n.part("535,150! 532,245 548,300 553,352 510,415 478,500! 550,580! 645,540! 668,440 694,325! 668,285 650,230 640,120", SKIN, 7, shades=[("530,240 555,310 610,270 660,210 660,100 520,100", SH, .95), ("640,250 690,325 668,440 645,540 625,540 650,430 660,330", SH, .75)]); n.line("514,414 530,420 545,430", 4); n.line("612,424 640,414 666,412", 4)
        T.part("478,500! 510,545 550,582! 594,566 646,536! 604,650 588,740 642,872! 520,866! 462,740 452,620", RT, 6, shades=[("440,690 520,715 600,720 660,880 500,880 440,740", RD, .9)]); T.line("484,520 512,562 550,592 596,578 636,556", 4)
        T.part("506,418! 430,490 414,540! 446,551! 404,596! 428,672 466,760 526,862! 470,752 454,672 456,600 478,500", LP, 5.5); T.part("694,310! 722,304 757,336 746,420 735,538! 684,544! 706,581! 658,642 618,696 596,775! 580,690 600,622 648,530 678,412", LP, 6, shades=[("740,340 757,336 735,538 700,540 730,430", LD, .9), ("706,581 640,650 596,775 600,700", LD, .7)])
        T.line("664,838 676,848 676,862", 4)
    if part == 'front':
        S = s.torso(np.array([[2283., 1430.]]))[0]; k = p['reach']; W = np.array([lerp(1806., 1350., k), lerp(1756., 1716., k) - 60 * math.sin(math.pi * clamp(k)) * p['lift']]) + V(p['wx'], p['wy']); sx = max(1.0, float(np.hypot(*(W - S))) / 872); E, W, _ = ik(S, W, 385 * sx, 500 * sx, -1); S0 = s.torso(np.array([[2283., 1430.]]))[0]; E0, _, _ = ik(S0, V(1806, 1756), 385, 500, -1); da = math.remainder(math.atan2(*(E - S)[::-1]) - math.atan2(*(E0 - S0)[::-1]), 2 * math.pi)
        arm(c, S, E, W, (58, 62, 52, 31), rim=(RIM, -9, 3))
        def sleeve(P): Q = s.torso(P); r = ease(np.hypot(*(Q - S).T), 10, 150) * ease(P[:, 1], 1270, 1420); a = da * .92 * r; v = Q - S; return S + np.stack([v[:, 0] * np.cos(a) - v[:, 1] * np.sin(a), v[:, 0] * np.sin(a) + v[:, 1] * np.cos(a)], 1)
        T = Pen(c, D, sleeve)
        her_hand(c, W, math.remainder(math.atan2(*(W - E)[::-1]) - math.pi, 2 * math.pi), k, p)
        T.part("830,360! 884,392 912,450 926,548! 936,556 940,590 922,612! 850,596 768,650! 758,608! 752,500 772,420", JK, 7, shades=[("752,500 772,420 830,360 850,365 800,440 800,560 850,570 760,620", JD, .8)], rim=(LT, -14, 9)); T.part("758,607! 840,561 926,547! 940,556 938,592 922,612! 850,596 770,650!", RT, 6, shades=[("758,607 770,650 850,596 922,612 930,590 850,580 780,620", RD, .8)]); T.line("832,360 792,392 768,436", 4.6, a=1 - smooth(clamp(k * 2.5)), warp=s.torso)
def her_hand(c, W, a, k, p):
    """Flat on the table at rest; on the reach the fingers drape over whatever they land on."""
    dr = 26 * ease(np.array(k), .75, 1.0) - 16 * math.sin(math.pi * clamp(k)) * p['lift']
    def w(P): u = ease(-P[:, 0], 70, 210); Q = P.copy(); Q[:, 1] += dr * u ** 1.3 + p['tap'] * -14 * ease(-P[:, 0], 120, 200) * (P[:, 1] < 30); return turn(Q, a * .75, np.zeros(2)) + W
    n = Pen(c, (0, 0), w); n.part("22,-32! -20,-34 -62,-42 -106,-34 -148,0 -182,28 -206,46! -200,54 -180,54 -160,50! -168,58 -140,58 -112,50! -90,54 -60,46 -20,42 22,36!", SKIN, 6.5, seam=True, shades=[("22,14 -40,20 -110,38 -200,54 -110,70 22,50", SH, .75)])
    n.line("-60,-6 -104,6 -140,30 -160,50", 5); n.line("-72,-22 -118,-8 -150,18 -184,48", 5); n.line("-46,14 -80,22 -112,50", 5)

REST = dict(lean=0, breath=0, shrug=0, squash=0, roll=0, nod=0, turn=0, pitch=0, gx=0, gy=0, lid=0, low=0, brow=0, sad=0, anger=0, blush=0, open=0, smile=0, wide=0, press=0, hx=0, hy=0, lx=0, lx2=0, hand_x=0, hand_y=0, fidget=0, gulp=0, reach=0, lift=1, wx=0, wy=0, tap=0)
HIM0 = dict(REST, gx=.95, gy=0, smile=-.1); HER0 = dict(REST, gx=-1, gy=0, open=.34, smile=1)
