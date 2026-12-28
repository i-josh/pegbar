"""Relief: the shapes under skin and in cloth, as height maps wrapped on the forms of a figure (engine/sculpt.py, Decals.relief).

A map is drawn like an anatomy sheet: muscles are soft plates and bellies, the lines between them are grooves, folds are ridges with one steep side.
Places are (degrees round the form, metres along it); 0 degrees is the front, + is the figure's left. mirror=1 draws the other side too."""
import functools, math
import numpy as np
from .sculpt import REL
class Map:
    def __init__(s, lo, hi, per): s.per = per; s.full, s.cut = 1., 1.; y, x = np.mgrid[0:REL, 0:REL]; s.X = ((x + .5) / REL - .5) * per; s.Y = lo + (hi - lo) * (y + .5) / REL; s.H = np.zeros((REL, REL))
    def dx(s, a): d = s.X - a / 360 * s.per; return (d + s.per / 2) % s.per - s.per / 2
    def both(s, mirror): return (1, -1) if mirror else (1,)
    def belly(s, a, y, wx, wy, amp, rot=0, mirror=1, p=2.):
        amp = amp * s.full
        """A rounded muscle: flat on top, falling away at its edge."""
        for g in s.both(mirror): d, e = s.dx(a * g), s.Y - y; r = math.radians(rot * g); u, v = d * math.cos(r) + e * math.sin(r), e * math.cos(r) - d * math.sin(r); s.H += amp * np.exp(-((np.abs(u / wx) ** p + np.abs(v / wy) ** p)))
        return s
    def line(s, P, w, amp, mirror=1, ends=(.25, .25), side=0.):
        """A groove (amp < 0) or a cord, tapering at its ends. side makes it a fold: steep on one side, a long slope on the other."""
        P = np.array(P, float); P = smooth(P); w, amp = w * (s.cut if amp < 0 and not side else 1), amp * (.85 if s.cut > 1 and not side else 1)
        for g in s.both(mirror):
            best = np.full(s.H.shape, 1e9); T = np.zeros_like(best); S = np.zeros_like(best); n = len(P) - 1
            for i in range(n):
                dx, dy = (P[i + 1, 0] - P[i, 0]) * g / 360 * s.per, P[i + 1, 1] - P[i, 1]; u, v = s.dx(P[i, 0] * g), s.Y - P[i, 1]; t = np.clip((u * dx + v * dy) / (dx * dx + dy * dy + 1e-12), 0, 1); d = np.hypot(u - dx * t, v - dy * t); m = d < best; best[m] = d[m]; T[m] = (i + t[m]) / n; S[m] = np.sign(dx * v - dy * u)[m]
            k = np.clip(T / max(1e-3, ends[0]), 0, 1) * np.clip((1 - T) / max(1e-3, ends[1]), 0, 1); k = k * k * (3 - 2 * k); W = w * (1 + side * S * g); s.H += amp * k * np.exp(-(best / W) ** 2)
        return s
def smooth(P, n=5):
    m = len(P)
    if m < 3: return P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(m - 1): a, b, c, d = Q[i:i + 4]; t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [P[-1:]])
# ---------------------------------------------------------------- a trained body
def torso():
    m = Map(-.14, .56, .82); m.full, m.cut = 1.45, 1.7
    m.belly(28, .365, .068, .055, .0095, 10, p=2.8).line([(5, .318), (16, .300), (34, .300), (52, .322), (66, .36)], .0055, -.0075, ends=(.1, .3)).line([(0, .30), (0, .37), (0, .432)], .0050, -.0065, 0, (.1, .2)).line([(26, .432), (44, .405), (60, .385)], .008, -.0035)       # chest
    m.belly(20, .345, .02, .035, .0015, 40)
    for y, a, wx, wy, h in ((.268, 10.5, .0215, .0190, .0072), (.216, 10.5, .0215, .0190, .0078), (.164, 10, .0205, .0190, .0070), (.085, 8, .019, .042, .0050)): m.belly(a, y, wx, wy, h, 0, p=3.)                       # the six-pack
    m.line([(0, .30), (0, .2), (0, .10), (0, .0)], .0040, -.0060, 0, (.05, .3)).line([(24, .288), (25.5, .21), (24, .13), (17, .03)], .0065, -.0060, ends=(.1, .3)).belly(0, .118, .004, .006, -.006, 0, 0)
    for i, (y, a) in enumerate(((.292, 66), (.258, 60), (.224, 55), (.192, 50))): m.belly(a, y, .027, .0095, .0056, -26, p=2.4)                         # serratus, like fingers
    m.belly(50, .125, .050, .048, .0060, -18).line([(78, .075), (54, .035), (32, -.03), (18, -.08)], .008, -.0065, ends=(.2, .3)).line([(37, .19), (45, .13), (44, .08)], .007, -.0028)       # obliques and the line of the hip
    m.line([(4, .447), (20, .452), (40, .470)], .0050, .0060, ends=(.1, .3)).line([(8, .462), (24, .470)], .008, -.0045).line([(24, .436), (42, .448)], .006, -.0040)      # collar bone
    m.line([(180, .0), (180, .2), (180, .43)], .0085, -.0100, 0, (.15, .2)).belly(169, .10, .022, .13, .0070, 0, p=2.4)                                      # spine
    m.belly(150, .375, .042, .044, .0078, 24, p=2.6).belly(135, .335, .040, .024, .0062, 30).line([(166, .43), (163, .37), (156, .315), (146, .30)], .0060, -.0062)      # shoulder blade
    m.line([(178, .175), (166, .27), (158, .33)], .0055, -.0052).belly(140, .245, .060, .062, .0072, 20, p=2.6).line([(170, .07), (156, .13), (136, .19), (112, .26)], .0070, -.0050).line([(150, .455), (166, .44), (176, .40)], .007, -.0030).belly(166, .435, .030, .035, .0050, 20)
    return m.H
def upper():
    m = Map(-.08, .30, .30); m.full, m.cut = 1.45, 1.7
    m.belly(0, .165, .034, .062, .0065, p=2.6).line([(-2, .10), (2, .16), (0, .23)], .0030, -.0012, 0)
    m.line([(66, .115), (72, .17), (70, .24)], .0050, -.0060, ends=(.2, .2)).belly(140, .135, .036, .060, .0060, p=2.4).line([(180, .08), (180, .13), (180, .185)], .005, -.0045, 0).line([(146, .17), (158, .215), (180, .235)], .0055, -.0042, ends=(.2, .02))
    m.line([(24, .015), (48, .070), (78, .118), (112, .075), (148, .020)], .0055, -.0062, ends=(.15, .15)).line([(75, -.03), (78, .03), (78, .085)], .0045, -.0020)
    m.line([(20, .27), (28, .22), (22, .16), (30, .11)], .0022, .0011, 0)
    return m.H
def fore():
    m = Map(0, .30, .28); m.full, m.cut = 1.45, 1.7
    m.belly(38, .075, .030, .052, .0055, 6).belly(-45, .080, .030, .058, .0050, -6).belly(150, .090, .030, .060, .0045).line([(8, .03), (12, .09), (6, .16)], .0048, -.0052, 0).line([(78, .03), (72, .10), (62, .19)], .0042, -.0045, ends=(.2, .3)).line([(-85, .03), (-82, .11), (-72, .20)], .0042, -.0045).line([(118, .05), (112, .13), (104, .21)], .0036, -.0036)
    m.line([(-20, .02), (-8, .07), (-24, .13), (-10, .20)], .0020, .0012, 0, (.1, .1)).line([(100, .04), (92, .11), (105, .17)], .0020, .0011, 0).line([(170, .05), (150, .12), (160, .2)], .0020, .0010, 0).line([(0, .16), (4, .22), (4, .27)], .0030, .0016, 0)
    return m.H
def thigh():
    m = Map(0, .46, .55); m.full, m.cut = 1.45, 1.7
    m.belly(0, .20, .040, .13, .0060, p=2.6).line([(20, .06), (24, .18), (18, .32)], .0065, -.0062).belly(52, .22, .050, .12, .0060, p=2.4).belly(36, .372, .030, .044, .0092, -14).belly(-36, .372, .024, .036, .0030, 14, 0).line([(12, .415), (30, .43), (48, .418)], .0060, -.0050).belly(0, .442, .022, .020, .0060, 0, 0)
    m.line([(95, .05), (96, .2), (92, .36), (84, .44)], .0065, -.0060, ends=(.15, .1)).belly(150, .23, .046, .13, .0060).line([(180, .10), (180, .25), (180, .42)], .0060, -.0050, 0).line([(150, .33), (152, .42), (150, .46)], .006, .0040, ends=(.3, .02)); return m.H
def shin():
    m = Map(0, .46, .45); m.full, m.cut = 1.45, 1.7
    m.belly(158, .115, .038, .062, .0090, 0, p=2.6).line([(180, .04), (180, .12), (180, .185)], .0055, -.0060, 0).line([(180, .19), (158, .200), (128, .165), (110, .10)], .0060, -.0060, ends=(.02, .3)).belly(105, .20, .024, .085, .0040).line([(78, .05), (76, .17), (88, .30)], .0055, -.0050).line([(4, .05), (6, .2), (4, .36)], .0055, .0045, 0).belly(40, .13, .020, .085, .0042).belly(0, .025, .018, .020, .0060, 0, 0)
    m.line([(168, .27), (172, .34), (172, .43)], .006, -.0050).line([(180, .22), (180, .33), (180, .43)], .007, .0055, 0); return m.H
# ---------------------------------------------------------------- cloth
def folds(lo, hi, per, seed, n, amp=.0050, lean=0., spread=360, long=.5, extra=()):
    """Drapery: long folds with one steep side, wandering, joining and dying out."""
    r = np.random.RandomState(seed); m = Map(lo, hi, per); L = hi - lo
    for i in range(n):
        a = (i / n - .5) * spread + r.uniform(-8, 8); y0 = lo + L * r.uniform(-.05, .5); l = L * r.uniform(.5, 1.2) * long * 2; k = r.uniform(-14, 14) + lean; b = r.uniform(-12, 12)
        m.line([(a, y0), (a + k * .3 + b, y0 + l * .33), (a + k * .7 + b * .4, y0 + l * .66), (a + k, y0 + l)], r.uniform(.006, .013), amp * r.uniform(.5, 1.2) * (1 if i % 3 else -.8), 0, (.3, .4), r.uniform(.25, .5) * (1 if i % 2 else -1))
    for P, w, q, mir in extra: m.line(P, w, q, mir, (.12, .55), .4)
    return m.H
def coat(): return folds(-.14, .56, .82, 5, 9, .0030, extra=(([(75, .40), (52, .33), (30, .24)], .010, .0050, 1), ([(80, .36), (62, .27), (46, .16)], .011, .0056, 1), ([(105, .38), (125, .30), (150, .20)], .011, .0050, 1), ([(100, .34), (108, .22), (120, .10)], .011, .0050, 1), ([(20, .44), (34, .43), (56, .44)], .008, .0030, 1), ([(70, .10), (40, .075), (10, .08)], .009, .0045, 1), ([(85, .03), (110, .05), (150, .04)], .009, .0040, 1)))
def sleeve(): return folds(-.08, .30, .30, 9, 5, .0024, extra=(([(-120, .24), (-60, .20), (0, .19), (50, .21)], .0070, .0052, 0), ([(130, .27), (80, .235), (20, .235), (-30, .26)], .0065, .0052, 0), ([(170, .05), (120, .10), (60, .14)], .0080, .0040, 1), ([(20, .02), (40, .07), (30, .14)], .0080, .0032, 1)))
def sleeve2(): return folds(0, .30, .28, 12, 5, .0024, extra=(([(-140, .02), (-70, .055), (0, .045), (60, .02)], .0068, .0054, 0), ([(150, .04), (90, .085), (20, .075)], .0068, .0048, 0), ([(-160, .13), (-90, .16), (-20, .14)], .0068, .0036, 0), ([(40, .20), (100, .185), (170, .205)], .0062, .0034, 0)))
def leg1(): return folds(0, .46, .60, 21, 8, .0050, extra=(([(20, .0), (45, .10), (60, .24)], .012, .0070, 1), ([(-10, .02), (10, .12), (20, .28)], .012, .0060, 0), ([(150, .44), (90, .40), (30, .41)], .010, .0070, 1), ([(120, .38), (80, .33), (40, .34)], .010, .0050, 1)))
def leg2(): return folds(0, .46, .55, 33, 9, .0055, extra=(([(150, .02), (90, .07), (30, .06)], .010, .0070, 1), ([(120, .10), (70, .16), (10, .15)], .010, .0050, 1), ([(-150, .36), (-80, .40), (0, .385), (80, .40)], .010, .0070, 0), ([(160, .42), (80, .435), (0, .425)], .008, .0055, 1)))
def satin(): return folds(-.02, .30, .66, 41, 15, .0052, 6, long=.55)
def sash():
    m = Map(-.05, .05, .7)
    for i, (y, h) in enumerate(((-.030, .0030), (-.012, -.0034), (.006, .0032), (.022, -.0032), (.036, .0026))): m.line([(-178, y), (-90, y + .005 * (-1) ** i), (0, y - .003), (90, y + .004 * (-1) ** i), (178, y)], .0050, h, 0, (.01, .01), .3)
    return m.H
def wrap():
    m = Map(0, .30, .24)
    for i in range(13): y = .02 + i * .0215; d = .010 * (1 if i % 2 else -.8); m.line([(-190, y - d), (-90, y), (0, y + d), (90, y), (190, y - d)], .0030, -.0022, 0, (.01, .01), .5)
    return m.H
def wrap2():
    m = Map(0, .46, .30)
    for i in range(11): y = .27 + i * .017; d = .007 * (1 if i % 2 else -.8); m.line([(-190, y - d), (-90, y), (0, y + d), (90, y), (190, y - d)], .0032, -.0024, 0, (.01, .01), .5)
    return m.H
def combed():
    """Hair combed straight back: the form's axis runs from brow to nape."""
    m = Map(-.10, .12, .56); a = m.X / m.per * 2 * math.pi; y = m.Y; w = a + .10 * np.sin(y * 26 + a * 2) + .05 * np.sin(y * 61 + a * 5); m.H = .0016 * np.sin(w * 26) + .0010 * np.sin(w * 47 + 1.3) + .0006 * np.sin(w * 95 + y * 20); return m.H
# ---------------------------------------------------------------- the face: x to its left, y up, 1 = skull radius, flat on
class FaceMap:
    def __init__(s): y, x = np.mgrid[0:REL, 0:REL]; s.x = ((x + .5) / REL - .5) * 2; s.y = -.42 - ((y + .5) / REL - .5) * 2; s.H = np.zeros((REL, REL))
    def b(s, x, y, wx, wy, amp, rot=0, both=1, p=2.):
        for g in ((1, -1) if both else (1,)): d, e = s.x - x * g, s.y - y; r = math.radians(rot * g); u, v = d * math.cos(r) + e * math.sin(r), e * math.cos(r) - d * math.sin(r); s.H += amp * np.exp(-(np.abs(u / wx) ** p + np.abs(v / wy) ** p))
        return s
    def l(s, P, w, amp, both=1, side=0.):
        P = smooth(np.array(P, float))
        for g in ((1, -1) if both else (1,)):
            best = np.full(s.H.shape, 1e9); T = np.zeros_like(best); S = np.zeros_like(best); n = len(P) - 1
            for i in range(n): dx, dy = (P[i + 1, 0] - P[i, 0]) * g, P[i + 1, 1] - P[i, 1]; u, v = s.x - P[i, 0] * g, s.y - P[i, 1]; t = np.clip((u * dx + v * dy) / (dx * dx + dy * dy + 1e-12), 0, 1); d = np.hypot(u - dx * t, v - dy * t); m = d < best; best[m] = d[m]; T[m] = (i + t[m]) / n; S[m] = np.sign(dx * v - dy * u)[m]
            k = np.clip(T / .25, 0, 1) * np.clip((1 - T) / .25, 0, 1); k = k * k * (3 - 2 * k); s.H += amp * k * np.exp(-(best / (w * (1 + side * S * g))) ** 2)
        return s
def face(age=0., frown=.5, full=0.):
    m = FaceMap()
    m.b(.33, -.255, .185, .105, -.0105, -4, p=2.4).b(.335, -.275, .115, .062, .0058, 0, p=2.2).l([(.16, -.225), (.30, -.180), (.48, -.225)], .022, -.0022).l([(.17, -.345), (.32, -.375), (.48, -.335)], .024, -.0020 - .0022 * age)          # sockets, balls, lids
    m.b(.30, -.090, .20, .050, .0036, 8).b(.0, -.12, .05, .06, .0012, 0, 0).b(.47, -.50, .17, .10, .0040, 28).b(.44, -.82, .15, .17, -.0030 + .002 * full, 18)                                                                                           # brow, cheekbone, hollow cheek
    m.l([(.135, -.60), (.215, -.72), (.265, -.88), (.25, -.99)], .030, -.0032 - .0034 * age).b(.0, -.795, .035, .050, -.0022, 0, 0).b(.0, -1.045, .17, .030, -.0044, 0, 0)                                                                            # from nose to mouth, under the lip
    m.l([(.0, -.905), (.12, -.905), (.24, -.925)], .013, -.0052).b(.07, -.868, .10, .026, .0030 + .0016 * full).b(.0, -.958, .13, .034, .0044 + .0020 * full, 0, 0).b(.265, -.925, .030, .035, -.0022)                                                  # lips
    m.b(.105, -.668, .030, .024, -.0030).l([(.125, -.55), (.165, -.61), (.140, -.675)], .018, -.0030)                                                                                                                                                 # nostrils
    if frown: m.l([(.055, -.12), (.070, -.04), (.058, .05)], .016, -.0030 * frown).b(.10, -.115, .06, .035, .0022 * frown)
    if age: [m.l([(.0, y), (.20, y + .015), (.42, y - .02)], .014, -.0012 * age) for y in (.10, .20, .30)]; m.l([(.17, -.36), (.27, -.45), (.40, -.47)], .022, -.0024 * age).l([(.55, -.25), (.64, -.21)], .012, -.0014 * age).l([(.55, -.30), (.64, -.32)], .012, -.0014 * age)
    return m.H
MAPS = dict(torso=torso, upper=upper, fore=fore, thigh=thigh, shin=shin, coat=coat, sleeve=sleeve, sleeve2=sleeve2, leg1=leg1, leg2=leg2, satin=satin, sash=sash, wrap=wrap, wrap2=wrap2, combed=combed)
def get(name, *a):
    """Height maps are worked out once and kept in .cache."""
    import hashlib, os; k = hashlib.md5((open(__file__).read() + name + str(a)).encode()).hexdigest()[:10]; fn = f'.cache/relief_{name}_{k}.npy'
    if os.path.exists(fn): return np.load(fn)
    H = (face if name == 'face' else MAPS[name])(*a).astype('f4'); os.makedirs('.cache', exist_ok=True); np.save(fn + f'.{os.getpid()}.npy', H); os.replace(fn + f'.{os.getpid()}.npy', fn); return H
