"""A railway halt high in the mountains, in snow: a platform with lamps, a timber station house, and one red railcar that comes, waits and goes.
Everything on the platform is drawn once in the size of the people (0,0 on the ground) and set down with engine/stride.py put(); mountains and sky lie behind."""
import math, os, random, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from engine.arms import Prop
from engine.scene import FPS, Fault, Place
from engine.stride import put
PARCEL = Prop("""
line str 2.4 c=8a2c34 t=0,0 min=1 : -22,46! -14,16 0,0 14,16 22,46!
fill box c4935c w=2.2 c=ink shade=966a40,-10,-6 : -52,46! 52,46! 52,126! -52,126!
fill lid d6a86e w=1.8 c=ink : -56,40! 56,40! 56,58! -56,58!
fill rv c23a40 : -9,40! 9,40! 9,126! -9,126!
fill rh c23a40 : -52,82! 52,82! 52,96! -52,96!
fill bwl d8494c w=1.8 c=ink shade=982a34,3,-3 : 0,40! -12,22 -34,18 -36,34 -20,42
fill bwr d8494c w=1.8 c=ink shade=982a34,3,-3 : 0,40! 12,22 34,18 36,34 20,42
fill kn b8343a w=1.6 c=ink : -7,32! 7,32! 8,46! -8,46!
fill tag f4e8d0 w=1.4 c=ink : 22,62! 44,58! 47,74! 25,78!
""", size=.66, hang=True)
SKY = dict(sunset='5f78bb,b39bcb,f3b6a2,ffe0b4', dusk='3a4a92,7a76b8,d398ae,f2c4a8', evening='1a2660,34478c,6a74b4,a994bc', night='0b1236,17285c,2c4a84,4e70a4')
TINT = dict(sunset=('f6e2de', 'fff4ee'), dusk=('b4b2de', 'e2d2e0'), evening=('7c86c8', 'd3bdca'), night=('5767b0', 'b6a9cb'))          # the place, the people
def times(a, b): return ''.join('%02x' % int(int(a[i:i + 2], 16) * int(b[i:i + 2], 16) / 255) for i in (0, 2, 4))
def ridge(n, A, base, body, snow, lit, seed):
    """A range of peaks: rock, snow on its shoulders, and the side that has the light."""
    r = random.Random(seed); V = [((a[0] + b[0]) / 2 + r.uniform(-20, 20), max(a[1], b[1]) + .52 * (base - max(a[1], b[1]))) for a, b in zip(A, A[1:])]; P = [(A[0][0], A[0][1])]
    for v, b in zip(V, A[1:]): P += [v, b]
    out = []; j = lambda a, b, k: (a[0] + (b[0] - a[0]) * k + r.uniform(-9, 9), a[1] + (b[1] - a[1]) * k + r.uniform(-7, 7)); pts = []
    for a, b in zip(P, P[1:]): pts += [a, j(a, b, .3), j(a, b, .62), j(a, b, .85)]
    s = lambda Q: ' '.join(f'{x:.0f},{y:.0f}!' for x, y in Q); out.append(f'      fill {n} {body} w=1.6 c={times(body, "9a96b8")} : {pts[0][0]:.0f},{base}! {s(pts)} {P[-1][0]:.0f},{P[-1][1]:.0f}! {P[-1][0]:.0f},{base}!')
    for i, (x, y) in enumerate(A[1:-1]):
        l, q = V[i], V[i + 1]; h = base - y; w, u = q[0] - x, x - l[0]
        out.append(f'      fill {n}s{i} {snow} in={n} : {s([(x, y - 9), (x + w * .5, y + (q[1] - y) * .5 - 6), (x + w * .34, y + h * .30), (x + w * .22, y + h * .22), (x + w * .10, y + h * .44), (x - u * .02, y + h * .27), (x - u * .16, y + h * .40), (x - u * .22, y + h * .24), (x - u * .40, y + h * .30), (x - u * .52, y + (l[1] - y) * .5 - 6)])}')
        out.append(f'      fill {n}l{i} {lit} in={n} : {s([(x, y - 9), (x + w * .5, y + (q[1] - y) * .5 - 6), (x + w * .36, y + h * .27), (x + w * .24, y + h * .18), (x + w * .13, y + h * .34), (x + w * .08, y + h * .15), (x + w * .02, y + h * .22)])}')
    return out
def pine(n, x, y, h, c='35566c', d='23405a', snow='eef2fc', seed=0):
    """A spruce with snow lying on every tier."""
    r = random.Random(seed + int(x)); T = 5; R = []; L = []; S = []
    for k in range(T):
        u = (k + 1) / T; w = h * .23 * u ** .85 * r.uniform(.9, 1.1); b = y - h * (1 - u) * .94 - h * .06; R += [(x + w, b), (x + w * .42, b - h * .035)]; L += [(x - w, b + r.uniform(-4, 4)), (x - w * .42, b - h * .035)]; t = b - h * .17
        S.append([(x, t), (x + w * .46, b - h * .075), (x + w * .92, b - h * .012), (x + w * .5, b - h * .03), (x + w * .24, b - h * .005), (x + w * .04, b - h * .055), (x - w * .22, b - h * .012), (x - w * .4, b - h * .06), (x - w * .84, b - h * .01), (x - w * .46, b - h * .08)])
    s = lambda Q: ' '.join(f'{a:.0f},{b:.0f}!' for a, b in Q); return [f'      fill {n}t 4a3c4c : {x - h * .022:.0f},{y - h * .1:.0f}! {x + h * .022:.0f},{y - h * .1:.0f}! {x + h * .026:.0f},{y + 4:.0f}! {x - h * .026:.0f},{y + 4:.0f}!', f'      fill {n} {c} w=1.6 c=1c2c44 shade={d},{h * .05:.1f},-3 : {x:.0f},{y - h:.0f}! {s(R)} {s(L[::-1])}'] + [f'      fill {n}w{k} {snow} in={n} : {s(q)}' for k, q in enumerate(S)]
CLOCK = dict(sunset=4.4, dusk=5.7, evening=8.1, night=11.3)                                              # what the station clock says
def hands(h): return ''.join(f"line {n} 5 c=ink t=0,.3 : 66,-374 {66 + r * math.sin(a):.0f},{-374 - r * math.cos(a):.0f}\n" for n, r, a in (('ch', 21, h * math.pi / 6), ('cm', 33, h % 1 * 2 * math.pi)))
HOUSE = """
fill wl a8574a w=2.4 c=ink to=8c4440 from=0,-520 til=0,0 : -640,-530! 0,-530! 0,0! -640,0!
fill wsh 7a3a3e a=.75 in=wl : -640,-530! 0,-530! 0,-452! -640,-468!
line p1 1.6 c=7a3a3a t=0,0 in=wl : -640,-420 0,-420
line p2 1.6 c=7a3a3a t=0,0 in=wl : -640,-348 0,-348
line p3 1.6 c=7a3a3a t=0,0 in=wl : -640,-276 0,-276
line p4 1.6 c=7a3a3a t=0,0 in=wl : -640,-204 0,-204
line p5 1.6 c=7a3a3a t=0,0 in=wl : -640,-132 0,-132
line p6 1.6 c=7a3a3a t=0,0 in=wl : -640,-60 0,-60
fill co ead9bc w=2 c=ink shade=bda58c,-6,0 : -26,-530! 0,-530! 0,0! -26,0!
fill wf ead9bc w=2.2 c=ink shade=bda58c,-5,-5 : -272,-412! -84,-412! -84,-188! -272,-188!
fill dr 4a6a6a w=2.2 c=ink shade=365054,8,0 : -500,-420! -350,-420! -350,0! -500,0!
fill df ead9bc w=2 c=ink : -516,-436! -334,-436! -334,0! -350,0! -350,-420! -500,-420! -500,0! -516,0!
dot dk e8c060 -370,-196 7,7
fill ws f2f4fd w=2 c=ink : -284,-190! -240,-204 -180,-198 -120,-206 -72,-190! -72,-178! -284,-178!
fill rf 5b4a5e w=2.4 c=ink : 92,-512! 70,-548! -170,-770! -720,-770! -720,-512!
fill rs f2f4fd w=2.6 c=ink shade=bcc4e4,10,-12 : 108,-516! 112,-552 84,-582! -40,-690 -160,-796! -260,-812 -480,-806 -740,-812! -740,-560! -660,-540 -600,-552 -520,-536 -430,-550 -350,-534 -260,-548 -170,-532 -90,-546 0,-528 60,-540
fill ic1 dfe8fb w=1.4 c=ink : -430,-552! -414,-552! -423,-500!
fill ic2 dfe8fb w=1.4 c=ink : -250,-550! -232,-550! -242,-514!
fill ic3 dfe8fb w=1.4 c=ink : -60,-544! -42,-540! -52,-486!
fill ic4 dfe8fb w=1.4 c=ink : 30,-534! 46,-536! 37,-498!
line br 6 c=ink t=0,0 min=1 : 0,-440! 66,-440! 66,-420!
dot ck 3a3444 66,-374 50,50
dot cf fbf3e0 66,-374 41,41
{hands}fill cs f2f4fd w=1.8 c=ink : 20,-402! 34,-430 66,-442 98,-430 112,-402! 92,-414 66,-420 40,-414
"""
PANES = [('w', (-258, -398, -98, -202)), ('d', (-482, -400, -368, -270))]
LAMP = """
fill bs 3c3a50 w=2 c=ink shade=28273a,6,0 : -17,0! -13,-34! 13,-34! 17,0!
fill ps 3c3a50 w=2 c=ink shade=28273a,5,0 : -6,-30! -6,-590! 6,-590! 6,-30!
fill rg 3c3a50 w=1.8 c=ink : -12,-400! 12,-400! 12,-386! -12,-386!
fill cu 3c3a50 w=2 c=ink : -20,-590! 20,-590! 14,-576! -14,-576!
fill gl {glass} w=2 c=ink : -20,-592! 20,-592! 30,-652! -30,-652!
line g1 2 c=ink t=0,0 min=1 : -7,-592! -10,-652!
line g2 2 c=ink t=0,0 min=1 : 7,-592! 10,-652!
fill cp 3c3a50 w=2 c=ink : -38,-650! 38,-650! 14,-680! -14,-680!
fill sn f2f4fd w=1.8 c=ink shade=bcc4e4,4,-4 : -40,-650! -34,-674 -14,-694 6,-698 28,-684 42,-650! 20,-658 -10,-654
fill sb f2f4fd w=1.6 c=ink shade=bcc4e4,5,-3 : -32,2! -22,-14 0,-20 22,-14 34,2!
"""
BENCH = """
fill l1 3c3a50 w=1.8 c=ink : -150,-96! -134,-96! -130,0! -146,0!
fill l2 3c3a50 w=1.8 c=ink : 134,-96! 150,-96! 146,0! 130,0!
fill bk 8a5a44 w=2 c=ink shade=653e34,0,-6 : -172,-206! 172,-206! 172,-168! -172,-168!
fill b2 8a5a44 w=2 c=ink shade=653e34,0,-6 : -172,-156! 172,-156! 172,-122! -172,-122!
fill st 9a6850 w=2 c=ink shade=6f4639,0,-6 : -180,-104! 180,-104! 184,-84! -184,-84!
fill s1 f2f4fd w=1.8 c=ink shade=bcc4e4,6,-6 : -174,-204! -160,-224 -90,-230 -20,-222 60,-232 140,-226 176,-204! 90,-198 0,-204 -90,-198
fill s2 f2f4fd w=1.8 c=ink shade=bcc4e4,6,-6 : -182,-102! -170,-122 -60,-128 40,-120 150,-126 184,-102! 60,-94 -70,-96
"""
R0 = 950                                                                                   # half a railcar
CAR = [f'fill und 2c2a3a w=2 c=ink : -{R0 - 40},-60! {R0 - 40},-60! {R0 - 60},30! -{R0 - 60},30!',
       f'fill bod b23a3c w=3 c=ink shade=7e2632,0,-26 : -{R0 - 70},-600! {R0 - 70},-600! {R0 - 20},-540 {R0},-300 {R0},-40! -{R0},-40! -{R0},-300 -{R0 - 20},-540',
       f'fill crm f0e0c0 in=bod : -{R0 + 40},-520! {R0 + 40},-520! {R0 + 40},-236! -{R0 + 40},-236!', f'fill cr2 cfb795 in=bod : -{R0 + 40},-262! {R0 + 40},-262! {R0 + 40},-236! -{R0 + 40},-236!', f'line st 3 c=e8c060 t=0,0 in=bod : -{R0 + 20},-206 {R0 + 20},-206', f'line s0 2 c=ink t=0,0 in=bod : -{R0 + 20},-520 {R0 + 20},-520', f'line s1 2 c=ink t=0,0 in=bod : -{R0 + 20},-236 {R0 + 20},-236',
       f'fill rof f2f4fd w=2.6 c=ink shade=bcc4e4,0,-10 : -{R0 - 40},-592! -{R0 - 70},-628 -600,-640 -200,-632 200,-642 600,-632 {R0 - 80},-630 {R0 - 40},-592! 500,-582 100,-590 -400,-580',
       'fill dfr 7e2632 w=2.4 c=ink : -92,-544! 92,-544! 92,-44! -92,-44!', 'fill dl c24a46 w=2 c=ink shade=8c2c36,-6,0 : -84,-536! -2,-536! -2,-48! -84,-48!', 'fill dr c24a46 w=2 c=ink shade=8c2c36,-6,0 : 2,-536! 84,-536! 84,-48! 2,-48!',
       f'fill hl f6e9c8 w=2.4 c=ink : {R0 - 34},-170! {R0 - 6},-176! {R0 - 4},-126! {R0 - 34},-124!']
WIN = [(x, -486, x + 150, -300) for x in (-860, -680, -500, -320, 170, 350, 530, 710)] + [(-70, -500, -16, -330), (16, -500, 70, -330)]
def box(n, c, b, o=''): x, y, u, v = b; return f'fill {n} {c} {o} : {x},{y}! {u},{y}! {u},{v}! {x},{v}!'
class SnowStation(Place):
    """See the page words below; the drawing is in three depths: sky and mountains, the platform with what stands on it, the people."""
    about = 'a railway halt high in the mountains, in deep snow: a platform with lamps, a station house on the left, northern lights at night; things: train, lamps'
    words = ['train waits at 60               it stands in the station. It is there in every later shot of the scene, until it leaves', '1 train comes in at 60           from the left; it needs 4s to come to a stand', '3 train leaves                   to the right', 'lamps dark                       they are lit from dusk on, unless you say so; later shots of the scene remember it', '2 lamps light']
    weather = ('snow',); road = 'platform'; glow = .55
    def __init__(p): p.things = dict(train=p.train, lamps=p.lamps)
    def train(p, S, t, w):
        T = S.things; at = None
        if 'at' in w: at = float(w[w.index('at') + 1]) * 12.8; w = w[:w.index('at')]
        if t is None:
            if w[:1] != ['waits']: raise Fault('train waits at 60; or later in the shot: 1 train comes in at 60, 3 train leaves')
            T['train'] = dict(at=at or 768., come=None, go=None)
        elif w[:1] == ['comes']:
            if 'train' in T: raise Fault('the train is here already')
            if S.n - t < 96: raise Fault(f'the train needs 4s to come to a stand and the shot ends {(S.n - t) / FPS:.1f}s after it comes in')
            T['train'] = dict(at=at or 768., come=t, go=None)
        elif w[:1] == ['leaves']: T['goes'] = t
        else: raise Fault('a train waits, comes in or leaves: 1 train comes in at 60')
    def lamps(p, S, t, w):
        if t is None and w in (['dark'], ['lit']): S.things['lamps'] = w[0]
        elif t is not None and w in (['light'], ['light', 'up']): S.things['lamps'] = t
        else: raise Fault('lamps dark, or lamps lit; later in the shot: 2 lamps light')
    def settle(p, S, held):
        T = S.things; S.events = []; there = held.get('train')
        if 'train' in T and there and T['train']['come'] is not None: raise Fault(f'the train is in the station since shot {held["since"]}; it has to leave first')
        if 'train' not in T and there: T['train'] = dict(at=there, come=None, go=None)                # it stands where it stood
        if 'goes' in T:
            if 'train' not in T: raise Fault('there is no train to leave; begin with: train waits at 60')
            c = T['train']['come']
            if c is not None and T['goes'] < c + 108: raise Fault('the train has not come to a stand yet when it leaves')
            T['train']['go'] = T['goes']; S.events.append(T['goes'])
        if 'train' in T and T['train']['come'] is not None: S.events += [T['train']['come'], T['train']['come'] + 90]
        if 'train' in T: held['train'] = None if T['train']['go'] is not None else T['train']['at']; held['since'] = S.name if not there else held['since']
        a = T.get('lamps', held.get('lamps', 'dark' if S.light == 'sunset' else 'lit'))
        if a == 'dark' and held.get('lamps') == 'lit' and 'lamps' in T: raise Fault('the lamps are lit already; they stay lit for the scene')
        if isinstance(a, int): S.events.append(a)
        T['lamps'] = a; held['lamps'] = 'dark' if a == 'dark' else 'lit'
        if 'lamps' not in T or (a == 'dark' and S.light == 'sunset'): held.pop('lamps')              # nobody lit them yet; dusk will
    def scale(p, S): return .36 if S.size == 'far' else .84
    def ground(p, S): return 612 if S.size == 'far' else 598                                         # the back edge of the platform
    def tint(p, S): return TINT[S.light][1]
    def rim(p, S): return dict(sunset='ffd9a0', dusk='ffcf9c', evening='ffd28e', night='cfe6ff')[S.light]
    def run(p, S, k): return '    path ' + ' '.join(f'{f}:{-(S.base + S.scroll[f]) * k:.1f},0' for f in range(0, S.n, 1 if S.follow else max(1, S.n - 1)))
    def lit(p, S): a = S.things['lamps']; return None if a == 'dark' else -60 if a == 'lit' else a
    def posts(p, S):
        """Where the lamps stand: evenly along the platform, moved so that none grows out of somebody's hat."""
        gap = 300 if S.size == 'far' else 620; keep = [p.house(S) + 60 * p.scale(S)] + ([] if S.follow else [C.px[-1] for C in S.cast.values() if C.gait.settle[-1] >= 1]); r = gap // 2; x0 = 330 if gap > 400 else 165
        dx = max(range(-r, r + 1, 20), key=lambda d: (min([abs(x0 + gap * j + d - k) for k in keep for j in range(6)] or [0]) // 25, -abs(d))); return [x0 + gap * j + dx for j in range(5 if gap > 400 else 8)]
    def house(p, S): return 196 if S.size == 'far' else 122                                           # its near corner; the clock hangs beside it
    def engine(p, S, f):
        """Where the middle of the railcar is on frame f."""
        T = S.things['train']; z = p.scale(S); far = T['at'] + R0 * z + 90
        if T['go'] is not None and f >= T['go']: return T['at'] + 1.15 * z / .84 * (f - T['go']) ** 1.72 / 3
        if T['come'] is not None: u = min(1, max(0, (f - T['come']) / 96)); return T['at'] - far * (1 - u) ** 2.1
        return T['at']
    def draw(p, S, people):
        n = S.light in ('evening', 'night'); bg, _ = TINT[S.light]; z, g = p.scale(S), p.ground(S); T = S.things; r = random.Random(7); L = ['  layer sky', '    key A', f'      fill s {SKY[S.light].split(",")[0]} to={",".join(SKY[S.light].split(",")[1:])} from=0,-20 til=0,520 tex=.05,220,60 : -120,-120! 1400,-120! 1400,840! -120,840!']
        if n: L += [f'      dot st{k} {r.choice(("ffffff", "dfe8ff", "fff0d8"))} {r.uniform(-60, 1340):.0f},{r.uniform(-60, 330) ** 1.0:.0f} {(q := r.uniform(.7, 1.9)):.1f},{q:.1f}' for k in range(90 if S.light == 'night' else 45)]
        else: L += [f'      fill cd{k} ffe6d8 a={a} soft=5 : {x},{y} {x + w * .3},{y - 9} {x + w * .7},{y - 5} {x + w},{y + 2} {x + w * .6},{y + 8} {x + w * .2},{y + 7}' for k, (x, y, w, a) in enumerate(((90, 150, 330, .5), (760, 96, 420, .45), (520, 236, 260, .4), (1010, 262, 300, .45)))]
        if n: L += [f'  fx aurora y={262 if S.size != "close" else 330} h={236 if S.light == "night" else 190} a={.95 if S.light == "night" else .5}']
        lit = dict(sunset='ffcdb8', dusk='f2b6b8', evening='c3c6ee', night='c9dcf6')[S.light]; soft = lambda q, v: [l.replace(' : ', f' soft={v} : ', 1) if ' fill ' in l and 'soft=' not in l else l for l in q if ' line ' not in l]
        far = ridge('ra', [(-160, 350), (-40, 300), (120, 215), (290, 300), (470, 165), (650, 285), (810, 205), (990, 300), (1165, 175), (1330, 290), (1460, 330)], 560, 'a7a6d0', 'd6d8f0', 'f3eefc', 3); near = ridge('rb', [(-200, 470), (-30, 380), (200, 440), (390, 372), (620, 450), (860, 384), (1060, 446), (1250, 362), (1480, 460)], 620, '7f88b8', 'c9d0ec', 'eceffb', 8)
        if S.light in ('sunset', 'dusk'): far = [l.replace(' f3eefc ', f' {lit} ') for l in far]; near = [l.replace(' eceffb ', f' {lit} ') for l in near]
        soften = (lambda q: soft(q, 7)) if S.size == 'close' else lambda q: q; L += ['  layer peaks', f'    tint {bg}', '    key A'] + soften(far) + ['      fill mist e8e4f6 a=.5 soft=26 : -160,470! 200,440 640,462 1000,436 1440,470! 1440,640! -160,640!'] + soften(near)
        hill = ['      fill hl dbe1f5 to=c3cbea from=0,520 til=0,640 : -260,560! 0,528 300,548 620,520 940,546 1280,522 1640,548 1960,560! 1960,780! -260,780!']
        for k in range(26): x = -220 + 84 * k + r.uniform(-22, 22); hill += pine(f'h{k}', x, 566 + r.uniform(-14, 12), r.uniform(74, 128), '4c6a86', '3a5474', 'dfe6f8', k)
        L += ['  layer hills', p.run(S, .16), f'    tint {bg}', '    key A'] + soften(hill)
        big = []
        for k, (x, h) in enumerate(((-150, 300), (30, 352), (300, 216), (560, 262), (860, 230), (1090, 330), (1236, 398), (1420, 300), (1640, 360), (1900, 280), (2080, 380))): big += pine(f'b{k}', x, 640, h * (.62 if S.size == 'far' else 1.), seed=k)
        L += ['  layer pines', p.run(S, .42), f'    tint {bg}', '    key A'] + soften(big)
        t0 = p.lit(S); posts = p.posts(S); glow = 'ffdf9a'; on = lambda f: t0 is not None and f >= t0
        if S.size == 'close':
            if 'train' in T: x = '    path ' + ' '.join(f'{f}:{p.engine(S, f) * 1.5 - 300:.1f},0' for f in range(0, S.n, 2)); L += ['  layer car', x, f'    tint {bg}', '    key A', '      fill a b23a3c soft=9 : -1500,60! 1500,60! 1500,800! -1500,800!', '      fill b f0e0c0 soft=9 : -1500,130! 1500,130! 1500,470! -1500,470!', '      fill c f2f4fd soft=9 : -1500,30! 1500,30! 1500,72! -1500,72!', '  layer carwin', x, '    key A'] + [f'      fill w{k} {glow if n or S.light == "dusk" else "a9bdd6"} soft=10 : {q},176! {q + 200},176! {q + 200},410! {q},410!' for k, q in enumerate(range(-1440, 1440, 262))]
            if t0 is not None: L += ['  layer bokeh'] + ([f'    key O', '      fill none ffffff a=0 : 0,0 1,0 1,1'] if t0 > 0 else []) + ['    key A'] + [f'      fill k{k} ffd28a a={a} soft=9 mode=screen : ' + ' '.join(f'{x + q * math.cos(v / 10 * 6.283):.0f},{y + q * math.sin(v / 10 * 6.283):.0f}' for v in range(10)) for k, (x, y, q, a) in enumerate(((150, 210, 58, .8), (1130, 250, 50, .75), (420, 330, 26, .45), (900, 350, 22, .4)))] + ([f'    sheet 0 O {t0} A/6'] if t0 > 0 else [])
            return L + people
        if 'train' in T:
            x = '    path ' + ' '.join(f'{f}:{p.engine(S, f) - (S.base * 0 + S.scroll[f]):.1f},0' for f in range(S.n)) if T['train']['come'] is not None or T['train']['go'] is not None or S.follow else f'    path 0:{T["train"]["at"]:.1f},0'
            L += ['  layer car', x, f'    tint {bg}', '    key A'] + put(CAR, 0, g + 8 * z, z) + ['  layer carwin', x] + ([] if n or S.light == 'dusk' else [f'    tint {bg}']) + ['    key A'] + put([box(f'w{k}', (glow if n or S.light == 'dusk' else 'b4c8de') + ' w=2.2 c=ink' + (' to=ffb866 from=0,-486 til=0,-300' if n or S.light == 'dusk' else ' to=dfe8f2 from=0,-486 til=0,-300'), b) for k, b in enumerate(WIN)], 0, g + 8 * z, z)
        a, b = -260, 2620; deep = 58 if S.size == 'far' else 104; plank = ['      fill pl a58a86 w=2 c=ink to=8d7580 from=0,%d til=0,%d : %d,%d! %d,%d! %d,%d! %d,%d!' % (g, g + deep, a, g, b, g, b, g + deep, a, g + deep)]
        for k in range(1, 4): y = g + deep * (k / 4) ** 1.25; plank += [f'      line pk{k} 1.5 c=5f4c5c t=0,0 : {a},{y:.0f} {b},{y:.0f}'] + [f'      line pj{k}_{j} 1.4 c=5f4c5c t=0,0 : {x:.0f},{y:.0f} {x + 2:.0f},{g + deep * ((k + 1) / 4) ** 1.25:.0f}' for j, x in enumerate(range(a + 97 * k, b, int((560 if k % 2 else 470) * z / .84)))]
        q = lambda y, h, s_, up: ' '.join(f'{x},{y - up * (h * (.55 + .45 * math.sin(x / 83 + s_) * math.cos(x / 141 + s_ * 2))):.0f}' for x in range(a, b + 1, 60))          # snow swept to both edges
        plank += [f'      fill sn1 f2f4fd w=1.8 c=8f98c4 shade=c3cbe8,0,-5 : {a},{g - 3}! {q(g - 2, 15 * z / .84, 1.3, 1)} {b},{g - 3}! {b},{g + 10}! {q(g + 7, 11 * z / .84, 4.1, -1).split(" ")[-1]} ' + ' '.join(reversed(q(g + 7, 11 * z / .84, 4.1, -1).split(' '))) + f' {a},{g + 10}!', f'      fill sn2 f2f4fd w=2 c=8f98c4 to=d5dbf1 from=0,{g + deep - 12} til=0,{g + deep + 60} : {a},{g + deep - 10}! {q(g + deep - 3, 20 * z / .84, 2.2, 1)} {b},{g + deep - 10}! {b},860! {a},860!']
        plank += [f'      fill sp{k} e6eaf8 a=.95 : {x},{y} {x + w * .3:.0f},{y - 5} {x + w * .75:.0f},{y - 3} {x + w},{y + 2} {x + w * .6:.0f},{y + 7} {x + w * .2:.0f},{y + 6}' for k, (x, y, w) in enumerate((r.uniform(-200, 2500).__round__(), round(g + deep * r.uniform(.3, .75)), round(r.uniform(90, 230) * z / .84)) for _ in range(16))]
        hx = p.house(S); glass = 'c4cee4'; things = put(HOUSE.replace('{hands}', hands(CLOCK[S.light])), hx, g + 16 * z, z, 'ho') + sum([put(LAMP.format(glass=glass), x, g + 14 * z, z, f'lp{k}') for k, x in enumerate(posts)], []) + sum([put(BENCH, x + 300 * z, g + 12 * z, z, f'bn{k}') for k, x in enumerate(posts) if k % 2 == 0], [])
        L += ['  layer platform', p.run(S, 1), f'    tint {bg}', '    key A'] + plank + ['  layer things', p.run(S, 1), f'    tint {bg}', '    key A'] + things
        wn = [box(f'pn{k}', (glow if n or S.light == 'dusk' else 'b4c8de') + ' w=2 c=ink' + (' to=ffb866 from=0,-398 til=0,-202' if n or S.light == 'dusk' else ''), b) for k, (_, b) in enumerate(PANES)] + ['line ma 4 c=5a4038 t=0,0 min=1 : -178,-398! -178,-202!', 'line mb 4 c=5a4038 t=0,0 min=1 : -258,-300! -98,-300!']; L += ['  layer panes', p.run(S, 1), '    key A'] + put(wn, hx, g + 16 * z, z)
        if t0 is not None:
            L += ['  layer lamps', p.run(S, 1)] + (['    key O', '      fill none ffffff a=0 : 0,0 1,0 1,1'] if t0 > 0 else []) + ['    key A']
            for k, x in enumerate(posts): y = g + 14 * z; L += [f'      fill gl{k} fff0c0 w={2 * z ** .8:.2f} c=ink : {x - 20 * z:.1f},{y - 592 * z:.1f}! {x + 20 * z:.1f},{y - 592 * z:.1f}! {x + 30 * z:.1f},{y - 652 * z:.1f}! {x - 30 * z:.1f},{y - 652 * z:.1f}!', f'      fill po{k} ffc878 a=.42 soft={9 * z:.0f} mode=screen : {x - 230 * z:.0f},{y + 34 * z:.0f} {x - 120 * z:.0f},{y + 8 * z:.0f} {x + 120 * z:.0f},{y + 8 * z:.0f} {x + 230 * z:.0f},{y + 34 * z:.0f} {x + 120 * z:.0f},{y + 66 * z:.0f} {x - 120 * z:.0f},{y + 66 * z:.0f}']
            if t0 > 0: L += [f'    sheet on=1 0 O {t0} A {t0 + 3} O {t0 + 5} A']
        front = ['  layer drift', p.run(S, 1.7), f'    tint {bg}', '    key A', '      fill df eef1fc to=c9d1ee from=0,690 til=0,760 soft=3 : -300,722! -60,704 180,716 420,700 700,714 980,698 1240,712 1500,700 1800,716 2100,702 2500,712 3000,704 3400,720! 3400,900! -300,900!']
        return L + people + front
    def lights(p, S):
        t0 = p.lit(S); L = []; z, g = p.scale(S), p.ground(S)
        if S.size == 'close' or t0 is None or S.light == 'sunset': return L
        a = dict(dusk=.45, evening=.62, night=.72)[S.light]; a = f'{t0 - 1}:0,{t0}:{a},{t0 + 3}:0,{t0 + 5}:{a}' if t0 > 0 else a; X = [x - S.base for x in p.posts(S)]; s = S.scroll if S.follow else [0.]
        for x in X:
            if min(abs(x - v - 640) for v in s) < 820: L += [f'  fx lamp c=ffb45c r={300 * z:.0f} a={a} p=' + '|'.join(f'{x - v:.1f},{g + 14 * z - 622 * z:.1f}' for v in s)]
        return L
    def step(p, seed, heavy): from engine.sound import crunch; return crunch(seed, heavy)
    def moments(p, F): return [(S.at + S.things['train']['come'] + 90) / FPS for S in F.shots if S.things.get('train') and S.things['train']['come'] is not None]
    def sound(p, F, M, here):
        from engine.sound import clink, hiss, horn, rails, wind
        level = dict(far=1., wide=.85, full=.8, medium=.65, close=.5); ride = lambda v: [q for S in F.shots for q in ((S.at / FPS + .25, v(S) if here(S) else 0.), ((S.at + S.n) / FPS - .25, v(S) if here(S) else 0.))]; M.add(wind(M.d + .1), 0, .30, room=.05, fade=ride(lambda S: level[S.size] * (1.25 if S.snow else 1)))
        for i, S in enumerate(F.shots):
            if not here(S): continue
            T = S.things; at = S.at / FPS; v = level[S.size]
            if T.get('train'):
                c, q = T['train']['come'], T['train']['go']
                if c is not None: M.add(rails(4.4, lambda t: max(0, 1 - t / 4) ** 1.1), at + c / FPS, .75 * v, -.2, room=.2); M.add(horn(), at + c / FPS + .1, .16 * v, -.6, room=1.); M.add(hiss(1.9), at + c / FPS + 3.7, .4 * v, .1, room=.3)
                if q is not None: d = min(9., F.frames / FPS - at - q / FPS); M.add(hiss(.8), at + q / FPS - .1, .3 * v, .1, room=.3); M.add(rails(d, lambda t: min(1, t / 5) * max(0, 1 - max(0, t - 4) / 5)), at + q / FPS, .7 * v, .25, room=.25); M.add(horn(.8), at + q / FPS + .5, .13 * v, .2, room=1.)
                elif c is None or True: k = 0 if c is None else c / FPS + 4.2; M.add(rails(max(.2, S.n / FPS - k), lambda t: .02), at + k, .35 * v, .1, room=.1)
            if isinstance(T['lamps'], int): M.add(clink(3, 1500), at + T['lamps'] / FPS, .12, 0, room=.6); M.add(clink(5, 1700), at + T['lamps'] / FPS + .2, .08, 0, room=.6)
