"""Stages "Thermostat": reads the cast (art/thermostat.cast), poses it, writes art/thermostat.keys and shots/thermostat.json.

Hands and feet are given as places to be; elbows and knees follow. So a planted foot stays planted and a finger lands on its button.
"""
import json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
o = [(ROOT / 'art/thermostat.cast').read_text()]
w = lambda s: o.append(s.strip('\n'))
pt = lambda *v: ' '.join(f'{x:.1f},{y:.1f}' for x, y in v)
def ik(a, h, l1, l2, side):
    """Elbow or knee for a limb from a to h. side 1: behind and below; -1: in front. Returns the joint and where the end can really get to."""
    d = math.hypot(h[0] - a[0], h[1] - a[1]); t = math.atan2(h[1] - a[1], h[0] - a[0]); d = max(abs(l1 - l2) + 4, min(d, l1 + l2 - .6)); g = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))) * side
    return (a[0] + l1 * math.cos(t + g), a[1] + l1 * math.sin(t + g)), (a[0] + d * math.cos(t), a[1] + d * math.sin(t))
class Body:
    """Local drawing space (facing right, neck at 0,0, leaning about the hips) to the paper."""
    def __init__(s, x, y, k, left, lean=0, hip=130): s.x, s.y, s.k, s.m, s.a, s.hip = x, y, k, -1 if left else 1, math.radians(lean), hip
    def up(s, p): c, n = math.cos(s.a), math.sin(s.a); u, v = p[0], p[1] - s.hip; return (u * c - v * n, u * n + v * c + s.hip)
    def out(s, p): return (s.x + s.m * p[0] * s.k, s.y + p[1] * s.k)
    def stamp(s, name, p=(0, 0), turn=0, lean=True): X = s.out(s.up(p) if lean else p); return f"      stamp {name} {X[0]:.1f},{X[1]:.1f} {s.m * (math.degrees(s.a) * lean + turn):.2f} {s.k:.3f}{' flip' if s.m < 0 else ''}"
    def limb(s, n, col, q, W, extra=''): return f"      limb {n} {col} {pt(*map(s.out, q))} {','.join(f'{v * s.k:.1f}' for v in W)} {extra}"
    def hand(s, name, z, turn=0): return f"      stamp {name} 0,0 0 {z * s.k:.3f} turn={turn:.1f}{' flip' if s.m < 0 else ''}"

def june(x, y, k=.86, left=True, head='teenhead', legs=((-20, 236), (14, 236)), toes=(0, 0), near=((-26, 118), 'relaxed', 0), far=None, lean=0, tilt=0, nod=(0, 0), face=None, body=True, shadow=True):
    b = Body(x, y, k, left, lean); L = []
    if body:
        if shadow: c = b.out(((legs[0][0] + legs[1][0]) / 2 + 8, 252)); L.append(f'      fill shj shade a=.24 soft=4 : {pt((c[0] - 50, c[1]), (c[0], c[1] - 7), (c[0] + 50, c[1]), (c[0], c[1] + 7))}')
        for n, col, foot, hip, a, t in (('legB', 'pjS', 'feet', (-22, 128), legs[0], toes[0]), ('leg', 'pj', 'feetA', (11, 128), legs[1], toes[1])):
            kn, a = ik(hip, a, 57, 56, -1); th = math.degrees(math.atan2(a[1] - kn[1], a[0] - kn[0])); L += [b.limb(n, col, (hip, kn, a), (41, 34, 30)), b.hand(foot, 1, 90 - th + t)]
        if far: S = b.up((20, 36)); e, h = ik(S, far[0], 50, 48, 1); L += [b.limb('armB', 'hoodS', (S, e, h), (32, 28, 24)), b.hand(far[1] + 'B', .68, far[2])]
        L.append(b.stamp('teentorso')); S = b.up((-31, 36)); e, h = ik(S, near[0], 50, 48, near[3] if len(near) > 3 else 1)
        A = [b.limb('arm', 'hood', (S, e, h), (35, 30, 25), 'on=torso'), b.hand(near[1], .68, near[2])]; over = len(near) > 4; L += [b.stamp('teenhood')] if over else [A[0], b.stamp('teenhood'), A[1]]
    if face is None or face == left: L.append(b.stamp(head, nod, tilt))
    else: b2 = Body(x, y, k, face); c = b.up(nod); b2.a = 0; L.append(b2.stamp(head, (c[0] * b.m * b2.m, c[1]), tilt, False))
    if body and over: L += A
    return '\n'.join(L)
def dad(x, y, k=.95, left=True, head='dadglare', near=((-74, 230), 'relaxed', 0), far=((92, 206), 'relaxed', 0), lean=0, tilt=0, nod=(0, 0), prop='', palm=False):
    b = Body(x, y, k, left, lean, 260); S = b.up((74, 54)); e, h = ik(S, far[0], 94, 88, -1); L = [b.limb('armB', 'cardi' if palm else 'cardiS', (S, e, h), (58, 50, 38), 'on=torso' if palm else ''), b.hand(far[1] + 'B', 1.2, far[2]), '']
    A, L = L, []; L += [b.stamp('dadtorso'), b.stamp(head, nod, tilt), b.stamp('dadcollar')]; S = b.up((-74, 54)); e, h = ik(S, near[0], 94, 90, 1); L.append(b.limb('arm', 'cardi', (S, e, h), (66, 54, 40), 'on=torso'))
    if prop: L.append(b.hand(prop, 1, near[2]))
    c = [(u * k, v * k) for u, v in ((-16, -21), (3, -21), (3, 21), (-16, 21))]; L += [f"      fill rib cardiS at=arm over=1 g=arm : {' '.join(f'{u:.1f},{v:.1f}!' for u, v in c)}", b.hand(near[1], 1.2, near[2])]
    A[2] = f"      fill ribB cardiS at=armB over=1 g=armB : {' '.join(f'{u:.1f},{v:.1f}!' for u, v in c)}"; return '\n'.join(L[:3] + A + L[3:] if palm else A + L)
def key(name, body): w(f'    key {name}\n{body}')

# ---------------------------------------------------------------- the living room, evening, too cold
w('''
color wall c6d3b2
color wallL a9b896
color wallR b4c29f
color stripe bfcdaa
color ceil efeee4
color trim f5f0e2
color trimS d8d0bb
color carpet d2b491
color carpetS b99a77
color rugA 9c4540
color rugB e3cb9b
color rugC 7f3533
color chair 6d8a57
color chairS 56703f
color chairL 7d9a66
color wood 91603c
color woodS 74492c
color woodL a8744b
color night 33496f
color night2 4a6490
color snow eef4fb
color snowS c4d3e8
color pine 35566a
color hall d9c08f
color hallS c0a675
color shade 2a2338
color lampC f8e3a6
color lampS e2c375
color glow fff0b8
color curt b8604e
color curtS 9c4d3e
color gold d9ad3f
color goldS b58a2a
color paperC f1eee2
color paperS dedaca
color print aeab9d
color printD 6d6a62
color lcd bcd49a
color btn e8e4d6
color plaid 4f7fae
color plaidS 3a6592
color plaidL 8db4d6
color sky a9c6dc
color grass 7d9b55
color red bb4238
color mug 5b8f9a
shot wide
  cam 0 640,360 1
  layer room
    key R
      fill ceil ceil : -40,-60! 1320,-60! 1320,-20! 1170,48! 150,48! -40,-32!
      fill left wallL : -40,-34! 150,48! 150,452! -40,588!
      fill right wallR : 1320,-22! 1170,48! 1170,452! 1320,562!
      fill back wall : 150,48! 1170,48! 1170,452! 150,452!
''')
for n, x in enumerate(range(170, 1160, 44)): w(f'      fill st{n} stripe in=back w=0 : {x},48! {x + 20},48! {x + 20},452! {x},452!')
w('''
      fill carpet carpet : 150,452! 1170,452! 1320,562! 1320,760! -40,760! -40,588!
      fill cshade carpetS w=0 soft=9 a=.55 in=carpet : 140,452! 1180,452! 1190,470! 130,472!
      fill crownL trim : -40,-34! 150,48! 150,66! -40,-10!
      fill crownR trim : 1320,-22! 1170,48! 1170,66! 1320,2!
      fill crown trim : 150,48! 1170,48! 1170,66! 150,66!
      line crl .6 c=trimS : 150,58 1170,58
      fill baseL trim : -40,556! 150,428! 150,452! -40,588!
      fill baseR trim : 1320,532! 1170,428! 1170,452! 1320,562!
      fill base trim : 150,428! 1170,428! 1170,452! 150,452!
      line bl .6 c=trimS : 150,436 1170,436
      fill lf woodS : 24,120! 104,142! 104,300! 24,312!
      fill lfm trim w=.8 : 34,138! 95,155! 95,287! 34,296!
      fill lfs sky in=lfm w=.7 : 42,152! 87,164! 87,278! 42,285!
      fill lfg grass in=lfs w=.7 : 30,240 60,222 100,232 100,300 30,300
      fill rf wood : 1206,150! 1276,122! 1276,310! 1206,300!
      fill rfm trim w=.8 : 1214,163! 1267,143! 1267,297! 1214,290!
      fill rfp mug in=rfm w=.7 : 1221,176! 1260,161! 1260,286! 1221,281!
      dot rfh skin 1240,212 9,12 in=rfp w=.7
      fill rfb red in=rfp w=.7 : 1222,300! 1224,248 1240,230 1256,246 1262,300!
      fill rfw hairD in=rfp w=.7 : 1230,212! 1230,198 1240,194 1250,200 1250,212! 1244,204!
      fill pfs shade a=.16 soft=5 : 604,122! 762,122! 762,250! 604,250!
      fill pframe wood : 596,112! 752,112! 752,240! 596,240!
      fill pin woodL w=.7 : 603,119! 745,119! 745,233! 603,233!
      fill pmat trim w=.8 : 610,126! 738,126! 738,226! 610,226!
      fill psky sky w=.8 : 620,136! 728,136! 728,216! 620,216!
      fill pcl white in=psky w=0 : 630,152 644,146 660,150 668,156 640,158
      fill pgrass grass in=psky w=.7 : 612,196! 660,188 740,184! 740,230! 612,230!
      fill pmow red in=psky w=.8 : 648,182! 684,180! 696,184 698,198! 646,200!
      fill pmo printD in=psky w=.7 : 658,174! 676,173! 677,181! 657,182!
      dot pw1 ink 655,202 6,6 in=psky
      dot pw2 ink 689,200 6,6 in=psky
      line pmh 1 in=psky : 694,182 710,152 718,154
      fill hall hall : 986,172! 1094,172! 1094,452! 986,452!
      fill hallw hallS in=hall w=.8 : 986,172! 1012,186! 1012,424! 986,452!
      fill hallf carpetS in=hall w=.8 : 986,452! 1012,424! 1100,424! 1100,452!
      fill hallb trim in=hall w=.7 : 1012,408! 1100,408! 1100,424! 1012,424!
      fill hp woodS w=.8 in=hall : 1032,228! 1074,228! 1074,282! 1032,282!
      fill hpi snowS w=.6 in=hall : 1038,234! 1068,234! 1068,276! 1038,276!
      fill doorT trim : 968,154! 1112,154! 1112,452! 1094,452! 1094,172! 986,172! 986,452! 968,452!
      line dt1 .6 c=trimS : 975,452! 975,161! 1105,161! 1105,452!
      fill plate trim w=.8 : 900,300! 917,300! 917,328! 900,328!
      line sw 1 : 908.5,309 908.5,319
      fill tshd shade a=.2 soft=3 : 773,337! 816,337! 816,386! 773,386!
      fill tst trim : 769,332! 811,332! 811,380! 769,380!
      fill tsl lcd w=.7 : 775,338! 805,338! 805,356! 775,356!
      dot tb1 btn 783,368 4,4 w=.6
      dot tb2 btn 797,368 4,4 w=.6
      fill sbs shade a=.28 soft=6 : 560,470! 750,466! 756,482! 560,486!
      fill sbl1 woodS : 572,466! 582,466! 580,482! 574,482!
      fill sbl2 woodS : 726,466! 736,466! 734,482! 728,482!
      fill sb wood : 566,362! 742,362! 742,468! 566,468!
      fill sbt woodL : 560,354! 748,354! 748,364! 560,364!
      fill sd1 woodL w=.8 : 574,374! 650,374! 650,460! 574,460!
      fill sd2 woodL w=.8 : 658,374! 734,374! 734,460! 658,460!
      line sg1 .5 c=woodS : 586,384 590,416 586,450
      line sg2 .5 c=woodS : 604,384 600,420 606,450
      line sg3 .5 c=woodS : 690,384 694,420 688,450
      line sg4 .5 c=woodS : 714,384 710,416 716,450
      dot sk1 gold 643,416 3,3 w=.7
      dot sk2 gold 665,416 3,3 w=.7
      fill tro gold : 588,354! 588,346! 594,344! 596,330! 584,322 582,300! 614,300! 612,322 600,330! 602,344! 608,346! 608,354!
      line trh1 1 : 583,304 574,306 576,318 586,322
      line trh2 1 : 613,304 622,306 620,318 610,322
      line trl .7 c=white : 590,306 591,320
      fill bk1 mug : 634,340! 690,340! 690,354! 634,354!
      fill bk2 red : 638,328! 684,328! 684,340! 638,340!
      fill bk3 rugB : 634,318! 680,316! 681,327! 635,328!
      line bkl .6 : 640,340 640,354
      line bkm .6 : 646,328 646,340
      fill ph1 goldS : 704,316! 734,312! 738,352! 708,354!
      fill ph2 snowS w=.7 : 709,321! 730,318! 733,347! 712,349!
      dot ph3 skin 721,329 5,6 w=.6
      fill ph4 hood in=ph2 w=.6 : 710,352! 713,340 722,336 731,340 736,352!
      fill rug rugA : 210,662! 306,540! 1010,540! 1120,662!
      fill rugi rugB w=.8 : 246,648! 328,550! 988,550! 1080,648!
      fill rugj rugC w=.8 : 266,640! 340,556! 976,556! 1058,640!
      fill rugk rugA w=.8 : 306,626! 366,568! 950,568! 1014,626!
''')
for n, x in enumerate(range(214, 1118, 22)): w(f'      line fr{n} .5 c=rugB : {x},664 {x - 2 + (x - 660) * .006:.0f},672')
w('''
      fill lbs shade a=.25 soft=5 : 36,640 86,628 140,640 86,654
      fill lpb woodS : 52,640! 60,626 86,620 112,626 120,640! 104,648 66,648
      fill lp woodS : 82,624! 82,300! 90,300! 90,624!
      fill lsh lampC : 50,236! 122,236! 148,320! 24,320!
      fill lss lampS w=0 : 24,320! 27,308! 145,308! 148,320!
      line lse 1 : 24,320 148,320
      fill gl1 glow a=.16 soft=30 w=0 : -30,190 86,120 210,190 230,300 86,360 -30,320
  layer num
    key n
      line d6 .55 g=n : 787,341! 781,341! 781,353! 787,353! 787,347! 781,347!
      line dx .55 g=n : 792,341! 798,341! 798,347! 792,347! 792,353! 798,353!
  layer window
    key W
      fill wf trim : 236,96! 474,96! 474,330! 236,330!
      fill pane night : 250,110! 460,110! 460,316! 250,316!
      fill pg night2 in=pane w=0 : 240,220 340,206 470,216 470,330 240,330
      dot moon glow 424,146 13,13 in=pane w=.7
      fill hill2 snowS in=pane w=.7 : 240,256! 300,232 360,246 420,228 470,240! 470,330! 240,330!
      fill hs trimS in=pane w=.7 : 384,236! 426,236! 426,268! 384,268!
      fill hr snow in=pane w=.7 : 376,238! 392,216! 418,216! 434,238!
      fill hw lampC in=pane w=.6 : 394,246! 404,246! 404,256! 394,256!
      fill tr woodS in=pane w=.7 : 287,256! 296,256! 296,274! 287,274!
      fill t1 pine in=pane w=.7 : 291,164! 306,200! 300,200! 314,230! 306,230! 322,260! 260,260! 276,230! 268,230! 282,200! 276,200!
      fill t2 snow in=pane w=.6 : 291,162! 302,190! 294,186 288,192 280,190!
      fill t3 snow in=pane w=.6 : 281,202! 301,202! 311,226! 300,220 290,228 280,220 271,226!
      fill hill snow in=pane w=.7 : 240,280! 300,262 370,276 470,258! 470,330! 240,330!
''')
import random; r = random.Random(3); F = []
w('  layer flakes\n    key S0\n      fill pane night w=0 a=0 : 250,110! 460,110! 460,316! 250,316!')
for n in range(110): w(f'      dot f{n} white {r.uniform(252, 500):.0f},{r.uniform(-330, 310):.0f} {r.uniform(1.4, 3):.1f} in=pane g=snow w=0')
w('''
    key S1 like S0
      move snow -40,420
    sheet 0 S0 420 S1/419lin
  layer frame
    key F
      fill fv trim w=.9 : 350,110! 360,110! 360,316! 350,316!
      fill fh trim w=.9 : 250,206! 460,206! 460,216! 250,216!
      line fo 1 : 250,110! 460,110! 460,316! 250,316! 250,110!
      line gl1 .7 c=snowS : 372,196 410,128
      line gl2 .7 c=snowS : 384,198 428,120
      fill fr1 snow w=.6 : 250,316! 250,302 268,306 290,312 306,316!
      fill fr2 snow w=.6 : 360,316! 380,311 420,308 460,298! 460,316!
      fill sill trim : 224,328! 486,328! 486,342! 224,342!
      fill curL curt : 196,80! 262,80! 266,170 252,262 226,330! 236,346 240,420! 226,414 212,422 198,414 186,420! 192,240
      fill curLb curtS w=.8 : 226,330! 244,326! 246,340! 226,344! 190,344! 190,330!
      line cl1 .8 : 214,84 214,200 206,326
      line cl2 .8 : 232,84 232,200 216,326
      line cl3 .8 : 248,84 248,190 226,320
      line cl4 .8 : 204,350 200,410
      line cl5 .8 : 222,350 224,408
      fill curR curt : 514,80! 448,80! 444,170 458,262 484,330! 474,346 470,420! 484,414 498,422 512,414 524,420! 518,240
      fill curRb curtS w=.8 : 484,330! 466,326! 464,340! 484,344! 520,344! 520,330!
      line cr1 .8 : 496,84 496,200 504,326
      line cr2 .8 : 478,84 478,200 494,326
      line cr3 .8 : 462,84 462,190 484,320
      line cr4 .8 : 506,350 510,410
      line cr5 .8 : 488,350 486,408
      fill val curt : 182,70! 528,70! 530,104! 508,112 488,104! 466,112 444,104! 422,112 400,104! 378,112 356,104! 334,112 312,104! 290,112 268,104! 246,112 224,104! 202,112 180,104!
      line v0 .7 : 224,74 224,104
      line v1 .7 : 268,74 268,104
      line v2 .7 : 312,74 312,104
      line v3 .7 : 356,74 356,104
      line v4 .7 : 400,74 400,104
      line v5 .7 : 444,74 444,104
      line v6 .7 : 488,74 488,104
      fill rod woodS : 172,64! 538,64! 538,72! 172,72!
''')

# ---------------------------------------------------------------- Dad in his chair
def seated(head='dadhead', nod=(0, 0), tilt=0, page=0, dip=0, near=None):
    y = lambda v: v + dip
    return f'''
      fill sh1 shade a=.3 soft=6 : 262,612 420,636 600,640 700,620 620,598 300,592
      fill cb chair : 300,560! 280,470 274,380 286,306 326,272 398,262 462,274 492,308 502,380 504,500!
      line cbl .8 : 312,470 300,384 308,318 340,292 400,284 452,294
      dot tf1 chairS 350,318 3,3 w=.6
      dot tf2 chairS 470,330 3,3 w=.6
      fill cs chairS : 300,482! 566,482! 566,584! 300,584!
      limb legB slacksS 470,474 606,466 622,566 58,50,38
      fill sockB sock at=legB : -4,-14! 24,-13! 24,13! -4,14!
      fill slipB slip at=legB : 16,18! 16,-14! 26,-32 38,-52 46,-50 48,-30 48,20! 30,24
      limb armB cardiS 458,376 552,452 624,{y(420)} 40,36,28
      stamp dadtorso 404,340 0 .74
      stamp {head} {404 + nod[0]},{340 + nod[1]} {tilt} .74
      stamp dadcollar 404,340 0 .74
      limb leg slacks 430,486 568,480 576,582 66,56,42
      fill sock sock at=leg : -4,-15! 24,-14! 24,14! -4,15!
      fill slip slip at=leg : 16,20! 16,-15! 26,-34 40,-56 48,-54 50,-32 50,22! 30,26
      fill armsh shade a=.25 soft=4 w=0 in=leg : 480,470 520,474 524,520 480,524
      fill carm chair : 284,500! 286,466 304,452 360,448 470,448 500,456 514,476 506,498 500,506! 500,604! 288,604!
      fill arf chairL : 464,480 470,460 488,454 508,464 512,482 502,498! 502,604! 468,604! 470,500!
      line arsp .8 : 488,470 498,476 494,486 484,484 482,478
      line arl .8 : 300,600 298,504 306,484 330,474 462,470
      fill foot1 woodS : 294,604! 314,604! 310,622! 298,622!
      fill foot2 woodS : 476,604! 496,604! 492,622! 480,622!
      fill pg2 paperC g=paper : 540,{y(344)}! 580,{y(344)} 612,{y(352)} 650,{y(366)}! 654,{y(440)} 658,{y(512)}! 616,{y(498)} 580,{y(494)} 546,{y(498)}!
      fill pg1 paperS g=paper : 432,{y(362)}! 466,{y(344)} 504,{y(338)} 540,{y(344)}! 544,{y(420)} 546,{y(498)}! 510,{y(494)} 474,{y(502)} 440,{y(518)}!
      fill hd printD g=paper w=0 : 446,{y(370)}! 490,{y(354)} 532,{y(354)}! 533,{y(372)}! 490,{y(372)} 447,{y(388)}!
      fill ph print g=paper w=0 : 449,{y(400)}! 470,{y(392)} 490,{y(389)}! 492,{y(436)}! 472,{y(439)} 452,{y(446)}!
      line n1 .7 g=paper c=print : 500,{y(388)} 534,{y(386)}
      line n2 .7 g=paper c=print : 500,{y(399)} 535,{y(397)}
      line n3 .7 g=paper c=print : 501,{y(410)} 535,{y(408)}
      line n4 .7 g=paper c=print : 502,{y(421)} 536,{y(419)}
      line n5 .7 g=paper c=print : 503,{y(432)} 537,{y(430)}
      line n6 .7 g=paper c=print : 454,{y(462)} 490,{y(450)} 537,{y(448)}
      line n7 .7 g=paper c=print : 455,{y(476)} 490,{y(464)} 538,{y(462)}
      line n8 .7 g=paper c=print : 456,{y(490)} 490,{y(478)} 539,{y(476)}
      line n9 .7 g=paper c=print : 554,{y(358)} 600,{y(362)} 642,{y(376)}
      line n10 .7 g=paper c=print : 555,{y(370)} 600,{y(374)} 643,{y(388)}
      line n11 .7 g=paper c=print : 555,{y(382)} 600,{y(386)} 644,{y(400)}
      line n12 .7 g=paper c=print : 556,{y(394)} 600,{y(398)} 645,{y(412)}
      fill ph2 print g=paper w=0 : 558,{y(408)}! 602,{y(412)} 644,{y(424)}! 646,{y(474)}! 604,{y(462)} 561,{y(458)}!
      line n13 .7 g=paper c=print : 562,{y(474)} 604,{y(478)} 648,{y(492)}
      fill hR skin g=paper : 660,{y(428)}! 648,{y(424)} 638,{y(428)} 638,{y(435)} 644,{y(437)}! 636,{y(439)} 636,{y(446)} 643,{y(448)}! 637,{y(450)} 638,{y(457)} 645,{y(458)}! 642,{y(464)} 648,{y(469)} 661,{y(466)}!
      line hr1 .8 g=paper : 644,{y(437)} 654,{y(438)}
      line hr2 .8 g=paper : 643,{y(448)} 654,{y(448)}
      line hr3 .8 g=paper : 645,{y(458)} 654,{y(458)}
      limb arm cardi 348,382 330,472 412,{y(458)} 50,44,33 on=torso
      fill rib cardiS at=arm over=1 g=arm : -13,-17! 3,-17! 3,17! -13,17!
      stamp fist 0,0 0 .86'''
w('  layer dad')
key('D0', seated()); key('Dl', seated() + '\n      move pup -8,2'); key('Dk', seated('dadshut'))
key('U', seated('dadhead', (0, -4), 0, dip=9) + '\n      move lid 0,-9\n      move pup 1,-3\n      move browL 0,-6\n      move browR 0,-6')
key('U2', seated('dadhead', (0, -4), 0, dip=9) + '\n      move lid 0,-5\n      move pup 5,-1\n      move browL 0,-1 6\n      move browR 0,-7')
w('    sheet 0 D0 10 Dl/3 22 D0/2 28 Dk 30 D0 36 Dl/3 42 U/3out 54 U2/2 62 Dk 65 D0 74 Dl/3 88 D0/2 100 Dk 102 D0')

w('  layer june')
hug = dict(near=((30, 78), 'relaxed', -10), far=((-30, 74), 'relaxed', 0), lean=4)
key('A0', june(1076, 385, head='teenchat', **hug)); key('A1', june(1077.6, 385.6, head='teenchat', **hug))
creep = lambda a, b: dict(near=((34 + a, 62), 'relaxed', -34), far=((62 + b, 56), 'relaxed', -34))
gx = lambda d: 1076 - d * .86                                                               # d: how far the body has come
def step(name, d, back, front, toes, bob=0, **kw): key(name, june(gx(d), 385 + bob * .86, legs=((back[0] - d, back[1] - bob), (front[0] - d, front[1] - bob)), toes=toes, **{**creep(0, 0), **kw}))
F0, B1, F2, B3, F4 = 14, -20, 92, 162, 226
step('L1', 16, (B1, 236), (52, 192), (0, 18), -4, lean=2, **creep(4, 0))
step('P1', 48, (B1 + 4, 226), (F2, 236), (38, 0), 7, lean=11, **creep(-6, 6))
step('L2', 92, (98, 194), (F2, 236), (22, 0), -5, lean=2, **creep(4, -4))
step('W1', 92, (98, 192), (F2, 236), (22, 0), -5, lean=-1, head='teenfear', nod=(-3, -2), near=((40, 50), 'spread', -30), far=((66, 44), 'spread', -30))
step('W2', 92, (100, 196), (F2, 236), (22, 0), -4, lean=1, head='teenfear', nod=(-2, -2), near=((40, 54), 'spread', -30), far=((66, 47), 'spread', -30))
step('P2', 126, (B3, 236), (F2 + 4, 226), (0, 38), 7, lean=11, **creep(6, -6))
step('L3', 168, (B3, 236), (182, 194), (0, 22), -5, lean=2, **creep(0, 4))
step('P3', 203, (B3 + 4, 226), (F4, 236), (38, 0), 6, lean=9, **creep(-4, 4))
END = 208; st = dict(legs=((-22, 236), (F4 - END, 236)))
step('T0', END, (END - 22, 236), (F4, 236), (0, 0), 0, lean=3, head='teenback', **creep(0, 0))
tx = gx(END); btn = ((tx - 797) / .86, (370 - 385) / .86)
def reach(name, dx=0, dy=0, **kw):
    S = Body(tx, 385, .86, True, 7).up((-31, 36)); aim = btn[0] + dx, btn[1] + 9 + dy; d = math.dist(S, aim); near = tuple(q - 48 * (q - r) / d for q, r in zip(aim, S))
    key(name, june(tx, 385, near=(near, 'point', 0, 1, 1), lean=7, legs=st['legs'], **kw))
reach('T1'); reach('T1b', -14, 10)
w('    sheet 0-24 A0,A1:2 24 L1/2 31 P1/5 37 L2/4 44-64 W1,W2:3 66 L2 74 P2/6 80 L3/4 87 P3/5 92 T0/3 104 T1b/4 110 T1/3')
w('''
  layer table
    key T
      fill ts shade a=.3 soft=8 : 960,700 1040,640 1320,640 1320,760 960,760
      fill tt woodL : 1000,668! 1048,632! 1330,632! 1330,668!
      fill tf wood : 1000,668! 1330,668! 1330,690! 1000,690!
      fill tl woodS : 1016,690! 1040,690! 1036,760! 1018,760!
      fill mg1 red : 1120,648! 1190,640! 1204,652! 1132,662!
      fill mg2 paperC : 1126,642! 1194,634! 1206,645! 1138,655!
      fill mug mug : 1238,610! 1240,652 1254,657 1272,656 1278,650! 1280,610!
      dot mugt trim 1259,610 21,6
      dot mugc woodS 1259,611 16,4 w=.7
      line mugh 2 : 1279,620 1292,622 1292,640 1278,643
''')

# ---------------------------------------------------------------- one degree
w('''
prop seg
  line a 4.4 : 8,0 52,0
  line b 4.4 : 60,8 60,48
  line c 4.4 : 60,62 60,102
  line d 4.4 : 8,110 52,110
  line e 4.4 : 0,62 0,102
  line f 4.4 : 0,8 0,48
  line g 4.4 : 8,55 52,55
prop n6 like seg
  drop b
prop n3 like seg
  drop e f
prop n2 like seg
  drop c f
prop n1 like seg
  drop a d e f g
shot press
  cam 0 640,360 1
  layer unit
    key U
      fill w wall : -40,-40! 1320,-40! 1320,760! -40,760!
      fill s1 stripe w=0 : 40,-40! 240,-40! 240,760! 40,760!
      fill s2 stripe w=0 : 480,-40! 680,-40! 680,760! 480,760!
      fill s3 stripe w=0 : 920,-40! 1120,-40! 1120,760! 920,760!
      fill us shade a=.22 soft=10 : 462,186! 850,186! 880,216! 880,570! 846,602! 470,602!
      fill u trim : 470,140! 810,140! 842,148 850,180! 850,530! 842,562 810,570! 470,570! 438,562 430,530! 430,180! 438,148
      fill ub trimS w=.8 : 430,536! 850,536! 842,562 810,570! 470,570! 438,562
      fill ui trimS w=.8 : 484,176! 796,176! 796,384! 484,384!
      fill lcd lcd : 498,190! 782,190! 782,370! 498,370!
      fill lcs shade a=.12 w=0 in=lcd : 498,190! 782,190! 782,204! 512,204! 512,370! 498,370!
      dot deg lcd 730,238 10,10 w=1.6
      line sc 1 c=printD : 604,553 676,553
''')
def digit(n): return f'      stamp n6 548,230 0 1 as=t\n      stamp n{n} 636,230 0 1 as=o'
def finger(tip, z=6.2, sleeve='hood', cuffc='hoodS', bend=0, a=197):
    t = math.radians(a); c, s = math.cos(t), math.sin(t); m = -1; X, Y = 72 * z, -15 * z * m; wx, wy = tip[0] - (X * c - Y * s), tip[1] - (X * s + Y * c); W = 27 * z * 1.08; e = (wx - 330 * c, wy - 330 * s); S = (e[0] + 420, e[1] + 330)
    q = ' '.join(f'{u:.0f},{v:.0f}!' for u, v in ((-60, -W * .53), (4, -W * .53), (4, W * .53), (-60, W * .53)))
    return f'''      limb arm {sleeve} {pt(S, e, (wx, wy))} {W * 1.35:.0f},{W * 1.18:.0f},{W:.0f}
      fill rib {cuffc} at=arm over=1 : {q}
      stamp point 0,0 0 {z} flip turn=0
      fill nail skinS at=arm w=.8 : {' '.join(f'{u * z:.0f},{v * z:.0f}{c}' for u, v, c in ((61, 18.6, '!'), (68, 19.4, ''), (72.6, 16.5, ''), (71, 14.8, ''), (62, 15.2, '!')))}'''
nail = lambda: ''
w('  layer digits'); [key(f'6{n}', digit(n)) for n in (2, 3, 1)]; w('    sheet 0 62 24 63')
btns = '''    key B0
      dot bu btn 566,460 42,42 g=u
      fill au printD g=u w=0 : 566,438! 588,474! 544,474!
      dot bd btn 712,460 42,42 g=d
      fill ad printD g=d w=0 : 712,482! 734,446! 690,446!
    key BU like B0
      move u 0,5 0 .92
    key BD like B0
      move d 0,5 0 .92'''
w('  layer buttons\n' + btns + '\n    sheet 0 B0 23 BU 29 B0\n  layer hand')
key('out', finger((1300, 560))); key('hov', finger((622, 480))); key('hov2', finger((614, 474))); key('push', finger((578, 462)))
w('''    sheet 0 out 11 hov/8out 12-20 hov,hov2:2 20 hov 23 push/2in 29 hov/3 38 out/7in
  layer tick
    key none
    key t
      line x1 1.6 : 540,398 530,384
      line x2 1.6 : 566,392 566,374
      line x3 1.6 : 592,398 602,384
    sheet 0 none 23 t 28 none''')

# ---------------------------------------------------------------- he knows
w('''
shot sense
  cam 0 640,360 1  30 640,360 1  44 640,340 1.1
  layer bg
    key B
      fill w wall : -40,-40! 1320,-40! 1320,760! -40,760!
      fill s1 stripe w=0 : 180,-40! 280,-40! 280,760! 180,760!
      fill s2 stripe w=0 : 400,-40! 500,-40! 500,760! 400,760!
      fill s3 stripe w=0 : 620,-40! 720,-40! 720,760! 620,760!
      fill s4 stripe w=0 : 840,-40! 940,-40! 940,760! 840,760!
      fill s5 stripe w=0 : 1060,-40! 1160,-40! 1160,760! 1060,760!
      fill cr curt : -40,-40! 128,-40! 140,300 118,760! -40,760!
      line c1 .9 : 30,-40 40,300 22,760
      line c2 .9 : 84,-40 94,300 74,760
      fill pf wood : 1130,60! 1330,60! 1330,300! 1130,300!
      fill pm trim w=.8 : 1152,82! 1330,82! 1330,278! 1152,278!
      fill ps sky w=.8 : 1172,102! 1330,102! 1330,258! 1172,258!
      fill pg grass in=ps w=.8 : 1160,220! 1330,206! 1330,290! 1160,290!
      fill cs shade a=.2 soft=14 : 190,760! 180,420 260,270 400,226 830,226 960,280 1030,420 1030,760!
      fill cb chair : 170,760! 150,560 160,370 214,262 336,222 800,222 926,262 980,370 990,560 968,760!
      line cbl .9 : 232,760 212,560 222,410 268,314 360,276 780,276 874,314 918,410 928,560 910,760
      dot t1 chairS 330,360 8,8 w=.7
      dot t2 chairS 812,360 8,8 w=.7
      dot t3 chairS 290,520 8,8 w=.7
      dot t4 chairS 852,520 8,8 w=.7
  layer dad''')
def close(head, y=560, x=556, tilt=0, ex=''): return f'''      limb armB cardiS 740,660 930,800 1000,700 150,130,96
      stamp dadtorso {x},{y} 0 2.0
      stamp {head} {x},{y} {tilt} 2.0
      stamp dadcollar {x},{y} 0 2.0
      limb arm cardi 408,{y + 110} 250,{y + 260} 212,{y + 130} 140,120,92 on=torso''' + ex
key('R0', close('dadhead')); key('R1', close('dadhead') + '\n      move pup 13,0'); key('E', close('dadhead') + '\n      move ear -3,-12 -12'); key('W', close('dadwide', 552)); key('Wb', close('dadwide', 554) + '\n      move pup 1,1')
key('T', close('dadwide', 556, 558, 2) + '\n      move pup 15,3'); key('G', close('dadglare', 566, 566, 3))
w('    sheet 0 R0 7 R1/3 14 R0/2 18 E 20 R0 22 E 24 R0 30 W/2out 40 T/2 50 G/3out\n  layer paper')
key('P0', '''
      fill p2 paperC g=p : 640,562! 760,556 900,574 1040,596! 1060,800! 640,800!
      fill p1 paperS g=p : 206,604! 340,572 500,552 640,562! 640,800! 186,800!
      fill hd printD g=p w=0 : 262,640! 420,606 600,594! 600,644! 420,658 258,692!
      line n1 .9 g=p c=print : 258,716 420,684 602,668
      line n2 .9 g=p c=print : 684,596 840,602 1000,624
      line n3 .9 g=p c=print : 684,622 840,628 1004,650
      line n4 .9 g=p c=print : 684,648 840,654 1008,676
      line n5 .9 g=p c=print : 684,674 840,680 1012,702
      fill hL skin g=p : 180,640! 200,618 236,612 258,624 256,640 238,644! 262,650 264,668 244,674! 262,682 258,698 238,700! 246,714 230,724 204,722 178,708!
      line hl1 1 g=p : 238,644 212,648
      line hl2 1 g=p : 244,674 212,674
      line hl3 1 g=p : 238,700 214,698
      fill hR skin g=p : 1066,636! 1046,614 1010,608 988,620 990,636 1008,640! 984,646 982,664 1002,670! 984,678 988,694 1008,696! 1000,710 1016,720 1042,718 1068,704!
      line hr1 1 g=p : 1008,640 1034,644
      line hr2 1 g=p : 1002,670 1034,670
      line hr3 1 g=p : 1008,696 1032,694'''.strip('\n'))
w('''    key P1 like P0
      fill p2 paperC g=p : 640,602! 700,572 780,612 860,582 930,622 990,612! 1010,800! 640,800!
      fill p1 paperS g=p : 256,622! 320,602 390,632 460,588 550,610 640,602! 640,800! 236,800!
      fill hd printD g=p w=0 : 310,654! 390,660 460,628 600,636! 600,682! 460,676 390,706 308,700!
      line n1 .9 g=p c=print : 306,722 390,728 460,700 602,704
      line n2 .9 g=p c=print : 684,630 780,650 860,622 960,652
      line n3 .9 g=p c=print : 684,656 780,676 860,648 960,678
      line n4 .9 g=p c=print : 684,682 780,702 860,674 960,704
      line n5 .9 g=p c=print : 684,706 780,726 860,700 960,728
      move hL,hl1,hl2,hl3 52,2 6
      move hR,hr1,hr2,hr3 -54,2 -6
      line cx1 1 g=p : 300,640 340,660 330,700
      line cx2 1 g=p : 960,630 920,662 936,704
    key P2 like P1
      move p 0,3
    sheet 0 P0 51 P1/2out 54-74 P1,P2:3''')

# ---------------------------------------------------------------- behind you
w('''
prop roll
  fill rl paperC at=arm over=1 g=roll : 8,-108! 38,-108! 40,64! 10,64!
  line rl1 .7 at=arm over=1 g=roll c=printD : 18,-104 20,60
  line rl2 .7 at=arm over=1 g=roll c=printD : 28,-104 30,60
  fill rl3 paperS at=arm over=1 g=roll : 8,-108 14,-114 32,-114 38,-108 32,-103 14,-103
shot loom
  cam 0 940,300 1.9  52 940,300 1.9  66 962,296 2.0
  layer room of wide
  layer num
    key n
      line d6 .55 g=n : 787,341! 781,341! 781,353! 787,353! 787,347! 781,347!
      line dx .55 g=n : 792,341! 798,341! 798,353! 792,353!
      line dy .55 g=n : 792,347! 798,347!
  layer shadow
    key s0
      fill s shade a=.3 : 1400,490! 1400,330 1420,290 1452,270 1440,248 1422,214! 1406,196 1418,180 1430,176! 1430,140 1458,112 1510,108 1552,136 1560,200 1548,262 1590,280 1760,300 1760,490!
    key s1
      fill s shade a=.3 : 820,490! 820,330 840,290 872,270 860,248 842,214! 826,196 838,180 850,176! 850,140 878,112 930,108 972,136 980,200 968,262 1010,280 1330,300 1330,490!
    sheet 0 s0 24 s1/14out
  layer june''')
reach('J0', -4, 4, head='teenjoy'); reach('J0b', -4, 3, head='teenjoy', nod=(0, -2), tilt=-3)
reach('J1', -4, 4, head='teenfear', nod=(0, -5)); reach('J2', -4, 4, head='teenfear', nod=(0, -3)); w('      move pup 4,0')
reach('Jf', -6, 8, head='teenfront', nod=(-2, 5)); reach('J3', -6, 8, head='teensorry', face=False, nod=(-6, 3), tilt=-7); reach('J3b', -6, 8, head='teensorry', face=False, nod=(-6, 4.6), tilt=-7)
gulp = dict(near=((30, 64), 'relaxed', -40), lean=-4, legs=st['legs'])
key('J4', june(tx, 387, head='teensorry', face=False, nod=(-4, 7), tilt=-10, **gulp)); key('J4b', june(tx + .8, 388.2, head='teensorry', face=False, nod=(-4, 7), tilt=-10, **gulp))
w('''    sheet 0 J0 8 J0b/3 14 J0/3 26 J1/1 38 J2/2 48 Jf 50 J3 60-72 J3,J3b:3 76 J4/4 77-110 J4,J4b:2
  layer dad
    key none''')
hold = dict(prop='roll', far=((66, 208), 'fist', 0)); up_ = ((-6, 140), 'fist', 4); dn = ((8, 150), 'fist', 44)
key('D0', dad(1360, 306, near=up_, lean=6, **hold)); key('Dm', dad(1180, 312, near=up_, lean=5, **hold)); key('D', dad(1086, 306, near=up_, lean=2, **hold)); key('Dt', dad(1086, 306, near=dn, lean=2.6, **hold)); key('Db', dad(1086, 306, head='dadshut', near=up_, lean=2, **hold))
lean = dict(lean=9, nod=(8, 8), tilt=4); key('Dn', dad(1078, 306, near=up_, **{**hold, **lean})); key('Dnb', dad(1078, 306, near=up_, **{**hold, **lean}) + '\n      move browL 0,-9 8\n      move lidL 0,-7')
w('    sheet 0 none 27 D0 32 Dm/5 38 D/6out 54 Db 57 D 64 Dt/2in 67 D/2 72 Dt/2in 75 D/2 86 Dn/6 96 Dnb/2')

# ---------------------------------------------------------------- and one more
w('''
shot undo
  cam 0 640,360 1
  layer unit of press
  layer digits''')
[key(f'6{n}', digit(n)) for n in (3, 2, 1)]; w('    sheet 0 63 14 62 46 61\n  layer buttons\n' + btns + '\n    sheet 0 B0 13 BD 18 B0 45 BD 52 B0\n  layer hand')
key('hov', finger((768, 486))); key('push', finger((724, 462))); key('out', finger((1300, 560))); w('    sheet 0 hov 13 push/4in 18 hov/3 25 out/6in\n  layer hand2')
D = dict(z=7.6, sleeve='cardi', cuffc='cardiS'); key('out', finger((1300, 560), **D)); key('hov', finger((772, 492), **D)); key('push', finger((726, 464), **D))
w('''    sheet 0 out 38 hov/8out 45 push/3in 52 hov/3 60 out/6in
  layer tick
    key none
    key t
      line x1 1.6 : 686,398 676,384
      line x2 1.6 : 712,392 712,374
      line x3 1.6 : 738,398 748,384
    sheet 0 none 13 t 18 none 45 t 51 none
shot after
  cam 0 640,360 1  120 690,386 1.14
  layer room of wide
  layer num
    key n
      line d6 .55 g=n : 787,341! 781,341! 781,353! 787,353! 787,347! 781,347!
      line dx .55 g=n : 796,341! 796,353!
  layer window of wide
  layer flakes of wide
  layer frame of wide
  layer dad''')
key('D0', seated('dadsmug')); key('D1', seated('dadsmug') + '\n      move pup 6,-1'); key('Dk', seated('dadshut')); key('Db', seated('dadsmug', (0, -2)) + '\n      move pup 6,-1\n      move browL 0,-7\n      move browR 0,-7')
w('    sheet 0 D0 34 D1/2 48 Db/2 56 D1/2 62 Dk 64 D0\n  layer june')
def burrito(head, dy=0, sh=0, ex=''): return f'''      fill shj shade a=.28 soft=5 : 716,652 830,668 966,654 830,638
      fill bb plaidS : 742,620! 726,560 738,490 768,436 800,412! 872,412! 904,446 930,510 944,580 934,620!
      stamp {head} {840 + sh},{530 + dy} 0 .86 flip
      fill bh plaid g=bl : 742,640! 722,590 730,530 756,496 784,484! 800,512 836,526 874,512 894,482! 926,504 948,556 954,604 940,640! 900,658 790,660
      line b1 2.6 g=bl in=bh c=plaidL : 712,566 830,592 960,560
      line b2 2.6 g=bl in=bh c=plaidL : 712,618 830,638 960,612
      line b3 2.6 g=bl in=bh c=plaidL : 768,480 772,570 760,670
      line b4 2.6 g=bl in=bh c=plaidL : 906,480 904,570 922,670
      line b5 1 g=bl in=bh c=plaidS : 712,580 830,606 960,574
      line b6 1 g=bl in=bh c=plaidS : 780,480 786,570 776,670
      line b7 1 g=bl in=bh c=plaidS : 892,480 890,570 906,670
      line bf 1 g=bl : 836,526 824,570 830,618 822,656
      line bf2 .9 g=bl : 784,484 790,510 804,530
      line bf3 .9 g=bl : 894,482 890,508 874,532
      line bf4 .9 g=bl : 748,560 762,580 764,606
      fill bs1 bunny : 772,672! 768,656 788,648 820,656 828,672!
      fill bs2 bunny : 842,672! 840,656 862,648 892,656 900,672!''' + ex
key('B0', burrito('teendead')); key('B1', burrito('teendead', sh=1.6)); key('C0', burrito('teenhead')); key('C1', burrito('teenhead', sh=1.6)); key('K', burrito('teenblink')); key('H', burrito('teendead', dy=50)); key('H1', burrito('teendead', dy=50, sh=1.4))
w('''    sheet 0-28 B0,B1:2 28-50 C0,C1:2 50 K 52-82 B0,B1:2 82 B0 92 H/8 93-120 H,H1:3
  layer breath
    key none
    key p1
      fill p white a=.75 w=.6 : 776,500 764,494 754,500 756,510 768,512
    key p2
      fill p white a=.6 w=.6 : 766,492 750,482 730,486 722,498 734,508 752,506
    key p3
      fill p white a=.35 w=.5 : 752,480 732,468 710,474 704,488 716,498 738,496
    sheet 0 none 10 p1 13 p2 17 p3 21 none 34 p1 37 p2 41 p3 45 none 62 p1 65 p2 69 p3 73 none
  layer table of wide''')
(ROOT / 'art/thermostat.keys').write_text('\n'.join(o) + '\n')
cuts = [('wide', 0), ('press', 116), ('sense', 156), ('loom', 232), ('undo', 342), ('after', 404)]
(ROOT / 'shots/thermostat.json').write_text(json.dumps(dict(title='Thermostat', kind='keys', art='art/thermostat.keys', fps=24, frames=524, size=[1920, 1080], fade=[0, 10], cuts=[{'shot': a, 'from': b} for a, b in cuts]), indent=1) + '\n')
