"""Poses the running man and writes art/run.keys. Every pose is joints round the hips at 0,0; x is the way he runs, y is down.
A study of one shot from a clip by @PIMATHGOAT: the design, the staging and the timing are theirs."""
import json, math
import numpy as np
#        shoulder   head       near arm: elbow, wrist    far arm              leg one: knee, ankle, foot turn   leg two
POSES = dict(
 contact=((67,-65), (101,-90,4),   ((16,-80),(-25,-68)),  ((104,-24),(128,-46)),  ((50,47),(87,96),-22),    ((-55,37),(-84,-6),28)),
 down   =((66,-58), (99,-80,8),    ((18,-70),(-14,-44)),  ((88,-14),(121,-22)),   ((44,48),(30,101),0),     ((-26,58),(-74,34),40)),
 passing=((64,-60), (97,-83,8),    ((22,-62),(2,-24)),    ((66,-8),(100,-6)),     ((22,56),(-10,103),14),   ((38,54),(-10,42),42)),
 push   =((72,-58), (106,-78,4),   ((54,-12),(88,-8)),    ((32,-74),(-12,-54)),   ((-30,58),(-78,104),44),  ((64,46),(22,80),30)),
 crouch =((66,-34), (98,-50,14),   ((18,-54),(-20,-46)),  ((40,-4),(66,18)),      ((54,42),(18,92),20),     ((38,52),(-22,72),50)),
 deep   =((64,-26), (97,-38,18),   ((12,-52),(-32,-58)),  ((44,2),(78,10)),       ((58,34),(10,74),24),     ((44,46),(-20,62),50)),
 spring =((76,-62), (112,-82,-2),  ((30,-82),(-14,-70)),  ((98,-18),(122,-42)),   ((-66,38),(-128,76),52),  ((66,34),(2,56),34)),
 fly    =((74,-64), (109,-86,0),   ((26,-84),(-18,-74)),  ((100,-22),(130,-40)),  ((-58,44),(-118,44),46),  ((70,42),(14,66),30)),
 reach  =((52,-76), (82,-103,2),   ((4,-84),(-38,-100)),  ((86,-38),(122,-50)),   ((-8,64),(-66,56),40),    ((46,50),(70,108),-16)),
 land   =((46,-74), (77,-98,8),    ((0,-80),(-36,-100)),  ((74,-30),(108,-34)),   ((0,64),(4,120),6),       ((24,58),(54,114),-14)))
HAIR = '190,-46! 196,-92 178,-132 196,-176! 160,-164 142,-172! 146,-214 178,-250! 118,-232 84,-206! 72,-246 86,-292! 34,-262 6,-226! -30,-262 -84,-270! -76,-238 -94,-206! -150,-232 -206,-216! -176,-196 -172,-166! -226,-170 -268,-132! -222,-126 -204,-98! -248,-78 -272,-30! -226,-46 -204,-30! -236,10 -232,52! -200,20 -178,26! -196,74 -178,112! -156,70 -134,70! -138,112 -112,142! -100,98 -78,86! -58,112 -36,100! -38,60 -30,24! -8,0 14,14! 24,-10 18,-46! 52,-28 78,8! 86,-32 76,-70! 108,-44 128,-6! 134,-44 128,-76! 150,-52 160,-18! 172,-38 170,-70!'
FACE = '-60,-70! 20,-130 130,-120! 156,-70 164,-34 158,-12! 176,14 200,42 198,56! 180,64 176,70! 188,82 186,92! 178,98 186,108! 180,122 172,126! 176,144 162,160! 128,164 92,150 44,128! 16,150 -10,200! -90,170! -100,60'
def torso(S, flap):
    L = math.hypot(*S); u = np.array(S) / L; n = np.array([u[1], -u[0]])                     # n points to his back
    pts = [(-.17, -21, 1), (.05, -25, 0), (.4, -26, 0), (.78, -25, 0), (1.04, -16, 0), (1.2, -5, 1), (1.24, 10, 1), (1.02, 26, 0), (.72, 31, 0), (.38, 28, 0), (.14, 29, 0), (-.04, 32 + flap * .35, 0), (-.17, 29 + flap * .5, 1), (-.21, 8, 0)]
    return ' '.join('%.1f,%.1f%s' % (*(u * a * L + n * b), '!' * c) for a, b, c in pts), u, n, L
def key(name, S, head, near, far, one, two, swap=False, flap=0):
    """leg one is the near leg unless swapped; the arms swap with the legs."""
    if swap: one, two, near, far = two, one, far, near
    T, u, n, L = torso(S, flap); s = np.array(S); p = lambda q: '%.1f,%.1f' % tuple(q); out = [f'    key {name}']; N = s * .93 + n * 3; F = s * .95 - n * 8
    leg = lambda k, g, c, sh, hip: [f'      limb {k}leg {c} {p(hip)} {p(g[0])} {p(g[1])} 43,34,25 bend=.36 w=1.1 shade={sh} folds={sh.split(",")[0]},6', f'      fill {k}foot {"skin" if k == "n" else "skinf"} at={k}leg turn={g[2]} w=.9 shade={"skins" if k == "n" else "skinfs"},4,0 : -8,-7! 4,-9 12,-20 17,-31! 22,-31 24,-26 22,-10 20,4 16,10! 6,8 -8,7!']
    arm = lambda k, a, c, sh, at, on: [f'      limb {k}arm {c} {p(at)} {p(a[0])} {p(a[1])} 31,26,19 bend=.34 w=1.1 shade={sh} folds={sh.split(",")[0]},5{on}', f'      fill {k}hand {"skin" if k == "n" else "skinf"} at={k}arm w=.9 shade={"skins" if k == "n" else "skinfs"},0,-4 : -6,-6! 3,-7 10,-9 17,-8! 21,-4 21,2! 19,7 13,10! 7,9 4,7 -6,6!', f'      line {k}fing .7 at={k}arm c=inkb t=.2,.5 : 9,2 14,1 20,2']
    out += arm('f', far, 'clothf', 'clothfs,0,-7', F, '') + leg('f', two, 'clothf', 'clothfs,0,-8', (7, 3)) + leg('n', one, 'cloth', 'cloths,0,-9', (-2, 2))
    fold = lambda k, a, b, c, w=.9: f'      line {k} {w} c=inkt g=torso in=torso t=.2,.7 : ' + ' '.join(p(u * x * L + n * y) for x, y in (a, b, c))
    out += [f'      fill neck skin g=torso w=.9 shade=skins,3,-3 : {p(s * 1.02 + n * 14)}! {p(s * 1.32 + n * 12)}! {p(s * 1.32 - n * 8)}! {p(s * 1.04 - n * 10)}!', f'      fill torso cloth g=torso w=1.1 shade=cloths,-3,-13 : {T}',
            fold('fo1', (.1, 20), (.3, 10), (.42, -6)), fold('fo2', (-.05, 12), (.12, 0), (.2, -16)), fold('fo3', (.86, -18), (.7, -10), (.62, 2)), *[f'      fill w{j} cloths g=torso in=torso : ' + ' '.join(p(u * x * L + n * y) + '!' * (m != 1) for m, (x, y) in enumerate(w)) for j, w in enumerate((((.02, 31), (.2, 17), (.46, 9), (.24, 13)), ((.3, 30), (.42, 14), (.64, 4), (.46, 11)), ((.0, 12), (.18, -2), (.34, -20), (.12, -8)), ((.9, 20), (.76, 8), (.6, 0), (.8, 4)), ((-.12, 14), (.02, 4), (.1, -12), (-.04, 0))))], fold('hem', (-.1, 28), (-.13, 8), (-.09, -18), .7),
            f'      fill coll clothl g=torso w=.9 : {p(u * L * 1.02 + n * 19)}! {p(u * L * 1.24 + n * 13)}! {p(u * L * 1.22 - n * 9)}! {p(u * L * 1.02 - n * 16)}! {p(u * L * 1.1 + n * 2)}', f'      stamp head {head[0]},{head[1]} {head[2]} .114 as=h']
    return out + arm('n', near, 'cloth', 'cloths,0,-7', N, ' on=torso root=.9')
SHEET = [(0, 'contactA'), (2, 'downA'), (3, 'passingA'), (4, 'pushA'), (6, 'contactB'), (8, 'downB'), (9, 'passingB'), (10, 'pushB'), (12, 'contactA'), (14, 'downA'), (15, 'passingA'), (16, 'pushA'), (18, 'contactB'), (21, 'downB'), (24, 'crouch'), (27, 'deep'),
         (30, 'spring'), (37, 'fly'), (44, 'reach'), (48, 'land'), (51, 'crouch'), (55, 'deep'), (58, 'spring'), (66, 'fly2'), (74, 'reach'), (78, 'land'), (80, 'crouch'), (82, 'deep'), (84, 'spring'), (92, 'fly'), (98, 'reach'), (100, 'land'), (102, 'crouch'), (106, 'deep'), (108, 'spring'), (114, 'fly2'), (119, 'fly')]
PATH0 = '0:496,391 2:488,393 3:484,389 5:505,393 6:520,391 8:516,394 9:518,389 11:535,393 12:548,393 14:548,396 15:552,391 17:575,394 18:592,392 21:600,405 24:575,414 26:520,424 28:470,418 30:575,318 33:650,265 38:712,250 42:772,262 45:830,290 48:882,374 51:850,402 54:640,416 56:560,412 58:600,308 60:690,252 66:757,222 72:880,238 75:935,262 78:950,358 80:873,398 82:675,412 84:705,300 88:796,246 94:864,236 98:920,280 100:925,368 102:858,402 105:680,412 106:668,408 108:612,312 110:760,254 112:868,240 114:950,230 119:1090,212'
PATH = ' '.join('%s:%s,%s' % (a, x, float(y) + (17 if int(a) < 22 else 0)) for q in PATH0.split() for a, z in [q.split(':')] for x, y in [z.split(',')])
def main():
    o = ['# Written by tools/run.py. A study of one shot from a clip by @PIMATHGOAT.', 'size 1280 720', 'look anime']
    for k, v in dict(ink='0b1a26', inkb='5a2a34', inkt='0f3f50', cloth='2f8796', cloths='1d5f74', clothl='44a0aa', clothf='22697c', clothfs='17495f', skin='eebcae', skins='b27a80', skinf='bd8c8e', skinfs='86606f', hair='2a1118').items(): o.append(f'color {k} {v}')
    o += ['prop head', f'  fill face skin w=1 shade=skins,14,-14 : {FACE}', '  fill eye f6eef0 in=face : 112,-6! 140,-12 156,-4! 150,12 126,14', '  fill iris 140a10 in=face : 138,-10 148,-8 150,6 142,10 136,2', '  line lid 1.3 t=.2,.3 : 106,-6 134,-14 158,-6', '  line brow 2 c=hair t=.2,.5 : 100,-22 130,-30 160,-18', '  line mouth 1 t=.2,.5 : 186,94 164,100 146,112', '  line jaw .9 c=inkb t=.4,.4 : 44,128 14,96 0,60', '  fill ear skins w=.8 c=inkb : -26,14 -4,-6 14,10 12,44 -6,62 -22,46', f'  fill hair hair w=1 : {HAIR}', '  fill hairl 6a2028 in=hair : 100,-300! -90,-300! -290,-220! -290,-120! -215,-116 -190,-130! -196,-150 -160,-176! -130,-170 -110,-150! -112,-180 -84,-200! -50,-186 -30,-160! -20,-200 10,-214! 40,-190 52,-170! 60,-200 88,-214! 110,-200 118,-186! 130,-214 178,-250!']
    o += ['shot nerve', '  cam 0 640,360 1  29 640,360 1  30 640,356 1.015  33 640,360 1  57 640,360 1  58 640,355 1.018  61 640,360 1  83 640,360 1  84 640,355 1.02  87 640,360 1  107 640,360 1  108 640,354 1.022  111 640,360 1  119 640,360 1',
          '  fx nerve v=100 ground=0:519,18:514,24:498,30:512,37:528,44:512,50:492,58:470,66:478,78:488,90:500,100:488,108:478,119:474 tilt=0:-7,18:-5,28:-12,40:-3,54:-14,64:8,90:2,106:-5,119:2',
          '  fx beam head=0:1090,119:783 y=0:283,60:286,119:284 w=19']
    SP = [(24, 575, 520, .72), (51, 850, 508, 1.0), (80, 873, 500, .95), (102, 858, 500, 1.0)]
    o += ['  layer shadow', '    path ' + PATH_SH, '    key A', '      fill s 052a70 a=.6 soft=5 : -70,0 -40,-4 20,-5 70,-3 86,1 50,5 -10,6 -60,4', '    key none', '      fill s 052a70 a=0 : -70,0 -40,-4 20,-5 70,-3 86,1 50,5 -10,6 -60,4', '    sheet 0 A 24 none on=1']
    o += ['  layer man', '    edge ffd8dc 2 -.6,-.8', '    path ' + PATH]; P = POSES
    for n in ('contact', 'down', 'passing', 'push'): o += key(n + 'A', *P[n], flap=5) + key(n + 'B', *P[n], swap=True, flap=9)
    for n, fl in (('crouch', 2), ('deep', 0), ('spring', 7), ('fly', 13), ('reach', 16), ('land', 18)): o += key(n, *P[n], flap=fl)
    q = P['fly']; o += key('fly2', q[0], q[1], ((30, -78), (-10, -58)), ((106, -30), (138, -54)), ((-62, 38), (-124, 30), 50), ((74, 32), (30, 72), 24), flap=8)
    s = '    sheet on=1 0 contactA'
    for (a, _), (b, k) in zip(SHEET, SHEET[1:]): n = b - a - 1; s += f' {b} {k}' + (f'/{n}{"out" if k in ("fly", "fly2", "deep") else "lin"}' if n else '')
    o += [s] + [f'  fx splash at={a} p={x},{y} s={z} v=100 hold=1' for a, x, y, z in SP]
    open('art/run.keys', 'w').write('\n'.join(o) + '\n')
    json.dump({'title': 'Run', 'kind': 'keys', 'art': 'art/run.keys', 'fps': 30, 'frames': 120, 'size': [1920, 1080], 'cuts': [{'shot': 'nerve', 'from': 0}]}, open('shots/run.json', 'w'), indent=1)
PATH_SH = ' '.join('%s:%s,%d' % (q.split(':')[0], q.split(':')[1].split(',')[0], 531) for q in PATH.split())
if __name__ == '__main__': main()
