"""Drawn characters: a person is line art in a text file, never an assembly of generic solids.

An art file holds the drawing itself, traced or designed curve by curve, in back-to-front order. The engine inks it, clips
its shadows, and moves it with bones. At rest it reproduces the drawing exactly; posing only bends it from there.

  size W H                          the drawing's own coordinate space
  ink COLOR WIDTH                   default line
  color NAME HEX
  bone NAME PARENT|- x,y x,y        rest joint and tip
  ball NAME BONE x,y R              a skull: parts bound to it slide round it when the head turns
  part NAME FILL|- [bones] [k=v]    k: ink=width  if=slot:value (& for more)  color=line colour  core=what a lump in a tube shows
    shape [bones] [k=v] : d         one or more outlines, welded into a single contour
    shade COLOR [bones] [a=] [blur=] : d    a tone clipped to the part; hard-edged unless blurred
    rim   COLOR DX,DY [a=] [in=x0,x1]       light along one edge: the part minus itself moved by DX,DY
    trim  COLOR WIDTH [bones] : d   pattern line, clipped to the part
    line  WIDTH [bones] [k=v] : d   ink on top; taper=0 keeps a blunt end
  noodle NAME FROM TO x0,y0 x1,y1   a rubber tube between two bones: it leaves one and enters the other along their own directions,
                                    arcs when they come close, thins when pulled, and a lump can travel down it (NAME.lump, NAME.swell)
  nib VARY WOBBLE [BOIL]            a dip pen: lines swell low and right, thin out unevenly, and shiver slightly from drawing to drawing
  wash AMOUNT                       watercolour: pigment and brush streaks inside every shape, moving with it
  rubber BONE BONE ...              limbs that may stretch (BONE.sx): the length changes, what hangs on the end does not
  girdle ARM x,y LIFT R             the shoulder hangs from the breastbone at x,y: it rises and swings in as the arm lifts (LIFT of the
                                    arm's own angle), and cloth within about R of it is pulled along
  elbow BONE POINT SOFT             how the joint into BONE bends: how far the bone shows on the outside, and how much of the limb gives
  roll BONE SLOT 0:NAME 90:NAME ..  a forearm twists: BONE.roll in degrees picks the drawing of the hand (used while the slot says auto)
  follow BONE STIFF DAMP GAIN       a wrist or fingers: left behind when the limb swings, and swings past when it stops
  limb UPPER LOWER END              a chain the engine can plant on a target; END keeps its own angle
  spring BONE STIFF DAMP GAIN       trails the motion of what carries it
  sway BONE STIFF DAMP MAX STRETCH [AIR]    hair, a shirt tail, strings: a weight on the end of BONE that is left behind when the body moves,
                                    bounces and turns, and swings on when it stops. At most MAX degrees; STRETCH is how much longer or shorter it
                                    gets; AIR is how much of plain travel it feels. Give the hanging shapes the chain "spine+hem"
  faces left|right                  the way the drawing looks; the engine mirrors it for the other way
  knees toward                      front and back views: a bent leg gets shorter instead of folding sideways
  ground X Y                        the point of the drawing that stands on the floor
  rest / pose NAME  ch=v @slot=v    channels are bone names in degrees, or turn pitch lid gx gy drop sway ...
  like FILE                         another view of the same person: share its colours, line and size, and take parts from it
  take PART [dx,dy] [flip=X] [swap=1] [as=NAME] [shades=0] [from=like]    redraw a part from this file or the LIKE file, moved, mirrored about
                                    X, or handed to the other arm or leg; shades=0 drops its light so new shade lines can follow
  eye NAME BONES x,y rx,ry px,py r|rx,ry skin=FILL [white=] [shade=] [lash=] [glint=1] [open=1: no ring]    a shape under it replaces the oval
A person seen from other sides has one file per view: NAME.draw, NAME.front.draw, NAME.side.draw, NAME.back.draw. All use the
same bone names (N is always the same arm), and each says how a pose looks from there.
An outline can be drawn several times, once for each angle of an arm (0 hangs, 90 level, 180 straight up), and the engine draws the
rest between them:   shape key=armN at=10;60;110 : d10 | d60 | d110      every drawing has the same number of points
More k=v:  fillet=R rounds the inside corners where welded outlines meet;  clip=1 keeps a line inside its part;  under=PART,PART  tucks this part behind ones already
drawn;  show=BONE:lo,hi[,off] (or turn:, pitch:) a line that appears
as the joint moves through those degrees.
d is "x,y x,y x,y! ..."; ! marks a corner. bones is "a" or a chain "a+b", which bends smoothly at the joints."""
import math, functools, os, skia
import numpy as np
from .cel import parse, curve
from .draw import paint, poly, ink as pressure
PT = lambda s: tuple(float(v) for v in s.split(','))

class Keys:
    """The same outline drawn at several angles of one bone."""
    def __init__(s, bone, at, d): s.bone, s.at, s.ds, s.fit = bone, at, d, None
    def split(s): return s.ds
def swung(art, b, r):
    """How far an arm is lifted: 0 hangs, 90 level, 180 straight up."""
    d = art.bones[b][2] - art.bones[b][1]; a = math.atan2(d[1], d[0]) + r; return math.degrees(math.acos(max(-1, min(1, math.sin(a)))))
def lifted(art, b, r, extra=0):
    """Where the shoulder goes when the arm lifts: two parts arm to one part shoulder, after the first few degrees."""
    c, k, R = art.girdles[b]; v = art.bones[b][1] - c; e = max(0, swung(art, b, r) - 20); q = math.radians(k * e * e / (e + 25) + extra) * (1 if v[0] < 0 else -1); return np.array([v[0] * math.cos(q) - v[1] * math.sin(q), v[0] * math.sin(q) + v[1] * math.cos(q)]) - v
class Art:
    def __init__(s, fn):
        s.colors, s.bones, s.balls, s.parts, s.size, s.ink = {}, {}, {}, [], (0, 0), ('#120b0c', 1.3); s.sways = {}; s.limbs, s.springs, s.poses, s.ground, s.faces = [], {}, {'rest': {}}, (0, 0), 'right'; s.knees = 'across'; s.src, s.dir = None, os.path.dirname(fn); s.rubber = set(); s.noodles, s.nib, s.wash = {}, None, 0; s.girdles, s.elbows, s.rolls, s.follow = {}, {}, {}, {}
        for n, raw in enumerate(open(fn), 1):
            L = raw.split('#', 1)[0].strip() if raw.lstrip().startswith('#') else raw.strip()
            if not L: continue
            try: s.read(L)
            except Exception as e: raise ValueError(f'{fn}:{n}: {e!r} in "{L[:80]}"') from e
        s.check(fn)
    def lib(s): return s.parts + (s.src.lib() if s.src else [])
    def take(s, a, kv):
        dx, dy = PT(a[1]) if len(a) > 1 else (0, 0); fx = float(kv['flip']) if 'flip' in kv else None; got = []
        got = [P for P in (s.src.lib() if kv.get('from') == 'like' else s.lib()) if P['name'] == a[0]]
        if not got: raise ValueError(f'nothing called {a[0]} to take')
        X = lambda x: (x if fx is None else 2 * fx - x) + dx
        def D(d):
            out = []
            for t in d.split():
                e = '!' if t.endswith('!') else ''; x, y = PT(t.rstrip('!')); out.append(f'{X(x):g},{y + dy:g}{e}')
            return ' '.join(out)
        B = lambda b: b and '+'.join((q[:-1] + {'N': 'F', 'F': 'N'}[q[-1]] if q[-1] in 'NF' else q) if 'swap' in kv else q for q in b.split('+'))
        def K(k):
            k = dict(k)
            if 'if' in k and 'swap' in kv: q, v = k['if'].split(':'); k['if'] = B(q) + ':' + v
            return k
        for P in got[:1]:
            Q = dict(P, name=kv.get('as', B(P['name'])), bones=B(P['bones']), kv=K(P['kv']), taken=True); Q['items'] = [dict(q, bones=B(q['bones']), kv=K(q['kv']), d=D(q['d'])) for q in P['items'] if not (kv.get('shades') == '0' and q['kind'] in ('shade', 'rim'))]
            if P['kind'] == 'eye': Q['c'] = (X(P['c'][0]), P['c'][1] + dy); Q['p'] = (X(P['p'][0]), P['p'][1] + dy)
            s.parts.append(Q)
    def read(s, L):
        head, _, d = L.partition(' : '); w = head.split(); k = w[0]; kv = dict(t.split('=', 1) for t in w[1:] if '=' in t); a = [t for t in w[1:] if '=' not in t]
        if k == 'size': s.size = (float(a[0]), float(a[1]))
        elif k == 'like': s.src = load(os.path.join(s.dir, a[0])); s.colors = dict(s.src.colors); s.size, s.ink = s.src.size, s.src.ink
        elif k == 'take': s.take(a, kv)
        elif k == 'ink': s.ink = ('#' + a[0], float(a[1]))
        elif k == 'color': s.colors[a[0]] = '#' + a[1]
        elif k == 'bone': s.bones[a[0]] = (None if a[1] == '-' else a[1], np.array(PT(a[2])), np.array(PT(a[3])))
        elif k == 'ball': s.balls[a[0]] = (a[1], np.array(PT(a[2])), float(a[3]))
        elif k == 'noodle': s.noodles[a[0]] = (a[1], a[2], np.array(PT(a[3])), np.array(PT(a[4])))
        elif k == 'girdle': s.girdles[a[0]] = (np.array(PT(a[1])), float(a[2]), float(a[3]))
        elif k == 'elbow': s.elbows[a[0]] = (float(a[1]), float(a[2]))
        elif k == 'roll': s.rolls[a[1]] = (a[0], [(float(q.split(':')[0]), q.split(':')[1]) for q in a[2:]])
        elif k == 'follow': s.follow[a[0]] = tuple(map(float, a[1:4]))
        elif k == 'rubber': s.rubber.update(a)
        elif k == 'nib': s.nib = tuple(map(float, a)) + (0.,) * (3 - len(a))
        elif k == 'wash': s.wash = float(a[0])
        elif k == 'limb': s.limbs.append(tuple(a[:3]))
        elif k == 'sway': s.sways[a[0]] = tuple(map(float, a[1:6])) + (.25,) * (6 - len(a))
        elif k == 'spring': s.springs[a[0]] = tuple(map(float, a[1:4]))
        elif k == 'faces': s.faces = a[0]
        elif k == 'knees': s.knees = a[0]
        elif k == 'ground': s.ground = (float(a[0]), float(a[1]))
        elif k in ('pose', 'rest'): s.poses[a[0] if k == 'pose' else 'rest'] = {c: v if c[0] == '@' else float(v) for c, v in kv.items()}
        elif k == 'part': s.parts.append(dict(kind='part', name=a[0], fill=a[1], bones=a[2] if len(a) > 2 else None, kv=kv, items=[]))
        elif k == 'eye': s.parts.append(dict(kind='eye', name=a[0], bones=a[1], c=PT(a[2]), r=PT(a[3]), p=PT(a[4]), pr=(PT(a[5]) * 2)[:2], kv=kv, items=[]))
        elif k in ('shape', 'shade', 'trim', 'line', 'rim'):
            n = {'shape': 0, 'shade': 1, 'trim': 2, 'line': 1, 'rim': 2}[k]; P = s.parts[-1]
            if 'key' in kv:
                d = Keys(kv['key'], [float(v) for v in kv['at'].split(';')], [q.strip() for q in d.split('|')])
                if len({len(q.split()) for q in d.ds}) > 1 or len(d.ds) != len(d.at): raise ValueError('keyed drawings must match point for point')
                if kv['key'] not in s.bones: raise ValueError(f'unknown bone {kv["key"]}')
            else: d and parse(d)
            at = next((i for i, q in enumerate(P['items']) if q['kind'] in ('trim', 'line')), None) if P.get('taken') and k in ('shade', 'rim') else None      # new light goes under the lines that were taken
            P['items'].insert(len(P['items']) if at is None else at, dict(kind=k, arg=a[:n], bones=a[n] if len(a) > n else P['bones'], kv=kv, d=d))
        else: raise ValueError(f'unknown word {k}')
    def check(s, fn):
        for b in list(s.springs) + [q for L in s.limbs for q in L]:
            if b not in s.bones: raise ValueError(f'{fn}: spring or limb names unknown bone {b}')
        for P in s.parts:
            for q in [P] + P['items']:
                for b in (q['bones'] or '').split('+'):
                    if b and b not in s.bones and b not in s.balls and b not in s.noodles: raise ValueError(f'{fn}: {P["name"]} uses unknown bone {b}')
            for c in [P.get('fill', '-'), P['kv'].get('skin', '-')] + [q['arg'][0] for q in P['items'] if q['kind'] in ('shade', 'trim', 'rim')]:
                if c != '-' and c not in s.colors: raise ValueError(f'{fn}: {P["name"]} uses unknown colour {c}')

@functools.lru_cache(None)
def load(fn): return Art(fn)
def view(fn, name):
    """The same person from another side, or None if nobody has drawn it yet."""
    q = fn if not name else fn[:-5] + '.' + name + '.draw'; return load(q) if os.path.exists(q) else None

class Pose:
    """rot: bone -> radians. move: bone -> (dx, dy). size: bone -> (along, across). turn, pitch: heads. swap: slot -> drawing."""
    def __init__(s, art, rot={}, move={}, size={}, turn=0, pitch=0, swap={}, lid=0, gaze=(0, 0), eyes={}, nudge={}, tube={}, seed=0, lift={}, roll={}, loose=(), fore=None):
        s.art, s.turn, s.pitch, s.swap, s.lid, s.gaze, s.eyes, s.M = art, turn, pitch, swap, lid, gaze, eyes, {}; s.nudge, s.tube, s.seed, s.stiff = nudge, tube, seed, {}; s.rot = rot; s.fore = fore; s.pull = []; s.rub = art.rubber | set(loose)
        for b in art.girdles:                                                           # the shoulder comes up with the arm
            q = lift[b] if b in lift else lifted(art, b, rot.get(b, 0)); m = move.get(b, (0, 0)); move = {**move, b: (m[0] + q[0], m[1] + q[1])}; s.pull.append((art.bones[b][0], art.bones[b][1], q, art.girdles[b][2]))
        for slot, (b, L) in art.rolls.items():                                          # the forearm's twist chooses the hand
            if swap.get(slot) == 'auto': r = roll.get(b, 0); s.swap = {**s.swap, slot: min(L, key=lambda q: abs(q[0] - r))[1]}
        for n in art.bones: s._mat(n, rot, move, size)
    def _mat(s, n, rot, move, size):
        if n in s.M: return s.M[n]
        par, a, b = s.art.bones[n]; P = np.eye(3) if par is None else s._mat(par, rot, move, size)
        th = math.atan2(*(b - a)[::-1]); r = rot.get(n, 0); sx, sy = size.get(n, (1, 1)); m = move.get(n, (0, 0))
        R = lambda t: np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]); T = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1.]])
        D = T(a[0] + m[0], a[1] + m[1]) @ R(r + th); U = R(-th) @ T(-a[0], -a[1])
        if par in s.rub: P = s.stiff[par]
        s.M[n] = P @ D @ np.diag([sx, sy, 1]) @ U
        if n in s.rub: Q = P @ D @ U; e = np.array([*b, 1.]); s.stiff[n] = T(*((s.M[n] - Q) @ e)[:2]) @ Q
        return s.M[n]
    def at(s, n, p): return (s.M[n] @ np.array([p[0], p[1], 1.]))[:2]
    def slide(s, name, P):
        """Round the skull: what faces us moves furthest, and the edge hardly at all."""
        b, C, R = s.art.balls[name]; u = np.clip((P - C) / R, -.96, .96); far = np.maximum(1, np.abs(P - C) / R); Q = P.copy()
        Q[:, 0] += (np.sin(np.arcsin(u[:, 0]) + s.turn) - u[:, 0]) * R * far[:, 0]; Q[:, 1] += (np.sin(np.arcsin(u[:, 1]) + s.pitch) - u[:, 1]) * R; return Q
    def warp(s, bones, P):
        if not bones: return P
        ch = bones.split('+')
        if ch[0] in s.art.noodles: return s.bendy(ch[0], P)
        if ch[0] in s.art.balls:
            P, ch = s.slide(ch[0], P), [s.art.balls[ch[0]][0]]
        for b, C, q, R in s.pull:
            if ch[0] == b and len(ch) == 1: P = P + np.exp(-(((P - C) / R) ** 2).sum(1))[:, None] * q
        H = np.hstack([P, np.ones((len(P), 1))]); out = (H @ s.M[ch[0]].T)[:, :2]
        for a, b in zip(ch, ch[1:]):                                                    # the joint: a soft hand-over across the bisector of the two bones
            A, B = s.art.bones[a], s.art.bones[b]; J = B[1]; d1 = J - A[1]; d2 = B[2] - J; n1, n2 = np.hypot(*d1), np.hypot(*d2); d = d1 / n1 + d2 / n2
            if np.hypot(*d) < .35: d = d2                                              # what hangs back down from where its bone began: hair, a shirt tail
            d = d / np.hypot(*d); pt, soft = s.art.elbows.get(b, (0, .30)); w = soft * min(n1, n2); t = np.clip(((P - J) @ d) / (2 * w) + .5, 0, 1); t = (t * t * (3 - 2 * t))[:, None]
            Ma, Mb = s.M[a], s.M[b]; ph = math.atan2(Mb[1, 0], Mb[0, 0]) - math.atan2(Ma[1, 0], Ma[0, 0]); ph = (ph + math.pi) % (2 * math.pi) - math.pi; Q = (H @ Mb.T)[:, :2]
            if abs(ph) < 1e-6: out = out * (1 - t) + Q * t; continue
            j = s.at(b, J); u = out - s.at(a, J); v = Q - j; ca, sa = np.cos(t * ph), np.sin(t * ph); cb, sb = np.cos((t - 1) * ph), np.sin((t - 1) * ph)      # each point swings its own share of the angle, so the limb keeps its thickness
            out = j * t + s.at(a, J) * (1 - t) + (1 - t) * np.hstack([u[:, :1] * ca - u[:, 1:] * sa, u[:, :1] * sa + u[:, 1:] * ca]) + t * np.hstack([v[:, :1] * cb - v[:, 1:] * sb, v[:, :1] * sb + v[:, 1:] * cb])
            if pt:                                                                      # the bone shows on the outside of the bend
                x = Ma[:2, :2] @ d1; y = Mb[:2, :2] @ d2; o = x / np.hypot(*x) - y / np.hypot(*y); n = np.hypot(*o)
                if n > .05: o /= n; g = (out - j) @ o; out = out + o * (pt * min(1, n) * np.exp(-(((P - J) @ d) / (.55 * w)) ** 2) * (g > 0) * np.clip(g / (.5 * max(g.max(), 1)), 0, 1))[:, None]
        return out
    def bendy(s, n, P):
        fr, to, a, b = s.art.noodles[n]; q = s.tube.get(n, {}); L = float(np.hypot(*(b - a))); d = (b - a) / L; nr = np.array([-d[1], d[0]]); sl = next((s.slide(k_, b[None])[0] - b for k_, v_ in s.art.balls.items() if v_[0] == to), 0) if s.turn or s.pitch else 0; A, B = s.at(fr, a), s.at(to, b + np.array([.5, .5]) * sl); T0, T1 = s.M[fr][:2, :2] @ d, s.M[to][:2, :2] @ d; T0, T1 = T0 / np.hypot(*T0), T1 / np.hypot(*T1); D = float(np.hypot(*(B - A))); T0 = T0 + q.get('lean', .45) * (B - A) / max(D, 1e-6); T0 = T0 / np.hypot(*T0)      # it leans from its root as well as bending at the top
        m = max(L, D) * (1 + q.get('arc', 0)) * (1 + .9 * max(0, 1 - float(T0 @ T1)) / 2 * min(1, abs(1 - D / L) + abs(1 - float(T0 @ T1)))); t = np.linspace(0, 1, 60)[:, None]; C = (2 * t ** 3 - 3 * t ** 2 + 1) * A + (t ** 3 - 2 * t ** 2 + t) * m * T0 + (3 * t ** 2 - 2 * t ** 3) * B + (t ** 3 - t ** 2) * m * T1
        G = np.gradient(C, axis=0); G /= np.hypot(*G.T)[:, None] + 1e-9; S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C, axis=0).T))]); tot = S[-1]; S = S / tot
        u, v = (P - a) @ d / L, (P - a) @ nr; k = np.clip(u, 0, 1); X = np.stack([np.interp(k, S, C[:, i]) for i in (0, 1)], 1); g = np.stack([np.interp(k, S, G[:, i]) for i in (0, 1)], 1); g /= np.hypot(*g.T)[:, None] + 1e-9; N = np.stack([-g[:, 1], g[:, 0]], 1)
        wa, wb = (max(.45, float(np.hypot(*(s.M[b_][:2, :2] @ nr)))) for b_ in (fr, to)); wide = wa + (wb - wa) * k
        thin = 1 - (1 - max(.80, min(1.08, (L / tot) ** .22))) * np.sin(math.pi * k) ** 2; lump = q.get('swell', 0) * np.exp(-((k - q.get('lump', 0)) * tot / q.get('size', 17)) ** 2) * np.clip(np.minimum(k / .10, (1 - k) / .22), 0, 1); return X + g * ((u - k) * L)[:, None] + N * (v * thin * wide + np.clip(v / 1.5, -1, 1) * lump)[:, None]
    def between(s, K):
        """The drawing for this angle of the arm: near the body it belongs to the body, further out to the arm."""
        art, b = s.art, K.bone; par, a, e = art.bones[b]; ax = e - a; L = np.hypot(*ax); r0 = math.radians(swung(art, b, 0))
        if K.fit is None:
            K.fit = []
            for g, d in zip(K.at, K.ds):
                sg = 1 if swung(art, b, .01) > swung(art, b, 0) else -1; M = Pose(art, rot={b: sg * (math.radians(g) - r0)}).M; p, C = parse(d); rel = np.linalg.inv(M[b]) @ (M[par] if par else np.eye(3)); q = (np.hstack([p, np.ones((len(p), 1))]) @ rel.T)[:, :2]; K.fit.append((np.array(p, float), q, C))
        g = swung(art, b, s.rot.get(b, 0)); i = int(np.clip(np.searchsorted(K.at, g) - 1, 0, len(K.at) - 2)); u = float(np.clip((g - K.at[i]) / (K.at[i + 1] - K.at[i]), 0, 1)); (p0, q0, C), (p1, q1, _) = K.fit[i], K.fit[i + 1]; p, q = p0 + (p1 - p0) * u, q0 + (q1 - q0) * u
        w = np.clip(((q - a) @ ax / (L * L) - .05) / .40, 0, 1); w = (w * w * (3 - 2 * w))[:, None]; H = lambda z: np.hstack([z, np.ones((len(z), 1))]); return (H(p) @ (s.M[par] if par else np.eye(3)).T)[:, :2] * (1 - w) + (H(q) @ s.M[b].T)[:, :2] * w, C
    def pts(s, d, bones, closed=True):
        if isinstance(d, Keys): P, C = s.between(d); return curve(P.copy(), C, closed, 12)
        P, C = parse(d)
        if bones in s.art.noodles:
            Q = curve(P.copy(), C, closed, 30); Q = np.vstack([Q, Q[:1]]) if closed else Q; n = np.maximum(1, np.ceil(np.hypot(*np.diff(Q, axis=0).T) / 2.5)).astype(int)     # long straight sides need points for a lump to push
            Q = np.vstack([a + (b - a) * np.linspace(0, 1, k, endpoint=False)[:, None] for a, b, k in zip(Q, Q[1:], n)] + ([] if closed else [Q[-1:]])); return s.warp(bones, Q)
        P, C = parse(d); P = dense(P, C, closed) if bones and '+' in bones else (curve(P.copy(), C, closed, 9)); return s.warp(bones, P)
    def vis(s, kv):
        if 'show' not in kv: return 1
        n, v = kv['show'].split(':'); lo, hi, off = (PT(v) + (1e9,))[:3]; x = dict(turn=s.turn, pitch=s.pitch).get(n, s.rot.get(n, 0)); x = abs(math.degrees(x)); return max(0, min(1, (x - lo) / (hi - lo), 1 + (off - x) / 20))
    def on(s, kv):
        if 'if' not in kv: return True
        if '&' in kv['if']: return all(s.on({'if': q}) for q in kv['if'].split('&'))
        slot, v = kv['if'].split(':'); cur = s.swap.get(slot)
        if cur == 'none': return False
        if cur is not None and cur not in s.has(slot): cur = None                       # not drawn from this side: use the plain one
        return cur in v.split('|') if cur is not None else v.split('|')[0] == s.first(slot)
    def has(s, slot): return {v for P in s.art.parts for q in [P] + P['items'] for i in q['kv'].get('if', '').split('&') if i.startswith(slot + ':') for v in i.split(':')[1].split('|')}
    def first(s, slot):
        for P in s.art.parts:
            for q in [P] + P['items']:
                for i in q['kv'].get('if', '').split('&'):
                    if i.startswith(slot + ':'): return i.split(':')[1].split('|')[0]
def weld(L, fillet=0):
    """One contour from several outlines. A sharply bent limb crosses itself; every such crossing is solid, never a hole."""
    import shapely; G = []
    for P in L:
        g = shapely.make_valid(shapely.Polygon(P)); G += [shapely.Polygon(q.exterior) for q in shapely.get_parts(shapely.get_parts(g)) if q.geom_type == 'Polygon']
    u = shapely.union_all(G); p = skia.Path()
    if fillet: u = u.buffer(fillet, quad_segs=10).buffer(-fillet, quad_segs=10).simplify(.12)
    for q in shapely.get_parts(u):
        if q.area > .5: p.addPath(poly(np.array(q.exterior.coords)[:-1]))
    return p
def crossed(pose, on):
    """A limb folded so far that its own outline crosses itself: ink the silhouette, not the tangle inside the elbow."""
    import shapely; q = next(q for q in on if q['kind'] == 'shape'); L = (q['bones'] or '').split('+')
    if len(L) < 2 or not any(abs(pose.rot.get(b, 0)) > 1.2 for b in L[1:]): return False
    return not shapely.is_valid(shapely.Polygon(pose.pts(q['d'], q['bones'])))
def dense(P, C, closed): return curve(P.copy(), C, closed, 14)

@functools.lru_cache(None)
def pigment():
    """Two tiles of paint: where it pooled dark and where it dried light."""
    r = np.random.RandomState(3); n = 512; f = np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]
    def nz(sx, sy): a = np.fft.ifft2(np.fft.fft2(r.randn(n, n)) * np.exp(-2 * (math.pi ** 2) * ((f[1] * sx) ** 2 + (f[0] * sy) ** 2))).real; return a / a.std()
    a = .75 * nz(34, 26) + .42 * nz(7, .8) + .30 * nz(1.6, 1.2); out = []
    for q, k in ((np.clip(a, 0, 3), (52, 34, 36)), (np.clip(-a, 0, 3), (255, 248, 232))): A = np.clip(q * 34, 0, 255); out.append(skia.Image.fromarray(np.dstack([np.full((n, n), v, 'f4') * A / 255 for v in k] + [A]).astype('u1').copy(), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    return out
def core(c, pose, P):
    """What travels down a tube, seen through its wall."""
    n = P['bones']; q = pose.tube.get(n, {}); w = q.get('swell', 0); k = q.get('lump', 0)
    if w < 2 or not .06 < k < .97: return
    fr, to, a, b = pose.art.noodles[n]; A, B = pose.bendy(n, np.array([a + (b - a) * (k - .02), a + (b - a) * (k + .02)])); d = B - A; r = q.get('size', 17); c.save(); c.translate(*map(float, (A + B) / 2)); c.rotate(math.degrees(math.atan2(d[1], d[0]))); c.drawOval(skia.Rect.MakeLTRB(-r * .72, -w * .62 - 1.5, r * .72, w * .62 + 1.5), paint(pose.art.colors[P['kv']['core']])); c.restore()
def daub(c, pose, bones, amt):
    """Pigment over whatever is clipped, laid in the part's own space so it moves with the drawing."""
    b = (bones or '').split('+')[-1]; b = pose.art.balls[b][0] if b in pose.art.balls else pose.art.noodles[b][0] if b in pose.art.noodles else b; M = pose.M.get(b, np.eye(3)); m = skia.Matrix.MakeAll(*[float(v) for v in M.reshape(-1)]); m = m.preRotate(-24).preScale(.55, .55)
    for im, k in zip(pigment(), (.62, .50)): c.drawPaint(skia.Paint(Alphaf=min(1, amt * k), Shader=im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear), m)))
def wavy(s, seed, step):
    k = np.arange(1, 8); r = np.random.RandomState(int(seed) % 99991); return (np.sin(s[:, None] / step / k * 6.283 + r.uniform(0, 6.283, 7)) * (k ** .5)).sum(1) / 5.2
def nibbed(c, L, w, color, art, seed, closed=True, taper=0):
    """One pen stroke along a polyline."""
    vary, wob, boil = art.nib; L = np.asarray(L, float); q = np.hypot(*np.diff(L, axis=0).T); L = L[np.concatenate([[True], q > 1e-3])]
    if len(L) < 3: return
    if closed: L = np.vstack([L, L[:1]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(L, axis=0).T))]); n = max(4, int(s[-1] / 1.6)); u = np.linspace(0, s[-1], n); L = np.stack([np.interp(u, s, L[:, i]) for i in (0, 1)], 1); G = np.gradient(L, axis=0); G /= np.hypot(*G.T)[:, None] + 1e-9; N = np.stack([G[:, 1], -G[:, 0]], 1); area = np.sum(L[:-1, 0] * L[1:, 1] - L[1:, 0] * L[:-1, 1])
    h = np.sum(N * (1 if area > 0 else -1) * np.array([.62, .78]), 1) if closed else 0; W = w * (1 + vary * (.55 * h + .55 * wavy(u, L[0, 0] * 7 + len(L) * 0 + 5, 17))); W = np.maximum(W, w * .28)
    if taper: e = np.minimum(u, s[-1] - u) / max(1e-6, s[-1] * taper); W = W * (.16 + .84 * np.sin(np.clip(e, 0, 1) * math.pi / 2))
    if closed: e = np.minimum(u, s[-1] - u); f = np.clip(1 - e / 26, 0, 1); W = W + (W[0] + W[-1] - 2 * W) / 2 * f * (f > 0); fade = 1 - f
    else: fade = 1
    L = L + N * ((wob * wavy(u, 11 + L[0, 1], 13) + boil * wavy(u, seed * 131 + 7, 11)) * fade)[:, None]; W = W[:, None] / 2; k = skia.Path(); A, B = L + N * W, L - N * W
    for i in range(0, n - 1, 40): j = min(n - 1, i + 40); k.addPath(poly(np.vstack([A[i:j + 1], B[i:j + 1][::-1]])))
    k.setFillType(skia.PathFillType.kWinding); q = paint(color); c.drawPath(k, q)
    if closed or not taper: [c.drawCircle(float(x), float(y), float(r), q) for (x, y), r in ((L[0], W[0, 0]), (L[-1], W[-1, 0]))]
def outlines(p):
    out, cur = [], []
    for verb, pt in p:
        if verb == skia.Path.kMove_Verb: cur and out.append(np.array(cur)); cur = [(pt[0].x(), pt[0].y())]
        elif verb == skia.Path.kLine_Verb: cur.append((pt[1].x(), pt[1].y()))
    cur and out.append(np.array(cur)); return out
def contour(c, p, w, color, art=None, seed=0):
    if art is not None and art.nib: return [nibbed(c, L, w, color, art, seed) for L in outlines(p)]
    q = paint(color); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w); q.setStrokeJoin(skia.Paint.kMiter_Join); q.setStrokeMiter(4); q.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, q)
    c.save(); c.translate(w * .22, w * .22); c.drawPath(p, q); c.restore()                # the pen leans: heavier low and right
@functools.lru_cache(None)
def layered(art, fore):
    """The parts back to front when one leg has stepped in front of the other. fore: the foot nearest to us."""
    side = {b: l[2] for l in art.limbs if l[2].startswith('foot') for b in l[1:]}; low = {}
    for b, (up, *_) in art.bones.items():
        if up in side: side.setdefault(b, side[up])
    for i, P in enumerate(art.parts):
        q = P['bones'] or next((q['bones'] for q in P['items'] if q['bones']), ''); s_ = next((side[b] for b in reversed(q.split('+')) if b in side), None)
        if s_: low[i] = s_
    out = list(art.parts)
    for i, j in zip(sorted(low), sorted(low, key=lambda i: (low[i] == fore, i))): out[i] = art.parts[j]
    return out
def draw(c, art, pose=None, only=None, skip=()):
    pose = pose or Pose(art); col = art.colors
    done = {}
    for P in layered(art, pose.fore) if pose.fore else art.parts:
        if not pose.on(P['kv']) or (only and P['name'] not in only) or P['name'] in skip: continue
        nd = pose.nudge.get(P['name']); nd and shove(c, pose, P, nd)
        if P['kind'] == 'eye': eye(c, art, pose, P); nd and c.restore(); continue
        tuck = [done[q] for q in P['kv'].get('under', '').split(',') if q in done]; tuck and c.save(); [c.clipPath(q, skia.ClipOp.kDifference, True) for q in tuck]
        w = float(P['kv'].get('ink', art.ink[1])); line = col.get(P['kv'].get('color'), art.ink[0]); on = [q for q in P['items'] if pose.on(q['kv'])]
        S = [poly(pose.pts(q['d'], q['bones'])) for q in on if q['kind'] == 'shape']; p = None
        if S:
            p = weld([pose.pts(q['d'], q['bones']) for q in on if q['kind'] == 'shape'], float(P['kv'].get('fillet', 0))) if len(S) > 1 or 'fillet' in P['kv'] or crossed(pose, on) else S[0]
            done[P['name']] = p
            if P['fill'] != '-': c.drawPath(p, paint(col[P['fill']]))
            c.save(); c.clipPath(p, True)
            for q in on:
                if q['kind'] == 'shade': c.drawPath(poly(pose.pts(q['d'], q['bones'])), paint(col[q['arg'][0]], float(q['kv'].get('a', 1)), float(q['kv'].get('blur', 0))))
                elif q['kind'] == 'rim':
                    dx, dy = PT(q['arg'][1]); S2 = skia.Path(p); S2.offset(dx, dy); c.save(); c.clipPath(S2, skia.ClipOp.kDifference, True)
                    if 'in' in q['kv']: x0, x1 = PT(q['kv']['in']); c.clipPath(poly(pose.warp(q['bones'], np.array([[x0, -1e4], [x1, -1e4], [x1, 1e4], [x0, 1e4]]))), True)
                    c.drawPath(p, paint(col[q['arg'][0]], float(q['kv'].get('a', 1)))); c.restore()
                elif q['kind'] == 'trim':
                    k = paint(col[q['arg'][0]], float(q['kv'].get('a', 1))); k.setStyle(skia.Paint.kStroke_Style); k.setStrokeWidth(float(q['arg'][1])); c.drawPath(poly(pose.pts(q['d'], q['bones'], False), False), k)
            if art.wash: daub(c, pose, next(q['bones'] for q in on if q['kind'] == 'shape'), art.wash * float(P['kv'].get('wash', 1)))
            'core' in P['kv'] and core(c, pose, dict(P, bones=next(q['bones'] for q in on if q['kind'] == 'shape')))
            c.restore()
            if w: contour(c, p, w, line, art, pose.seed)
        for q in on:
            if q['kind'] != 'line' or (vis := pose.vis(q['kv'])) < .08: continue
            clip = 'clip' in q['kv'] and p is not None; clip and (c.save(), c.clipPath(p, True))
            if art.nib: nibbed(c, pose.pts(q['d'], q['bones'], False), float(q['arg'][0]) * vis, col.get(q['kv'].get('color'), line), art, pose.seed, False, float(q['kv'].get('taper', .3)))
            else: t = float(q['kv'].get('taper', .22)); pressure(c, pose.pts(q['d'], q['bones'], False), float(q['arg'][0]) * 1.12 * vis, col.get(q['kv'].get('color'), line), 1, (t, t), .45, dense=True)
            clip and c.restore()
        tuck and c.restore()
        if nd: c.restore()
def shove(c, pose, P, n):
    q = next((i for i in P['items'] if i['d']), None); m = pose.pts(q['d'], q['bones']).mean(0) if q else np.array(P['c']); c.save(); c.translate(float(m[0] + n.get('x', 0)), float(m[1] + n.get('y', 0))); c.rotate(n.get('r', 0)); c.translate(float(-m[0]), float(-m[1]))
def eye(c, art, pose, P):
    col = art.colors; (x, y), (rx, ry), (px, py) = P['c'], P['r'], P['p']; t = np.linspace(0, 2 * math.pi, 60, endpoint=False); E = pose.eyes.get(P['name'], {}); lid = E.get('lid', pose.lid); wide = max(0, -lid); lid = max(0, min(1, lid))
    ry = ry * (1 + .16 * wide); W = lambda Q: pose.warp(P['bones'], Q); el = lambda a, b, cx=x, cy=y: np.stack([cx + a * np.cos(t), cy + b * np.sin(t)], 1); own = next((q for q in P['items'] if q['kind'] == 'shape'), None); O = poly(pose.pts(own['d'], own['bones'])) if own else poly(W(el(rx, ry))); w = float(P['kv'].get('ink', art.ink[1]))
    bare = 'open' in P['kv']; c.drawPath(O, paint(col[P['kv']['white']] if 'white' in P['kv'] else '#ffffff')); c.save(); c.clipPath(O, True)
    if 'shade' in P['kv']: S = skia.Path(O); S.offset(0 if bare else rx * .30, ry * .55 if bare else 0); c.save(); c.clipPath(S, skia.ClipOp.kDifference, True); c.drawPath(O, paint(col[P['kv']['shade']])); c.restore()
    gx, gy = E.get('gaze', pose.gaze); g = math.hypot(gx, gy); k = min(1, 1 / g) if g else 1; prx, pry = (v * E.get('pupil', 1) for v in P['pr'])
    if 'gaze' in E:                                                                      # aimed at something: measured from the middle of the eye, so near things cross the pupils
        m = math.hypot(gx, gy); gx, gy = (gx / m, gy / m) if m > 1 else (gx, gy); px, py, gx, gy = x + gx * (rx - prx) * .80, max(y - ry + 2 * ry * max(0, lid) + pry * 1.3, y + gy * (ry - pry) * .80), 0, 0
    c.drawPath(poly(W(el(prx, pry, px + gx * k * (rx - prx) * .72, py + gy * k * max(0, ry - pry) * .72))), paint(art.ink[0]))
    if 'glint' in P['kv']: c.drawPath(poly(W(el(prx * .42, pry * .20, px + gx * k * (rx - prx) * .72, py - pry * .5 + gy * k * max(0, ry - pry) * .72))), paint('#ffffff'))
    if lid > .02:
        yy = y - ry + 2 * ry * lid; flat = 0 if 'flat' in P['kv'] else 1; u = np.linspace(-1.1, 1.1, 24); edge = np.stack([x + u * rx, yy + flat * ry * .30 * (1 - lid * .2) * (1 - u * u) * (1 if lid > .5 else .5)], 1); top = np.array([[x + rx * 1.2, y - ry * 1.4], [x - rx * 1.2, y - ry * 1.4]]); c.drawPath(poly(W(np.vstack([edge, top]))), paint(col[P['kv']['skin']])); art.wash and (c.save(), c.clipPath(poly(W(np.vstack([edge, top]))), True), daub(c, pose, P['bones'], art.wash), c.restore()); pressure(c, W(edge), w * 1.1, art.ink[0], 1, (0, 0), dense=True)
    c.restore()
    if not bare: contour(c, O, w, art.ink[0], art, pose.seed)                                            # a ringed eye keeps its ring shut; an open-drawn one leaves only the lid
    elif lid < .95: contour(c, O, w * .45, art.ink[0])
    else:                                                                                # shut: skin, and one lid line along the lower edge
        c.drawPath(O, paint(col[P['kv']['skin']])); contour(c, O, w * .3, col[P['kv']['skin']]); u = np.linspace(math.pi * .96, math.pi * .04, 30); pressure(c, W(np.stack([x + rx * np.cos(u), y + ry * (.25 + .55 * np.sin(u))], 1)), w * 1.3, art.ink[0], 1, (.25, .25), dense=True)
    if own and lid < .9 and 'lash' in P['kv']: pressure(c, pose.pts(P['kv']['lash'].replace(';', ' '), P['bones'], False), w * 1.5, art.ink[0], 1, (.2, .1), dense=True)
def image(art, pose=None, k=3, bg='#ffffff'):
    s = skia.Surface(int(art.size[0] * k), int(art.size[1] * k)); c = s.getCanvas(); c.clear(skia.ColorWHITE); c.scale(k, k); draw(c, art, pose); return s.makeImageSnapshot()
