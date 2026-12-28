"""Performance for drawn characters (engine/drawn.py). An agent writes beats; this turns them into a pose for every frame.

  actor: {"art": "art/x.draw", "x": 0, "z": 0, "k": .0145, "over": {"amp": ["handarmN"]}, "beats": [...]}
  beats: {"f": 12, "pose": "guns", "over": 7, "ease": "snap"}     a pose from the art file; elbows, wrists and head arrive late
         {"f": 12, "to": {"turn": .1, "browN.y": -3}, "over": 6}  any channel, any time
         {"f": 12, "swap": {"mouth": "oh"}}                       change a drawing
         {"f": 12, "blink": 1}
         {"f": 0, "walk": {"to": 3, "steps": 6, "style": "strut"}}  walks and runs, planted feet: see engine/gait.py
         {"f": 0, "walk": {"to": [2, 8], "steps": 7}}             and 8 toward the camera, turning to face the way they go
         {"f": 0, "jump": {"to": 3, "high": 1.2}}                 likewise
         {"f": 60, "turn": "left"}                                three-quarter left or right, "front" or "back"; add "view": "side"
                                                                  for a profile, "via": "back" to go round the far side. The eyes go
                                                                  first, then every drawn view on the way, one drawing each
         {"f": 70, "ones": 8}                                     draw every frame for a while; otherwise acting is on twos
         {"f": 40, "pin": "armN", "prop": "amp", "at": [0, -4.2], "angle": 0, "over": 8, "until": 90}
  channels: bone names (degrees), BONE.dx .dy .sx .sy (move, stretch; -1 mirrors), NOODLE.lump .swell .arc .size, x y tip (whole figure), drop sway (hips over planted feet), turn pitch lid gx gy, PART.x .y .r
A view (NAME.front.draw ...) has its own version of each pose; one it lacks falls back to its rest pose. An actor may start with
"facing": "front" | "back" | "left" | "right" | "side left" | "side right".
Timing follows television practice: a pose change is three to five drawings that start fast and settle, and a held pose is
truly still. Nothing breathes or drifts unless a beat asks for it (actor "breath": 1 turns idle breathing on).
Check a scene:  python -m engine.act shots/NAME.json"""
import math, sys, json
import numpy as np
from . import drawn, gait
from .play import prop_x
def smooth(t): return t * t * (3 - 2 * t)
def snap(t):                                                                            # gather, go past, settle
    if t < .22: return -.07 * math.sin(math.pi * t / .44)
    u = (t - .22) / .78; return -.07 + 1.07 * (1 + 2.0 * (u - 1) ** 3 + 1.0 * (u - 1) ** 2)
def tv(t): return float(np.interp(t, (0, .25, .5, .75, 1), (0, .38, .84, 1.05, 1)))          # leaves at once, overshoots a hair, settles
EASE = dict(tv=tv, inout=smooth, snap=snap, out=lambda t: 1 - (1 - t) ** 3, linear=lambda t: t, **{'in': lambda t: t ** 2.2})
def angle(v): return math.atan2(v[1], v[0])
def wrapa(a): return (a + math.pi) % (2 * math.pi) - math.pi

def reach(art, rot, move, limb, target, world_end):
    """Two-bone IK in the drawing's own space. Keeps the elbow or knee on the side it was drawn."""
    u, l, e = limb; r = {k: v for k, v in rot.items() if k not in limb}; P = drawn.Pose(art, rot=r, move=move); par = art.bones[u][0]; M = P.M[par] if par else np.eye(3); base = math.atan2(M[1, 0], M[0, 0])
    a0, k0, w0 = art.bones[u][1], art.bones[l][1], art.bones[e][1]; A = P.at(u, a0); l1, l2 = np.hypot(*(k0 - a0)), np.hypot(*(w0 - k0)); d = np.asarray(target, float) - A; D = float(np.hypot(*d)); D2 = min(D, (l1 + l2) * .9995); D2 = max(D2, abs(l1 - l2) + 1e-3)
    side = np.sign((w0 - a0)[0] * (k0 - a0)[1] - (w0 - a0)[1] * (k0 - a0)[0]) or 1; al = math.acos(np.clip((l1 * l1 + D2 * D2 - l2 * l2) / (2 * l1 * D2), -1, 1)); th = angle(d) + side * al; K = A + l1 * np.array([math.cos(th), math.sin(th)]); T = A + d / max(D, 1e-6) * D2; ph = angle(T - K)
    ru = wrapa(th - base - angle(k0 - a0)); rl = wrapa(ph - base - ru - angle(w0 - k0)); return {u: ru, l: rl, e: wrapa(world_end - base - ru - rl)}, max(0, D - (l1 + l2))

def set_(art, rot, base, L, V, size):
    """Lay the first two bones of a limb along the vectors V, stretching or foreshortening them to fit."""
    u, l, e = L; a0, k0, w0 = (art.bones[b][1] for b in L); ru = wrapa(angle(V[0]) - angle(k0 - a0) - base); rl = wrapa(angle(V[1]) - angle(w0 - k0) - base - ru); size[u] = (float(np.hypot(*V[0]) / np.hypot(*(k0 - a0))), 1); size[l] = (float(np.hypot(*V[1]) / np.hypot(*(w0 - k0))), 1); return ru, rl, {u, l}
def posed(art, rot, move, L, q, size):
    """A leg whose knee and ankle are already known."""
    P = drawn.Pose(art, rot={k: v for k, v in rot.items() if k not in L}, move=move); par = art.bones[L[0]][0]; M = P.M[par]; base = math.atan2(M[1, 0], M[0, 0]); m = move.get(L[0], (0, 0)); A = P.at(par, art.bones[L[0]][1] + np.array(m)); K, T = np.array(q[:2]), np.array(q[2:4]); ru, rl, loose = set_(art, rot, base, L, (K - A, T - K), size); size[L[2]] = (q[5], q[6]); return {L[0]: ru, L[1]: rl, L[2]: wrapa(math.radians(q[4]) - base - ru - rl)}, loose
def swung(art, rot, L, q, size):
    """An arm swinging toward us or away. q[4] is how much of it to use."""
    e = q[4]; par = art.bones[L[0]][0]; base = rot.get(par, 0); s1 = {}; ru, rl, loose = set_(art, rot, base, L, (np.array(q[:2]), np.array(q[2:4])), s1); r0 = [rot.get(b, 0) for b in L]
    for b in L[:2]: size[b] = (1 + (s1[b][0] - 1) * e, 1)
    size[L[2]] = (1 + (q[5] - 1) * e, 1 + (q[6] - 1) * e); return {b: a + wrapa(t - a) * e for b, a, t in zip(L, r0, (ru, rl, 0))}, loose
def hang(art, P, v, k, face, rot, size, st, f):
    """Hair, hems and strings: a weight on the end of each is pulled back to where it is drawn, and is late."""
    for b, (kf, dp, most, give, air) in art.sways.items():
        a, tip = art.bones[b][1], art.bones[b][2]; far = np.array([v['x'] / k * air * face, v['y'] / k]); j, T = P.at(b, a) + far, P.at(b, tip) + far; q = st.get(b)
        if q is None or q[2] != face or np.hypot(*(T - q[0])) > 160: st[b] = [T.copy(), T * 0, face]; continue
        q[1] = (q[1] + (T - q[0]) * kf) * dp; q[0] = q[0] + q[1]; lag = q[0] - T
        if np.hypot(*lag) < .12 and np.hypot(*q[1]) < .12: q[0], q[1] = T.copy(), T * 0; continue
        d, w = T - j, q[0] - j; n = np.hypot(*d); top = math.radians(most); r = wrapa(angle(w) - angle(d)); rot[b] = rot.get(b, 0) + top * math.tanh(r / top); g = give * math.tanh(((w @ d) / n / n - 1) / max(give, 1e-6)); size[b] = (1 + g, 1 - .7 * g)      # flung up it spreads, hauled down it gathers
def eyes(shot, name, k):
    """The camera on any frame, for anyone who has to know how they are seen: f, where they stand -> picture right, and gait.lens."""
    from . import place
    def see(f, O):
        cam = place.camera(shot, f, {name: dict(x=O[0])})[0] if shot.get('cuts') and ('view' in shot['cuts'][0] or 'cam' in shot['cuts'][0]) else place.Cam.flat(1920, 1080, 0, -5, 20); r = cam.right * (1, 0, 1); return r / np.linalg.norm(r), gait.lens(cam, O, k)
    return see
def shorten(art, rot, move, limb, target, world_end, size):
    """A leg seen from the front or back: it aims at the foot and foreshortens."""
    u, l, e = limb; a0, w0 = art.bones[u][1], art.bones[e][1]; P = drawn.Pose(art, rot={k: v for k, v in rot.items() if k not in limb}, move=move); par = art.bones[u][0]; M = P.M[par]; base = math.atan2(M[1, 0], M[0, 0])
    d = np.asarray(target, float) - P.at(par, a0); q = float(np.hypot(*d) / np.hypot(*(w0 - a0))); size[u] = (q, 1); size[e] = (1 / q, 1); a = wrapa(angle(d) - angle(w0 - a0) - base); return {u: a, l: 0., e: wrapa(world_end - base - a)}

def solve(shot):
    P = play(shot)
    if shot.get('set') == 'paper': from . import stage_paper; P = stage_paper.solve(shot, P)
    return P
def play(shot):
    N = shot['frames']; out = [{} for _ in range(N)]
    for name, A in shot['actors'].items():
        way = seen(shot, A, heading(A, N)); takes = {v: perform(shot, name, A, v, way, N, shot.get('seed', 1)) for v in sorted({STATION[w][0] for w in way})}
        for f in range(N): out[f][name] = takes[STATION[way[f]][0]][f]
        if 'twos' in shot: continue                                                     # older scenes time their own exposures
        cuts = {c['from'] for c in shot['cuts']}; keep = [F[name] for F in out]; start = 0
        for f in range(N):
            if f in cuts or keep[f]['going'] or (f and (keep[f - 1]['going'] or way[f] != way[f - 1])): start = f
            out[f][name] = keep[start + (f - start) // 2 * 2]
    return out

STATION = {0: ('front', 0), 45: ('', 1), 90: ('side', 1), 180: ('back', 0), 270: ('side', -1), 315: ('', -1)}        # degrees round the body: drawing, way it looks
def station(to, side=False): return {'front': 0, 'back': 180, 'right': 90 if side else 45, 'left': 270 if side else 315}[to]
def route(fn, a, b, via=None):
    """The drawn views passed on the way from a to b, b included."""
    d = (b - a) % 360; d = d - 360 if d > 180 or (d == 180 and via != 'back') else d
    if via == 'back' and not any((a + q) % 360 == 180 for q in range(0, d, 1 if d > 0 else -1)): d = d - 360 if d > 0 else d + 360
    sg = 1 if d > 0 else -1; return [w for q in range(1, abs(d) + 1) if (w := (a + sg * q) % 360) in STATION and (w == b or drawn.view(fn, STATION[w][0]))]
def nearest(A, a):
    """The drawing that comes closest to being seen at angle a. A back is only a back when it is nearly square to us; on the slant the side reads better."""
    return min((w for w in STATION if drawn.view(A['art'], STATION[w][0])), key=lambda w: abs((w - a + 180) % 360 - 180) + (22 if w == 180 else 0))
def seen(shot, A, way):
    """A camera that has walked round the cast sees another side of them: the nearest one that has been drawn."""
    way, true = way
    for i, c in enumerate(shot['cuts']):
        if 'view' not in c: continue
        k = c['view'][0]; yaw = math.degrees(math.atan2(k[4] - k[1], k[3] - k[6]))
        end = shot['cuts'][i + 1]['from'] if i + 1 < len(shot['cuts']) else len(way)
        for f in range(c['from'], end):
            if true[f] is not None and abs(yaw) > 8: way[f] = nearest(A, true[f] + yaw)
            elif abs(yaw) >= 30: way[f] = nearest(A, way[f] + yaw)
    return way
def heading(A, N):
    """Which way the actor stands on every frame."""
    main = drawn.load(A['art']); s = A.get('facing', A.get('face', main.faces)); way = np.full(N, station(s.split()[-1], 'side' in s))
    at = [A.get('x', 0), A.get('z', 0)]; auto = []; true = [None] * N
    for b in sorted(A.get('beats', []), key=lambda b: b['f']):
        if 'walk' in b:
            to = b['walk']['to']; to = list(to) if isinstance(to, (list, tuple)) else [to, at[1]]; d = [to[0] - at[0], to[1] - at[1]]
            if isinstance(b['walk']['to'], (list, tuple)) and b['walk'].get('face') != 'keep':
                a = math.degrees(math.atan2(d[0], d[1])) % 360; auto.append({'f': b['f'], 'turn': None, 'at': nearest(A, a), 'true': a})
            at = to
        elif 'jump' in b and 'to' in b['jump']: at = [b['jump']['to'], at[1]]
        elif 'to' in b and 'x' in b['to']: at = [b['to']['x'], at[1]]
    for b in sorted([b for b in A.get('beats', []) if 'turn' in b] + auto, key=lambda b: b['f']):
        to = b['at'] if b['turn'] is None else station(b['turn'], b.get('view') == 'side')
        if not drawn.view(A['art'], STATION[to][0]): raise ValueError(f"{A['art']} has no {STATION[to][0]} view")
        for i, w in enumerate(route(A['art'], int(way[min(N - 1, b['f'])]), to, b.get('via'))): way[min(N, b['f'] + 2 + 2 * i):] = w
        true[b['f']:] = [b.get('true')] * (N - b['f'])
    return [int(w) for w in way], true

def perform(shot, name, A, view, way, N, seed):
    """The whole part played in one view's drawing. solve() picks the view to show on each frame."""
    out = [None] * N; rng = np.random.RandomState(seed)
    if 1:
        art = drawn.view(A['art'], view); main = drawn.load(A['art']); k = A.get('k', .0145); ch, sw = {}, {}; rest = art.poses['rest']; late = {b: i for L in art.limbs for i, b in enumerate(L)}; late['head'] = 1
        def track(c, v=0.0):
            if c not in ch: ch[c] = np.full(N, float(rest.get(c, v)))
            return ch[c]
        def key(c, f, v, over, ease):
            a = track(c, 1. if c.endswith(('.sx', '.sy', '.free')) else 0.); v0 = a[max(0, f - 1)] if f else a[0]; n = min(N - f, over)
            if n > 0: a[f:f + n] = [v0 + (v - v0) * EASE[ease]((i + 1) / over) for i in range(n)]
            a[f + max(n, 0):] = v
        def swap(slot, f, v): sw.setdefault(slot, [rest.get('@' + slot)] * N)[f:] = [v] * (N - f)
        track('x', A.get('x', 0)); track('z'); ch['z'][:] = A.get('z', 0); three = {b: np.full((N, 7), np.nan) for L in art.limbs for b in (L[2], L[2] + '@')}; prof = art if art.knees != 'toward' else drawn.view(A['art'], 'side') or main; see = eyes(shot, name, k)
        ch['x'][:] = A.get('x', 0); track('y'); feet = {L[2]: np.zeros((N, 3)) for L in art.limbs if L[2].startswith('foot')}; pins = []; stepping = np.zeros(N); ones = np.zeros(N); native = -1 if art.faces == 'left' else 1; look = [STATION[w][1] for w in way]; look[0] = look[0] or next((q for q in look if q), native)
        for f in range(1, N): look[f] = look[f] or look[f - 1]                          # seen from the front or back, the picture keeps the hand it had
        face = np.array(look) * native
        for b in sorted(A.get('beats', []), key=lambda b: b['f']):
            f = b['f']; over = b.get('over', 8); ez = b.get('ease', 'tv' if 'pose' in b else 'inout')
            if 'pose' in b:
                if b['pose'] not in main.poses: raise ValueError(f"{A['art']} has no pose {b['pose']}")
                for c, v in (art.poses.get(b['pose']) or {**{q: 0. for q in art.bones}, **art.poses['rest']}).items():
                    if c[0] == '@': swap(c[1:], min(N - 1, f + int(over * .45)), v)
                    else: key(c, min(N - 1, f + (late.get(c, 0) if over > 3 else 0)), v, over, ez)
            for c, v in b.get('to', {}).items(): key(c, f, v, over, ez)
            for s_, v in b.get('swap', {}).items(): swap(s_, f, v)
            if 'blink' in b:
                a = track('lid'); v0 = a[f]
                for i, q in enumerate((.6, 1, 1, .5) if not b.get('slow') else (.3, .6, .85, 1, 1, 1, 1, .85, .6, .3)):
                    if f + i < N: a[f + i] = v0 + (1 - v0) * q
            if 'jump' in b: gait.jump(b['jump'], f, N, art, ch, track, feet, k, stepping, face[min(N - 1, f + 2)])
            if 'walk' in b: gait.walk(b['walk'], f, N, art, ch, track, feet, k, stepping, np.concatenate([face[:f], np.full(min(2, N - f), face[min(N - 1, f + 2)]), face[f + 2:]]), (lambda s_, g: (sw.get(s_) or [rest.get('@' + s_)] * N)[g], swap), prof, see, three)
            if 'face' in b: flip(b, f, N, art, key, track, swap)
            if 'put' in b: put(b, f, art, key, track, over, ez)
            if 'turn' in b: turn(b, f, N, way, art, native, key, track)
            if 'ones' in b: ones[f:f + b['ones']] = 1
            if 'pin' in b: pins.append(b)
        for sp in ('spine', 'head'): track(sp)
        t = np.arange(N); br = np.sin(t / 24 * 2 * math.pi * .28 + rng.uniform(0, 6)); br = br * A.get('breath', 0); 'rise' in A and ch.__setitem__('spine.sx', track('spine.sx', 1.) + A['rise'] * br); ch['spine'] = ch['spine'] + .35 * br; ch['head'] = ch['head'] - .30 * np.roll(br, 3)
        w = {b: [0., 0.] for b in art.springs}; px = None; sw_ = {}; swing_ = {}; fore = None
        for f in range(N):
            v = {c: float(a[f]) for c, a in ch.items()}; rot = {b: math.radians(v.get(b, 0)) for b in art.bones}; hip = (v.get('sway', 0), v.get('drop', 0)); move = {'hip': hip}; short = 0; size = {}; loose = set()
            for L in art.limbs:
                if L[2] in feet and L[0] + '.dx' in v: move[L[0]] = (v[L[0] + '.dx'], v.get(L[0] + '.dy', 0))
            for L in art.limbs:
                if L[2] in feet and not math.isnan(three[L[2]][f][0]):                        # worked out in depth
                    R, loose_ = posed(art, rot, move, L, three[L[2]][f], size); rot.update(R); loose |= loose_
                elif L[2] in feet:
                    ox, oy, r = feet[L[2]][f]; r0 = art.bones[L[2]][1]; R, s = reach(art, rot, move, L, r0 + np.array([ox, oy]), math.radians(r))
                    if art.knees == 'toward': R, s = shorten(art, rot, move, L, r0 + np.array([ox, oy]), math.radians(r), size), 0
                    rot.update(R); short = max(short, s)
            for L in art.limbs:
                if L[2] not in feet and not math.isnan(three[L[2]][f][0]): R, loose_ = swung(art, rot, L, three[L[2]][f], size); rot.update(R); loose |= loose_
            for b in pins:
                f0, f1, n = b['f'], b['until'], b.get('over', 8); q = smooth(min(1, max(0, (f - f0 + 1) / n))) * (1 - smooth(min(1, max(0, (f - f1) / 5))))
                if q <= 0: continue
                L = next(L for L in art.limbs if L[0] == b['pin']); p = shot['props'][b['prop']]; T = np.array([(prop_x(p, min(f, f1)) + b['at'][0] - v['x']) * face[f], b['at'][1] - v['y']]) / k + art.ground; ones[f] = max(ones[f], prop_x(p, f) != prop_x(p, max(0, f - 1)))
                tip = -math.radians(v.get('tip', 0)); d = T - art.ground; T = art.ground + np.array([d[0] * math.cos(tip) - d[1] * math.sin(tip), d[0] * math.sin(tip) + d[1] * math.cos(tip)]); R, _ = reach(art, rot, move, L, T, math.radians(b.get('angle', 0)) + tip)
                for c, a in R.items(): rot[c] = rot[c] + wrapa(a - rot[c]) * q
            follow(art, ch, v, rot, sw_, f); lift = {b: drawn.lifted(art, b, math.radians(float(ch[b][min(N - 1, f + 2)])) if b in ch else 0, v.get(b + '.lift', 0)) for b in art.girdles}; roll = {b: v.get(b + '.roll', 0) for b in art.bones if b + '.roll' in v}      # the shoulder leads the arm by two frames
            P = drawn.Pose(art, rot=rot, move=move, size=size, lift=lift, loose=loose)
            for b, (st, dp, gain) in art.springs.items():
                q = P.at(art.bones[b][0], art.bones[b][1]) + np.array([v['x'] / k, v['y'] / k]); s = w[b]
                vel = 0 if px is None or b not in px else q[0] - px[b][0]; s[1] = (s[1] + st * (gain * .035 * vel - s[0])) * dp; s[0] += s[1]; rot[b] = rot.get(b, 0) + max(-.5, min(.5, s[0])); px = {**(px or {}), b: q}
            hang(art, P, v, k, float(face[f]), rot, size, swing_, f)
            if art.knees == 'toward' and len(feet) > 1:                                      # which leg is in front of the other: it changes only once they have really passed
                near = {b: three[b][f][5] for b in feet}; a_, b_ = sorted(near, key=lambda b: -near[b] if near[b] == near[b] else 0)[:2]; fore = None if near[a_] != near[a_] else a_ if near[a_] - near[b_] > .006 or fore is None else fore
            nud, tube = {}, {}
            for c, x in v.items():
                if '.' not in c: continue
                a_, k_ = c.split('.')
                if a_ in art.noodles: tube.setdefault(a_, {})[k_] = x
                elif k_ in ('lift', 'roll', 'free'): pass
                elif a_ in art.bones and k_ in ('dx', 'dy'): m_ = move.get(a_, (0, 0)); move[a_] = (x, m_[1]) if k_ == 'dx' else (m_[0], x)
                elif a_ in art.bones and k_ in ('sx', 'sy'):
                    if a_ not in loose: m_ = size.get(a_, (1, 1)); size[a_] = (x, m_[1]) if k_ == 'sx' else (m_[0], x)
                else: nud.setdefault(c.split('.')[0], {})[c.split('.')[1]] = x
            out[f] = dict(view=view, x=v['x'], y=v['y'], z=v['z'], loose=tuple(sorted(loose)), fore=fore, still={b: bool(three[b + '@'][f][1] == 1) for b in feet}, floor={b: (float(three[b + '@'][f][0]) if not math.isnan(three[b + '@'][f][0]) else 0.) for b in feet}, tip=v.get('tip', 0), k=k, rot=rot, move=move, size=size, face=int(face[f]), turn=v.get('turn', 0), pitch=v.get('pitch', 0), lid=v.get('lid', 0), gaze=(v.get('gx', 0), v.get('gy', 0)), swap={s_: a[f] for s_, a in sw.items()} | {s_[1:]: x for s_, x in rest.items() if s_[0] == '@' and s_[1:] not in sw}, nudge=nud, tube=tube, lift=lift, roll=roll, feet={n: tuple(a[f]) for n, a in feet.items()}, stepping=stepping[f], short=short)
        going = ones + stepping + (np.diff(ch.get('tip', np.zeros(N)), prepend=0) != 0) + (np.diff(ch['y'], prepend=ch['y'][0]) != 0) > 0
        for f in range(N): out[f]['going'] = bool(going[f])
    return out

def flip(b, f, N, art, key, track, swap):
    """The head looks the other way through a drawing of it from the front: lids drop, the chin swings low, the far side arrives.  {"face": "left"}
    With a skull (ball) to turn on, every frame of the turn is its own drawing: the features travel round the head, the eyes and nose lead, the chin
    dips through the middle and the head comes to rest a little past its mark. "over" is how many frames it takes."""
    sy, lid, dy = track('head.sy', 1.), track('lid'), track('head.dy'); s0 = 1 if sy[f] > 0 else -1; s1 = 1 if b['face'] == art.faces else -1
    if s0 == s1: return
    if any(b_[0] == 'head' for b_ in art.balls.values()) and '@look' in art.poses['rest']:
        n = b.get('over', 10); tn, pt = track('turn'), track('pitch'); hd = track('head'); l0 = lid[f]; side = art.poses['rest']['@look']; t0 = tn[f]
        for i in range(min(n + 4, N - f)):
            u = min(1, (i + 1) / n); q = s0 * (1 - 2 * EASE['inout'](u)); past = math.sin(math.pi * (i + 1 - n) / 5) * .10 if i >= n else 0; a = abs(q); g = f + i; arc = math.sin(math.pi * u)
            front = a < .5; sy[g] = 1. if q > 0 else -1.; swap('look', g, 'front' if front else side); tn[g] = (a * .80 if front else -(1 - a) * .80) + past + t0 * (1 - u); lid[g] = max(l0, .62 * arc ** .7); dy[g] += 9 * arc; pt[g] += .22 * arc; hd[g] += -s1 * 5 * arc
        sy[f + n:] = s1; swap('look', min(N - 1, f + n), side); return
    drawn_ = '@look' in art.poses['rest']; l0 = lid[f]
    for i, (s, l, y) in enumerate(((s0 * .90, .5, 4), (s0 * .97, .66, 9), (s1 * .90, .5, 5)) if drawn_ else ((s0 * .55, .8, 4), (s1 * .5, 1, 9), (s1 * .85, .6, 4))): a, z = f + 2 * i, min(N, f + 2 * i + 2); sy[a:z] = s; lid[a:z] = max(l0, l); dy[a:z] += y
    sy[f + 6:] = s1
    if drawn_: swap('look', f + 2, 'front'); swap('look', f + 4, art.poses['rest']['@look'])

def follow(art, ch, v, rot, st, f):
    """Joints break one after another: the wrist, then the fingers, are left behind by the swing and carry on past its end."""
    def world(b): p = art.bones[b][0]; return rot.get(b, 0) + (world(p) if p else 0)
    for b, (k, d, g) in art.follow.items():
        a = world(art.bones[b][0]); s = st.setdefault(b, [0., 0., a]); w = wrapa(a - s[2]); s[2] = a; s[1] = (s[1] + k * (-g * w - s[0])) * d; s[0] += s[1]; rot[b] = rot.get(b, 0) + .45 * math.tanh(s[0] / .45) * v.get(b + '.free', 1)      # a wrist only gives so far
def put(b, f, art, key, track, over, ez):
    """An arm sent to a place on the drawing: {"put": "armN", "elbow": [x, y], "at": [x, y], "hand": degrees}, 0 to the right, 90 down. The arm gives as rubber does.
    "firm": 1 holds the wrist and fingers stiff, for a blow or anything that touches; the next put lets them loose again."""
    L = next(L for L in art.limbs if L[0] == b['put']); J = [np.array(art.bones[q][1], float) for q in L]; T = np.array(art.bones[L[2]][2], float); R = [angle(J[1] - J[0]), angle(J[2] - J[1]), angle(T - J[2])]
    E, W = np.array(b['elbow'], float), np.array(b['at'], float); S0 = J[0]
    if L[0] in art.girdles:                                                             # aim from where the lifted shoulder will be
        for _ in range(4): J[0] = S0 + drawn.lifted(art, L[0], wrapa(angle(E - J[0]) - R[0]))
    for q in art.follow: key(q + '.free', f, 0. if b.get('firm') else 1., 2 if b.get('firm') else 4, 'linear')
    late = [0, 1, 2] if over > 5 and art.follow else [0, 0, 0]; over = max(1, over - late[2])
    a = [angle(E - J[0]) - R[0], angle(W - E) - R[1], math.radians(b['hand']) - R[2]]; r = [a[0], a[1] - a[0], a[2] - a[1]]
    for i, (q, v) in enumerate(zip(L, r)): now = track(q)[max(0, f - 1)]; v = math.degrees(v); key(q, f + late[i], v - 360 * round((v - now) / 360), over, ez)
    for q, v in ((L[0], np.hypot(*(E - J[0])) / np.hypot(*(J[1] - S0))), (L[1], np.hypot(*(W - E)) / np.hypot(*(J[2] - J[1])))): key(q + '.sx', f, float(v), over, ez)

def turn(b, f, N, way, art, native, key, track):
    """The eyes and head lead, the lids shut on the first drawing round, the body dips through the turn and settles on arrival."""
    if f + 2 >= N or way[f] == way[f + 2]: return
    end = f + 2
    while end + 1 < N and way[end + 1] != station(b['turn'], b.get('view') == 'side'): end += 1
    end += 0 if way[end] == station(b['turn'], b.get('view') == 'side') else 1; d = (way[f + 2] - way[f] + 180) % 360 - 180; sg = (1 if d > 0 else -1) * native * (STATION[way[f]][1] or 1)
    lid = track('lid'); v0 = lid[f]; gx0 = track('gx')[min(N - 1, end + 6)]; key('gx', f, sg, 2, 'out'); key('turn', f, .22 * sg, 2, 'out'); lid[f + 1:f + 6] = max(v0, .55); lid[f + 2:f + 4] = 1
    key('turn', f + 2, 0, 1, 'linear'); key('gx', end + 2, gx0 if abs(gx0) < 1 else 0, 3, 'out'); q = track('drop'); s = track('spine')
    for i, (y, a) in enumerate(((5, -2), (9, 3), (4, 1.5), (1.5, .5))):                       # weight: down through the turn, up into the pose
        at = f + 2 if i == 0 else end + 2 * (i - 1); to = end if i == 0 else at + 2; q[at:to] += y; s[at:to] += a

def pose(art, p): return drawn.Pose(art, rot=p['rot'], move=p['move'], size=p['size'], turn=p['turn'], pitch=p['pitch'], swap=p['swap'], lid=p['lid'], gaze=p['gaze'], nudge=p['nudge'], tube=p.get('tube', {}), lift=p.get('lift', {}), roll=p.get('roll', {}), loose=p.get('loose', ()), fore=p.get('fore'), eyes={n: dict(gaze=g) for n, g in p.get('look', {}).items()}, seed=p.get('seed', 0))
def check(shot, P=None):
    P = P or solve(shot); bad = []
    for n, A in shot['actors'].items():
        prev = None; quick = A.get('quick', [])
        for f, F in enumerate(P):
            p = F[n]; art = drawn.view(A['art'], p['view']); q = pose(art, p); c, s = math.cos(math.radians(p['tip'])), math.sin(math.radians(p['tip'])); R = np.array([[c, -s], [s, c]]); g = np.array(art.ground); cur = {}
            for b in [e for L in art.limbs for e in (L[1], L[2])] + ['head']: cur[b] = R @ ((q.at(b, art.bones[b][2]) - g) * (p['face'], 1)) + np.array([p['x'], p['y']]) / p['k']
            held = f > 1 and P[f - 1][n]['rot'] is P[f - 2][n]['rot']                            # on twos a new drawing covers two frames of travel
            if prev and p['view'] == prev[1]['view'] and p['face'] == prev[1]['face'] and (p['size'].get('head', (1, 1))[1] > 0) == (prev[1]['size'].get('head', (1, 1))[1] > 0) and p['y'] < 2 and prev[1]['y'] < 2 and f not in A.get('cuts', []):                                   # below the floor is off stage
                fast = any(a <= f < z for a, z in quick)
                for b, v in cur.items():
                    d = float(np.hypot(*(v - prev[0][b])))
                    if p['stepping'] and prev[1]['stepping'] and prev[2] and b in prev[2] and prev[2]['kept'] == (p['view'], p['face']): d = float(np.hypot(*(v - 2 * prev[0][b] + prev[2][b])))      # limbs in stride are fast; what must not happen is a sudden change
                    if d > (130 if fast else 75 if held else .092 * art.ground[1] if p['stepping'] else 40): bad.append(f'JUMP {n} {b} frame {f}: {d:.0f}px')
                if p['tip'] == 0 == p['y']:
                    for b, (ox, oy, r) in p['feet'].items():
                        o = prev[1]['feet'][b]
                        if oy == 0 == o[1] and r == 0 == o[2] and abs((ox * p['face'] + p['x'] / p['k']) - (o[0] * p['face'] + prev[1]['x'] / p['k'])) > .8: bad.append(f'SLIDE {n} {b} frame {f}')
            if any(p['still'].values()) and prev and any(prev[1]['still'].values()) and p['view'] == prev[1]['view']:      # in depth: a planted shoe has to stay where it is in the room, as the camera sees it
                from . import place
                C = place.camera(shot, f, F)[0]; spot = []
                for q_, cur_ in ((p, cur), (prev[1], prev[0])): O_ = np.array([q_['x'], 0, q_['z']]); K_ = C.scale(O_) * q_['k']; spot.append({b: C(O_) + (cur_[b] - np.array([q_['x'], q_['y']]) / q_['k']) * K_ for b in q_['still'] if q_['still'][b]})
                for b in spot[0]:
                    if b in spot[1] and (d := float(np.hypot(*(spot[0][b] - spot[1][b])))) > .012 * C.scale([p['x'], 0, p['z']]) * p['k'] * 460: bad.append(f'SLIDE {n} {b} frame {f}: {d:.1f}px in depth')
            if p['short'] > 3 and p['tip'] == 0: bad.append(f'LEG TOO SHORT {n} frame {f}: {p["short"]:.0f}px')
            prev = cur, p, prev and {**prev[0], 'kept': (prev[1]['view'], prev[1]['face']) if prev[1]['stepping'] else None}
    return bad
def timing(shot, P=None):
    """How each actor is timed while acting: share of frames that are a new drawing, and how long the holds last."""
    P = P or solve(shot); L = []
    for n in shot['actors']:
        S = [repr([{b: round(a, 4) for b, a in F[n]['rot'].items()}, F[n]['move'], round(F[n]['x'], 4), F[n]['y'], F[n]['tip'], F[n]['face'], F[n]['view']]) for F in P]; act = [f for f in range(1, len(P)) if not P[f][n]['stepping']]; new = [f for f in act if S[f] != S[f - 1]]; g = [(b - a) / shot['fps'] for a, b in zip(new, new[1:]) if b - a > 5]
        L.append(f'{n}: new body drawing on {len(new) / max(1, len(act)):.0%} of acting frames; typical hold {np.median(g) if g else 0:.1f} s')
    return L

class Stage:
    """Puts drawn characters into a set. The set module supplies backdrop, inside, front, Eye and its props."""
    def __init__(s, shot, plates):
        from . import stage_garage as G; s.shot, s.G = shot, G; G.LINE_K = shot.get('setline', .5); s.art = {k: drawn.load(a['art']) for k, a in shot['actors'].items()}
    def actor(s, c, n, p, x, only=None):
        a = drawn.view(s.shot['actors'][n]['art'], p['view']); G = s.G; K = G.persp(p['z']); e = G.Eye(c, x); g = e(p['x'], 0, p['z']); c.save(); c.translate(float(g[0]), float(g[1] + p['y'] * K)); c.rotate(p['tip']); c.scale(K * p['k'] * p['face'], K * p['k']); c.translate(-a.ground[0], -a.ground[1]); drawn.draw(c, a, pose(a, p), only, skip=('shadow',)); c.restore()
    def shade(s, c, p, x, n):
        G = s.G; K = G.persp(p['z']) * p['k']; g = G.Eye(c, x)(p['x'], 0, p['z']); fx = [q[0] for q in p['feet'].values()]; lo, hi = min(fx + [0]) - 88, max(fx + [0]) + 80; lo, hi = (lo, hi) if p['face'] > 0 else (-hi, -lo); hh = 1 / (1 + abs(p['y'])); c.drawOval(G.skia.Rect.MakeLTRB(float(g[0] + lo * K), float(g[1] - 14 * K), float(g[0] + hi * K), float(g[1] + 13 * K)), G.paint('#3f3350', .30 * hh * (abs(p['tip']) < 20)))
    def draw(s, c, f, P):
        G, shot = s.G, s.shot; W, H = shot['size']; q, (x, y, w) = G.camera(shot, f); z = W / w
        if 'follow' in q: x += P[q['follow']]['x']
        for a, amt, n in shot.get('shake', []):
            if 0 <= f - a < n: h = amt * (1 - (f - a) / n) ** 2; x += h * math.sin((f - a) * 2.9); y += h * math.cos((f - a) * 3.7)
        c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-x, -y); soft = max(0, min(1, (13 - w) / 6)) * .035
        if soft > .004: c.saveLayer(None, G.skia.Paint(ImageFilter=G.skia.ImageFilters.Blur(soft, soft)))
        for part in (G.backdrop, G.inside, G.front): part(c, x)
        if soft > .004: c.restore()
        cast = [k for k in s.art if k in P]; [s.shade(c, P[k], x, k) for k in cast]; items = [(P[k]['z'], 'act', k) for k in cast] + [(p['z'], 'prop', n) for n, p in shot.get('props', {}).items()]
        for _, kind, n in sorted(items):
            if kind == 'act': s.actor(c, n, P[n], x); continue
            getattr(G, n)(c, x, shot['props'][n], f)
            for k in cast:
                o = shot['actors'][k].get('over', {}).get(n)
                if o and any(a <= f < b for a, b in o['when']): s.actor(c, k, P[k], x, o['parts'])
        c.restore()
        if q.get('lens') == 'glow':                                                       # the dreamy vignette
            r = W * .60; c.save(); c.translate(W / 2, H * .47); c.scale(1, H / W * 1.12); c.drawCircle(0, 0, W * 1.4, G.skia.Paint(AntiAlias=True, Shader=G.skia.GradientShader.MakeRadial(G.skia.Point(0, 0), r, [G.col('#fffaf0', 0), G.col('#fffaf0', 0), G.col('#fffaf0', .62), G.col('#fffdf8', .96)], [0, .62, .84, 1]))); c.restore()
        a, b = shot.get('fade', [0, 0]); N = shot['frames']; dk = max(1 - f / a if a else 0, 1 - (N - 1 - f) / b if b else 0, 0)
        if dk > 0: c.drawRect(G.skia.Rect(0, 0, W, H), G.paint('#0d0608', smooth(min(1, dk))))
if __name__ == '__main__': shot = json.load(open(sys.argv[1])); P = solve(shot); r = check(shot, P); print('\n'.join(r[:60] + timing(shot, P))); print('issues:', len(r))
