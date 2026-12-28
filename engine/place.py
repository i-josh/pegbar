"""Places: a set is a text file, like a character. It is a real room with real size, so one drawing of it can be filmed from
any side, and one light falls on the walls, the objects and the cast alike.

Units are the scenes' own (a grown man is about 8.7 tall). x goes right, y goes up from the floor, z comes toward the usual camera.

  color NAME HEX
  ink COLOR WIDTH                      the line; every object bends it toward its own colour
  box NAME x0,x1 y0,y1 z0,z1 COLOR     k: turn=degrees  soft=R (cushions, bags)  edges=0|sil  cast=0  ink=W  wash=A  glow=1 (not shaded)  halo=R,A (blooms)
    face front|back|left|right|top|bottom [COLOR]     what follows is drawn on that side, x right and y up from its lower left corner
  can NAME x,y,z R H COLOR             a round thing standing at x,y,z   k: axis=x|y|z  top=R2 (a cone or bucket)
    band y0,y1 COLOR [a0,a1]           paint round it (angles in degrees, 0 faces the camera)
    face top|bottom [COLOR]
  card NAME x,y,z W,H [turn=cam|deg]   one drawing on a flat cel; x,y,z is the middle of its lower edge and the origin of its art
  wire NAME WIDTH COLOR : x,y,z x,y,z ..    a cable or string, curved through the points
  tufts NAME COLOR N x0,x1 z0,z1 H     grass, blade by blade
  beam NAME x,y,z x,y,z x,y,z LEN A    light hanging in dusty air: a window's corner, its width, its height, how far it reaches
  def NAME ... end                     an object made of the above, in its own coordinates
  put NAME x,y,z [turn=deg] [tilt=deg,axis] [as=ID] [swing=x,y,z,axis] [sway=deg,frames] [mirror=1] [NAMEDCOLOR=NAME ..]    swing: where it hangs from
  light MOOD                           what follows sets one mood:
    key dir=x,y,z | at=x,y,z  color= power=   the light with hard shadows: a sun (direction to it) or a lamp
    sky TOP HORIZON POWER   ground COLOR   fill COLOR POWER   lamp x,y,z COLOR POWER REACH   haze COLOR FROM TO   cast AMOUNT   rain N   stars N
  only=MOOD,MOOD                       on any object: it is there in those moods alone
Drawing on a face, a cap or a card (d is "x,y x,y! ..." as in a character):
  shape COLOR [ink=W] [a=] [blur=] : d | d      rect COLOR x0,y0 x1,y1 [ink=] [r=] [rot=]      oval COLOR x,y rx,ry [ink=]
  line W [color=] [a=] [taper=] : d             text SIZE COLOR x,y [font=] [rot=] [w=] : words
  boards W [dir=h|v] [nails=1] [vary=A] [gap=W]      siding W      bricks W H      pegs STEP      studs STEP W COLOR
  stain x,y R COLOR A      crack x,y x,y [w=]        drips x0,x1 y N COLOR      scuffs N COLOR A      patches N COLOR A SIZE
  leaves x,y rx,ry COLOR [n=]                   a bush or treetop: lobes, shade, light, leaf marks       cloud x,y rx,ry COLOR
  weave STEP COLOR COLOR                        grille cloth"""
import math, random, functools, hashlib, os, pickle, sys
import numpy as np, skia, shapely
from shapely.geometry import Polygon, MultiPoint
from .geom import clamp, spline
from .draw import paint, poly, col, mix, rgb, glow, ink as pressure
from .cel import parse, curve
from .timeline import EASE
A3 = lambda s: np.array([float(v) for v in s.split(',')]); HEX = lambda c: np.array(rgb(c), float) / 255; SM = skia.SamplingOptions(skia.FilterMode.kLinear); EYE = 4.6
unit = lambda v: np.asarray(v, float) / max(1e-9, np.linalg.norm(v)); tohex = lambda c: '%02x%02x%02x' % tuple(int(clamp(v, 0, 255)) for v in c)
FONTS = {'hand': 'Marker Felt', 'chalk': 'Chalkduster', 'block': 'Futura', 'slab': 'Rockwell', 'heavy': 'Impact'}
def roty(t): c, s = math.cos(math.radians(t)), math.sin(math.radians(t)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rotax(t, ax): c, s = math.cos(math.radians(t)), math.sin(math.radians(t)); return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': roty(t), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]

# ---------------------------------------------------------------- reading a set
class Face:
    """A flat side: a corner, two directions, a size, and what is drawn on it."""
    def __init__(s, O, U, V, w, h, color, name=''): s.O, s.U, s.V, s.w, s.h, s.color, s.name = np.array(O, float), np.array(U, float), np.array(V, float), float(w), float(h), color, name; s.N = np.cross(s.U, s.V); s.art = []; s.round = False; s.T = s.R = None; s.dark = None; s.sun = False
    def outline(s):
        if s.round: t = np.linspace(0, 2 * math.pi, 40, endpoint=False); return np.stack([s.w / 2 + s.w / 2 * np.cos(t), s.h / 2 + s.h / 2 * np.sin(t)], 1)
        return np.array([[0, 0], [s.w, 0], [s.w, s.h], [0, s.h]], float)
    def world(s, q): q = np.asarray(q, float); return s.O + q[:, :1] * s.U + q[:, 1:2] * s.V
    def uv(s, p): d = np.asarray(p, float) - s.O; return np.stack([d @ s.U, d @ s.V], 1)
class Solid:
    def __init__(s, kind, name, kv): s.kind, s.name, s.kv = kind, name, kv; s.faces = []; s.group = None; s.bands = []; s.only = kv['only'].split(',') if 'only' in kv else None
    def bounds(s): P = s.points(); return P.min(0), P.max(0)
    def points(s):
        if s.kind == 'can': return np.vstack([s.ring(0), s.ring(1)])
        return s.P
    def ring(s, k, n=28): t = np.linspace(0, 2 * math.pi, n, endpoint=False)[:, None]; r = s.r2 if k else s.r; return s.O + k * s.h * s.axis + r * (np.cos(t) * s.B + np.sin(t) * s.C)
SIDES = {'front': ((0, 0, 1), (1, 0, 0), (0, 1, 0), 'xy'), 'back': ((1, 0, 0), (-1, 0, 0), (0, 1, 0), 'xy'), 'right': ((1, 0, 1), (0, 0, -1), (0, 1, 0), 'zy'), 'left': ((0, 0, 0), (0, 0, 1), (0, 1, 0), 'zy'), 'top': ((0, 1, 1), (1, 0, 0), (0, 0, -1), 'xz'), 'bottom': ((0, 0, 0), (1, 0, 0), (0, 0, 1), 'xz')}
ART = 'shape rect oval line text boards siding bricks pegs studs stain crack drips scuffs patches leaves cloud weave'.split()
class Set:
    def __init__(s, fn):
        s.fn = fn; s.colors = {}; s.ink = ('33242e', .05); s.defs = {}; s.solids = []; s.moods = {}; s.groups = {}; s.beams = []; s.tufts = []; L = []
        for raw in open(fn):
            raw = raw.split('#')[0].strip()
            if raw: L.append(raw)
        i = 0; main = []
        while i < len(L):
            if L[i].startswith('def '): j = L.index('end', i); s.defs[L[i].split()[1]] = L[i + 1:j]; i = j + 1
            else: main.append(L[i]); i += 1
        s.read(main, np.eye(3), np.zeros(3), {}, None)
        for i, q in enumerate(s.solids): q.i = i
    def c(s, n, sub={}): n = sub.get(n, n); return s.colors.get(n, n)
    def read(s, L, M, T, sub, group, over={}, flip=1):
        cur = face = mood = None; at = lambda v: T + M @ (np.asarray(v, float) * (flip, 1, 1))
        for raw in L:
            head, _, d = raw.partition(' : '); t = head.split(); k = t[0]; a = [v for v in t[1:] if '=' not in v]; kv = dict(v.split('=', 1) for v in t[1:] if '=' in v)
            if k == 'color': s.colors[a[0]] = a[1]
            elif k == 'ink': s.ink = (s.c(a[0]), float(a[1]))
            elif k == 'light': mood = s.moods.setdefault(a[0], dict(lamps=[], sky=('87c4e6', 'dff1ee', .6), ground='8a8478', fill=('ffffff', .1), haze=None, cast=.6, rain=0, stars=0, key=None))
            elif mood is not None and k in ('key', 'sky', 'ground', 'fill', 'lamp', 'haze', 'cast', 'rain', 'stars'):
                if k == 'key': mood['key'] = dict(v=unit(A3(kv['dir'])) if 'dir' in kv else A3(kv['at']), w=0 if 'dir' in kv else 1, color=HEX(kv.get('color', 'ffffff')) * float(kv.get('power', .7)), reach=float(kv.get('reach', 30)))
                elif k == 'sky': mood['sky'] = (a[0], a[1], float(a[2]))
                elif k == 'fill': mood['fill'] = (a[0], float(a[1]))
                elif k == 'lamp': mood['lamps'].append((A3(a[0]), HEX(a[1]) * float(a[2]), float(a[3])))
                elif k == 'haze': mood['haze'] = (a[0], float(a[1]), float(a[2]))
                elif k == 'ground': mood['ground'] = a[0]
                else: mood[k] = float(a[0])
            elif k == 'put':
                g = group
                if 'as' in kv: g = kv['as']; s.groups[g] = dict(pivot=None, ax='z', sway=None)
                R = roty(float(kv.get('turn', 0))) @ (rotax(float(kv['tilt'].split(',')[0]), kv['tilt'].split(',')[1]) if 'tilt' in kv else np.eye(3)); f2 = -1 if 'mirror' in kv else 1; O = at(A3(a[1]))
                if 'swing' in kv: v = kv['swing'].split(','); g = g or f'_{len(s.groups)}'; s.groups[g] = dict(pivot=O + M @ R @ np.array([float(q) for q in v[:3]]), ax=v[3], sway=[float(q) for q in kv['sway'].split(',')] if 'sway' in kv else None)
                ov = dict(over, **({'only': kv['only']} if 'only' in kv else {})); s.read(s.defs[a[0]], M @ R, O, dict(sub, **{q: sub.get(v, v) for q, v in kv.items() if q in s.colors}), g, ov, flip * f2)
            elif k in ('box', 'can', 'card'):
                mood = None; kv = dict(over, **kv); cur = Solid(k, a[0], kv); cur.group = group; cur.ink = float(kv.get('ink', s.ink[1])); face = None
                if k == 'box':
                    X, Y, Z = (A3(v) for v in a[1:4]); lo, hi = np.array([X[0], Y[0], Z[0]]), np.array([X[1], Y[1], Z[1]]); S = hi - lo; mid = (lo + hi) / 2; R = roty(float(kv.get('turn', 0))); cur.color = s.c(a[4], sub)
                    if flip < 0: lo = np.array([-hi[0], lo[1], lo[2]]); hi = lo + S; mid = (lo + hi) / 2
                    W = lambda p: T + M @ (mid + R @ (np.asarray(p, float) * S + lo - mid)); G = M @ R
                    cur.P = np.array([W((x, y, z)) for x in (0, 1) for y in (0, 1) for z in (0, 1)])
                    for n, (o, u, v, e) in SIDES.items(): cur.faces.append(Face(W(o), G @ np.array(u, float), G @ np.array(v, float), S['xyz'.index(e[0])], S['xyz'.index(e[1])], cur.color, n))
                elif k == 'can':
                    cur.color = s.c(a[4], sub); cur.r, cur.h = float(a[2]), float(a[3]); cur.r2 = float(kv.get('top', cur.r)); ax = kv.get('axis', 'y'); cur.O = at(A3(a[1])); B = {'y': ((0, 0, 1), (1, 0, 0), (0, 1, 0)), 'z': ((0, -1, 0), (1, 0, 0), (0, 0, 1)), 'x': ((0, 0, 1), (0, -1, 0), (1, 0, 0))}[ax]; cur.B, cur.C, cur.axis = (M @ (np.array(v, float) * ((flip if ax == 'x' else 1), 1, 1)) for v in B)
                    top, bot = cur.O + cur.axis * cur.h, cur.O; V = M @ np.array({'y': (0, 0, -1), 'z': (0, 1, 0), 'x': (0, 1, 0)}[ax], float); U = np.cross(V, cur.axis)
                    for n, o, r, u in (('top', top, cur.r2, U), ('bottom', bot, cur.r, -U)): f = Face(o - u * r - V * r, u, V, 2 * r, 2 * r, cur.color, n); f.round = True; cur.faces.append(f)
                else:
                    w, h = A3(a[2]); cur.turn = kv.get('turn', '0'); tr = 0 if cur.turn == 'cam' else float(cur.turn); U = M @ roty(tr) @ np.array([1., 0, 0]); O = at(A3(a[1])); cur.at = O; cur.color = '-'; f = Face(O - U * w / 2, U, (0, 1, 0), w, h, '-', 'card'); cur.faces = [f]; cur.P = f.world(f.outline()); face = f
                s.solids.append(cur)
            elif k == 'wire':
                P = np.array([at(A3(v)) for v in d.split()]); Q = np.stack([spline(P[:, [0, i]], False, 10)[:, 1] if len(P) > 2 else np.linspace(P[0, i], P[-1, i], 12) for i in (0, 1, 2)], 1); Q[:, 0] = spline(P[:, [1, 0]], False, 10)[:, 1] if len(P) > 2 else Q[:, 0]
                for i in range(0, len(Q) - 1, 5): w = Solid('wire', a[0], dict(over, **kv)); w.P = Q[i:i + 6]; w.color = s.c(a[2], sub); w.w = float(a[1]); w.group = group; s.solids.append(w)
            elif k == 'tufts':
                x, z = A3(a[3]), A3(a[4]); R = random.Random(a[0]); n = int(a[2]); rows = {}
                for _ in range(n): p = at((R.uniform(*x), float(kv.get('y', 0)), R.uniform(*z))); rows.setdefault(round(p[2]), []).append((p, float(a[5]) * R.uniform(.5, 1.2), R.uniform(-.3, .3), R.random()))
                for r in rows.values(): w = Solid('tufts', a[0], dict(over, **kv)); w.blades = r; w.P = np.array([b[0] for b in r] + [b[0] + (0, b[1], 0) for b in r]); w.color = s.c(a[1], sub); s.solids.append(w)
            elif k == 'beam': s.beams.append(dict(P=[at(A3(v)) for v in a[1:4]], len=float(a[4]), a=float(a[5]), only=kv.get('only', '').split(',') if 'only' in kv else None))
            elif k == 'face':
                face = next(f for f in cur.faces if f.name == ({'left': 'right', 'right': 'left'}.get(a[0], a[0]) if flip < 0 and cur.kind == 'box' else a[0])); face.art = []
                if len(a) > 1: face.color = s.c(a[1], sub)
                if kv.get('glow'): face.glow = True
            elif k == 'band': r = [float(v) for v in a[2].split(',')] if len(a) > 2 else [-180, 180]; cur.bands.append((*A3(a[0]), s.c(a[1], sub), *r))
            elif k in ART:
                a = [s.c(v, sub) if v in s.colors or v in sub else v for v in a]; kv = {q: s.c(v, sub) if q == 'color' else v for q, v in kv.items()}; face.art.append((k, a, kv, d.strip()))
            else: raise ValueError(f'{s.fn}: what is "{raw}"')

# ---------------------------------------------------------------- the camera
class Cam:
    """Any camera. The scenes' old one (x, y, width of the picture) is this standing D away and looking straight ahead."""
    def __init__(s, W, H, E, right, up, fwd, F, shift=(0, 0)): s.W, s.H, s.E, s.right, s.up, s.fwd, s.F, s.shift = W, H, np.asarray(E, float), right, up, fwd, F, shift; s.K = np.stack([right * F + fwd * (W / 2 + shift[0]), -up * F + fwd * (H / 2 + shift[1]), fwd])
    @classmethod
    def flat(k, W, H, x, y, w, D=46): Z = W / w; return k(W, H, (x, EYE, D), np.array([1., 0, 0]), np.array([0., 1, 0]), np.array([0., 0, -1]), D * Z, (0, -Z * (EYE + y)))
    @classmethod
    def look(k, W, H, ex, ey, ez, tx, ty, tz, w, tilt=0):
        E, T = np.array([ex, ey, ez], float), np.array([tx, ty, tz], float); d = T - E; flat = unit(d * (1, tilt, 1)); right = unit(np.cross(flat, (0, 1, 0))); up = np.cross(right, flat); D = float(d @ flat); F = W * D / w
        return k(W, H, E, right, up, flat, F, (0, F * float(d @ up) / D))                 # untilted, the lens slides instead of the camera leaning: uprights stay upright, as on a drawn layout
    def depth(s, P): return (np.asarray(P, float) - s.E) @ s.fwd
    def __call__(s, P): q = (np.asarray(P, float) - s.E) @ s.K.T; w = np.maximum(q[..., 2:], .05); return q[..., :2] / w
    def plane(s, f): m = np.stack([s.K @ f.U, s.K @ f.V, s.K @ (f.O - s.E)], 1); return m
    def scale(s, p): return s.F / max(.05, float(s.depth(p)))
    def yaw(s): return math.degrees(math.atan2(s.fwd[0], -s.fwd[2]))
def matrix(m): m = m / (abs(m[2, 2]) or 1); return skia.Matrix.MakeAll(*[float(v) for v in m.ravel()])
def shot_cam(shot, f):
    W, H = shot['size']; q = next(c for c in reversed(shot['cuts']) if c['from'] <= f); K = q.get('view') or q['cam']; T = [k[0] for k in K]; g = min(max(f, T[0]), T[-1]); j = max(i for i in range(len(T)) if T[i] <= g); v = list(K[j][1:])
    if j < len(K) - 1: u = EASE['inout']((g - T[j]) / (T[j + 1] - T[j])); v = [a + (b - a) * u for a, b in zip(v, K[j + 1][1:])]
    return q, v

def camera(shot, f, P={}):
    """The camera of a frame. P: where the actors are, for a camera that follows one. Returns camera, cut, its numbers, picture width."""
    W, H = shot['size']; q, v = shot_cam(shot, f); dx = dy = 0
    for a, amt, n in shot.get('shake', []):
        if 0 <= f - a < n: h = amt * (1 - (f - a) / n) ** 2; dx += h * math.sin((f - a) * 2.9); dy += h * math.cos((f - a) * 3.7)
    fx = P[q['follow']]['x'] if q.get('follow') in P else 0
    if 'view' in q: return Cam.look(W, H, v[0] + fx + dx, v[1] + dy, v[2], v[3] + fx + dx, v[4] + dy, v[5], v[6], q.get('tilt', 0)), q, v[6]
    return Cam.flat(W, H, v[0] + fx + dx, v[1] + dy, v[2], q.get('near', shot.get('near', 46))), q, v[2]

# ---------------------------------------------------------------- light, solved once
def fib(n): i = np.arange(n) + .5; ph = math.pi * (1 + 5 ** .5) * i; z = 1 - 2 * i / n; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(ph), z, r * np.sin(ph)], 1)
DIRS = fib(80)
class Light:
    """What reaches a point: the key with its hard shadows, sky and bounce through whatever is open, and the soft lamps."""
    def __init__(s, st, mood):
        s.m = st.moods[mood]; s.key = s.m['key']; q = [b for b in st.solids if b.kind in ('box', 'can') and here(b, mood) and b.kv.get('cast') != '0' and not b.kv.get('glow')]; s.block = [b for b in q if min(b.bounds()[1] - b.bounds()[0]) > .02 or max(b.bounds()[1] - b.bounds()[0]) > 1.5]; s.lo = np.array([b.bounds()[0] for b in s.block]); s.hi = np.array([b.bounds()[1] for b in s.block]); s.id = {b.i: k for k, b in enumerate(s.block)}
        s.cast = [(b, b.points()) for b in q] + [(b, b.faces[0].world(r)) for b in st.solids if b.kind == 'card' and here(b, mood) and b.kv.get('cast') != '0' and not b.kv.get('glow') for r in cardline(b)]
        s.top, s.hor, s.pw = HEX(s.m['sky'][0]), HEX(s.m['sky'][1]), s.m['sky'][2]; s.gr = HEX(s.m['ground']); s.fill = HEX(s.m['fill'][0]) * s.m['fill'][1]; s.tint = np.array([HEX(b.color) if b.color != '-' else np.ones(3) * .5 for b in s.block])
    def hits(s, P, D, own=None, far=1e9):
        """For rays P,D: how far to the first thing, and which."""
        if len(P) > 4000: r = [s.hits(P[i:i + 4000], D[i:i + 4000], own, far) for i in range(0, len(P), 4000)]; return np.concatenate([q[0] for q in r]), np.concatenate([q[1] for q in r])
        n, f = np.zeros((len(P), len(s.lo)), np.float32), np.full((len(P), len(s.lo)), 1e9, np.float32)
        for k in range(3):
            d = D[:, k]; inv = (1 / np.where(np.abs(d) < 1e-7, 1e-7, d)).astype(np.float32)[:, None]; p = P[:, k].astype(np.float32)[:, None]; a = (s.lo[:, k].astype(np.float32)[None] - p) * inv; b = (s.hi[:, k].astype(np.float32)[None] - p) * inv; np.maximum(n, np.minimum(a, b), out=n); np.minimum(f, np.maximum(a, b), out=f)
        t = np.where((f > n) & (f > 1e-4), n, np.float32(1e9))
        if own is not None and own in s.id: t[:, s.id[own]] = 1e9
        j = t.argmin(1); t = t[np.arange(len(P)), j]; return np.where(t < far, t, 1e9), j
    def toward(s, P):
        if s.key['w']: d = s.key['v'] - P; r = np.linalg.norm(d, axis=1, keepdims=True); return d / r, r[:, 0], 1 / (1 + (r / s.key['reach']) ** 2)
        return np.tile(s.key['v'], (len(P), 1)), np.full(len(P), 1e9), np.ones((len(P), 1))
    def soft(s, P, N, own=None, every=1):
        """Everything but the key. N None: a round thing like a head, lit from all about."""
        D = DIRS[::every]; n = len(P); out = np.zeros((n, 3)); W = np.maximum(0, D @ N.T).T if N is not None and N.ndim == 2 else np.tile(np.maximum(0, D @ N), (n, 1)) if N is not None else np.full((n, len(D)), .5)
        PP = np.repeat(P, len(D), 0); DD = np.tile(D, (n, 1)); t, j = s.hits(PP, DD, own); up = DD[:, 1:2]; sky = np.where(up > 0, s.hor + (s.top - s.hor) * np.clip(up * 1.6, 0, 1), s.gr * .55) * s.pw; L = sky; miss = t > 1e8
        L = np.where(miss[:, None], sky, 0); hit = ~miss
        if s.key and hit.any():                                                          # light that has already bounced once off something in the sun
            Q = PP[hit] + DD[hit] * (t[hit] - .03)[:, None]; dk, far, fall = s.toward(Q); t2, _ = s.hits(Q, dk); L[hit] = s.tint[j[hit]] * s.key['color'] * .55 * fall * (t2 > far - .2)[:, None] + s.tint[j[hit]] * s.fill * .8
        w = W.reshape(n, len(D), 1); out = (L.reshape(n, len(D), 3) * w).sum(1) / np.maximum(W.sum(1), 1e-6)[:, None] + s.fill
        for p, c, r in s.m['lamps']:
            d = p - P; e = np.linalg.norm(d, axis=1, keepdims=True); t, _ = s.hits(P, d / e, own, 1e8); k = np.maximum(0, (d / e * N).sum(1, keepdims=True)) if N is not None else .7; out += c * k / (1 + (e / r) ** 2) * (t[:, None] > e - .6)
        return out
    def shadow(s, f, own=None, cam=None):
        """The outline, on a face, of everything that stands between it and the key."""
        k = s.key; O, N = f.O, f.N; hs = float((k['v'] - O) @ N) if k['w'] else float(k['v'] @ N)
        if hs <= .02: return None
        B = Polygon(f.outline()); out = []; area = B.bounds
        for b, P in s.cast:
            if b.i == own: continue
            q = drop(f, P, k, b.kind != 'card')
            if q is not None and q.intersects(B): out.append(q)
        return shapely.intersection(B, shapely.unary_union(out)) if out else Polygon()
def drop(f, P, k, hull=True):
    """A body's shadow on the plane of a face."""
    d = (P - f.O) @ f.N; e = .015; hs = float((k['v'] - f.O) @ f.N) if k['w'] else 1e9
    if d.max() < e: return None
    if hull:
        U = P[d >= e]; W = P[d < e]
        if len(W): du, dw = d[d >= e], d[d < e]; r = ((du[:, None] - e) / (du[:, None] - dw[None]))[..., None]; X = (U[:, None] + (W[None] - U[:, None]) * r).reshape(-1, 3); P = np.vstack([U, X])
        else: P = U
    else: P = P + f.N * np.maximum(0, e - d)[:, None]
    if k['w']:
        d = (P - f.O) @ f.N; ok = d < hs * .97
        if not ok.all():
            if not hull or not ok.any(): return None
            P = P[ok]; d = d[ok]
        Q = k['v'] + (P - k['v']) * (hs / (hs - d))[:, None]
    else: Q = P - k['v'] * (((P - f.O) @ f.N) / float(k['v'] @ f.N))[:, None]
    q = np.clip(f.uv(Q), -400, 400)
    if len(q) < 3: return None
    g = MultiPoint(q).convex_hull if hull else Polygon(q).buffer(0); return g if g.area > 1e-5 else None
def cardline(b):
    f = b.faces[0]; big = [r for r in b.faces[0].art if r[0] in ('shape', 'leaves', 'oval', 'rect')]; out = []
    for k, a, kv, d in big:
        if k == 'shape': out += [Polygon(curve(*parse(x.strip())) + (f.w / 2, 0)).buffer(0) for x in d.split('|')]
        elif k in ('leaves', 'oval'): x, y = A3(a[0 if k == 'leaves' else 1]); rx, ry = A3(a[1 if k == 'leaves' else 2]); t = np.linspace(0, 6.283, 30); out.append(Polygon(lobes(random.Random(f'{x}{y}'), f.w / 2 + x, y, rx, ry, int(kv.get('n', 11))) if k == 'leaves' else np.stack([f.w / 2 + x + rx * np.cos(t), y + ry * np.sin(t)], 1)).buffer(0))
        else: x0, y0 = A3(a[1]); x1, y1 = A3(a[2]); out.append(shapely.box(x0 + f.w / 2, y0, x1 + f.w / 2, y1))
    g = shapely.unary_union(out) if out else Polygon(f.outline()); return [np.array(q.simplify(.015).exterior.coords) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .01]
here = lambda b, mood: b.only is None or mood in b.only
def bake_face(a):
    s, b, f = a; nx, ny = (int(clamp(math.ceil(v / g), 2, 26)) for v, g in ((f.w, max(.7, f.w / 26)), (f.h, max(.7, f.h / 26)))); u, v = np.meshgrid((np.arange(nx) + .5) / nx * f.w, (np.arange(ny) + .5) / ny * f.h); N = f.N if b.kind != 'card' else unit(np.array([0, .35, 0]) + f.N)
    P = f.world(np.stack([u.ravel(), v.ravel()], 1)) + f.N * .04; A = s.soft(P, N, b.i).reshape(ny, nx, 3); sun = dark = None
    if s.key and (b.kind != 'card' or True):
        g = f
        if b.kind == 'card' and not s.key['w'] and s.key['v'] @ f.N < .05: g = None        # a drawing lit from behind is in its own shade
        if g is not None and (sh := s.shadow(g, b.i)) is not None and sh.area < f.w * f.h * .995:
            dk, far, fall = s.toward(P); c = np.maximum(0, dk @ f.N) if b.kind != 'card' else np.full(len(P), .7); sun = (s.key['color'] * (.35 + .65 * c[:, None]) * fall).reshape(ny, nx, 3); dark = sh
    return A, sun, dark
def bake_can(s, b):
    t = np.linspace(-math.pi, math.pi, 24, endpoint=False); N = np.cos(t)[:, None] * b.B + np.sin(t)[:, None] * b.C; P = b.O + b.axis * b.h * .55 + N * ((b.r + b.r2) / 2 + .05); A = s.soft(P, N, b.i); L = np.zeros((24, 3))
    if s.key: dk, far, fall = s.toward(P); c = (dk * N).sum(1); tt, _ = s.hits(P, dk, b.i); L = np.where(((c > .05) & (tt > far - .3))[:, None], s.key['color'] * (.35 + .65 * np.maximum(c, 0))[:, None] * fall, 0)
    return A, L
def bake(fn, mood):
    """Solves a mood once and keeps it."""
    import inspect; st = Set(fn); H = hashlib.md5(''.join(inspect.getsource(q) for q in (Light, drop, cardline, bake_face, bake_can, fib)).encode() + repr((mood, st.moods[mood])).encode())      # new art on a wall does not move the light
    for b in st.solids:
        if b.kind in ('box', 'can', 'card') and here(b, mood): H.update(np.round(b.points(), 4).tobytes()); H.update(repr((b.i, b.kind, b.color, b.kv.get('cast'), b.kv.get('glow'))).encode()); b.kind == 'card' and H.update(np.round(np.vstack(cardline(b)), 3).tobytes())
    h = H.hexdigest()[:12]; os.makedirs('.cache', exist_ok=True); out = f'.cache/place_{h}.pkl'
    if os.path.exists(out): return out
    from multiprocessing import get_context
    n = [b.i for b in st.solids if b.kind in ('box', 'can', 'card') and here(b, mood) and not b.kv.get('glow')]; big = sorted(n, key=lambda i: -sum(f.w * f.h for f in st.solids[i].faces))
    with get_context('spawn').Pool(min(7, os.cpu_count() or 4), _start, (fn, mood)) as p: R = dict(p.imap_unordered(_one, big, 3))
    tmp = f'{out}.{os.getpid()}'; pickle.dump(R, open(tmp, 'wb')); os.replace(tmp, out); return out
_G = {}
def _start(fn, mood): _G['st'] = Set(fn); _G['L'] = Light(_G['st'], mood)
def _one(i): b = _G['st'].solids[i]; L = _G['L']; return i, dict(faces=[bake_face((L, b, f)) if f.w * f.h > .004 else None for f in b.faces], side=bake_can(L, b) if b.kind == 'can' else None)

# ---------------------------------------------------------------- drawing by hand
def image(A): a = np.clip(A, 0, 1); a = np.dstack([(a * 255).astype(np.uint8), np.full(a.shape[:2], 255, np.uint8)]); return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)
@functools.lru_cache(None)
def pigment():
    """Two tiles of brushwork: broad pools of paint and the drag of a dry brush."""
    r = np.random.default_rng(7); n = 512; f = np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]; F = np.fft.fft2(r.standard_normal((n, n))); g = lambda a, b: (lambda q: (q - q.mean()) / q.std())(np.real(np.fft.ifft2(F * np.exp(-((f[0] * a) ** 2 + (f[1] * b) ** 2)))))
    q = .75 * g(170, 150) + .40 * g(48, 42) + .22 * g(16, 60) + .12 * g(3, 3); q = np.clip(q, -2.2, 2.2); mk = lambda a: skia.Image.fromarray(np.ascontiguousarray(np.dstack([np.zeros((n, n, 3), np.uint8), np.clip(a * 255, 0, 255).astype(np.uint8)])), colorType=skia.kRGBA_8888_ColorType)
    W = lambda a: skia.Image.fromarray(np.ascontiguousarray(np.dstack([np.repeat(np.clip(a * 255, 0, 255).astype(np.uint8)[..., None], 3, 2), np.clip(a * 255, 0, 255).astype(np.uint8)])), colorType=skia.kRGBA_8888_ColorType); return mk(np.maximum(0, -q) * .055), W(np.maximum(0, q) * .05)
def tile(im, k, dx=0, dy=0): m = skia.Matrix(); m.setScale(k, k); m.postTranslate(dx, dy); return im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, SM, m)
def rough(R, n, amp): t = np.linspace(0, 1, n); return amp * sum(math.pow(.6, k) * np.sin(2 * math.pi * (t * (1.1 + k * 1.7) + R.random())) for k in range(3))
def hand(c, a, b, w, color, R, over=0., al=1.):
    """A ruled line drawn without a ruler: it swells, wavers and runs a little past the corner. a, b on the picture."""
    d = b - a; L = float(np.hypot(*d))
    if L < 1.2 or w < .12: return
    d /= L; n = int(clamp(L / 45, 3, 26)); o = min(over, L * .06); a = a - d * o * R.uniform(0, 1); b = b + d * o * R.uniform(0, 1); t = np.linspace(0, 1, n); q = a + (b - a) * t[:, None] + np.stack([-d[1], d[0]])[None] * rough(R, n, min(w * .38, L * .006))[:, None]
    W = w * (.80 + .34 * rough(R, n, 1) * .6) * np.minimum(1, .62 + np.minimum(t, 1 - t) * 6); nn = np.array([-d[1], d[0]]); c.drawPath(poly(np.vstack([q + nn * W[:, None] / 2, (q - nn * W[:, None] / 2)[::-1]])), paint(color, al))
def lineof(color, base, k=.42): return tohex(mix(base, color, k)) if color != '-' else base
def blot(R, x, y, r, n=40, rag=.22): t = np.linspace(0, 2 * math.pi, n, endpoint=False); k = 1 + rag * sum(.6 ** i * np.sin(t * (2 + i * 2 + R.randint(0, 1)) + R.uniform(0, 6)) for i in range(4)); return np.stack([x + r * k * np.cos(t), y + r * k * np.sin(t)], 1)
def lobes(R, x, y, rx, ry, n):
    """The edge of a mass of leaves: round clumps of different sizes, meeting in creases."""
    a = np.sort(np.array([(i + R.uniform(-.25, .25)) / n for i in range(n)])) * 2 * math.pi; out = []
    for i in range(n):
        a0, a1 = a[i], a[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0); p, q = (np.array([x + rx * math.cos(v), y + ry * math.sin(v)]) for v in (a0, a1)); m = (p + q) / 2; r = np.linalg.norm(q - p) / 2; d = unit(m - (x, y)); s0 = math.atan2(*(p - m)[::-1]); s1 = math.atan2(*(q - m)[::-1]); s1 += 2 * math.pi if s1 < s0 else 0
        for v in np.linspace(s0, s1, 9)[:-1]: out.append(m + r * R.uniform(.98, 1.02) * np.array([math.cos(v), math.sin(v)]))
    return np.array(out)
def art(c, f, ln, W, H, seed, px):
    """Everything drawn on one side. px: how many pixels one unit is here, so tiny marks are left out when far off."""
    base = f.color if f.color != '-' else '888888'; stroke = lambda p, w, color, a=1: (lambda q: (q.setStyle(skia.Paint.kStroke_Style), q.setStrokeWidth(w), q.setStrokeJoin(skia.Paint.kRound_Join), q.setStrokeCap(skia.Paint.kRound_Cap), c.drawPath(p, q)))(paint(color, a))
    for i, (k, a, kv, d) in enumerate(f.art):
        R = random.Random(f'{seed}{i}{k}'); al = float(kv.get('a', 1)); bl = float(kv.get('blur', 0)); w = float(kv.get('ink', 0)); lc = kv.get('color')
        if k == 'shape':
            p = skia.Path()
            for x in d.split('|'): p.addPath(poly(curve(*parse(x.strip()))))
            if a[0] != '-': c.drawPath(p, paint(a[0], al, bl))
            w and stroke(p, w, lc or lineof(a[0], ln))
        elif k == 'rect':
            (x0, y0), (x1, y1) = A3(a[1]), A3(a[2]); r = float(kv.get('r', 0)); j = min(.02, abs(x1 - x0) * .02); c.save()
            if 'rot' in kv: c.rotate(float(kv['rot']), (x0 + x1) / 2, (y0 + y1) / 2)
            if r: p = skia.Path(); p.addRoundRect(skia.Rect.MakeLTRB(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), r, r)
            else: p = poly([(x + R.uniform(-j, j), y + R.uniform(-j, j)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            if a[0] != '-': c.drawPath(p, paint(a[0], al, bl))
            w and stroke(p, w, lc or lineof(a[0], ln)); c.restore()
        elif k == 'oval':
            (x, y), (rx, ry) = A3(a[1]), A3(a[2]); q = skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry); p = skia.Path(); p.addOval(q)
            if a[0] != '-': c.drawPath(p, paint(a[0], al, bl))
            w and stroke(p, w, lc or lineof(a[0], ln))
        elif k == 'line': q = float(kv.get('taper', .2)); [pressure(c, curve(*parse(x.strip()), False), float(a[0]), lc or lineof(base, ln), al, (q, q), .4, dense=True) for x in d.split('|') if float(a[0]) * px > .25]
        elif k == 'text':
            z = float(a[0]); x, y = A3(a[2])
            if z * px < 2.5: continue
            t = skia.Font(skia.Typeface(FONTS.get(kv.get('font', 'block'), 'Futura'), skia.FontStyle.Bold()), 64); m = t.measureText(d); sx = float(kv['w']) / m if 'w' in kv else z / 64; c.save(); c.translate(x, y); c.rotate(float(kv.get('rot', 0))); c.scale(sx, -z / 64); c.drawString(d, -m / 2, 22, t, paint(a[1], al)); c.restore()
        elif k == 'boards':
            g = float(a[0]); v = kv.get('dir', 'h') == 'v'; A, B = (W, H) if v else (H, W); amp = float(kv.get('vary', .10)); gap = float(kv.get('gap', .03)); x = 0; c.save(); v and c.concat(skia.Matrix.MakeAll(0, 1, 0, 1, 0, 0, 0, 0, 1))
            while x < A - 1e-3:
                e = min(A, x + g * R.uniform(.97, 1.03)); s0 = 0; cut = R.uniform(.3, .9) * B if B > 7 and 'long' not in kv else B
                for s1 in ([cut, B] if cut < B else [B]):
                    t = R.uniform(-1, 1) * amp; q = mix(base, '#1c1016' if t < 0 else '#fff2d8', abs(t)); c.drawRect(skia.Rect.MakeLTRB(s0, x, s1, e), paint(q))
                    if g * px > 5:
                        for _ in range(int(clamp((s1 - s0) * .8, 1, 9))): y = R.uniform(x + g * .12, e - g * .12); z = R.uniform(s0, s1); l = R.uniform(.6, 2.6); pressure(c, np.array([[z, y], [min(s1, z + l / 2), y + R.uniform(-.05, .05) * g], [min(s1, z + l), y + R.uniform(-.06, .06) * g]]), .035 * min(1.4, g), mix(q, '#1c1016', .30), .75, (.4, .5))
                        if R.random() < .22: z = R.uniform(s0, s1); y = (x + e) / 2; [stroke_oval(c, z, y, g * r, g * r * .55, .025, mix(q, '#1c1016', .42)) for r in (.10, .20)]
                        if kv.get('nails'): [c.drawCircle(z, y, .035, paint(mix(q, '#1c1016', .6))) for z in (s0 + .15, s1 - .15) for y in (x + g * .25, e - g * .25)]
                    if s1 < B: pressure(c, np.array([[s1, x], [s1, (x + e) / 2], [s1, e]]), gap, mix(base, '#1c1016', .6), .9, (0, 0))
                    s0 = s1
                if e < A - .01: y = np.linspace(0, B, 12); pressure(c, np.stack([y, e + rough(R, 12, .012)], 1), gap * R.uniform(.7, 1.4), mix(base, '#1c1016', .58), .95, (0, 0)); pressure(c, np.stack([y, e + gap * .9 + rough(R, 12, .010)], 1), gap * .7, mix(base, '#fff2d8', .35), .5, (.1, .2))
                x = e
            c.restore()
        elif k == 'siding':                                                               # lapped boards: a lit lip, and the shadow it throws on the board below
            g = float(a[0])
            for y in np.arange(g, H + g, g):
                q = np.linspace(0, W, max(4, int(W / 3))); e = rough(R, len(q), .018); c.drawRect(skia.Rect.MakeLTRB(0, y - g, W, y), paint(mix(base, '#6a4a2a' if R.random() < .5 else '#fffbe8', R.uniform(0, .07)))); c.drawPath(poly(np.vstack([np.stack([q, y - g * .0 + e], 1), np.stack([q, y - g * .16 + e], 1)[::-1]])), paint(mix(base, '#5a3a4a', .38), .60)); pressure(c, np.stack([q, y + e], 1), .035, lineof(base, ln, .35), .9, (0, 0)); pressure(c, np.stack([q, y + .05 + e], 1), .04, mix(base, '#ffffff', .55), .55, (0, 0))
                if g * px > 9:
                    for _ in range(int(W / 7) + 1): x = R.uniform(0, W); pressure(c, np.array([[x, y - g], [x + .01, y - g / 2], [x, y]]), .025, lineof(base, ln, .35), .7, (0, 0))
        elif k == 'bricks':
            bw, bh = float(a[0]), float(a[1]); o = 0
            for y in np.arange(0, H, bh):
                o = .5 - o
                for x in np.arange(-o * bw, W, bw): q = blot(R, 0, 0, 1, 4, 0) * 0; c.drawPath(poly([(x + .05 + R.uniform(-.02, .02), y + .05), (x + bw - .05, y + .05 + R.uniform(-.02, .02)), (x + bw - .05 + R.uniform(-.02, .02), y + bh - .05), (x + .05, y + bh - .05)]), paint(mix(a[2] if len(a) > 2 else base, '#2a1420' if R.random() < .5 else '#ffd9b0', R.uniform(0, .20))))
        elif k == 'pegs':
            g = float(a[0])
            if g * px > 6: [c.drawCircle(x, y, .055, paint(mix(base, '#1c1016', .55), .9)) for x in np.arange(g * .6, W, g) for y in np.arange(g * .6, H, g)]
        elif k == 'studs':                                                                # bare framing, with the bays behind it in shade
            g, sw = float(a[0]), float(a[1]); st = a[2]
            for x in np.arange(0, W + .01, g):
                x = min(x, W - sw); t = R.uniform(-.08, .08); q = mix(st, '#1c1016' if t < 0 else '#fff2d8', abs(t)); c.drawRect(skia.Rect.MakeLTRB(x + sw, 0, x + sw + .30, H), paint('#1c1026', .30)); c.drawRect(skia.Rect.MakeLTRB(x, 0, x + sw, H), paint(q)); stroke(poly([(x, 0), (x, H)], False), .045, lineof(st, ln)); stroke(poly([(x + sw, 0), (x + sw, H)], False), .06, lineof(st, ln)); pressure(c, np.array([[x + sw * .2, 0], [x + sw * .2, H / 2], [x + sw * .2, H]]), .05, mix(q, '#fff2d8', .5), .6, (.1, .1))
                [pressure(c, np.array([[x + sw * u, y], [x + sw * (u + .05), y + .7], [x + sw * u, y + 1.5]]), .03, mix(q, '#1c1016', .35), .7, (.4, .4)) for u, y in ((R.uniform(.3, .8), R.uniform(0, H - 1.5)) for _ in range(4))]
        elif k == 'stain':
            x, y = A3(a[0]); r = float(a[1]); A = float(a[3]); c.save(); c.translate(x, y); c.scale(1, float(kv.get('sq', 1))); P = blot(R, 0, 0, r); c.drawPath(poly(spline(P, True, 4)), paint(a[2], A * .75, r * .03)); c.drawPath(poly(spline(blot(R, r * .08, -r * .05, r * .62), True, 4)), paint(a[2], A * .6, r * .05)); stroke(poly(spline(P, True, 4)), r * .035, a[2], A * .7); [c.drawPath(poly(blot(R, r * math.cos(t) * q, r * math.sin(t) * q, r * R.uniform(.03, .10), 10)), paint(a[2], A)) for t, q in ((R.uniform(0, 6.28), R.uniform(1.1, 1.6)) for _ in range(5))]; c.restore()
        elif k == 'crack':
            p, q = A3(a[0]), A3(a[1]); n = int(np.linalg.norm(q - p) / .5) + 3; t = np.linspace(0, 1, n)[:, None]; d_ = unit(q - p); nn = np.array([-d_[1], d_[0]]); e = np.array([R.uniform(-1, 1) for _ in range(n)]) * .22; P = p + (q - p) * t + nn * e[:, None]; W_ = float(kv.get('w', .05)); [pressure(c, P[max(0, m - 1):m + 2] if 0 else P[m:m + 2], W_ * R.uniform(.5, 1.3), mix(base, '#1c1016', .62), .9, (0, 0), n=2) for m in range(n - 1)]; c.save(); c.translate(.03, -.04); [pressure(c, P[m:m + 2], W_ * .6, mix(base, '#ffffff', .4), .5, (0, 0), n=2) for m in range(n - 1)]; c.restore()
            for m in range(1, n - 1, 2): g = P[m] + (nn * R.choice((-1, 1)) + d_ * .6) * R.uniform(.3, .9); pressure(c, np.array([P[m], (P[m] + g) / 2 + nn * .06, g]), W_ * .7, mix(base, '#1c1016', .55), .8, (0, .8))
        elif k == 'drips':
            x0, x1 = A3(a[0]); y = float(a[1])
            for _ in range(int(a[2])): x = R.uniform(x0, x1); l = R.uniform(.5, 2.4); u = R.uniform(.05, .16); c.drawPath(poly([(x - u, y), (x + u, y), (x + u * .4, y - l * .7), (x, y - l), (x - u * .5, y - l * .6)]), paint(a[3], al * R.uniform(.12, .32), .04))
        elif k == 'scuffs':
            for _ in range(int(a[0])): x, y, t, l = R.uniform(0, W), R.uniform(0, H), R.uniform(-.5, .5) + R.choice((0, 0, 1.4)), R.uniform(.15, .9); pressure(c, np.array([[x, y], [x + l * .5 * math.cos(t), y + l * .5 * math.sin(t) + .03], [x + l * math.cos(t), y + l * math.sin(t)]]), R.uniform(.02, .055), a[1], float(a[2]) * R.uniform(.4, 1), (.4, .6))
        elif k == 'patches': [c.drawPath(poly(spline(blot(R, R.uniform(0, W), R.uniform(0, H), float(a[3]) * R.uniform(.4, 1.2), 18, .35), True, 4)), paint(a[1], float(a[2]) * R.uniform(.4, 1), .08 * float(a[3]))) for _ in range(int(a[0]))]
        elif k == 'weave':
            g = float(a[0])
            if g * px > 2.2: P1 = skia.Path(); P2 = skia.Path(); [(P1.moveTo(x, 0), P1.lineTo(x + H, H), P2.moveTo(x + H, 0), P2.lineTo(x, H)) for x in np.arange(-H, W, g)]; stroke(P1, g * .28, a[1], .8); stroke(P2, g * .28, a[2], .7)
        elif k == 'cloud':
            (x, y), (rx, ry) = A3(a[0]), A3(a[1]); P = lobes(R, x, y, rx, ry, 9); P[:, 1] = np.maximum(P[:, 1], y - ry * .35); p = poly(P); c.drawPath(p, paint(a[2], al)); c.save(); c.clipPath(p, True); c.drawPath(poly(lobes(R, x - rx * .10, y - ry * .55, rx * 1.05, ry * .75, 10)), paint(a[3], al)); c.restore()
        elif k == 'leaves':
            (x, y), (rx, ry) = A3(a[0]), A3(a[1]); n = int(kv.get('n', 11)); P = lobes(R, x, y, rx, ry, n); p = poly(P); c.drawPath(p, paint(a[2])); c.save(); c.clipPath(p, True); dk, lt = mix(a[2], '#12304a', .42), mix(a[2], '#f6f08a', .30); r = min(rx, ry)
            c.drawPath(poly(lobes(R, x + rx * .22, y - ry * .62, rx * 1.05, ry * .72, n)), paint(dk)); [c.drawPath(poly(lobes(R, x + rx * R.uniform(-.7, .6), y + ry * R.uniform(-.35, .45), rx * R.uniform(.20, .34), ry * R.uniform(.14, .24), 6)), paint(dk, .55)) for _ in range(5)]
            [c.drawPath(poly(lobes(R, x + rx * u, y + ry * v, rx * q, ry * q * .72, 7)), paint(lt)) for u, v, q in ((-.40, .52, .34), (.22, .66, .26), (-.72, .08, .20), (.05, .20, .20))]
            if r * px > 26:
                for _ in range(int(clamp(rx * ry * 16, 14, 70))): t, q = R.uniform(0, 6.28), math.sqrt(R.random()) * .92; u, v = x + rx * q * math.cos(t), y + ry * q * math.sin(t); z = r * R.uniform(.045, .085); g = R.uniform(-2.4, -.4); pressure(c, np.array([[u - z, v], [u, v + z * .8], [u + z, v - z * .2]]), z * .34, mix(a[2], '#0d2238', .60) if v < y + ry * .3 else mix(lt, '#ffffff', .2), .75, (.5, .5))
            c.restore(); w and stroke(p, w, lineof(a[2], ln, .30))
def stroke_oval(c, x, y, rx, ry, w, color): q = paint(color, .8); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w); c.drawOval(skia.Rect.MakeLTRB(float(x - rx * 2.2), float(y - ry), float(x + rx * 2.2), float(y + ry)), q)
def geopath(g):
    p = skia.Path()
    for q in getattr(g, 'geoms', [g]):
        if q.geom_type != 'Polygon' or q.is_empty: continue
        for r in [q.exterior, *q.interiors]: p.addPath(poly(np.array(r.coords)))
    p.setFillType(skia.PathFillType.kEvenOdd); return p

class Painter:
    """Draws one mood of a set through any camera, with the cast standing in it."""
    def __init__(s, fn, mood=None, baked=None):
        s.st = Set(fn); s.mood = mood or next(iter(s.st.moods)); s.L = Light(s.st, s.mood); s.m = s.L.m; R = pickle.load(open(baked or bake(fn, s.mood), 'rb')); s.solids = [b for b in s.st.solids if here(b, s.mood)]; ln = s.st.ink[0]; s.pic = {}
        for b in s.solids:
            b.line = ln; r = R.get(b.i)
            if not r: continue
            b.side = r['side']
            for f, q in zip(b.faces, r['faces']):
                if q is None: continue
                A, sun, dark = q; f.lit = A if sun is None else A + sun; f.T = image(f.lit); f.sun = sun is not None
                if f.sun: f.ratio = np.clip(A / np.maximum(f.lit, 1e-3), 0, 1); f.R = image(f.ratio); f.dark = geopath(dark); f.free = shapely.difference(Polygon(f.outline()), dark)
        s.boxes = {}
    def swing(s, b, f, moves):
        """A lamp sways, a cymbal rings: the frame's turn of a hanging or knocked object about its pivot."""
        g = s.st.groups.get(b.group)
        if not g or g['pivot'] is None: return None
        a = g['sway'][0] * math.sin(2 * math.pi * f / g['sway'][1]) if g['sway'] else 0
        for m in moves.get(b.group, []):
            t = f - m['f']
            if t >= 0: a += m.get('amp', 6) * math.exp(-t * m.get('damp', .06)) * math.sin(t * m.get('speed', .9))
        return (g['pivot'], rotax(a, g['ax'])) if abs(a) > .02 else None
    def order(s, B, E, cam=None):
        """Back to front. Two boxes apart along some axis can only hide one another one way round."""
        lo, hi = np.array([b[0] for b in B]), np.array([b[1] for b in B]); n = len(B); e = 1e-3; F = np.zeros((n, n), bool); G = np.zeros((n, n), bool); apart = np.zeros((n, n), bool)
        for k in range(3):
            left = hi[:, None, k] <= lo[None, :, k] + e; apart |= left; F |= left & (E[k] <= lo[None, :, k] + e); G |= left & (E[k] >= hi[:, None, k] - e)
        front = F | G.T; apart |= apart.T                                                # front[i, j]: i can only be in front of j
        idx = np.arange(n); tie = ~apart & (idx[:, None] > idx[None]); front = (front & ~front.T) | tie; low = (hi[:, 1] <= .02) & (E[1] > .02); front[low] = False; front[:, low] = True; front[np.ix_(low, low)] = np.triu(np.ones((low.sum(),) * 2, bool), 1).T; front &= s.meet(lo, hi, cam);        # ground first
        d = np.linalg.norm(np.clip(E, lo, hi) - E, axis=1); done = np.zeros(n, bool); out = []
        while len(out) < n:
            ok = np.where(~done & (front.sum(1) == 0))[0]
            if len(ok): j = ok[np.argmax(d[ok])]; done[j] = True; front[:, j] = False; out.append(int(j)); continue
            j = int(np.where(~done)[0][0]); seen = []                                      # a ring: each hides a bit of the next, all the way round
            while j not in seen: seen.append(j); j = int(np.where(front[j])[0][0])
            ring = seen[seen.index(j):]; E2 = list(zip(ring, ring[1:] + ring[:1])); weak = [e for e in E2 if tie[e]] or [max(E2, key=lambda e: d[e[0]] - d[e[1]])]; front[weak[0]] = False
        return out
    def meet(s, lo, hi, cam):
        """Which of these overlap in the picture; the rest need no order."""
        P = np.stack([np.stack([(lo, hi)[x][:, 0], (lo, hi)[y][:, 1], (lo, hi)[z][:, 2]], 1) for x in (0, 1) for y in (0, 1) for z in (0, 1)], 1); q = cam(P); near = cam.depth(P).min(1) < .1; a, b = q.min(1) - 2, q.max(1) + 2; a[near] = -1e9; b[near] = 1e9
        return ((a[:, None] < b[None]) & (b[:, None] > a[None])).all(2)
    def draw(s, c, cam, f=0, cast=(), moves={}, blur=0, extra=(), focus=None):
        """cast: dicts with lo, hi (their box), draw(canvas), and shade(face) for the shadow they throw."""
        W, H = cam.W, cam.H; s.cam = cam; s.cast = cast; s.sky(c, cam, f); items = []
        for b in list(s.solids) + list(extra):
            sw = s.swing(b, f, moves) if s.st.groups else None; q = b
            if b.kind == 'card' and b.turn == 'cam':
                g = b.faces[0]; U = cam.right * (1, 0, 1); U = unit(U); q = shallow(b); h = Face(b.at - U * g.w / 2, U, (0, 1, 0), g.w, g.h, '-', 'card'); h.__dict__.update({k: v for k, v in g.__dict__.items() if k not in 'O U V N'.split()}); q.faces = [h]; q.P = h.world(h.outline())
            if sw:
                p, R = sw; q = shallow(q) if q is b else q; q.faces = [turned(g, p, R) for g in q.faces]
                if q.kind == 'can': q.O, q.B, q.C, q.axis = p + R @ (q.O - p), R @ q.B, R @ q.C, R @ q.axis
                else: q.P = p + (q.P - p) @ R.T
            lo, hi = q.bounds()
            if cam.depth(np.array([[lo[0], lo[1], lo[2]], [hi[0], hi[1], hi[2]], [lo[0], hi[1], hi[2]], [hi[0], lo[1], lo[2]]])).max() < .1: continue
            C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); d = cam.depth(C)
            if d.min() > .1:
                S = cam(C)
                if S[:, 0].max() < -20 or S[:, 0].min() > W + 20 or S[:, 1].max() < -20 or S[:, 1].min() > H + 20 or np.ptp(S, 0).max() < 1.2: continue
            items.append((lo, hi, q, None))
        for a in cast: items.append((a['lo'], a['hi'], None, a))
        if s.m['rain']: items += [(np.array([-60, 0, z - .02]), np.array([60, 40, z + .02]), None, dict(draw=functools.partial(s.rain, cam=cam, z=z, f=f))) for z in (-3.5, 1.5, 6, 11, 16)]
        O = s.order(items, cam.E, cam); near = max((i for i, j in enumerate(O) if items[j][3] and 'shade' in items[j][3]), default=len(O)); first = min((i for i, j in enumerate(O) if items[j][3] and 'shade' in items[j][3]), default=0); layer = blur > .3
        if layer: c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur)))
        for i, j in enumerate(O):
            if layer and i == first: c.restore(); layer = False
            lo, hi, b, a = items[j]
            if a: a['draw'](c)
            else: s.solid(c, cam, b)
        if layer: c.restore()
        s.beams(c, cam); s.halos(c, cam, items, O)
    def sky(s, c, cam, f):
        t, h, _ = s.m['sky']; W, H = cam.W, cam.H; y = float(H / 2 + cam.shift[1] + cam.F * (cam.fwd[1] / max(.2, math.hypot(cam.fwd[0], cam.fwd[2])))); top = min(0, y - H * .9); c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, top), skia.Point(0, y)], [col(t), col(mix(t, h, .55)), col(h)], [0, .55, 1]))); p = paint('#ffffff'); p.setBlendMode(skia.BlendMode.kSrcOver); im = pigment(); [c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=tile(q, 3.4, cam.yaw() * 20, 0), Alphaf=.8)) for q in im]
        if s.m['stars']: R = random.Random(3); [c.drawCircle((R.uniform(0, 3 * W) - cam.yaw() * cam.F / 57) % (W + 40) - 20, R.uniform(top, y), R.uniform(.7, 2.2), paint('#fdf6df', R.uniform(.3, .95))) for _ in range(int(s.m['stars']))]
    def rain(s, c, cam, z, f):
        R = random.Random(int(z * 10)); n = int(s.m['rain']); d = np.array([-1.1, -9., 0]); x0, x1 = cam.E[0] - 22, cam.E[0] + 22; p = paint('#cfe0f2', .34); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeCap(skia.Paint.kRound_Cap)
        for _ in range(n):
            x, y, t = R.uniform(x0, x1), R.uniform(0, 26), R.uniform(.8, 1.2); q = np.array([x, (y - f * 1.55 * t) % 26, z]); q[0] += -(26 - q[1]) * .12
            if cam.depth(q) < .6: continue
            a, b = cam(np.array([q, q + d * .16 * t])); p.setStrokeWidth(float(clamp(cam.scale(q) * .018, .5, 3))); c.drawLine(*map(float, a), *map(float, b), p)
        for _ in range(n // 3):                                                           # and where it lands
            q = np.array([R.uniform(x0, x1), .02, z + R.uniform(-2, 2)]); t = (f * .21 + R.random()) % 1
            if cam.depth(q) > .6: k = cam.scale(q); a = cam(q); w = k * (.05 + .22 * t); r = paint('#dbe8f5', .5 * (1 - t)); r.setStyle(skia.Paint.kStroke_Style); r.setStrokeWidth(float(max(.6, k * .015))); c.drawOval(skia.Rect.MakeLTRB(float(a[0] - w), float(a[1] - w * .28), float(a[0] + w), float(a[1] + w * .28)), r)
    def haze(s, d): h = s.m['haze']; return 0 if not h else clamp((d - h[1]) / (h[2] - h[1])) * .72
    def solid(s, c, cam, b):
        if b.kind == 'tufts': return s.grass(c, cam, b)
        if b.kind == 'wire': return s.wire(c, cam, b)
        lo, hi = b.bounds(); mid = (lo + hi) / 2; d = max(.3, float(cam.depth(np.clip(cam.E + cam.fwd * 4, lo, hi)))); px = cam.F / d; glow = bool(b.kv.get('glow')); hz = s.haze(d)
        if b.kind == 'can': s.can(c, cam, b, px, hz); return
        vis = [f for f in b.faces if b.kind == 'card' or (cam.E - f.O) @ f.N > 1e-3]; soft = float(b.kv.get('soft', 0))
        if soft:
            hull = MultiPoint(cam(b.P)).convex_hull; p = skia.Path(); skia.Paint; q = skia.Paint(PathEffect=skia.CornerPathEffect.Make(soft * px)); out = skia.Path(); q.getFillPath(poly(np.array(hull.exterior.coords)[:-1]), out); c.save(); c.clipPath(out, True)
        for f in vis: s.face(c, cam, b, f, px, glow, hz)
        if soft: c.restore()
        if b.kind == 'card' or b.kv.get('edges') == '0': return
        w = b.ink * px; E = {}
        for f in vis:
            o = f.world(f.outline()); keys = [tuple(np.round(v, 3)) for v in o]
            for i in range(4): E.setdefault(tuple(sorted((keys[i], keys[(i + 1) % 4]))), []).append((o[i], o[(i + 1) % 4], f))
        for k, e in E.items():
            p, q, f = e[0]; inner = len(e) > 1; dp, dq = cam.depth(np.array([p, q]))
            if max(dp, dq) < .12: continue
            if min(dp, dq) < .12: t = (.12 - dp) / (dq - dp); m = p + (q - p) * t; p, q = (m, q) if dp < dq else (p, m)
            if b.kv.get('edges') == 'sil' and inner: continue
            if soft and not inner: continue
            z = cam.F / max(.3, (max(.12, dp) + max(.12, dq)) / 2); a, e2 = cam(np.array([p, q])); hand(c, a, e2, min(9, b.ink * z * (.62 if inner else 1.12)), hazed(dim(lineof(f.color, b.line, .22 if not inner else .36), f.lit) if getattr(f, 'lit', None) is not None and not glow else lineof(f.color, b.line, .4), s.m, hz), random.Random(str(k)), 0 if soft else .10 * z, .55 if soft else 1)
        if soft: q = paint(hazed(dim(lineof(b.color, b.line, .22), vis[0].lit if getattr(vis[0], 'lit', None) is not None else 1.), s.m, hz)); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w * 1.15); c.drawPath(out, q)
    def face(s, c, cam, b, f, px, glow, hz):
        M = cam.plane(f); o = f.outline(); D = cam.depth(f.world(o))
        if D.max() < .1: return
        P = poly(o)
        if D.min() < .12:                                                                 # part of it is beside the camera: keep what is ahead
            g = Polygon(o); n = np.array([f.U @ cam.fwd, f.V @ cam.fwd]); k = .12 - float((f.O - cam.E) @ cam.fwd); m = unit(n) * k / max(1e-6, np.linalg.norm(n)); t = np.array([-n[1], n[0]]) / max(1e-6, np.linalg.norm(n)); u = unit(n); g = g.intersection(Polygon([m + t * 900, m + t * 900 + u * 900, m - t * 900 + u * 900, m - t * 900]));
            if g.is_empty or g.geom_type != 'Polygon': return
            P = poly(np.array(g.exterior.coords)[:-1])
        r = skia.Rect.MakeWH(f.w, f.h); c.save(); c.concat(matrix(M)); card = b.kind == 'card'
        if card: c.saveLayer(skia.Rect.MakeLTRB(-f.w * .3, -f.h * .3, f.w * 1.3, f.h * 1.3), None) if not glow or b.kv.get('a') else c.save()
        else: c.clipPath(P, True); c.drawPaint(paint(f.color))
        c.save(); card and c.translate(f.w / 2, 0); c.drawPicture(s.drawing(b, f)); c.restore()
        big = r if not card else skia.Rect.MakeLTRB(-f.w, -f.h, f.w * 2, f.h * 2); mode = skia.BlendMode.kSrcATop; cover = (lambda q: c.drawRect(big, q)) if card else c.drawPaint      # a floor runs on behind the camera: fill what the clip leaves, never a rectangle
        wash = float(b.kv.get('wash', 1))
        if wash and f.w * f.h * px * px > 900: [cover(skia.Paint(Shader=tile(q, 8 / 512 * min(1, .4 + max(f.w, f.h) / 9), b.i * 1.7, b.i * .9), BlendMode=mode, Alphaf=min(1, wash))) for q in pigment()]
        if not (glow or getattr(f, 'glow', False)) and f.T is not None:
            z = skia.Paint(BlendMode=skia.BlendMode.kModulate); q = skia.SamplingOptions(skia.CubicResampler.Mitchell()); spread = skia.Matrix.MakeAll(f.w / f.T.width(), 0, 0, 0, f.h / f.T.height(), 0, 0, 0, 1); sh = lambda im: skia.Paint(Shader=im.makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, q, spread), BlendMode=skia.BlendMode.kModulate, AntiAlias=True); cover(sh(f.T))
            if f.sun:
                c.drawPath(f.dark, sh(f.R)); e = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=.05, BlendMode=skia.BlendMode.kModulate, Color=skia.Color(255, 214, 178)); max(f.w, f.h) > 3 and not s.key_cold() and c.drawPath(f.dark, e)
                if s.cast and f.w * f.h > 6 and not card:                                  # the cast's own shadows, in the shape of their drawing
                    for a in s.cast:
                        if 'shade' in a: c.save(); c.clipPath(f.dark, skia.ClipOp.kDifference, True); a['shade'](c, f, s.L.key); c.restore()
        if hz: cover(skia.Paint(Color=col(s.m['haze'][0], hz), BlendMode=mode))
        if card: c.restore()
        c.restore()
    def drawing(s, b, f):
        """A side is drawn once, in full, and that same drawing is used from every distance: nothing appears or shifts as the camera moves."""
        k = (b.i, f.name)
        if k not in s.pic: r = skia.PictureRecorder(); art(r.beginRecording(skia.Rect.MakeLTRB(-3 * f.w - 9, -3 * f.h - 9, 4 * f.w + 9, 4 * f.h + 9)), f, b.line, f.w, f.h, f'{b.i}{f.name}', 60); s.pic[k] = r.finishRecordingAsPicture()
        return s.pic[k]
    def key_cold(s): k = s.L.key['color']; return k[2] > k[0]
    def can(s, c, cam, b, px, hz):
        view = cam.E - (b.O + b.axis * b.h / 2); P = cam(b.points()); w = min(9, b.ink * px); g = MultiPoint(P).convex_hull
        if g.geom_type != 'Polygon': return
        hull = poly(np.array(g.exterior.coords)[:-1]); c.save(); c.clipPath(hull, True); c.drawPaint(paint(b.color)); n = 24; t = np.linspace(-math.pi, math.pi, n, endpoint=False); at = lambda th, y: b.O + b.axis * y * b.h + (b.r + (b.r2 - b.r) * y) * (np.cos(th)[:, None] * b.B + np.sin(th)[:, None] * b.C)
        def patch(a0, a1, y0, y1, m=8):
            th = np.linspace(a0, a1, m); N = np.cos(th)[:, None] * b.B + np.sin(th)[:, None] * b.C; ok = ((cam.E - at(th, np.full(m, .5)[0])) * N).sum(1) > -.02 * b.r
            return poly(cam(np.vstack([at(th[ok], y0), at(th[ok], y1)[::-1]]))) if ok.sum() > 1 else None
        for y0, y1, color, a0, a1 in b.bands:
            for u in np.linspace(math.radians(a0), math.radians(a1), max(2, int((a1 - a0) / 30) + 1))[:-1]:
                st = math.radians(a1 - a0) / max(1, int((a1 - a0) / 30)); q = patch(u, u + st + .02, y0 / b.h, y1 / b.h)
                if q: c.drawPath(q, paint(color))
            for y in (y0, y1):
                if .01 < y / b.h < .99 and w > .4: th = np.linspace(math.radians(a0), math.radians(a1), 40); N = np.cos(th)[:, None] * b.B + np.sin(th)[:, None] * b.C; ok = ((cam.E - at(th, .5)) * N).sum(1) > 0; Q = cam(at(th, y / b.h)); [pressure(c, Q[i], w * .6, lineof(b.color, b.line), 1, (0, 0), dense=True) for i in runs(ok) if len(i) > 2]
        if getattr(b, 'side', None) and not b.kv.get('glow'):
            A, L = b.side; T = A + L; v = T.mean(1);
            if b.r * px > 2.5:
                c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kModulate)); c.drawPaint(paint(tuple(255 * np.clip(np.median(T, 0), 0, 1))))
                for i in range(n):
                    q = patch(t[i], t[i] + 2 * math.pi / n * 1.04, -.02, 1.02, 3)
                    if q: C = T[i] if L[i].max() > 0 else A[i]; C = np.round(np.clip(C, 0, 1) * 12) / 12; p = skia.Paint(Color=skia.Color(*(int(255 * v) for v in C)), AntiAlias=False); c.drawPath(q, p)
                c.restore()
            else: C = np.clip(np.median(T, 0), 0, 1); c.drawPath(hull, skia.Paint(Color=skia.Color(*(int(255 * v) for v in C)), BlendMode=skia.BlendMode.kModulate))
        if b.r * px > 6:                                                                  # the glint down a round side
            k = s.L.key; d = unit(k['v'] - b.O) if k and k['w'] else k['v'] if k else np.array([-.5, .7, .5]); th = math.atan2(d @ b.C, d @ b.B); q = patch(th + .10, th + .34, .06, .94); q and c.drawPath(q, paint('#ffffff', float(b.kv.get('shine', .22)) * (.4 if getattr(b, 'side', None) is None else 1)))
        c.restore(); hz and c.drawPath(hull, paint(s.m['haze'][0], hz)); f = next((f for f in b.faces if (cam.E - f.O) @ f.N > 1e-3), None); lc = hazed(dim(lineof(b.color, b.line, .22), b.side[0] + b.side[1] * .5) if getattr(b, 'side', None) and not b.kv.get('glow') else lineof(b.color, b.line, .30), s.m, hz); q = paint(lc); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(max(.4, w * 1.1)); q.setStrokeJoin(skia.Paint.kRound_Join)
        if f is not None and f.w * px > 3: s.face(c, cam, b, f, px, bool(b.kv.get('glow')), hz); e = skia.Paint(q); e.setStrokeWidth(max(.4, w * .75)); c.drawPath(poly(cam(f.world(f.outline()))), e)
        w > .3 and c.drawPath(hull, q)
    def wire(s, c, cam, b):
        if cam.depth(b.P).min() < .2: return
        Q = cam(b.P); w = b.w * cam.scale(b.P.mean(0)); A = np.clip(s.at(b), 0, 1);
        if w > 2.2: pressure(c, Q, w * 1.0 + min(3, .045 * cam.scale(b.P.mean(0))), lineof(b.color, b.line, .2), 1, (0, 0), dense=True)
        pressure(c, Q, max(.7, w), tohex(np.array(rgb(b.color)) * (1 if b.kv.get('glow') else A)), 1, (0, 0), dense=True)
    def at(s, b):
        if b.i not in s.boxes: s.boxes[b.i] = (s.L.soft(b.P.mean(0)[None], None)[0] + (0 if not s.L.key or s.L.hits(b.P.mean(0)[None], s.L.toward(b.P.mean(0)[None])[0])[0][0] < 1e8 else s.L.key['color'] * .7))
        return s.boxes[b.i]
    def grass(s, c, cam, b):
        A = np.clip(s.at(b), 0, 1); base = np.array(rgb(b.color)) * A
        for p, h, l, r in b.blades:
            if cam.depth(p) < .4: continue
            k = cam.scale(p); q = cam(p); h *= k
            if h < 1.5: continue
            for j in range(3): x = (j - 1) * .10 * k; t = (l + (j - 1) * .5) * h; pressure(c, np.array([[q[0] + x, q[1]], [q[0] + x + t * .3, q[1] - h * .6], [q[0] + x + t, q[1] - h * (1 - .2 * abs(j - 1))]]), max(.8, .055 * k), tohex(np.array(mix(base, (20, 40, 60), .30 * (1 - r))) if j != 1 else np.clip(base * 1.18, 0, 255)), 1, (0, .7), dense=False, n=4)
    def halos(s, c, cam, items, O):
        """Lamps bloom in the lens, unless somebody stands in front of them."""
        for lo, hi, b, a in (items[j] for j in O):
            if b is None or 'halo' not in b.kv: continue
            p = (lo + hi) / 2; d = float(cam.depth(p)); q = cam(p)
            if d < .5 or any(o[3] and 'shade' in o[3] and cam.depth(o[0]) < d and abs(q[0] - cam((o[0] + o[1]) / 2)[0]) < 1.5 * cam.scale(o[0]) and q[1] > cam(np.array([o[0][0], 8.6, o[0][2]]))[1] for o in items): continue
            r, k = (float(v) for v in b.kv['halo'].split(',')); k *= 1 if s.L.key and s.L.key['w'] else .45; glow(c, *q, r * cam.F / d, b.color if b.color != '-' else b.kv.get('hue', 'ffd98a'), k)
    def beams(s, c, cam):
        k = s.L.key
        for b in s.st.beams:
            if (b['only'] and s.mood not in b['only']) or not k or k['w']: continue
            o, u, v = b['P']; P = np.array([o, u, u + v - o, v]); Q = P - k['v'] * b['len'];
            if cam.depth(np.vstack([P, Q])).min() < .3: continue
            a, e = cam(P), cam(Q); g = MultiPoint(np.vstack([a, e])).convex_hull; m0, m1 = a.mean(0), e.mean(0); sh = skia.GradientShader.MakeLinear([skia.Point(*map(float, m0)), skia.Point(*map(float, m1))], [col(tuple(255 * clamp(q, 0, 1) for q in k['color'] * 1.2), b['a']), col(tuple(255 * clamp(q, 0, 1) for q in k['color'] * 1.2), 0)]); w = float(np.hypot(*(a[2] - a[0]))) * .035
            c.drawPath(poly(np.array(g.exterior.coords)[:-1]), skia.Paint(AntiAlias=True, Shader=sh, BlendMode=skia.BlendMode.kPlus, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, w))))
def runs(ok): i = np.where(ok)[0]; return np.split(i, np.where(np.diff(i) > 1)[0] + 1) if len(i) else []
def dim(cc, A): return tohex(np.array(rgb(cc)) * np.clip(np.asarray(A).reshape(-1, 3).mean(0), 0, 1) ** .8)
def hazed(cc, m, k): return tohex(mix(cc, m['haze'][0], k)) if k else cc
def shallow(b): q = Solid.__new__(Solid); q.__dict__.update(b.__dict__); return q
def turned(g, p, R): h = Face(p + R @ (g.O - p), R @ g.U, R @ g.V, g.w, g.h, g.color, g.name); h.__dict__.update({k: v for k, v in g.__dict__.items() if k not in 'O U V N'.split()}); return h

# ---------------------------------------------------------------- the cast in it
class Stage:
    """A shot of drawn characters in a place. "set": a .set file, "mood": which light; a cut may give its own mood or a free camera
    "view": [[f, x,y,z, at x,y,z, width of the picture there], ...]  ("tilt": 1 lets it lean)."""
    def __init__(s, shot, plates=None):
        from . import drawn; s.shot = shot; s.art = {k: drawn.load(a['art']) for k, a in shot['actors'].items()}; s.P = {}; s.fn = shot['set']
    def painter(s, m):
        if m not in s.P: s.P[m] = Painter(s.fn, m)
        return s.P[m]
    def mood(s, q): return q.get('mood') or s.shot.get('mood') or next(iter(Set(s.fn).moods))
    def cast(s, n, p, cam, pt, f):
        """One actor as a cel standing in the set, lit where it stands."""
        from . import drawn, act
        shot = s.shot; A = shot['actors'][n]; view, face = p['view'], p['face']; O = np.array([p['x'], 0, p['z']], float)
        a = drawn.view(A['art'], view); k = p['k']; K = cam.scale(O); g = cam(O); U = unit(cam.right * (1, 0, 1)); lift = p['y']; L = pt.L; pts = O + np.array([[0, 1.0, 0], [0, 4.5, 0], [0, 7.8, 0]]); M = pt.m['cast']; mixin = lambda C: 1 - M + M * np.clip(C, 0, 1.0); T = L.soft(pts, None, every=2); key = L.key; w, h = a.size; gx, gy = a.ground
        made = {}
        def body(c, only=None):                                                           # drawn once a frame, however many shadows it throws
            q = tuple(only or ())
            if q not in made: r = skia.PictureRecorder(); drawn.draw(r.beginRecording(skia.Rect.MakeLTRB(-3 * w, -3 * h, 4 * w, 4 * h)), a, act.pose(a, p), only, skip=('shadow',)); made[q] = r.finishRecordingAsPicture()
            c.drawPicture(made[q])
        def place(c): c.translate(float(g[0]), float(g[1] + lift * K)); c.rotate(p['tip']); c.scale(K * k * face, K * k); c.translate(-gx, -gy)
        def paint_(c, only=None):
            R = skia.Rect.MakeLTRB(-w * 1.5, -h, w * 2.5, h * 1.6)
            if not only and lift < .5:                                                    # where the soles press, no light gets in
                for b_, q in p['feet'].items(): x = float(g[0] + q[0] * k * face * K); y = float(g[1] + p.get('floor', {}).get(b_, 0) * k * K); c.drawOval(skia.Rect.MakeLTRB(x - .75 * K, y - .13 * K, x + .75 * K, y + .13 * K), paint('#1a1030', .42 * clamp(1 - abs(q[1]) * k * 2), .07 * K))
            c.save(); place(c); c.saveLayer(R); body(c, only); grade = lambda A3_: skia.GradientShader.MakeLinear([skia.Point(0, gy - 1. / k), skia.Point(0, gy - 7.8 / k)], [col(tuple(255 * mixin(q))) for q in A3_], [0, .5, 1]); lit = None
            if key: d = np.ones(3) * .72; tot = T + key['color'] * .72 * L.toward(pts)[2]; lit = s.lit(pt, O, U, cam, a, k, face)
            c.drawRect(R, skia.Paint(Shader=grade(tot if lit is not None else T), BlendMode=skia.BlendMode.kModulate))
            if lit is not None and not lit.is_empty: c.drawPath(geopath(lit), skia.Paint(Shader=grade(T / np.maximum(tot, 1e-3)), BlendMode=skia.BlendMode.kModulate, AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, .06 / k)))
            c.restore(); c.restore()
        def shade(c, fc, ky):
            """Its shadow: the drawing itself laid along the light onto a floor or a wall."""
            hs = float((ky['v'] - fc.O) @ fc.N) if ky['w'] else float(ky['v'] @ fc.N)
            if hs <= .02: return
            V = unit(U - ky['v'] * 0) if ky['w'] or abs(unit(ky['v'] * (1, 0, 1)) @ np.cross(U, (0, 1, 0))) > .4 else unit(np.cross((0, 1, 0), ky['v']) * (1 if np.cross((0, 1, 0), ky['v']) @ U > 0 else -1)); X = V * k * face; Y = np.array([0, -k, 0.]); Z = O + np.array([0, -lift, 0]) - X * gx - Y * gy; f4 = lambda v, t: np.array([*(v - (0 if not t else fc.O)), 0])
            if ky['w']: S = ky['v'] - fc.O; m = np.stack([hs * np.array([v @ fc.U, v @ fc.V]) - (v @ fc.N) * np.array([S @ fc.U, S @ fc.V]) for v in (X, Y, Z - fc.O)], 1); m = np.vstack([m, [-(X @ fc.N), -(Y @ fc.N), hs - (Z - fc.O) @ fc.N]])
            else: d = ky['v']; q = lambda v: np.array([(v - d * (v @ fc.N) / hs) @ fc.U, (v - d * (v @ fc.N) / hs) @ fc.V]); m = np.vstack([np.stack([q(X), q(Y), q(Z - fc.O)], 1), [0, 0, 1]])
            u, v = np.clip(fc.uv(O[None])[0], 0, (fc.w, fc.h)); H_, W_ = fc.ratio.shape[:2]; C = fc.ratio[min(H_ - 1, int(v / fc.h * H_)), min(W_ - 1, int(u / fc.w * W_))]; far = np.linalg.norm(fc.world(np.array([[u, v]]))[0] - O)
            if far > 14: return
            c.concat(skia.Matrix.MakeAll(*[float(q) for q in (m / (abs(m[2, 2]) or 1)).ravel()])); c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kMultiply, ColorFilter=skia.ColorFilters.Matrix([0, 0, 0, 0, float(C[0]), 0, 0, 0, 0, float(C[1]), 0, 0, 0, 0, float(C[2]), 0, 0, 0, 1, 0]))); body(c); c.restore()
        return dict(lo=O + (-1.3, 0, -.04), hi=O + (1.3, 9, .04), draw=paint_, shade=shade, name=n, part=paint_)
    def lit(s, pt, O, U, cam, a, k, face):
        """The set's shadow across a character, in the coordinates of the drawing."""
        w, h = a.size; gx, gy = a.ground; ky = pt.L.key; N = np.cross(U, (0, 1, 0));
        if (ky['v'] - O) @ N < 0 if ky['w'] else ky['v'] @ N < 0: N = -N; U = -U; sg = -1
        else: sg = 1
        w2 = 6; f = Face(O - U * w2 / 2, U, (0, 1, 0), w2, 11, '888888'); hs = float((ky['v'] - f.O) @ f.N) if ky['w'] else float(ky['v'] @ f.N)
        if hs < .12: f.N = unit(f.N + ky['v'] * .3) if not ky['w'] else f.N
        g = pt.L.shadow(f)
        if g is None: return Polygon([(-9e3, -9e3), (9e3, -9e3), (9e3, 9e3), (-9e3, 9e3)])
        return shapely.transform(g, lambda q: np.stack([(q[:, 0] - w2 / 2) * sg * face / k + gx, gy - q[:, 1] / k], 1))
    def draw(s, c, f, P):
        shot = s.shot; W, H = shot['size']; cam, q, w = camera(shot, f, P)
        pt = s.painter(s.mood(q)); names = [n for n in s.art if n in P]; cast = {n: s.cast(n, P[n], cam, pt, f) for n in names}; props = []; from .play import prop_x
        for n, pr in shot.get('props', {}).items():
            b = s.prop(pt, pr.get('def', n), pr, f); props.append(dict(lo=b['lo'], hi=b['hi'], name=n, draw=functools.partial(s.drawprop, pt, cam, b, n, P, cast, f), shade=b['shade']))
        soft = q.get('blur', max(0, min(1, (13 - w) / 6)) * .016) * W / w
        pt.draw(c, cam, f, list(cast.values()) + props, shot.get('moves', {}), soft); s.finish(c, pt, cam, f, q)
    def prop(s, pt, name, pr, f):
        from .play import prop_x
        key = f'_prop_{name}'
        if not hasattr(pt, key):
            n0 = len(pt.st.solids); O = np.array([pr['x'], pr.get('y', 0), pr['z']], float); pt.st.read(pt.st.defs[name], np.eye(3), O, {}, None); B = pt.st.solids[n0:]; del pt.st.solids[n0:]
            for i, b in enumerate(B):
                b.i = 90000 + i; b.line = pt.st.ink[0]
                if b.kind == 'can': b.side = bake_can(pt.L, b)
                for g in b.faces:
                    A, sun, dark = bake_face((pt.L, b, g)); g.lit = A if sun is None else A + sun; g.T = image(g.lit); g.sun = False
            setattr(pt, key, (B, O))
        B, O = getattr(pt, key); d = np.array([prop_x(pr, f) - O[0], math.sin(f * 2.1) * .03 * clamp((f - pr.get('at', 1e9)) / 8), 0]); out = []
        for b in B:
            q = shallow(b); q.faces = [moved(g, d) for g in b.faces]
            if q.kind == 'can': q.O = q.O + d
            elif q.kind != 'wire': q.P = q.P + d
            else: q.P = q.P + d
            out.append(q)
        lo = np.min([b.bounds()[0] for b in out], 0); hi = np.max([b.bounds()[1] for b in out], 0)
        def shade(c, fc, ky):
            g = [x for x in (drop(fc, b.points(), ky) for b in out if b.kind in ('box', 'can')) if x is not None]
            if not g: return
            C = fc.ratio.reshape(-1, 3).mean(0); u, v = np.clip(fc.uv(lo[None])[0], 0, (fc.w, fc.h)); H_, W_ = fc.ratio.shape[:2]; C = fc.ratio[min(H_ - 1, int(v / fc.h * H_)), min(W_ - 1, int(u / fc.w * W_))]; c.drawPath(geopath(shapely.unary_union(g)), skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kMultiply, Color=skia.Color(*(int(255 * v) for v in C))))
        return dict(lo=lo, hi=hi, solids=out, shade=shade)
    def drawprop(s, pt, cam, b, n, P, cast, f, c):
        for j in pt.order([(*q.bounds(), q, None) for q in b['solids']], cam.E, cam): pt.solid(c, cam, b['solids'][j])
        for k, a in cast.items():
            o = s.shot['actors'][k].get('over', {}).get(n)
            if o and any(a0 <= f < b0 for a0, b0 in o['when']): a['part'](c, o['parts'])
    def finish(s, c, pt, cam, f, q):
        W, H = cam.W, cam.H; shot = s.shot
        if q.get('lens') == 'glow': r = W * .60; c.save(); c.translate(W / 2, H * .47); c.scale(1, H / W * 1.12); c.drawCircle(0, 0, W * 1.4, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0), r, [col('#fffaf0', 0), col('#fffaf0', 0), col('#fffaf0', .62), col('#fffdf8', .96)], [0, .62, .84, 1]))); c.restore()
        else: c.save(); c.translate(W / 2, H / 2); c.scale(1, H / W); c.drawCircle(0, 0, W, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0), W * .72, [col('#1a1030', 0), col('#1a1030', 0), col('#1a1030', .26)], [0, .58, 1]))); c.restore()
        a, b = shot.get('fade', [0, 0]); N = shot['frames']; dk = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0)
        if dk > 0: dk = min(1, dk); c.drawRect(skia.Rect(0, 0, W, H), paint('#0d0608', dk * dk * (3 - 2 * dk)))
def moved(g, d): h = Face(g.O + d, g.U, g.V, g.w, g.h, g.color, g.name); h.__dict__.update({k: v for k, v in g.__dict__.items() if k not in 'O U V N'.split()}); return h
def render(fn, mood, view, out, size=(1920, 1080), **k):
    pt = Painter(fn, mood); s = skia.Surface(*size); v = view; cam = Cam.flat(*size, *v) if len(v) in (3, 4) else Cam.look(*size, *v); pt.draw(s.getCanvas(), cam, **k); s.makeImageSnapshot().save(out, skia.kPNG)
if __name__ == '__main__': render(sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[4].split(',')], sys.argv[3])      # python -m engine.place art/X.set MOOD out.png x,y,z,tx,ty,tz,width
