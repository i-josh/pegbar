"""Arms on a walk and a thing in the hand, for engine/arms.py: Oriel waves without breaking step; Harl lifts his lantern to see who it is, waves back, and walks on with it."""
import math, os, re, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import harl, oriel as o
from engine.arms import Act, Prop, pose, stroll
from engine.stride import dup, mix
from turning import own_line, scene
LANTERN = Prop("""
fill halo ffb04a a=.09 soft=26 mode=screen : -82,72 0,-12 82,72 0,156
line bail 3.4 c=2b2430 t=0,0 min=1 : -25,40! -23,14 -9,0 9,0 23,14 25,40!
fill cap 5a4a3c w=2 c=ink shade=3a2f30,7,-2 : -9,27! 9,27! 12,35! 27,44! 27,50! -27,50! -27,44! -12,35!
fill glass ffcf6b w=1.8 c=ink to=ff9a3c from=0,50 til=0,104 : -21,50! 21,50! 24,76 21,102! -21,102! -24,76
fill flame fff6d2 soft=1 : 0,60! 8,78 6,92 0,96 -6,92 -8,78
line r1 2.4 c=ink t=0,0 min=1 : -10,50! -12,76 -10,102!
line r2 2.4 c=ink t=0,0 min=1 : 10,50! 12,76 10,102!
fill foot 5a4a3c w=2 c=ink shade=3a2f30,8,-2 : -24,102! 24,102! 29,113! 29,119! -29,119! -29,113!
""", size=1., hang=True)
N, M, K = 100, 120, 80; C = 32
HAIL = pose((.26, -.24, .74), (.4, .9, .1), (.06, -1, .16), (1, 0, .10), 'open', rock=15, beat=15)          # a wave to somebody across the road: the palm out to the side
LOW = pose((.22, .93, .10), (.5, 0, -.8), (0, 1, .08), (-1, 0, .1), 'grip')
LIFT = pose((.60, -.16, .50), (.5, .9, -.2), (-.10, -.45, 1), (-1, 0, -.1), 'grip')
carry = lambda p: stroll(harl.S, p, True, 'grip', .45, .10, .22)
HER = Act([(0, lambda f: stroll(o.S, f / 24, True)), (25, HAIL, 16), (84, lambda f: stroll(o.S, f / 24, True), 22)], o.ARMS)
HIM = dict(r=Act([(0, LOW), (30, LIFT, 17), (98, LOW, 16)], harl.ARMS), l=Act([(0, 'rest'), (56, 'wave', 13), (104, 'rest', 14)], harl.ARMS))
def road(name, frames, v, figure, head, dx=0):
    """The sea road of oriel_walk, running under whoever walks it at the pace of the planted foot; v=0: nobody walks."""
    v0 = o.S.pace(.84); L = ['shot ' + name, head]
    for n in ('sky', 'cl0', 'cl1', 'cl2', 'sea', 'poles', 'ground', 'front'):
        for q in scene('path', n):
            if q.startswith('    path') and n in ('poles', 'ground', 'front'): g = -1.7 if n == 'front' else float(re.search(r',?(-[\d.]+),0$', q)[1]) / 96 / v0; q = f'    path 0:{-dx},0 {frames}:{g * v * frames - dx:.2f},0'
            L.append(q)
        if n == 'ground': L += figure
    return L
def sheet(drawings): return sum([[f'    key k{f}'] + d for f, d in enumerate(drawings)], []) + ['    sheet on=1' + ''.join(f' {f} k{f}' for f in range(len(drawings)))]
def shade(x, y, name='shadow'): return [f'  layer {name}', '    key A', f'      fill s 1a1c30 a=.42 soft=4 : {x - 140},{y + 6} {x - 20},{y - 6} {x + 120},{y + 3} {x - 10},{y + 14}']
def film():
    own = lambda t: t; mine = lambda d: [own_line(l, own) for l in dup(d)]; L = o.header() + [f'color {k}_ {v}' for k, v in harl.COL.items()] + [own_line(q, own) for q in harl.props() if not q.startswith('color ')]; rim = ['    edge ffd9a0 1.5 1,-.5']
    L += road('her', N, o.S.pace(.84), shade(600, 640) + ['  layer her'] + rim + sheet([dup(o.walk(f / 24, 600, 640, .84, 24, dict(r=HER.at(f)))) for f in range(N)]), f'  cam 0 640,360 1.12  {N} 640,350 1.2')
    sw = harl.ARMS.pendulum(HIM['r'], M, 'r'); D = []
    for f in range(M):
        nod = mix([0, 14, 30, 44, 56, 70, 90, 104, 120], [2, 5, -4, -5, -2, 3, 1, 3, 1])(f); bob = 1.4 * math.sin(f / 22 * math.pi) + mix([0, 16, 30, 40, 58, 90, 100, 120], [0, 5, -3, 0, -1, 0, 3, 0])(f)
        D.append(mine(harl.front(640, 640, .92, {k: a.at(f) for k, a in HIM.items()}, nod=nod, bob=bob, hold=dict(r=LANTERN), swing=dict(r=sw[f]))))
    L += road('him', M, 0, shade(640, 640) + ['  layer him'] + rim + sheet(D), f'  cam 0 640,352 1.08  {M} 640,344 1.16', 300)
    A = Act([(0, lambda f: carry(f / C))], harl.ARMS); sway = lambda f: 7 * math.sin(2 * math.pi * (f / C - .12)) + 2 * math.sin(4 * math.pi * f / C)
    L += road('on', K, harl.S.pace(.92, 24, C), shade(560, 640) + ['  layer him'] + rim + sheet([mine(harl.walk(f / C, 560, 640, .92, arms=dict(r=A.at(f)), hold=dict(r=LANTERN), swing=dict(r=sway(f)))) for f in range(K)]), f'  cam 0 640,356 1.03  {K} 632,350 1.09')
    harl.save('lantern', L, N + M + K, [{'shot': 'her', 'from': 0}, {'shot': 'him', 'from': N}, {'shot': 'on', 'from': N + M}])
    for who, arms, act, n, k, t in (('Oriel', o.ARMS, HER, N, 'r', 90), ('Harl', harl.ARMS, HIM['r'], M, 'r', 0), ('Harl', harl.ARMS, HIM['l'], M, 'l', 0), ('Harl walking', harl.ARMS, A, K, 'r', 90)): print(who, k, arms.check(act, n, t, k) or 'nothing wrong')
if __name__ == '__main__': film()
