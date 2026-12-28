"""Arms at work, for engine/arms.py: Oriel at three-quarters thinks, sees something and points; Harl, facing us, greets, wonders and approves. One set of poses, two bodies."""
import math, os, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import harl, oriel as o
from engine.arms import Act, pose
from engine.stride import dup, ease, mix, put, rest
from turning import own_line, scene
import re
N, M = 108, 132
ORIEL = dict(l=Act([(0, 'chin'), (44, 'aside', 11), (92, 'present', 12)], o.ARMS34), r=Act([(0, pose((-.42, .60, .40), (.75, .7, .1), (-1, -.20, .06), (0, .1, -1), 'flat')), (42, 'rest', 14), (94, 'hip', 14)], o.ARMS))
HARL = dict(l=Act([(0, 'rest'), (20, 'wave', 13), (62, 'shrug', 12), (100, 'thumb', 12)], harl.ARMS), r=Act([(0, 'rest'), (62, 'shrug', 12), (98, 'hip', 14)], harl.ARMS))
def oriel_at(f, x, y, s):
    """Her weight goes back before the arm goes out, then over the front foot. The boots stay."""
    lean = mix([0, 28, 34, 46, 56, 80, 94, 108], [0, 0, -4, 7, 5, 5, 2, 2])(f); up = 1.6 * math.sin(f / 21 * math.pi) + mix([0, 32, 37, 46, 56], [0, 0, 5, -2, 0])(f); mood = 'shut' if f in (30, 31, 32) else 'calm' if f < 33 else 'awe' if f < 50 else 'grin'
    legs = [l for l in o.three(x, y, s) if re.match(r'(tf|tn|ln|lf)', l.split()[1])]; k = {i: a.at(f) for i, a in ORIEL.items()}; q = o.parts34(x + lean * s, y + up * s, s, mood, o.wind(9, f / 9), None, arms=k)
    return q['can'] + q['hairb'] + legs + q['neck'] + q['face'] + q['look'] + q['body'] + q['coat'] + q['hairf']
def film():
    own = lambda t: t; L = o.header() + [f'color {k}_ {v}' for k, v in harl.COL.items()] + [own_line(q, own) for q in harl.props() if not q.startswith('color ')]
    def back(cut):
        out = []
        for n in ('sky', 'cl0', 'cl1', 'sea', 'poles', 'ground'): out += [q for q in scene('path', n) if not q.startswith('    path')]
        return out
    L += ['shot her', f'  cam 0 640,330 1.5  {N} 650,326 1.58'] + back('her') + ['  layer shadow', '    key A', '      fill s 1a1c30 a=.42 soft=4 : 500,646 610,635 740,643 620,653', '  layer her', '    edge ffd9a0 1.5 1,-.5']; sh = '    sheet on=1'
    for f in range(N): L += [f'    key k{f}'] + dup(oriel_at(f, 610, 640, .84)); sh += f' {f} k{f}'
    L += [sh, 'shot him', f'  cam 0 640,342 1.2  {M} 640,334 1.26'] + back('him') + ['  layer shadow', '    key A', '      fill s 1a1c30 a=.42 soft=4 : 480,646 610,633 800,643 640,655', '  layer him', '    edge ffd9a0 1.5 1,-.5']; sh = '    sheet on=1'
    for f in range(M):
        nod = mix([0, 8, 20, 50, 60, 84, 98, 106, 114, 132], [0, -2, 3, 2, -6, -5, 0, 5, 0, 0])(f); bob = 1.4 * math.sin(f / 22 * math.pi) + mix([0, 9, 20, 28, 50, 62, 86, 100, 108], [0, 4, -2, 0, 3, -4, -2, 2, 0])(f)
        L += [f'    key k{f}'] + [own_line(l, own) for l in dup(harl.front(640, 640, .92, {i: a.at(f) for i, a in HARL.items()}, nod=nod, bob=bob))]; sh += f' {f} k{f}'
    L.append(sh); harl.save('gestures', L, N + M, [{'shot': 'her', 'from': 0}, {'shot': 'him', 'from': N}])
    for who, at, acts, n in (('Oriel', lambda k: o.ARMS34 if k == 'l' else o.ARMS, ORIEL, N), ('Harl', lambda k: harl.ARMS, HARL, M)):
        for k, a in acts.items(): print(who, k, at(k).check(a, n, side=k) or 'nothing wrong')
if __name__ == '__main__': film()
