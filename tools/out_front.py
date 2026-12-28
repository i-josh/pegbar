"""Writes shots/out_front.json: people walking and running straight at us and straight away, from the front, from behind and on the slant."""
import json
D, K = [], []
def d(f, **k): D.append({'f': f, **k})
def k(f, **q): K.append({'f': f, **q})
# he strolls out of the garage at us; she comes tearing out past him
d(0, to={'lid': .3, 'browN.y': -2, 'browF.y': -2}, over=1); d(4, walk={'to': [-3.4, 13], 'steps': 12, 'style': 'strut'}); d(40, blink=1)
k(0, to={'lid': .1}, over=1); k(38, walk={'to': [4.2, 25], 'steps': 14, 'style': 'run'}); k(70, blink=1)
d(84, to={'gx': .9, 'lid': 0, 'browN.y': -8, 'browF.y': -8}, over=4)
# from inside the garage: he goes after her, down to the street
d(150, to={'x': -2.6, 'gx': 0}, over=1); d(156, walk={'to': [1.4, 27], 'steps': 11, 'style': 'run'})
k(168, walk={'to': [-3, 31.4], 'steps': 5, 'style': 'walk'})
# and back up the drive together, on the slant and tired
d(240, to={'x': 1.2, 'lid': .45, 'browN.y': 0, 'browF.y': 0}, over=1); k(240, to={'x': 5, 'lid': .42}, over=1)
d(246, walk={'to': [-3, 3], 'steps': 8, 'style': 'trudge', 'step': 13}); k(250, walk={'to': [2, 4], 'steps': 10, 'style': 'walk', 'step': 11})
shot = {'title': 'Out Front', 'kind': 'drawn', 'set': 'art/garage.set', 'mood': 'day', 'near': 34, 'fps': 24, 'frames': 372, 'size': [1920, 1080], 'fade': [6, 14], 'seed': 6, 'props': {},
        'actors': {'dad': {'art': 'art/roadie.draw', 'x': -3.4, 'z': -14, 'k': .0145, 'facing': 'front', 'cuts': [150, 240], 'beats': D},
                   'kid': {'art': 'art/daughter.draw', 'x': 3.0, 'z': -9.4, 'k': .0148, 'facing': 'front', 'cuts': [240], 'beats': K}},
        'cuts': [{'from': 0, 'view': [[0, .4, 5.6, 40, .2, 4.9, 4, 21], [150, .4, 5.4, 38, .2, 4.7, 6, 21]]},
                 {'from': 150, 'view': [[150, -1.5, 6.4, -14, 0, 4.4, 20, 26], [240, -1.2, 6.2, -12, 0, 4.4, 20, 26]]},
                 {'from': 240, 'view': [[240, -10, 6.4, 34, 3, 4.6, 8, 24], [372, -9.4, 6.2, 32, 2.4, 4.6, 7, 23]]}]}
json.dump(shot, open('shots/out_front.json', 'w'), indent=1)
