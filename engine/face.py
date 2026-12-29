"""Expressions for any head drawn in a .keys file, from any side. A stamped head takes a mood, made of weights that mix:

  stamp harl@20 640,300 0 .3 mood=smile:.8,squint:.2,gaze:.4/-.3

  smile    the cheeks come up under the eyes, the corners of the mouth or the moustache rise and spread, the wrinkles pull
  squint   both lids close in on the pupil and the brows come down
  wide     the lids open and the brows lift: something is seen
  brow     brows up (or down, below 0);  worry   their inner ends up, the outer down;  frown   the inner ends down and together
  shut     the eyes close, 1 is closed (a smile bends the closed lid upward);  drop   the jaw falls
  gaze     x/y, -1 to 1: where the eyes look
  open round spread teeth tongue    a mouth that speaks: engine/mouth.py

What is what is said once, by the words of the solid (engine/turn.py): eye= brow= nose= and, for this, lip= (moustache or mouth), cheek=, jaw= (what falls
with the jaw), line= (wrinkles beside the eyes). mix(marks)(f) moves from mood to mood over a shot."""
import numpy as np
from . import mouth
MOODS = ('smile', 'squint', 'wide', 'brow', 'worry', 'frown', 'shut', 'drop'); WORDS = MOODS + mouth.SHAPES
def read(t):
    out = {}
    for q in t.split(','):
        k, v = q.split(':')
        if k != 'gaze' and k not in WORDS: raise ValueError(f'no mood {k}; there are ' + ', '.join(WORDS + ('gaze',)))
        out[k] = tuple(float(a) for a in v.split('/')) if k == 'gaze' else float(v)
    return out
def write(m): return 'mood=' + ','.join(f'{k}:' + ('/'.join(f'{a:.2f}' for a in v) if k == 'gaze' else f'{v:.2f}') for k, v in m.items())
def c0(a, b): return (a + b) / 2
def ease(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)
def mix(marks, blinks=()):
    """marks: (frame it is reached, mood, frames it takes). blinks: frames on which the eyes are closed."""
    M = [(m[0], read(m[1]) if isinstance(m[1], str) else m[1], m[2] if len(m) > 2 else 8) for m in marks]
    def at(f):
        cur = dict(M[0][1])
        for t, m, n in M[1:]:
            u = ease((f - t + n) / n)
            if u <= 0: continue
            get = lambda d, k: d.get(k, (0., 0.) if k == 'gaze' else 0.); cur = {k: tuple(a + (b - a) * u for a, b in zip(get(cur, k), get(m, k))) if k == 'gaze' else get(cur, k) + (get(m, k) - get(cur, k)) * u for k in {**cur, **m}}
        for b in blinks:
            d = f - b; s = {-2: .5, -1: .95, 0: 1., 1: 1., 2: .6, 3: .2}.get(d, 0.)
            if s: cur['shut'] = max(cur.get('shut', 0.), s)
        return cur
    return at
def express(D, o, m):
    """The drawing D of a solid (o: its parts and landmarks) with mood m on its face."""
    D = {n: i for n, i in D.items()}; g = o['marks']; w = {k: float(m.get(k, 0)) for k in WORDS}; gx, gy = m.get('gaze', (0., 0.)); own = {}
    def take(n):
        if n not in own: own[n] = D[n] = D[n].copy()
        return D[n]
    here = lambda k: [n for n in g.get(k, []) if n in D]; inside = lambda e: [n for n, i in D.items() if i.opt.get('in') == e]
    nose = [D[n].P for n in o['nose'][:1] if n in D]; mid = float(np.vstack(nose)[:, 0].mean()) if nose else 0.
    eyes = {e: D[e].P.copy() for e in here('eye')}; all_ = {n: D[n].P.copy() for n in D}
    for e, P in eyes.items():
        x0, x1 = P[:, 0].min(), P[:, 0].max(); y0, y1 = P[:, 1].min(), P[:, 1].max(); wide, h = x1 - x0, y1 - y0; cx = (x0 + x1) / 2; axis = y0 + .62 * h
        up = 1 + .34 * w['wide'] + .10 * max(0, w['brow']) - .42 * w['squint'] - .16 * w['smile'] - .12 * max(0, w['frown']); lo = 1 + .22 * w['wide'] - .50 * w['squint'] - .74 * w['smile']; up, lo = max(.12, up), max(-.35, lo); s = min(1, w['shut']); up, lo = up * (1 - s), lo * (1 - s)
        bend = lambda q: s * (-.42 * h * w['smile'] + .30 * h * (1 - w['smile'])) * (1 - ((q[:, 0] - cx) / (wide / 2 + 1)) ** 2).clip(0, 1)       # a closed lid hangs, or bows up in a smile
        def lid(Q): d = Q[:, 1] - axis; r = np.where(d < 0, d * up, d * lo); R = Q.copy(); R[:, 1] = axis + r + bend(Q); return R
        i = take(e); i.P = lid(P)
        IN = [n for n in inside(e) if D[n].kind == 'fill']; shade = [n for n in IN if np.ptp(all_[n][:, 0]) > .72 * wide]; ball = [n for n in IN if n not in shade]     # the shadow of the lid goes with the lid; the iris goes with the gaze
        if ball:
            iris = max(ball, key=lambda n: np.ptp(all_[n][:, 0]) * np.ptp(all_[n][:, 1])); mx, my = (all_[iris].min(0) + all_[iris].max(0)) / 2; go = np.array([np.clip(mx + gx * wide * .17, min(mx, x0 + .30 * wide), max(mx, x1 - .30 * wide)) - mx, gy * h * .30])   # as far as the eye has room
            U = P[P[:, 1] < axis]; U = lid(U[np.argsort(U[:, 0])]); roof = lambda x: float(np.interp(x, U[:, 0], U[:, 1])) if len(U) > 1 else y0
        for n in inside(e):
            q = take(n)
            if n in shade: q.P = lid(q.P); continue
            q.P = q.P + (go if ball else 0)
            if n != iris and np.ptp(q.P[:, 0]) < .3 * wide and np.ptp(q.P[:, 1]) < .45 * h: c = (q.P.min(0) + q.P.max(0)) / 2; q.P = q.P + (0, max(0, roof(c[0]) + .45 * np.ptp(q.P[:, 1]) - c[1]))                    # the glint stays under the lid, not behind it
        if s > .8: take(e).opt = {**D[e].opt, 'a': '0'}; [D.pop(n) for n in inside(e)]
        for n, i in list(D.items()):                                                         # the lash goes with the upper lid, the line under the eye with the cheek
            Q = all_[n]
            if i.kind != 'line' or i.g != D[e].g or n in o['nose'] or n in g.get('brow', []) or n in g.get('lip', []) or not (x0 - .3 * wide < Q[:, 0].mean() < x1 + .3 * wide) or n in g.get('line', []): continue
            y = Q[:, 1].mean(); x = Q[:, 0].mean()
            if np.ptp(Q[:, 0]) < .45 * wide:                                             # a single hair at the corner rides on the end of the lid
                if y0 - .3 * h < y < axis and min(abs(x - x0), abs(x - x1)) < .3 * wide: k = np.array([[min(max(x, x0), x1), y]]); i = take(n); i.P = Q + (lid(k) - k)
                continue
            if y0 - .9 * h < y < axis: i = take(n); i.P = lid(Q)
            elif axis <= y < y1 + 1.4 * h: i = take(n); u = 1 - ((Q[:, 0] - cx) / (wide / 2 + 1)) ** 2; i.P = Q + np.stack([0 * u, -(8 * w['smile'] + 5 * w['squint']) * (.4 + .6 * u.clip(0, 1)) + 3 * w['drop']], 1)
    for n in here('brow'):
        i = take(n); P = i.P; x0, x1 = P[:, 0].min(), P[:, 0].max(); left = (x0 + x1) / 2 < mid; t = (P[:, 0] - x0) / (x1 - x0); t = t if left else 1 - t                      # t: 1 at the nose, 0 at the temple
        dy = -17 * w['wide'] - 15 * w['brow'] + 9 * w['squint'] - 7 * w['smile'] + w['worry'] * (10 - 30 * t) + w['frown'] * (-4 + 24 * t) - 9 * (w['wide'] + w['smile'] * .7) * 4 * t * (1 - t); i.P = P + np.stack([(1 if left else -1) * t * 7 * (w['frown'] + .5 * w['squint']), dy], 1)
    thin = [n for n in here('lip') if D[n].kind == 'line']                                     # a drawn mouth: its corners rise by a share of its width, the lines beside it go along
    main = [n for n in thin if np.ptp(D[n].P[:, 0]) > .8 * np.ptp(D[n].P[:, 1])][:2] or thin[:1]   # one line, or a left and a right half that meet under the nose
    if main:
        A = np.vstack([D[n].P for n in main]); x0, x1 = A[:, 0].min(), A[:, 0].max(); c = (x0 + x1) / 2 if len(main) == 1 and x0 + .15 * (x1 - x0) < mid < x1 - .15 * (x1 - x0) else mid if len(main) > 1 and x0 < mid < x1 else x1 if mid >= c0(x0, x1) else x0; hw = max(x1 - c, c - x0, 1)
        far = (lambda x: np.abs(x - c) / hw) if len(main) == 1 else (lambda x: np.where(x < c, (c - x) / max(1, c - x0), (x - c) / max(1, x1 - c))); low = max(w['worry'], w['frown']); ends = [D[n].P[k] for n in main for k in (0, -1) if abs(D[n].P[k][0] - c) > .6 * hw]
        rise = max(0., float(A[:, 1].max() - np.mean([e[1] for e in ends]))) if ends else 0.                                          # a mouth that smiles at rest has further to fall
        up = lambda x: ((.40 * w['smile'] - .16 * low) * hw - 1.5 * rise * low) * far(x).clip(0, 1.15) ** 1.7
        for n in thin: i = take(n); i.P = i.P + (np.stack([(i.P[:, 0] - c) * .14 * w['smile'], .07 * hw * w['smile'] + 6 * w['drop'] - up(i.P[:, 0])], 1) if n in main else np.array([(i.P[:, 0].mean() - c) * .14 * w['smile'], 6 * w['drop'] - up(i.P[:, 0].mean())]))
    for n in here('lip'):
        if n in thin: continue
        P = D[n].P; x0, x1 = P[:, 0].min(), P[:, 0].max(); hw = max(mid - x0, x1 - mid, 1); f = lambda Q: Q + np.stack([(Q[:, 0] - mid) * .10 * w['smile'], -44 * w['smile'] * (np.abs(Q[:, 0] - mid) / hw).clip(0, 1.1) ** 1.7 + 3 * w['smile'] - 5 * w['wide'] - 3 * w['drop'] + 12 * max(w['worry'], w['frown']) * (np.abs(Q[:, 0] - mid) / hw).clip(0, 1.1) ** 2], 1)
        for k in [n] + inside(n): q = take(k); q.P = f(q.P)
    for n in here('cheek'):
        i = take(n); c = i.P.mean(0); i.P = c + (i.P - c) * (1 + .22 * w['smile']) + (0, -15 * w['smile'])
        if 'a' in i.opt: i.opt = {**i.opt, 'a': '%.3f' % min(.9, float(i.opt['a']) * (1 + .5 * w['smile']))}
    for n in here('jaw'): i = take(n); y0, y1 = all_[n][:, 1].min(), all_[n][:, 1].max(); i.P = i.P + np.stack([0 * i.P[:, 0], (20 * w['drop'] - 6 * w['smile']) * ((i.P[:, 1] - y0) / max(1, y1 - y0)) ** .8], 1)
    for n in here('line'): i = take(n); c = i.P[np.argmin(np.abs(i.P[:, 0] - mid))]; i.P = c + (i.P - c) * (1 + .55 * w['smile'] + .25 * w['squint']) + (0, -5 * w['smile'])
    return mouth.speak(D, o, w, main, mid)
def check(name, S, trace, speaks=True):
    """Every mood, and for whoever speaks every shape of the mouth, at full strength on every drawn view: lids that cross, a pupil that has left the eye, a brow across it, a face with nothing to move."""
    from shapely import geometry as G, make_valid
    bad = []; g = S.o['marks']; bad += [f'{name}: no {k}= among the words of the solid, moods will not move it' for k in ('eye', 'brow', 'lip') if k not in g]
    for a in sorted(S.props):
        for w in (WORDS if speaks else MOODS) + ('gaze',):
            for v in ((1.,) if w != 'gaze' else ((1., 0.), (-1., 0.), (0., 1.), (0., -1.))):
                D = express(S.at(a), S.o, {w: v, 'open': .5} if w in mouth.SHAPES[1:] else {w: v}); say = lambda t: bad.append(f'{name}: {t} at {a:g} degrees with {w}')
                if 'spk' in D:                                                                # an open mouth: whole, and inside the face it opens in
                    q = G.Polygon(trace(D['spk'])); whole = make_valid(q); folds = whole.area > 1.04 * q.area; q = whole.buffer(0); on = [n for n, i in S.at(a).items() if i.kind == 'fill' and i.g == 'face' and not i.opt.get('in')]
                    if 'in' in D['spk'].opt:                                                  # seen from the side it is cut off at the edge of the muzzle, but most of it has to be on it
                        q = q.intersection(G.Polygon(trace(D[D['spk'].opt['in']])).buffer(0))
                        if q.area < .4 * whole.area: say('the mouth opens past the face'); continue
                    if folds: say('the mouth folds')
                    if on and q.difference(G.Polygon(trace(D[on[0]])).buffer(4)).area > .06 * q.area: say('the mouth opens past the face')
                for e in g.get('eye', []):
                    if e not in D or w == 'shut': continue
                    Q = S.at(a); area = lambda i: G.Polygon(trace(i)).buffer(0).area; IR = [area(i) for i in Q.values() if i.opt.get('in') == e and i.kind == 'fill']
                    if e not in Q or not IR or area(Q[e]) < .5 * max(IR): continue                                     # drawn shut
                    E = G.Polygon(trace(D[e]))
                    if not E.is_valid: say(f'the lids of {e} cross')
                    E = E.buffer(0)
                    B = {n: i.P for n, i in D.items() if i.opt.get('in') == e and i.kind == 'fill'}; big = max(B.values(), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]), default=None)
                    for i in D.values():
                        if i.name in B and big is not None and np.ptp(i.P[:, 0]) > .5 * np.ptp(big[:, 0]) and i.P[:, 1].mean() < big[:, 1].mean() - .1 * np.ptp(big[:, 1]): continue     # the shade on top of the iris may go behind the lid
                        if i.opt.get('in') == e and i.kind == 'fill' and G.Polygon(trace(i)).buffer(0).intersection(E).area < .2 * G.Polygon(trace(i)).buffer(0).area: say(f'{i.name} has left {e}')
                    for b in g.get('brow', []):
                        if b in D and G.Polygon(trace(D[b])).buffer(0).intersection(E).area > .4 * E.area: say(f'{b} lies across {e}')
    return bad
