"""Harl, who keeps the light: a second character, as unlike Oriel as can be, to try the engine on. His head is drawn three times, front, three-quarter
and side; engine/turn.py draws every angle between. He walks on engine/stride.py with short legs of his own. Writes art/harl_*.keys."""
import json, os, re, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from engine.arms import Arms, stroll
from engine.stride import Stride, dup, ease, put, then
COL = dict(ink='17141c', inkb='5a2f2a', skin='d9a07e', skinl='efc09c', skinsh='a8624f', skindk='7c4038', red='cc6a55', beard='d8d6d2', beards='9a9aa8', beardd='777a90', wool='b23a34', wools='7a2430', wooll='d6604e', white='f6f1ea', iris='4d6b58',
           coat='2f4468', coats='1f2c4a', coatl='4a6590', knit='e2d3b4', knits='ab9778', brass='d9a24e', leg='54503f', legs='38352e', boot='4a3a34', boots='2f2526', bootl='77604f', dark='17141c')
FRONT = """
fill neck skinsh g=neck : -110,120! -112,220 -130,330! 130,330! 112,220 110,120!
fill earr skin w=2.8 c=ink shade=skinsh,8,-4 g=face : 156,-24! 186,-50 206,-30 200,14 184,52 156,56!
fill face skin w=3 c=ink to=skinl from=-20,40 til=170,-60 g=face : -150,-150! -168,-40 -166,60 -140,150 -80,215! 0,232 80,215! 140,150 166,60 168,-40 150,-150! 0,-200
fill nape skinsh g=face : -110,118! -90,118! -40,190! -56,196! -90,170! -108,140!
fill shl skinsh in=face g=face : -190,-210! -84,-210! -96,-100 -88,-50 -112,-10! -100,30 -120,60 -110,110! -190,240!
fill shb skinsh in=face g=face : -170,-120! 170,-120! 170,-64! 90,-76 0,-70 -90,-76 -170,-64!
fill chl red in=face a=.45 soft=9 g=face : -104,40 -80,26 -56,44 -66,72 -96,74
fill chr red in=face a=.45 soft=9 g=face : 60,44 84,26 110,40 100,72 70,74
fill ear skin w=0 shade=skinsh,8,-4 g=face : -154,-26! -186,-50 -206,-30 -200,14 -184,52 -154,58!
line earo 2.8 t=.1,.1 g=face : -152,-24 -186,-50 -206,-30 -200,14 -184,52 -154,57
line ear1 2 c=inkb t=.2,.5 g=face : -166,-22 -184,-34 -193,-18 -186,14 -174,32
line wk1 2 c=inkb t=.3,.6 g=face : -104,8 -122,2 -136,6
line wk2 2 c=inkb t=.3,.6 g=face : -102,16 -118,18 -130,26
line wk3 2 c=inkb t=.3,.6 g=face : 104,8 122,2 136,6
fill wl white g=look : -40,8! -54,-8 -76,-10 -96,4! -76,14 -54,16
fill il iris in=wl g=look : -58,-8 -52,2 -58,12 -68,14 -76,3 -70,-9
fill pl ink in=wl g=look : -61,-3 -58,2 -62,8 -68,7 -70,2 -67,-3
line ll 6 t=.3,.1 g=look : -36,8 -54,-9 -76,-11 -100,5
line bagl 2 c=inkb t=.5,.5 g=look : -46,24 -66,30 -88,22
fill wr white g=look : 40,8! 54,-8 76,-10 96,4! 76,14 54,16
fill ir iris in=wr g=look : 76,-8 82,2 76,12 66,14 58,3 64,-9
fill pr ink in=wr g=look : 73,-3 76,2 72,8 66,7 64,2 67,-3
line lr 6 t=.3,.1 g=look : 36,8 54,-9 76,-11 100,5
line bagr 2 c=inkb t=.5,.5 g=look : 46,24 66,30 88,22
fill nz red w=0 to=skinl from=-30,60 til=30,0 g=look : -12,-22! -30,8 -44,40 -34,66 0,78 34,66 44,40 30,8 12,-22!
line nzo 2.8 t=.25,.25 g=look : -24,2 -44,38 -34,66 0,78 34,66 44,38 26,4
fill nzs skinsh in=nz g=look : -14,-30! -8,10 -20,40 -8,66 14,84! -60,90! -60,0!
fill nzl ffe2cc in=nz a=.8 g=look : 14,34 24,30 30,40 22,50 14,46
fill bl beard w=2.4 c=ink shade=beards,5,-4 g=look : -24,-26! -50,-54 -92,-56 -128,-24! -112,-26 -92,-34 -54,-24!
fill br beard w=2.4 c=ink shade=beards,5,-4 g=look : 24,-26! 50,-54 92,-56 128,-24! 112,-26 92,-34 54,-24!
fill bd beard w=3 c=ink g=beard : -174,16! -190,90 -178,170! -170,176 -160,170! -156,220 -128,262! -114,262 -106,254! -90,300 -50,330 -8,344! 40,330 84,300 104,256! 114,264 128,262! 154,222 160,170! 172,174 180,168! 190,90 174,16! 156,54 134,92 104,104! 50,90 0,96 -50,90 -104,104! -134,92 -156,54
fill bds beards in=bd g=beard : -200,0! -160,40! -134,100 -110,170 -60,220! -80,230 -90,250! -30,290 10,300 40,350! -200,350!
fill bds2 beards in=bd g=beard : -60,140! 0,150 60,140! 40,176 0,184 -40,176!
line bd1 2 c=beardd t=.3,.7 g=beard : -60,200 -50,250 -20,300
line bd2 2 c=beardd t=.3,.7 g=beard : 30,196 40,240 24,290
line bd3 2 c=beardd t=.3,.7 g=beard : 92,170 96,210 76,254
line bd5 2 c=beardd t=.3,.7 g=beard : -142,90 -146,130 -130,176
line bd4 2 c=beardd t=.3,.7 g=beard : 142,90 146,130 130,176
fill mo beard w=2.6 c=ink g=beard : 0,78! 40,72 92,92 132,146! 104,142 60,148 22,132 0,122! -22,132 -60,148 -104,142 -132,146! -92,92 -40,72
fill mos beards in=mo g=beard : 0,70! 4,100 0,130! -30,136 -70,136 -140,150! -100,90! -60,112 -20,100!
fill cp wool w=3 c=ink shade=wools,34,-10 g=cap : -182,-90! -194,-160 -152,-246 -60,-290 40,-290 142,-248 192,-160 182,-90!
fill cpl wooll in=cp g=cap : 60,-276! 130,-240 168,-180! 140,-196 100,-230!
line cr1 2.4 c=wools t=.2,.4 g=cap : -92,-140 -84,-210 -44,-272
line cr2 2.4 c=wools t=.2,.4 g=cap : -30,-140 -24,-210 -10,-280
line cr3 2.4 c=wools t=.2,.4 g=cap : 36,-140 34,-210 22,-280
line cr4 2.4 c=wools t=.2,.4 g=cap : 100,-140 92,-210 58,-270
fill cu wool w=3 c=ink shade=wools,34,-8 g=cap : -184,-62! -198,-96 -192,-142! -90,-160 90,-160 192,-142! 198,-96 184,-62! 90,-86 -90,-86!
line cu1 2.2 c=wools t=.1,.1 g=cap : -120,-150 -124,-82
line cu2 2.2 c=wools t=.1,.1 g=cap : -60,-154 -62,-86
line cu3 2.2 c=wools t=.1,.1 g=cap : 0,-156 0,-88
line cu4 2.2 c=wools t=.1,.1 g=cap : 60,-154 62,-86
line cu5 2.2 c=wools t=.1,.1 g=cap : 120,-150 124,-82
"""
THREE = """
fill neck skinsh g=neck : -140,90! -146,200 -164,330! 118,330! 100,240 92,180!
fill earr skin w=2.8 c=ink shade=skinsh,8,-4 g=face : 100,-24! 124,-50 140,-30 136,14 124,52 100,56!
fill face skin w=3 c=ink to=skinl from=-30,40 til=170,-60 g=face : -150,-180! -186,-110 -190,-40 -174,50 -142,104 -112,118! -90,160 -40,215 50,232! 110,225 150,160 168,90 176,40! 168,14 164,-14! 171,-50 168,-100 150,-180! 20,-222
fill nape skinsh g=face : -138,92! -100,96! -40,190! -56,206! -100,160! -146,140!
fill shl skinsh in=face g=face : -235,-230! -6,-230! -10,-100 -6,-56 -28,-14! -12,18 -22,60 -24,110! -100,240! -235,240!
fill shb skinsh in=face g=face : -200,-120! 185,-120! 185,-64! 110,-76 40,-70 -20,-74 -200,-62!
fill chl red in=face a=.45 soft=9 g=face : 22,42 46,27 72,44 62,73 32,74
fill chr red in=face a=.45 soft=9 g=face : 160,42 168,30 178,44 174,70 162,72
fill ear skin w=0 shade=skinsh,9,-4 g=face : -152,-24! -146,-50 -122,-56 -106,-26 -114,16 -134,54 -148,46!
line earo 2.8 t=.4,.4 g=face : -107,-16 -109,-40 -122,-56 -146,-51 -153,-24 -148,46 -134,54 -118,24
line ear1 2 c=inkb t=.2,.5 g=face : -141,-22 -128,-38 -119,-24 -123,4 -136,22
line wk1 2 c=inkb t=.3,.6 g=face : -18,8 -34,2 -46,6
line wk2 2 c=inkb t=.3,.6 g=face : -16,17 -30,20 -40,28
fill wl white g=look : 58,8! 44,-9 20,-11 -4,4! 16,14 38,16
fill il iris in=wl g=look : 45,-9 51,1 46,12 35,14 27,3 33,-10
fill pl ink in=wl g=look : 42,-4 45,2 41,8 36,7 34,2 36,-4
line ll 6 t=.3,.1 g=look : 64,8 44,-10 20,-12 -10,5
line bagl 2 c=inkb t=.5,.5 g=look : 52,24 30,30 8,23
fill wr white g=look : 133,8! 140,-8 152,-10 162,-1! 158,11 144,15
fill ir iris in=wr g=look : 152,-8 157,1 153,11 147,13 143,3 146,-9
fill pr ink in=wr g=look : 151,-3 153,2 150,7 147,6 146,2 148,-3
line lr 6 t=.3,.1 g=look : 129,8 139,-10 152,-11 164,-1
line bagr 2 c=inkb t=.5,.5 g=look : 138,24 148,30 159,25
fill nz red w=0 to=skinl from=90,60 til=130,0 g=look : 94,-22! 84,8 72,36 74,62 98,78 134,80 158,64 160,42 142,20 124,-2 116,-22!
line nzo 2.8 t=.25,.3 g=look : 79,30 72,46 77,67 98,78 134,80 158,64 160,42 142,20 124,-2 115,-18
fill nzs skinsh in=nz g=look : 60,-30! 93,-30! 96,14 86,40 98,62 128,70 164,70! 162,100! 60,100!
fill nzl ffe2cc in=nz a=.8 g=look : 134,34 146,31 153,41 146,51 136,47
fill bl beard w=2.4 c=ink shade=beards,5,-4 g=look : 100,-25! 78,-54 24,-57 -36,-25! -14,-27 22,-35 68,-24!
fill br beard w=2.4 c=ink shade=beards,3,-4 g=look : 126,-25! 138,-54 160,-57 177,-28! 166,-34 152,-36 138,-23!
fill bd beard w=3 c=ink g=beard : -126,16! -138,90 -126,170! -116,177 -106,171! -98,222 -68,262! -56,262 -46,254! -22,298 40,334 108,343! 144,326 166,290 174,254! 182,257 188,250! 196,210 194,172! 200,170 202,162! 200,112 184,64! 176,78 166,90 152,99! 124,94 60,96 -4,104! -56,88 -88,52 -102,16! -114,22
fill bds beards in=bd g=beard : -160,0! -100,8! -90,80 -44,130 -20,190! -36,202 -42,220! 20,258 70,300 110,350! -160,350!
fill bds2 beards in=bd g=beard : 70,140! 118,150 160,140! 146,172 116,182 88,174!
line bd1 2 c=beardd t=.3,.7 g=beard : 28,196 50,248 84,298
line bd2 2 c=beardd t=.3,.7 g=beard : 100,196 118,240 116,290
line bd3 2 c=beardd t=.3,.7 g=beard : 156,172 164,210 152,254
line bd5 2 c=beardd t=.3,.7 g=beard : -112,86 -106,130 -80,178
line bd4 2 c=beardd t=.3,.7 g=beard : 184,90 188,130 180,170
fill mo beard w=2.6 c=ink g=beard : 122,78! 152,71 182,94 200,143! 180,139 156,146 134,132 124,122! 104,134 60,148 10,142 -28,147! 4,94 64,71
fill mos beards in=mo g=beard : 122,70! 128,100 124,130! 100,138 40,138 -40,154! -10,92! 36,112 98,98!
fill cp wool w=3 c=ink shade=wools,37,-10 g=cap : -206,-90! -222,-160 -184,-250 -86,-294 20,-294 118,-252 174,-172 178,-90!
fill cpl wooll in=cp g=cap : 44,-280! 112,-246 152,-186! 122,-202 82,-236!
line cr1 2.4 c=wools t=.2,.4 g=cap : -130,-140 -122,-210 -76,-276
line cr2 2.4 c=wools t=.2,.4 g=cap : -66,-140 -58,-210 -42,-284
line cr3 2.4 c=wools t=.2,.4 g=cap : 10,-140 8,-210 -6,-284
line cr4 2.4 c=wools t=.2,.4 g=cap : 86,-140 78,-208 40,-274
fill cu wool w=3 c=ink shade=wools,37,-8 g=cap : -208,-58! -224,-98 -216,-144! -110,-162 80,-162 184,-144! 192,-100 182,-64! 100,-86 -100,-82!
line cu1 2.2 c=wools t=.1,.1 g=cap : -156,-150 -162,-77
line cu2 2.2 c=wools t=.1,.1 g=cap : -96,-156 -100,-84
line cu3 2.2 c=wools t=.1,.1 g=cap : -30,-158 -32,-88
line cu4 2.2 c=wools t=.1,.1 g=cap : 40,-158 40,-88
line cu5 2.2 c=wools t=.1,.1 g=cap : 106,-154 110,-84
"""
SIDE = """
fill neck skinsh g=neck : -180,60! -186,200 -210,330! 70,330! 50,240 40,180!
fill face skin w=3 c=ink to=skinl from=-60,40 til=140,-40 g=face : 104,-180! 124,-110 122,-60! 112,-34 108,-20! 118,12 124,50 120,88! 122,110 120,160 110,210 70,226! 0,214 -60,170 -84,110! -130,110 -170,110! -224,60 -246,-40 -222,-150 -150,-216 -40,-236 60,-218
fill nape skinsh g=face : -180,92! -84,96! -30,190! -60,206! -96,150! -186,150!
fill shl skinsh in=face g=face : -270,-240! 10,-240! 20,-100 14,-60! 4,-20 16,20 10,60! 20,90 20,240! -270,240!
fill shb skinsh in=face g=face : 0,-120! 150,-120! 150,-60! 110,-70 60,-74 10,-60!
fill chl red in=face a=.45 soft=9 g=face : 36,44 60,28 84,44 76,72 46,72
fill ear skin w=0 shade=skinsh,10,-4 g=face : -76,-24! -62,-52 -30,-54 -18,-24 -28,16 -50,54 -70,44!
line earo 2.8 t=.4,.4 g=face : -20,-14 -20,-38 -34,-55 -62,-52 -76,-24 -70,44 -50,54 -32,24
line ear1 2 c=inkb t=.2,.5 g=face : -62,-22 -46,-38 -34,-24 -40,4 -54,22
line wk1 2 c=inkb t=.3,.6 g=face : 40,8 24,2 12,6
line wk2 2 c=inkb t=.3,.6 g=face : 42,16 28,20 18,28
fill wl white g=look : 50,6! 62,-8 82,-10 96,-4! 93,10 72,15
fill il iris in=wl g=look : 86,-9 91,1 87,11 79,12 74,1 78,-10
fill pl ink in=wl g=look : 86,-4 88,1 85,7 81,6 80,1 82,-4
line ll 6 t=.4,.1 g=look : 44,8 62,-9 82,-11 99,-6
line bagl 2 c=inkb t=.5,.5 g=look : 54,24 72,30 90,23
fill nz red w=0 to=skinl from=100,70 til=150,10 g=look : 107,-22! 120,4 142,26 158,48 154,72 132,82 110,78! 96,64 100,44!
line nzo 2.8 t=.05,.4 g=look : 107,-22 120,4 142,26 158,48 154,72 132,82 110,78 97,64 101,44
fill nzs skinsh in=nz g=look : 90,60! 110,58 130,70 160,66! 150,92! 90,92!
fill nzl ffe2cc in=nz a=.8 g=look : 136,36 146,38 150,48 142,52
fill bl beard w=2.4 c=ink shade=beards,5,-4 g=look : 34,-24! 54,-54 94,-56 132,-34! 112,-30 94,-34 62,-24!
fill bd beard w=3 c=ink g=beard : -58,12! -66,90 -56,160! -48,172 -36,170! -22,220 8,256! 20,260 30,254! 50,296 90,326 128,340! 154,300 162,240 158,180 146,120! 120,96 90,96! 50,100 10,80 -16,50 -26,12! -40,20
fill bds beards in=bd g=beard : -80,0! -30,10! -20,60 20,120 40,190! 24,204 20,220! 70,250 96,290 130,350! -80,350!
line bd1 2 c=beardd t=.3,.7 g=beard : 40,170 58,220 96,280
line bd2 2 c=beardd t=.3,.7 g=beard : 92,160 104,210 120,260
line bd5 2 c=beardd t=.3,.7 g=beard : -20,80 -4,130 24,180
fill bds2 beards in=bd g=beard : 104,136! 124,144 146,134! 142,160 126,170 110,162!
fill mo beard w=2.6 c=ink g=beard : 128,78! 150,92 156,116 140,132! 110,134 80,142 50,150! 66,110 96,86
fill mos beards in=mo g=beard : 40,160! 60,120 90,116 150,122! 150,150! 60,160!
fill cp wool w=3 c=ink shade=wools,40,-10 g=cap : -258,-90! -272,-160 -222,-252 -116,-296 0,-292 92,-250 134,-176 136,-90!
fill cpl wooll in=cp g=cap : 0,-280! 70,-250 112,-190! 80,-210 40,-240!
line cr1 2.4 c=wools t=.2,.4 g=cap : -170,-140 -166,-210 -110,-276
line cr2 2.4 c=wools t=.2,.4 g=cap : -96,-140 -94,-210 -72,-284
line cr3 2.4 c=wools t=.2,.4 g=cap : -20,-140 -20,-210 -36,-284
line cr4 2.4 c=wools t=.2,.4 g=cap : 60,-140 54,-206 14,-270
fill cu wool w=3 c=ink shade=wools,40,-8 g=cap : -262,-56! -280,-96 -270,-142! -150,-160 40,-160 138,-146! 148,-104 142,-68! 40,-88 -140,-80!
line cu1 2.2 c=wools t=.1,.1 g=cap : -200,-150 -204,-72
line cu2 2.2 c=wools t=.1,.1 g=cap : -140,-156 -142,-82
line cu3 2.2 c=wools t=.1,.1 g=cap : -76,-158 -76,-86
line cu4 2.2 c=wools t=.1,.1 g=cap : -10,-158 -8,-90
line cu5 2.2 c=wools t=.1,.1 g=cap : 60,-156 64,-86
"""
SOLID = 'solid harl 0:harl.front 40:harl.three 90:harl.side axis=-55 skull=face,look:face part.beard=beard part.cap=cap neck=neck nose=nz,nzs,nzl,nzo eye=wl,wr brow=bl,br bignose=1 lip=mo cheek=chl,chr jaw=bd line=wk1,wk2,wk3'
BODY = """
fill rn knit w=2.4 c=ink shade=knits,16,-4 : -62,-452! -74,-478 -62,-502! 0,-510 58,-502! 70,-478 60,-452!
fill bd coat w=2.6 c=ink : -58,-470! -104,-430 -130,-340 -126,-250 -112,-168! -60,-156 40,-154 104,-168! 126,-240 136,-320 118,-410 62,-468! 0,-456
fill bds coats in=bd : -150,-480! -40,-480! -56,-400 -40,-320 -60,-240 -46,-140! -150,-140!
fill bds2 coats in=bd : 50,-260! 80,-216 84,-140! 60,-140! 56,-200!
fill bdl coatl in=bd : 84,-440! 120,-380 128,-300! 114,-330 96,-400!
line bdo 2 c=coats t=.05,.1 in=bd : 70,-458 96,-380 92,-160
line bdf 1.8 c=ink t=.3,.6 in=bd : -20,-190 -14,-230 -24,-270
fill bb1 brass w=1.4 c=ink : 100,-372 110,-374 114,-364 106,-357 98,-363
fill bb2 brass w=1.4 c=ink : 108,-304 118,-306 122,-296 114,-289 106,-295
fill bb3 brass w=1.4 c=ink : 104,-236 114,-238 118,-228 110,-221 102,-227
"""
BODY_F = """
fill rn knit w=2.4 c=ink shade=knits,16,-4 : -66,-446! -76,-474 -62,-502! 0,-512 62,-502! 76,-474 66,-446! 0,-424
fill bd coat w=2.6 c=ink : -64,-466! -112,-440 -138,-360 -140,-250 -132,-166! -70,-152 0,-150 70,-152 132,-166! 140,-250 138,-360 112,-440 64,-466! 0,-436
fill bds coats in=bd : -160,-480! -70,-480! -84,-400 -76,-320 -98,-240 -84,-140! -160,-140!
fill bds2 coats in=bd : 20,-260! 44,-210 44,-140! 14,-140! 14,-200!
fill bdl coatl in=bd : 88,-440! 128,-380 134,-290! 122,-320 106,-396!
line bdo 2.2 c=ink t=.05,.05 in=bd : 6,-440 10,-300 6,-150
line bdf 1.8 c=ink t=.3,.6 in=bd : -52,-180 -46,-224 -56,-264
line bdf2 1.8 c=ink t=.3,.6 in=bd : 84,-176 90,-220 82,-256
fill bb1 brass w=1.4 c=ink : 26,-372 36,-374 40,-364 32,-357 24,-363
fill bb2 brass w=1.4 c=ink : 28,-304 38,-306 42,-296 34,-289 26,-295
fill bb3 brass w=1.4 c=ink : 26,-236 36,-238 40,-228 32,-221 24,-227
"""
LEG_F = """
fill lgl leg w=1.5 c=ink shade=legs,12,-3 : -92,-190! -96,-130 -88,-84! -34,-84! -14,-130 -4,-190!
fill btl boot w=2 c=ink shade=boots,16,-4 : -86,-96! -34,-96! -32,-52! -24,-30 -26,-8! -60,-4 -98,-8! -100,-30 -88,-52!
fill bsl ink : -101,-11! -60,-7 -24,-11! -24,0! -101,0!
fill cfl boot w=1.8 c=ink shade=boots,16,-2 : -92,-104! -60,-97 -28,-104! -29,-82! -60,-76 -91,-82!
line cl1 1.5 c=ink t=.2,.6 : -84,-54 -66,-48 -50,-52
"""
S = Stride(leg=164, hip=176, stride=124, stand=.64, bob=5, heel=16, push=38, lift=9, swing=.42, elbow=.25, back=-.05, width=(98, 78, 50), shoe=1.12, lean=.03, hem=-160, waist=-330, colors=dict(near=('boot', 'boots', 'leg', 'legs'), far=('boots', 'dark', 'legs', 'dark'), strap='boots'))
Z = .29                                                                                    # his head, against the body
def arm(k, p, x, y, s, warp=None, **o):
    """Sleeve, cuff and mitten in one: engine/stride.py grows it out of the coat."""
    near = k == 'n'; c = ('coat', 'coats') if near else ('coats', 'coats'); return S.sleeve(k, p, x, y, s, near, shoulder=(-6, -372), upper=82, fore=84, width=(104, 84, 66), on='bd' if near else None, color=c, cuff=c, hand_=('mitten', 'wool', 'wools') if near else ('mitten', 'wools', 'wools'), size=1.0, line='wools', w=2.6, warp=warp, **o)
def walk(p, x, y, s, turn='harl@90', arms=None, hold={}, swing={}, mood=''):
    """One drawing of him at phase p; turn: the head, as stamp takes it: harl@90 ahead, harl@0 at us, man@f12 as the turn called man acts it;
    arms: poses for r (the near one) or l instead of the swing of the walk; hold: what is in them, swing: how far that hangs off, in degrees."""
    lean = S.lean(p); dx, dy, nod = S.head(p, 330); q = lambda i, *v: put(i, x, y, s, '', then(*v))
    P = dict(r=stroll(S, p, True), l=stroll(S, p, False)) | (arms or {}); (far, n1), (n0, near) = (ARMS.draw(k, P[k], 90, x, y, s, on='bd', warp=lean, hold=hold.get(k), swing=swing.get(k, 0)) for k in 'lr'); far = far + n0; near = n1 + near
    sway = S.coat(p, (104, 112)); hd = f'{x + (dx + 6) * s:.2f},{y + (dy - 548) * s:.2f}'
    return far + S.leg('f', p - .5, x, y - 5 * s, s, False) + S.leg('n', p, x, y, s, True) + [f'      stamp {turn} {hd} {nod - 1:.2f} {Z * s:.4f} only=neck as=h'] + q(BODY, sway, lean) + [f'      stamp {turn} {hd} {nod - 1:.2f} {Z * s:.4f} only=face,look,beard,cap as=h {mood}'] + near
ARMS = Arms(shoulder=(88, -392, 0), upper=88, fore=84, width=(92, 80, 62), coat=('coat', 'coats'), skin=('wool', 'wools'), mitten=True, size=1.12, line='wools', w=2.6, cuff=30, thick=70, marks=dict(chin=(10, -446, 74)), splay=.12)
def front(x, y, s, poses, turn='harl@0', nod=0, bob=0, hold={}, swing={}, mood=''):
    """Him facing us, with his arms in any pose: engine/arms.py draws them."""
    p = lambda i, **k: put(i, x, y, s, **k); up = lambda i: put(i, x, y + bob * s, s); b, f = [], []; hd = f'{x:.2f},{y + (bob - 546) * s:.2f}'
    for k in sorted(poses, key=lambda k: ARMS.joints(k, poses[k], 0)[0][2][2]): i, j = ARMS.draw(k, poses[k], 0, x, y + bob * s, s, on='bd', hold=hold.get(k), swing=swing.get(k, 0)); b += i; f += j
    far = [re.sub(r'^(\s*\w+ )', r'\1r', l) for l in put(LEG_F, x, y, s, flip=True)]
    return p(LEG_F) + far + b + [f'      stamp {turn} {hd} {nod:.2f} {Z * s:.4f} only=neck as=h'] + up(BODY_F) + [f'      stamp {turn} {hd} {nod:.2f} {Z * s:.4f} only=face,look,beard,cap as=h {mood}'] + f
def props():
    ln = lambda d: ['  ' + l for l in d.strip().split('\n')]; return [f'color {k} {v}' for k, v in COL.items()] + ['prop harl.front'] + ln(FRONT) + ['prop harl.three'] + ln(THREE) + ['prop harl.side'] + ln(SIDE) + [SOLID]
def save(name, L, frames, cuts): open(f'art/{name}.keys', 'w').write('\n'.join(L) + '\n'); json.dump(dict(title=name, kind='keys', art=f'art/{name}.keys', fps=24, frames=frames, size=[1920, 1080], cuts=cuts), open(f'shots/{name}.json', 'w'), indent=1)
def sheet():
    L = ['# Written by tools/harl.py', 'size 1280 720', 'look anime'] + props() + ['shot s', '  layer bg', '    key A', '      fill bg 7d8f8c : -50,-50! 1330,-50! 1330,770! -50,770!']
    for k, a in enumerate((0, 18, 36, 54, 72, 90)): L += [f'  layer h{k}', '    key A', f'      stamp harl@{a} {150 + 202 * k},150 0 .42']
    L += ['  layer gr', '    key A', '      line g 2 c=4a5a5c t=0,0 : 0,672 1280,672']
    for k in range(6): L += [f'  layer w{k}', '    key A'] + dup(walk(k / 6, 130 + 208 * k, 672, .52, f'harl@{90 - 12 * k}'))
    save('harl_sheet', L, 1, [{'shot': 's', 'from': 0}])
if __name__ == '__main__': sheet(); print(S.check() or 'stride: feet planted, legs reach')
