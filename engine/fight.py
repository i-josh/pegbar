"""Fights. An agent writes who strikes whom, when, and where the camera is; this works out the rest. Scene "kind": "fight".

  actors: {"ren": {"art": "art/ren.fighter.json", "keys": [{"f": 40, "pose": "cross", "x": .4, "yaw": 0, "ease": "hit",
             "hit": {"by": "RH", "on": "kai", "part": "head"}}], "face": [{"f": 0, "mood": "focus"}]}}
     moods and face muscles are in engine/acting.py; a fighter who is struck, blocks or strikes reacts even with no face key
     poses are in art/fight.poses, key options in engine/body.py. "hit" bends the pose so the fist or foot truly lands.
  time:   {"holds": [[40, 5]], "slow": [[300, 330, .4]]}      hit-stop and slow motion; everything is written in story frames
  cuts:   [{"from": 0, "on": "mid", "fy": .3, "keys": [{"f": 0, "az": 0, "el": 4, "dist": 6, "fov": 38, "roll": 0, "at": [0, 0, 0]}]}]
     the camera circles its subject (an actor, "mid", or null for the world centre): az 0 looks from the front of the set
  wind:   [speed, lift, across]: it always meets a fighter head on, so hair and cloth trail behind and never hide a face
  fx:     see engine/fx.py; also {"kind": "aura", "on": "ren"}, {"kind": "glow", "on": "ren", "joint": "Rwr"},
     {"kind": "speed", "mode": "pan|radial"}, {"kind": "void", "colors": [..]} (the world gives way to pure motion),
     {"kind": "slam", "at": [..]} (impact drawings; they invert once, never strobe), {"kind": "white", "life": 12}, {"kind": "shake", "amt": 20, "life": 12}
Smears on fast fists and feet, trailing hair and cloth, ground shadows and hit vibration come by themselves.
Check a scene:  python -m engine.fight shots/NAME.json"""
import sys, json, math
from multiprocessing import get_context
import numpy as np, skia, shapely
from . import acting, body, cloth, fx as FX, stage_temple as T
from .body import V
from .draw import paint
from .figure import Figure, path, loops, design, UNIT
JOINT = dict(RH='Rwr', LH='Lwr', RF='Ran', LF='Lan'); PART = dict(head=('head', .135), chest=('top', .15), gut=('mid', .13), guard=('Lwr', .06), guardR=('Rwr', .06), fist=('Rwr', .10), fistL=('Lwr', .10), shoulder=('Rsh', .08))
def clock(shot):
    """Story time shown on each frame of film, and how long that frame has been held."""
    n = shot['story']; t = 0.; out, held = [], []; H = dict((a, b) for a, b in shot.get('time', {}).get('holds', [])); slow = shot.get('time', {}).get('slow', [])
    while t < n:
        out.append(t); held.append(0); k = [f for f in H if t >= f - 1e-6 and t < f + 1]
        for f in k:
            out[-1] = float(f); 
            for i in range(H.pop(f)): out.append(float(f)); held.append(i + 1)
            t = float(f)
        r = next((r for a, b, r in slow if a <= t < b), 1.); t += r
    return np.array(out), held
def first(tau, f): return int(np.searchsorted(tau, f - 1e-6))
def tracks(shot):
    K = {n: body.Track(A['keys']) for n, A in shot['actors'].items()}; col = {c: i for i, c in enumerate(body.ORDER)}; bad = []; blows = sorted({h for tr in K.values() for h in tr.hits})
    for tr in K.values(): tr.hits = blows
    for n, tr in K.items():
        for i, k in enumerate(tr.keys):
            if 'hit' not in k: continue
            h = k['hit']; j, r = PART[h.get('part', 'head')]; O = body.solve(K[h['on']].at(k['f']))['J']; tgt = O[j]; by = h['by']; err = 9
            for _ in range(14):                                                         # move the fist, not the body, until it lands
                S = body.solve(tr.at(k['f'])); J = S['J'][JOINT[by]]; way = UNIT(tgt - S['J']['top' if by[1] == 'H' else 'hip']); goal = tgt - way * (r + (.07 if by[1] == 'H' else .06)) + np.array(h.get('off', (0, 0, 0))); e = goal - J; err = float(np.linalg.norm(e)); B = S['R']['hands'] if by[1] == 'H' else S['R']['root']
                for q in range(3): tr.v[i][col[(by, q)]] += .8 * float(e @ B[q])
            if err > .07: bad.append(f'MISS {n} frame {k["f"]}: {by} stops {err:.2f} m short of {h["on"]} {h.get("part", "head")}')
    return K, bad
def person(a):
    """One fighter for the whole film: body, cloth, expression, smears."""
    shot, n, tau, held, loose = a; N = len(tau); K, _ = tracks(shot); tr = K[n]; wd = np.array(shot.get('wind', [2.3, .15, -.5]), float); out = []
    A = shot['actors'][n]; D = design(A['art']); tele = {first(tau, k['f']) for k in tr.keys if k.get('cut')}; at = lambda d: body.solve(tr.at(float(np.interp(d, np.arange(N), tau)))); Sk = [body.solve(tr.at(t)) for t in tau]; Fw = np.array([-S['R']['root'][0] for S in Sk]); Fw = np.stack([np.convolve(np.pad(Fw[:, q], 12, 'edge'), np.ones(25) / 25, 'valid') for q in range(3)], 1) * np.linalg.norm(wd[:2]) * V(1, 1, .4) + V(0, wd[1], wd[2]); wind = lambda t, Fw=Fw: Fw[int(min(N - 1, max(0, t * 24)))] * (.75 + .25 * math.sin(t * 1.9) + .15 * math.sin(t * 4.3 + 1)); C = [{}] * N if not loose else cloth.simulate(lambda d: at(d) if abs(d - round(d)) > 1e-6 else Sk[int(min(N - 1, round(d)))], N, D['cloth'], D, wind, tele)
    ks = [first(tau, k['f']) for k in tr.keys if k.get('cut')]; v = s = np.zeros(3); hp = None
    blows = sorted([(k['f'], 'struck' if k['hit'].get('part', 'head') in ('head', 'chest', 'gut', 'shoulder') else 'brace') for o, t2 in K.items() if o != n for k in t2.keys if k.get('hit') and k['hit']['on'] == n] + [(k['f'], 'give') for k in tr.keys if k.get('hit')])
    Lk = acting.looks(A.get('face', []), tau, {first(tau, c['from']) for c in shot['cuts']}, blows)
    for f in range(N):
        S = Sk[f]; h = S['J']['head']; vel = np.zeros(3) if hp is None or f in tele else (h - hp) * 24; hp = h; tgt = -vel * .09; n_ = np.linalg.norm(tgt); tgt = tgt * min(1, .8 / (n_ + 1e-9)); v = (v + (tgt - s) * .35) * .72; s = s + v; S['sway'] = s; S['wind'] = Fw[f] * .05; S['clock'] = f / 24 * 5
        if held[f] and any(k.get('hit') and k['f'] == tau[f] for o, t2 in K.items() if o != n for k in t2.keys): j = V(.022, .008, 0) * (1 if held[f] % 2 else -1) * max(0, 1 - held[f] / 7); S = dict(S, J={q: p + j for q, p in S['J'].items()})
        Z = []; t0 = max([tau[k] for k in ks if k <= f] + [0]); ts = [max(t0, tau[f] - q) for q in (2.1, 1.75, 1.4, 1.05, .7, .35, 0)]
        if held[f] < 2:
            B = [body.solve(tr.at(t))['J'] for t in ts]
            for j in ('Rwr', 'Lwr', 'Ran', 'Lan'):
                Q = np.array([b[j] for b in B]); H = np.array([b['hip'] for b in B]); rel = Q - H; sp = np.linalg.norm(rel[-1] - rel[-4])
                if sp > (.17 if j[1:] == 'wr' else .27): Z.append((j, Q + (.05 * UNIT(Q[-1] - np.array(B[-1][j[0] + ('el' if j[1:] == 'wr' else 'kn')]))), min(1, (sp - .12) / .3)))
        out.append(dict(S=S, cloth=C[f], look=Lk[f], smear=Z))
    return out
def solve(shot, loose=True):
    """loose=False leaves out hair and cloth and is quicker."""
    tau, held = clock(shot); N = len(tau); shot['frames'] = N; K, bad = tracks(shot); shot['_bad'] = bad; P = [dict(t=float(t), actors={}, held=h) for t, h in zip(tau, held)]; cutf = [first(tau, c['from']) for c in shot['cuts']]
    args = [(shot, n, tau, held, loose) for n in K]
    if loose:
        with get_context('spawn').Pool(len(args)) as pool: R = pool.map(person, args)
    else: R = [person(a) for a in args]
    for n, r in zip(K, R):
        for f in range(N): P[f]['actors'][n] = r[f]
    for i, c in enumerate(shot['cuts']):                                                # cameras
        a, b = cutf[i], (cutf[i + 1] if i + 1 < len(cutf) else N); on = c.get('on', 'mid'); ch = ['az', 'el', 'dist', 'fov', 'roll']; dflt = dict(az=0, el=4, dist=6, fov=38, roll=0, at=[0, 0, 0]); rows = []; st = dict(dflt)
        for k in c['keys']: st.update(k); rows.append([st[q] for q in ch] + list(st['at']))
        X = np.array([k['f'] for k in c['keys']], float); Y = np.array(rows, float); d = np.zeros_like(Y)
        if len(X) > 2:
            h = np.diff(X)[:, None]; dv = np.diff(Y, axis=0) / h
            for j in range(1, len(X) - 1): ok = dv[j - 1] * dv[j] > 0; d[j][ok] = 2 / (1 / dv[j - 1][ok] + 1 / dv[j][ok])
        G = np.array([V(0, .9, 0) if on is None else P[f]['actors'][on]['S']['J']['hip'] if on != 'mid' else np.mean([p['S']['J']['hip'] for p in P[f]['actors'].values()], 0) for f in range(a, b)]); fy = c.get('fy', .3); G[:, 1] = .9 + (G[:, 1] - .9) * fy; w = c.get('soft', 5); pad = np.pad(G, ((w, w), (0, 0)), 'edge'); kr = np.hanning(2 * w + 3)[1:-1]; kr /= kr.sum(); G = np.stack([np.convolve(pad[:, q], kr, 'valid') for q in range(3)], 1)
        for f in range(a, b):
            t = min(max(tau[f], X[0]), X[-1]); j = min(max(0, int(np.searchsorted(X, t, 'right')) - 1), max(0, len(X) - 2))
            if len(X) == 1: y = Y[0]
            else: h = X[j + 1] - X[j]; u = (t - X[j]) / h; y = (2 * u ** 3 - 3 * u ** 2 + 1) * Y[j] + (u ** 3 - 2 * u ** 2 + u) * h * d[j] + (3 * u ** 2 - 2 * u ** 3) * Y[j + 1] + (u ** 3 - u ** 2) * h * d[j + 1]
            az, el = math.radians(y[0]), math.radians(y[1]); tg = G[f - a] + y[5:8]; pos = tg + y[2] * V(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); pos[1] = max(.06, pos[1]); P[f]['cam'] = (pos, tg, float(y[4]), float(y[3])); P[f]['cut'] = i
    shot['_born'] = [first(tau, e['f']) for e in shot.get('fx', [])]; return P
def check(shot, P=None):
    P = P or solve(shot, False); bad = list(shot['_bad']); names = list(shot['actors']); tau = [p['t'] for p in P]
    for n in names:
        tele = {first(np.array(tau), k['f']) for k in shot['actors'][n]['keys'] if k.get('cut')}
        for f in range(1, len(P)):
            a, b = P[f - 1]['actors'][n]['S']['J'], P[f]['actors'][n]['S']['J']; d = float(np.linalg.norm(b['hip'] - a['hip']))
            if d > 1.0 and f not in tele: bad.append(f'JUMP {n} frame {f}: {d:.2f} m')
            for q in 'RL':
                for i, j, l in (('sh', 'el', 'upper'), ('el', 'wr', 'fore'), ('hp', 'kn', 'thigh'), ('kn', 'an', 'shin')):
                    r = float(np.linalg.norm(b[q + i] - b[q + j])) / body.SIZE[l]
                    if not .97 < r < 1.09: bad.append(f'OFF MODEL {n} frame {f}: {q} {l} is {r:.2f} of its length')
            lo = min(b[q][1] for q in ('Ran', 'Lan', 'hip', 'head')); lo < .0 and bad.append(f'UNDER THE FLOOR {n} frame {f}: {lo:.2f}')
        slips = [(a['f'], b['f']) for a, b in zip(shot['actors'][n]['keys'], shot['actors'][n]['keys'][1:]) if b.get('ease') == 'out' or b.get('slide') or b.get('cut')]
        for f in range(1, len(P)):
            if any(a - 1 <= tau[f] <= b + 1 for a, b in slips): continue
            for q in 'RL':
                a, b = (p['actors'][n]['S']['J'][q + 'an'] for p in (P[f - 1], P[f])); d = float(np.hypot(*(b - a)[[0, 2]]))
                if max(a[1], b[1]) < .085 and d > .05: bad.append(f'SKATES {n} {q} foot frame {f}: {d * 100:.0f} cm along the floor')
        if P[0]['actors'][n]['cloth']:
            for q in design(shot['actors'][n]['art'])['cloth']: bad += [f'{n}: {m}' for m in cloth.check(q, [p['actors'][n]['cloth'][q['name']] for p in P], [p['actors'][n]['S'] for p in P])]
    if len(names) == 2:
        for f, p in enumerate(P):
            a, b = (p['actors'][n]['S']['J'] for n in names)
            for q in ('hip', 'mid', 'head'):
                if np.linalg.norm(a[q] - b[q]) < .20: bad.append(f'INSIDE EACH OTHER frame {f}: {q}'); break
    return bad
class Stage:
    def __init__(s, shot, plates): s.shot = shot; s.set = T.Set(plates); s.fig = {n: Figure(a['art']) for n, a in shot['actors'].items()}
    def shadow(s, c, cam, S):
        J = S['J']; g = lambda p: (p - T.SUN * (max(0, p[1]) / T.SUN[1]))[[0, 2]]; B = [('hip', 'top', .13), ('top', 'head', .09), ('head', 'head', .15)] + [(q + a, q + b, r) for q in 'RL' for a, b, r in (('sh', 'el', .05), ('el', 'wr', .045), ('hp', 'kn', .10), ('kn', 'an', .08), ('an', 'an', .09))]
        G = shapely.union_all([shapely.LineString([g(J[a]), g(J[b]) + 1e-3]).buffer(r, 6) for a, b, r in B]); L = []
        for l in loops(shapely.affinity.scale(G, 100, 100, origin=(0, 0))):
            q, z = cam.proj(np.stack([l[:, 0] / 100, np.full(len(l), .005), l[:, 1] / 100], 1)); z.min() > .2 and L.append(q)
        L and c.drawPath(path(L), paint('#432a48', .50))
    def draw(s, c, f, P):
        shot = s.shot; W, H = shot['size']; E = [(e, f - b) for e, b in zip(shot.get('fx', []), shot['_born']) if f >= b]; live = lambda k, d=1: [(e, a) for e, a in E if e['kind'] == k and a < e.get('life', d)]; pos, tg, roll, fov = P['cam']; sh = np.zeros(2)
        for e, a in live('shake', 12): k = e.get('amt', 20) * (1 - a / e.get('life', 12)) ** 1.6; sh += k * np.array([math.sin(a * 2.4 + 1), math.cos(a * 3.1)]); roll += k * .03 * math.sin(a * 2.9)
        cam = body.Camera(pos, tg, roll, fov, (W, H), sh); L = cam.R @ T.SUN; l2 = UNIT(np.array([L[0], -L[1]])); A = P['actors']; xy = lambda p: tuple(map(float, cam.proj(np.array(p, float))[0])); where = lambda e: A[e['on']]['S']['J'][e.get('joint', 'mid')] if 'on' in e else np.array(e.get('at', tg), float)
        slam = next(((e, a) for e, a in live('slam', 2)), None); void = next(((e, a) for e, a in live('void')), None); tint = None
        if slam: e, a = slam; dark = a >= e.get('life', 2) / 2; FX.slam(c, (W, H), xy(where(e)), f, '#120912' if dark else '#fffaf0', '#fff6e6' if dark else '#1a0c14'); tint = ('#fff6e6', '#120912', '#e8402c') if dark else ('#160b14', '#fffaf0', '#e8402c')
        elif void:
            e, a = void; q = e.get('colors', ['#ffd9a0', '#e2604a', '#4a1f4c']); m = xy(where(e)); c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(*m), W * .75, [skia.Color(*(int(h[i:i + 2], 16) for i in (1, 3, 5))) for h in q], [0, .45, 1]))); FX.speed(c, (W, H), f, e.get('mode', 'pan'), m, e.get('ang', 0) + math.radians(roll), q[0], 1.6, .75); FX.speed(c, (W, H), f + 999, e.get('mode', 'pan'), m, e.get('ang', 0) + math.radians(roll), q[2], 1.1, .5)
        else:
            s.set.back(c, cam)
            for e, a in E:
                if e['kind'] == 'crack': FX.crack(c, cam, e, a, l2)
            for e, a in E:
                if e['kind'] == 'ring' and e.get('normal', [0, 1, 0])[1] > .7: FX.ring(c, cam, e, a, l2)
            for n in A: s.shadow(c, cam, A[n]['S'])
        dep = lambda p: float(-cam.view(np.asarray(p, float))[2]); items = [] if slam or void else [(d, fn) for d, fn in s.set.props(cam)]
        for e, a in live('speed'):
            if e.get('behind'): items.append((90, lambda c, e=e, a=a: FX.speed(c, (W, H), f, e.get('mode', 'pan'), xy(where(e)), e.get('ang', 0) + math.radians(roll), e.get('color', '#fff0d0'), e.get('dens', 1), e.get('a', .7))))
        for n, q in A.items():
            def go(c, n=n, q=q):
                if dep(q['S']['J']['mid']) < .35: return
                for e, a in live('aura', 60):
                    if e['on'] == n and not slam: FX.aura(c, cam, e, a, l2, q['S'])
                F = s.fig[n].build(cam, q['S'], q['cloth'], q['look']); col = s.shot['actors'][n].get('trail', '#ffb060')
                if not slam: [FX.smear(c, cam, Z, .075 if j[1:] == 'wr' else .10, col, a=.55 + .4 * k, seed=f) for j, Z, k in q['smear'] if dep(Z[-1]) > dep(q['S']['J']['mid'])]
                F.draw(c, T.SUN, tint)
                if not slam: [FX.smear(c, cam, Z[:-1], .075 if j[1:] == 'wr' else .10, col, a=.55 + .4 * k, seed=f) for j, Z, k in q['smear'] if dep(Z[-1]) <= dep(q['S']['J']['mid'])]
            items.append((dep(q['S']['J']['mid']), go))
        if not slam:
            for e, a in E:
                if e['kind'] in ('dust', 'debris') or (e['kind'] == 'ring' and e.get('normal', [0, 1, 0])[1] <= .7): items.append((dep(e['at']) + e.get('push', 0), lambda c, e=e, a=a: FX.KINDS[e['kind']](c, cam, e, a, l2)))
        for d, fn in sorted(items, key=lambda t: -t[0]): d > .3 and fn(c)
        if not slam:
            if not void: s.embers(c, cam, f, tg)
            for e, a in E:
                if e['kind'] in ('star', 'bolts'): FX.KINDS[e['kind']](c, cam, dict(e, at=where(e)), a, l2)
            for e, a in live('glow', 30): k = min(1, a / 5, (e.get('life', 30) - a) / 4); FX.glow(c, cam, where(e), e.get('size', .6) * (1 + .12 * math.sin(a * 2.3)) * max(.1, k), e.get('color', '#ff9a3c'), .85 * k)
            for e, a in live('speed'):
                if not e.get('behind'): FX.speed(c, (W, H), f, e.get('mode', 'pan'), xy(where(e)), e.get('ang', 0) + math.radians(roll), e.get('color', '#fff0d0'), e.get('dens', 1), e.get('a', .7))
            sx, sy = W / 2 + l2[0] * W * .7, H / 2 + l2[1] * H * .9; c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kPlus, Shader=skia.GradientShader.MakeRadial(skia.Point(float(sx), float(sy)), W * .9, [skia.Color(255, 176, 96, 62), skia.Color(255, 140, 90, 0)])))
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), W * .68, [skia.Color(30, 10, 40, 0), skia.Color(30, 10, 40, 0), skia.Color(30, 10, 40, 110)], [0, .62, 1])))
        for e, a in live('white', 12): c.drawRect(skia.Rect(0, 0, W, H), paint(e.get('color', '#fffaf0'), (1 - a / e.get('life', 12)) ** 1.5 * e.get('a', 1)))
        a, b = shot.get('fade', [0, 0]); N = shot['frames']; dk = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0); dk > 0 and c.drawRect(skia.Rect(0, 0, W, H), paint('#0d0608', min(1, dk)))
        if shot.get('bars', 0): h = H * shot['bars']; c.drawRect(skia.Rect(0, 0, W, h), paint('#0a0508')); c.drawRect(skia.Rect.MakeLTRB(0, H - h, W, H), paint('#0a0508'))
    def embers(s, c, cam, f, tg):
        r = np.random.RandomState(4); B = V(9, 5, 9); P0 = r.uniform(0, 1, (70, 3)) * B; v = r.uniform(.6, 1.4, 70)[:, None] * V(-1.3, .10, .2); t = f / 24; P = (P0 + v * t + .25 * np.sin(t * 1.7 + P0 * 3) - tg) % B - B / 2 + tg; P[:, 1] = np.abs(P[:, 1]); q, z = cam.proj(P)
        for i in range(70):
            if z[i] > .5: k = min(9, cam.F / z[i] * .016); a = t * 4 + i; O = q[i] + np.array([[math.cos(a) * k, math.sin(a) * k], [-math.sin(a) * k * .4, math.cos(a) * k * .4], [-math.cos(a) * k, -math.sin(a) * k], [math.sin(a) * k * .4, -math.cos(a) * k * .4]]); c.drawPath(path([O]), paint('#ffcf8a' if i % 3 else '#d8603c', .85))
if __name__ == '__main__': shot = json.load(open(sys.argv[1])); P = solve(shot); r = check(shot, P); print('\n'.join(r[:50])); print(f'{len(P)} frames, {len(P) / shot["fps"]:.1f} s; issues: {len(r)}')
