"""Drawn characters on the move: parts laid down at any size, hair and cloth in the wind, and a walk whose feet stay where they are put.

A part is a string of .keys items, one to a line, drawn once round 0,0. put() lays it down; a warp, any function (x, y) -> (x, y), bends it on the way.
then(f, g) joins warps. The walk is a Stride: give it the character's own measures and it gives feet, hips, knees and a leg to draw at any
phase p of the cycle (0: the near heel lands, .5: the far one), and warps that carry coat, cape, arms and head along:

  S = Stride(leg=274, hip=295, stride=176)       leg: hip to ankle; hip: how high the hips ride; stride: how far a planted foot travels under the body
  colors=                                        colour names for near and far: boot, its shade, trouser, its shade; and strap, shine
  S.leg('n', p, x, y, s, near=True)              trouser leg and boot
  S.lean(p)  S.coat(p)  S.cape(p)  S.arm(p, near, shoulder=(0,-392), elbow=-330)  S.head(p)
  S.sleeve('n', p, x, y, s, near=True, on='bd')  a whole arm: sleeve grown out of the body item on=, cuff, wrist and a hand that trails the swing
  hand('relaxed', at='arm')                      a hand by itself: relaxed, mitten
  S.pace(s, fps)                                 how far the ground must run back in a frame; at that pace the feet do not slide
  S.check()                                      slipping feet, feet through the floor, knees that overstretch"""
import math, re
NUM = r'-?\d+\.?\d*'
def put(items, x=0, y=0, s=1., pre='', warp=None, flip=False, turn=0, ink=None):
    """Lay drawings down: scale s, at x,y. Widths follow the scale a little slower, as a smaller drawing is inked with the same pen."""
    k = s ** .8 if ink is None else ink; a = math.radians(turn); ca, sa = math.cos(a), math.sin(a); out = []
    def T(px, py, w=True):
        if warp and w: px, py = warp(px, py)
        if flip: px = -px
        return x + s * (px * ca - py * sa), y + s * (px * sa + py * ca)
    pt = lambda m: '%.2f,%.2f' % T(float(m[1]), float(m[2]))
    for ln in (items if isinstance(items, list) else items.split('\n')):
        ln = ln.split('#')[0].strip()
        if not ln: continue
        if ln.startswith('dot '):                                                          # a circle goes down as a shape of its own, so that it can be turned and bent like the rest
            h = ln.split(); (a0, b0), (a1, b1) = (map(float, q.split(',')) for q in h[3:5]); ln = ' '.join(['fill', *h[1:3], *h[5:]]) + ' : ' + ' '.join(f'{a0 + a1 * 1.035 * math.cos(v * math.pi / 6):.2f},{b0 + b1 * 1.035 * math.sin(v * math.pi / 6):.2f}' for v in range(12))
        head, d = ln.split(' : '); h = head.split(); h[1] = pre + h[1]
        if h[0] == 'line' or h[0] == 'hatch': j = 2 if h[0] == 'line' else 3; h[j] = '%.2f' % (float(h[j]) * k)
        for n, q in enumerate(h):
            if '=' not in q: continue
            o, v = q.split('=', 1)
            if o in ('from', 'til'): v = '%.1f,%.1f' % T(*map(float, v.split(',')), False)
            elif o in ('in', 'g'): v = pre + v
            elif o == 'w': v = '%.2f' % (float(v) * k)
            elif o in ('len', 'spread', 'soft'): v = '%.2f' % (float(v) * s)
            elif o == 'shade': c, dx, dy = v.split(','); v = '%s,%.2f,%.2f' % (c, float(dx) * s * (-1 if flip else 1), float(dy) * s)
            h[n] = f'{o}={v}'
        out.append('      ' + ' '.join(h) + ' : ' + re.sub(f'({NUM}),({NUM})', pt, d))
    return out
def yaw(R, a):
    """Turn what is drawn on something round: what faced us slides to the right, faster in the middle than at the edges."""
    def f(x, y):
        q = R(y) if callable(R) else R
        if abs(x) >= q: return (x if x > 0 else x + q * (1 - math.cos(a))), y
        return q * math.sin(min(math.pi / 2, math.asin(x / q) + a)), y
    return f
def mix(xs, ys):
    def f(v):
        if v <= xs[0]: return ys[0]
        for a, b, p, q in zip(xs, xs[1:], ys, ys[1:]):
            if v <= b: return p + (q - p) * (v - a) / (b - a)
        return ys[-1]
    return f
def then(*fs):
    def g(x, y):
        for f in fs:
            if f: x, y = f(x, y)
        return x, y
    return g
def rest(items, *names): return [l for l in items.split('\n') if l.split() and l.split()[1].startswith(names)]
def but(items, *names): return [l for l in items.split('\n') if l.split() and not l.split()[1].startswith(names)]
def dup(items):
    n = [l.split()[1] for l in items if l.split()[0] != 'stamp']; d = sorted({k for k in n if n.count(k) > 1})
    if d: raise SystemExit(f'two parts called {d}')
    return items
def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)
def wind(a, ph):
    """Hair in a wind from the right: still at the roots, and a wave that runs out to the tips."""
    def f(x, y):
        k = min(1, max(0, (y + 230) / 420)) ** 1.3 + max(0, abs(x) - 190) / 260; k = min(1.5, k); return x - a * k * (.55 + .6 * math.sin(ph + x / 120 - y / 95)), y - a * k * (.18 + .42 * math.sin(ph + x / 85 + 1.1))
    return f if a else None
def sway(a, ph, m=-1):
    """The coat in the same wind: the hem lifts and folds travel round it."""
    def f(x, y):
        k = min(1, max(0, (y + 440) / 250)) ** 1.2; return x + m * a * k * (.7 + .55 * math.sin(ph - m * x / 60 + y / 80)), y - a * k * (.12 + .32 * math.sin(ph - m * x / 42))
    return f

def bend(a, b, X=0, Y=-392, E=-330):
    """An arm swung from the shoulder by a, and closed at the elbow by b."""
    def f(x, y):
        t = b * ease((y - E + 16) / 32); c, d = math.cos(t), math.sin(t); u, v = x - 4, y - E
        if t: x, y = 4 + u * c + v * d, E - u * d + v * c
        c, d = math.cos(a), math.sin(a); u, v = x - X, y - Y; return X + u * c + v * d, Y - u * d + v * c
    return f
HANDS = dict(                                                                              # lying along x, the wrist at 0,0 and well up inside the sleeve; thumb to the front
    relaxed=('''fill {n} {c} w=1.5 c=ink shade={d},{sx},{sy} : -26,-10! 4,-10 16,-15 28,-23 41,-28 50,-26 51,-20 43,-14! 56,-13 70,-10 82,-4 87,2 84,6 79,6! 82,10 80,14 74,14! 74,18 69,20 63,18! 60,21 53,22 46,20! 30,18 14,12 -26,11!''',
             '''line {n}a 1.3 c={l} t=.5,.2 : 54,-3 66,-1 79,6''', '''line {n}b 1.3 c={l} t=.5,.2 : 52,5 62,8 74,14''', '''line {n}c 1.3 c={l} t=.5,.2 : 48,12 55,15 63,18''', '''line {n}d 1.4 c={l} t=.1,.7 : 43,-14 36,-11 30,-5'''),
    mitten=('''fill {n} {c} w=1.8 c=ink shade={d},{sx},{sy} : -26,-15! 4,-15 13,-17 20,-28 32,-41 45,-44 52,-37 48,-26 43,-21! 60,-22 76,-13 82,2 76,17 60,25 40,25 22,20 8,15 -26,15!''',
            '''line {n}a 1.5 c={l} t=.1,.7 : 43,-21 36,-15 30,-6''', '''line {n}b 1.4 c={l} t=.2,.2 : 4,-14 6,0 4,14''', '''line {n}c 1.4 c={l} t=.2,.2 : 11,-15 13,0 11,15'''))
def hand(kind, name, size=1., at=None, turn=0., color='skin', dark='skinsh', line='inkb', place=None, flip=False):
    """A hand to hang on a limb (at=) or to set down: place=(x, y, degrees), 90 hangs straight down."""
    o = []
    for l in HANDS[kind]:
        l = l.format(n=name, c=color, d=dark, l=line, sx=7, sy=-3)
        if at: a, b = put(l, 0, 0, size)[0].strip().split(' : '); o.append(f'      {a} at={at} over=1 turn={turn:.1f} : {b}' + '')
        else: o += put(l, *place[:2], size, turn=place[2], warp=(lambda x, y: (x, -y)) if flip else None)
    return o
class Stride:
    """One way of walking for one pair of legs, seen from the side, walking to the right."""
    def __init__(s, leg=274., hip=295., stride=176., stand=.6, bob=6., heel=20., push=46., lift=13., swing=.5, elbow=.3, back=-.2, width=(74, 56, 44), shoe=1., lean=.06, hem=-190., waist=-400., colors=None):
        s.bone, s.hip, s.stride, s.stand, s.bob, s.heel, s.push, s.up, s.swing, s.elbow, s.back, s.width, s.shoe, s.tilt, s.hem, s.waist = leg / 2, hip, stride, stand, bob, heel, push, lift, swing, elbow, back, width, shoe, lean, hem, waist
        s.colors = colors or dict(near=('boot', 'boots', 'leg', 'legs'), far=('boots', 'straps', 'legs', 'ink'))
    bow = 0.                                                                               # how far the back is bent forward from the hips, in radians: to take something, to look down at somebody
    settle = 0.                                                                            # 1: standing, at the phases stand/2 and stand/2 + .5, where the feet pass each other
    def pace(s, z=1., fps=24, cycle=24): return s.stride / s.stand / cycle * z * 24 / fps
    def foot(s, p):
        """Ankle (from the point on the ground under the hips) and tilt of the boot at phase p. On the ground it moves back at a steady pace, rolling heel to toe."""
        p %= 1.; k = s.shoe; HE, TO, UP = -26 * k, 60 * k, 38 * k; ST = s.stand; rot = lambda a, x, y: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)); lift = lambda q: math.radians(-s.heel * (1 - ease(q / .09)) + s.push * ease((q - .36) / (ST - .36)) ** 1.3)
        def down(q):
            a = lift(q); g = s.stride * (.5 - q / ST); piv = HE if a < 0 else TO; dx, dy = rot(a, -piv, -UP); return g + piv + dx, dy, a
        if p < ST: return down(p)
        if s.settle: q = s.settle; s.settle = 0.; X, Y, A = s.foot(p); s.settle = q; return X + (14 - X) * q, Y + (-38 * k - Y) * q, A * (1 - q)          # coming to a stand: the free foot is put down beside the other
        u = (p - ST) / (1 - ST); x0, y0, a0 = down(ST - 1e-6); x1, y1, a1 = down(0); v = -s.stride / ST * (1 - ST); h = lambda a, b, m, n: (2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * m + (3 * u ** 2 - 2 * u ** 3) * b + (u ** 3 - u ** 2) * n
        return h(x0, x1, v * .8, v * .8), h(y0, y1, -30, 40) - s.up * math.sin(math.pi * u) ** 2, a0 + (a1 - a0) * ease(u * 1.12)
    def hips(s, p): return -s.hip - s.bob * math.cos(4 * math.pi * (p - .33)) - s.settle * .6 * max(0, 2 * s.bone - s.hip + 38 * s.shoe - s.bob), 3 * math.cos(4 * math.pi * (p - .05))
    def joints(s, p, near):
        hy, hx = s.hips(p if near else p - .5); ax, ay, a = s.foot(p); hx -= 8 if near else -4; A = s.bone; D = math.hypot(ax - hx, ay - hy); d = min(D, 2 * A - .4); t = math.atan2(ay - hy, ax - hx) - math.acos(d / 2 / A); return (hx, hy), (hx + A * math.cos(t), hy + A * math.sin(t)), (ax, ay, a), D - 2 * A
    def knee(s, p, near): return s.joints(p, near)[1]
    def leg(s_, k, p, x, y, s, near):
        """Trouser leg and boot. The boot is one piece of leather: shaft along the shin, foot on the ground, the ankle filled to a curve."""
        from shapely import geometry as G; from shapely.ops import unary_union
        (hx, hy), K, (ax, ay, a), _ = s_.joints(p, near); z = s_.shoe; h = min(1, s_.bone / 137 * 1.15)
        q = math.atan2(ay - K[1], ax - K[0]); u = (math.cos(q), math.sin(q)); n = (u[1], -u[0]); S = lambda l, w: (ax - u[0] * l * z * h + n[0] * w * z, ay - u[1] * l * z * h + n[1] * w * z); ca, sa = math.cos(a), math.sin(a); F = lambda px, py: (ax + z * (px * ca - (py + 38) * sa), ay + z * (px * sa + (py + 38) * ca))
        roll = max(0, a) * .55; T = lambda px, py: F(px, py) if px < 30 else F(30 + (px - 30) * math.cos(roll) + (py + 6) * math.sin(roll), -6 - (px - 30) * math.sin(roll) + (py + 6) * math.cos(roll))       # the sole bends at the ball
        shaft = G.Polygon([S(76, -27), S(76, 27), S(30, 24), S(0, 23), S(0, -23), S(30, -24)]); ft = G.Polygon([T(*c) for c in ((-26, 0), (-27, -28), (-24, -48), (0, -58), (22, -52), (34, -44), (50, -38), (64, -30), (72, -20), (73, -4), (68, 0), (30, 0))]); U = unary_union([shaft, ft, G.Point(ax, ay).buffer(24 * z)]).buffer(9 * z).buffer(-18 * z).buffer(9 * z); c = list(U.exterior.coords)[:-1]
        P = lambda L: ' '.join(f'{x + s * i:.2f},{y + s * j:.2f}' for i, j in L); PC = lambda L: ' '.join(f'{x + s * i:.2f},{y + s * j:.2f}!' for i, j in L); w = s ** .8; c0, c1, l0, l1 = s_.colors['near' if near else 'far']; W = s_.width
        import numpy as np; c = np.array(c); c = c[::max(1, len(c) // 70)]
        out = [f'      limb {k}lg {l0} {P([(hx, hy)])} {P([K])} {P([(ax - u[0] * 60 * h, ay - u[1] * 60 * h)])} {W[0] * s:.1f},{W[1] * s:.1f},{W[2] * s:.1f} bend=.3 w={1.5 * w:.2f} shade={l1},{9 * s:.1f},{-2 * s:.1f}',
               f'      fill {k}bt {c0} w={2 * w:.2f} c=ink shade={c1},{13 * s:.1f},{-5 * s:.1f} : {PC(c)}', f'      fill {k}so ink in={k}bt : {PC([T(-34, -9), T(0, -8), T(30, -8), T(82, -9), T(84, 6), T(30, 4), T(-34, 4)])}',
               f'      line {k}st {2.6 * w:.2f} c={s_.colors.get('strap', 'straps')} t=0,0 in={k}bt : {P([S(40, -28), S(34, 0), S(40, 28)])}', f'      line {k}c1 {1.5 * w:.2f} c=ink t=.2,.6 in={k}bt : {P([S(12, 24), S(7, 10), S(9, -4)])}', f'      line {k}c2 {1.4 * w:.2f} c=ink t=.2,.6 in={k}bt : {P([S(21, 24), S(16, 12), S(18, 0)])}',
               f'      fill {k}cf {c0} w={1.8 * w:.2f} c=ink shade={c1},{16 * s:.1f},0 : {PC([S(84, -30), S(79, 0), S(84, 30), S(62, 29), S(57, 0), S(62, -30)])}']
        if near: out.insert(3, f'      fill {k}hi {s_.colors.get('shine', 'bootl')} in={k}bt : {PC([T(36, -41), T(52, -36), T(66, -26), T(52, -27), T(40, -33)])}')
        return out
    def rise(s, p): hy, hx = s.hips(p); return hx, hy + s.hip
    def beat(s, p): return -math.sin(2 * math.pi * (p + .22))
    def lean(s, p):
        hx, up = s.rise(p); sb, cb = math.sin(s.bow), math.cos(s.bow)
        def f(a, b):
            h = -(b + s.hip - 10)
            if h <= 0: return a + hx, b + up
            return a + hx + h * s.tilt + h * sb, b + up + h * (1 - cb) + (a * sb * min(1., h / 120) if sb else 0.)
        return f
    def coat(s, p, half=(90, 110)):
        """The skirt of a coat, half= its half width at the hem before and behind: the knee pushes it out in front, the trailing leg behind, and the hem swings late."""
        fr, bk = max(s.knee(p, True)[0], s.knee(p - .5, False)[0]), min(s.foot(p)[0], s.foot(p - .5)[0]); tp = 2 * math.pi
        def f(a, b):
            k = min(1, max(0, (b - s.waist) / (s.hem - s.waist))) ** 1.3; g = a / half[0] if a > 0 else a / half[1]; a2 = a + k * (max(0, g) * max(0, fr - 34) * .95 + max(0, -g) * (bk * .26 - 16)) + k * 5 * math.sin(tp * 2 * p - 1.2 - a / 40); return a2, b - k * (7 * abs(g) + 5 * math.sin(tp * 2 * p + a / 34)) - k * max(0, -g) * 9
        return f
    def cape(s, p, top=-470, deep=110):
        tp = 2 * math.pi; q = lambda b: max(0, (b - top) / deep); return lambda a, b: (a + q(b) * 4 * math.sin(tp * 2 * p - .9 - a / 50) - q(b) * 3, b - q(b) * 4 * math.sin(tp * 2 * p - .4 + a / 30))
    def arm(s, p, near, shoulder=(0, -392), elbow=-330):
        w = s.beat(p) * (1 if near else -1); return bend(s.swing * w + s.back, s.elbow + .22 * w, *shoulder, elbow)
    def sleeve(s, k, p, x, y, z, near=True, shoulder=(0, -392), upper=66, fore=66, width=(54, 46, 40), on=None, color=('coat', 'coats'), cuff=('coat', 'coats'), hand_=('relaxed', 'skin', 'skinsh'), size=.75, line='inkb', w=2.2, folds=None, deep=16, warp=None, pose=None):
        """A whole arm at phase p, or held in pose=(upper, elbow, wrist) degrees. The hand starts inside the sleeve and the cuff goes round it, so it comes out of the cloth."""
        b = s.beat(p) * (1 if near else -1); late = -math.sin(2 * math.pi * (p - .07 + .22)) * (1 if near else -1); a, e, t = (s.swing * b + s.back, s.elbow + .22 * b, math.degrees(.34 * (b - late)) + 6) if pose is None else (math.radians(pose[0]), math.radians(pose[1]), pose[2])
        S_ = shoulder; E = S_[0] + upper * math.sin(a), S_[1] + upper * math.cos(a); H = E[0] + fore * math.sin(a + e), E[1] + fore * math.cos(a + e); g = then(warp) if warp else lambda i, j: (i, j); P = [g(*q) for q in (S_, E, H)]; Q = ' '.join(f'{x + i * z:.2f},{y + j * z:.2f}' for i, j in P); v = z ** .8; h = width[2] / 2 + 2.5; deep = max(deep, 37 * size)                            # the cuff is always deep enough to hide where the hand begins
        n = f'{k}arm'; o = [f'      limb {n} {color[0]} {Q} {",".join(f"{q * z:.1f}" for q in width)} bend=.42 w={w * v:.2f} taper=.34 root=.62 web=.8 shade={color[1]},{9 * z:.1f},{-2 * z:.1f}' + (f' folds={color[1]},{folds}' if folds else '') + (f' on={on}' if on else '')]
        o += hand(hand_[0], f'{k}hand', size * z, n, -t, hand_[1], hand_[2], line)
        o += [f'      fill {k}cuff {cuff[0]} at={n} over=1 w={w * .9 * v:.2f} c=ink shade={cuff[1]},{8 * z:.1f},{-2 * z:.1f} : ' + ' '.join(f'{i * z:.2f},{j * z:.2f}{c}' for i, j, c in ((-deep, -h, '!'), (0, -h - 1, '!'), (5.5, -h * .45, ''), (6.5, h * .3, ''), (0, h + 1, '!'), (-deep, h, '!'), (-deep + 5.5, h * .3, ''), (-deep + 4.5, -h * .45, '')))]
        return o
    def head(s, p, neck):
        """Where the head goes (from where it was drawn, neck= its height above the hips) and how far it nods, in degrees."""
        hx, up = s.rise(p); tp = 2 * math.pi; return hx + neck * (s.tilt + math.sin(s.bow)), up + 1.5 * math.cos(tp * 2 * (p - .08)) + neck * (1 - math.cos(s.bow)), 2 + 1.6 * math.cos(tp * 2 * p) + math.degrees(s.bow) * .6
    def check(s, cycle=24):
        bad = []; pt = lambda p, x: (lambda ax, ay, a: (ax + x * math.cos(a) - 38 * s.shoe * math.sin(a), ay + x * math.sin(a) + 38 * s.shoe * math.cos(a)))(*s.foot(p)); v = s.pace(cycle=cycle); last = None; slip = deep = 0
        for k in range(int(s.stand * cycle * 4)):
            p = k / cycle / 4; h = s.foot(p)[2] < 0; q = pt(p, (-26 if h else 60) * s.shoe)
            if last and last[1] == h: slip = max(slip, abs(q[0] - last[0] + v / 4) * 4)
            last = q[0], h; deep = max(deep, abs(q[1]))
        over = max(s.joints(k / 96, n)[3] for k in range(96) for n in (True, False))
        if slip > .2: bad.append(f'planted feet slide {slip:.1f} a frame')
        if deep > 1: bad.append(f'planted feet are {deep:.1f} off the ground')
        if over > s.bone * .03: bad.append(f'the leg is {over:.0f} too short for this stride: lower hip= or shorten stride=')
        return bad
class Gait:
    """Someone who sets off, walks and stops, frame by frame: x, the phase of the walk and how far the figure has settled. scale: of the figure; marks: (frame, x to walk to, None: on and on).
    walking: is on the way already when the shot begins. The planted foot never slides: the phase follows the ground."""
    def __init__(g, S, scale, frames, x, marks=(), walking=False, cycle=28, up=12, down=18):
        rest = S.stand / 2; per = S.stride / S.stand * scale; v = per / cycle; g.v, g.x, g.phase, g.settle, g.steps = v, [], [], [], []; M = sorted(marks); st = not walking; X, p = x, rest; f0 = 0; n = 0
        def put(f, X, p, w): g.x.append(X); g.phase.append(p); g.settle.append(w)
        far = lambda d: 1 - ease(min(1, max(0, d) / .19))
        while len(g.x) < frames:
            if n >= len(M): put(0, X, p, 1. if st else 0.); continue
            t, to, n = M[n][0], M[n][1], n + 1
            while len(g.x) < min(t, frames): put(0, X, p, 1.)
            D = v * (frames + 40) if to is None else abs(to - X); a = up if st else 0; b = 0 if to is None else down
            if st and to is not None: D = max(1, round(D / per * 2)) * per / 2                       # whole steps, so that both ends are a stand
            k = min(1, D / max(1e-6, v * (a + b) / 2)); a, b = a * k, b * k; T = D / v + (a + b) / 2; P = D / per; p0 = p if st else rest - P; q0 = p0; X0 = X; j = 0
            while len(g.x) < frames and j < T:
                s = (j * j / (2 * a) if j < a else j - a / 2 if j < T - b else T - b - a / 2 + (b - (T - j) ** 2 / b) / 2) * v; q = p0 + s / per
                put(0, X0 + s, q, max(far(q - p0) if st else 0., far(p0 + P - q) if to is not None else 0.)); j += 1
            X, p, st = X0 + D, p0 + P, True
        g.steps = [f for f in range(1, frames) for o in (0, .5) if math.floor(g.phase[f] + o) > math.floor(g.phase[f - 1] + o)] + [f for f in range(1, frames) if g.settle[f] >= .97 > g.settle[f - 1] and g.phase[f] != g.phase[0]]
        g.ends = (g.x[0], g.x[-1])
    def check(g, S, scale):
        """A flat foot that slides over the ground, or a jump on the way in or out of a stand."""
        bad = []
        for f in range(1, len(g.x)):
            for o in (0, .5):
                a, b = (g.phase[f - 1] - o) % 1, (g.phase[f] - o) % 1
                if .1 < a <= b < .36 and abs(g.x[f] - g.x[f - 1] + scale * (S.foot(b)[0] - S.foot(a)[0])) > .6: bad.append(f'{f}: a planted foot slides')
            if abs(g.x[f] - g.x[f - 1]) > g.v * 1.05: bad.append(f'{f}: a leap of {abs(g.x[f] - g.x[f - 1]):.0f}')
        return bad
