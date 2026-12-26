"""Seated two-person acting. A scene is a list of beats per person plus a list of camera set-ups that cut."""
import math, random
import numpy as np
from .geom import Spring, clamp
from . import duo
EASE = dict(**{'in': lambda t: t * t}, inout=lambda t: t * t * (3 - 2 * t), out=lambda t: 1 - (1 - t) ** 3, back=lambda t: 1 + 2.3 * (t - 1) ** 3 + 1.3 * (t - 1) ** 2, linear=lambda t: t)
EMOTE = dict(                                                                          # eyes lead, brows follow, the mouth arrives last
    uneasy=dict(low=.10, lid=.06, brow=.25, sad=.55, smile=-.55, open=0, press=0), dread=dict(low=.15, lid=.12, brow=.3, sad=1, smile=-.8, open=0, press=.6), trying=dict(lid=-.1, low=0, brow=.6, sad=.8, smile=-.2, open=.42, press=0), startled=dict(lid=-.75, low=0, brow=1.05, sad=.15, smile=-.05, open=.42, press=0),
    softening=dict(lid=.10, low=.2, brow=.45, sad=.6, smile=.35, open=0, press=0), relief=dict(lid=.10, low=.60, brow=.40, sad=.35, smile=1.5, open=0, press=0), happy=dict(lid=.10, low=.65, brow=.4, sad=.1, smile=1.7, open=.46, press=0),
    smug=dict(lid=.26, low=.30, brow=.30, sad=0, anger=0, smile=1.3, open=0), grin=dict(lid=0, low=.10, brow=.55, sad=0, anger=0, smile=1.5, open=.62), deadpan=dict(lid=.14, low=0, brow=-.1, sad=0, anger=0, smile=-.12, open=0), crack=dict(lid=.02, low=.55, brow=.30, sad=.25, anger=0, smile=1.4, open=.16), wince=dict(lid=.95, low=.6, brow=-.5, sad=0, anger=.7, smile=-.9, open=.12, wide=.5),
    bright=dict(lid=0, low=0, brow=.1, sad=0, smile=1, open=.34), chatty=dict(lid=-.05, low=.1, brow=.4, sad=0, smile=.9, open=.55), concern=dict(lid=.05, low=.12, brow=.30, sad=.95, smile=-.15, open=.02), noticing=dict(lid=-.2, low=0, brow=.5, sad=.5, smile=.1, open=.12), tender=dict(lid=.20, low=.42, brow=.25, sad=.55, smile=.9, open=.04), laugh=dict(lid=.10, low=.95, brow=.4, sad=.1, smile=1.2, open=.62))
LAG = dict(lid=0, low=1, brow=2, sad=2, anger=2, smile=4, open=4, press=3)
def solve(shot):
    N, fps = shot['frames'], shot['fps']; out = [{} for _ in range(N)]
    for wi, who in enumerate(('him', 'her')):
        Z = duo.HIM0 if who == 'him' else duo.HER0; ch = {k: np.full(N, float(v)) for k, v in Z.items()}; blinks, gulps = [], []; ch['fid'] = np.zeros(N); rnd = random.Random(shot.get('seed', 7) + wi)
        def key(k, at, v, over, ease='inout'):
            at = int(max(0, at))
            if at >= N: return
            if over <= 0: ch[k][at:] = v; return
            a = ch[k]; v0 = a[at]; n = min(N - at, over); t = (np.arange(n) + 1) / over; a[at:at + n] = v0 + (v - v0) * np.array([EASE[ease](x) for x in t]); a[at + n:] = v
        for b in sorted(shot[who], key=lambda b: b['at']):
            f, d, ov, ez = b['at'], b['do'], b.get('over', 10), b.get('ease', 'inout')
            if d == 'emote': k = b.get('amount', 1); [key(c, f + LAG.get(c, 0), v * k if c not in ('open',) else v, ov, ez) for c, v in EMOTE[b['name']].items()]
            elif d == 'look':                                                          # eyes snap first, the head carries on after them
                key('gx', f, b['x'], 4, 'out'); key('gy', f, b['y'], 4, 'out'); h = b.get('head', .5); key('pitch', f + 3, b['y'] * .55 * h, ov); key('nod', f + 3, b['y'] * .20 * h, ov); key('turn', f + 3, b.get('turn', 0), ov)
                if b.get('blink', abs(b['y']) > .5): blinks.append(f)
            elif d == 'blink': blinks.append(f)
            elif d == 'gulp': gulps.append(f)
            else: key(d, f, b['value'], ov, ez)
        f = rnd.randint(30, 60)
        while f < N:
            if all(abs(f - b) > 26 for b in blinks): blinks.append(f)
            f += rnd.randint(55, 110)
        B = np.zeros(N)
        for b in blinks:
            for i, v in enumerate((.45, 1, 1, .62, .25)):
                if b + i < N: B[b + i] = max(B[b + i], v)
        for g in gulps:
            for i in range(14):
                if g + i < N: ch['gulp'][g + i] += math.sin(math.pi * (i + .5) / 14); ch['press'][g + i] += .5 * math.sin(math.pi * (i + .5) / 14)
        ph = rnd.uniform(0, 6); dart = np.zeros((N, 2)); f = 0
        while f < N: n = rnd.randint(9, 26); dart[f:f + n] = rnd.uniform(-.07, .07), rnd.uniform(-.06, .06); f += n
        cls = duo.Him if who == 'him' else duo.Her; tip = np.array([[1150., 300.]] if who == 'him' else [[2380., 560.]]); lo = np.array([[1780., 1300.]]); S = {}
        for i in range(N):
            p = {k: float(a[i]) for k, a in ch.items()}; t = i / fps; s_ = math.sin
            p['breath'] += .5 + .5 * s_(t * 1.75 + ph); p['roll'] += .010 * s_(t * .9 + ph) + .005 * s_(t * 2.1 + ph * 2); p['lean'] += .005 * s_(t * .62 + ph * 3); p['nod'] += .006 * s_(t * 1.75 + ph - .8)
            p['lid'] = max(p['lid'], B[i]) if B[i] else p['lid']; p['brow'] -= .10 * B[i]; p['gx'] += dart[i, 0]; p['gy'] += dart[i, 1]; F = p.pop('fid'); p['fidget'] = F * (s_(t * 7.5) + .4 * s_(t * 12.3 + 1)); p['hand_x'] += F * 3 * s_(t * 3.1); p['hand_y'] += F * 4 * s_(t * 3.7 + 1) - p['breath'] * 2 - p['shrug'] * 8
            Bd = cls(p); a = Bd.head(tip)[0]; m = Bd.head(lo)[0]
            if not S: S.update(a=Spring(a, 2.6, .34, fps), b=Spring(m, 1.7, .40, fps), c=Spring(m, 1.05, .36, fps))
            q = (S['a'].step(a) - a) * .85; p['hx'], p['hy'] = (float(np.clip(v, -60, 60)) for v in q); p['lx'] = float(np.clip((S['b'].step(m) - m)[0] * .8, -70, 70)) + 3 * s_(t * 1.1); p['lx2'] = float(np.clip((S['c'].step(m) - m)[0] * .7, -80, 80)) + 4 * s_(t * 1.1 - .8); out[i][who] = p
    return out
def camera(shot, f):
    q = next(c for c in reversed(shot['cuts']) if c['from'] <= f); K = q['cam']; T = [k[0] for k in K]; f = min(max(f, T[0]), T[-1])
    j = max(i for i in range(len(T)) if T[i] <= f); 
    if j == len(K) - 1: return q, K[j][1:]
    u = EASE['inout']((f - T[j]) / (T[j + 1] - T[j])); return q, [a + (b - a) * u for a, b in zip(K[j][1:], K[j + 1][1:])]

def check(shot):
    """Every landmark, every frame: finds pops (a jump the frames around it do not explain) away from cuts and blinks."""
    P = solve(shot); bad = 0; cuts = {c['from'] for c in shot['cuts']}; L = {}
    for who, cls, q in (('him', duo.Him, [(1150, 300), (1190, 840), (990, 730), (430, 1360)]), ('her', duo.Her, [(2380, 560), (1780, 900), (1950, 830), (2280, 1420)])):
        for i, pt in enumerate(q): L[f'{who}{i}'] = np.array([(cls(f[who]).torso if i == 3 else cls(f[who]).feat if i == 2 else cls(f[who]).head)(np.array([pt], float))[0] for f in P])
        L[who + ' gaze'] = np.array([(f[who]['gx'] * 27, 0) for f in P]) * .3
    L['her reach'] = np.array([(f['her']['reach'] * 456, 0) for f in P]); L['him hands'] = np.array([(f['him']['hand_x'], f['him']['hand_y']) for f in P])
    for k, a in L.items():
        v = np.hypot(*np.diff(a, axis=0).T); j = np.hypot(*np.diff(a, 2, axis=0).T); lim = 26 if 'reach' in k else 15
        for f in np.where(j > lim)[0]:
            if f + 1 not in cuts and f + 2 not in cuts: bad += 1; print(f'POP {k} frame {f + 1}: {j[f]:.1f}')
        print(f'{k:10s} fastest {v.max():5.1f} units/frame, sharpest change {j.max():5.1f}')
    print('issues:', bad)
if __name__ == '__main__':
    import json, sys; check(json.load(open(sys.argv[1])))
