"""Writes shots/on_the_move.json: every way of getting about, in one little story. Strut, run past, chase, skid, trudge, sneak, boo, leap, sprint."""
import json
D, K = [], []
def d(f, **k): D.append({'f': f, **k})
def k(f, **q): K.append({'f': f, **q})
# he struts along the house; she runs past him
d(0, pose='strut', over=1); d(0, to={'lid': .4, 'gx': .3, 'browN.y': -2}, over=1); d(0, walk={'to': -19, 'steps': 7, 'style': 'strut'}); d(40, blink=1)
k(0, pose='carry', over=1); k(0, to={'lid': .12, 'gx': -.5, 'gy': .1}, over=1); k(20, walk={'to': 9, 'steps': 17, 'style': 'run'})
d(80, to={'lid': 0, 'gx': .9, 'browN.y': -7}, over=3); d(82, swap={'mouth': 'oh'}); d(94, blink=1)
d(100, to={'browN.y': 3, 'lid': .12}, over=4); d(101, swap={'mouth': 'grin'}); d(104, walk={'to': 2.6, 'steps': 7, 'style': 'run'})
# he gets there, and has to breathe
d(150, swap={'mouth': 'oh'}); d(158, to={'spine': 27, 'head': -9, 'armN': -32, 'foreN': -26, 'armF': -36, 'foreF': -24, 'drop': 17, 'lid': .45, 'browN.y': -4}, over=8)
for i, f in enumerate((168, 180, 192)): d(f, to={'spine': 20, 'spine.sx': 1.035, 'head': -13, 'drop': 11}, over=5); d(f + 6, to={'spine': 28, 'spine.sx': .98, 'head': -6, 'drop': 18}, over=6)
k(144, to={'lid': .42, 'gx': -.5, 'gy': .6}, over=6); k(166, turn='left', view='side'); k(176, to={'gx': -.9, 'gy': -.1, 'lid': .35}, over=4); k(196, blink=1)
d(204, to={'spine': 4, 'head': 2, 'spine.sx': 1, 'armN': 4, 'foreN': -14, 'armF': 0, 'foreF': -14, 'drop': 0}, over=8); d(208, swap={'mouth': 'smirk'}); d(212, turn='left', view='side'); d(222, to={'lid': .5, 'gx': .2, 'browN.y': -2}, over=5)
# home, slowly. She has an idea
d(228, walk={'to': -7.6, 'steps': 8, 'style': 'trudge', 'step': 14})
k(230, to={'lid': .2, 'browN.y': -4}, over=4); k(234, swap={'mouth': 'smile'}); k(240, walk={'to': -2.7, 'steps': 7, 'style': 'sneak', 'step': 14, 'swing': 0})
k(346, to={'lid': .05, 'browN.y': -5}, over=3); k(350, jump={'to': -3.6, 'high': 1.5, 'wind': 7, 'air': 11, 'land': 10})
d(362, to={'lid': 0, 'browN.y': -9, 'gx': -.6}, over=2); d(362, swap={'mouth': 'oh'}); d(363, jump={'to': -10, 'high': 2.1, 'wind': 4, 'air': 14, 'land': 9})
d(394, walk={'to': -46, 'steps': 13, 'style': 'sprint'}); k(392, to={'lid': .4, 'gx': -.7}, over=5); k(410, blink=1); k(424, to={'gx': -.4, 'gy': .7, 'lid': .5, 'browN.y': 0}, over=5)
shot = {'title': 'On the Move', 'kind': 'drawn', 'set': 'art/garage.set', 'mood': 'day', 'near': 34, 'fps': 24, 'frames': 456, 'size': [1920, 1080], 'fade': [6, 16], 'seed': 4, 'props': {},
        'actors': {'dad': {'art': 'art/roadie.draw', 'x': -34, 'z': 0, 'k': .0145, 'facing': 'side right', 'quick': [[104, 156], [362, 456]], 'beats': D},
                   'kid': {'art': 'art/daughter.draw', 'x': -46, 'z': 2.2, 'k': .0148, 'facing': 'side right', 'quick': [[20, 144], [350, 380]], 'beats': K}},
        'cuts': [{'from': 0, 'follow': 'dad', 'cam': [[0, 2.5, -4.4, 20], [100, 2, -4.4, 20]]},
                 {'from': 130, 'cam': [[130, 2.2, -4.9, 25], [214, 2.4, -4.9, 23.5], [300, -2.6, -4.7, 23]]},
                 {'from': 318, 'cam': [[318, -6.4, -5.0, 20], [362, -6.6, -5.1, 19], [384, -9, -5.0, 21], [456, -9.4, -5.0, 21]]}]}
json.dump(shot, open('shots/on_the_move.json', 'w'), indent=1)
