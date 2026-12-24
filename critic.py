"""Measures what an animator would catch on playback: sliding feet, popping joints, broken reach, dead holds."""
import sys, json, numpy as np
from engine.performance import solve
shot = json.load(open(sys.argv[1])); P = solve(shot); N = len(P); bad = 0
def say(ok, m):
    global bad; bad += not ok; print(('PASS ' if ok else 'FAIL ') + m)
slip = 0; sink = 0
from engine.performance import TOE, HEEL
from engine.geom import rot
for k in ('near', 'far'):
    for a, b in zip(P, P[1:]):
        A, B = a['legs'][k], b['legs'][k]
        if A['planted'] and B['planted']:
            piv = TOE if B['ang'] > 0 or A['ang'] > 0 else HEEL
            slip = max(slip, abs((A['ankle'] + rot(piv, A['ang']))[0] - (B['ankle'] + rot(piv, B['ang']))[0]))
    sink = max(sink, max(max((p['legs'][k]['ankle'] + rot(q, p['legs'][k]['ang']))[1] for q in (TOE, HEEL)) for p in P))
say(slip < .8, f'foot slide while planted: {slip:.2f} units'); say(sink < 2.0, f'foot below ground: {sink:.2f} units')
say(max(max(l['over'] for l in p['legs'].values()) for p in P) < .5, 'legs always reach their feet')
for name, get, lim in (('head', lambda p: p['head'], 9), ('near hand', lambda p: p['arms']['near']['hand'], 16), ('far hand', lambda p: p['arms']['far']['hand'], 16), ('hip', lambda p: p['hip'], 6), ('scarf tip', lambda p: p['scarf'][-1], 14)):
    X = np.array([get(p) for p in P]); a = np.hypot(*np.diff(X, 2, axis=0).T); i = int(a.argmax()); say(a[i] < lim, f'{name}: sharpest velocity change {a[i]:.1f} at frame {i + 1} (limit {lim})')
yaw = np.array([p['yaw'] for p in P]); d = np.abs(np.diff(yaw)); say(d.max() < .2, f'fastest head turn {np.degrees(d.max()):.1f} deg/frame at {int(d.argmax())}')
m = np.array([np.r_[p['head'], p['arms']['near']['hand'], p['hair']] for p in P]); v = np.abs(np.diff(m, axis=0)).sum(1); run = best = 0
for x in v: run = run + 1 if x < .02 else 0; best = max(best, run)
say(best < 12, f'longest frozen stretch: {best} frames'); print('issues:', bad)
