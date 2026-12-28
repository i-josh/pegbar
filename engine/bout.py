"""A painted fight, performed from traced takes. Scene "kind": "bout".

  actors: {"ade": {"art": "art/ade.fighter.json", "take": "art/ade.take.npz", "face": [{"f": 0, "mood": "focus"}],
             "hands": [[frame, grip, fan, point, bend, and the same four for the left], ...], "palm": [[frame, right, left], ...], "hide": [[from, to]]}}
     a take is made by engine/trace.py from marks on film; faces are in engine/acting.py; hands hold until the next entry
  cuts:   [{"from": 0, "lens": {"F": 1343, "cam": [[frame, pixels per metre, floor y, horizon y, roll], ...], "pan": [[frame, x]]}      or "view": {"eye", "look", "fov"}
            "arena": {...engine/stage_arena.py}, "light": {...}}]
  fx:     engine/brush.py, in picture units; "back": 1 goes behind the fighters; "ripple" {on, at (picture), amp, len, speed, fall (metres), keep (what stays at the end)} runs a wave through flesh or cloth
  trail:  {"wr": speed, "an": speed} how fast (metres a frame) a wrist or an ankle must go before the brush shows it
  fade:   [[frame, 0..1], ...]
Check it: python -m engine.bout shots/NAME.json"""
import json, math, sys
import numpy as np, skia
from . import acting, body, brush, painted, stage_arena, trace
from .body import V
from .sculpt import Decals
UNITS = (1280, 720); LIGHT = dict(key=(.12, 1., .34), kcol=(2.7, 2.48, 2.26), sky=(.030, .044, .070), gnd=(.034, .034, .040), r1=(-.75, .35, -.75), r2=(.8, .25, -.7), c1=(.22, .62, 1.15), c2=(.22, .62, 1.15), brush=1., dab=7)
def held(keys, f, ease=3):
    """The value in force at frame f, eased in over a few frames."""
    i = max([0] + [j for j, k in enumerate(keys) if k[0] <= f]); b = np.array(keys[i][1:], float)
    if not i: return b
    u = min(1, (f - keys[i][0] + 1) / ease); return np.array(keys[i - 1][1:], float) * (1 - u) + b * u
def solve(shot):
    N = shot['frames']; cuts = shot['cuts']; at = [c['from'] for c in cuts]; P = [dict(actors={}, cut=max(i for i, a in enumerate(at) if a <= f)) for f in range(N)]
    for n, A in shot['actors'].items():
        D = json.load(open(A['art'])); X = np.load(A['take'])['v'].astype(float); size = {**body.SIZE, **D.get('size', {})}; look = acting.looks(A.get('face', []), np.arange(N, dtype=float), set(at), []); s = v = np.zeros(3); hp = None
        for f in range(N):
            x = X[f].copy(); h = held(A['hands'], f); x[[trace.COL['GR', i] for i in range(4)]] = h[:4]; x[[trace.COL['GL', i] for i in range(4)]] = h[4:]; S = body.solve(x, size); S['palm'] = tuple(held(A['palm'], f)) if 'palm' in A else (0, 0)
            h = S['J']['top']; vel = np.zeros(3) if hp is None or f in at else (h - hp) * 30; hp = h; g = -vel * .085; L = np.linalg.norm(g); g = g * min(1, .7 / (L + 1e-9)); v = (v + (g - s) * .35) * .70; s = s + v
            if f in at: s, v = g * 0, g * 0
            S.update(sway=s, wind=V(0, 0, 0), clock=f / 6)
            if not any(a <= f <= b for a, b in A.get('hide', [])): P[f]['actors'][n] = dict(S=S, look=look[f])
    return P
def lens(shot, cut, f):
    return trace.view(cut['view'], UNITS) if 'view' in cut else trace.lens(cut['lens'], UNITS, f)
def scaled(C0, size):
    r = size[0] / UNITS[0]; C = body.Camera(C0.pos, C0.pos - C0.R[2], 0, 40, size); C.R = C0.R; C.F = C0.F * r; C.c = (C0.c[0] * r, C0.c[1] * r); return C
class Stage:
    def __init__(s, shot, plates=None): s.shot = shot; art = Decals(1); s.fig = {n: painted.Painted(a['art'], art) for n, a in shot['actors'].items()}; s.takes = None
    def draw(s, c, f, P):
        shot = s.shot; W, H = shot['size']; r = W / UNITS[0]; cut = shot['cuts'][P['cut']]; C0 = lens(shot, cut, f); C = scaled(C0, (W, H)); A = P['actors']; light = {**LIGHT, **cut.get('light', {})}; light['dab'] = light['dab'] * r
        figs = {n: s.fig[n].build(None, q['S'], look=q['look']) for n, q in A.items()}; live = [(e, f - e['f'], (f - e['f']) / e.get('life', 10)) for e in shot.get('fx', []) if e['f'] <= f < e['f'] + e.get('life', 10)]
        ar = dict(cut.get('arena', {})); ar['skids'] = [[k[0], k[1], k[0] + (k[2] - k[0]) * u, k[1] + (k[3] - k[1]) * u] for k in ar.get('skids', []) for u in [min(1, (f - k[4]) / max(1, k[5]))] if u > 0]
        for n, j, f0, f1 in cut.get('scrape', []):                                          # the mark a braced foot leaves
            if f > f0 + 1: X, S_ = s.load()[n]; J = trace.joints(X[[f0, min(f, f1)]], S_)[j]; ar['skids'].append([J[0, 0], J[0, 2], J[1, 0], J[1, 2]])
        c.drawImage(stage_arena.draw(C, f / 30, [q['S'] for q in A.values()], light, **ar), 0, 0)
        def fx(back):
            c.save(); c.scale(r, r)
            for e, a, k in live:
                if e['kind'] in brush.KINDS and bool(e.get('back')) == back: brush.KINDS[e['kind']](c, e, a, k)
            c.restore()
        fx(True); rp = []
        for e, a, k in live:
            if e['kind'] == 'ripple' and e['on'] in A: J = A[e['on']]['S']['J']; d = -C0.view(J[e.get('near', 'mid')])[2] - e.get('up', .12); p = C0.pos + C0.R.T @ V((e['at'][0] - C0.c[0]) / C0.F * d, -(e['at'][1] - C0.c[1]) / C0.F * d, -d); rp.append(dict(on=s.fig[e['on']].key, at=tuple(map(float, p)), front=e.get('start', .02) + e.get('speed', .02) * a, amp=e.get('amp', .006) * max(e.get('keep', 0.), (1 - k) ** .7), len=e.get('len', .05), fall=e.get('fall', .12)))
        s.trails(c, C0, f, r, P, True)
        if figs:
            im = painted.scene(list(figs.values()), C, light, ripples=rp[:4]); im and c.drawImage(im[0], im[1], im[2])
        s.trails(c, C0, f, r, P, False); fx(False); s.post(c, cut)
        F = shot.get('fade', [])
        if F: k = float(np.interp(f, [q[0] for q in F], [q[1] for q in F])); k > .003 and c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skia.Color(3, 6, 9, int(255 * k))))
    def load(s):
        if s.takes is None: s.takes = {n: (np.load(a['take'])['v'].astype(float), {**body.SIZE, **json.load(open(a['art'])).get('size', {})}) for n, a in s.shot['actors'].items()}
        return s.takes
    def trails(s, c, cam, f, r, P, back):
        """What the brush leaves behind a limb that moves faster than the eye."""
        q = s.shot.get('trail', {}); a0 = s.shot['cuts'][P['cut']]['from']; cut = s.shot['cuts'][P['cut']]
        if cut.get('notrail'): return
        s.load()
        for n in P['actors']:
            X, S = s.takes[n]; g = np.arange(max(a0, f - 4), f + 1)
            if len(g) < 3: continue
            t = np.linspace(g[0], g[-1], len(g) * 4 - 3); Y = np.stack([np.interp(t, g, X[g, j]) for j in range(X.shape[1])], 1); J = trace.joints(Y, S)
            for j in ('Rwr', 'Lwr', 'Ran', 'Lan'):
                k = j[1:]; B = J[j]; v = np.linalg.norm(B[-1] - B[-5]); lim = q.get(k, .16)
                if v < lim or np.linalg.norm(B[-1] - B[0]) < .86 * np.linalg.norm(np.diff(B, axis=0), axis=1).sum(): continue
                par = J[j[0] + ('el' if k == 'wr' else 'kn')]; tip = B + (B - par) * .22; xy, z = cam.proj(tip); far = z[-1] > cam.proj(J['hipc'][-1:])[1][0]
                if far != back or z.min() < .3: continue
                rel = xy - xy[-1]; w = cam.F / z[-1] * (.055 if k == 'wr' else .075); a = min(.62, (v - lim) / .22 * .5 + .12); e = max(3, len(xy) - 2); c.save(); c.scale(r, r); brush.hairs(c, brush.spline(xy[:e][::2]), w, a, f, .62, (.8, .10), body=.20); c.restore()
    def post(s, c, cut):
        """Light spilling round bright paint, and the corners falling off."""
        W, H = s.shot['size']; im = c.getSurface().makeImageSnapshot(); m = [1.5, 0, 0, 0, -.62, 0, 1.5, 0, 0, -.62, 0, 0, 1.5, 0, -.62, 0, 0, 0, 1, 0]
        c.drawImage(im, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(W * .012, W * .012, skia.TileMode.kClamp, skia.ImageFilters.ColorFilter(skia.ColorFilters.Matrix(m))), BlendMode=skia.BlendMode.kPlus, Alphaf=.55))
        c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, H * .5), W * .66, [0, 0, skia.Color(0, 2, 6, 165)], [0, .5, 1])))
def check(shot):
    """Limbs that change length, bodies under the floor, feet that slide while planted, jumps between frames."""
    bad = []; cuts = {c['from'] for c in shot['cuts']}
    for n, A in shot['actors'].items():
        X = np.load(A['take'])['v'].astype(float); S = {**body.SIZE, **json.load(open(A['art'])).get('size', {})}; J = trace.joints(X, S); hid = lambda f: any(a <= f <= b for a, b in A.get('hide', []))
        for f in range(1, len(X)):
            if f in cuts or hid(f): continue
            d = np.linalg.norm(J['hipc'][f] - J['hipc'][f - 1]); d > .35 and bad.append(f'JUMP {n} {f}: {d:.2f} m'); lo = min(J[q][f][1] for q in ('Ran', 'Lan', 'hipc', 'head')); lo < -.02 and bad.append(f'UNDER THE FLOOR {n} {f}: {lo:.2f}')
            for q in 'RL':
                a, b = J[q + 'an'][f - 1], J[q + 'an'][f]; d = np.hypot(*(b - a)[[0, 2]]); max(a[1], b[1]) < .08 and d > .06 and bad.append(f'SKATES {n} {q} {f}: {d * 100:.0f} cm')
    return bad
if __name__ == '__main__': r = check(json.load(open(sys.argv[1]))); print('\n'.join(r[:60])); print(len(r), 'issues')
