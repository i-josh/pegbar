"""A film from one page of plain lines. Whoever writes it, a person or an AI, says who is where, what they do and feel, how near the camera is and what the light is;
the engine works out the rest: steps, stops, arcs, blinks, the swing of a lantern, light, sea, footsteps and music.

  title The Meeting
  place sea road
  music waltz                                    waltz, sad, quiet, none

  shot arrive: 6s, wide, dusk, push              a name; seconds; a size; a light; the camera. Also rain, follow NAME, and between shots a cut
    lighthouse dark at 88                        things of the place. Places across the picture run from 0 (left edge) to 100 (right edge)
    harl stands at 72 facing left, holding lantern low
    oriel walks right from -8 to 42              no second in front: how the shot begins. The first named stands furthest back
    1.5 harl looks at oriel                      a second in front: when it happens in this shot
    3   harl feels happy
    3.4 harl does wave
    5   mark tune                                the tune comes in here;  mark swell: the full chord opens here

`python direct.py words` lists every word there is. What a script asks for and the engine cannot do is said with its line, and nothing is drawn."""
import difflib, math, re
from types import SimpleNamespace as NS
import numpy as np
from . import face
from .arms import Act, POSES, stroll
from .stride import Gait, dup, mix
FPS = 24
SIZES = dict(far='small figures in the whole place', wide='two people from head to foot, with room', full='one person from head to foot', medium='from the waist up', close='a face')
LIGHTS = dict(sunset=(.18, '6673ad', '4a4f86'), dusk=(.42, '6673ad', '4a4f86'), evening=(.60, '5f6bab', '444a80'), night=(.86, '4a5894', '30376a'))
MOVES = dict(still='', push='slowly closer', pull='slowly back')
FEELS = dict(calm='', content='smile:.45', happy='smile:.85,brow:.15', delighted='smile:1,brow:.3', surprised='wide:.95,brow:.4,drop:.5', suspicious='squint:.95,frown:.25', worried='worry:.9,brow:.2', sad='worry:.75,shut:.22', cross='frown:.95,squint:.3', tired='shut:.45,worry:.3', asleep='shut:1', laughing='smile:1,shut:1,drop:.4')
VERBS = {'stands': 'NAME stands at 40 [facing us|left|right] [holding lantern [low|high]] [feeling FEELING] [looking WHERE]', 'walks': 'NAME walks right|left from 10 [to 60] [holding lantern] [feeling FEELING];  later in a shot: 2 NAME walks to 60',
         'looks': '2 NAME looks left|right|up|down|at us|at NAME  (the head turns)', 'glances': '2 NAME glances left|right|up|down|at us  (only the eyes)', 'feels': '2 NAME feels FEELING', 'does': '2 NAME does POSE  (one arm; it stays until the next)', 'rests': '2 NAME rests  (the arm comes down)',
         'lifts': '2 NAME lifts lantern', 'lowers': '2 NAME lowers lantern', 'nods': '2 NAME nods', 'blinks': '2 NAME blinks'}
def near(w, words): m = difflib.get_close_matches(w, list(words), 1, .5); return f'; did you mean {m[0]}?' if m else '; there is ' + ', '.join(words)
class Fault(Exception): pass
def read(text, book):
    """The page as shots. Everything wrong with it is gathered and told at once."""
    F = NS(title='untitled', place=None, music='waltz', shots=[]); bad = []; S = None; hands = {}
    for no, raw in enumerate(text.split('\n'), 1):
        ln = raw.split('#')[0].strip()
        if not ln: continue
        try:
            w = re.sub(r'[,;]', ' ', ln).split(); h = w[0].lower()
            if h == 'title': F.title = ln[5:].strip()
            elif h == 'place':
                p = ' '.join(w[1:]).lower()
                if p not in book.places: raise Fault(f'no place called {p}' + near(p, book.places))
                F.place = p
            elif h == 'music':
                F.music = w[1].lower()
                if F.music not in ('waltz', 'sad', 'quiet', 'none'): raise Fault(f'no music called {F.music}' + near(F.music, ('waltz', 'sad', 'quiet', 'none')))
            elif h == 'shot':
                name, _, rest = ln[4:].partition(':'); S = NS(name=re.sub(r'\W+', '_', name.strip().lower()), n=0, size='wide', light='dusk', move='push', follow=None, rain=False, broken=False, cast={}, things={}, marks=[], no=no); F.shots.append(S); q = re.sub(r'[,;]', ' ', rest).lower().split()
                if not S.name: raise Fault('a shot needs a name: shot arrive: 5s, wide, dusk')
                if S.name in [s.name for s in F.shots[:-1]]: raise Fault(f'two shots are called {S.name}')
                while q:
                    a = q.pop(0)
                    if re.fullmatch(r'[\d.]+s', a): S.n = int(round(float(a[:-1]) * FPS))
                    elif a in SIZES: S.size = a
                    elif a in LIGHTS: S.light = a
                    elif a in MOVES: S.move = a
                    elif a == 'rain': S.rain = True
                    elif a == 'follow' and q: S.follow = q.pop(0)
                    else: raise Fault(f'{a} means nothing for a shot' + near(a, [*SIZES, *LIGHTS, *MOVES, 'rain', 'follow']))
                if S.n < 24 or S.n > 288: raise Fault(f'shot {S.name} needs a length from 1s to 12s')
            elif S is None: raise Fault('this belongs in a shot; begin one with: shot NAME: 5s, wide, dusk')
            else:
                t = None
                if re.fullmatch(r'\d+(\.\d+)?', h): t = int(round(float(h) * FPS)); w = w[1:]; h = w[0].lower()
                w = [q.lower() for q in w]
                if t is not None and t >= S.n: raise Fault(f'{t / FPS:g}s is after the end of the shot ({S.n / FPS:g}s)')
                if h == 'mark':
                    if w[1:] not in (['tune'], ['swell']): raise Fault('a mark is tune or swell')
                    S.marks.append((t or 0, w[1]))
                elif h in book.places[F.place].things if F.place else (): book.places[F.place].things[h](S, t, w[1:])
                elif h in book.actors: line(S, t, h, w[1:], book)
                else: raise Fault(f'nobody and nothing here is called {h}' + near(h, [*book.actors, *(book.places[F.place].things if F.place else ()), 'mark']))
        except Fault as e: bad.append(f'line {no}: {e}')
        except (IndexError, ValueError) as e: bad.append(f'line {no}: cannot read "{ln}"')
    if not F.place: bad.append('no place: say which' + near('', book.places))
    if not F.shots: bad.append('no shots')
    for S in F.shots:
        if S.broken: continue
        try: settle(S, book, hands)
        except Fault as e: bad.append(f'shot {S.name} (line {S.no}): {e}')
    return F, bad
def number(w, k):
    if k in w and w.index(k) + 1 < len(w) and re.fullmatch(r'-?\d+(\.\d+)?', w[w.index(k) + 1]): i = w.index(k); v = float(w[i + 1]); del w[i:i + 2]; return v
def line(S, t, who, w, book):
    v = w.pop(0); C = S.cast.get(who)
    if v not in VERBS: raise Fault(f'{who} cannot "{v}"' + near(v, VERBS))
    if t is None:
        if v not in ('stands', 'walks'): raise Fault(f'"{who} {v}" needs a second in front, as in: 2 {who} {v} ...')
        if C: raise Fault(f'{who} is in this shot already')
        C = S.cast[who] = NS(who=who, x=number(w, 'at' if v == 'stands' else 'from'), to=None, body='front' if v == 'stands' else 'side', dir=1, walking=v == 'walks', lantern=None, acts=[], walks=[])
        if C.x is None: S.broken = True; raise Fault(f'where? {VERBS[v]}')
        if v == 'walks': C.to = number(w, 'to'); C.dir = -1 if 'left' in w[:1] else 1; [w.remove(q) for q in ('left', 'right') if q in w[:1]]
        while w:
            a = w.pop(0)
            if a == 'facing':
                b = w.pop(0)
                if b not in ('us', 'left', 'right'): raise Fault('facing us, left or right')
                C.body, C.dir = ('front', 1) if b == 'us' else ('side', -1 if b == 'left' else 1)
            elif a == 'holding':
                b = w.pop(0); b = w.pop(0) if b == 'a' else b
                if b != 'lantern': raise Fault(f'nobody can hold a {b} yet; there is lantern')
                C.lantern = w.pop(0) if w and w[0] in ('low', 'high') else 'low'
            elif a == 'feeling': C.acts.append((0, 'feels', feeling(w.pop(0))))
            elif a == 'looking': C.acts.append((0, 'looks', where(w, S, book)))
            elif a in ('and', 'the', 'a'): pass
            else: raise Fault(f'"{a}" means nothing here. {VERBS[v]}')
        return
    if not C: raise Fault(f'{who} is not in this shot yet; begin with: {who} stands at 50')
    if v == 'walks':
        x = number(w, 'to')
        if x is None: raise Fault(f'walks where? {t / FPS:g} {who} walks to 60')
        C.walks.append((t, x))
    elif v == 'stands': raise Fault(f'{who} comes to a stand where the walk ends: {who} walks right from 0 to 40')
    elif v in ('looks', 'glances'): C.acts.append((t, v, where(w, S, book)))
    elif v == 'feels': C.acts.append((t, v, feeling(w[0])))
    elif v == 'does':
        if w[0] not in POSES: raise Fault(f'no pose called {w[0]}' + near(w[0], POSES))
        C.acts.append((t, v, w[0]))
    else: C.acts.append((t, v, None))
def feeling(q):
    if q not in FEELS: raise Fault(f'no feeling called {q}' + near(q, FEELS))
    return q
def where(w, S, book):
    if w and w[0] == 'at': w.pop(0)
    q = w.pop(0) if w else ''
    if q not in ('left', 'right', 'up', 'down', 'us') and q not in book.actors: raise Fault(f'looks where? "{q}"' + near(q, ['left', 'right', 'up', 'down', 'us', *book.actors]))
    return q
def settle(S, book, hands):
    """Where everybody is on every frame, and whether what they are asked fits together."""
    fig = {'far': .36, 'close': 1.92}.get(S.size, .84); solo = len(S.cast) == 1; X = lambda v: v * 12.8
    if not S.cast: raise Fault('nobody is in it')
    if S.follow and S.follow not in S.cast: raise Fault(f'cannot follow {S.follow}, who is not in it')
    for i, C in enumerate(S.cast.values()):
        A = C.actor = book.actors[C.who]; C.s = (A.closeup if solo else 1.75 * A.size) if S.size == 'close' else fig * A.size; C.y = (634 if S.size == 'far' else 640) + (i - (len(S.cast) - 1) / 2) * (12 if S.size != 'far' else 6)
        if S.size == 'close': C.y = 318 + A.eye * C.s
        W = ([(0, C.to)] if C.walking else []) + C.walks; at = C.x
        if W and C.body == 'front': raise Fault(f'{C.who} faces us and cannot set off sideways in the same shot; begin with: {C.who} stands at {C.x:g} facing right')
        for t, to in W:
            if to is not None and (to - at) * C.dir <= 0: raise Fault(f'{C.who} faces {"right" if C.dir > 0 else "left"} and cannot walk back to {to:g}; use a new shot')
            at = to if to is not None else at
        if any(to is None for t, to in W[:-1]): raise Fault(f'{C.who} never stops walking, so a later walk cannot begin; say where the first one ends')
        flip = (lambda v: 1280 - X(v)) if C.dir < 0 else X; C.gait = Gait(A.S, C.s, S.n, flip(C.x), [(t, None if to is None else flip(to)) for t, to in W], C.walking, round(A.cycle * {'far': 1.}.get(S.size, 1.)))
        bad = C.gait.check(A.S, C.s)
        if bad: raise Fault(f'{C.who}: {bad[0]}')
        for (t, to), nxt in zip(W, W[1:]):
            if any(C.gait.settle[f] < 1 for f in (nxt[0] - 1,)): raise Fault(f'{C.who} has not stopped yet when the next walk begins at {nxt[0] / FPS:g}s')
        C.px = [1280 - v if C.dir < 0 else v for v in C.gait.x]
        if W and W[-1][1] is not None and C.gait.settle[-1] < 1: raise Fault(f'{C.who} does not get to {W[-1][1]:g} in time: the shot must be {(S.n + abs(X(W[-1][1]) - C.px[-1]) / C.gait.v + 14) / FPS:.1f}s long, or the way shorter')
        if any(a[1] in ('lifts', 'lowers') for a in C.acts) and not C.lantern: raise Fault(f'{C.who} holds no lantern; begin with: ... holding lantern low')
    S.scroll = [0.] * S.n; S.base = 0.
    if S.follow:
        L = S.cast[S.follow]; S.scroll = [v - L.px[0] for v in L.px]; far = max(map(abs, S.scroll))
        if far > 1060 and S.size != 'close': raise Fault(f'the road is not long enough to follow {S.follow} for {S.n / FPS:g}s; at most {math.floor(S.n / FPS * 10600 / far) / 10:.1f}s')
        S.base = 1060. if L.dir < 0 else 0.
        for C in S.cast.values(): C.px = [v - s for v, s in zip(C.px, S.scroll)]
    C0 = list(S.cast.values())
    for i, A in enumerate(C0):
        for B in C0[i + 1:]:
            gap = .8 * (A.actor.half * A.s + B.actor.half * B.s); f = next((f for f in range(S.n) if A.gait.settle[f] >= 1 and B.gait.settle[f] >= 1 and abs(A.px[f] - B.px[f]) < gap), None)
            if f is not None: raise Fault(f'{A.who} and {B.who} stand in each other at {f / FPS:.1f}s; leave {gap / 12.8:.0f} between them')
    S.cam = camera(S)
    if 'lit' in S.things and S.size != 'far':
        for C in C0:
            f = next((f for f in range(max(0, S.things['lit']), S.n) if abs(C.px[f] - S.things['tower']) < C.actor.half * C.s), None)
            if f is not None: raise Fault(f'{C.who} stands before the lit lighthouse at {f / FPS:.1f}s and its light would shine through; put the lighthouse elsewhere, or {C.who}')
    for C in C0:
        for f in range(S.n):
            if C.gait.settle[f] < 1: continue
            z, cx = (np.interp(f, [c[0] for c in S.cam], [c[k] for c in S.cam]) for k in (3, 1)); h = 640 / z - C.actor.half * C.s * (.55 if S.size != 'close' else .3)
            if abs(C.px[f] - cx) > h: raise Fault(f'{C.who} stands half out of the picture at {f / FPS:.1f}s; between {(cx - h) / 12.8:.0f} and {(cx + h) / 12.8:.0f} is inside')
        plan(S, C, hands)
def camera(S):
    z0, z1, y0, y1 = dict(far=(1.02, 1.1, 352, 364), wide=(1.03, 1.1, 353, 348), full=(1.1, 1.19, 358, 346), medium=(1.52, 1.64, 300, 292), close=(1.02, 1.12, 362, 354))[S.size]; end = S.n - 1
    m = np.mean([np.mean(C.px) for C in S.cast.values()]); last = np.mean([C.px[-1] for C in S.cast.values()]); lim = lambda x, z: float(np.clip(x, 640 / z - 70, 1350 - 640 / z)); a, b = (z0, y0), (z1, y1)
    if S.move == 'pull': a, b = b, a
    if S.move == 'still': a = b = ((z0 + z1) / 2, (y0 + y1) / 2)
    wide = S.size in ('far', 'wide', 'close'); x0, x1 = (640, 640 + (last - 640) * .06) if wide else (m, m); return [(0, lim(x0, a[0]), a[1], a[0]), (end, lim(x1, b[0]), b[1], b[0])]
def plan(S, C, hands):
    """Head, face, arms: from what is asked to what is drawn on every frame."""
    A, n = C.actor, S.n; side = C.body == 'side'; acts = sorted(C.acts, key=lambda a: a[0]); turns = []; F = []; blinks = []; nods = [(0, 0.)]; bobs = [(0, 0.)]; w, gz, base, feel = {}, (0., 0.), A.base, 'calm'; bases = [(0, base)]; way = set(); C.ang0 = None
    def sign(q, t):
        if q in S.cast: d = S.cast[q].px[min(t, n - 1)] - C.px[min(t, n - 1)]; return 1 if d > 0 else -1
        return dict(right=1, left=-1).get(q, 0)
    home = 90 if side else 0; ang = home; T = [(0, home, 0)]
    for t, v, q in acts:
        d = 8
        if v in ('looks', 'glances'):
            k = sign(q, t)
            if q in A.name_of and q == C.who: raise Fault(f'{C.who} cannot look at {q}')
            if q not in ('left', 'right', 'up', 'down', 'us') and q not in S.cast: raise Fault(f'{C.who} looks at {q}, who is not in this shot; say left or right')
            if side:
                if k and k != C.dir and v == 'looks': raise Fault(f'{C.who} faces {"right" if C.dir > 0 else "left"} and cannot look behind; let {C.who} stand facing us, or cut')
                if v == 'looks': to = A.toward if q == 'us' else home
                if v == 'looks' and q == 'us' and A.toward is None: raise Fault(f'{C.who} cannot turn to us while seen from the side; stand facing us, or glance at us')
                gz = dict(us=(-.8 if v == 'glances' else 0., 0.), up=(.1, -.9), down=(0., .8)).get(q, (.3, 0.))
            else:
                if k: way.add(k)
                if v == 'looks': to = A.look if k else 0 if q == 'us' else ang
                gz = dict(us=(0., 0.), up=(0., -.9), down=(0., .8)).get(q, (.55 if v == 'looks' else 1., 0.))
            if v == 'looks' and side and to == home and base != A.base: base = A.base; bases.append((t + 5, base)); w = face.read(FEELS[feel])          # what only the drawing from in front shows, the face takes over on the way back
            if v == 'looks' and to != ang:
                if t and T[-1][2] and t < T[-1][0] + T[-1][2] + 1: raise Fault(f'{C.who} is still turning at {t / FPS:.1f}s; leave more time between two looks')
                if t: T.append((t, to, 14 if abs(to - ang) < 40 else 20)); blinks.append(t + 4)
                else: T[0] = (0, to, 0)
                ang = to
            if v == 'looks': nods.append((t + 10, dict(up=-5., down=7.).get(q, 0.)))
        elif v == 'feels':
            b, m = A.feels.get(q, (A.base, FEELS[q])) if not side or ang != home else (A.base, FEELS[q]); w = face.read(m) if m else {}; feel = q; d = 6 if q == 'surprised' else 14 if q in ('content', 'sad', 'worried', 'tired') else 10
            if b != base: base = b; bases.append((t + 6 if t else 0, b)); blinks += [t + 5] if t else []
            if q == 'surprised' and t: bobs += [(t - 2, 3.), (t + 5, -5.), (t + 18, 0.)]; nods += [(t, 2.), (t + 6, -3.), (t + 20, 0.)]
            if q in ('happy', 'delighted', 'laughing') and t: bobs += [(t + 4, 3.), (t + 14, 0.)]; nods += [(t + 10, 4.), (t + 24, 0.)]
            if q in ('sad', 'tired', 'asleep'): nods.append((t + 16 if t else 0, 6.)); gz = (gz[0], .45)
        elif v == 'nods': k = nods[-1][1]; nods += [(t, k), (t + 5, k + 6), (t + 10, k), (t + 15, k + 5), (t + 21, k)]
        elif v == 'blinks': blinks.append(t)
        if v in ('looks', 'glances', 'feels'): F.append((t + d if t else 0, dict(w, gaze=gz), d))
    if len(way) > 1: raise Fault(f'{C.who} looks both left and right; in one shot the head goes to one side, so cut between them')
    C.mirror = C.dir < 0 if side else way == {-1}; F = [f for f in F if f[0] > 0] if F and F[0][0] else F
    if not F or F[0][0]: F = [(0, dict(gaze=(0., 0.)), 1)] + F
    zero = [f for f in F if f[0] == 0]; F = zero[-1:] + [f for f in F if f[0]]
    r = np.random.default_rng(sum(map(ord, S.name + C.who))); t = int(r.integers(20, 46))
    while t < n - 4:
        if all(abs(t - b) > 20 for b in blinks) and all(abs(t - m[0]) > 7 for m in F[1:]): blinks.append(t)
        t += int(r.integers(52, 92))
    C.mood = face.mix(F, blinks); C.turn = T; C.bases = bases
    mono = lambda M: sorted({a: b for a, b in M}.items()); N, B = mono(nods), mono(bobs); ph = r.uniform(0, 6); still = lambda f: C.gait.settle[f]
    C.nod = lambda f: float(mix([a for a, _ in N], [b for _, b in N])(f)) if len(N) > 1 else N[0][1]; C.bob = lambda f: (1.3 * math.sin(f / 23 * math.pi + ph) + (float(mix([a for a, _ in B], [b for _, b in B])(f)) if len(B) > 1 else 0.)) * still(f)
    # arms
    G = C.gait; at = hands.setdefault(C.who, -1 if C.mirror else 1) if C.lantern and not side else 0; hand = ('r' if side else 'l' if (at < 0) == C.mirror else 'r') if C.lantern else None; free = ('l' if hand == 'r' else 'r') if hand else ('r' if side else 'l'); high = A.poses['side lantern high' if side else 'lantern high']
    base_ = {k: (lambda f, k=k: stroll(A.S, G.phase[min(max(int(f), 0), n - 1)], k == 'r', swing=1 - G.settle[min(max(int(f), 0), n - 1)])) if side else 'rest' for k in 'lr'}
    if hand: base_[hand] = (lambda f: stroll(A.S, G.phase[min(max(int(f), 0), n - 1)], True, 'grip', .45 * (1 - G.settle[min(max(int(f), 0), n - 1)]), .10, .22)) if side else A.poses['lantern low']
    M = {k: [(0, base_[k])] for k in 'lr'}
    if C.lantern == 'high': M[hand] = [(0, high)]
    C.lifts = []
    for t, v, q in acts:
        if v == 'does' and side and free == 'l' and q in A.unseen: raise Fault(f'{C.who} holds the lantern in the near hand, and "{q}" with the far one is hidden from the side; there is ' + ', '.join(p for p in POSES if p not in A.unseen and p != 'rest') + ', or stand facing us')
        if v == 'does': k, p, d = free, A.poses.get(('side ' if side else '') + q, q), 14
        elif v == 'rests': k, p, d = free, base_[free], 18
        elif v == 'lifts': k, p, d = hand, high, 19; C.lifts.append(t)
        elif v == 'lowers': k, p, d = hand, base_[hand], 19; C.lifts.append(t)
        else: continue
        if M[k][-1][0] and t < M[k][-1][0] + 2: raise Fault(f'{C.who} is still moving that arm at {t / FPS:.1f}s; leave more time')
        M[k].append((t + d, p, d))
    C.arms = {}; C.hand = hand; turn = 90 if side else 0
    for k, m in M.items():                                                                 # a gesture takes the time it needs: more, if the hand would jump
        for more in (0, 3, 6, 9):
            a = C.arms[k] = Act([(t + (more if d else 0), p, d + more) for t, p, d in ((*q, 0)[:3] for q in m)], A.arms); b = A.arms.check(a, n, turn, k)
            if not b: break
        if b: raise Fault(f'{C.who}, {"left" if k == "l" else "right"} arm, frame {b[0]}')
    if hand: C.swing = [7 * math.sin(2 * math.pi * (G.phase[f] - .12)) * (1 - G.settle[f]) + 2.2 * math.sin(f / 15 + ph) * G.settle[f] for f in range(n)] if side and not C.lifts else [a + 1.5 * math.sin(f / 15 + ph) for f, a in enumerate(A.arms.pendulum(C.arms[hand], n, hand, turn))]
def flame(C, f):
    """Where the flame of a lantern is in the picture."""
    A = C.actor; side = C.body == 'side'; J, H, _, _ = A.arms.joints(C.hand, C.arms[C.hand].at(f), 90 if side else 0); h = J[2] + H[0] * 35 * A.arms.size; a, b = A.S.lean(C.gait.phase[f])(h[0], h[1]) if side else (h[0], h[1] + C.bob(f)); g = math.radians(C.swing[f]); x = (1280 - C.px[f] if C.mirror else C.px[f]) + C.s * (a - 78 * math.sin(g)); return (1280 - x if C.mirror else x), C.y + C.s * (b + 78 * math.cos(g))
def figure(S, C, k):
    """The layers of one person: the shadow and every drawing."""
    A = C.actor; n = S.n; L = []; w = A.half * C.s
    if S.size != 'close': L += [f'  layer shadow{k}', '    path ' + ' '.join(f'{f}:{C.px[f]:.1f},0' for f in range(n)), '    key A', f'      fill s 1a1c30 a=.42 soft=3 : {-w:.1f},{C.y + 6 * C.s:.1f} {-20 * C.s:.1f},{C.y - 7 * C.s:.1f} {w * .9:.1f},{C.y + 4 * C.s:.1f} {-10 * C.s:.1f},{C.y + 15 * C.s:.1f}']
    L += [f'  layer {C.who}'] + (['    mirror 640'] if C.mirror else []) + [f'    edge ffd9a0 {2 if S.size == "close" else 1.5} 1,-.5']; sh = '    sheet on=1'
    for f in range(n):
        b = [q for t, q in C.bases if t <= f][-1]; m = dict(C.mood(f))
        if b != A.base: m = {q: v for q, v in m.items() if q == 'gaze' or (q == 'shut' and b not in A.closed)}
        P = {q: a.at(f) for q, a in C.arms.items()}; st = NS(x=1280 - C.px[f] if C.mirror else C.px[f], y=C.y, s=C.s, phase=C.gait.phase[f], settle=C.gait.settle[f], arms=P, face=(f'{C.who}_{b}@f{f}', face.write(m)), nod=C.nod(f), bob=C.bob(f), hold={C.hand: A.lantern} if C.hand else {}, swing={C.hand: C.swing[f]} if C.hand else {}, f=f)
        A.S.settle = st.settle if C.body == 'side' else 0.
        try: D = (A.side if C.body == 'side' else A.front)(st)
        finally: A.S.settle = 0.
        L += [f'    key k{f}'] + D; sh += f' {f} k{f}'
    return L + [sh]
def build(F, book):
    """The film as a .keys file, its cuts, and what the sound needs to know."""
    P = book.places[F.place]; L = book.header(F.title); cuts = []; t = 0
    for S in F.shots:
        L += ['shot ' + S.name] + (['  rain 26 lean=.30 near=0'] if S.rain else []) + ['  cam ' + '  '.join(f'{f} {x:.1f},{y:.1f} {z:.3f}' for f, x, y, z in S.cam)]
        for C in S.cast.values():
            for b in sorted({b for _, b in C.bases}): L.append(f'    turn {C.who}_{b} ' + ' '.join(f'{f}:{b}@{a}' + (f'/{d}' if d else '') for f, a, d in C.turn) + ' dip=8 blink=0')
        L += P.draw(S, sum([figure(S, C, k) for k, C in enumerate(S.cast.values())], [])); a, c, e = LIGHTS[S.light]; L += [f'  fx dusk c={c} to={e} a={a}']
        for C in S.cast.values():
            if C.hand: L += [f'  fx lamp r={(640 if S.size == "close" else 400 * C.s / .92 + 40):.0f} a={.8 if S.size == "close" else .7} p=' + '|'.join('%.1f,%.1f' % flame(C, f) for f in range(S.n))]
        L += P.lights(S); cuts.append({'shot': S.name, 'from': t}); S.at = t; t += S.n
    F.frames = t; return L, cuts
def sound(F, book, out):
    from .sound import Track, step, clink, knock
    from .score import score
    D = F.frames / FPS; M = Track(D); P = book.places[F.place]; P.sound(F, M); tune = swell = None
    for S in F.shots:
        for t, k in S.marks:
            if k == 'tune': tune = (S.at + t) / FPS
            else: swell = (S.at + t) / FPS
        for C in S.cast.values():
            g = {'far': .10, 'close': .14}.get(S.size, .25) * 2.6 * (1. if C.actor.weight < .6 else 1.2)
            for f in C.gait.steps:
                if -60 < C.px[f] < 1340: M.add(step(f * 7 + int(C.actor.weight * 100), C.actor.weight), (S.at + f) / FPS, g * (.85 + .06 * (f * 7 % 5)), max(-.8, min(.8, C.px[f] / 640 - 1)), room=.08)
            for t in C.lifts:
                for j, a in ((4, .05), (12, .07), (22, .04)): M.add(clink(t + j), (S.at + t + j) / FPS, a, max(-.6, min(.6, C.px[t] / 640 - 1)), room=.3)
    if swell is None: swell = P.moment(F)
    if F.music != 'none': score(M, F.music, tune, swell)
    return M.write(out)
