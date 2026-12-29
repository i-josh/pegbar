"""Full animation: every pose is a whole drawing, and the engine is the inbetweener, the cameraman and the light.

Nothing here has joints. An animator draws keys; the engine fills the frames between two keys stroke by stroke. A .keys file is text:

  size 1280 536                        the paper every drawing is made on
  color skin a9705c
  look clean 2.6                       television cartoon: one even outline on everything, flat paint, no grain, holds that hold. Without it: brush ink on film
  look anime                           crisp tapered ink and painted colour: no grain, no lens glow, holds that hold
  field 430,0 .25                      what follows was drawn on a bigger sheet: its 0,0 lies at 430,0 and it is shrunk to a quarter. A third number
                                       does the same to the width of the ink. field alone ends it
  prop head like other                 a cast: drawings kept outside any shot. stamp head 640,300 0 .8 flip  puts one in a key, names and groups kept (as=x prefixes them)
  shot grief                           one camera set-up
    sky 0,0,55679c 900,500,1c1c30 ...  painted backdrop: x,y,colour spots that melt into each other;  clouds .1  for its texture
    rain 26 lean=.36 near=.3           streaks a frame, which way they fall, how often one passes right by the lens
    cam 0 640,268 1  60 640,268 1.04   frame, centre, zoom
    layer room of wide                 the same layer as in another shot
    layer man                          drawings with a timing of their own, back to front
      air 300,0 900,300 8090d0 .5 0    light hanging in the air: lifts paint and ink alike, from one point to the other;  dusk is the same for darkness
      key A                            a drawing. Every item has a name; the same name in another key is the same stroke
        fill face skin g=head : x,y x,y! x,y ...            closed paint, ! marks a corner
        line nose 4 g=head t=.3,.6 : x,y x,y                brush line: width, taper at each end
        fill wall 4b5083 to=88678c from=0,0 til=0,700 tex=.1,4,60 mode=multiply : ...   painted: one colour runs into the next (to=a,b,c for more),
                                                            tex= is dry-brush grain (strength, size across, size down), mode= multiply, screen, plus, overlay.
                                                            shade=1f5f72,0,-6 darkens the side away from the light (limbs too); folds=1f5f72,6 on a limb gathers its cloth
        rim  cheek g=head : x,y ...                         closed white light, with a glow (a colour name and glow=hex change both)
        hatch beard 5a2a20 .5 n=60 len=9 lean=70 spread=6 : x,y x,y   short pen strokes scattered along a guide line that is not drawn
        dot pupil ink 640,300 5,4                           an ellipse: centre, radii
        limb arm coat 300,200 330,270 290,330 40,34,26 on=torso   shoulder, elbow, wrist and the widths there. It grows out of the
                                                            torso: no line across the shoulder, one from the armpit. It swings in arcs.
                                                            taper=.3 lets those lines thin out into the cloth; cap=0 keeps the torso's own shading up to its edge.
                                                            run=COLOR lets the body's shade run out along the underside of the arm.
                                                            less=NAME leaves out what lies inside that item (a=0 on it: only there to cut)
                                                            (engine/arms.py writes whole arms and hands for any view)
        fill hand skin at=arm : ...                         drawn lying along x from the wrist at 0,0; goes wherever the wrist goes. turn=20 bends the wrist
        fill shade navy in=face soft=6 : ...                in= keeps it inside another item, soft= airbrush, under=NAME slips a new item in below one already there
      key B like A                     starts as a copy of A: redraw what changes, drop NAME, or move GROUP|* dx,dy turn grow
      put gun 700,260 61 1             a prop, drawn once in a block of its own (prop gun, then its items lying flat), set at x,y, turned, scaled, flip for its mirror image
      stamp head@22 640,300 0 .8       a head turned 22 degrees: a solid, made of its front and side views (engine/turn.py)
      stamp head@0 640,300 0 .8 mood=smile:.7,wide:.3    an expression, mixed from weights (engine/face.py)
      stamp ori@f12 ...   shoot ori 600,300 .8 0-84 only=hair      a head as a turn of the shot acts it; the turn itself is one line in the shot:
                                       turn ori 0:h@0 18:h@48 58:h@20   (engine/turn.py)
      sheet 0 A  20 B/6  31 C/4out     exposure sheet: B is reached on frame 20 after 6 frames of inbetweens; out, in or lin sets the spacing.
                                       No number: it pops.  12-40 A,B:2 cycles.  on=1 shoots this layer on ones (twos is normal), boil=.4 is how alive a held line is
    fx beam head=0:900,60:700 y=280    moving light: beam, splash, nerve. What each takes is at the top of engine/energy.py
      path 0:500,390 6:520,380         (in a layer) carries the drawings along: frame:x,y. Draw them round 0,0
      mirror 640                       (in a layer) all its drawings the other way round, about x=640: a figure drawn turning right turns left
      tint 8c98d2                      (in a layer) the light it stands in: all its paint and ink multiplied by a colour, so that a lit window behind it can stay bright
      edge ffd0d8 1.6 -1,-1            (in a layer) a line of light just inside the outline, strongest on the side it comes from
    bolt 12-15 9 : x,y x,y             lightning, redrawn every other frame
    negative 11-12                     the flash

Paint should run well past the edge of the paper, so that nothing shows when the drawing or the camera moves.
Items with the same g= turn together: between two keys a head swings round as one solid thing and only then changes shape, so a turn follows an arc and does not shrink.
"""
import shapely
from shapely import geometry as geo
import functools, json, math, re, skia
import numpy as np
from .cel import parse
from .geom import spline
from .draw import paint, poly, col, rgb
from .energy import Fx, noise, sliver
from . import face, turn
SMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())

class Item:
    def __init__(s, kind, name, words, pts):
        s.kind, s.name, s.d = kind, name, pts; s.opt = dict(w.split('=', 1) for w in words if '=' in w); s.arg = [w for w in words if '=' not in w]; s.g = s.opt.get('g', '*'); s.closed = kind not in ('line', 'limb', 'hatch'); s.m = 1
        P, C = parse(pts); s.P, s.C = P.copy(), C; s.z = 1.
    def copy(s): n = object.__new__(Item); n.__dict__ = dict(s.__dict__); n.P = s.P.copy(); return n
class Key(dict): pass
class Layer:
    def __init__(s, name): s.name, s.keys, s.sheet, s.air, s.on, s.boil, s.order, s.path, s.edge, s.mirror, s.tint = name, {}, [], [], 2, .4, [], [], None, None, None
class Shot:
    def __init__(s, name): s.name, s.layers, s.sky, s.clouds, s.rain, s.cam, s.bolts, s.neg, s.fx, s.lean = name, [], [], .08, 0, [], [], [], [], .36

@functools.lru_cache(None)
def load(fn):
    """A .keys file, read. What was worked out is kept in .cache until the file or the engine changes, so that the workers of a render need not do it again each."""
    if __name__ == '__main__': return read(fn)
    import hashlib, os, pickle; d = os.path.dirname(__file__); h = hashlib.md5(open(fn, 'rb').read() + b''.join(open(f'{d}/{n}.py', 'rb').read() for n in ('keys', 'turn', 'face', 'mouth', 'cel', 'geom', 'energy'))).hexdigest()[:12]; c = f'.cache/keys_{os.path.basename(fn)[:-5]}_{h}.pkl'
    try: return pickle.load(open(c, 'rb'))
    except (OSError, EOFError, pickle.UnpicklingError): pass
    B = read(fn)
    try:
        os.makedirs('.cache', exist_ok=True); t = f'{c}.{os.getpid()}'; pickle.dump(B, open(t, 'wb'), 4); os.replace(t, c)
        for q in os.listdir('.cache'):
            if re.fullmatch(re.escape(f'keys_{os.path.basename(fn)[:-5]}_') + r'[0-9a-f]{12}\.pkl', q) and not c.endswith(q): os.remove(f'.cache/{q}')
    except OSError: pass
    return B
def read(fn):
    B = dict(size=(1280, 536), clean=0, film=True, colors={}, shots={}, props={}, solids={}, used={}, moods=set(), speak=set()); S = L = K = None; F = None
    from collections import deque
    Q = deque(enumerate(open(fn), 1)); T = {}
    while Q:
        no, raw = Q.popleft(); ln = raw.split('#')[0].strip()
        if not ln: continue
        w = ln.split(); h = w[0]
        try:
            if h == 'size': B['size'] = (int(w[1]), int(w[2]))
            elif h == 'look': B['clean'] = float(w[2]) if w[1] == 'clean' else 0; B['film'] = w[1] not in ('clean', 'anime')
            elif h == 'field': F = (np.array([float(q) for q in w[1].split(',')]), float(w[2]), float(w[3]) if len(w) > 3 else 1) if len(w) > 1 else None
            elif h == 'color': B['colors'][w[1]] = w[2]
            elif h == 'shot': S = B['shots'][w[1]] = Shot(w[1]); L = K = None; T = {}
            elif h == 'turn': T[w[1]] = turn.Look(w[2:], B['solids'])
            elif h == 'shoot': Q.extendleft((no, q) for q in reversed(T[w[1]].lines(w[1], w[2:])))
            elif h == 'sky': S.sky = [(float(a), float(b), rgb(c)) for a, b, c in (q.split(',') for q in w[1:])]
            elif h == 'clouds': S.clouds = float(w[1])
            elif h == 'rain': S.rain = int(w[1]); o = dict(q.split('=') for q in w[2:]); S.lean = float(o.get('lean', .36)); S.near = float(o.get('near', .3))
            elif h == 'cam': S.cam = [(float(w[i]), *map(float, w[i + 1].split(',')), float(w[i + 2])) for i in range(1, len(w), 3)]
            elif h in ('bolt', 'negative'): a, _, b = w[1].partition('-'); a, b = int(a), int(b or a); S.neg.append((a, b)) if h == 'negative' else S.bolts.append((a, b, float(w[2]), parse(ln.split(':', 1)[1])[0]))
            elif h == 'layer':
                if 'of' in w: L = next(l for l in B['shots'][w[w.index('of') + 1]].layers if l.name == w[1])
                else: L = Layer(w[1]); L.boil = .4 if B['film'] else 0
                S.layers.append(L); K = None
            elif h in ('air', 'dusk'): a, b = ([float(v) for v in q.split(',')] for q in w[1:3]); L.air.append((a, b, w[3], float(w[4]), float(w[5]), h == 'air'))
            elif h == 'fx': S.layers.append(Fx(w[1], dict(q.split('=', 1) for q in w[2:])))
            elif h == 'path': L.path = [(float(q.split(':')[0]), *map(float, q.split(':')[1].split(','))) for q in w[1:]]
            elif h == 'mirror': L.mirror = float(w[1])
            elif h == 'tint': L.tint = w[1]
            elif h == 'edge': L.edge = (w[1], float(w[2]), [float(v) for v in w[3].split(',')])
            elif h == 'key':
                K = L.keys[w[1]] = Key({n: i.copy() for n, i in L.keys[w[3]].items()} if len(w) > 3 else {})
            elif h == 'prop': K = B['props'][w[1]] = Key({n: i.copy() for n, i in B['props'][w[3]].items()} if len(w) > 3 else {})
            elif h == 'solid': B['solids'][w[1]] = q = turn.read(w[2:], B['props'], trace); q.figs = {n: B['props'][n] for n in q.o['figures']}
            elif h == 'stamp':
                n, _, b = w[1].partition('@'); acted = b.startswith('f')
                if b and n not in (T if acted else B['solids']): raise ValueError(f'no {"turn" if acted else "solid"} {n}')
                if acted: b = int(b[1:]); src = T[n].at(b); A = [(T[n].who(b), T[n].angle(b))]
                else: src = B['solids'][n].at(float(b)) if b else B['props'][n]; A = [(n, float(b))] if b else []
                for q, v in A: lo, hi = B['used'].get(q, (v, v)); B['used'][q] = min(lo, v), max(hi, v)
                only = next((q[5:].split(',') for q in w if q.startswith('only=')), None)
                o = dict(q.split('=') for q in w[3:] if '=' in q); v = [q for q in w[3:] if q != 'flip' and '=' not in q]; a = math.radians(float(v[0])) if v else 0; z = float(v[1]) if len(v) > 1 else 1; m = o.get('as'); d = np.array([float(q) for q in w[2].split(',')])
                if acted: a += math.radians(T[n].lean(b)); q = T[n].drop(b); d[1] += q[0] * z + q[1]
                R = z * np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
                md = next((q[5:] for q in w if q.startswith('mood=')), None)
                if md:
                    if not A: raise ValueError('a mood needs a solid: stamp head@0')
                    B['moods'].add(A[0][0]); md = face.read(md); src = face.express(src, B['solids'][A[0][0]].o, md); B['speak'] |= {A[0][0]} if any(md.get(q) for q in face.mouth.SHAPES) else set()
                for n, i in src.items():
                    if only and i.g not in only: continue
                    i = i.copy(); fl = 'flip' in w; i.opt = dict(i.opt); i.z = i.z * z
                    if 'at' in i.opt: i.P = i.P * z; i.m = -i.m if fl else i.m; i.opt.update({q: o[q] for q in ('turn',) if q in o})
                    else: i.P = i.P * (-1 if fl else 1, 1) @ R + d; i.opt.update({q: '%f,%f' % tuple(np.array([float(v) for v in i.opt[q].split(',')]) * (-1 if fl else 1, 1) @ R + d) for q in ('from', 'til') if q in i.opt})
                    if '@' in w[1]:                                                                            # inked for its size, as a smaller drawing is with the same pen
                        if i.kind == 'line': i.arg = [str(float(i.arg[0]) * z ** .8)] + i.arg[1:]
                        i.opt.update({q: str(float(i.opt[q]) * v) for q, v in (('w', z ** .8), ('soft', z)) if q in i.opt}); i.z = 1.
                    if i.kind == 'limb': i.W = i.W * z
                    if 'shade' in i.opt: k = i.opt['shade'].split(','); i.opt['shade'] = '%s,%f,%f' % (k[0], float(k[1]) * z, float(k[2]) * z)
                    if fl and i.closed and 'at' not in i.opt: i.P = i.P[::-1].copy(); i.C = list(i.C)[::-1]                    # still wound the same way
                    if m:
                        i.name, i.g = f'{m}.{n}', f'{m}.{i.g}'
                        for q in ('in', 'at', 'on', 'of', 'less'):
                            if q in i.opt: i.opt[q] = f'{m}.{i.opt[q]}'
                    K[i.name] = i
            elif h == 'put':
                d = np.array([float(v) for v in w[2].split(',')]); a = math.radians(float(w[3])); z = float(w[4]) if len(w) > 4 else 1; M = np.array([1, -1 if 'flip' in w else 1]); R = z * np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
                for n, i in B['props'][w[1]].items():
                    i = i.copy(); i.name = f'{w[1]}.{n}'; i.g = w[1]; i.P = i.P * M @ R + d; i.opt = dict(i.opt)
                    if 'in' in i.opt: i.opt['in'] = f"{w[1]}.{i.opt['in']}"
                    if i.kind == 'line': i.arg = [str(float(i.arg[0]) * z)]
                    K[i.name] = i
            elif h == 'drop': [K.pop(n) for n in w[1:]]
            elif h == 'move':
                d = np.array([float(v) for v in w[2].split(',')]); a = math.radians(float(w[3])) if len(w) > 3 else 0; z = float(w[4]) if len(w) > 4 else 1; T = [i for i in K.values() if ({i.g, i.name} if 'at' in i.opt else {'*', i.g, i.name}) & set(w[1].split(','))]; m = np.vstack([i.P for i in T]).mean(0)
                if len(w) > 5: m = np.array([float(v) for v in w[5].split(',')])
                R = z * np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
                for i in T: i.P = (i.P - m) @ R + m + d
            elif h == 'sheet':
                for i, q in enumerate(w[1:]):
                    if '=' in q: k, v = q.split('='); setattr(L, k, float(v) if k == 'boil' else int(v))
                q = [x for x in w[1:] if '=' not in x]
                for f, k in zip(q[::2], q[1::2]):
                    if '-' in f: a, b = map(int, f.split('-')); k, _, t = k.partition(':'); c = k.split(','); t = int(t or 2); L.sheet += [(x, c[j % len(c)], 0, 'ease') for j, x in enumerate(range(a, b, t))]; continue
                    k, _, t = k.partition('/'); m = re.match(r'(\d*)(\w*)', t); L.sheet.append((int(f), k, int(m[1] or 0), m[2] or 'ease'))
                bad = [k for _, k, _, _ in L.sheet if k not in L.keys]
                if bad: raise ValueError(f'no key {bad}')
            elif h == 'limb':
                i = Item('limb', w[1], [w[2]] + w[7:], ' '.join(w[3:6])); i.W = np.array([float(q) for q in w[6].split(',')]); u = i.opt.pop('under', None)
                if u: q = [(n, v) for n, v in K.items() if n != w[1]]; k = [n for n, _ in q].index(u); q.insert(k, (w[1], i)); K.clear(); K.update(q)
                else: K[w[1]] = i
            elif h in ('fill', 'line', 'rim', 'dot', 'hatch'):
                if h == 'dot': x, y = map(float, w[3].split(',')); r = [float(q) for q in w[4].split(',')]; h = 'fill'; d = ' '.join(f'{x + r[0] * math.cos(q * math.pi / 5):.2f},{y + r[-1] * math.sin(q * math.pi / 5):.2f}' for q in range(10)); a = ['fill', w[1], w[2]] + w[5:]
                else: a, d = ln.split(':', 1); a = a.split()
                i = Item(h, a[1], a[2:], d)
                if F:
                    i.P = i.P * F[1] + F[0]
                    for q in ('from', 'til'):
                        if q in i.opt: i.opt[q] = '%f,%f' % tuple(np.array([float(v) for v in i.opt[q].split(',')]) * F[1] + F[0])
                    if h == 'line' and i.arg: i.arg[0] = str(float(i.arg[0]) * F[2])
                    if 'w' in i.opt: i.opt['w'] = str(float(i.opt['w']) * F[2])
                    for q in ('len', 'spread'):
                        if q in i.opt: i.opt[q] = str(float(i.opt[q]) * F[1])
                u = i.opt.pop('under', None)
                if u and u not in K: raise ValueError(f'nothing called {u} to go under')
                if u: q = [(n, v) for n, v in K.items() if n != a[1]]; k = [n for n, _ in q].index(u); q.insert(k, (a[1], i)); K.clear(); K.update(q)
                else: K[a[1]] = i                                                                         # redrawing keeps its place in the stack
            else: raise ValueError(f'unknown word {h}')
        except Exception as e: raise ValueError(f'{fn}:{no}: {ln[:70]} -> {e}') from e
    return B

def trace(i, m=None):
    """The curve of an item. m: samples per stretch between corners, so two drawings of a stroke line up corner to corner."""
    P, C = i.P, list(i.C)
    if i.kind == 'limb': return P
    if i.closed:
        ix = [k for k, c in enumerate(C) if c]
        if not ix: Q = np.vstack([spline(P, True, 14), P[:1]]); return resample(Q, m * 5) if m else Q
        r = ix[0]; P = np.vstack([P[r:], P[:r + 1]]); C = C[r:] + C[:r] + [True]
    ix = sorted({0, len(P) - 1} | {k for k, c in enumerate(C) if c}); out = []
    for a, b in zip(ix, ix[1:]): q = spline(P[a:b + 1], n=14) if b - a > 1 else P[a:b + 1]; q = resample(q, m) if m else q; out.append(q if b == ix[-1] else q[:-1])
    return np.vstack(out)
def corners(i): return sum(bool(c) for c in (i.C if i.closed else i.C[1:-1]))
def resample(Q, n):
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, Q[:, k]) for k in (0, 1)], 1)
def fit(A, B):
    """The turn, growth and shift that best carry drawing A onto drawing B."""
    a, b = A[:, 0] + 1j * A[:, 1], B[:, 0] + 1j * B[:, 1]; ma, mb = a.mean(), b.mean(); z = np.vdot(a - ma, b - mb) / max(1e-9, np.vdot(a - ma, a - ma).real); return ma, mb, (z if abs(z) > .2 else 1 + 0j)
def carry(M, P, u, back=False):
    ma, mb, z = M; q = P[:, 0] + 1j * P[:, 1]
    if back: q = (q - mb) / z + ma
    q = (q - ma) * np.exp(u * np.log(z)) + ma + (mb - ma) * u; return np.stack([q.real, q.imag], 1)

def swing(a, b, u):
    """A limb on its way: the shoulder travels, the bones keep their length and turn."""
    out = [(1 - u) * a[0] + u * b[0]]
    for k in (0, 1):
        p, q = a[k + 1] - a[k], b[k + 1] - b[k]; t0 = math.atan2(p[1], p[0]); dt = (math.atan2(q[1], q[0]) - t0 + math.pi) % (2 * math.pi) - math.pi; l = (1 - u) * np.hypot(*p) + u * np.hypot(*q); out.append(out[-1] + l * np.array([math.cos(t0 + dt * u), math.sin(t0 + dt * u)]))
    return np.array(out)
def limb(i, q):
    """The flesh on the bones: a tapering tube with a round elbow, as a shapely polygon."""
    S, E, H = q; W = i.W / 2; la, lb = np.hypot(*(E - S)), np.hypot(*(H - E)); r = min(la, lb) * float(i.opt.get('bend', .34)); a, b = E + (S - E) * r / max(la, 1e-6), E + (H - E) * r / max(lb, 1e-6); t = np.linspace(0, 1, 17)[:, None]
    C = np.vstack([S + (a - S) * np.linspace(0, 1, 12)[:-1, None], (1 - t) ** 2 * a + 2 * t * (1 - t) * E + t * t * b, b + (H - b) * np.linspace(0, 1, 12)[1:, None]]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C, axis=0).T))]); m = d[19]; w = np.interp(d, [0, m, d[-1]], W)
    T = np.gradient(C, axis=0); T /= np.maximum(1e-9, np.hypot(*T.T))[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); G = [geo.Point(C[k]).buffer(w[k], 24) for k in range(len(C) - 1) if k < 28]
    G += [geo.Polygon([C[k] + N[k] * w[k], C[k + 1] + N[k + 1] * w[k + 1], C[k + 1] - N[k + 1] * w[k + 1], C[k] - N[k] * w[k]]).buffer(.01) for k in range(len(C) - 1)]
    u = shapely.unary_union(G).buffer(1.5).buffer(-1.5); cut = geo.Polygon([H + N[-1] * 999, H - N[-1] * 999, H - N[-1] * 999 + T[-1] * w[-1] * 1.2, H + N[-1] * 999 + T[-1] * w[-1] * 1.2]); near = geo.Point(H).buffer(w[-1] * 1.3); u = u.difference(cut.intersection(near)); return max(getattr(u, 'geoms', [u]), key=lambda g: g.area)
def seams(A, B, S, w0, root, web, ink, cuff, least=.12):
    """How an arm grows out of a body. Cloth has no notches: the hollow above the shoulder and in the armpit is filled to a curve.
    Returns the patch of cloth to paint and the lines to ink: the outside of both together, and the arm's own edge where it lies over the body."""
    S = geo.Point(S); U = A.union(B); f = w0 * web; near = S.buffer(w0 * .8); C = U.buffer(f, 24).buffer(-f, 24).difference(U); G = [g for g in getattr(C, 'geoms', [C]) if g.area > .5 and g.intersects(near) and g.within(S.buffer(w0 * 2.2))]
    H = shapely.unary_union([g.buffer(.08) for g in G]); J = U.union(H).buffer(.12).buffer(-.12); own = A.boundary; inner = B.buffer(-.4 if least < .2 else -w0 * .12)
    patch = shapely.unary_union([g.buffer(ink * 1.6) for g in G]).intersection(J); lines = [own.intersection(inner).difference(S.buffer(w0 * root).difference(cuff)), own.difference(B.buffer(-.4)).difference(H.buffer(.3)), J.boundary.intersection(patch.buffer(1.2).union(near))]
    return list(getattr(patch, 'geoms', [patch])) if not patch.is_empty else [], [l for g in lines for l in strands(g) if np.hypot(*np.diff(l, axis=0).T).sum() > w0 * (least if g is lines[0] else .12)]
def armhole(i, q, B):
    """cap=0 on a limb that grows out of a body: the body keeps its own light and shade up to the shoulder, so no patch of sleeve lies on the chest:
    inside the body only the arm's own edges are drawn, and its paint begins where the body ends. A forearm laid across the chest stays whole."""
    if B is None or i.opt.get('cap') != '0': return None
    X = B.buffer(-1.3 * max(1., float(i.opt.get('w', 1))))
    if i.opt.get('whole') != '0':                                                          # the more the elbow is bent, the more of the forearm is laid over the body: straight down it hangs in the body's own shade
        a, b = q[0] - q[1], q[2] - q[1]; g = min(1., max(0., (float(a @ b) / max(1e-6, np.hypot(*a) * np.hypot(*b)) + .95) / .6)); e = q[2] + (q[1] - q[2]) * g; X = X.difference(shapely.unary_union([geo.Point(e).buffer((i.W[2] + (i.W[1] - i.W[2]) * g) / 2), geo.Point(q[2]).buffer(i.W[2] / 2)]).convex_hull)
    P = skia.Path(); [P.addPath(trail(r.coords[:-1], True)) for g in getattr(X, 'geoms', [X]) if g.area > 1 for r in (g.exterior, *g.interiors)]; P.setFillType(skia.PathFillType.kEvenOdd); return P
def under(c, p, i, q, C):
    """run=color: on the side away from the light the body's shade does not stop at the shoulder; it runs out along the underside of the arm, to a point."""
    d = q[1] - q[0]; l = max(1e-6, np.hypot(*d)); d = d / l; n = np.array([d[1], -d[0]]) * i.W[0] * .62; e = q[1] - q[0]
    s, k = q[0] - d * i.W[0], np.linspace(0, 1, 24)[:, None]; a, b, m = q[0] + e * .50 - n, q[0] + e * 1.45 + n * .95, q[0] + e * .66 + n * .55; top = (1 - k) ** 2 * a + 2 * k * (1 - k) * m + k * k * b
    c.save(); c.clipPath(p, True); c.drawPath(trail(np.vstack([[s + n * 1.3, s - n * 1.3], top, [b + n]]), True), paint(C(i.opt['run']))); c.restore()
def strands(g):
    if g.is_empty: return []
    if g.geom_type in ('MultiLineString', 'GeometryCollection'): g = shapely.line_merge(shapely.MultiLineString([l for l in g.geoms if l.geom_type == 'LineString'])); return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.length > 1.5]
    return [np.array(g.coords)] if g.geom_type in ('LineString', 'LinearRing') and g.length > 1.5 else []
def trail(q, shut=False): return skia.Path.Polygon([skia.Point(float(x), float(y)) for x, y in q], shut)
def hang(D):
    """Put what is drawn along x at 0,0 where the wrist it belongs to is. The sleeve hides what is behind the wrist (over=1: nothing hidden)."""
    L = {i.name: q for i, q in D if i.kind == 'limb'}; out = []
    for i, q in D:
        if 'at' in i.opt:
            j = L[i.opt['at']]; v = j[2] - j[1]; v = v / max(1e-6, np.hypot(*v)); t = math.radians(float(i.opt.get('turn', 0)) * i.m); v = np.array([v[0] * math.cos(t) - v[1] * math.sin(t), v[0] * math.sin(t) + v[1] * math.cos(t)]); q = j[2] + q[:, :1] * v + q[:, 1:] * i.m * np.array([-v[1], v[0]])
            if 'over' not in i.opt: b = (j[2] - j[1]) / max(1e-6, np.hypot(*(j[2] - j[1]))); i = i.copy(); i.cuff = j[2], b
        out.append((i, q))
    return out
def between(A, B, u):
    """The drawing a share u of the way from key A to key B: {name: (item, curve)} in drawing order."""
    if u <= 0 or u >= 1: K = A if u <= 0 else B; return [(i, trace(i)) for i in K.values()]
    pair = {}; G = {}; swung = {n for n in A if n in B and A[n].kind == 'limb'}
    for n in A:
        if n in B and n not in swung:
            a, b = A[n], B[n]
            if corners(a) == corners(b): pa, pb = trace(a, 60), trace(b, 60)
            else: pa, pb = resample(trace(a), 400), resample(trace(b), 400)
            pair[n] = pa, pb; G.setdefault(a.g, []).append((pa, pb))
    M = {g: fit(np.vstack([q[0] for q in L]), np.vstack([q[1] for q in L])) for g, L in G.items()}; O = M.get('*') or next(iter(M.values()), (0j, 0j, 1 + 0j)); out = []
    for i in (A if u < .5 else B).values():
        if 'at' in i.opt and i.name in A and i.name in B: ta, tb = (float(K[i.name].opt.get('turn', 0)) for K in (A, B)); i = i.copy(); i.opt = dict(i.opt, turn=(1 - u) * ta + u * tb)
        if i.name in swung: a, b = A[i.name], B[i.name]; j = i.copy(); j.W = (1 - u) * a.W + u * b.W; out.append((j, swing(a.P, b.P, u))); continue
        m = M.get(i.g, O) if 'at' not in i.opt or i.name in pair else (0j, 0j, 1 + 0j)
        if i.name in pair: pa, pb = pair[i.name]; q = pb[:, 0] + 1j * pb[:, 1]; q = (q - m[1]) / m[2] + m[0]; out.append((i, carry(m, (1 - u) * pa + u * np.stack([q.real, q.imag], 1), u)))
        else: out.append((i, carry(m, trace(i), u, back=u >= .5)))
    return out
EASE = {'ease': lambda t: t * t * (3 - 2 * t), 'out': lambda t: 1 - (1 - t) ** 2.4, 'in': lambda t: t ** 2.2, 'lin': lambda t: t}
def expose(L, f):
    """What the exposure sheet says for frame f: two keys, how far between them, and the number of the drawing."""
    if not L.sheet: L.sheet.append((0, next(iter(L.keys)), 0, 'ease'))
    g = f // L.on * L.on; k = max([i for i, s in enumerate(L.sheet) if s[0] - s[2] <= g] or [0]); t, name, n, e = L.sheet[k]
    if g >= t or not n: return name, name, 1., g if g < t + 2 else t + (g - t) // 3 * 3
    return L.sheet[k - 1][1], name, EASE[e]((g - (t - n) + L.on * .5) / (n + L.on * .5)), g
def drawing(L, f):
    a, b, u, seed = expose(L, f); D = between(L.keys[a], L.keys[b], u); r = np.random.default_rng(int(seed) * 7919 + len(L.name)); out = []
    for i, q in D:                                                                         # the hand is never quite the same twice
        n = len(q); x = np.linspace(0, 1, n); w = sum(np.outer(np.sin(x * math.pi * 2 * k + r.uniform(0, 6.3)), r.normal(size=2)) for k in (1, 2, 3)); out.append((i, q + w * L.boil * .4))
    return out

def brush(q, w, taper=(.3, .3), seed=0, minw=.12, step=5):
    """A loaded brush: swells and thins with the hand, round at corners."""
    q = q[np.concatenate([[True], np.hypot(*np.diff(q, axis=0).T) > .05])]
    if len(q) < 2: return skia.Path()
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); n = max(12, min(int(450 / step), int(s[-1] / step))); q = np.stack([np.interp(np.linspace(0, s[-1], n), s, q[:, k]) for k in (0, 1)], 1) if len(q) > n * 1.3 or len(q) < 12 else q; n = len(q); u = np.linspace(0, 1, n); p = np.ones(n)
    for v, t in ((u, taper[0]), (1 - u, taper[1])):
        if t > 0: p = np.minimum(p, np.sin(np.clip(v / t, 0, 1) * math.pi / 2) ** .8)
    r = np.random.default_rng(seed); p = (minw + (1 - minw) * p) * (1 + .13 * np.sin(u * 5 + r.uniform(0, 6)) + .07 * np.sin(u * 13 + r.uniform(0, 6))); R = w / 2 * p; P = skia.Path(); P.setFillType(skia.PathFillType.kWinding)
    d = np.diff(q, axis=0); d /= np.maximum(1e-9, np.hypot(*d.T))[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1)
    for k in range(n - 1): P.addPoly([skia.Point(*map(float, v)) for v in (q[k] - N[k] * R[k], q[k + 1] - N[k] * R[k + 1], q[k + 1] + N[k] * R[k + 1], q[k] + N[k] * R[k])], True)
    for k in range(n): P.addCircle(float(q[k][0]), float(q[k][1]), float(R[k]), skia.PathDirection.kCW)
    return P

def flat(c, D, colors, w0, zoom):
    """The same drawing the way a television cartoon is finished: one even line, flat paint."""
    shp = {}; flesh = {i.opt.get('on'): None for i, q in D if i.kind == 'limb'}; C = lambda n: colors.get(n, n)
    def ink(p, w, i): q = paint(C(i.opt.get('c', 'ink')), float(i.opt.get('la', 1))); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w * i.z ** .35 / zoom ** .75); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(p, q)
    for i, q in hang(D):
        clip = i.opt.get('in'); cuff = getattr(i, 'cuff', None)
        if clip and clip not in shp: raise ValueError(f'{i.name}: in={clip} is not drawn before it')
        less = i.opt.get('less'); clip = clip or less
        if clip or cuff: c.save()
        if less: c.clipPath(shp[less], skia.ClipOp.kDifference, True)
        elif clip: c.clipPath(shp[clip], True)
        if cuff: o, b = cuff; n = np.array([-b[1], b[0]]) * 900; o = o + b * w0 * .4; c.clipPath(trail([o - n, o + n, o + n + b * 900, o - n + b * 900], True), True); clip = True
        if i.kind == 'limb':
            A = limb(i, q); p = shp[i.name] = trail(A.exterior.coords[:-1], True); c.drawPath(p, paint(C(i.arg[0]))); B = flesh.get(i.opt.get('on')); w = w0 * float(i.opt.get('w', 1))
            if B is None: ink(p, w, i)
            else:
                G, L = seams(A, B, q[0], i.W[0], float(i.opt.get('root', .6)), float(i.opt.get('web', .8)), w, geo.Point(q[2]).buffer(i.W[2] * .62))
                for g in G: c.drawPath(trail(g.exterior.coords[:-1], True), paint(C(i.arg[0])))
                for l in L: ink(trail(l), w, i)
            if clip: c.restore()
            continue
        p = poly(q, i.kind != 'line')
        if i.kind == 'line': ink(p, w0 * float(i.arg[0]) if i.arg else w0, i)
        else:
            shp[i.name] = p; soft = float(i.opt.get('soft', 0)); al = float(i.opt.get('a', 1)); c.drawPath(p, paint(C(i.arg[0]), al, soft)); w = float(i.opt.get('w', 0 if soft or al < 1 else 1))
            if w: ink(p, w0 * w, i)
            if i.name in flesh: flesh[i.name] = geo.Polygon(q).buffer(0)
        if clip: c.restore()
    return []
MODES = {'multiply': skia.BlendMode.kMultiply, 'screen': skia.BlendMode.kScreen, 'plus': skia.BlendMode.kPlus, 'overlay': skia.BlendMode.kOverlay}
def wash(c, p, i, C, al, soft, seed):
    """Paint laid the way a background painter does: a colour that runs into another, and the grain of a dry brush."""
    o = i.opt; q = paint(C(i.arg[0]) if i.arg else '#ffffff', al, soft, MODES.get(o.get('mode')))
    if 'to' in o:
        a, b = (skia.Point(*[float(v) for v in o[k].split(',')]) for k in ('from', 'til')); q.setColor(skia.ColorSetARGB(int(255 * al), 0, 0, 0)); q.setShader(skia.GradientShader.MakeLinear([a, b], [col(C(k)) for k in [i.arg[0]] + o['to'].split(',')]))
    c.drawPath(p, q)
    if 'tex' in o:
        t = [float(v) for v in o['tex'].split(',')] + [30, 30]; n = skia.PerlinNoiseShader.MakeFractalNoise(1 / t[1], 1 / t[2], 4, seed % 97)
        g = skia.ColorFilters.Matrix([1.7, 0, 0, 0, -.35, 1.7, 0, 0, 0, -.35, 1.7, 0, 0, 0, -.35, 0, 0, 0, 0, min(1, t[0] * al)])                              # one channel of the noise, as grey
        q = skia.Paint(AntiAlias=True, Shader=n, ColorFilter=g, BlendMode=skia.BlendMode.kOverlay)
        if soft: q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, soft))
        c.drawPath(p, q)
def lee(c, p, pts, i, C, seed):
    """shade=color,dx,dy: the side of a form that the light does not reach, cut with a hard edge that wanders like a hand does."""
    if 'shade' not in i.opt: return
    k, dx, dy = i.opt['shade'].split(','); q = np.asarray(pts); n = max(40, min(160, len(q))); q = resample(np.vstack([q, q[:1]]), n)[:-1]; m = 1 + .55 * noise(np.arange(len(q)) / 6.5, seed % 50)[:, None]
    c.save(); c.clipPath(p, True); c.clipPath(poly(q + np.array([float(dx), float(dy)]) * m), skia.ClipOp.kDifference, True); c.drawPath(p, paint(C(k))); c.restore()
def crease(c, p, i, q, C, seed):
    """folds=color,n on a limb: cloth gathers inside the bend, pulls from there across to the outside, and bunches at the cuff."""
    if 'folds' not in i.opt: return
    k, n = i.opt['folds'].split(','); S, E, H = q; W = i.W; r = np.random.default_rng(seed); a, b = (v / max(1e-6, np.hypot(*v)) for v in (S - E, H - E)); m = a + b; sharp = np.hypot(*m); m = m / sharp if sharp > .25 else np.array([-b[1], b[0]]); I = E + m * W[1] * (.5 + .22 * min(1, sharp)); c.save(); c.clipPath(p, True)
    for j in range(int(n)):
        d = (a, b)[j % 2] * r.uniform(.25, 1.0) - m * r.uniform(.6, 1.0); d /= np.hypot(*d); o = I + (a, b)[j % 2] * r.uniform(0, .3) * W[1]; c.drawPath(sliver(o, o + d * W[1] * r.uniform(.6, 1.05), r.uniform(2, 4.6), r.uniform(-3, 3)), paint(C(k)))
    for v, w0, base, L in ((b, W[2], H, np.hypot(*(H - E))), (a, W[0], S, np.hypot(*(S - E)))):
        t = np.array([-v[1], v[0]])
        for j in range(max(1, int(n) // 3)): sd = r.choice([-1, 1]); o = base - v * r.uniform(.04, .3) * L + t * sd * w0 * .5; c.drawPath(sliver(o, o - v * L * r.uniform(.18, .4) - t * sd * w0 * r.uniform(.35, .75), r.uniform(1.8, 3.6), r.uniform(-2, 2)), paint(C(k)))
    c.restore()
def strew(q, i, seed):
    """Short pen strokes along a guide: stubble, hatching."""
    o = i.opt; r = np.random.default_rng(seed); n = int(o.get('n', 30)); l, sp, lean = (float(o.get(k, v)) for k, v in (('len', 6), ('spread', 3), ('lean', 90))); g = resample(q, n); P = skia.Path(); P.setFillType(skia.PathFillType.kWinding)
    T = np.gradient(g, axis=0); T /= np.maximum(1e-6, np.hypot(*T.T))[:, None]
    for a, t in zip(g, T):
        a = a + t * r.normal(0, sp * .4) + np.array([-t[1], t[0]]) * r.uniform(-sp, sp); w = math.radians(lean + r.normal(0, 9)); v = np.array([math.cos(w), math.sin(w)]) * l * r.uniform(.5, 1.1); P.addPath(brush(np.array([a, a + v * .5, a + v]), float(i.arg[1]), (.1, .8), int(r.integers(999)), .2))
    return P
def art(c, D, colors, step=5):
    """One drawing: paint, ink and light in the order they were drawn. Returns the light, which glows afterwards."""
    from zlib import crc32
    shp = {}; rims = []; C = lambda n: colors.get(n, n); flesh = {i.opt.get('on'): None for i, q in D if i.kind == 'limb'}
    for i, q in hang(D):
        clip = i.opt.get('in'); cuff = getattr(i, 'cuff', None); seed = crc32(i.name.encode()) % 9999; al = float(i.opt.get('a', 1)); soft = float(i.opt.get('soft', 0))
        if clip:
            if clip not in shp: raise ValueError(f'{i.name}: in={clip} is not drawn before it')
            c.save(); c.clipPath(shp[clip], True)
        if i.opt.get('less'):
            if not clip: c.save()
            c.clipPath(shp[i.opt['less']], skia.ClipOp.kDifference, True); clip = True
        if cuff:
            if not clip: c.save()
            o, b = cuff; n = np.array([-b[1], b[0]]) * 900; o = o - b * 1.; c.clipPath(trail([o - n, o + n, o + n + b * 900, o - n + b * 900], True), True); clip = True
        if i.kind == 'limb':
            A = limb(i, q); p = shp[i.name] = trail(A.exterior.coords[:-1], True); hole = armhole(i, q, flesh.get(i.opt.get('on')))
            if hole: c.save(); c.clipPath(hole, skia.ClipOp.kDifference, True)
            wash(c, p, i, C, al, soft, seed)
            if hole and 'run' in i.opt: under(c, p, i, q, C)
            c.save()
            if hole: v = (q[1] - q[0]) / np.hypot(*(q[1] - q[0])) * i.W[0]; n = np.array([-v[1], v[0]]); c.clipPath(trail([q[0] + n, q[0] - n, q[0] + v * 1.5], True), skia.ClipOp.kDifference, True)       # the shade under an arm runs out to a point
            lee(c, p, A.exterior.coords[:-1], i, C, seed); c.restore(); crease(c, p, i, q, C, seed)
            if hole: c.restore()
            w = float(i.opt.get('w', 1)); B = flesh.get(i.opt.get('on')); k = paint(C(i.opt.get('c', 'ink')), float(i.opt.get('la', 1)))
            k.setStyle(skia.Paint.kStroke_Style); k.setStrokeWidth(w); k.setStrokeCap(skia.Paint.kRound_Cap); k.setStrokeJoin(skia.Paint.kRound_Join)
            if B is None: c.drawPath(p, k)
            else:
                G, N = seams(A, B, q[0], i.W[0], float(i.opt.get('root', .6)), float(i.opt.get('web', .8)), w, geo.Point(q[2]).buffer(i.W[2] * .62), .5 if i.opt.get('cap') == '0' else .12)
                for g in G: c.drawPath(trail(g.exterior.coords[:-1], True), paint(C(i.arg[0])))
                for l in N: c.drawPath(trail(l), k) if 'taper' not in i.opt else c.drawPath(brush(l, w * 1.15, (float(i.opt['taper']),) * 2, seed, .08, step), paint(C(i.opt.get('c', 'ink'))))
        elif i.kind == 'line':
            t = [float(v) for v in i.opt.get('t', '.3,.3').split(',')]; c.drawPath(brush(q, float(i.arg[0]), t, seed, float(i.opt.get('min', .12)), step), paint(C(i.opt.get('c', 'ink')), al, soft))
        elif i.kind == 'hatch': c.drawPath(strew(q, i, seed), paint(C(i.arg[0]), al, soft))
        else:
            p = shp[i.name] = poly(q); wash(c, p, i, C, al, soft, seed); lee(c, p, q, i, C, seed)
            if i.name in flesh: flesh[i.name] = geo.Polygon(q).buffer(0)
            if i.kind == 'rim' and not clip: rims.append((p, C(i.arg[0]) if i.arg else '#ffffff', '#' + i.opt.get('glow', '8ea2ea')))
            if float(i.opt.get('w', 0)) > 0: c.drawPath(brush(np.vstack([q, q[:2]]) if not np.allclose(q[0], q[-1]) else q, float(i.opt['w']), (0, 0), seed, step=step), paint(C(i.opt.get('c', 'ink'))))
        if clip: c.restore()
    return rims

@functools.lru_cache(None)
def backdrop(fn, shot, W, H):
    """Spots of paint melted together, then scumbled with a big dry brush."""
    B = load(fn); S = B['shots'][shot]; w, h = 480, 201; k = B['size'][0] / w; y, x = np.mgrid[0:h, 0:w] * k; I = np.zeros((h, w, 3)); T = np.zeros((h, w))
    for a, b, q in S.sky: d = 1 / (((x - a) ** 2 + (y - b) ** 2) / 1e4 + .15) ** 1.6; I += d[..., None] * np.array(q); T += d
    I /= T[..., None]; r = np.random.default_rng(sum(map(ord, shot))); n = np.zeros((h, w))
    for o, (gx, gy) in enumerate(((5, 4), (10, 7), (22, 13), (50, 24))):
        g = r.normal(size=(gy + 3, gx + 3)); u, v = x / x.max() * gx, y / y.max() * gy + .35 * np.sin(x / 210 + o); v = np.clip(v, 0, gy + .99); iu, iv = u.astype(int), v.astype(int); fu, fv = u - iu, v - iv; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        n += (g[iv, iu] * (1 - fu) * (1 - fv) + g[iv, iu + 1] * fu * (1 - fv) + g[iv + 1, iu] * (1 - fu) * fv + g[iv + 1, iu + 1] * fu * fv) * .62 ** o
    I = np.clip(I * (1 + S.clouds * np.tanh(n)[..., None]), 0, 255); a = np.dstack([I, np.full((h, w), 255)]).astype(np.uint8); im = skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType); s = skia.Surface(W, H); s.getCanvas().drawImageRect(im, skia.Rect.MakeWH(W, H), SMP); return s.makeImageSnapshot()

def rain(c, S, f, size, front):
    W, H = size; r = np.random.default_rng(f * 31 + front + sum(map(ord, S.name))); d = np.array([S.lean, 1.]); d /= np.hypot(*d); n = S.rain if front else S.rain // 2
    for _ in range(r.poisson(n)):
        z = r.random() ** 3; l = (26 + 110 * z) * (1.2 if front else .7); p = np.array([r.uniform(-60, W), r.uniform(-60, H)]); e = d + r.normal(0, .02, 2); q = p + e * l; c.drawPath(brush(np.array([p, (p + q) / 2, q]), 1.5 + 2.4 * z, (.8, .15), 0), paint('#c9d2ee', .24 + .3 * r.random()))
    if front and r.random() < getattr(S, 'near', .3):                                                          # now and then one passes right by the lens
        p = np.array([r.uniform(0, W), r.uniform(-160, 80)]); q = p + d * r.uniform(330, 620); v = np.array([-d[1], d[0]]) * r.uniform(5, 15); c.drawPath(poly(np.array([p - v * .5, p + v * .5, q + v, q - v])), paint('#aab4cc', .22, 1.5))
def bolt(c, pts, w, f):
    r = np.random.default_rng(f // 2 * 13 + len(pts)); q = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        l = np.hypot(*(b - a)); m = max(1, int(l / 70)); nrm = np.array([-(b - a)[1], (b - a)[0]]) / max(l, 1e-6)
        for k in range(1, m + 1): q.append(a + (b - a) * k / m + (nrm * r.normal(0, 9) if k < m else r.normal(0, 4, 2)))
    q = np.array(q); L = resample(q * .35 + .65 * np.vstack([q[:1], (q[:-2] + 2 * q[1:-1] + q[2:]) / 4, q[-1:]]) if len(q) > 2 else q, 80); P = skia.Path(); x = np.linspace(0, 1, 80); R = w * (.45 + 1.1 * np.clip(np.sin(x * r.uniform(9, 14) + r.uniform(0, 6)), 0, 1) ** 2 + .3 * r.random(80)); T = np.gradient(L, axis=0); T /= np.maximum(1e-6, np.hypot(*T.T))[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
    p = poly(np.vstack([L + N * R[:, None] / 2, (L - N * R[:, None] / 2)[::-1]]))
    for b, a in ((26, .35), (9, .6)): c.drawPath(p, paint('#7f97e6', a, b, skia.BlendMode.kPlus))
    c.drawPath(p, paint('#fbfdff'))
    if len(q) > 4: k = r.integers(1, len(q) - 1); e = q[k] + r.normal(0, 38, 2) + (0, 30); c.drawPath(brush(np.array([q[k], (q[k] + e) / 2 + r.normal(0, 9, 2), e]), w * .35, (0, .9)), paint('#f2f6ff'))

def place(L, f):
    """Where the path has carried a layer by frame f: a smooth curve through the marks that never overshoots them."""
    if not L.path: return 0., 0.
    T = np.array(L.path); t, out = T[:, 0], []
    if f <= t[0] or f >= t[-1]: return tuple(T[0 if f <= t[0] else -1, 1:])
    k = int(np.searchsorted(t, f, 'right')) - 1; h = np.diff(t); u = (f - t[k]) / h[k]
    for q in T[:, 1:].T:
        d = np.diff(q) / h; m = [d[0]] + [0. if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
        out.append((2 * u ** 3 - 3 * u ** 2 + 1) * q[k] + (u ** 3 - 2 * u ** 2 + u) * h[k] * m[k] + (3 * u ** 2 - 2 * u ** 3) * q[k + 1] + (u ** 3 - u ** 2) * h[k] * m[k + 1])
    return tuple(out)
def turned(q, L):
    if L.mirror is not None: q.translate(2 * L.mirror, 0); q.scale(-1, 1)
def edged(im, L, k, W, H):
    """Light that catches the rim of a whole figure."""
    c0, w, (dx, dy) = L.edge; o = skia.Surface(W, H); c = o.getCanvas(); c.drawImage(im, 0, 0); F = skia.ColorFilters.Blend(col(c0), skia.BlendMode.kSrcIn)
    for x, y, a in ((dx * w * k, dy * w * k, 1), (-dx * w * k * .6, -dy * w * k * .6, .75)):
        b = skia.Surface(W, H); e = b.getCanvas(); e.drawImage(im, 0, 0, SMP, skia.Paint(ColorFilter=F)); e.drawImage(im, -x, -y, SMP, skia.Paint(BlendMode=skia.BlendMode.kDstOut)); c.drawImage(b.makeImageSnapshot(), 0, 0, SMP, skia.Paint(Alphaf=a, BlendMode=skia.BlendMode.kSrcATop))
    return o.makeImageSnapshot()
HELD = {}
def still(q, L, g, B, z, W, H):
    """A layer in the clean or anime look. A drawing that is held is painted once."""
    a, b, u, _ = expose(L, g); q.save(); q.translate(*place(L, g)); turned(q, L); m = q.getTotalMatrix(); q.restore(); k = (id(L), a, b, round(u, 4), tuple(round(m.get(n), 4) for n in range(9)))
    if HELD.get(L.name, (0,))[0] != k:
        o = skia.Surface(W, H); e = o.getCanvas(); e.setMatrix(m); X = drawing(L, g) if L.boil else between(L.keys[a], L.keys[b], u)
        if B['clean']: flat(e, X, B['colors'], B['clean'], z)
        else:
            for p, own, halo in art(e, X, B['colors'], 1.5): e.drawPath(p, paint(halo, .4, 8, skia.BlendMode.kPlus)); e.drawPath(p, paint(own))
        im = o.makeImageSnapshot(); im = edged(im, L, abs(m.getScaleX()), W, H) if L.edge else im
        if L.tint: o = skia.Surface(W, H); o.getCanvas().drawImage(im, 0, 0, SMP, skia.Paint(ColorFilter=skia.ColorFilters.Blend(col(L.tint), skia.BlendMode.kModulate))); im = o.makeImageSnapshot()
        HELD[L.name] = k, im
    q.save(); q.resetMatrix(); q.drawImage(HELD[L.name][1], 0, 0); q.restore()
def solve(shot): return [{} for _ in range(shot['frames'])]
def where(shot, f): return max((c for c in shot['cuts'] if c['from'] <= f), key=lambda c: c['from'])
def draw(c, f, p, shot):
    B = load(shot['art']); cut = where(shot, f); S = B['shots'][cut['shot']]; g = f - cut['from'] + cut.get('start', 0); W, H = shot['size']; w, h = B['size']; k = W / w; h2 = int(round(h * k)); s = skia.Surface(W, h2); q = s.getCanvas(); q.scale(k, k)
    cx, cy, z = w / 2, h / 2, 1.
    if S.cam: F = [e[0] for e in S.cam]; cx, cy, z = (float(np.interp(g, F, [e[j] for e in S.cam])) for j in (1, 2, 3))
    q.save(); q.translate(w / 2, h / 2); q.scale(z, z); q.translate(-cx, -cy)
    if S.sky: q.drawImageRect(backdrop(shot['art'], S.name, W, h2), skia.Rect.MakeXYWH(-w * .06, -h * .06, w * 1.12, h * 1.12), SMP)
    if S.rain: rain(q, S, f, (w, h), 0)
    for a, b, t, pts in S.bolts:
        if a <= g <= b: bolt(q, pts, t, g)
    for L in S.layers:
        if isinstance(L, Fx): L.draw(q, g, S); continue
        if not B['film']: still(q, L, g, B, z, W, h2); continue
        o = skia.Surface(W, h2); e = o.getCanvas(); e.setMatrix(q.getTotalMatrix()); turned(e, L); rims = art(e, drawing(L, g), B['colors']); im = o.makeImageSnapshot(); q.save(); q.resetMatrix(); q.drawImage(im, 0, 0)
        for a, b, colr, x0, x1, lit in L.air:                                                       # only where there is paint, screened over it
            M = e.getTotalMatrix(); q.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kScreen if lit else skia.BlendMode.kMultiply)); q.save(); q.setMatrix(M); q.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(*a), skia.Point(*b)], [col(colr, x0), col(colr, x1)]))); q.restore(); q.drawImage(im, 0, 0, SMP, skia.Paint(BlendMode=skia.BlendMode.kDstIn)); q.restore()
        q.restore()
        for r, own, halo in rims: q.drawPath(r, paint(halo, .4, 8, skia.BlendMode.kPlus)); q.drawPath(r, paint(own))
    if S.rain: rain(q, S, f, (w, h), 1)
    q.restore(); im = s.makeImageSnapshot()
    if any(a <= g <= b for a, b in S.neg):
        I = im.toarray(colorType=skia.kRGBA_8888_ColorType).astype(float); y = I[..., :3] @ np.array([.3, .59, .11]); y = 235 - np.clip(y * 1.25, 0, 255) * .92; I[..., :3] = y[..., None]; im = skia.Image.fromarray(np.clip(I, 0, 255).astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)
    o = skia.Surface(W, h2); e = o.getCanvas(); e.drawImage(im, 0, 0)
    if B['film']: e.drawImage(im, 0, 0, SMP, skia.Paint(Alphaf=.16, BlendMode=skia.BlendMode.kScreen, ImageFilter=skia.ImageFilters.Blur(14 * k, 14 * k)))       # the lens
    if B['film']: e.drawPaint(skia.Paint(Alphaf=.05, BlendMode=skia.BlendMode.kOverlay, Shader=skia.PerlinNoiseShader.MakeFractalNoise(.8, .8, 2, f % 97)))
    c.clear(0xff000000); c.drawImage(o.makeImageSnapshot(), 0, (H - h2) / 2); a, b = shot.get('fade', [0, 0]); v = min(f / a if a else 1, (shot['frames'] - 1 - f) / b if b else 1)
    if v < 1: c.drawPaint(paint('#000000', 1 - max(0, v)))

class Stage:
    def __init__(s, shot, plates=None): s.shot = shot
    def draw(s, c, f, p): draw(c, f, p, s.shot)
def pasted(D):
    """Arms laid on a body like a sticker: a long shape of the body's own colour, inked all the way round, that starts inside it. A limb with on= grows out instead."""
    body = []; bad = []
    for i, q in hang([(i, i.P if i.kind == "limb" else trace(i)) for i in D.values()]):
        if i.kind not in ('fill', 'limb') or 'in' in i.opt or 'at' in i.opt or 'of' in i.opt or 'less' in i.opt or not i.arg: continue
        if i.kind == 'fill' and ('w' not in i.opt or float(i.opt['w']) == 0): continue
        A = (limb(i, q) if i.kind == 'limb' else geo.Polygon(q)).buffer(0); c = i.arg[0]
        if A.is_empty: continue
        x = np.array(A.minimum_rotated_rectangle.exterior.coords) if A.area > 1 else np.zeros((5, 2)); a, b = sorted((np.hypot(*(x[1] - x[0])), np.hypot(*(x[2] - x[1])))); y0, y1 = A.bounds[1], A.bounds[3]; top = geo.Point(*(q[0] if i.kind == 'limb' else (A.intersection(geo.box(-1e5, y0, 1e5, y0 + .25 * (y1 - y0))).centroid.coords[0])))
        for n, k, B in body:
            if k == c and 'on' not in i.opt and b > 1.5 * a and A.bounds[2] - A.bounds[0] < .85 * (B.bounds[2] - B.bounds[0]) and b > .35 * (B.bounds[3] - B.bounds[1]) and B.contains(top) and B.area > 1.6 * A.area and A.intersection(B).area > .5 * A.area: bad.append((i.name, n))
        body.append((i.name, c, A))
    return bad
def handless(L):
    """Arms made by engine/arms.py, followed drawing by drawing: a hand that has left its sleeve, a hand that leaps while the
    drawings round it move gently, and an arm that is under a cape in one drawing and over it in the next."""
    bad = []; run = {}; root = {}
    for f, k, m, _ in L.sheet:
        D = L.keys[k]
        for i in D.values():
            if i.kind != 'fill' or 'of' not in i.opt or not i.name.endswith('hand') or i.opt['of'] not in D: continue
            a = D[i.opt['of']]; A = geo.Polygon(trace(i)).buffer(0); d = A.distance(geo.Point(a.P[2]))
            if d > .45 * a.W[2]: bad.append(f'{f}: {i.name} has left its sleeve by {d:.0f}')
            on = a.opt.get('on'); was = root.get(a.name)
            if on and was and was != on: bad.append(f'{f}: {a.name} jumps from {was} to {on}; choose poses that stay under or over it')
            root[a.name] = on or was
            run.setdefault(i.name, []).append((f, np.array(A.centroid.coords[0]), a.W[2], m))
    for n, R in run.items():
        v = [np.hypot(*(q[1] - p[1])) / (q[0] - p[0]) if 0 < q[0] - p[0] <= 2 and not q[3] else 0 for p, q in zip(R, R[1:])]
        for j, s in enumerate(v):
            if s > .9 * R[j][2] and s > 2.5 * float(np.median(v[max(0, j - 4):j] + v[j + 1:j + 5] or [0])): bad.append(f'{R[j + 1][0]}: {n} leaps by {s:.0f}')
    return bad
def hushed(L):
    """An open mouth behind a hand, a sleeve or a parcel of the same figure: whoever speaks has to be seen speaking."""
    from shapely import geometry as G
    n = 0; who = {}; seen = 0
    for D in L.keys.values():
        N = list(D); k = next((i for i, q in enumerate(N) if q.split('.')[-1] == 'spk'), None)
        if k is None: continue
        seen += 1; own = N[k].rpartition('.')[0]; M = G.Polygon(trace(D[N[k]])).buffer(0)
        for q in N[k + 1:]:
            i = D[q]
            if i.kind != 'fill' or 'in' in i.opt or own and q.startswith(own + '.'): continue
            if G.Polygon(trace(i)).buffer(0).intersection(M).area > .35 * M.area: who[q] = who.get(q, 0) + 1; n += 1; break
    return [f'{max(who, key=who.get)} hides the mouth in {n} of {seen} drawings while it speaks; lift the thing or make the gesture after the line, or face us'] if n > 3 else []
def check(shot):
    """What an animator's supervisor would send back: strokes that flip or fly, and holds with nothing alive in them."""
    B = load(shot['art']); bad = [q for n in sorted(B['moods']) for q in face.check(n, B['solids'][n], trace, n in B['speak'])]; cuts = sorted(shot['cuts'], key=lambda c: c['from']); w = B['size'][0]
    for n, cut in enumerate(cuts):
        S = B['shots'][cut['shot']]; end = cuts[n + 1]['from'] if n + 1 < len(cuts) else shot['frames']; s0 = cut.get('start', 0)
        for L in [q for q in S.layers if not isinstance(q, Fx)]:
            V = list(L.keys.values()); bad += [f'{S.name}/{L.name}: {i} is pasted onto {n}; draw it as a limb with on={n}' for i, n in sorted({t for D in V[::max(1, len(V) // 6)] for t in pasted(D)})]
            bad += [f'{S.name}/{L.name}: {q}' for q in handless(L) + hushed(L)]
            for (f0, a, *_), (f1, b, m, _) in zip(L.sheet, L.sheet[1:]):
                if m and f1 - m < f0: bad.append(f'{S.name}/{L.name}: {b} starts its inbetweens before {a} is reached')
                if not m: continue
                A, C = L.keys[a], L.keys[b]
                for i in A:
                    if i in C:
                        x, y = resample(trace(A[i]), 24), resample(trace(C[i]), 24)
                        if len(x) and not A[i].closed and np.hypot(*(x - y[::-1]).T).mean() < .5 * np.hypot(*(x - y).T).mean() - 4: bad.append(f'{S.name}/{L.name}: {i} is drawn the other way round in {b}')
                        if A[i].closed:
                            ar = [float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) for p in (x, y)]
                            if ar[0] * ar[1] < 0: bad.append(f'{S.name}/{L.name}: {i} turns inside out between {a} and {b}')
            for (f0, a, *_), (f1, b, m, e) in zip(L.sheet, L.sheet[1:]):                               # parts that touch in both drawings must touch on the way
                if not m: continue
                A, C = L.keys[a], L.keys[b]; T = lambda D: {i.name: resample(q, 60) for i, q in D if i.kind == 'fill' and 'in' not in i.opt}; gap = lambda p, q: np.sqrt(((p[:, None] - q[None]) ** 2).sum(-1)).min(); K = [T([(i, trace(i)) for i in D.values()]) for D in (A, C)]; worst = {}
                for g in range(f1 - m, f1, L.on):
                    u = EASE[e]((g - (f1 - m) + L.on * .5) / (m + L.on * .5)); mid = T(between(A, C, u)); N = list(mid); own = K[u >= .5]
                    for x, i in enumerate(N):
                        for j in N[x + 1:]:
                            v = gap(mid[i], mid[j])
                            if v > w / 90 and v > worst.get((i, j), 0) and gap(own[i], own[j]) < w / 250 and all(gap(k[i], k[j]) < w / 250 for k in K if i in k and j in k): worst[i, j] = v
                bad += [f'{S.name}/{L.name}: {i} and {j} come apart by {v:.0f} between {a} and {b}' for (i, j), v in worst.items()]
            held = [f for f in range(s0 + 1, s0 + end - cut['from']) if expose(L, f)[:3] == expose(L, f - 1)[:3]]
            if B['film'] and not S.rain and L.boil == 0 and len(held) > 48: bad.append(f'{S.name}/{L.name}: dead hold')
    return bad
if __name__ == '__main__':
    import sys; r = check(json.load(open(sys.argv[1]))); print('\n'.join(r)); print('issues:', len(r))
