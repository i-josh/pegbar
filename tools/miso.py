"""Miso, who brings the parcels: a red panda, small and quick, in a teal coat with a mustard scarf."""
from figure import Figure, sheet
from engine.arms import Arms
from engine.stride import Stride
COL = dict(mwhite='fbf6ee', mfur='c9572f', mfurs='8e3524', mfurl='e27a45', mcream='f7ead8', mcreams='cdb3a0', mdark='4a2630', mdarks='2e1722', mnose='2b1620', miris='8a4a1e', mirisd='4e2412', mblush='e8745a',
           mcoat='1f7a80', mcoats='145059', mcoatl='3b9d9f', mscarf='e2a531', mscarfs='ad7220', mscarfl='f5c65a', mbag='7a4a30', mbags='4e2c20', mbrass='e8c060', mboot='d8963a', mboots='9a5f24', mbootl='f0bd62', mstrap='7a4a24')
FRONT = """
fill neck mfurs g=neck : -70,110! -74,220 -84,300! 84,300! 74,220 70,110!
fill face mfur w=3 c=ink to=mfurl from=-20,60 til=60,-190 g=face : 0,-196 -80,-188 -146,-148 -182,-76 -190,0! -212,44! -196,58 -205,96! -182,104 -176,134! -130,168 -70,196 0,204 70,196 130,168 176,134! 182,104 205,96! 196,58 212,44! 190,0! 182,-76 146,-148 80,-188
fill shl mfurs in=face g=face : -260,-240! -120,-240! -166,-120 -176,-20 -170,60 -150,120 -90,190! -260,240!
fill top mfurs a=.8 in=face g=face : -10,-200! -16,-150 -6,-96! 4,-140 22,-160 24,-200!
fill ck+ mcream in=face g=face : 118,60! 150,34 190,26 236,30! 236,120! 170,150 120,176 70,204! 84,160 92,110
fill tr+ mfurs in=face g=face : 84,44! 104,56 112,92 104,140 86,176! 74,140 70,90
fill muz mcream w=0 to=mcream from=0,60 til=0,150 g=face : 0,34! 34,40 64,68 76,104 62,142 32,162 0,166 -32,162 -62,142 -76,104 -64,68 -34,40
fill muzs mcreams in=muz g=face : -90,120! -50,142 0,150 50,142 90,116! 90,190! -90,190!
fill bs+ mblush in=face a=.45 soft=9 g=face : 104,74 126,62 150,74 142,98 112,98
fill wr mwhite g=look : 34,34! 40,4 62,-18 90,-18 112,4 118,30! 106,54 80,62 50,54
fill wl mwhite g=look : -34,34! -40,4 -62,-18 -90,-18 -112,4 -118,30! -106,54 -80,62 -50,54
fill i+ miris in=w+ w=2 c=ink g=look : 100,22 93,41 77,49 61,41 54,22 61,3 77,-5 93,3
fill id+ mirisd in=w+ g=look : 99,14 92,24 77,28 62,24 55,14 62,-2 77,-8 92,-2
fill p+ ink in=w+ g=look : 90,22 86,33 77,37 68,33 64,22 68,11 77,7 86,11
fill hr ffffff in=wr g=look : 94,8 91,15 84,17 78,13 78,5 84,0 91,2
fill hl ffffff in=wl g=look : -60,8 -63,15 -70,17 -76,13 -76,5 -70,0 -63,2
line l+ 7.4 t=.35,.12 min=.25 g=look : 30,38 38,4 62,-20 92,-20 114,2 124,32
line lh+ 4 t=.05,.9 g=look : 116,8 128,4 138,-6
line lb+ 2.2 c=inkb t=.5,.5 g=look : 54,60 80,68 104,58
fill ea+ mcream w=0 shade=mcreams,-10,-4 g=ear+ : 76,-189! 96,-226 142,-268 186,-264 204,-210 194,-150 168,-108! 124,-142
fill ei+ mfur g=ear+ in=ea+ : 90,-176! 118,-206 150,-236 174,-228 182,-188 174,-140 160,-96! 110,-130!
fill ed+ mdark g=ear+ in=ea+ : 112,-150! 128,-180 150,-206 166,-188 166,-150 156,-112! 130,-134
line eo+ 3 t=.05,.05 g=ear+ : 76,-189 96,-226 142,-268 186,-264 204,-210 194,-150 168,-108
fill br mcream w=2 c=ink g=look : 46,-52! 60,-80 88,-92 114,-78 122,-50! 100,-58 72,-60
fill bl mcream w=2 c=ink g=look : -46,-52! -60,-80 -88,-92 -114,-78 -122,-50! -100,-58 -72,-60
fill nz mnose w=0 g=look : -24,56! -12,48 12,48 24,56! 22,70 8,82 0,86 -8,82 -22,70
fill nzl b08a92 in=nz a=.8 g=look : -8,53 4,51 14,55 8,60 -6,59
line m0 2.6 t=.1,.2 g=look : 0,86 0,98 0,106
line m1 3.4 t=.25,.1 g=look : -40,104 -28,116 -12,117 0,106
line m2 3.4 t=.1,.25 g=look : 0,106 12,117 28,116 40,104
"""
THREE = """
fill neck mfurs g=neck : -90,110! -100,220 -114,300! 96,300! 84,220 74,130!
fill face mfur w=3 c=ink to=mfurl from=-20,60 til=60,-190 g=face : 8,-197 -80,-189 -146,-146 -182,-80 -191,-10! -206,40! -194,58 -201,96! -178,106 -170,136! -120,170 -50,197 20,205 90,195 142,166! 170,128! 182,112 188,94! 183,66 198,42! 182,10 175,-50! 157,-110 98,-176
fill shl mfurs in=face g=face : -260,-240! -130,-240! -168,-120 -172,-30 -164,50 -150,110 -110,190! -260,240!
fill top mfurs a=.8 in=face g=face : 98,-200! 98,-150 112,-96! 118,-140 130,-160 126,-200!
fill ckl mcream in=face g=face : -14,62! -44,36 -86,26 -142,32! -124,58 -140,90! -114,104 -120,136! -88,150 -66,202! 0,214 18,208! 2,162 -6,112
fill ckr mcream in=face g=face : 172,36! 188,24 236,30! 236,120! 170,150 120,200! 140,170 170,130 178,80
fill trl mfurs in=face g=face : 22,46! 2,60 -5,94 4,142 24,178! 36,142 40,90
fill trr mfurs in=face g=face : 168,46! 184,60 189,92 182,136! 170,140 160,90
fill muz mcream w=0 to=mcream from=0,60 til=0,150 g=face : 122,32! 92,39 66,67 54,104 66,143 94,163 122,168 150,161 172,140! 184,104 180,66 154,38
fill muzs mcreams in=muz g=face : 40,120! 78,143 124,151 160,140 186,112! 190,190! 40,190!
fill bsl mblush in=face a=.45 soft=9 g=face : -44,74 -62,62 -84,74 -76,98 -52,98
fill bsr mblush in=face a=.45 soft=9 g=face : 176,76 184,64 194,76 190,96 180,96
fill wl mwhite g=look : 72,34! 67,4 48,-18 24,-18 5,4 0,30! 10,54 33,62 58,54
fill wr mwhite g=look : 131,34! 134,4 145,-18 158,-18 170,4 174,30! 167,54 154,62 139,54
fill il miris in=wl w=2 c=ink g=look : 60,22 54,41 40,49 26,41 20,22 26,3 40,-5 54,3
fill idl mirisd in=wl g=look : 59,14 53,24 40,28 27,24 21,14 27,-2 40,-8 53,-2
fill pl ink in=wl g=look : 51,22 48,33 40,37 32,33 29,22 32,11 40,7 48,11
fill ir miris in=wr w=2 c=ink g=look : 171,22 167,41 157,49 147,41 143,22 147,3 157,-5 167,3
fill idr mirisd in=wr g=look : 170,14 166,24 157,28 148,24 144,14 148,-2 157,-8 166,-2
fill pr ink in=wr g=look : 165,22 163,33 157,37 151,33 149,22 151,11 157,7 163,11
fill hl ffffff in=wl g=look : 56,8 53,15 47,17 41,13 41,5 47,0 53,2
fill hr ffffff in=wr g=look : 168,8 166,15 162,17 158,13 158,5 162,0 166,2
line ll 7.4 t=.35,.12 min=.25 g=look : 76,38 69,4 48,-20 24,-20 3,2 -5,32
line lhl 4 t=.05,.9 g=look : 1,8 -9,4 -18,-6
line lbl 2.2 c=inkb t=.5,.5 g=look : 54,60 33,68 12,58
line lr 7.4 t=.35,.12 min=.25 g=look : 128,38 132,4 145,-20 159,-20 172,2 177,30
line lhr 4 t=.05,.9 g=look : 173,8 178,4 182,-3
line lbr 2.2 c=inkb t=.5,.5 g=look : 140,60 154,67 166,58
fill ear mcream w=0 shade=mcreams,-8,-4 g=earr : 66,-187! 82,-226 118,-268 152,-264 168,-212 162,-152 146,-122! 106,-152
fill eir mfur g=earr in=ear : 84,-174! 106,-206 132,-236 150,-228 156,-188 150,-140 138,-108! 100,-140!
fill edr mdark g=earr in=ear : 104,-150! 118,-180 134,-206 145,-188 144,-150 136,-118! 116,-136
line eor 3 t=.05,.05 g=earr : 66,-187 82,-226 118,-268 152,-264 168,-212 162,-152 146,-122
fill eal mcream w=0 shade=mcreams,-10,-4 g=earl : -60,-192! -76,-228 -114,-268 -156,-264 -176,-210 -172,-154 -156,-126! -108,-150
fill eil mfur g=earl in=eal : -66,-172! -94,-206 -122,-236 -146,-228 -156,-188 -152,-146 -140,-108! -96,-132!
fill edl mdark g=earl in=eal : -84,-150! -100,-180 -120,-206 -136,-188 -138,-150 -130,-116! -104,-134
line eol 3 t=.05,.05 g=earl : -60,-192 -76,-228 -114,-268 -156,-264 -176,-210 -172,-154 -156,-126
fill bl mcream w=2 c=ink g=look : 63,-52! 51,-80 27,-92 5,-78 -2,-50! 17,-58 40,-60
fill br mcream w=2 c=ink g=look : 136,-52! 144,-80 157,-92 169,-78 173,-50! 162,-58 148,-60
fill nz mnose w=0 g=look : 129,56! 141,48 161,48 176,56! 174,70 161,82 153,86 145,82 131,70
fill nzl b08a92 in=nz a=.8 g=look : 145,53 156,51 166,55 161,60 147,59
line m0 2.6 t=.1,.2 g=look : 153,86 152,98 150,106
line m1 3.4 t=.25,.1 g=look : 110,104 122,116 138,117 150,106
line m2 3.4 t=.1,.25 g=look : 150,106 159,117 169,115 176,103
"""
SIDE = """
fill neck mfurs g=neck : -110,90! -120,210 -140,300! 40,300! 26,230 30,140!
fill ear mcream w=0 shade=mcreams,-8,-4 g=earr : -44,-150! -34,-214 -4,-256 34,-262 52,-210 48,-160 40,-130! 0,-120
line eor 3 t=.05,.05 g=earr : -44,-150 -34,-214 -4,-256 34,-262 52,-210 48,-160 40,-130
fill face mfur w=3 c=ink to=mfurl from=-60,60 til=20,-190 g=face : 100,-128 116,-86 122,-40! 128,-6 144,24 166,42! 188,50 198,68 190,88! 182,100 174,112! 168,130 150,150 116,166! 60,192 0,204 -60,194! -112,178 -124,152! -166,140 -168,112! -214,90 -214,60! -248,10 -250,-56 -218,-126 -150,-178 -60,-198 20,-192 68,-166
fill shl mfurs in=face g=face : -270,-240! -110,-240! -170,-130 -182,-30 -160,60 -120,130 -50,210! -270,240!
fill top mfurs a=.8 in=face g=face : 62,-190! 74,-150 100,-100! 106,-130 90,-180!
fill ckl mcream in=face g=face : 50,60! 26,38 -10,28 -56,34! -44,58 -64,90! -40,104 -48,136! -22,150 -6,206! 44,206 56,196! 46,150 46,110
fill trl mfurs in=face g=face : 66,44! 54,60 50,94 58,142 76,180! 88,142 88,90
fill muz mcream w=0 to=mcream from=0,60 til=0,150 g=face : 130,14! 144,25 165,42! 187,51 197,68 189,88! 181,100 173,112! 167,129 149,149 116,164! 98,150 94,100 108,50
fill muzs mcreams in=muz g=face : 90,138! 124,146 150,134 176,110! 214,130! 160,200! 84,200!
fill bsl mblush in=face a=.45 soft=9 g=face : 36,74 20,62 -2,74 4,98 28,98
fill eal mcream w=0 shade=mcreams,-12,-4 g=earl : -112,-138! -106,-206 -78,-262 -36,-266 -4,-216 -8,-150 -28,-112! -72,-112
fill eil mfur g=earl in=eal : -96,-120! -84,-190 -62,-232 -38,-230 -22,-186 -26,-140 -40,-92! -80,-92!
fill edl mdark g=earl in=eal : -80,-118! -72,-164 -54,-196 -40,-180 -38,-140 -48,-104! -66,-106
line eol 3 t=.05,.05 g=earl : -112,-138 -106,-206 -78,-262 -36,-266 -4,-216 -8,-150 -28,-112
fill wl mwhite g=look : 124,34! 123,6 111,-16 90,-16 75,2 70,30! 78,52 96,60 115,53
fill il miris in=wl w=2 c=ink g=look : 125,22 121,41 111,48 99,41 94,22 99,4 111,-3 121,4
fill idl mirisd in=wl g=look : 124,14 120,24 111,27 100,24 95,14 100,-2 111,-7 120,-2
fill pl ink in=wl g=look : 120,22 117,32 111,36 105,32 102,22 105,12 111,8 117,12
fill hl ffffff in=wl g=look : 121,8 119,14 114,16 110,13 110,5 114,1 119,3
line ll 7.4 t=.3,.12 min=.25 g=look : 127,24 125,3 111,-19 90,-19 72,1 66,32
line lhl 4 t=.05,.9 g=look : 72,8 62,4 54,-5
line lbl 2.2 c=inkb t=.5,.5 g=look : 114,59 98,66 80,58
fill bl mcream w=2 c=ink g=look : 122,-54! 112,-81 92,-92 70,-78 62,-50! 82,-60 104,-60
fill nz mnose w=0 g=look : 168,42! 184,42 199,52 202,68! 196,80 184,82 174,72 166,58
fill nzl b08a92 in=nz a=.8 g=look : 180,48 190,50 194,57 186,58 179,54
line m0 2.6 t=.1,.2 g=look : 186,82 182,92 176,101
line m1 3.4 t=.25,.1 g=look : 126,102 142,113 160,112 176,101
"""
SOLID = 'axis=-50 stand.earl=earl:eal stand.earr=earr:ear skull=face,look:face neck=neck nose=nz,nzl eye=wl,wr brow=bl,br bignose=1 lip=m1,m2,m0 cheek=bsl,bsr'
BODY = """
fill bd mcoat w=2.6 c=ink : -34,-318! -66,-290 -84,-230 -92,-160 -96,-104! -50,-94 30,-92 84,-104! 86,-170 78,-236 62,-290 38,-318! 0,-308
fill bds mcoats in=bd : -110,-330! -24,-330! -34,-260 -24,-190 -40,-130 -34,-80! -110,-80!
fill bdl mcoatl in=bd : 52,-300! 78,-250 82,-190! 70,-220 60,-262!
line bdf 1.8 c=ink t=.3,.6 in=bd : -14,-112 -10,-140 -16,-168
fill hem mcream w=2 c=ink : -98,-116! -50,-106 30,-104 86,-116! 90,-94! 30,-80 -50,-82 -102,-94!
fill hems mcreams in=hem : -110,-130! -40,-130! -44,-70! -110,-70!
fill stp mbag w=1.6 c=ink in=bd : -30,-306! -14,-310! 100,-168! 96,-148!
fill sc mscarf w=2.6 c=ink shade=mscarfs,8,-6 : -58,-330! -66,-300 -50,-278! 0,-268 46,-276! 62,-300 50,-334! 0,-344
line sc1 1.8 c=mscarfs t=.2,.5 : -40,-296 0,-286 40,-296
fill sct mscarf w=2.4 c=ink shade=mscarfs,8,-3 : -52,-306! -92,-300 -128,-272 -150,-232! -134,-226 -118,-220! -96,-250 -70,-272 -44,-278!
line sct1 1.8 c=mscarfs t=.1,.1 : -140,-252 -122,-240
"""
BODY_F = """
fill bd mcoat w=2.6 c=ink : -44,-314! -84,-288 -100,-220 -110,-160 -116,-104! -60,-92 0,-90 60,-92 116,-104! 110,-160 100,-220 84,-288 44,-314! 0,-296
fill bds mcoats in=bd : -130,-330! -56,-330! -64,-260 -54,-190 -74,-130 -66,-80! -130,-80!
fill bdl mcoatl in=bd : 74,-280! 98,-220 104,-166! 92,-196 82,-240!
line bdo 2.2 c=ink t=.05,.05 in=bd : 6,-300 8,-200 6,-96
fill bt1 mbrass w=1.4 c=ink : 32.0,-230.6 29.9,-225.7 25.0,-223.6 20.1,-225.7 18.0,-230.6 20.1,-235.5 25.0,-237.6 29.9,-235.5
fill bt2 mbrass w=1.4 c=ink : 33.0,-184.6 30.9,-179.7 26.0,-177.6 21.1,-179.7 19.0,-184.6 21.1,-189.5 26.0,-191.6 30.9,-189.5
fill bt3 mbrass w=1.4 c=ink : 33.0,-138.6 30.9,-133.7 26.0,-131.6 21.1,-133.7 19.0,-138.6 21.1,-143.5 26.0,-145.6 30.9,-143.5
fill hem mcream w=2 c=ink : -118,-116! -60,-104 0,-102 60,-104 118,-116! 122,-94! 60,-80 0,-78 -60,-80 -122,-94!
fill hems mcreams in=hem : -130,-130! -60,-130! -66,-70! -130,-70!
fill stp mbag w=1.6 c=ink : -62,-304! -46,-310! 96,-176! 92,-158!
fill bag mbag w=2.4 c=ink shade=mbags,-8,-5 : 66,-176! 128,-184! 138,-114! 72,-104!
fill bagf mbag w=2 c=ink shade=mbags,-6,-3 : 64,-180! 130,-188! 134,-150! 102,-136 68,-144!
fill bagb mbrass w=1.4 c=ink : 96,-150! 108,-152! 109,-140! 97,-138!
fill sc mscarf w=2.6 c=ink shade=mscarfs,8,-6 : -64,-326! -76,-298 -58,-272! 0,-258 58,-272! 76,-298 64,-326! 0,-304
line sc1 1.8 c=mscarfs t=.2,.5 : -46,-292 0,-278 46,-292
fill sct mscarf w=2.4 c=ink shade=mscarfs,8,-3 : -50,-282! -22,-276! -20,-230 -26,-184! -42,-180 -58,-186! -58,-236
line sct1 1.8 c=mscarfs t=.1,.1 : -58,-202 -26,-198
"""
LEG_F = """
fill lgl mdark w=1.5 c=ink shade=mdarks,10,-3 : -78,-120! -80,-90 -74,-60! -30,-60! -16,-90 -8,-120!
fill btl mboot w=2 c=ink shade=mboots,14,-4 : -76,-78! -28,-78! -24,-44! -16,-24 -18,-6! -54,-2 -90,-6! -92,-26 -80,-46!
fill bsl ink : -93,-10! -54,-5 -15,-10! -15,1! -93,1!
fill cfl mboot w=1.8 c=ink shade=mboots,12,-2 : -82,-86! -52,-79 -22,-86! -22,-66! -52,-60 -82,-66!
"""
TAIL = """
fill tl mfur w=2.8 c=ink shade=mfurs,6,-14 : -66,-150! -110,-128 -156,-124 -196,-150 -222,-200 -226,-256 -206,-304 -178,-318! -150,-300 -140,-262 -146,-222 -134,-194 -108,-184 -70,-196!
fill ts1 mcream a=.9 in=tl : -128,-210! -122,-170 -134,-110! -158,-110! -152,-160 -150,-204!
fill ts2 mcream a=.9 in=tl : -130,-226! -180,-210 -214,-160! -236,-186! -196,-230 -134,-248!
fill ts3 mcream a=.9 in=tl : -130,-268! -180,-258 -240,-250! -240,-280! -184,-284 -130,-290!
fill ts4 mdark in=tl : -130,-300! -180,-294 -250,-300! -220,-340! -150,-340!
"""
TAIL_F = '\n'.join(TAIL.strip().split('\n'))
S = Stride(leg=112, hip=126, stride=100, stand=.60, bob=6, heel=18, push=42, lift=12, swing=.55, elbow=.3, back=-.05, width=(56, 46, 38), shoe=.92, lean=.05, hem=-100, waist=-240, colors=dict(near=('mboot', 'mboots', 'mdark', 'mdarks'), far=('mboots', 'mstrap', 'mdarks', 'mdarks'), strap='mstrap', shine='mbootl'))
ARMS = Arms(shoulder=(62, -272, 0), upper=58, fore=54, width=(58, 52, 44), coat=('mcoat', 'mcoats'), skin=('mdark', 'mdarks'), mitten=True, size=.86, line='mfurs', w=2.4, cuff=20, thick=48, marks=dict(chin=(8, -318, 62)), splay=.12)
MISO = Figure('miso', COL, FRONT, SIDE, SOLID, BODY, BODY_F, LEG_F, S, ARMS, three=THREE, over='face,look,earl,earr', head=.42, neck=-396, fore=8, tail=TAIL, tail_f=TAIL_F, coat=(84, 92), skirt=240, collar=('sc', 'sc1', 'sct', 'sct1'))
if __name__ == '__main__': import sys; print(*(sheet(MISO, sys.argv[1], .95) or ['nothing wrong']), sep='\n')
