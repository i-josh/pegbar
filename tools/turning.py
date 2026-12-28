"""Two heads turning on screen, neither drawn for it: Oriel (three drawn views) looks round at the storm, Harl (three) walks past and glances at us.
Each turn is one `turn` line; the wind-up, dip, blink and late hair are the engine's (engine/turn.py)."""
import json, math, os, re, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import harl, oriel as o
from engine.stride import dup
def scene(shot, layer):
    """A layer of another film, taken over as it stands."""
    s = open('art/oriel_walk.keys').read().split(f'\nshot {shot}\n')[1].split('\nshot ')[0]; return ['  layer ' + q.rstrip('\n') for q in s.split('  layer ')[1:] if q.split('\n')[0] == layer][0].split('\n')
def film():
    N, M = 84, 112; L = o.header() + [f'color {k}_ {v}' for k, v in harl.COL.items()]; own = lambda t: re.sub(r'(?<![\w.])(' + '|'.join(harl.COL) + r')(?=[ ,]|$)', r'\1_', t)
    for m, k in (('calm', 'h'), ('shut', 's'), ('grin', 'g')): L += o.views(m, k)
    L += [f'solid {k} 0:{k}.front 35:{k}.three 90:{k}.side {o.SOLID}' for k in 'hsg']
    hp = harl.props(); hp = [q for q in hp if not q.startswith('color ')]; L += [own_line(q, own) for q in hp]
    # Oriel
    x, y, z = 600, 300, 2.7; w = 2 * math.pi / 40
    L += ['shot look', f'  cam 0 640,360 1  {N} 648,356 1.05', '    turn ori 0:h@0 18:h@45 58:g@22 shut=s breathe=2.5,40'] + scene('next', 'sky')
    for j in range(3): L += scene('next', f'cl{j}')
    b = o.bust('calm', x, y, z); L += ['  layer can', '    edge ffd9a0 2 1,-.4', '    key A'] + b['can']
    heads = lambda name, only: [f'  layer {name}', '    edge ffd9a0 2 1,-.4', f'      shoot ori {x},{y} {.22 * z:.4f} 0-{N} only={only}']
    L += heads('back', 'back') + ['  layer lin', '    key A'] + o.put(o.COLLAR, x, y + 560 * z, z, ink=z ** .6) + heads('face', 'neck,face,look')
    L += o.loop('coat', lambda f: o.bust('calm', x, y, z, 14, f * w)['coat'], N, 4, ('    edge ffd9a0 2 1,-.4',)) + heads('front', 'hair')
    # Harl
    Z, X, Y, C = .92, 470, 640, 32; v = harl.S.pace(Z, 24, C); L += ['shot by', f'  cam 0 640,372 1.02  {M} 628,360 1.12', '    turn man 0:harl@90 20:harl@28/24 72:harl@90/24']; v0 = o.S.pace(.84)
    for n in ('sky', 'cl0', 'cl1', 'cl2', 'sea', 'poles', 'ground', 'front'):
        for q in scene('path', n):
            if q.startswith('    path') and n in ('poles', 'ground', 'front'): g = float(re.search(r',?(-[\d.]+),0$', q)[1]) / 96 / v0; q = f'    path 0:0,0 {M}:{g * v * M:.2f},0'
            if n != 'front': L.append(q)
        if n == 'ground':
            L += ['  layer shadow', '    key A', f'      fill s 1a1c30 a=.42 soft=4 : {X - 130},{Y + 6} {X - 20},{Y - 5} {X + 110},{Y + 3} {X - 10},{Y + 13}', '  layer man', '    edge ffd9a0 1.5 1,-.5']; sh = '    sheet on=1'
            for f in range(M): L += [f'    key k{f}'] + [own_line(l, own) for l in dup(harl.walk(f / C, X, Y, Z, f'man@f{f}'))]; sh += f' {f} k{f}'
            L.append(sh)
    L += [q if not q.startswith('    path') else f'    path 0:0,0 {M}:{-1.7 * v * M:.2f},0' for q in scene('path', 'front')]
    harl.save('turning', L, N + M, [{'shot': 'look', 'from': 0}, {'shot': 'by', 'from': N}])
def own_line(l, own):
    """Two characters in one film: his colours keep names of their own."""
    if ' : ' in l and not l.strip().startswith(('stamp', 'solid', 'prop')): a, d = l.split(' : ', 1); w = a.split(' '); i = next(k for k, q in enumerate(w) if q); w[i + 2:] = [re.sub(r'(?<=^c=)(\w+)|(?<=^to=)(\w+)|(?<=^shade=)(\w+)|(?<=^run=)(\w+)', lambda m: m[0] + '_' if m[0] in harl.COL else m[0], q) if '=' in q else q + '_' if q in harl.COL else q for q in w[i + 2:]]; return ' '.join(w) + ' : ' + d
    if l.strip().startswith('limb'): return ' '.join(re.sub(r'(?<=^shade=)(\w+)|(?<=^run=)(\w+)', lambda m: m[0] + '_' if m[0] in harl.COL else m[0], q) if '=' in q else q + '_' if q in harl.COL else q for q in l.split(' '))
    return l
if __name__ == '__main__': film()
