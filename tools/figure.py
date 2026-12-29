"""A character from its drawings: a head seen from the front and the side (three-quarters too, if the engine's own is not good enough), a body from
both, a leg from the front, and the measures of a walk. Everything else, every angle, pose, step and expression, is the engine's.

  MISO = Figure('miso', COL, FRONT, SIDE, solid='axis=-40 skull=face,look:face ...', body=BODY, body_f=BODY_F, leg_f=LEG_F, stride=Stride(...), arms=Arms(...), head=.30, neck=-440)
  MISO.props()                              colours, views and the solid, for the top of a .keys file
  MISO.front(x, y, s, poses, face)          facing us;  face=(how the head is stamped, its mood)
  MISO.walk(p, x, y, s, face, arms)         from the side at phase p of the walk
Give colours names of their own, so that two characters can share a film. sheet(MISO, out) draws all of it on one page: look at every head large."""
import math, os, re, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from engine.arms import stroll
from engine.stride import dup, put, then
def both(lines):
    """A front view written once: an item whose name ends in + is drawn on our right and, mirrored, on our left (names r and l)."""
    out = []
    for l in lines.strip().split('\n'):
        w = l.split()
        if len(w) < 2 or not w[1].endswith('+'): out.append(l); continue
        n = w[1][:-1]; flip = lambda t: re.sub(r'(-?\d+\.?\d*),(-?\d+\.?\d*)', lambda m: f'{-float(m[1]):g},{m[2]}', t); a, d = l.split(' : '); ref = lambda t, k: re.sub(r'\b(in|under|less|g)=(\w+)\+', rf'\1=\g<2>{k}', t).replace(n + '+', n + k, 1)
        side = lambda t: re.sub(r'(from|til)=(-?[\d.]+)', lambda m: f'{m[1]}={-float(m[2]):g}', t); out += [ref(side(a), 'l') + ' : ' + flip(d), ref(a, 'r') + ' : ' + d]
    return '\n'.join(out)
def wag(t, a=6, root=(-70, -170)):
    """A tail sways from its root, the tip last and furthest."""
    def f(x, y):
        r = math.hypot(x - root[0], y - root[1]); k = min(1.4, r / 170); b = math.radians(a * k) * math.sin(2 * math.pi * t * (1. if a > 6 else .42) - 1.5 * k); c, d = math.cos(b), math.sin(b); u, v = x - root[0], y - root[1]; return root[0] + u * c - v * d, root[1] + u * d + v * c
    return f
class Figure:
    def __init__(s, name, col, front, side, solid, body, body_f, leg_f, stride, arms, three=None, head=.29, neck=-546, fore=6, on='bd', tail=None, tail_f=None, under='neck', over='face,look', coat=(104, 112), skirt=330, collar=()):
        s.collar = [l for l in body.strip().split('\n') if l.split()[1] in collar]; body = '\n'.join(l for l in body.strip().split('\n') if l.split()[1] not in collar)
        s.collar_f = [l for l in both(body_f).strip().split('\n') if l.split()[1] in collar or any(f'in={c}' in l.split() for c in collar)]
        s.name, s.col, s.v0, s.v90, s.v40, s.solid, s.body, s.body_f, s.leg_f, s.S, s.arms, s.Z, s.neck, s.fore, s.on, s.tail, s.tail_f, s.under, s.over, s.half, s.skirt = name, col, both(front), side, three, solid, body, both(body_f), leg_f, stride, arms, head, neck, fore, on, tail, tail_f, under, over, coat, skirt
    def props(s):
        ln = lambda d: ['  ' + l for l in d.strip().split('\n')]; V = [('front', s.v0, 0), ('three', s.v40, 40), ('side', s.v90, 90)]; V = [v for v in V if v[1]]
        return [f'color {k} {v}' for k, v in s.col.items()] + sum([[f'prop {s.name}.{n}'] + ln(d) for n, d, _ in V], []) + [f'solid {s.name} ' + ' '.join(f'{a}:{s.name}.{n}' for n, _, a in V) + ' ' + s.solid]
    def front(s, x, y, z, poses, face, nod=0, bob=0, hold={}, swing={}, f_=0):
        A = s.arms; b, f = [], []; hd = f'{x:.2f},{y + (bob + s.neck) * z:.2f}'; up = lambda i: put(i, x, y + bob * z, z)
        for k in sorted(poses, key=lambda k: A.joints(k, poses[k], 0)[0][2][2]): i, j = A.draw(k, poses[k], 0, x, y + bob * z, z, on=s.on, hold=hold.get(k), swing=swing.get(k, 0)); b += i; f += j
        far = [re.sub(r'^(\s*\w+ )', r'\1r', re.sub(r' in=', ' in=r', l)) for l in put(s.leg_f, x, y, z, flip=True)]
        return (put(s.tail_f, x, y + bob * z, z, warp=wag(f_ / 24)) if s.tail_f else []) + put(s.leg_f, x, y, z) + far + b + [f'      stamp {face[0]} {hd} {nod:.2f} {s.Z * z:.4f} only={s.under} as=h'] + up('\n'.join(l for l in s.body_f.strip().split('\n') if l not in s.collar_f)) + [l for l in f if l.split()[0] == 'limb'] + (up('\n'.join(s.collar_f)) if s.collar_f else []) + [f'      stamp {face[0]} {hd} {nod:.2f} {s.Z * z:.4f} only={s.over} as=h {face[1]}'] + [l for l in f if l.split()[0] != 'limb']          # sleeve, collar, head, hand: the line of the shoulder never crosses a scarf or a chin
    def walk(s, p, x, y, z, face, arms=None, hold={}, swing={}, nod=0, f=0):
        S, A = s.S, s.arms; lean = S.lean(p); dx, dy, tip = S.head(p, s.skirt); q = lambda i, *v: put(i, x, y, z, '', then(*v)); P = dict(r=stroll(S, p, True), l=stroll(S, p, False)) | (arms or {})
        (far, n1), (n0, near) = (A.draw(k, P[k], 90, x, y, z, on=s.on, warp=lean, hold=hold.get(k), swing=swing.get(k, 0)) for k in 'lr'); hd = f'{x + (dx + s.fore) * z:.2f},{y + (dy + s.neck) * z:.2f}'; t = tip + nod; near = n1 + near; k = next((i + 1 for i, l in enumerate(near) if l.split()[:2] == ['limb', 'rarm']), 0) if s.collar else 0
        near = near[:k] + (q(s.collar, S.coat(p, s.half), lean) if k else []) + near[k:]          # the sleeve grows out of the coat, and a collar lies over that
        return (q(s.tail, wag(f / 24 if S.settle > .99 else p * 1.0, 9 if S.settle < .99 else 5), lean) if s.tail else []) + far + n0 + S.leg('f', p - .5, x, y - 5 * z, z, False) + S.leg('n', p, x, y, z, True) + [f'      stamp {face[0]} {hd} {t:.2f} {s.Z * z:.4f} only={s.under} as=h'] + q(s.body, S.coat(p, s.half), lean) + q(s.collar, S.coat(p, s.half), lean) * (not k) + [f'      stamp {face[0]} {hd} {t:.2f} {s.Z * z:.4f} only={s.over} as=h {face[1]}'] + near
def sheet(F, out, size=.62):
    """Heads large from seven angles, and the figure from both sides, standing, walking and with its arms in poses."""
    import skia; from engine import keys, turn
    B = '      fill bg 8a9a98 : -50,-50! 1970,-50! 1970,1130! -50,1130!'; pg = {}
    L = ['size 1920 1080', 'look anime', 'color ink 17141c', 'color inkb 5a2f2a'] + F.props(); H = ['shot heads', '  layer bg', '    key A', B]
    for k, a in enumerate((0, 15, 30, 45, 60, 75, 90)): H += [f'  layer a{k}', '    key A', f'      stamp {F.name}@{a} {250 + 470 * (k % 4)},{270 + 530 * (k // 4)} 0 .95']
    H += ['  layer m', '    key A', f'      stamp {F.name}@30 {250 + 470 * 3},800 0 .95 mood=smile:.5,open:.6']; G = ['shot figure', '  layer bg', '    key A', B]
    for k, (a, l, r) in enumerate(((0, 'rest', 'rest'), (25, 'wave', 'hip'), (0, 'cheer', 'chin'), (25, 'point', 'chest'))): G += [f'  layer f{k}', '    key A'] + dup(F.front(190 + 300 * k, 530, size, dict(l=l, r=r), (f'{F.name}@{a}', '')))
    for k in range(6): G += [f'  layer w{k}', '    key A'] + dup(F.walk(k / 6, 190 + 300 * k, 1060, size, (f'{F.name}@90', '')))
    F.S.settle = 1.; G += ['  layer st', '    key A'] + dup(F.walk(F.S.stand / 2, 1420, 530, size, (f'{F.name}@90', ''), dict(r=stroll(F.S, F.S.stand / 2, True, swing=0), l=stroll(F.S, F.S.stand / 2, False, swing=0)))); F.S.settle = 0.
    fn = out + '.keys'; open(fn, 'w').write('\n'.join(L + H + G) + '\n'); cuts = [{'shot': 'heads', 'from': 0}, {'shot': 'figure', 'from': 1}]; sh = dict(kind='keys', art=fn, fps=24, frames=2, size=[1920, 1080], cuts=cuts)
    for f, n in enumerate(('heads', 'figure')): s = skia.Surface(1920, 1080); keys.draw(s.getCanvas(), f, {}, sh); s.makeImageSnapshot().save(f'{out}_{n}.png', skia.kPNG)
    B = keys.load(fn); return [q for q in keys.check(sh)] + turn.check(F.name, B['solids'][F.name]) + F.S.check()
