"""A film from one page of plain lines. Whoever writes it, a person or an AI, says who is where, what they do and feel, how near the camera is and what the light is;
the engine works out the rest: steps, stops, arcs, blinks, the swing of a lantern, light, sea, footsteps and music.

  title The Meeting
  length 2m                                      how long it is meant to be; the engine says what is missing. Any length will do
  place sea road
  music auto                                     auto (from what people feel), waltz, sad, quiet, none (steps, wind and train are still heard)

  shot arrive: 6s, wide, dusk, push              a name; seconds; a size; a light; the camera. Also rain or snow, follow NAME, and between shots a cut
    lighthouse dark at 88                        things of the place. Places across the picture run from 0 (left edge) to 100 (right edge)
    harl stands at 72 facing left, holding lantern low
    oriel walks right from -8 to 42              no second in front: how the shot begins. The first named stands furthest back
    1.5 harl looks at oriel                      a second in front: when it happens in this shot
    3   harl feels happy
    3.4 harl does wave
    5   mark tune                                the tune comes in here;  mark swell: the full chord opens here

  scene the next morning                         time has passed: a short fade, and light, places and lanterns may change. music and place may follow it
  shot ...

`python direct.py words` lists every word there is. What a script asks for and the engine cannot do is said with its line, and nothing is drawn."""
import difflib, math, os, re
from types import SimpleNamespace as NS
import numpy as np
from . import face, give, mouth, speech, voice
from .arms import Act, POSES, stroll
from .stride import Gait, dup, mix
FPS = 24
SIZES = dict(far='small figures in the whole place', wide='two people from head to foot, with room', full='one person from head to foot', medium='from the waist up', close='a face')
MUSIC = ('auto', 'waltz', 'sad', 'quiet', 'none')
LIGHTS = dict(sunset=(.18, '6673ad', '4a4f86'), dusk=(.42, '6673ad', '4a4f86'), evening=(.60, '5f6bab', '444a80'), night=(.86, '4a5894', '30376a'))
MOVES = dict(still='', push='slowly closer', pull='slowly back')
CAN = [p for p in POSES if p not in ('rest', 'back')]                                            # a hand behind the back has no clean way there
FEELS = dict(calm='', content='smile:.45', happy='smile:.85,brow:.15', delighted='smile:1,brow:.3', surprised='wide:.95,brow:.4,drop:.5', suspicious='squint:.95,frown:.25', worried='worry:.9,brow:.2', sad='worry:.75,shut:.22', cross='frown:.95,squint:.3', tired='shut:.45,worry:.3', asleep='shut:1', laughing='smile:1,shut:1,drop:.4')
VERBS = {'stands': 'NAME stands at 40 [facing us|left|right] [holding THING [low|high]] [feeling FEELING] [looking WHERE]', 'walks': 'NAME walks right|left from 10 [to 60] [holding THING] [feeling FEELING];  later in a shot: 2 NAME walks to 60',
         'looks': '2 NAME looks left|right|up|down|at us|at NAME  (the head turns)', 'glances': '2 NAME glances left|right|up|down|at us  (only the eyes)', 'feels': '2 NAME feels FEELING', 'does': '2 NAME does POSE  (one arm; it stays until the next)', 'rests': '2 NAME rests  (the arm comes down)',
         'lifts': '2 NAME lifts THING', 'lowers': '2 NAME lowers THING', 'gives': '2 NAME gives THING to NAME  (both seen from the side, face to face, about 25 apart, wide, full or medium; it takes 3s, and then the other can lift it)', 'nods': '2 NAME nods', 'blinks': '2 NAME blinks',
         'says': '2 NAME says "For me? [sighs] Nobody ever writes." [take 2]  (out loud; [sighs], [whispers], [laughs] are acted, not read)'}
CLEAR = 15                                                    # dB by which a voice stands above everything else
LIMITS = '''  the body keeps one direction through a shot: who faces right cannot turn or look behind; cut, and let NAME stand facing left in the next shot
  the head goes to one side in a shot, left or right, and back to us; for the other side, cut
  who stands facing us cannot walk off in that shot; who is seen from the side can stand, walk and stop
  a thing goes from hand to hand only between two people seen from the side; nobody sits, runs or touches
  a change of feeling reads best facing us, medium or close; far shows only where people are'''

def near(w, words): m = difflib.get_close_matches(w, list(words), 1, .5); return f'; did you mean {m[0]}?' if m else '; there is ' + ', '.join(words)
class Fault(Exception): pass
def read(text, book):
    """The page as shots. Everything wrong with it is gathered and told at once."""
    F = NS(title='untitled', place=None, music='auto', shots=[], length=None); bad = []; S = None; hands = {}; opens = None
    for no, raw in enumerate(text.split('\n'), 1):
        ln = raw.split('#')[0].strip()
        if not ln: continue
        try:
            said = re.fullmatch(r'([\d.]+)?\s*(\w+)\s+says\s+["“](.+)["”](?:\s+take\s+(\d))?', ln); w = re.sub(r'[,;]', ' ', ln).split() if not said else [q for q in (said[1], said[2], 'says') if q]; h = w[0].lower()
            if h == 'title': F.title = ln[5:].strip()
            elif h == 'length':
                m = re.fullmatch(r'(?:([\d.]+)m)?(?:([\d.]+)s)?', ''.join(w[1:]).lower())
                if not m or not (m[1] or m[2]): raise Fault('a length is written 90s, 3m or 2m30s')
                F.length = float(m[1] or 0) * 60 + float(m[2] or 0)
            elif h == 'scene': opens = ' '.join(w[1:]).strip(': ') or 'scene'; S = None
            elif h == 'place':
                p = ' '.join(w[1:]).lower()
                if p not in book.places: raise Fault(f'no place called {p}' + near(p, book.places))
                F.place = p
            elif h == 'music':
                F.music = w[1].lower()
                if F.music not in MUSIC: raise Fault(f'no music called {F.music}' + near(F.music, MUSIC))
            elif h == 'shot':
                name, _, rest = ln[4:].partition(':'); S = NS(name=re.sub(r'\W+', '_', name.strip().lower()), n=0, size='wide', light='dusk', move='push', follow=None, rain=False, snow=False, broken=False, cast={}, things={}, marks=[], lines={}, now=('', 0, ''), said=[], give=None, items=book.items, no=no, opens=opens if F.shots else None, place=F.place, music=F.music); opens = None; F.shots.append(S); q = re.sub(r'[,;]', ' ', rest).lower().split()
                if not S.name: raise Fault('a shot needs a name: shot arrive: 5s, wide, dusk')
                if S.name in [s.name for s in F.shots[:-1]]: raise Fault(f'two shots are called {S.name}')
                while q:
                    a = q.pop(0)
                    if re.fullmatch(r'[\d.]+s', a): S.n = int(round(float(a[:-1]) * FPS))
                    elif a in SIZES: S.size = a
                    elif a in LIGHTS: S.light = a
                    elif a in MOVES: S.move = a
                    elif a in ('rain', 'snow'):
                        if S.place and a not in book.places[S.place].weather: raise Fault(f'there is no {a} at the {S.place}; there is ' + ', '.join(book.places[S.place].weather))
                        setattr(S, a, True)
                    elif a == 'follow' and q: S.follow = q.pop(0)
                    else: raise Fault(f'{a} means nothing for a shot' + near(a, [*SIZES, *LIGHTS, *MOVES, 'rain', 'snow', 'follow']))
                if S.n < 24 or S.n > 288: raise Fault(f'shot {S.name} needs a length from 1s to 12s')
            elif S is None: raise Fault('this belongs in a shot; begin one with: shot NAME: 5s, wide, dusk')
            else:
                t = None
                if re.fullmatch(r'\d+(\.\d*)?|\.\d+', h): t = int(round(float(h) * FPS)); w = w[1:]; h = w[0].lower()
                w = [q.lower() for q in w]
                if t is not None and t >= S.n: raise Fault(f'{t / FPS:g}s is after the end of the shot ({S.n / FPS:g}s)')
                if h == 'mark':
                    if w[1:] not in (['tune'], ['swell']): raise Fault('a mark is tune or swell')
                    S.marks.append((t or 0, w[1]))
                elif h in book.places[S.place].things if S.place else (): book.places[S.place].things[h](S, t, w[1:])
                elif h in book.actors: v = w[1]; w += [(said[3], int(said[4] or 0))] if said else []; line(S, t, h, w[1:], book); S.lines[h, t or 0, v] = no; S.lines.setdefault(h, no)
                else: raise Fault(f'nobody and nothing here is called {h}' + near(h, [*book.actors, *(book.places[S.place].things if S.place else ()), 'mark']))
        except Fault as e: bad.append(f'line {no}: {e}')
        except (IndexError, ValueError) as e: bad.append(f'line {no}: cannot read "{ln}"')
    if not all(S.place for S in F.shots) or not F.place: bad.append('no place: say which' + near('', book.places))
    if not F.shots: bad.append('no shots')
    held = {}
    for S in F.shots:
        if S.opens: held = {}
        if S.broken or not S.place: continue
        try: settle(S, book, hands, held.setdefault(S.place, {}))
        except Fault as e: bad.append(f'shot {S.name} (line {S.lines.get(S.now) or S.lines.get(S.now[0]) or S.no}): {e}')
    if not bad: b, F.notes = story(F); bad += b
    return F, bad
def story(F):
    """What holds between the shots, however many there are. Returns what is wrong, and what is only worth a look. A line "scene NAME" says that time has passed: then all of it may change."""
    bad, notes = [], []; at = 0; A = None; ends = {}; lights = list(LIGHTS); run = []; near_ = last = 0.; T = lambda f: f'{int(f / FPS // 60)}:{int(f / FPS % 60):02d}'
    for S in F.shots:
        w = f'shot {S.name} (line {S.no})'
        if S.opens: A = None; ends = {}; run = []
        if A:
            if lights.index(S.light) < lights.index(A.light): bad.append(f'{w}: it is {S.light} after {A.light}; time does not run back within a scene. Keep the light, or begin a new scene first: scene NAME')
            for q in ('rain', 'snow'):
                if getattr(S, q) != getattr(A, q): notes.append(f'{w}: the {q} {"begins" if getattr(S, q) else "stops"} at a cut')
            both = [c for c in S.cast if c in A.cast]
            for i, a in enumerate(both):
                for b in both[i + 1:]:
                    x, y = A.cast[a].px[-1] - A.cast[b].px[-1], S.cast[a].px[0] - S.cast[b].px[0]
                    if x * y < 0: (bad if S.light == A.light else notes).append(f'{w}: {a} and {b} have changed sides since shot {A.name}; put {a} on the {"left" if x < 0 else "right"} again')
            if S.size == A.size and set(S.cast) == set(A.cast) and not S.follow and not A.follow: notes.append(f'{w}: same people and same size as shot {A.name}, the cut will look like a jump; change the size, or make it one shot')
        for c, C in S.cast.items():
            i, was = ends.get(c, (None, None))
            if i and C.item != i and S.size != 'close' and not any(D.item == i for D in S.cast.values() if D is not C): bad.append(f'{w}: {c} held the {i} in shot {was} and it is gone; add: holding {i} low. To give it away, let somebody else hold it in this shot, or show it: 2 {c} gives {i} to NAME')
            if S.give and c == S.give.to: ends = {k: v for k, v in ends.items() if v[0] != S.give.item}; ends[c] = S.give.item, S.name; continue
            if S.give and c == S.give.who: ends.pop(c, None); continue
            if C.item: ends = {k: v for k, v in ends.items() if v[0] != C.item or k in S.cast and S.cast[k].item == C.item}; ends[c] = C.item, S.name
            elif S.size != 'close': ends.pop(c, None)
        still = [t for C in S.cast.values() for t, v, q in C.acts if t] + [t for C in S.cast.values() for t, _ in C.walks] + [f for C in S.cast.values() for f in C.gait.steps] + S.events
        gap = max(np.diff([0] + sorted(still) + [S.n]))
        empty = [f for f in range(S.n) if all(not -.8 * C.actor.half * C.s < C.px[f] < 1280 + .8 * C.actor.half * C.s for C in S.cast.values())]
        if len(empty) > 1.5 * FPS: notes.append(f'{w}: nobody is in the picture for {len(empty) / FPS:.0f}s, from {empty[0] / FPS:.1f}s; say where the walk ends (to 60), or shorten the shot')
        if gap > 5 * FPS: notes.append(f'{w}: nothing happens for {gap / FPS:.0f}s; shorten it, or give somebody something to do')
        run = run + [S] if run and run[-1].size == S.size else [S]
        if len(run) == 4: notes.append(f'{w}: four {S.size} shots in a row; change the size')
        if S.size in ('close', 'medium'): near_ = at + S.n
        elif at + S.n - near_ > 40 * FPS: notes.append(f'{w}: no face near the camera since {T(near_)}; add a close or medium shot'); near_ = at + S.n
        at += S.n; A = S
    looks = {}
    for S in F.shots: looks.setdefault((S.size, S.light, S.rain, S.snow, S.place, tuple(sorted((C.who, C.body, C.dir, round(C.px[-1] / 90)) for C in S.cast.values()))), []).append(S.name)
    notes += [f'shots {", ".join(v)} are staged alike; move somebody, or change the size or the light' for v in looks.values() if len(v) > 3]
    if F.length and abs(at / FPS - F.length) > max(2, .05 * F.length):
        d = F.length - at / FPS; mean = at / FPS / max(1, len(F.shots)); notes.insert(0, f'the film is {T(at)} long and {T(F.length * FPS)} was asked for: ' + (f'about {max(1, round(d / mean))} more shots of {mean:.0f}s' if d > 0 else f'{-d:.0f}s too long'))
    return bad, notes
def number(w, k):
    if k in w and w.index(k) + 1 < len(w) and re.fullmatch(r'-?\d+(\.\d+)?', w[w.index(k) + 1]): i = w.index(k); v = float(w[i + 1]); del w[i:i + 2]; return v
def line(S, t, who, w, book):
    v = w.pop(0); C = S.cast.get(who)
    if v not in VERBS: raise Fault(f'{who} cannot "{v}"' + near(v, VERBS))
    if t is None:
        if v not in ('stands', 'walks'): raise Fault(f'"{who} {v}" needs a second in front, as in: 2 {who} {v} ...')
        if C: raise Fault(f'{who} is in this shot already')
        C = S.cast[who] = NS(who=who, x=number(w, 'at' if v == 'stands' else 'from'), to=None, body='front' if v == 'stands' else 'side', dir=1, walking=v == 'walks', item=None, level='low', acts=[], walks=[], gives=None, takes=None, bow=lambda f: 0.)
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
                if b not in book.items: raise Fault(f'nobody can hold a {b}' + near(b, book.items))
                C.item = b; C.level = w.pop(0) if w and w[0] in ('low', 'high') else 'low'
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
    elif v == 'says':
        if not w or isinstance(w[0], str): raise Fault(f'what is said stands in quotes: 2 {who} says "Hello."')
        if not getattr(book.actors[who], 'voice', None): raise Fault(f'{who} has no voice yet; there is ' + ', '.join(k for k, a in book.actors.items() if getattr(a, 'voice', None)))
        C.acts.append((t, v, w[0]))
    elif v == 'feels': C.acts.append((t, v, feeling(w[0])))
    elif v == 'does':
        if w[0] not in CAN: raise Fault(f'no pose called {w[0]}' + near(w[0], CAN))
        C.acts.append((t, v, w[0]))
    elif v == 'gives':
        w = [q for q in w if q not in ('the', 'a', 'to')]
        if not C.item: raise Fault(f'{who} holds nothing to give; begin with: ... holding {next((q for q in w if q in book.items), next(iter(book.items)))} low')
        if len(w) != 2 or w[0] != C.item: raise Fault(f'{who} holds the {C.item}; write: {t / FPS:g} {who} gives {C.item} to NAME')
        if w[1] not in S.cast or w[1] == who: raise Fault(f'{w[1]} is not in this shot yet; begin with: {w[1]} stands at 60 facing left')
        if S.cast[w[1]].item: raise Fault(f'{w[1]} holds the {S.cast[w[1]].item} already, and takes nothing more')
        if S.give: raise Fault('one thing changes hands in a shot; cut for the next')
        S.give = NS(t=t, who=who, to=w[1], item=C.item); C.acts.append((t, v, None)); S.cast[w[1]].acts.append((t, 'takes', None))
    else:
        if v in ('lifts', 'lowers') and S.give and (t >= S.give.t and who == S.give.who or t < S.give.t and who == S.give.to): raise Fault(f'{who} does not have the {S.give.item} at {t / FPS:g}s')
        if v in ('lifts', 'lowers') and S.give and who == S.give.to: C.acts.append((t, v, None)); return
        if v in ('lifts', 'lowers') and [q for q in w if q not in ('the', 'a', 'it')][:1] not in ([], [C.item]): raise Fault(f'{who} does not hold a {w[-1]} in this shot; begin with: ... holding {w[-1]} low')
        C.acts.append((t, v, None))
def feeling(q):
    if q not in FEELS: raise Fault(f'no feeling called {q}' + near(q, FEELS))
    return q
def where(w, S, book):
    if w and w[0] == 'at': w.pop(0)
    q = w.pop(0) if w else ''
    if q not in ('left', 'right', 'up', 'down', 'us') and q not in book.actors: raise Fault(f'looks where? "{q}"' + near(q, ['left', 'right', 'up', 'down', 'us', *book.actors]))
    return q
def settle(S, book, hands, held):
    """Where everybody is on every frame, and whether what they are asked fits together."""
    fig = {'far': .36, 'close': 1.92}.get(S.size, .84); solo = len(S.cast) == 1; X = lambda v: v * 12.8
    if not S.cast: raise Fault('nobody is in it')
    if S.follow and S.follow not in S.cast: raise Fault(f'cannot follow {S.follow}, who is not in it')
    G = [C for C in S.cast.values() if C.walking]; own = {C.who: (A := book.actors[C.who]).S.stride / A.S.stand * A.size / A.cycle for C in G}; pace = {}
    if len(G) > 1 and len({C.dir for C in G}) == 1:                                        # people who walk together keep step with each other
        v = own.get(S.follow, sum(own.values()) / len(own)); pace = {k: float(np.clip(q / v, .75, 1.3)) for k, q in own.items()}
    for i, C in enumerate(S.cast.values()):
        S.now = C.who, 0, ''; A = C.actor = book.actors[C.who]; C.prop = book.items.get(C.item); C.s = (A.closeup if solo else 1.75 * A.size) if S.size == 'close' else fig * A.size; C.y = (634 if S.size == 'far' else 640) + (i - (len(S.cast) - 1) / 2) * (12 if S.size != 'far' else 6)
        if S.size == 'close': C.y = 318 + A.eye * C.s
        W = ([(0, C.to)] if C.walking else []) + C.walks; at = C.x
        if W and C.body == 'front': raise Fault(f'{C.who} faces us and cannot set off sideways in the same shot; begin with: {C.who} stands at {C.x:g} facing right')
        for t, to in W:
            if to is not None and (to - at) * C.dir <= 0: raise Fault(f'{C.who} faces {"right" if C.dir > 0 else "left"} and cannot walk back to {to:g}; use a new shot')
            at = to if to is not None else at
        if any(to is None for t, to in W[:-1]): raise Fault(f'{C.who} never stops walking, so a later walk cannot begin; say where the first one ends')
        flip = (lambda v: 1280 - X(v)) if C.dir < 0 else X; C.gait = Gait(A.S, C.s, S.n, flip(C.x), [(t, None if to is None else flip(to)) for t, to in W], C.walking, A.cycle * pace.get(C.who, 1.))
        bad = C.gait.check(A.S, C.s)
        if bad: raise Fault(f'{C.who}: {bad[0]}')
        for (t, to), nxt in zip(W, W[1:]):
            if any(C.gait.settle[f] < 1 for f in (nxt[0] - 1,)): raise Fault(f'{C.who} has not stopped yet when the next walk begins at {nxt[0] / FPS:g}s')
        C.px = [1280 - v if C.dir < 0 else v for v in C.gait.x]
        if W and W[-1][1] is not None and C.gait.settle[-1] < 1: raise Fault(f'{C.who} does not get to {W[-1][1]:g} in time: the shot must be {(S.n + abs(X(W[-1][1]) - C.px[-1]) / C.gait.v + 14) / FPS:.1f}s long, or the way shorter')
        if any(a[1] in ('lifts', 'lowers') for a in C.acts) and not C.item and not (S.give and S.give.to == C.who): raise Fault(f'{C.who} holds nothing; begin with: ... holding {next(iter(book.items))} low')
    S.scroll = [0.] * S.n; S.base = 0.
    if S.follow:
        L = S.cast[S.follow]; S.scroll = [v - L.px[0] for v in L.px]; far = max(map(abs, S.scroll))
        if far > 1060 and S.size != 'close': raise Fault(f'the {book.places[S.place].road} is not long enough to follow {S.follow} for {S.n / FPS:g}s; at most {math.floor(S.n / FPS * 10600 / far) / 10:.1f}s')
        S.base = 1060. if L.dir < 0 else 0.
        for C in S.cast.values(): C.px = [v - s for v, s in zip(C.px, S.scroll)]
    C0 = list(S.cast.values())
    for i, A in enumerate(C0):
        for B in C0[i + 1:]:
            gap = .8 * (A.actor.half * A.s + B.actor.half * B.s); f = next((f for f in range(S.n) if A.gait.settle[f] >= 1 and B.gait.settle[f] >= 1 and abs(A.px[f] - B.px[f]) < gap), None)
            if f is not None: raise Fault(f'{A.who} and {B.who} stand in each other at {f / FPS:.1f}s; leave {gap / 12.8:.0f} between them')
    if S.give: S.now = S.give.who, S.give.t, 'gives'; give.settle(S, Fault)
    S.cam = camera(S)
    book.places[S.place].settle(S, held)
    for C in C0:
        for f in range(S.n):
            if C.gait.settle[f] < 1: continue
            z, cx = (np.interp(f, [c[0] for c in S.cam], [c[k] for c in S.cam]) for k in (3, 1)); h = 640 / z - C.actor.half * C.s * (.55 if S.size != 'close' else .3)
            if abs(C.px[f] - cx) > h: raise Fault(f'{C.who} stands half out of the picture at {f / FPS:.1f}s; between {(cx - h) / 12.8:.0f} and {(cx + h) / 12.8:.0f} is inside')
        plan(S, C, hands)
    if S.give: S.now = S.give.who, S.give.t, 'gives'; give.passed(S, Fault)
def camera(S):
    z0, z1, y0, y1 = dict(far=(1.02, 1.1, 352, 364), wide=(1.03, 1.1, 353, 348), full=(1.1, 1.19, 358, 346), medium=(1.52, 1.64, 300, 292), close=(1.02, 1.12, 362, 354))[S.size]; end = S.n - 1
    m = np.mean([np.mean(C.px) for C in S.cast.values()]); last = np.mean([C.px[-1] for C in S.cast.values()]); lim = lambda x, z: float(np.clip(x, 640 / z - 70, 1350 - 640 / z)); a, b = (z0, y0), (z1, y1)
    if S.size == 'medium': top = min(C.y - C.s * (C.actor.eye + 115) for C in S.cast.values()) - 20; a, b = ((z, min(y, top + 360 / z)) for z, y in (a, b))      # nobody's hat is cut off
    if S.move == 'pull': a, b = b, a
    if S.move == 'still': a = b = ((z0 + z1) / 2, (y0 + y1) / 2)
    wide = S.size in ('far', 'wide', 'close'); x0, x1 = (640, 640 + (last - 640) * .06) if wide else (m, m); return [(0, lim(x0, a[0]), a[1], a[0]), (end, lim(x1, b[0]), b[1], b[0])]
def plan(S, C, hands):
    """Head, face, arms: from what is asked to what is drawn on every frame."""
    A, n = C.actor, S.n; side = C.body == 'side'; acts = sorted(C.acts, key=lambda a: a[0]); turns = []; F = []; blinks = []; nods = [(0, 0.)]; dips = []; bobs = []; w, gz, base, feel = {}, (0., 0.), A.base, 'calm'; bases = [(0, base)]; way = set(); C.ang0 = None
    def sign(q, t):
        if q in S.cast: d = S.cast[q].px[min(t, n - 1)] - C.px[min(t, n - 1)]; return 1 if d > 0 else -1
        return dict(right=1, left=-1).get(q, 0)
    home = 90 if side else 0; ang = home; T = [(0, home, 0)]
    for t, v, q in acts:
        d = 8; S.now = C.who, t, v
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
            if v == 'looks': nods = held(nods, t, 10, dict(up=-5., down=7.).get(q, 0.))
        elif v == 'feels':
            b, m = A.feels.get(q, (A.base, FEELS[q])) if not side or ang != home else (A.base, FEELS[q]); w = face.read(m) if m else {}; feel = q; d = 6 if q == 'surprised' else 14 if q in ('content', 'sad', 'worried', 'tired') else 10
            if b != base: base = b; bases.append((t + 6 if t else 0, b)); blinks += [t + 5] if t else []
            if q == 'surprised' and t: bobs.append([(t - 7, 0.), (t - 2, 3.), (t + 5, -5.), (t + 18, 0.)]); dips.append([(t - 5, 0.), (t, 2.), (t + 6, -3.), (t + 20, 0.)]); nods = held(nods, t, 14, 0.)
            if q in ('happy', 'delighted', 'laughing') and t: bobs.append([(t - 2, 0.), (t + 4, 3.), (t + 14, 0.)]); dips.append([(t, 0.), (t + 10, 4.), (t + 24, 0.)]); nods = held(nods, t, 14, 0.)
            if q in ('sad', 'tired', 'asleep'): nods = held(nods, t, 16, 6.) if t else [(0, 6.)]; gz = (gz[0], .45)
        elif v == 'says':
            fn = voice.kept(C.who, A.voice, q[0], feel, q[1]); e = NS(who=C.who, at=t, text=q[0], feel=feel, take=q[1], fn=fn + '.mp3', V=A.voice, clip=None); S.said.append(e)
            if not os.path.exists(e.fn): continue
            e.clip = speech.clip(e.fn); e.act = speech.act(e.clip, FPS, q[0]); d_ = e.clip.d
            if t + d_ * FPS + 6 > n: raise Fault(f'{C.who} is still speaking when the shot ends; it must be {(t + d_ * FPS + 10) / FPS:.1f}s long, or the line shorter')
            o_ = next((u for u in S.said[:-1] if u.clip and u.at < t + d_ * FPS and t < u.at + u.clip.d * FPS), None)
            if o_: raise Fault(f'{C.who} speaks while {o_.who} does; that line ends at {(o_.at / FPS + o_.clip.d):.1f}s')
        elif v == 'nods': dips.append([(t, 0.), (t + 5, 6.), (t + 10, 0.), (t + 15, 5.), (t + 21, 0.)])
        elif v == 'gives': dips.append([(t, 0.), (t + 22, 3.), (t + 44, 3.), (t + 66, 0.)])
        elif v == 'takes': dips.append([(t + 8, 0.), (t + 30, 6.), (t + 52, 6.), (t + 76, 0.)]); blinks.append(t + 14)
        elif v == 'blinks': blinks.append(t)
        if v in ('looks', 'glances', 'feels'): F.append((t + d if t else 0, dict(w, gaze=gz), d))
    if len(way) > 1: S.now = next(((C.who, t, v) for t, v, q in reversed(acts) if v in ('looks', 'glances') and sign(q, t) in way), S.now); raise Fault(f'{C.who} looks both left and right; in one shot the head goes to one side, so cut between them')
    C.mirror = C.dir < 0 if side else way == {-1}; F = [f for f in F if f[0] > 0] if F and F[0][0] else F
    if not F or F[0][0]: F = [(0, dict(gaze=(0., 0.)), 1)] + F
    zero = [f for f in F if f[0] == 0]; F = zero[-1:] + [f for f in F if f[0]]
    r = np.random.default_rng(sum(map(ord, S.name + C.who))); t = int(r.integers(20, 46))
    while t < n - 4:
        if not (S.give and (C.gives or C.takes) and S.give.t + give.OUT - 2 < t + 4 and t - 4 < S.give.t + give.GONE) and all(abs(t - b) > 20 for b in blinks) and all(abs(t - m[0]) > 7 for m in F[1:]): blinks.append(t)
        t += int(r.integers(52, 92))
    C.mood = face.mix(F, blinks); C.turn = T; C.bases = bases
    ph = r.uniform(0, 6); still = lambda f: C.gait.settle[f]; hold = curve(nods)
    C.nod = lambda f: hold(f) + 8 * math.tanh(sum(curve(b)(f) for b in dips) / 8); C.bob = lambda f: (1.3 * math.sin(f / 23 * math.pi + ph) + 7 * math.tanh(sum(curve(b)(f) for b in bobs) / 7)) * still(f)
    mine_ = [e for e in S.said if e.who == C.who and e.clip]
    if mine_: speaking(C, mine_)
    # arms
    G = C.gait; at = hands.setdefault(C.who, -1 if C.mirror else 1) if C.item and not side else 0; hand = ('r' if side else 'l' if (at < 0) == C.mirror else 'r') if C.item else None; free = ('l' if hand == 'r' else 'r') if hand else ('r' if side else 'l'); high = A.poses['side lantern high' if side else 'lantern high']
    base_ = {k: (lambda f, k=k: stroll(A.S, G.phase[min(max(int(f), 0), n - 1)], k == 'r', swing=1 - G.settle[min(max(int(f), 0), n - 1)])) if side else 'rest' for k in 'lr'}
    if hand: base_[hand] = (lambda f: stroll(A.S, G.phase[min(max(int(f), 0), n - 1)], True, 'grip', .45 * (1 - G.settle[min(max(int(f), 0), n - 1)]), .10, .22)) if side else A.poses['lantern low']
    M = {k: [(0, base_[k])] for k in 'lr'}
    if C.item and C.level == 'high': M[hand] = [(0, high)]
    empty = lambda f: stroll(A.S, G.phase[min(max(int(f), 0), n - 1)], True, swing=1 - G.settle[min(max(int(f), 0), n - 1)])
    if C.takes: C.prop = S.items[C.takes.item]; M['r'] = [(0, empty)]; hand = 'r'; base_['r'] = lambda f: stroll(A.S, G.phase[min(max(int(f), 0), n - 1)], True, 'grip', .45 * (1 - G.settle[min(max(int(f), 0), n - 1)]), .10, .22)
    if C.gives or C.takes: C.bow = curve(C.bend)
    C.lifts = []
    for t, v, q in acts:
        if C.gives or C.takes: free = 'l' if (t < C.gives.t if C.gives else t >= C.takes.t) else 'r'
        if v in ('gives', 'takes'):
            if M['r'][-1][0] and t < M['r'][-1][0] + 2: raise Fault(f'{C.who} is still moving that arm at {t / FPS:.1f}s; leave more time before the {(C.gives or C.takes).item} changes hands')
            M['r'] += give.marks(C, t, empty if C.gives else base_['r']); C.lifts.append(t + 20 if C.gives else t + give.DRAW - 4); continue
        if v == 'does' and side and free == 'l' and q in A.unseen: raise Fault(f'{C.who} holds the {C.item or S.give and S.give.item} in the near hand, and "{q}" with the far one is hidden from the side; there is ' + ', '.join(p for p in CAN if p not in A.unseen) + ', or stand facing us')
        if v == 'does': k, p, d = free, A.poses.get(('side ' if side else '') + q, q), 14
        elif v == 'rests': k, p, d = free, empty if free == 'r' and (C.gives or C.takes) else base_[free], 18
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
        if b: raise Fault(f'{C.who}, {"left" if k == "l" else "right"} arm, frame {b[0]}; take another pose, or let {C.who} stand still or face us for it')
    if hand: C.swing = [7 * math.sin(2 * math.pi * (G.phase[f] - .12)) * (1 - G.settle[f]) + 2.2 * math.sin(f / 15 + ph) * G.settle[f] for f in range(n)] if side and not C.lifts else [a + 1.5 * math.sin(f / 15 + ph) for f, a in enumerate(A.arms.pendulum(C.arms[hand], n, hand, turn))]
def curve(K):
    """A movement through its marks (frame, how far), slow at each of them."""
    X, Y = zip(*K); return lambda f: float(mix(X, Y)(f)) if len(X) < 2 or not X[0] < f < X[-1] else next(p + (q - p) * (u := (f - a) / (b - a)) * u * (3 - 2 * u) for a, b, p, q in zip(X, X[1:], Y, Y[1:]) if f <= b)
def held(K, t, d, v):
    """What the head holds, on its way from where it is at t to v. A nod or a start of joy is no part of it: those are laid over it, so that they may overlap."""
    return [k for k in K if k[0] < t] + [(t, curve(K)(t)), (t + d, v)]
def speaking(C, lines):
    """The mood, the nod and the breath of C with what is said laid over them."""
    mood, nod, bob = C.mood, C.nod, C.bob
    def at(f, k): return next((getattr(e.act, k)[int(f - e.at + e.act.lead)] for e in lines if 0 <= f - e.at + e.act.lead < e.act.n), None)
    def m(f):
        d = dict(mood(f)); q = at(f, 'mouth')
        if q is None: return d
        d.update({k: float(v) for k, v in zip(mouth.SHAPES, q) if v > .004}); d['brow'] = d.get('brow', 0.) + float(at(f, 'brow')); d['squint'] = d.get('squint', 0.) + float(at(f, 'squint')); return d
    C.mood = m; C.nod = lambda f: nod(f) + float(at(f, 'nod') or 0); C.bob = lambda f: bob(f) + float(at(f, 'bob') or 0)
def flame(C, f):
    """Where the flame of the thing in the hand is in the picture."""
    A = C.actor; side = C.body == 'side'; J, H, _, _ = A.arms.joints(C.hand, C.arms[C.hand].at(f), 90 if side else 0); h = J[2] + H[0] * 35 * A.arms.size; a, b = A.S.lean(C.gait.phase[f])(h[0], h[1]) if side else (h[0], h[1] + C.bob(f)); g = math.radians(C.swing[f]); d = C.prop.light; q = getattr(C, 'hold', {}).get(f)
    if q: return q.at_[0] - C.s * d * math.sin(g) * C.dir, q.at_[1] + C.s * d * math.cos(g)
    x = (1280 - C.px[f] if C.mirror else C.px[f]) + C.s * (a - d * math.sin(g)); return (1280 - x if C.mirror else x), C.y + C.s * (b + d * math.cos(g))
def figure(S, C, k, P):
    """The layers of one person: the shadow and every drawing."""
    A = C.actor; n = S.n; L = []; w = A.half * C.s; tint = P.tint(S)
    if S.size != 'close': L += [f'  layer shadow{k}', '    path ' + ' '.join(f'{f}:{C.px[f]:.1f},0' for f in range(n)), '    key A', f'      fill s 1a1c30 a=.42 soft=3 : {-w:.1f},{C.y + 6 * C.s:.1f} {-20 * C.s:.1f},{C.y - 7 * C.s:.1f} {w * .9:.1f},{C.y + 4 * C.s:.1f} {-10 * C.s:.1f},{C.y + 15 * C.s:.1f}']
    L += [f'  layer {C.who}'] + (['    mirror 640'] if C.mirror else []) + ([f'    tint {tint}'] if tint else []) + [f'    edge {P.rim(S)} {2 if S.size == "close" else 1.5} 1,-.5']; sh = '    sheet on=1'
    for f in range(n):
        b = [q for t, q in C.bases if t <= f][-1]; m = dict(C.mood(f))
        if b != A.base: m = {q: v for q, v in m.items() if q == 'gaze' or (q == 'shut' and b not in A.closed)}
        P = {q: a.at(f) for q, a in C.arms.items()}; st = NS(x=1280 - C.px[f] if C.mirror else C.px[f], y=C.y, s=C.s, phase=C.gait.phase[f], settle=C.gait.settle[f], arms=P, face=(f'{C.who}_{b}@f{f}', face.write(m)), nod=C.nod(f), bob=C.bob(f), hold=({C.hand: C.hold[f]} if f in C.hold else {}) if C.gives or C.takes else {C.hand: C.prop.prop} if C.hand else {}, swing={C.hand: C.swing[f]} if C.hand else {}, f=f)
        A.S.settle = st.settle if C.body == 'side' else 0.; A.S.bow = C.bow(f)
        try: D = (A.side if C.body == 'side' else A.front)(st)
        finally: A.S.settle = A.S.bow = 0.
        L += [f'    key k{f}'] + D; sh += f' {f} k{f}'
    return L + [sh]
def snowing(S, near):
    dx = '0' if not S.follow else ','.join(f'{-v:.1f}' for v in S.scroll); return [f'  fx snow n={14 if near else 150} v={3.4 if near else 2.} near={near} seed={sum(map(ord, S.name)) + near} dx={dx}']
class Place:
    """What every place can do; a place of tools/book.py overrides what it does its own way."""
    about = ''; words = []; things = {}; weather = ('rain',); road = 'road'; glow = 1.                 # glow: how strongly a lantern lights what is near
    def settle(p, S, held): S.events = []                       # held: what this place remembers from shot to shot of a scene. Raise Fault if the shot goes against it. S.events: frames on which something happens
    def tint(p, S): return None                                 # a colour: the people stand in this light, and draw() has seen to the rest. None: the evening is laid over the whole picture
    def rim(p, S): return 'ffd9a0'                              # the light along the edge of a figure
    def draw(p, S, people): return people                       # the layers of the picture, back to front, with the people among them
    def lights(p, S): return []                                 # lamps and beams, over everything
    def step(p, seed, heavy): from .sound import step; return step(seed, heavy)
    def moments(p, F): return []                                # seconds of the film when the music should open
    def sound(p, F, M, here): pass
def one(S, book):
    """One shot as it stands in a .keys file."""
    P = book.places[S.place]; L = []
    L += ['shot ' + S.name] + (['  rain 26 lean=.30 near=0'] if S.rain else []) + ['  cam ' + '  '.join(f'{f} {x:.1f},{y:.1f} {z:.3f}' for f, x, y, z in S.cam)]
    for C in S.cast.values():
        for b in sorted({b for _, b in C.bases}): L.append(f'    turn {C.who}_{b} ' + ' '.join(f'{f}:{b}@{a}' + (f'/{d}' if d else '') for f, a, d in C.turn) + ' dip=8 blink=0')
    L += P.draw(S, sum([figure(S, C, k, P) for k, C in enumerate(S.cast.values())], snowing(S, 0) if S.snow else []) + (snowing(S, 1) if S.snow else [])); a, c, e = LIGHTS[S.light]; L += [f'  fx dusk c={c} to={e} a={a}'] if not P.tint(S) else []
    for C in S.cast.values():
        if not C.hand or not C.prop.light or C.takes: continue
        T = S.cast[C.gives.to] if C.gives else None; L += [f'  fx lamp r={(640 if S.size == "close" else 400 * C.s / .92 + 40):.0f} a={(.8 if S.size == "close" else .7) * P.glow:.2f} p=' + '|'.join('%.1f,%.1f' % flame(T if T and f in T.hold else C, f) for f in range(S.n))]
    return L + P.lights(S)
def sound(F, book, out):
    from .sound import Track
    from .score import score
    D = F.frames / FPS; M = Track(D); used = [p for k, p in book.places.items() if any(S.place == k for S in F.shots)]; marks = [((S.at + t) / FPS, k) for S in F.shots for t, k in S.marks]
    for p in used: p.sound(F, M, lambda S, p=p: book.places[S.place] is p)
    for S in F.shots:
        for C in S.cast.values():
            g = {'far': .10, 'close': .14}.get(S.size, .25) * 2.6 * (1. if C.actor.weight < .6 else 1.2)
            for f in C.gait.steps:
                if -60 < C.px[f] < 1340: M.add(book.places[S.place].step(f * 7 + int(C.actor.weight * 100), C.actor.weight), (S.at + f) / FPS, g * (.85 + .06 * (f * 7 % 5)), max(-.8, min(.8, C.px[f] / 640 - 1)), room=.08)
            for t in C.lifts:
                for j, a in ((4, .05), (12, .07), (22, .04)): M.add(C.prop.sound(t + j), (S.at + t + j) / FPS, a, max(-.6, min(.6, C.px[t] / 640 - 1)), room=.3)
    big = [t for p in used for t in p.moments(F)]; marks += [(t, 'swell') for t in big if not any(k == 'swell' and abs(u - t) < 8 for u, k in marks)]
    T = Track(D); said = [(S, e) for S in F.shots for e in S.said if e.clip]
    for a, b, style, k in sections(F): m = [(t - a, q) for t, q in marks if a <= t < b]; score(T.part(a, b), style, next((t for t, q in m if q == 'tune'), None), next((t for t, q in m if q == 'swell'), None), k)
    if said:                                                                                 # the music and the place step back while somebody speaks
        u = np.arange(len(M.dry)) / 48000; V = Track(D); low = np.ones(len(u)); rms = lambda x: float(np.sqrt((x ** 2).mean())) + 1e-9
        for S, e in said:
            x = np.interp(np.arange(int(e.clip.d * 48000)) / 48000, np.arange(len(e.clip.x)) / speech.SR, e.clip.x); x = speech.level(x, 48000); x *= .115 / max(1e-5, np.sqrt((x[np.abs(x) > .1 * np.abs(x).max()] ** 2).mean())); C = S.cast[e.who]; far = {'far': .55, 'close': 1.}.get(S.size, .85)
            V.add(x, (S.at + e.at) / FPS, far, float(np.clip(C.px[min(e.at, S.n - 1)] / 640 - 1, -.5, .5)) * .6, room={'close': .05, 'medium': .08}.get(S.size, .16))
        bed = M.dry + T.dry + .7 * (M.wet + T.wet); loud_ = np.percentile([rms(bed[p:p + 24000]) for p in range(0, max(1, len(bed) - 24000), 12000)], 90); lev = np.mean([rms(V.dry[int((S.at + e.at) / FPS * 48000):int(((S.at + e.at) / FPS + e.clip.d) * 48000)]) for S, e in said]); g0 = min(1., lev / loud_ * 10 ** (-3 / 20))        # the voices are the measure: nothing in the film is louder than they are
        for q in (T, M): q.dry *= g0; q.wet *= g0
        for S, e in said:
            a = (S.at + e.at) / FPS; i, j = int(a * 48000), int((a + e.clip.d) * 48000); s = rms(V.dry[i:j]); back = max(rms((M.dry + T.dry + .7 * (M.wet + T.wet))[p:p + 24000]) for p in range(i, max(i + 1, j - 24000), 12000)); g = min(.7, s / back * 10 ** (-CLEAR / 20))
            low = np.minimum(low, np.interp(u, [a - .6, a - .1, a + e.clip.d + .15, a + e.clip.d + 1.3], [1., g, g, 1.]))
        low = low[:, None]; T.dry *= low; T.wet *= low; M.dry *= low; M.wet *= low
        for q in ('dry', 'wet'): setattr(M, q, getattr(M, q) + getattr(V, q))
    M.dry += T.dry; M.wet += T.wet
    return M.write(out)
def sections(F):
    """The music of a long film: (from, to, style, which one it is). A scene has its own piece; a scene of more than a minute has several, each in another key and led by another instrument, with the place alone to be heard between them."""
    out = []; G = []
    for S in F.shots:
        if S.opens or not G: G.append([])
        G[-1].append(S)
    for g in G:
        n = max(1, round(sum(S.n for S in g) / FPS / 50)); goal = sum(S.n for S in g) / n; part = [[]]
        for S in g:
            if part[-1] and len(part) < n and sum(q.n for q in part[-1]) + S.n / 2 > goal: part.append([])
            part[-1].append(S)
        for p in part:
            style = p[0].music; q = [v for S in p for C in S.cast.values() for t, k, v in C.acts if k == 'feels']; low = sum(v in ('sad', 'worried', 'cross') for v in q); rest = sum(v in ('tired', 'asleep', 'calm') for v in q); up = len(q) - low - rest
            if style == 'auto': style = 'sad' if low > up else 'quiet' if rest > up else 'waltz'
            if style != 'none': out.append([p[0].at / FPS, (p[-1].at + p[-1].n) / FPS, style, len(out)])
    for a, b in zip(out, out[1:]):
        if b[0] - a[1] < 1 and a[1] - a[0] > 14: a[1] -= 3.                    # a breath
    return out
