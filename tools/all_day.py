# writes shots/all_day.json: one garage from morning to midnight.   python tools/all_day.py   (run from the project folder)
import json
A, B, C, D, E, F, N = 0, 104, 188, 284, 392, 476, 580
dad, kid = [], []
def d(f, **k): dad.append(dict(f=f, **k))
def g(f, **k): kid.append(dict(f=f, **k))
def shoot(f, arm): d(f, pose='recoil' + arm, over=2, ease='out'); d(f + 3, pose='settle' + arm, over=6); d(f, to={'head': -2.5, 'drop': 2}, over=2, ease='out'); d(f + 3, to={'head': 0, 'drop': 0}, over=6)
lean = {'pose': 'cool', 'over': 1}
# day: he rolls up behind the amp; she has seen it before
d(0, pose='stroll', over=1); d(0, walk={'to': -2.45, 'steps': 4, 'step': 11, 'style': 'strut'}); d(0, to={'gx': .7, 'browN.y': -1}, over=1)
d(50, pose='guns', over=8, ease='snap'); d(50, to={'lid': -.3, 'browN.y': -4, 'browF.y': -4, 'gx': .7}, over=6); shoot(70, 'N'); shoot(82, 'F')
g(0, pose='text', over=1); g(26, blink=1); g(60, pose='lookup', over=8); g(92, blink=1, slow=1)
# from the back of the garage
d(B, to={'lid': 0, 'browN.y': -1, 'browF.y': -1}, over=1); d(B, pose='cool', over=1); d(B + 34, blink=1); d(B + 44, to={'head': 5}, over=6); d(B + 62, to={'head': 0}, over=8)
g(B, pose='lookup', over=1); g(B + 28, to={'head': 9}, over=8); g(B + 54, to={'head': 0}, over=9)
# dusk, still going
d(C, pose='cool', over=1); d(C, pin='armN', prop='amp', at=[-1.5, -4.22], angle=12, over=1, until=D - 1); d(C, to={'sway': 9, 'lid': .35, 'browN.y': -3, 'gx': .7}, over=1); d(C + 24, to={'browN.y': -7, 'browF.y': -6}, over=3); d(C + 30, to={'browN.y': -3, 'browF.y': -2}, over=4); d(C + 36, to={'browN.y': -7, 'browF.y': -6}, over=3); d(C + 42, to={'browN.y': -3, 'browF.y': -2}, over=4); d(C + 60, blink=1)
g(C, pose='text', over=1); g(C + 48, to={'gx': -.9, 'gy': .1, 'lid': .3}, over=6); g(C + 70, blink=1, slow=1); g(C + 78, to={'gx': -.2, 'gy': .9}, over=6)
# night: she fires back
d(D, to={'sway': 0, 'lid': 0, 'browN.y': -2, 'browF.y': -2}, over=1); d(D, pose='guns', over=1); shoot(D + 14, 'N'); shoot(D + 26, 'F'); d(D + 66, to={'lid': -.45, 'browN.y': -8, 'browF.y': -8}, over=3); d(D + 66, to={'head': -5, 'drop': 3}, over=3, ease='out'); d(D + 72, to={'head': 0, 'drop': 0}, over=8); d(D + 94, blink=1)
g(D, pose='lookup', over=1); g(D + 20, blink=1); g(D + 44, swap={'mouth': 'smile'}); g(D + 46, to={'lid': .3, 'browN.y': -3}, over=6); g(D + 58, pose='gunback', over=8, ease='snap'); g(D + 66, to={'foreF': 14, 'handF': 10}, over=2, ease='out'); g(D + 69, to={'foreF': 0, 'handF': 0}, over=7); g(D + 78, swap={'mouth': 'grin'})
# rain, and nobody is going home
d(E, to={'lid': .2, 'browN.y': 0, 'browF.y': 0, 'gy': 0}, over=1); d(E, pose='cool', over=1); d(E + 40, to={'head': -6}, over=10); d(E + 60, blink=1, slow=1)
g(E, pose='text', over=1); g(E, swap={'armF': 'pocket'}); g(E, swap={'mouth': 'smile'}); g(E + 24, to={'head': -5}, over=8); g(E + 52, blink=1)
d(F, to={'head': 0, 'lid': .35, 'gx': .7}, over=1); d(F, pin='armN', prop='amp', at=[-1.5, -4.22], angle=12, over=1, until=N); d(F, to={'sway': 9}, over=1); d(F + 34, blink=1); d(F + 56, to={'head': 5}, over=8)
g(F, pose='text', over=1); g(F, to={'armF': 0, 'foreF': 0, 'handF': 0}, over=1); g(F, to={'head': 0}, over=1); g(F + 26, to={'gx': -.9, 'gy': .1, 'lid': .3}, over=6); g(F + 48, blink=1); g(F + 58, to={'gx': -.2, 'gy': .9}, over=6)
cuts = [A, B, C, D, E, F]
shot = dict(title='All Day', kind='drawn', set='art/garage.set', mood='day', fps=24, frames=N, size=[1920, 1080], fade=[10, 26], seed=4, near=32,
    props={'amp': dict(x=-1.35, z=.7)}, moves={'shop': [dict(f=D - 14, amp=9, speed=.17, damp=.022)], 'crash': [dict(f=D + 14, amp=5, speed=.8, damp=.05), dict(f=D + 26, amp=5, speed=.8, damp=.05)]},
    cuts=[{'from': A, 'view': [[A, 11, 8.2, 27, 0, 5.4, -4, 24], [B, 4, 6.0, 24, .8, 5.0, -3, 18.5]]},
          {'from': B, 'view': [[B, -.2, 8.3, -25.8, 1.2, 4.3, 0, 20], [C, 1.2, 8.3, -25.8, 1.3, 4.3, 0, 19]]},
          {'from': C, 'mood': 'dusk', 'tilt': 1, 'view': [[C, -6.5, 1.5, 15, 1.2, 5.0, -1, 17], [D, -5.4, 1.5, 14, 1.2, 5.0, -1, 16]]},
          {'from': D, 'mood': 'night', 'view': [[D, 9, 6.8, 23, .8, 4.8, -2, 18.5], [E, 6, 6.2, 22, 1.2, 4.9, -2, 17]]},
          {'from': E, 'mood': 'rain', 'view': [[E, -3.5, 5.4, -14, 2.0, 4.8, 0, 15.5], [F, -2.7, 5.4, -14, 2.0, 4.8, 0, 15]]},
          {'from': F, 'mood': 'rain', 'view': [[F, .5, 6, 27, 1, 5.2, -3, 19], [N, .8, 6.6, 33, 1, 5.9, -3, 24]]}],
    actors={'dad': dict(art='art/roadie.draw', x=-7.6, z=0, k=.0145, quick=[[50, 104], [D, D + 80]], cuts=cuts[1:], over={'amp': {'when': [[C, D], [F, N]], 'parts': ['cuffN', 'handarmN', 'hairsN']}}, beats=sorted(dad, key=lambda b: b['f'])),
            'kid': dict(art='art/daughter.draw', x=5.0, z=-1.0, k=.0148, quick=[[D + 50, D + 80]], cuts=cuts[1:], beats=sorted(kid, key=lambda b: b['f']))})
json.dump(shot, open('shots/all_day.json', 'w'), indent=1)
