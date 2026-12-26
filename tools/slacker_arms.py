"""Slacker's free arm: sleeve drawn at seven angles, and one unbroken outline from upper arm to fingertips per hand."""
import math
import numpy as np
S0=np.array([285,775.]); PV=np.array([338,752.]); LIFT=.42; RAD=62
def N(L): return ' '.join('N'+t for t in L.split())
def lifted(phi):
    v=S0-PV; e=max(0,phi-20); q=math.radians(LIFT*e*e/(e+25)); return PV+np.array([v[0]*math.cos(q)-v[1]*math.sin(q),v[0]*math.sin(q)+v[1]*math.cos(q)])
AT=[7,30,55,80,105,130,155]
def lerp(phi,*v): return float(np.interp(phi,AT,v))
def sleeve(phi):
    f=math.radians(phi); a=np.array([-math.sin(f),math.cos(f)]); o=np.array([-math.cos(f),-math.sin(f)]); S=lifted(phi); q=lambda s,t: S+a*s+o*t
    L=lerp(phi,240,236,230,222,214,208,204); T=np.array([306,744.])+(S-S0)*np.array([.75,.95]); C=np.array([318,800.])+(S-S0)*.35
    pit=np.array([lerp(phi,301,293,287,285,285,286,288),lerp(phi,812,838,852,856,850,842,834)])
    top=lambda k: q(L*k,lerp(phi,*[(26,24,21,18,17,17,18),(35,32,28,24,22,22,23),(43,38,33,29,27,27,28)][[.12,.42,.78].index(k)]))
    ho=q(L*1.0,lerp(phi,46,41,36,32,30,30,31)); hi=q(L*lerp(phi,1.03,1.03,1.02,1.01,1.0,1.0,1.0),-lerp(phi,31,34,38,42,43,42,40)); hm=q(L*1.055,lerp(phi,6,4,0,-4,-5,-5,-4)); hm1=q(L*1.04,lerp(phi,28,24,19,14,13,13,14)); hm2=q(L*1.045,-lerp(phi,16,18,22,27,28,27,25))
    u1=q(L*.74,-lerp(phi,28,31,35,39,40,38,36)); u2=q(L*.42,-lerp(phi,20,26,33,38,39,37,33)); u3=q(L*.18,-lerp(phi,16,26,40,48,50,48,44))*.45+pit*.55
    cap=S*.55+q(L*.02,lerp(phi,24,24,22,18,16,15,14))*.45+o*lerp(phi,12,11,10,8,7,6,6)
    z=lerp(phi,1,.6,.25,0,0,0,0); cap=cap*(1-z)+np.array([273,760.])*z
    J=lambda *p: ' '.join(f'{x:.1f},{y:.1f}' for x,y in p)
    E=lambda *p: ' '.join((f'{x[0]:.1f},{x[1]:.1f}' if not isinstance(x,tuple) else f'{x[0][0]:.1f},{x[0][1]:.1f}!') for x in p)
    fold=lambda s0,t0,s1,t1,s2,t2: [q(L*s0,t0),q(L*s1,t1),q(L*s2,t2)]
    r=lerp(phi,0,.5,1,1,1,1,1)                                   # lifted cloth hangs from the shoulder and gathers at the pit
    mix=lambda A,B:[x*(1-r)+y*r for x,y in zip(A,B)]
    return dict(
     fill=E((T,),cap,top(.12),top(.42),top(.78),(ho,),hm1,hm,hm2,(hi,),u1,u2,u3,(pit,),(C,)),
     topl=J(T,cap,top(.12),top(.42),top(.78),ho), hem=J(ho,hm1,hm,hm2,hi), low=J(hi,u1,u2,u3,pit),
     seam=J(T+[3,5],(T+C)/2*.45+cap*.55+[4,10],(pit*.7+cap*.3)+[4,0],pit),
     cuff=J(q(L*.915,lerp(phi,44,39,33,29,27,27,28)),q(L*.955,5),q(L*.93,-lerp(phi,29,32,36,40,41,40,38))),
     f1=J(*mix(fold(.40,-2,.62,2,.86,-6),[pit+a*4+o*6,q(L*.24,-14),q(L*.40,2)])),
     f2=J(*mix(fold(.30,14,.40,18,.50,17),[pit+a*14+o*2,q(L*.36,-25),q(L*.60,-14)])),
     f3=J(*mix(fold(.72,-24,.80,-14,.88,-12),[q(L*.62,-34),q(L*.74,-20),q(L*.80,-6)])),
     dark=J(pit+[6,-8],q(L*.16,-lerp(phi,8,10,14,16,16,16,16)),q(L*.45,-lerp(phi,6,8,12,14,14,14,14)),q(L*.75,-lerp(phi,8,10,14,17,17,17,16)),q(L*1.06,-lerp(phi,10,12,16,20,20,20,18)),q(L*1.08,-60),q(L*.5,-62),pit+a*2-o*14),
     wedge=J(pit+[2,-4],q(L*.20,-lerp(phi,10,14,18,20,20,20,20)),q(L*.34,-lerp(phi,8,12,16,18,18,18,18)),q(L*.30,-lerp(phi,18,28,34,38,38,38,36)),pit+a*6),
     lite=J(q(L*.10,lerp(phi,22,20,17,14,13,13,14)),q(L*.42,lerp(phi,31,28,24,20,18,18,19)),q(L*.80,lerp(phi,38,34,29,25,23,23,24)),q(L*.80,lerp(phi,27,24,20,17,15,15,16)),q(L*.42,lerp(phi,20,18,15,12,11,11,12)),q(L*.12,lerp(phi,12,10,8,6,6,6,6))))
K={k:' | '.join(sleeve(p)[k] for p in AT) for k in sleeve(7)}
IN='17,205! 17.5,245 16,285 17,318 19.5,345 19,378 16.5,425 13.5,468 '; OUT=' -12.5,470 -16,430 -19.5,385 -20.5,345 -19,315 -20,295 -18.5,262 -17,205!'
back='13,494 16,512 22,528 33,541 42,553 45,563! 38,567 28,560 21,552! 22,570 24,588 22,602 16,607 12.5,599 11,577! 12,600 10,616 4,621 -1,615 -2,578! -2.5,602 -5.5,614 -11.5,615 -15,606 -14.5,577! -16,592 -18,601 -23.5,600 -26.5,590 -26,569 -25,545 -20.5,522 -14.5,497'
palm=' '.join((lambda e:(lambda x,y:f'{-float(x):g},{y}{e}')(*t.rstrip('!').split(',')))('!' if t.endswith('!') else '') for t in back.split()[::-1])
edge='11.5,494 14,514 17,536 17,558 14,580 11,598 6,612 0,618 -4,610 -3,592 -4,576! -9,574 -14,564 -14,548 -13,528 -13,510 -12.5,494'
fist='13.5,492 16,506 24,515 31,532 30,551 18,563 -2,566 -20,561 -29,546 -27,526 -18,508 -13.5,494'
def arm(x,cond,arm2='armN+foreN+handN+fingN',under=''):
    H=[('back',back),('edge',edge),('palm',palm),('fist',fist)]; o=[f'part skinN{x} skin {arm2} if={cond} ink=1.95{under}']
    for n,h in H: o.append(f'  shape if=hand:{n} : '+N(IN+h+OUT))
    dk={'back':'-30,205 -7,205 -7,300 -8,350 -6,430 -5,500 -12,530 -14,575 -17,612 -40,620 -40,400','edge':'-30,205 -7,205 -7,300 -8,350 -5,430 -4,500 -5,540 0,575 4,618 -30,630 -40,400','palm':'-30,205 -7,205 -7,300 -8,350 -6,430 -5,500 -11,520 -22,538 -18,560 -20,612 -60,620 -40,400','fist':'-30,205 -7,205 -7,300 -8,350 -6,430 -5,500 -13,520 -16,566 -40,575 -40,400'}
    for n in dk: o.append(f'  shade skinM if=hand:{n} : '+N(dk[n]))
    o+=['  shade skinD a=.42 : '+N('-30,275 -13,290 -14,340 -13,380 -10,430 -8,480 -14,490 -30,480'),
        '  shade skinD a=.55 : '+N('-30,200 30,200 30,262 14,268 -4,262 -30,268'),
        '  line 1.25 taper=.45 show=foreN:25,50,95 : '+N('17,311 10,316 4,324'),
        '  line 1.1 taper=.5 show=foreN:25,50,95 : '+N('-16,297 -11,303 -10,312 -13,320'),
        '  line 1.05 taper=.5 : '+N('8,380 4,388 2,398'),'  line 1.05 taper=.5 : '+N('9,402 5,411 3,422'),'  line 1.05 taper=.5 : '+N('7,426 4,434 3,442'),
        '  line 1.1 taper=.5 if=hand:back|fist : '+N('-13,489 -9,494 -8,500'),
        '  line 1.3 taper=.4 if=hand:back : '+N('11,577 10,566 8,558'),'  line 1.3 taper=.4 if=hand:back : '+N('-2,578 -2.5,566 -3,558'),'  line 1.3 taper=.4 if=hand:back : '+N('-14.5,577 -14,566 -13.5,559'),
        '  line 1.15 taper=.45 if=hand:back : '+N('21,552 15,546 11,536'),
        '  line 1.0 taper=.3 if=hand:back : '+N('14,599 18,598 20,601'),'  line 1.0 taper=.3 if=hand:back : '+N('1,612 5,611 7,614'),'  line 1.0 taper=.3 if=hand:back : '+N('-12,607 -8,606 -6.5,609'),
        '  line 1.3 taper=.4 if=hand:palm : '+N('-11,577 -10,571 -9.5,567'),'  line 1.3 taper=.4 if=hand:palm : '+N('2,578 2,572 2,567'),'  line 1.3 taper=.4 if=hand:palm : '+N('14.5,577 14,571 13.5,567'),
        '  line 1.35 taper=.35 if=hand:palm : '+N('-17,551 -8,546 -2,533 -2,517'),'  line 1.15 taper=.4 if=hand:palm : '+N('-10,560 2,556 14,551 21,543'),
        '  line 1.0 taper=.4 if=hand:palm : '+N('-10,502 0,505 10,502'),
        '  line 1.5 taper=.25 if=hand:edge : '+N('13,512 8,524 3,540 -1,556 -5,570'),'  line 1.4 taper=.3 if=hand:edge : '+N('-5,570 -4,576 1,574 5,562 9,548'),
        '  line 1.15 taper=.4 if=hand:edge : '+N('10,566 7,582 3,596'),'  line 1.0 taper=.3 if=hand:edge : '+N('-2,566 0,561 3,563'),
        '  line 1.45 taper=.3 if=hand:fist : '+N('16,563 13,551 14,542'),'  line 1.45 taper=.3 if=hand:fist : '+N('0,566 -2,552 0,543'),'  line 1.45 taper=.3 if=hand:fist : '+N('-14,564 -15,551 -13,542'),
        '  line 1.6 taper=.3 if=hand:fist : '+N('24,522 13,527 5,536 9,546 22,543')]
    return o
def cloth(x,cond,under=''):
    A='key=armN at='+';'.join(map(str,AT)); k=lambda n:' : '+K[n]
    return [f'part sleeveN{x} brown spine if={cond} ink=0{under}',f'  shape {A}{k("fill")}',f'  shade brownL a=.45 {A}{k("lite")}',f'  shade brownD {A}{k("dark")}',f'  shade brownD a=.75 {A}{k("wedge")}',
     f'  line 2.25 taper=.03 {A}{k("topl")}',f'  line 2.1 taper=.03 {A}{k("hem")}',f'  line 2.25 taper=.03 {A}{k("low")}',f'  line 1.15 taper=.35 {A}{k("seam")}',f'  line 1.2 taper=.15 clip=1 {A}{k("cuff")}',f'  line 1.4 taper=.45 clip=1 {A}{k("f1")}',f'  line 1.3 taper=.45 clip=1 {A}{k("f2")}',f'  line 1.15 taper=.5 clip=1 {A}{k("f3")}']
HEAD=[f'bone fingN handN @N0,560 @N0,614',f'girdle armN {PV[0]:g},{PV[1]:g} {LIFT} {RAD}','elbow foreN 7 .15','elbow handN 1.5 .22','elbow fingN 0 .5','roll foreN hand 0:back 55:edge 120:palm','follow handN .30 .62 1.5','follow fingN .24 .66 1.9']
LOW=arm('x','arms:free|front',under=' under=hoodN')+cloth('x','arms:free|front',' under=hoodN')
def over(x,cond):
    """The forearm by itself, in front of the sleeve: its outline is open at the crease of the elbow."""
    o=[]; tail=lambda t,lo:' '.join(q for q in t.split() if float(q.rstrip('!').split(',')[1])>=lo)
    for l in arm(x,cond,'foreN+handN+fingN'):
        if l.startswith('part'): o.append(l.replace('ink=1.95','ink=0'))
        elif 'show=foreN' in l or 'skinD a=.55' in l: pass
        else: o.append(l)
    H=dict(back=back,edge=edge,palm=palm,fist=fist); I2=tail(IN,345); O2=' '+tail(OUT.replace('-17,205!',''),345); k=1
    for n,h in H.items(): o[k]=f'  shape if=hand:{n} : '+N('17,322! '+I2+' '+h+O2+' -19,326!'); k+=1
    return o+[f'  line 1.95 taper=.015 if=hand:{n} : '+N('16,330 '+I2+' '+h+O2+' -20.3,338') for n,h in H.items()]
TOP=over('z','arms:front')+arm('y','arms:up',under=' under=hoodN')+cloth('y','arms:up',' under=hoodN')
