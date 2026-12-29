"""What a scene script can call on (engine/scene.py): the people, and the places with their things. A new character or place is added here."""
import math, os, re, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from types import SimpleNamespace as NS
import harl, oriel as o
from engine.scene import FPS, Fault
from engine.stride import dup
from engine.arms import pose
from keeper import UP, gone, tip, tower
from lantern import HAIL, LANTERN, LIFT, LOW
from turning import own_line, scene
def header(title):
    L = ['# Written by direct.py: ' + title] + o.header()[1:] + [f'color {k}_ {v}' for k, v in harl.COL.items()] + [own_line(q, 0) for q in harl.props() if not q.startswith('color ')]
    for m, k in (('calm', 'h'), ('grin', 'g'), ('laugh', 'l'), ('awe', 'a')): L += o.views(m, k) + [f'solid {k} 0:{k}.front 35:{k}.three 90:{k}.side {o.SOLID}']
    return L
mine = lambda d: [own_line(l, 0) for l in dup(d)]
# unseen: poses of the far arm that the body hides from the side. size: against Oriel; eye: height of the eyes; half: half the width; look: how far the head turns; toward: the angle at which a walker looks at us; feels: own drawings for a feeling
# seen from the side a raised arm goes up before the face, not across it
POSE = {'side up': pose((.30, -.36, .90), (.5, .8, .1), (0, -.85, .5), (-.3, .3, .9), 'open'), 'side cheer': pose((.34, -.40, .72), (.5, .9, -.1), (0, -1, .1), (-1, 0, .2), 'fist', rock=6, beat=12), 'lantern high': UP, 'lantern low': LOW, 'side lantern high': LIFT, 'side wave': HAIL}
ORIEL = NS(size=1., closeup=2.55, eye=560, half=95, S=o.S, arms=o.ARMS, cycle=28, weight=.3, base='h', look=32, toward=42, unseen=('hip', 'aside', 'present', 'chin', 'chest', 'shrug', 'back'), closed=('l',), poses=POSE, lantern=LANTERN, name_of=('oriel',), about='a storm courier: young, yellow raincoat, a canister of lightning on her back',
           feels=dict(delighted=('g', ''), laughing=('l', ''), surprised=('a', '')),
           side=lambda t: dup(o.walk(t.phase, t.x, t.y, t.s, 20 * (1 - .6 * t.settle) + 3 * t.settle * math.sin(t.f / 11), t.arms, t.hold, t.swing, face=t.face)), front=lambda t: dup(o.facing(t.x, t.y, t.s, t.arms, t.face, t.nod, t.bob, t.hold, t.swing)))
HARL = NS(size=1.095, closeup=1.96, eye=546, half=140, S=harl.S, arms=harl.ARMS, cycle=24, weight=.85, base='harl', look=28, toward=28, unseen=('hip', 'aside', 'present', 'chin', 'chest', 'fist', 'thumb', 'hold', 'shrug', 'back'), closed=(), poses=POSE, lantern=LANTERN, name_of=('harl',), feels={}, about='the lighthouse keeper: old, white beard, red cap and mittens, blue coat',
          side=lambda t: mine(tip(harl.walk(t.phase, t.x, t.y, t.s, t.face[0], t.arms, t.hold, t.swing, t.face[1]), t.nod)), front=lambda t: mine(harl.front(t.x, t.y, t.s, t.arms, t.face[0], t.nod, t.bob, t.hold, t.swing, t.face[1])))
class SeaRoad:
    """A road along the sea, storm poles, and a lighthouse on its headland."""
    about = 'a road along the sea with storm poles; things: lighthouse'
    words = ['lighthouse dark at 88', 'lighthouse lit at 88', '1.4 lighthouse lights']
    def __init__(p): p.things = dict(lighthouse=p.lighthouse)
    def lighthouse(p, S, t, w):
        T = S.things
        if t is not None:
            if w not in (['lights'], ['lights', 'up']): raise Fault('a lighthouse only lights: 1.4 lighthouse lights')
            if 'tower' not in T: raise Fault('first say where it is: lighthouse dark at 88')
            T['lit'] = t; return
        if not w or w[0] not in ('dark', 'lit') or (len(w) > 1 and (len(w) != 3 or w[1] != 'at')): raise Fault('lighthouse dark at 88, or lighthouse lit at 88')
        if S.size in ('medium', 'close'): raise Fault(f'the lighthouse is not to be seen in a {S.size} shot')
        T['tower'] = float(w[2]) * 12.8 if len(w) > 1 else 1126
        if w[0] == 'lit': T['lit'] = -60
    def clouds(p, src, S):
        out = []
        for n in ('sky', 'cl0', 'cl1', 'cl2'):
            for q in scene(src, n): m = re.match(r'    path 0:0,0 (\d+):(-?[\d.]+),0$', q); out.append(f'    path 0:0,0 {S.n}:{float(m[2]) * S.n / int(m[1]):.1f},0' if m else q)
        return out
    def draw(p, S, people):
        run = lambda k, dx: '    path ' + ' '.join(f'{f}:{-(S.base + S.scroll[f]) * k - dx:.1f},0' for f in range(0, S.n, 1 if S.follow else max(1, S.n - 1)))
        if S.size == 'close': L = p.clouds('next', S) + people
        else:
            keep = [C.px[-1] for C in S.cast.values() if C.gait.settle[-1] >= 1] + ([S.things['tower']] * 2 if 'tower' in S.things else []); dx = 0 if S.follow else max(range(0, 521, 20), key=lambda d: (min([abs((170 + 520 * j - d) - k) for k in keep for j in range(4)] or [0]) // 25, -d)); L = p.clouds('path', S)
            for n in ('sea', 'poles', 'ground'):
                if n == 'poles' and 'tower' in S.things: L += tower(S.things['tower'], 506, .95 if S.size == 'far' else 1.05)
                L += [q for q in scene('path', n) if not q.startswith('    path')][:1] + ([run(1, dx)] if n != 'sea' else []) + [q for q in scene('path', n) if not q.startswith('    path')][1:]
            fr = [q for q in scene('path', 'front') if not q.startswith('    path')]; L += people + fr[:1] + [run(1.7, 0)] + fr[1:]
        return L if S.light == 'sunset' and not S.rain else gone(L)
    def lights(p, S):
        if 'lit' not in S.things: return []
        x, y, t = S.things['tower'], 506 - 165 * (.95 if S.size == 'far' else 1.05), S.things['lit']; return [f'  fx sweep p={x:.0f},{y:.1f} at={t} turn=190 from=100 a=1', f'  fx lamp p={x:.0f},{y:.1f} r=120 c=ffd98a a={t - 1}:0,{t + 6}:1']
    def moment(p, F): return next(((S.at + S.things['lit']) / FPS for S in F.shots if S.things.get('lit', -1) >= 0), None)
    def sound(p, F, M):
        from engine.sound import clink, gull, knock, rain, sea, wind
        D = M.d + .1; level = dict(far=1., wide=.8, full=.8, medium=.6, close=.45); m = []
        for S in F.shots: m += [(S.at / FPS + .25, level[S.size]), ((S.at + S.n) / FPS - .25, level[S.size])]
        M.add(sea(D), 0, .62, room=.05, fade=m); M.add(wind(D), 0, .20, room=.05); wet = [v for S in F.shots for v in ((S.at / FPS, S.rain * 1.), ((S.at + S.n) / FPS - .05, S.rain * 1.))]
        if any(S.rain for S in F.shots): M.add(rain(D), 0, .42, room=.05, fade=wet)
        if F.shots[0].light == 'sunset' and not F.shots[0].rain: M.add(gull(), 1.5, .02, .5, room=1.2); M.add(gull(), 2.15, .015, .55, room=1.2)
        t = p.moment(F)
        if t: M.add(knock(), t - .03, .34, .45, room=.6); M.add(clink(3, 900), t - .10, .10, .45, room=.6)
actors, places = dict(oriel=ORIEL, harl=HARL), {'sea road': SeaRoad()}
