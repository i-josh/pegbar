"""A dark arena under one lamp: a concrete floor, tiers of seats that go up into the black, a crowd that is only points of light, and haze in the beam.

Drawn on the GPU for any camera, so a high shot, a pan or a push-in all see the same place. A cut can change it with "arena": {...}:
  lamp  how bright the beam is      lampc  its colour      haze  mist in the air      crowd  how many lights show      size  how big and soft they are
  near  0..1 only a dark blur behind close work      seats  how much of the stands can be seen      floor  how bright the floor is      streak  metres of sideways smear in the crowd
  skids [[x0, z0, x1, z1, from frame], ...]      marks scraped into the floor"""
import math
import numpy as np, moderngl, skia
from .sculpt import gpu, QUAD, SS
from .body import V
DEF = dict(lamp=1., lampc=(.90, .98, 1.08), haze=1., crowd=1., size=1., near=0., seats=1., floor=1., streak=0., pool=(0, 0, 4.6), skids=(), air=(.0016, .0052, .0092), top=(0, 9.5, -.6), glow=0., tight=16.)
CAPS = 34
SET = '''#version 410
uniform vec3 eye; uniform mat3 R; uniform vec2 ctr; uniform float F,H,t; uniform float lamp,haze,nearb,seats,floorb,glow,tight; uniform vec3 lampc,air,top; uniform vec3 pool; uniform vec4 ca[34],cb[34]; uniform int nc; uniform vec4 sk[4]; uniform int ns; uniform vec3 sun; out vec4 o;
float hs(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*97.3); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); }
float fb(vec2 p){ float a=.5,s=0.; for(int i=0;i<6;i++){ s+=a*vn(p); p=mat2(1.62,1.18,-1.18,1.62)*p+3.1; a*=.5; } return s; }
float ridge(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*(1.-abs(2.*vn(p)-1.)); p=mat2(1.7,1.1,-1.1,1.7)*p+1.7; a*=.5; } return s; }
void main(){ vec2 s=gl_FragCoord.xy; s.y=H-s.y; vec3 v=vec3((s-ctr)/F,-1.); v.y=-v.y; vec3 d=normalize(v*R); vec3 c=vec3(0); float far=60.;
 /* floor */
 if(d.y<-1e-4){ float q=-eye.y/d.y; vec3 p=eye+d*q; float r=length(p.xz); if(r<13.5){ far=q; float px=q/F; vec2 u=p.xz; float n=fb(u*1.7+4.),m=fb(u*6.5),g=fb(u*24.),fine=1.-smoothstep(.002,.02,px); float alb=.30+.10*(n-.5)+.13*(m-.5)*fine+.30*(g-.5)*fine; float cr=smoothstep(.93,.985,ridge(u*.55+7.)); alb*=1.-.45*cr*fine; float sc=smoothstep(.62,.80,fb(vec2(u.x*2.2+u.y*.8,u.y*9.)*.8+19.)); alb+=.05*sc; alb*=1.-.22*smoothstep(.50,.74,fb(u*.9+40.));
   for(int i=0;i<ns;i++){ vec2 a=sk[i].xy,b=sk[i].zw,ba=b-a; float h=clamp(dot(u-a,ba)/max(1e-6,dot(ba,ba)),0.,1.); float w=length(u-a-ba*h); float e=smoothstep(.050,.028,w+.020*vn(u*70.))*smoothstep(0.,.05,h+.02)*(.55+.45*vn(vec2(h*26.,w*150.))); alb*=1.-.78*e; }
   float pr=length(p.xz-pool.xy)/pool.z; float L=exp(-pr*pr*1.35)*1.5+.012; float occ=1.; for(int i=0;i<nc;i++){ /* soft shadows straight down from a lamp of some width */
     vec3 a=ca[i].xyz,b=cb[i].xyz; vec2 ga=a.xz-sun.xz*(a.y/sun.y),gb=b.xz-sun.xz*(b.y/sun.y); vec2 ba=gb-ga; float h=clamp(dot(u-ga,ba)/max(1e-6,dot(ba,ba)),0.,1.); float w=length(u-ga-ba*h),y=mix(a.y,b.y,h),ra=mix(ca[i].w,cb[i].w,h),sf=.012+.095*y; occ*=1.-(.90/(1.+.55*y))*smoothstep(ra+sf,ra-sf*.8,w); }
   vec3 fl=alb*alb*3.0*lampc*L*floorb*lamp*mix(.10,1.,occ); fl+=alb*alb*air*2.6*mix(.4,1.,occ); float fre=pow(1.-max(0.,-d.y),5.); fl+=lampc*fre*L*.10*(.5+n)*floorb*lamp*occ; c=fl; } }
 /* stands: three rings going up and back, a dark face under each */
 if(far>50.){ vec3 p; float best=60.; vec3 st=vec3(0); float R0=14.; for(int k=0;k<4;k++){ float r0=R0+float(k)*4.2,y0=.0+float(k)*3.1; /* fascia: a cylinder band */
    float A=dot(d.xz,d.xz),B=dot(eye.xz,d.xz),C=dot(eye.xz,eye.xz)-r0*r0,D=B*B-A*C; if(D>0.){ float q=(-B+sqrt(D))/A; p=eye+d*q; if(q<best&&p.y>=y0-.2&&p.y<y0+1.15){ best=q; float a=atan(p.z,p.x); float e=(p.y-y0)/1.15; st=air*(.34+.55*smoothstep(.85,1.,e)+.12*vn(vec2(a*60.,e*3.)))*(1.+.4*sin(a*48.)*.2); } }
    float y1=y0+1.15,sl=(3.1-1.15+.9)/4.2; /* seats: a cone */ float ey=eye.y-y1+r0*sl; float ca_=A*sl*sl-d.y*d.y,cb_=B*sl*sl-ey*d.y,cc=dot(eye.xz,eye.xz)*sl*sl-ey*ey,cd=cb_*cb_-ca_*cc; if(cd>0.){ for(int j=0;j<2;j++){ float q=(-cb_+(j==0?-1.:1.)*sqrt(cd))/ca_; if(q>.5&&q<best){ p=eye+d*q; float r=length(p.xz); if(r>r0&&r<r0+4.2&&p.y>y1-.1){ best=q; float a=atan(p.z,p.x),w=(r-r0)/4.2; float row=.5+.5*sin(w*6.2831*7.); float ais=smoothstep(.985,1.,cos(a*22.)); st=air*(.20+.10*row+.16*vn(vec2(a*260.,w*22.)))*mix(1.,.45,ais); } } } }
    float pil=0.; }
   far=best<60.?best:60.; c=st*seats*(1.15-.02*far); float az=atan(d.z,d.x); float pil=smoothstep(.9965,.9985,cos((az+.16)*11.))*step(d.y,.42)*step(-.02,d.y); c=mix(c,air*.42*seats,pil*.8); }
 c=mix(c,air*.55,nearb*step(50.,far)*.75);
 /* the beam: light scattered on the way, thickest in the cone under the lamp */
 vec3 sum=vec3(0); float q1=min(far,26.); for(int i=0;i<18;i++){ float q=(float(i)+.5+hs(gl_FragCoord.xy)*.5)/18.*q1; vec3 p=eye+d*q; float h=max(0.,top.y-p.y); float w=.42+h*.27; vec2 dx=p.xz-top.xz; float a=exp(-dot(dx,dx)/(w*w)*1.6); float fall=1./(1.+h*h*.10); float mist=.55+.9*fb(vec2(p.x*.55+t*.05,p.y*.45-t*.04+p.z*.3)); sum+=lampc*a*fall*mist*mist*q1/18.*.044*vec3(.86,.98,1.10); sum+=air*(.008+.022*mist*smoothstep(3.2,0.,p.y))*q1/18.; }
 c+=sum*haze*lamp; vec3 w=top-eye; float g=max(0.,dot(normalize(w),d)); c+=lampc*lamp*(glow*pow(g,tight)*.55+.8*pow(g,tight*5.6)*glow+.05*pow(g,60.));
 c*=1.+.05*(hs(gl_FragCoord.xy+t)-.5); c=max(c-vec3(.0080,.0066,.0050),0.)*1.06; c=c/(1.+max(max(c.r,c.g),c.b)*.35); o=vec4(sqrt(max(c,0.)),1); }'''
PV = '''#version 410
in vec4 pos; in vec4 inf; uniform vec3 eye; uniform mat3 R; uniform vec2 ctr; uniform float F,t,sz,many; uniform vec2 full; out float br; out vec3 co; out float soft;
void main(){ vec3 q=R*(pos.xyz-eye); float z=-q.z; vec2 s=ctr*z+vec2(q.x,-q.y)*F; gl_Position=vec4(s.x/full.x*2.-z,z-s.y/full.y*2.,0.,z); float tw=.62+.38*sin(t*inf.y+inf.x*40.); tw*=step(.06,fract(inf.x*7.+floor(t*3.+inf.x*9.)*.137)); br=pos.w*tw; float px=F/z*.075*sz*(.55+1.0*inf.z); gl_PointSize=clamp(px,2.2,44.); br*=clamp(px/2.2,.35,1.); soft=smoothstep(4.,14.,px); co=mix(vec3(.86,.93,1.),vec3(1.,.93,.80),inf.w); if(inf.x>many||z<.5) gl_Position=vec4(2,2,2,1); }'''
PF = '''#version 410
in float br; in vec3 co; in float soft; uniform float gain; out vec4 o; void main(){ float r=length(gl_PointCoord*2.-1.); float a=mix(exp(-r*r*3.2),smoothstep(1.,.72,r)*(.55+.45*smoothstep(.2,.9,r)),soft); if(r>1.) discard; o=vec4(co*br*a*gain,0.); }'''
_a = {}
def crowd():
    r = np.random.RandomState(12); P = []
    for k in range(4):
        n = 9500; a = r.uniform(0, 2 * math.pi, n); w = np.floor(r.uniform(0, 5, n)) / 7 * .74 + .05; rr = 14 + k * 4.2 + w * 4.2; y = k * 3.1 + 1.15 + w * 2.85 + r.uniform(.25, .55, n); keep = (np.cos(a * 22) < .95) & (r.uniform(0, 1, n) < .35 + .65 * (np.sin(a * 9 + k * 2) * np.sin(a * 23 + k) > -.15)) & (r.uniform(0, 1, n) < (1., .8, .6, .35)[k]); P.append(np.stack([rr * np.cos(a), y, rr * np.sin(a), r.uniform(.25, 1., n) ** 1.6, r.uniform(0, 1, n), r.uniform(1.5, 7, n), r.uniform(0, 1, n) ** 3, (r.uniform(0, 1, n) > .85) * 1.], 1)[keep])
    return np.vstack(P).astype('f4')
BONES = [('hip', 'top', .14, .15), ('head', 'head', .10, .10)] + [(q + a, q + b, r0, r1) for q in 'RL' for a, b, r0, r1 in (('sh', 'el', .055, .045), ('el', 'wr', .045, .04), ('hp', 'kn', .10, .06), ('kn', 'an', .055, .04), ('an', 'to', .045, .045))]
def caps(S):
    J = dict(S['J']); out = []
    for q in 'RL': J[q + 'to'] = J[q + 'an'] + S['R'][q + 'foot'][0] * .13 - S['R'][q + 'foot'][1] * .05
    for a, b, r0, r1 in BONES: out.append(((*J[a], r0), (*(J[b] + (1e-3 if a == b else 0)), r1)))
    a, b = J['Ran'], J['Lan']; up = min(a[1], b[1]); out.append(((a[0], .02 + up, a[2], .13), (b[0], .02 + up, b[2], .13))); h = J['hip']; out.append(((h[0], .35, h[2], .20), (J['top'][0], .35, J['top'][2], .20)))
    return out
def draw(cam, t, bodies, light, **k):
    """The empty set for one frame as an image."""
    q = {**DEF, **k}; size = tuple(int(v) for v in cam.size); g = gpu(size); c = g['ctx']
    if 'set' not in _a: _a['set'] = c.program(vertex_shader=QUAD, fragment_shader=SET); _a['vs'] = c.vertex_array(_a['set'], []); _a['pt'] = c.program(vertex_shader=PV, fragment_shader=PF); _a['n'] = crowd(); _a['vb'] = c.vertex_array(_a['pt'], [(c.buffer(_a['n'].tobytes()), '4f 4f', 'pos', 'inf')])
    if _a.get('size') != size: _a['tex'] = c.texture(size, 4); _a['fb'] = c.framebuffer([_a['tex']]); _a['size'] = size
    def put(p, **kw):
        for n, v in kw.items():
            if n in p: p[n].value = v
    B = [b for S in bodies for b in caps(S)][:CAPS]; z0 = ((0., 0., 0., 0.),); sk = [tuple(map(float, w[:4])) for w in q['skids']][:4]; view = dict(eye=tuple(cam.pos), R=tuple(cam.R.T.ravel()), ctr=tuple(cam.c), F=cam.F, H=float(size[1]), t=t); sun = np.array(light['key'], float); sun[1] = max(sun[1], .8) * 1.35
    f = _a['fb']; f.use(); f.viewport = (0, 0, *size); f.scissor = None; c.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
    put(_a['set'], **view, lamp=q['lamp'], haze=q['haze'], nearb=q['near'], seats=q['seats'], floorb=q['floor'], glow=q['glow'], tight=q['tight'], lampc=tuple(q['lampc']), air=tuple(q['air']), top=tuple(map(float, q['top'])), pool=tuple(map(float, q['pool'])), ca=[tuple(map(float, b[0])) for b in B] + list(z0) * (CAPS - len(B)), cb=[tuple(map(float, b[1])) for b in B] + list(z0) * (CAPS - len(B)), nc=len(B), sk=sk + list(z0) * (4 - len(sk)), ns=len(sk), sun=tuple(sun / sun[1])); _a['vs'].render(moderngl.TRIANGLES, 3)
    if q['crowd'] > 0:
        c.enable(moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE); c.blend_func = moderngl.ONE, moderngl.ONE; n = 1 if not q['streak'] else 34
        for i in range(n): v = dict(view); v['ctr'] = (cam.c[0] + (i / max(1, n - 1) - .5) * q['streak'] * cam.F / 16, cam.c[1]) if n > 1 else tuple(cam.c); put(_a['pt'], **v, sz=q['size'], many=min(1., q['crowd'] * .40), full=tuple(map(float, size)), gain=(2.3 - .9 * q['near']) / n ** .55); _a['vb'].render(moderngl.POINTS)
        c.disable(moderngl.BLEND)
    a = np.frombuffer(f.read(components=4, alignment=1), 'u1').reshape(size[1], size[0], 4)[::-1].copy(); a[..., 3] = 255; return skia.Image.fromarray(a, skia.kRGBA_8888_ColorType)
