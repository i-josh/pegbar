# writes shots/the_fly.json:  python tools/the_fly.py   (run from the project folder)
import json
N=726; B=[]
def to(f,over=8,ease='inout',**k): B.append(dict(f=f,to={a.replace('__','.'):v for a,v in k.items()},over=over,ease=ease))
def sw(f,**k): B.append(dict(f=f,swap=k))
def bl(f,**k): B.append(dict(f=f,blink=1,**k))
def ones(f,n): B.append(dict(f=f,ones=n))
def arm(f,e,w,h,over=8,ease='tv',**k): B.append(dict(f=f,put='armN',elbow=e,at=w,hand=h,over=over,ease=ease,**k))
def roll(f,v,over=6): to(f,over,foreN__roll=v)
def look(f,d): B.append(dict(f=f,face=d))
US=dict(gx=-.36,gy=.15)
to(0,1,lid=.215); arm(0,[247,1090],[392,1000],-30,1); bl(20)
to(54,8,turn=-.16,pitch=.10); to(70,8,turn=.10,pitch=-.16); to(84,8,turn=0,pitch=-.05); to(96,4,pitch=0)
# lands on the nose
to(100,2,'out',head=-1.2,spine__sx=.996); to(102,6,head=0,spine__sx=1); bl(120)
# blows it off: the chest fills, then empties
to(140,12,head=4,lid=.12,spine__sx=1.022,spine=-.8); sw(154,mouth='blow'); to(154,3,'out',head=-6,spine=1.4,spine__sx=.985,lid=.42); ones(154,18)
for i in range(8): to(155+2*i,2,'linear',tuft=(-7 if i%2 else -1))
to(171,4,tuft=0); to(172,10,head=0,spine=0,spine__sx=1,lid=.215); sw(172,mouth='rest')
# it lands in the same place
to(196,2,'out',head=-1.2); to(198,6,head=0); to(206,6,lid=.34)
# the slap
A=222
sw(A,arms='free',hand='fist'); arm(A,[205,1082],[262,1170],70,6,'inout'); to(A,8,spine=1.0,sway=3)
arm(A+6,[120,975],[40,1130],100,5,'linear'); roll(A,20,1); roll(A+8,120,9); sw(A+8,hand='auto'); sw(A+12,arms='up'); arm(A+11,[34,738],[-8,548],-86,11,'tv'); to(A+2,5,turn=-.14); to(A+16,8,turn=-.05); ones(A,22); to(A+11,9,spine=-1.4)
for i,h in enumerate((-80,-88,-81,-88)): arm(A+26+4*i,[34,738],[-10 if i%2 else 0,547],h-(6 if i%2 else -4),4,'inout')
H=A+46                                                                                   # 268
arm(H-6,[26,770],[-62,592],-128,6,'inout'); roll(H-4,60,4); roll(H,0,3); to(H-6,6,turn=-.10,pitch=.08); to(H-6,6,spine=-2.6,head=-3); ones(H-6,24)
arm(H,[84,662],[284,562],-10,3,'in',firm=1); arm(H+3,[92,664],[302,560],-2,3,'out',firm=1); arm(H+6,[88,666],[290,562],-7,6,'inout',firm=1); to(H+1,3,'out',turn=.34,pitch=.12); to(H+5,8,turn=.10,pitch=.04); to(H+1,2,'in',spine=2.0)
to(H+2,2,'out',head=13,head__dx=20,head__sy=.86,lid=1,spine__sx=.985); to(H+4,5,head=7,head__dx=10,head__sy=1.05); to(H+9,6,head=9,head__dx=13,head__sy=1,spine=1.2,spine__sx=1)
to(H+20,4,lid=.45)
R=H+26                                                                                   # 294 the hand comes away
sw(R+3,mark='hand')
arm(R,[66,742],[140,592],4,7,'inout'); roll(R+3,60,8); to(R,12,turn=0,pitch=0); to(R+2,12,head=0,head__dx=0,spine=0,sway=0); arm(R+7,[112,945],[40,1100],108,8,'linear'); sw(R+10,arms='free'); arm(R+14,[215,1085],[300,1090],10,6,'inout'); sw(R+16,hand='fist'); arm(R+20,[247,1090],[392,1000],-30,6,'inout'); sw(R+26,arms='cross'); ones(R,28); to(R+22,8,lid=.215)
# into the straw; the cup shakes
for i,a in enumerate((2.4,-2,1.8,-1.5,1,0)): to(354+2*i,2,'linear',handF=a)
bl(366,slow=1); to(376,5,**US); bl(392)
# the droop
S=412
to(S-8,8,head=-4,spine__sx=1.012); to(S,2,gx=0,gy=0); look(S-1,'left'); to(S+9,8,pitch=.24); to(S+18,7,pitch=0)
to(S+2,18,head=-100,head__dx=-127,head__dy=88,spine__sx=.99,spine=-1.5); to(S+20,6,head=-104,head__dy=84); ones(S,28); to(S+6,8,neck__arc=.25); to(S+10,5,lid=.40); sw(S+17,mouth='sip')
# close: two pulls, a jam, and through
L=444
to(L,1,straw__swell=0,straw__lump=0,straw__size=9)
for a in (L+6,L+20): to(a,1,straw__lump=.02,straw__swell=1.9); to(a+1,9,'linear',straw__lump=1); to(a+10,1,straw__swell=0); to(a,4,head__dy=82,spine=-1.7); to(a+5,5,head__dy=84,spine=-1.5)
J=L+36; to(J,1,straw__lump=.10,straw__swell=5.5); to(J+1,7,'out',straw__lump=.42); to(J+4,5,lid=.18)
for i in range(9): to(J+9+2*i,2,'linear',straw__lump=.42+(.05 if i%2 else -.02),handF=(.5 if i%2 else -.5),head__dy=84+(1.6 if i%2 else -1))
to(J+27,4,'in',straw__lump=1.0); to(J+31,1,straw__swell=0,handF=0); to(J+31,2,'out',lid=-.05,head=-105,head__dy=83); to(J+34,6,head=-104,head__dy=84); ones(L,72)
# up again
U=530
to(U-6,6,head__dy=90,spine=-2.2,lid=.215); to(U,16,head=0,head__dx=0,neck__arc=0,spine=.8,spine__sx=1.015); to(U,14,head__dy=-10); to(U+16,8,head__dy=0,spine=0,spine__sx=1); ones(U-6,32); sw(U+2,mouth='full'); look(U+5,'right'); to(U-6,6,pitch=.12); to(U+16,8,turn=0,pitch=-.14); to(U+26,8,pitch=0)
# gulp
to(565,4,pitch=.12); to(569,4,'out',pitch=-.24); to(580,10,pitch=0)
G=568
to(G-5,5,head=3,head__dy=4,spine__sx=.994); sw(G,mouth='gulp'); to(G,4,'out',head=-5,head__dy=-8,lid=.1,spine__sx=1.012); to(G,1,neck__lump=1.0,neck__size=20); to(G+1,4,neck__swell=18); to(G+1,24,'inout',neck__lump=-.05); to(G+24,3,neck__swell=0); ones(G-5,40)
to(G+10,10,head=0,head__dy=0,lid=.215); to(G+24,3,'out',spine__sx=.978); to(G+27,10,spine__sx=1); sw(G+16,mouth='rest'); to(G+34,5,**US); bl(G+40)
# thumps the chest: twice, and up it comes
T=616
sw(T,arms='free',hand='fist'); arm(T,[190,1070],[262,1010],-10,5,'inout'); arm(T+5,[140,1000],[235,888],-40,5,'inout'); to(T+4,3,gx=0,gy=0); ones(T,46); sw(T+5,arms='front')
for a,lo,hi in ((T+12,-.05,.40),(T+22,.40,.62)):
    arm(a,[142,985],[300,856],-30,2,'in',firm=1); to(a+1,2,'out',spine__sx=.972,head__dy=5,lid=.34); to(a+3,6,spine__sx=1.004,head__dy=0,lid=.215); arm(a+3,[140,1000],[235,888],-40,5,'inout')
to(T+12,1,neck__lump=-.05); to(T+13,2,neck__swell=17); to(T+13,5,'out',neck__lump=.36); to(T+23,5,'out',neck__lump=.60)
E_=T+34; to(E_-3,3,'in',neck__lump=1.0); to(E_-1,2,neck__swell=0); to(E_-4,4,head__dy=-10,head=-5,spine__sx=1.015,lid=-.05); to(E_-4,4,pitch=-.26); to(E_,3,'out',pitch=.20); to(E_+6,9,pitch=0); sw(E_,mouth='burp'); to(E_,2,'out',head=7,head__dy=6,spine=1.6,spine__sx=.988); to(E_+6,9,head=0,head__dy=0,spine=0,spine__sx=1); sw(E_+12,mouth='rest'); to(E_+14,8,lid=.215)
arm(E_+14,[205,1082],[300,1060],0,8,'inout'); sw(E_+17,arms='free'); arm(E_+22,[247,1090],[392,1000],-30,6,'inout'); sw(E_+28,arms='cross'); ones(E_+14,14)
Z=690; to(Z,5,**US); bl(Z+5,slow=1); to(Z+15,8,lid=.36)
c1,c2=S+32,U-10
fly=dict(art='art/fly.draw',z=1,k=.31,path=[[34,1290,300,4],[52,940,420,14],[66,1010,640,16],[78,720,470,14],[86,560,360,10],[94,470,470,5],[100,401,507,0],[156,408,503,0],[161,520,380,8],[170,680,470,14],[180,610,610,12],[189,500,430,7],[196,401,507,0],[H,404,507,0],[H+3,470,370,3],[H+9,610,300,14],[H+22,760,430,16],[H+38,560,590,14],[H+52,350,1010,8],[H+60,150,800,8],[H+67,192,862,0],[c1,192,866,0],
  [E_,470,585,0],[E_+4,600,560,8],[E_+14,820,400,16],[E_+24,1010,560,16],[E_+38,1330,330,8],[N,1500,300,0]],
 on=[[100,140,'guy','head',401,509,0],[140,143,'guy','head',405,508,0],[143,156,'guy','head',408,508,0],[196,H,'guy','head',401,509,0],[H+67,H+76,'guy','handF',193,864,-10],[H+76,H+79,'guy','handF',194,868,-55],[H+79,H+84,'guy','handF',197,874,-62]],
 size=[[34,1],[H+78,1],[H+84,.35],[E_-1,.35],[E_+4,1],[N,1]],hide=[[0,34],[H+84,E_]],behind=[[H+76,H+84]])
guy=dict(art='art/slacker.draw',x=384,y=0,z=0,k=1,quick=[[S-4,S+24],[U-6,U+20],[H-6,H+10],[E_-4,E_+6]],breath=.55,rise=.007,beats=sorted(B,key=lambda b:b['f']),
 look=[[48,99,'fly',1],[99,156,'fly',1,.66],[156,195,'fly',1],[195,H,'fly',1,.66],[H+20,H+90,'fly',1],[E_,Z,'fly',1]])
json.dump(dict(title='The Fly',kind='drawn',set='paper',fps=24,frames=N,floor=1300,size=[1920,1080],fade=[10,18],seed=3,boil=4,shake=[[H+2,9,8]],props=dict(fly=fly),actors=dict(guy=guy),cuts=[
 {'from':0,'cam':[[0,560,690,1650],[200,545,690,1630],[236,440,690,1600],[300,440,690,1600],[360,500,690,1610],[S,500,690,1600],[S+24,420,725,1500]]},
 {'from':c1,'cam':[[c1,175,850,640],[J,175,850,630],[J+22,188,856,500],[c2,186,854,510]]},
 {'from':c2,'cam':[[c2,470,715,1560],[U+12,520,682,1590],[T,510,684,1560],[E_,525,686,1580],[N,540,686,1600]]}]),open('shots/the_fly.json','w'),indent=1)
