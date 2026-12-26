# writes art/slacker.draw:  python tools/slacker.py tools/slacker.src art/slacker.draw
# points were read off four close-ups; a letter says which one: A cap/eyes, B jaw/neck, C chest, D arms, I picture
import re,sys
Z=dict(A=(180,250,3.0748),B=(180,480,3.0748),C=(180,700,2.838),D=(180,930,2.838),I=(0,0,1),N=0)
def X(d):
    z='I'; o=[]
    for t in d.split():
        if t=='|': o.append('|'); continue
        if t[0] in Z: z=t[0]; t=t[1:]
        e='!' if t.endswith('!') else ''; x,y=map(float,t.rstrip('!').split(','))
        if z=='N': o.append(f'{285-.127*y+.992*x:.1f},{775+.992*y+.127*x:.1f}{e}'); continue
        a,b,k=Z[z]; o.append(f'{a+x/k:.1f},{b+y/k:.1f}{e}')
    return ' '.join(o)
import slacker_arms as arms; S=open(sys.argv[1]).read()
for k in ('HEAD','LOW','TOP'): S=S.replace('#'+k,'\n'.join(getattr(arms,k)))
O=[]
for L in S.split('\n'):
    h,sep,d=L.partition(' : ')
    def h_(t):
        return re.sub(r'@([ABCDIN])(-?[\d.]+),(-?[\d.]+)',lambda m:X(m[1]+m[2]+','+m[3]),t)
    O.append(h_(h)+(sep+X(d) if sep else ''))
open(sys.argv[2],'w').write('\n'.join(O))
