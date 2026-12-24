"""Measures what an animator would catch on playback: sliding feet, popping joints, broken reach, dead holds."""
import sys, json, numpy as np
from engine.performance import solve, TOE, HEEL
from engine.geom import rot
from engine.space import V3, wrap
shot = json.load(open(sys.argv[1])); P = solve(shot); bad = 0
def say(ok, m):
    global bad; bad += not ok; print(('PASS ' if ok else 'FAIL ') + m)
def contact(l, q, rz=0): o = rot(q, l['ang']); return l['ankle'] + V3(o[0] * np.sin(l['face']), o[1], o[0] * np.cos(l['face']) + rz)
slip = sink = 0; both = 0; air = 0
for a, b in zip(P, P[1:]):
    for k in 'LR':
        A, B = a['legs'][k], b['legs'][k]
        if A['planted'] and B['planted']: q = TOE if A['ang'] > 0 or B['ang'] > 0 else HEEL; slip = max(slip, float(np.hypot(*(contact(A, q, a['rz']) - contact(B, q, b['rz']))[[0, 2]])))
    air = air + 1 if not any(l['planted'] for l in b['legs'].values()) else 0; both = max(both, air)
sink = max(max(contact(l, q)[1] for q in (TOE, HEEL)) for p in P for l in p['legs'].values())
say(slip < .8, f'foot slide while planted: {slip:.2f} units'); say(sink < 2, f'foot below ground: {sink:.2f} units'); say(both <= 1, f'longest spell with both feet off the ground: {both} frames')
say(max(l['over'] for p in P for l in p['legs'].values()) < .5, 'legs always reach their feet'); ov = [max(a['over'] for a in p['arms'].values()) for p in P]; say(max(ov) < 6, f'hands within arm reach (worst miss {max(ov):.1f} at frame {int(np.argmax(ov))})')
twist = max(abs(np.degrees(wrap(p['head_rel']))) if 'head_rel' in p else abs(np.degrees(p['yaw'] - p['body'])) for p in P); say(twist < 88, f'most the neck twists: {twist:.0f} deg')
gap = max(abs(np.degrees(p['hips'] - l['face'])) for p in P for l in p['legs'].values()); say(gap < 75, f'most a foot trails the hips: {gap:.0f} deg')
for name, get, lim in (('head', lambda p: p['head'], 9), ('left hand', lambda p: p['arms']['L']['wr'], 14), ('right hand', lambda p: p['arms']['R']['wr'], 14), ('left elbow', lambda p: p['arms']['L']['el'], 14), ('right elbow', lambda p: p['arms']['R']['el'], 14), ('left knee', lambda p: p['legs']['L']['knee'], 16), ('right knee', lambda p: p['legs']['R']['knee'], 16), ('hip', lambda p: p['hip'], 6), ('scarf tip', lambda p: p['scarf'][-1], 14)):
    X = np.array([np.append(get(p), 0)[:3] + V3(0, 0, p['rz'] * (len(get(p)) > 2)) for p in P]); a = np.sqrt((np.diff(X, 2, axis=0) ** 2).sum(1)); i = int(a.argmax()); say(a[i] < lim, f'{name}: sharpest velocity change {a[i]:.1f} at frame {i + 1} (limit {lim})')
for n in ('yaw', 'body'): d = np.abs(np.diff([p[n] for p in P])); say(d.max() < .24, f"fastest {'head' if n == 'yaw' else 'body'} turn {np.degrees(d.max()):.1f} deg/frame at {int(d.argmax())}")
m = np.array([np.r_[p['head'], p['arms']['R']['wr'], p['hair']] for p in P]); run = best = 0
for x in np.abs(np.diff(m, axis=0)).sum(1): run = run + 1 if x < .02 else 0; best = max(best, run)
say(best < 12, f'longest frozen stretch: {best} frames'); print('issues:', bad)
