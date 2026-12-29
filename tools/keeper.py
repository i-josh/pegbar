"""The Keeper: a small film with both of them in it. Oriel comes along the sea road at dusk; Harl holds up his lantern to see who it is, knows her, and lights her way home.
Faces are engine/face.py, arms engine/arms.py, dusk, lamp and lighthouse engine/energy.py, the music and the sea tools/keeper_sound.py. Writes art/keeper.keys and shots/keeper.json."""
import math, os, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import harl, oriel as o
from engine import face
from engine.arms import Act, pose, stroll
from engine.stride import dup, mix
from lantern import HAIL, LANTERN, LOW, carry, road, shade, sheet
from turning import own_line, scene
CUTS = dict(road=120, her=100, him=104, face=144, smile=78, both=92, along=132, light=150)
UP = pose((.56, -.60, .42), (.75, .75, -.2), (-.2, -.9, .3), (-.2, .1, 1), 'grip')                        # the lantern held up beside his face
CY = 32; HC = harl.S.pace(.92, 24, 1) / o.S.pace(.84, 24, CY)                                      # her step and his, so that they go equally fast
own = lambda t: t
mine = lambda d: [own_line(l, own) for l in dup(d)]
RIM = ['    edge ffd9a0 1.5 1,-.5']
def flame(arms, p, side, turn, x, y, s, swing=0., bob=0.):
    """Where the flame of the lantern is, in the picture."""
    J, F, _, _ = arms.joints(side, p, turn); H = J[2] + F[0] * 35 * arms.size; a = math.radians(swing); return x + s * (H[0] - 78 * math.sin(a)), y + bob * s + s * (H[1] + 78 * math.cos(a))
def other(X, *a): x, y = flame(*a); return 2 * X - x, y                                         # in a layer that is mirrored about X
def lamp(P, r, a=.6): return ['  fx lamp r=%g a=%s p=%s' % (r, a, '|'.join('%.1f,%.1f' % p for p in P))]
def dusk(a, c='6673ad', to='4a4f86'): return [f'  fx dusk c={c} to={to} a={a}']
def gone(B):
    """The sun has set."""
    return [l for l in B if l.split()[1:2] not in (['su'], ['su2'], ['sun'])]
def before(L, name, new):
    """New layers just before the one called name."""
    i = next(k for k, l in enumerate(L) if l.split()[:2] == ['layer', name]); return L[:i] + new + L[i:]
def tower(x, y, s, lit=False):
    """The lighthouse on its headland, far off."""
    P = lambda L, c='!': ' '.join(f'{x + a * s:.1f},{y + b * s:.1f}{c}' for a, b in L); g = 'fff0c0' if lit else '3a4258'
    return ['  layer light', '    edge ffcf9a 1.2 -1,-.4', '    key A', f'      fill hl 3c4662 to=2c3654 from=0,{y - 40 * s:.0f} til=0,{y + 12 * s:.0f} w=1.2 c=ink : {P([(-230, 14), (-190, 2), (-150, -6), (-110, -22), (-60, -30), (0, -34), (60, -32), (110, -24), (170, -20), (400, -26), (400, 14)], "")}',
            f'      fill tw d8cfc8 to=8f8ba0 from={x - 14 * s:.0f},0 til={x + 14 * s:.0f},0 w=1.2 c=ink : {P([(-15, -32), (-10, -150), (10, -150), (15, -32)])}', f'      fill tb1 a8443c in=tw : {P([(-20, -62), (20, -62), (20, -88), (-20, -88)])}', f'      fill tb2 a8443c in=tw : {P([(-20, -112), (20, -112), (20, -136), (-20, -136)])}', f'      fill tws 2a3150 a=.35 in=tw : {P([(3, -20), (3, -160), (30, -160), (30, -20)])}',
            f'      fill gal 2f3550 w=1 c=ink : {P([(-15, -150), (15, -150), (15, -155), (-15, -155)])}', f'      fill gls {g} w=1 c=ink : {P([(-8, -155), (8, -155), (8, -174), (-8, -174)])}', f'      fill dom a8443c w=1.2 c=ink : {P([(-11, -174), (-7, -183), (0, -188), (7, -183), (11, -174)])}', f'      fill hut 6a6478 w=1 c=ink : {P([(24, -31), (24, -48), (38, -58), (54, -48), (54, -30)])}']
def film():
    H = CUTS; L = o.header() + [f'color {k}_ {v}' for k, v in harl.COL.items()] + [own_line(q, own) for q in harl.props() if not q.startswith('color ')]; bad = []
    def watch(who, arms, act, n, side, turn): bad.extend(f'{who} {side} {q}' for q in arms.check(act, n, turn, side))
    # 1 the road at sundown, somebody small on it, the lighthouse dark
    n = H['road']; s = .36; v = o.S.pace(s, 24, 28); q = road('road', n, 0, shade2(lambda f: 250 + v * f, 634, s, n) + ['  layer her'] + RIM + sheet([dup(o.walk(f / 28, 250 + v * f, 634, s, 24)) for f in range(n)]), f'  cam 0 640,350 1.02  {n} 652,366 1.12', 200)
    L += before(q, 'poles', tower(1150, 506, .95)) + dusk('.18')
    # 2 she sees a light, and waves
    n = H['her']; W = lambda f: stroll(o.S, f / 24, True); A = Act([(0, W), (25, HAIL, 16), (84, W, 22)], o.ARMS); watch('Oriel', o.ARMS, A, n, 'r', 90)
    L += road('her', n, o.S.pace(.84), shade(600, 640) + ['  layer her'] + RIM + sheet([dup(o.walk(f / 24, 600, 640, .84, 24, dict(r=A.at(f)))) for f in range(n)]), f'  cam 0 640,360 1.12  {n} 640,350 1.2') + dusk('.26')
    # 3 he has heard something: looks round, narrows his eyes, lifts the lantern
    n = H['him']; A = dict(l=Act([(0, LOW), (46, UP, 19)], harl.ARMS), r=Act([(0, 'rest')], harl.ARMS)); [watch('Harl', harl.ARMS, A[k], n, k, 0) for k in 'lr']; sw = harl.ARMS.pendulum(A['l'], n, 'l')
    M = face.mix([(0, 'gaze:0/.3'), (22, 'brow:.4,gaze:.7/0', 8), (40, 'squint:.75,gaze:.7/0', 10), (104, 'squint:.9,gaze:.7/0', 30)], (13,)); D = []; P = []
    for f in range(n):
        nod = mix([0, 10, 20, 34, 46, 62, 104], [4, 5, 0, -2, -5, -3, -4])(f); bob = 1.3 * math.sin(f / 24 * math.pi) + mix([0, 32, 46, 60, 104], [0, 5, -3, 0, 0])(f)
        D.append(mine(harl.front(640, 640, .92, {k: a.at(f) for k, a in A.items()}, f'man@f{f}', nod, bob, dict(l=LANTERN), dict(l=sw[f]), face.write(M(f))))); P.append(other(640, harl.ARMS, A['l'].at(f), 'l', 0, 640, 640, .92, sw[f], bob))
    q = road('him', n, 0, shade(640, 640) + ['  layer him', '    mirror 640'] + RIM + sheet(D), f'  cam 0 640,356 1.08  {n} 636,340 1.2', 300); L += q[:2] + ['    turn man 0:harl@0 10:harl@28/14 dip=10 blink=0'] + q[2:] + dusk('.34') + lamp(P, 330, '.7')
    # 4 close: who is it? ... it is her
    n = H['face']; x, y, z = 752, 318 + 546 * 1.96, 1.96; A = dict(l=Act([(0, UP)], harl.ARMS), r=Act([(0, 'rest')], harl.ARMS))
    M = face.mix([(0, 'squint:.9,gaze:.7/0'), (30, 'squint:1,frown:.25,gaze:.9/.1', 16), (52, 'wide:.95,brow:.4,drop:.5,gaze:.7/0', 6), (84, 'smile:.7,wide:.25,gaze:.7/0', 16), (112, 'smile:1,brow:.2,gaze:.6/0', 14)], (18, 74, 118)); D = []; P = []
    for f in range(n):
        nod = mix([0, 30, 46, 54, 66, 88, 104, 114, 126, 144], [-3, -6, -7, 3, 1, 0, 4, 5, 0, -1])(f); bob = 1.1 * math.sin(f / 24 * math.pi) + mix([0, 30, 46, 54, 70, 104, 114, 128, 144], [0, 4, 5, -5, 0, 0, 3, 0, 0])(f); g = 3.2 * math.sin(f / 15) + 1.2 * math.sin(f / 8.3)
        D.append(mine(harl.front(x, y, z, {k: a.at(f) for k, a in A.items()}, 'harl@28', nod, bob, dict(l=LANTERN), dict(l=g), face.write(M(f))))); P.append(other(x, harl.ARMS, A['l'].at(f), 'l', 0, x, y, z, g, bob))
    L += ['shot face', f'  cam 0 640,362 1.02  46 632,358 1.08  {n} 628,352 1.16'] + sum([soft(k) for k in ('sky', 'cl0', 'cl1', 'cl2')], []) + ['  layer him', f'    mirror {x}', '    edge ffd9a0 2 1,-.4'] + sheet(D) + dusk('.38') + lamp(P, 640, '.8')
    # 5 she smiles back
    L += ['shot smile', f'  cam 0 640,360 1  96 652,352 1.06'] + sum([scene('next', k) for k in ('sky', 'cl0', 'cl1', 'cl2', 'poles', 'can', 'hairb', 'face', 'look', 'body', 'coat', 'hairf')], []) + dusk('.32')
    # 6 the two of them: she comes up, he waves her in
    n = H['both']; v = o.S.pace(.84, 24, CY); X = lambda f: -110 + v * f; A = dict(l=Act([(0, UP)], harl.ARMS), r=Act([(0, 'rest'), (20, 'wave', 13), (74, 'rest', 16)], harl.ARMS)); [watch('Harl', harl.ARMS, A[k], n, k, 0) for k in 'lr']
    M = face.mix([(0, 'smile:.9,gaze:.9/0'), (n, 'smile:1,brow:.3,gaze:.7/-.3', 30)], (46,)); D = []; P = []
    for f in range(n): nod = mix([0, 20, 34, 60, 76, 92], [0, -3, 2, 2, 4, -2])(f); bob = 1.3 * math.sin(f / 22 * math.pi); g = 3 * math.sin(f / 15); D.append(mine(harl.front(930, 648, .92, {k: a.at(f) for k, a in A.items()}, 'harl@28', nod, bob, dict(l=LANTERN), dict(l=g), face.write(M(f))))); P.append(other(930, harl.ARMS, A['l'].at(f), 'l', 0, 930, 648, .92, g, bob))
    L += gone(road('both', n, 0, shade2(X, 636, .84, n) + ['  layer her'] + RIM + sheet([dup(o.walk(f / CY, X(f), 636, .84, 22)) for f in range(n)]) + shade(930, 648, 'shadow2') + ['  layer him', '    mirror 930'] + RIM + sheet(D), f'  cam 0 640,352 1.04  {n} 652,348 1.1', 520)) + dusk('.46') + lamp(P, 380, '.7')
    # 7 on together; he looks across at her
    n = H['along']; C = HC; A = Act([(0, lambda f: carry(f / C))], harl.ARMS); watch('Harl walking', harl.ARMS, A, n, 'r', 90); sway = lambda f: 7 * math.sin(2 * math.pi * (f / C - .12)) + 2 * math.sin(4 * math.pi * f / C)
    M = face.mix([(0, 'smile:.45'), (44, 'smile:.8,brow:.5,gaze:.3/-.3', 14), (92, 'smile:1,gaze:.3/-.2', 14)], (30, 78, 112)); up = lambda f: mix([0, 30, 46, 92, 108, 132], [0, 0, -3, -3, 0, 0])(f)
    him = [mine(tip(harl.walk(f / C, 452, 654, .92, arms=dict(r=A.at(f)), hold=dict(r=LANTERN), swing=dict(r=sway(f)), mood=face.write(M(f))), up(f))) for f in range(n)]; lean = lambda f: harl.S.lean(f / C)
    P = []
    for f in range(n): J, F, _, _ = harl.ARMS.joints('r', A.at(f), 90); h = J[2] + F[0] * 35 * harl.ARMS.size; a, b = lean(f)(h[0], h[1]); g = math.radians(sway(f)); P.append((452 + .92 * (a - 78 * math.sin(g)), 654 + .92 * (b + 78 * math.cos(g))))
    L += gone(road('along', n, v, shade(800, 632) + ['  layer her'] + RIM + sheet([dup(o.walk(f / CY + .2, 800, 632, .84, 22)) for f in range(n)]) + shade(452, 654, 'shadow2') + ['  layer him'] + RIM + sheet(him), f'  cam 0 640,352 1.05  {n} 632,346 1.12')) + dusk('.58') + lamp(P, 330, '.66')
    # 8 the light comes on
    n = H['light']; s = .34; v = o.S.pace(s, 24, CY); hs = s * .92 / .84; a = lambda f: 330 + v * f; b = lambda f: 215 + v * f; P = []
    for f in range(n): J, F, _, _ = harl.ARMS.joints('r', carry(f / C), 90); h = J[2] + F[0] * 35 * harl.ARMS.size; P.append((b(f) + hs * h[0], 640 + hs * (h[1] + 78)))
    q = road('light', n, 0, shade2(a, 632, s, n) + ['  layer her'] + RIM + sheet([dup(o.walk(f / CY + .2, a(f), 632, s, 22)) for f in range(n)]) + shade2(b, 640, hs, n, 'shadow2') + ['  layer him'] + RIM + sheet([mine(harl.walk(f / C, b(f), 640, hs, arms=dict(r=carry(f / C)), hold=dict(r=LANTERN), swing=dict(r=sway(f)), mood='mood=smile:.8')) for f in range(n)]), f'  cam 0 652,372 1.14  96 640,356 1.03  {n} 640,356 1.03', 500)
    L += before(gone(q), 'poles', tower(1000, 506, 1.15)) + dusk('.72', '5663a6', '3d4276') + lamp(P, 150, '.7') + [f'  fx sweep p=1000,{506 - 165 * 1.15:.1f} at=34 turn=190 from=100 a=1', f'  fx lamp p=1000,{506 - 165 * 1.15:.1f} r=120 c=ffd98a a=33:0,40:1']
    t = 0; cuts = []
    for k, n in H.items(): cuts.append(dict(shot=k, **{'from': t}, **({'start': 16} if k == 'smile' else {}))); t += n
    harl.save('keeper', L, t, cuts)
    import json; d = json.load(open('shots/keeper.json')); d['fade'] = [14, 26]; d['sound'] = 'out/keeper.wav'; json.dump(d, open('shots/keeper.json', 'w'), indent=1)
    print(t, 'frames,', round(t / 24, 1), 's;', bad or 'arms: nothing wrong')
def soft(k): return scene('next', k)
def tip(lines, a):
    """The head tipped back by a degrees: only the stamps of it."""
    out = []
    for l in lines:
        w = l.split()
        if w and w[0] == 'stamp' and 'only=neck' not in w: w[3] = f'{float(w[3]) + a:.2f}'; l = '      ' + ' '.join(w)
        out.append(l)
    return out
def shade2(X, y, s, n, name='shadow'):
    """The shadow of somebody who crosses the picture."""
    return [f'  layer {name}', f'    path 0:{X(0):.1f},0 {n}:{X(n):.1f},0', '    key A', f'      fill s 1a1c30 a=.42 soft=3 : {-140 * s / .84:.1f},{y + 6 * s} {-20 * s:.1f},{y - 7 * s} {120 * s / .84:.1f},{y + 4 * s} {-10 * s:.1f},{y + 15 * s}']
if __name__ == '__main__': film()
