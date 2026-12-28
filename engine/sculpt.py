"""One continuous sculpted body, drawn as cel animation. Runs on the GPU.

A fighter is a list of soft forms (muscles, clothes, tufts of hair) that melt into each other where the body does: shoulder into chest,
thigh into hip. Each frame the renderer looks along every ray, and works like a clean-up artist:
  shade  two flat tones, split by a simplified version of the form, so shadows are big designed shapes and not every bump
  ink    a line wherever one form passes in front of another, meets it in a crease, or changes material; it swells on outer and shaded
         edges and dies away where the two forms join, as a pen does
  dress  costume, wraps, fold lines and the face are flat drawings (skia) wrapped on the form, so they can never slide or flicker
Forms:  cone (round cone a->b, may be flattened), tuft (a bent tapering lock), drum (belts, cuffs, collars). Loose cloth comes as meshes."""
import math
import numpy as np, moderngl, skia
SS = 2; MAXP = 640; MAXG = 112; ROW = 640; TEX = 1024; REL = 768
COMMON = '''#version 410
uniform sampler2D P; uniform int NG; uniform vec3 eye; uniform mat3 R; uniform vec2 ctr; uniform float F; uniform float H; uniform vec3 sun; uniform sampler2DArray art; uniform sampler2DArray rel; uniform vec4 rip[4]; uniform vec4 rip2[4]; uniform int nrip;
vec4 pr(int i,int j){return texelFetch(P,ivec2(i,j),0);}
vec4 gr(int i,int j){return texelFetch(P,ivec2(i,8+j),0);}
float dot2(vec3 v){return dot(v,v);}
float smin(float a,float b,float k){ if(k<1e-5) return min(a,b); float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float cone(vec3 p,vec3 a,vec3 b,float r1,float r2){ vec3 ba=b-a; float l2=dot(ba,ba),rr=r1-r2,a2=l2-rr*rr,il2=1./l2; vec3 pa=p-a; float y=dot(pa,ba),z=y-l2,x2=dot2(pa*l2-ba*y),y2=y*y*l2,z2=z*z*l2,k=sign(rr)*rr*rr*x2;
 if(sign(z)*a2*z2>k) return sqrt(x2+z2)*il2-r2; if(sign(y)*a2*y2<k) return sqrt(x2+y2)*il2-r1; return (sqrt(x2*a2*il2)+y*rr)*il2-r1; }
vec2 bez(vec3 pos,vec3 A,vec3 B,vec3 C){ vec3 a=B-A,b=A-2.*B+C,c=a*2.,d=A-pos; float kk=1./dot(b,b),kx=kk*dot(a,b),ky=kk*(2.*dot(a,a)+dot(d,b))/3.,kz=kk*dot(d,a),p=ky-kx*kx,p3=p*p*p,q=kx*(2.*kx*kx-3.*ky)+kz,h=q*q+4.*p3;
 if(h>=0.){ h=sqrt(h); vec2 x=(vec2(h,-h)-q)/2.,uv=sign(x)*pow(abs(x),vec2(1./3.)); float t=clamp(uv.x+uv.y-kx,0.,1.); return vec2(length(d+(c+b*t)*t),t); }
 float z=sqrt(-p),v=acos(clamp(q/(p*z*2.),-1.,1.))/3.,m=cos(v),n=sin(v)*1.732050808; vec2 t=clamp(vec2(m+m,-n-m)*z-kx,0.,1.); float e=dot2(d+(c+b*t.x)*t.x),f=dot2(d+(c+b*t.y)*t.y); return e<f?vec2(sqrt(e),t.x):vec2(sqrt(f),t.y); }
float prim(int i,vec3 p){ vec4 A=pr(i,0),B=pr(i,1),S=pr(i,2),T=pr(i,3),C=pr(i,4);
 if(T.x<.5){ if(S.w<.999){ p+=S.xyz*dot(p-A.xyz,S.xyz)*(1./S.w-1.); return cone(p,A.xyz,B.xyz,A.w,B.w)*S.w; } return cone(p,A.xyz,B.xyz,A.w,B.w); }
 if(T.x<1.5){ vec3 q=p; if(S.w<.999) q+=S.xyz*dot(p-A.xyz,S.xyz)*(1./S.w-1.); vec2 d=bez(q,A.xyz,C.xyz,B.xyz); float t=d.y; return (d.x-A.w*(1.-pow(t,T.z))*mix(T.w,1.,smoothstep(0.,.45,t)))*S.w*.8; }
 vec3 d=p-A.xyz; float y=dot(d,B.xyz),x=dot(d,S.xyz),z=dot(d,C.xyz),fl=1.+T.z*y/A.w; float a=B.w*fl,b=S.w*fl,m=min(a,b); float q=(length(vec2(x/a,z/b))-1.)*m,ro=C.w; vec2 w=vec2(q+ro,abs(y)-A.w+ro); return (length(max(w,0.))-ro+min(max(w.x,w.y),0.))*.8; }
/* where p lies on a group: x round it (0..1, .5 in front), y along it */
vec2 uvof(int g,vec3 p){ vec4 o=gr(g,3),t=gr(g,4),a=gr(g,5); if(gr(g,1).x<.5){ vec3 d=p-o.xyz; float L=length(t.xyz); vec3 T=t.xyz/L,B=cross(T,a.xyz); return vec2(atan(dot(d,B),dot(d,a.xyz))/6.2831853+.5,(dot(d,T)/L-t.w)/(a.w-t.w)); }
 vec4 u=gr(g,6),v=gr(g,7),w=gr(g,8); if(gr(g,1).x>1.5){ vec3 d=(p-o.xyz)/o.w; return vec2(dot(d,v.xyz)*.5+.5,.5-(dot(d,u.xyz)-t.w)*.5); }
 float h0=dot(p-o.xyz,t.xyz),h1=dot(p-a.xyz,u.xyz)+t.w,s=clamp((mix(h0,h1,.5)-.02)/.30,0.,1.); s=s*s*(3.-2.*s); vec3 c=mix(o.xyz+t.xyz*h0,a.xyz+u.xyz*(h1-t.w),s),fw=normalize(mix(v.xyz,w.xyz,s)),up=normalize(mix(t.xyz,u.xyz,s)),lf=cross(up,fw)*o.w; vec3 d=p-c; return vec2(atan(dot(d,lf)/gr(g,2).x,dot(d,fw)/gr(g,2).y)/6.2831853+.5,(mix(h0,h1,s)-gr(g,2).z)/(gr(g,2).w-gr(g,2).z)); }
float ruck(int g,vec3 p){ vec4 f=gr(g,9); if(f.x<1e-5) return 0.; vec2 u=uvof(g,p); float y=u.y,a=u.x*6.2831853; vec4 m=gr(g,10); float w=exp(-pow((y-m.x)/m.y,2.))*mix(1.,smoothstep(-.2,.9,cos(a-3.14159-m.z)),.85); float s=sin(6.2831853*(y*f.y+f.z*sin(a+m.w)+.13*sin(a*3.+m.w*2.))); return f.x*w*(1.-pow(abs(s),.7)*1.6); }
/* relief: anatomy and folds carved into a form from a height map wrapped on it; ripples run out through flesh and cloth from a blow */
float relief(int g,vec3 p){ float h=0.; vec4 q=gr(g,18); if(q.x>-.5){ vec2 u=uvof(g,p); if(u.y>0.&&u.y<1.){ float w=smoothstep(0.,.03,u.y)*smoothstep(1.,.97,u.y); if(gr(g,1).x>1.5){ vec3 d=normalize(p-gr(g,3).xyz); w*=smoothstep(-.10,.35,dot(d,cross(gr(g,6).xyz,gr(g,7).xyz)*gr(g,15).w)); } h=textureLod(rel,vec3(u,q.x),0.).r*q.y*w; } }
 for(int i=0;i<nrip;i++){ if(rip2[i].w>-.5&&(g<int(rip2[i].w)/1024||g>=int(rip2[i].w)%1024)) continue; /* first form of this body * 1024 + first form after it */ float d=length(p-rip[i].xyz); float f=rip[i].w; if(d<f+rip2[i].y) h+=rip2[i].x*sin(6.2831853*(d-f)/rip2[i].y)*smoothstep(f+rip2[i].y,f-rip2[i].y*.3,d)*exp(-d/rip2[i].z); }
 return h; }
float D[112]; int act[112]; int na=0;
/* only the forms this ray can touch */
void aim(vec3 o,vec3 d,float w,float len){ na=0; for(int g=0;g<NG;g++){ vec4 s=gr(g,0); vec3 q=s.xyz-o; float t=clamp(dot(q,d),0.,len); D[g]=1e3; if(length(q-d*t)<s.w+.065+w*t) act[na++]=g; } }
float map(vec3 p,bool fine,out int gi){ float best=1e9; gi=-1;
 for(int a=0;a<na;a++){ int g=act[a]; vec4 b=gr(g,1),s=gr(g,0); float bs=length(p-s.xyz)-s.w; if(bs>max(best,0.)+.06){ D[g]=bs+.03; continue; }
  int st=int(b.y),n=int(b.z),pa=int(b.w); float d=1e9; for(int i=st;i<st+n;i++){ vec4 q=pr(i,5); float k=pr(i,3).y; if(length(p-q.xyz)-q.w>d+k) continue; float e=prim(i,p); d=smin(d,e,k); }
  if(fine&&d<.05){ d-=ruck(g,p); if(d<.03) d-=relief(g,p); }
  float raw=d; vec4 j=gr(g,11); if(pa>=0){ float k=j.w*(1.-smoothstep(gr(g,12).x,gr(g,12).y,length(p-j.xyz))); float q=D[pa]; if(d<q||best>1e8) { if(d<best) gi=g; } D[g]=d; float e=smin(q,d,k); if(d<q&&d<best) gi=g; best=min(best,e); }
  else { D[g]=d; if(d<best){ best=d; gi=g; } } }
 return best; }
float mapd(vec3 p,bool f){ int g; return map(p,f,g); }
vec3 grad(vec3 p,float e,bool f){ const vec2 k=vec2(1,-1); return normalize(k.xyy*mapd(p+k.xyy*e,f)+k.yyx*mapd(p+k.yyx*e,f)+k.yxy*mapd(p+k.yxy*e,f)+k.xxx*mapd(p+k.xxx*e,f)); }
'''
LOCK = '''
/* which lock of hair this is, and how far along it: neighbours are parted by a pen line that starts thin at the root and swells to the split */
vec2 lock(int g,vec3 p){ if(gr(g,12).w<.5) return vec2(0,1); vec4 b=gr(g,1); int st=int(b.y),n=int(b.z); float m=1e9; vec2 o=vec2(0,1); for(int i=st;i<st+n;i++){ vec4 L=pr(i,7); if(L.y<.5) continue; float d=prim(i,p); if(d<m){ m=d; vec4 A=pr(i,0),B=pr(i,1),C=pr(i,4); vec3 e=B.xyz-A.xyz; float t=pr(i,3).x>.5?bez(p,A.xyz,C.xyz,B.xyz).y:clamp(dot(p-A.xyz,e)/dot(e,e),0.,1.); o=vec2(mix(L.z,L.w,t),L.y); } } return vec2(max(smoothstep(.10,.62,o.x),.004),o.y/255.); }
'''
QUAD = '#version 410\nvoid main(){ vec2 p=vec2((gl_VertexID&1)*4-1,(gl_VertexID&2)*2-1); gl_Position=vec4(p,0,1); }'
BODY = COMMON + LOCK + '''
uniform vec4 lens; uniform vec3 hd[3]; uniform vec2 span; uniform sampler2D ahead;
layout(location=0) out vec4 col; layout(location=1) out vec4 tag; layout(location=2) out vec4 geo; layout(location=3) out vec4 aux;
void main(){ aux=vec4(0); vec2 s=gl_FragCoord.xy/lens.x; s.y=H-s.y; vec3 v=vec3((s-ctr)/F,-1.); v.y=-v.y; vec3 dir=normalize(v*R); float t=texelFetch(ahead,ivec2(gl_FragCoord.xy)/16,0).x; int g=-1; float d; bool hit=false; if(t>span.y) discard; aim(eye,dir,0.,1e3); if(na==0) discard;
 float bd=1e9,bt=t,b2=1e9,t2=0.,pd=1e9,pt=t; for(int i=0;i<150;i++){ d=map(eye+dir*t,true,g); if(d<.00035){hit=true;break;} if(d/t<bd){ bd=d/t; bt=t; } if(d>pd&&pd/pt<b2){ b2=pd/pt; t2=pt; } pd=d; pt=t; t+=d*.86; if(t>span.y) break; } if(!hit&&d<.0009&&t<=span.y) hit=true;
 if(!hit){ /* a near miss knows how far it missed by: the outline is placed between pixels, so it never steps */
  float off=(bd-.00035/bt)*F*lens.x; if(off>2.) discard; vec3 c=grad(eye+dir*bt,.0016,true)*transpose(R); col=vec4(0); tag=vec4(0); geo=vec4(-normalize(c.xy+1e-6)*max(off,0.),1.,0.); gl_FragDepth=.99999; return; }
 float o2=(b2-.00035/max(t2,.1))*F*lens.x; if(o2<2.&&t-t2>.010){ vec3 c=grad(eye+dir*t2,.0016,true)*transpose(R); aux=vec4(-normalize(c.xy+1e-6)*max(o2,0.),t2/length(v),1.); }     /* the ray grazed something nearer: its outline lies here, over this surface */
 vec3 p=eye+dir*t; float z=t*dot(dir,-R[2]*1.); z=t*(-1.)/length(v)*-1.; map(p,true,g); vec3 n=grad(p,.0016,true); vec4 m=gr(g,13); vec3 ns=grad(p,m.x,false);
 int kind=int(gr(g,1).x+.5); if(kind==2){ vec4 o=gr(g,3); ns=normalize(mix(ns,normalize(p-(o.xyz-gr(g,6).xyz*o.w*.35)),.55)); }
 float li=dot(ns,kind==2?normalize(sun*.8-dir*1.1):sun)-m.y; bool sh=li<0.;
 if(!sh&&m.w>0.){ aim(p+n*.012,sun,0.,m.w); float q=kind==2?.022:.040; for(int i=0;i<30;i++){ float e=mapd(p+n*.012+sun*q,false); if(e<.0015){ sh=true; break; } q+=max(e*.8,.004); if(q>m.w) break; } }
 vec4 A=gr(g,14),B=gr(g,15); int lay=int(A.w); vec3 a=A.rgb,b=B.rgb;
 if(lay>=0){ vec2 u=uvof(g,p); float per=gr(g,13).z; float lod=max(0.,log2(1024./max(1.,per*F*lens.x/t))-.3); bool on=true; if(kind==2) on=dot(n,gr(g,7).xyz*0.+cross(gr(g,6).xyz,gr(g,7).xyz)*B.w)>-.05; if(u.y>=0.&&u.y<=1.&&on){ vec4 q=textureLod(art,vec3(u,lay),lod),w=textureLod(art,vec3(u,lay+1),lod); a=a*(1.-q.a)+q.rgb; b=b*(1.-w.a)+w.rgb; } }
 if(kind!=2&&B.w>0.){ vec3 q=normalize(p-hd[0]); float e=dot(ns,normalize(sun-dir+hd[2]*.35+hd[1]*.0001)); if(!sh&&e>.968&&dot(q,hd[2])>.05) a=pr(int(B.w)-1,6).rgb; }
 col=vec4(sh?b:a,1); vec2 lk=lock(g,p); tag=vec4(lk.x,pr(g,7).x/255.,gr(g,12).z,lk.y); geo=vec4(n*transpose(R),z); gl_FragDepth=z/60.; }
'''
PAINT = COMMON + LOCK + """
/* Painted light: one hard lamp overhead, a cold light from behind, bounce off the floor; big soft planes with a brush's edge between them */
uniform vec4 lens; uniform vec2 span; uniform sampler2D ahead; uniform vec3 kcol,sky,gnd,r1,r2,c1,c2; uniform float brush;
layout(location=0) out vec4 col; layout(location=1) out vec4 tag; layout(location=2) out vec4 geo; layout(location=3) out vec4 aux;
float hs(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); }
float soft(vec3 p,vec3 l,float far,float k){ aim(p,l,.05,far); float res=1.,t=.007+.010*hs(gl_FragCoord.xy*.37); for(int i=0;i<26;i++){ float h=mapd(p+l*t,false); res=min(res,.5+.5*k*h/t); if(res<0.||t>far) break; t+=clamp(h,.008,.07); } res=max(res,0.); return res*res*(3.-2.*res); }
void main(){ aux=vec4(0); vec2 s=gl_FragCoord.xy/lens.x; s.y=H-s.y; vec3 v=vec3((s-ctr)/F,-1.); v.y=-v.y; vec3 dir=normalize(v*R); float t=texelFetch(ahead,ivec2(gl_FragCoord.xy)/16,0).x; int g=-1; float d; bool hit=false; if(t>span.y) discard; aim(eye,dir,0.,1e3); if(na==0) discard;
 float bd=1e9,bt=t,b2=1e9,t2=0.,pd=1e9,pt=t; for(int i=0;i<150;i++){ d=map(eye+dir*t,true,g); if(d<.00035){hit=true;break;} if(d/t<bd){ bd=d/t; bt=t; } if(d>pd&&pd/pt<b2){ b2=pd/pt; t2=pt; } pd=d; pt=t; t+=d*.80; if(t>span.y) break; } if(!hit&&d<.0012&&t<=span.y) hit=true;
 if(!hit){ float off=(bd-.00035/bt)*F*lens.x; if(off>2.) discard; vec3 c=grad(eye+dir*bt,.0016,true)*transpose(R); col=vec4(0); tag=vec4(0); geo=vec4(-normalize(c.xy+1e-6)*max(off,0.),1.,0.); gl_FragDepth=.99999; return; }
 float o2=(b2-.00035/max(t2,.1))*F*lens.x; if(o2<2.&&t-t2>.010){ vec3 c=grad(eye+dir*t2,.0016,true)*transpose(R); aux=vec4(-normalize(c.xy+1e-6)*max(o2,0.),t2/length(v),1.); }
 vec3 p=eye+dir*t; float z=t/length(v); map(p,true,g); vec3 n=grad(p,max(.0011,.45*t/F),true),ns=grad(p,.012,false); vec4 M=gr(g,19); /* spec, gloss, warmth under the skin, cloth sheen */
 vec4 A=gr(g,14); int lay=int(A.w); vec3 al=A.rgb; int kind=int(gr(g,1).x+.5); vec2 u=uvof(g,p); float per=gr(g,13).z,cav=0.;
 if(gr(g,18).x>-.5&&u.y>0.&&u.y<1.){ bool on=kind!=2||dot(ns,cross(gr(g,6).xyz,gr(g,7).xyz)*gr(g,15).w)>0.; if(on) cav=textureLod(rel,vec3(u,gr(g,18).x),0.).g*gr(g,18).y; }
 if(lay>=0){ float lod=max(0.,log2(1024./max(1.,per*F*lens.x/t))-.3); float on=kind==2?smoothstep(-.05,.12,dot(ns,cross(gr(g,6).xyz,gr(g,7).xyz)*gr(g,15).w)):1.; if(u.y>=0.&&u.y<=1.){ vec4 q=textureLod(art,vec3(u,lay),lod)*on; al=al*(1.-q.a)+q.rgb; } }
 al=al*al;                                                                         /* light adds up in linear */
 vec2 bu=kind==2?u*vec2(26,26):vec2(u.x*per*90.,u.y*18.); float st=vn(bu*vec2(1.,.45)+float(g)*7.)*.6+vn(bu*vec2(2.3,.9)+float(g)*3.)*.4-.5;       /* brush marks lie along the form and travel with it */
 vec3 V=-dir; n=normalize(mix(n,ns,.12)); { float a=vn(bu*vec2(1.6,.35)+31.)-.5,b=vn(bu*vec2(1.6,.35)+57.)-.5; n=normalize(n+(normalize(cross(n,vec3(.3,.9,.2)))*a+vec3(0,b,0))*.34*brush); } float ao=1.; { aim(p+n*.05,n,.10,.10); float q=0.; q+=max(0.,.010-mapd(p+n*.010,false))*26.; q+=max(0.,.028-mapd(p+n*.028,false))*11.; q+=max(0.,.060-mapd(p+n*.060,false))*5.; q+=max(0.,.115-mapd(p+n*.115,false))*2.4; ao=clamp(1.-q*.75,.12,1.); }
 float dl=dot(n,sun),sh=dl>-.25?soft(p+ns*.012,sun,.9,kind==2?4.:8.):0.; float w=clamp((dl+.22)/1.22,0.,1.)*mix(sh,1.,kind==2?.38:.05); w=w+st*brush*.26*(1.-w*.4); float b=w*5.; float wb=(floor(b)+smoothstep(.22,.78,fract(b)))/5.; w=clamp(mix(w,wb,.45),0.,1.3); w=w*w*(1.75-.75*w);
 float hemi=.5+.5*n.y; vec3 amb=mix(gnd,sky,hemi)*ao*(1.+st*brush*.5); float fr=1.-max(0.,dot(n,V));
 vec3 c=al*(amb+kcol*w*mix(.55,1.,ao)); c+=al*vec3(1.,.22,.08)*M.z*exp(-pow((w-.26)/.17,2.))*length(kcol)*.42*ao;                  /* blood under the skin at the edge of the light */
 c*=1.-clamp(cav,0.,1.)*.62; c+=al*clamp(-cav,0.,1.)*kcol*w*.35;
 vec3 hf=normalize(sun+V); float sp=pow(max(0.,dot(n,hf)),M.y)*M.x; sp=smoothstep(.12,.85,sp+st*brush*.12)*M.x*.5+sp*.5; c+=kcol*sp*(.25+.75*sh)*ao*mix(vec3(1.),sqrt(al)*1.4,.45);
 c+=mix(al,vec3(.12,.15,.20),.5)*M.w*pow(fr,3.)*(sky+kcol*.25)*ao;
 for(int i=0;i<2;i++){ vec3 l=i==0?r1:r2,q=i==0?c1:c2; float e=max(0.,dot(n,l)),f=pow(fr,3.4)*(.8+1.1*vn(bu*.35+float(i)*9.)); float a=smoothstep(.17,.42,e*f+st*brush*.07); if(a>.01){ float o=soft(p+ns*.014,l,.6,8.); c+=q*a*o*(.4+.6*ao)*mix(vec3(1.),.35+al*2.2,.45); } }
 float lu=dot(c,vec3(.3,.55,.15)); c=mix(c,lu*vec3(1.10,.98,.88),smoothstep(.10,.80,lu)*.26); c=mix(c,lu*vec3(.80,.95,1.25),(1.-smoothstep(0.,.05,lu))*.35); c=c/(1.+max(max(c.r,c.g),c.b)*.28); col=vec4(sqrt(clamp(c,0.,1.)),1); vec2 lk=lock(g,p); tag=vec4(lk.x,pr(g,7).x/255.,gr(g,12).z,lk.y); geo=vec4(n*transpose(R),z); gl_FragDepth=z/60.; }
"""
DAB = """#version 410
/* lays the picture down in flat dabs that keep their edges, the way a loaded brush does (a Kuwahara filter) */
uniform sampler2D col; uniform float rad; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec4 c0=texelFetch(col,p,0); if(c0.a<.5||rad<1.){ o=c0; return; } int r=int(rad); vec3 num=vec3(0); float den=0.;
 for(int k=0;k<8;k++){ float a=float(k)*.7853982; vec2 d=vec2(cos(a),sin(a)),e=vec2(-d.y,d.x); vec3 m=vec3(0),q=vec3(0); float w=0.; for(int i=0;i<=r;i+=(r>5?2:1)) for(int j=-i;j<=i;j+=(r>5?2:1)){ if(abs(float(j))>float(i)*.42+.6) continue; vec4 c=texelFetch(col,p+ivec2(d*float(i)+e*float(j)),0); if(c.a<.5) continue; m+=c.rgb; q+=c.rgb*c.rgb; w+=1.; } if(w<2.) continue; m/=w; q=abs(q/w-m*m); float s=1./(1.+pow(900.*(q.r+q.g+q.b),4.)); num+=m*s; den+=s; }
 o=den>1e-6?vec4(num/den,1):c0; }"""
SCOUT = COMMON + '''
uniform vec4 lens; uniform vec2 span; out vec4 o;
void main(){ vec2 s=gl_FragCoord.xy*16./lens.x; s.y=H-s.y; vec3 v=vec3((s-ctr)/F,-1.); v.y=-v.y; vec3 dir=normalize(v*R); float w=13./lens.x/F,t=span.x; aim(eye,dir,w,1e3); if(na==0){ o=vec4(1e6); return; }
 for(int i=0;i<60;i++){ float d=mapd(eye+dir*t,false)-.012-w*t; if(d<.002) break; t+=d*.8; if(t>span.y){ o=vec4(1e6); return; } } o=vec4(t); }'''
MESHV = '''#version 410
in vec3 pos; in vec3 nrm; in vec2 uv; out vec2 st; uniform vec3 eye; uniform mat3 R; uniform vec2 ctr; uniform float F; uniform vec2 size; out vec3 w; out vec3 n; out float z;
void main(){ vec3 q=R*(pos-eye); z=-q.z; w=pos; n=nrm; st=uv; vec2 s=ctr*z+vec2(q.x,-q.y)*F; gl_Position=vec4(s.x/size.x*2.-z,z-s.y/size.y*2.,0.,z); if(z<.1) gl_Position=vec4(2,2,2,1); }'''
MESHF = '''#version 410
in vec3 w; in vec3 n; in float z; in vec2 st; uniform vec4 fold[16]; uniform vec4 fold2[16]; uniform int nf; uniform vec3 ink; uniform vec3 trim; uniform vec4 band; uniform vec2 real; uniform vec3 eye; uniform mat3 R; uniform vec3 sun; uniform vec3 c0,c1,d0,d1; uniform float id; uniform float thr;
layout(location=0) out vec4 col; layout(location=1) out vec4 tag; layout(location=2) out vec4 geo; layout(location=3) out vec4 aux;
void main(){ aux=vec4(0); vec3 N=normalize(n); bool f=dot(N,eye-w)>0.; if(!f) N=-N; bool sh=dot(N,sun)<thr; float li=0.;
 /* a fold is a tapering pen line with a wedge of shadow on its far side: from the gather down, or from the hem up */
 for(int i=0;i<nf;i++){ vec4 a=fold[i],b=fold2[i]; float t=(st.y-a.y)/(a.z-a.y); if(t<0.||t>1.) continue; float x=(st.x-(a.x+a.w*t+b.w*sin(t*3.14159)))*real.x,k=1.-t; float wl=b.x*pow(max(k,0.),.7)*smoothstep(0.,.06,t+.03),wd=b.y*sin(3.14159*pow(clamp(t,0.,1.),.65)); if(abs(x)<wl) li=1.; if(x*b.z>0.&&abs(x)<wd) sh=true; }
 float e=min(min(st.x,1.-st.x)*real.x,(1.-st.y)*real.y); col=vec4(f?(sh?c1:c0):(sh?d1:d0),1); if(band.x>0.&&f){ if(e<band.x) col.rgb=sh?trim*vec3(.62,.62,.76):trim; if(abs(e-band.x)<band.y) li=1.; } if(li>.5) col.rgb=ink; tag=vec4(0,(id+(f?0.:1.))/255.,1,1); geo=vec4(R*N,z); gl_FragDepth=z/60.; }'''
EDGE = '''#version 410
uniform sampler2D tag,geo,aux; uniform float W; uniform vec2 lit; uniform float clock; out vec4 o;
float Z(ivec2 p){ vec4 g=texelFetch(geo,p,0); return g.w<=0.?50.:g.w; }
void main(){ ivec2 p=ivec2(gl_FragCoord.xy),mx=textureSize(geo,0)-1; p=clamp(p,ivec2(2),mx-2); float z=Z(p); float w=0.; bool known=false; vec4 t=texelFetch(tag,p,0); vec3 n=texelFetch(geo,p,0).xyz; float near=z; vec2 dirn=vec2(0);
 vec4 ax=texelFetch(aux,p,0); bool own=ax.w>.5&&z<49.; if(own){ float j=z-ax.z; near=ax.z; w=max(w,.34*smoothstep(.007,.012,j)+.62*smoothstep(.010,.055,j)); dirn-=ax.xy; }
 for(int i=0;i<4;i++){ ivec2 d=i==0?ivec2(1,0):i==1?ivec2(0,1):i==2?ivec2(1,1):ivec2(1,-1); float a=Z(p-d),b=Z(p+d); bool bg=(a>49.||b>49.||z>49.); float mn=min(min(a,b),z); near=min(near,mn);
  if(bg&&mn<49.){ if(z<49.&&(a>49.?texelFetch(geo,p-d,0).z:texelFetch(geo,p+d,0).z)>.5){ known=true; continue; } w=max(w,1.22); dirn+=(a>b?-1.:1.)*vec2(d); continue; } if(bg) continue; if(own||texelFetch(aux,p-d,0).w>.5||texelFetch(aux,p+d,0).w>.5) continue;
  float j=abs(a+b-2.*z); float s=smoothstep(.010,.055,j); w=max(w,.34*smoothstep(.007,.012,j)+.62*s); if(j>.01) dirn+=(a>b?1.:-1.)*vec2(d)*-1.;
  vec4 ta=texelFetch(tag,p-d,0),tb=texelFetch(tag,p+d,0); if(abs(ta.g-tb.g)>.002) w=max(w,.72); else if(abs(ta.a-tb.a)>.002&&min(ta.r,tb.r)>0.) w=max(w,.74*min(ta.r,tb.r));
  vec3 na=texelFetch(geo,p-d,0).xyz,nb=texelFetch(geo,p+d,0).xyz; float c=1.-dot(na,nb); w=max(w,.72*smoothstep(.16,.62,c)*min(ta.b,tb.b)); }
 if(w<=0.){ o=vec4(0); return; }
 if(w>1.){ int n_=0; for(int y=-2;y<=2;y++) for(int x=-2;x<=2;x++) n_+=int(Z(p+ivec2(x,y))<49.); if(n_<9) { o=vec4(0); return; } }          /* a sliver one sample wide is not worth a pen line */
 float k=1.; if(length(dirn)>0.) k=1.+.34*dot(normalize(dirn),-lit);
 /* pressure: ink pools where forms meet in a hollow and thins out over a bulge or toward a point */
 float in_=0.; for(int i=0;i<64;i++){ float a=float(i)*2.3999632; float r=W*9.*sqrt((float(i)+.5)/64.); ivec2 q=clamp(p+ivec2(cos(a)*r,sin(a)*r),ivec2(0),mx+2); in_+=smoothstep(.16,.04,Z(q)-near); } in_/=64.;
 k*=w>1.?clamp(.60+1.05*(in_-.25),.50,1.18):clamp(.72+.35*(in_-.25),.66,.92);
 vec4 me=texelFetch(geo,p,0); o=vec4(W*.5*w*k+(w>1.?0.:100.),near,me.w<=0.&&me.z>.5?me.xy:own&&w<=1.?ax.xy:vec2(0)); }'''
MASK = '''#version 410
/* how deep each pixel lies inside the pen stroke, so the edge can be smoothed before it is drawn */
uniform sampler2D col,geo,edge; uniform float W; uniform vec4 box; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); float z=texelFetch(geo,p,0).w; bool in_=texelFetch(col,p,0).a>.5; int r=min(int(ceil(W*1.15+3.)),17); float k=-3.,f=0.;
 for(int y=-r;y<=r;y++) for(int x=-r;x<=r;x++){ ivec2 q=p+ivec2(x,y); if(q.x<int(box.x)+4||q.y<int(box.y)+4||q.x>=int(box.z)-4||q.y>=int(box.w)-4) continue; vec4 e=texelFetch(edge,q,0); if(e.x>0.&&(!in_||e.y<z+.05)){ float f1=e.x>50.?1.:0.,d=e.x-100.*f1-length(vec2(x,y)+e.zw); if(d>k){ k=d; f=f1; } } }
 o=vec4(k,f,0,1); }'''
INK = '''#version 410
uniform sampler2D col,tag,geo,mask; uniform vec3 line,rim; uniform float W,rimw; uniform vec2 lit; uniform vec4 box; uniform int flat_; uniform float painted; uniform vec3 f0,f1,f2; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy),mx=textureSize(geo,0)-1; vec4 c=texelFetch(col,p,0); float z=texelFetch(geo,p,0).w; bool in_=c.a>.5; float s=0.,ws=0.,f=0.; for(int y=-3;y<=3;y++) for(int x=-3;x<=3;x++){ float g=exp(-float(x*x+y*y)/3.6); vec2 m=texelFetch(mask,clamp(p+ivec2(x,y),ivec2(0),mx),0).xy; s+=g*m.x; f+=g*m.y; ws+=g; } float k=clamp(s/ws*.8+.55,0.,1.); f/=ws;
 if(in_&&k<=0.&&texelFetch(geo,p-ivec2(3,0),0).w<=0.&&texelFetch(geo,p+ivec2(3,0),0).w<=0.) c=vec4(0);
 vec3 a=c.rgb; if(in_&&rimw>0.){ vec4 g=texelFetch(geo,clamp(p+ivec2(lit*rimw),ivec2(0),mx),0); if(g.w<=0.) a=mix(a,rim,.85); }
 if(flat_==1){ vec4 g=texelFetch(geo,clamp(p+ivec2(lit*rimw*1.6),ivec2(0),mx),0); a=g.w<=0.?f2:f0; a=mix(a,f1,k); o=vec4(a,1)*max(k,c.a); return; }
 vec3 ln=mix(line,c.rgb*c.rgb*c.rgb*.24,.55*f*float(in_));                      /* inside the drawing the line takes the colour of what it describes */
 if(painted>.5){ ln=mix(line,c.rgb*.22,.55*float(in_)); k*=in_?.92:.80; }
 a=mix(a,ln,k); float al=max(k,c.a); o=vec4(a*al,al); }'''
COPY = '#version 410\nuniform sampler2D s; uniform vec2 full; out vec4 o; void main(){ o=texture(s,gl_FragCoord.xy/full); }'
rgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
_g = {}
def gpu(size):
    if 'ctx' not in _g:
        c = _g['ctx'] = moderngl.create_standalone_context(require=410); _g['prog'] = {}
        for n, v, f in (('paint', QUAD, PAINT), ('dab', QUAD, DAB), ('scout', QUAD, SCOUT), ('body', QUAD, BODY), ('edge', QUAD, EDGE), ('mask', QUAD, MASK), ('ink', QUAD, INK), ('copy', QUAD, COPY), ('mesh', MESHV, MESHF)): _g['prog'][n] = c.program(vertex_shader=v, fragment_shader=f)
        _g['vao'] = {n: c.vertex_array(_g['prog'][n], []) for n in ('paint', 'dab', 'scout', 'body', 'edge', 'mask', 'ink', 'copy')}; _g['P'] = c.texture((ROW, 28), 4, dtype='f4'); _g['P'].filter = (moderngl.NEAREST, moderngl.NEAREST)
    if _g.get('size') != size:
        c = _g['ctx']; w, h = size[0] * SS, size[1] * SS; T = lambda n, d: c.texture((w, h), n, dtype=d); _g['aux'] = T(4, 'f2'); _g['col'], _g['tag'], _g['geo'], _g['edge'], _g['dab'], _g['fin'], _g['out'] = T(4, 'f1'), T(4, 'f1'), T(4, 'f4'), T(4, 'f2'), T(4, 'f1'), T(4, 'f1'), c.texture(size, 4); _g['fin'].filter = (moderngl.LINEAR, moderngl.LINEAR)
        _g['ahead'] = c.texture(((w + 15) // 16, (h + 15) // 16), 1, dtype='f4'); _g['ahead'].filter = (moderngl.NEAREST, moderngl.NEAREST); _g['S'] = c.framebuffer([_g['ahead']])
        _g['G'] = c.framebuffer([_g['col'], _g['tag'], _g['geo'], _g['aux']], c.depth_texture((w, h))); _g['E'] = c.framebuffer([_g['edge']]); _g['I'] = c.framebuffer([_g['fin']]); _g['mask'] = T(2, 'f2'); _g['M'] = c.framebuffer([_g['mask']]); _g['O'] = c.framebuffer([_g['out']]); _g['K'] = c.framebuffer([_g['dab']]); _g['size'] = size
    return _g
class Decals:
    """The flat drawings one fighter wears. Each is painted twice, once in lit colours and once in shadow colours."""
    def __init__(s, tones=2): s.names, s.key, s.tex, s.dirty = {}, {}, None, False; s.buf = {}; s.tones = tones; s.rels, s.rtex = {}, None
    def paint(s, name, key, fn):
        """fn(canvas, k) draws on a TEX x TEX sheet; k is 0 for lit colours, 1 for shadow."""
        i = s.names.setdefault(name, len(s.names) * s.tones)
        if s.key.get(name) != key:
            s.key[name] = key; o = []
            for k in range(s.tones): S = skia.Surface(TEX, TEX); c = S.getCanvas(); c.clear(0); fn(c, k); o.append(S.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType).tobytes()); s.buf[i + k] = o[-1]
            s.dirty = s.dirty or set(); s.dirty |= set(range(i, i + s.tones))
        return i
    def upload(s, g):
        n = s.tones * len(s.names)
        if not n: return None
        if s.tex is None or s.tex.layers < n: s.tex = g['ctx'].texture_array((TEX, TEX, n), 4); s.tex.repeat_x, s.tex.repeat_y = True, False; s.dirty = set(range(n))
        if s.dirty:
            for i in s.dirty: s.tex.write(s.buf[i], viewport=(0, 0, i, TEX, TEX, 1))
            s.tex.build_mipmaps(); s.tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); s.dirty = False
        return s.tex
    def relief(s, name, fn):
        """A height map (metres) wrapped on a form: fn() -> [REL, REL], row = along, column = round. Hollows are darkened and ridges lifted from the same map."""
        if name not in s.rels:
            H = np.asarray(fn(), 'f4'); q = H.copy(); w = np.hanning(43)[1:-1]; w /= w.sum()
            for ax in (0, 1): q = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 20, 'wrap' if ax else 'edge'), w, 'valid'), ax, q)
            s.rels[name] = (len(s.rels), np.stack([H, np.clip((q - H) / .0032, -1, 1)], -1).astype('f4')); s.rtex = None
        return s.rels[name][0]
    def carve(s, g):
        if not s.rels: return None
        if s.rtex is None: s.rtex = g['ctx'].texture_array((REL, REL, len(s.rels)), 2, np.stack([v for _, v in sorted(s.rels.values(), key=lambda q: q[0])]).tobytes(), dtype='f4'); s.rtex.filter = (moderngl.LINEAR, moderngl.LINEAR); s.rtex.repeat_x, s.rtex.repeat_y = True, False
        return s.rtex
class Sculpt:
    def __init__(s): s.tag = ''; s.hook = None; s.D = np.zeros((28, ROW, 4), 'f4'); s.D[26, :, 0] = -1; s.n = 0; s.locks = 0; s.G = []; s.id = {}; s.mesh = []; s.mats = {}; s.hd = ((0., 0., 0.),) * 3
    def group(s, name, lit, shade, parent=None, at=None, k=0., reach=(.08, .16), soft=.02, thr=.0, cast=.0, per=.4, layer=-1, crease=1., gloss=None, mat=None):
        """Starts a form. parent/at/k/reach: it melts into its parent by k metres, only round the joint `at`."""
        name = s.tag + name; g = len(s.G); s.id[name] = g; s.G.append(dict(name=name, st=s.n, pts=[])); D = s.D; D[9, g] = (0, s.n, 0, -1 if parent is None else s.id[s.tag + parent]); D[19, g] = (*(at if at is not None else (0, 0, 0)), k); D[20, g] = (*reach, crease, 0); D[21, g] = (soft, thr, per, cast); D[22, g] = (*rgb(lit), layer); D[23, g] = (*rgb(shade), 0 if gloss is None else g + 1); D[7, g, 0] = s.mats.setdefault(mat or lit, len(s.mats) + 1)
        D[12, g, :3] = (0, 1, 0); D[13, g] = (1, 0, 0, 1)
        if gloss: D[6, g, :3] = rgb(gloss)
        if s.hook: s.hook(name[len(s.tag):], lit)
        return g
    def carve(s, layer, amp=1.):
        """Give the last form a relief (see Decals.relief)."""
        s.D[26, len(s.G) - 1, :2] = (layer, amp)
    def stuff(s, spec=0., gloss=20., warm=0., sheen=0.):
        """What the last form is made of, for painted light."""
        s.D[27, len(s.G) - 1] = (spec, gloss, warm, sheen)
    def _put(s, a, r1, b, r2, ax, f, t, k, u, v, c, w): D, i = s.D, s.n; D[0, i] = (*a, r1); D[1, i] = (*b, r2); D[2, i] = (*ax, f); D[3, i] = (t, k, u, v); D[4, i] = (*c, w); s.n += 1
    def lock(s, n=1, new=True, t=(0., 1.)):
        """The last n forms put down are one lock of hair, running from t[0] to t[1] of its length."""
        s.locks += new; s.D[20, len(s.G) - 1, 3] = 1; s.D[7, s.n - n:s.n, 1:] = (s.locks, *t)
    def _ball(s, *pts): A = np.array([p for p, _ in pts]); c = (A.min(0) + A.max(0)) / 2; s.D[5, s.n - 1] = (*c, max(float(np.linalg.norm(p - c)) + r for p, r in pts)); s.G[-1]['pts'] += list(pts)
    def cone(s, a, b, r1, r2, k=.02, flat=None, f=1.):
        d = b - a; L = float(np.linalg.norm(d)); 
        if L < abs(r1 - r2) * 1.02 + 1e-4: b = a + (d / L if L > 1e-6 else np.array([0, 1., 0])) * (abs(r1 - r2) * 1.02 + 1e-3)
        s._put(a, r1, b, r2, (1, 0, 0) if flat is None else flat, f if flat is not None else 1., 0, k, 0, 0, (0, 0, 0), 0); s._ball((a, r1), (b, r2))
    def tuft(s, a, m, b, r, k=.01, flat=None, f=1., tip=1.7, root=.7):
        m = m + (np.array([1e-3, 2e-3, 1e-3]) if np.linalg.norm(a - 2 * m + b) < 4e-3 else 0); s._put(a, r, b, 0, (1, 0, 0) if flat is None else flat, f if flat is not None else 1., 1, k, tip, root, m, 0); s._ball((a, r), ((a + b + 2 * m) / 4, r), (b, .004))
    def drum(s, c, up, side, h, ra, rb, round_=.01, flare=0., k=.01):
        s._put(c, h, up, ra, side, rb, 2, k, flare, 0, np.cross(up, side), round_); s._ball((c, math.hypot(h, max(ra, rb) * (1 + abs(flare)))))
    def frame_limb(s, a, b, pole, t0=0., t1=1.): g = len(s.G) - 1; T = b - a; n = T / (np.linalg.norm(T) + 1e-9); A = pole - n * (n @ pole); A = A / (np.linalg.norm(A) + 1e-9); s.D[9, g, 0] = 0; s.D[11, g] = (*a, 0); s.D[12, g] = (*T, t0); s.D[13, g] = (*A, t1)
    def frame_torso(s, hip, top, Pv, Ch, h1, wd, lo, hi): g = len(s.G) - 1; D = s.D; sg = 1. if np.cross(Pv[1], Pv[0]) @ Pv[2] > 0 else -1.; D[9, g, 0] = 1; D[11, g] = (*hip, sg); D[12, g] = (*Pv[1], h1); D[13, g] = (*top, 0); D[14, g] = (*Ch[1], 0); D[15, g] = (*Pv[0], 0); D[16, g] = (*Ch[0], 0); D[10, g] = (*wd, lo, hi)
    def frame_head(s, c, M, r, up0): g = len(s.G) - 1; D = s.D; D[9, g, 0] = 2; D[11, g] = (*c, r); D[12, g] = (0, 0, 0, up0); D[14, g] = (*M[1], 0); D[15, g] = (*M[2], 0); D[23, g, 3] = 1. if np.cross(M[1], M[2]) @ M[0] > 0 else -1.
    def ruck(s, amp, waves, slant, at, spread, side=0., phase=0.): g = len(s.G) - 1; s.D[17, g] = (amp, waves, slant, 0); s.D[18, g] = (at, spread, side, phase)
    def sheet(s, X, lit, shade, lining=None, lshade=None, thr=0., folds=(), real=(1., 1.), band=None):
        """X [across, along, 3]: loose cloth. folds: (across 0..1, from, to along, lean, line width m, shadow width m, side, bow). band: (colour, width, line width) sewn round the edge. real: size in metres."""
        X = np.asarray(X, 'f4'); a = np.gradient(X, axis=0); b = np.gradient(X, axis=1); N = np.cross(a, b); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        for _ in range(14): q = np.pad(N, ((1, 1), (1, 1), (0, 0)), 'edge'); N = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + N) / 5     # broad, simple shadows on cloth
        N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; n, m = X.shape[:2]; i, j = np.mgrid[0:n - 1, 0:m - 1]; q = (i * m + j).ravel(); I = np.stack([q, q + 1, q + m, q + 1, q + m + 1, q + m], 1).ravel(); uv = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij'), -1); s.mesh.append((np.concatenate([X, N, uv], -1).reshape(-1, 8)[I].astype('f4'), rgb(lit), rgb(shade), rgb(lining or lit), rgb(lshade or shade), thr, list(folds)[:16], real, band))
    def close(s):
        for g, q in enumerate(s.G):
            en = s.G[g + 1]['st'] if g + 1 < len(s.G) else s.n; s.D[9, g, 2] = en - q['st']; A = np.array([p for p, _ in q['pts']]); r = np.array([x for _, x in q['pts']]); c = (A.min(0) + A.max(0)) / 2; q['c'], q['r'] = c, float((np.linalg.norm(A - c, axis=1) + r).max()) + .012; s.D[8, g] = (*c, q['r'])
    def render(s, cam, sun, line, rim, W, rimw, decals=None, tint=None, paint=None):
        """Returns (image, x, y): the inked drawing and where it sits on the frame."""
        s.close(); size = tuple(int(v) for v in cam.size); g = gpu(size); c = g['ctx']; C = np.array([q['c'] for q in s.G]); r = np.array([q['r'] for q in s.G]); p, z = cam.proj(C); e = cam.F * r / np.maximum(z - r * .5, .15) + 12; lo, hi = (p - e[:, None]).min(0), (p + e[:, None]).max(0); zr = -cam.view(C)[:, 2]
        for m in s.mesh: q, _ = cam.proj(m[0][:, :3]); lo, hi = np.minimum(lo, q.min(0) - 12), np.maximum(hi, q.max(0) + 12)
        x0, y0 = max(0, int(lo[0])), max(0, int(lo[1])); x1, y1 = min(size[0], int(hi[0]) + 1), min(size[1], int(hi[1]) + 1)
        if x1 <= x0 or y1 <= y0 or (zr + r).max() < .15: return None
        sun = np.asarray(sun, float) / np.linalg.norm(sun); L = cam.R @ sun; l2 = np.array([L[0], L[1]]); l2 = l2 / (np.linalg.norm(l2) + 1e-9); box = (x0 * SS, (size[1] - y1) * SS, (x1 - x0) * SS, (y1 - y0) * SS); g['P'].write(s.D.tobytes()); dist = np.linalg.norm(C - cam.pos, axis=1)
        def put(prog, /, **k):
            for n, v in k.items():
                if n in prog: prog[n].value = v
        view = dict(NG=len(s.G), eye=tuple(cam.pos), R=tuple(cam.R.T.ravel()), ctr=tuple(cam.c), F=cam.F, H=float(size[1]), sun=tuple(sun), size=tuple(map(float, size)), lens=(SS, 0, 0, 0), hd=s.hd, span=(max(.12, float((dist - r).min())), float((dist + r).max())))
        g['P'].use(0); c.disable(moderngl.DEPTH_TEST); g['S'].use(); g['S'].viewport = (0, 0, *g['ahead'].size); g['S'].scissor = None; put(g['prog']['scout'], P=0, **view); g['vao']['scout'].render(moderngl.TRIANGLES, 3)
        G = g['G']; G.use(); G.viewport = (0, 0, size[0] * SS, size[1] * SS); G.scissor = None; c.enable(moderngl.DEPTH_TEST); G.clear(0, 0, 0, 0, depth=1.); G.scissor = box; g['P'].use(0); T = decals and decals.upload(g); T and T.use(1); g['ahead'].use(2); rt = decals and decals.carve(g); rt and rt.use(3); bp = 'paint' if paint else 'body'; q = dict(paint or {}); rp = (q.pop('ripples', None) or [])[:4]; dab = q.pop('dab', 0); put(g['prog'][bp], P=0, art=1, ahead=2, rel=3, nrip=len(rp), rip=[tuple(map(float, r[:4])) for r in rp] + [(0.,) * 4] * (4 - len(rp)), rip2=[tuple(map(float, r[4:8])) for r in rp] + [(0.,) * 4] * (4 - len(rp)), **q, **view); g['vao'][bp].render(moderngl.TRIANGLES, 3)
        for i, (X, a0, a1, b0, b1, thr, fo, real, band) in enumerate(s.mesh): B = c.buffer(X.tobytes()); va = c.vertex_array(g['prog']['mesh'], [(B, '3f 3f 2f', 'pos', 'nrm', 'uv')]); fo = [tuple(map(float, q)) for q in fo] + [(0.,) * 8] * (16 - len(fo)); put(g['prog']['mesh'], nf=sum(q[4] > 0 for q in fo), fold=[q[:4] for q in fo], fold2=[q[4:] for q in fo], ink=rgb(line), real=tuple(real), trim=rgb(band[0]) if band else (0, 0, 0), band=(band[1], band[2], 0., 0.) if band else (0., 0., 0., 0.), c0=a0, c1=a1, d0=b0, d1=b1, id=200. + 2 * i, thr=thr, **view); va.render(moderngl.TRIANGLES); va.release(); B.release()
        c.disable(moderngl.DEPTH_TEST); pen = max(1.5, W * SS); put(g['prog']['edge'], tag=0, geo=1, aux=2, W=pen, lit=tuple(l2)); g['tag'].use(0); g['geo'].use(1); g['aux'].use(2)
        for f in ('E', 'M', 'I'): g[f].viewport = (0, 0, size[0] * SS, size[1] * SS); g[f].scissor = None; g[f].clear(); g[f].scissor = box
        g['E'].use(); g['vao']['edge'].render(moderngl.TRIANGLES, 3); t = [rgb(q) for q in tint] if tint else [(0, 0, 0)] * 3; bx = (box[0] or -9, box[1] or -9, box[0] + box[2] + (9 if x1 == size[0] else 0), box[1] + box[3] + (9 if y0 == 0 else 0)); put(g['prog']['mask'], col=0, geo=2, edge=3, box=bx, W=pen); put(g['prog']['ink'], col=0, tag=1, geo=2, mask=4, line=rgb(line), rim=rgb(rim or line), W=pen, rimw=float(rimw * SS if rim else 0), lit=tuple(l2), flat_=int(bool(tint)), painted=float(bool(paint)), f0=t[0], f1=t[1], f2=t[2])
        for i, n in enumerate(('col', 'tag', 'geo', 'edge')): g[n].use(i)
        if paint: g['K'].viewport = (0, 0, size[0] * SS, size[1] * SS); g['K'].scissor = None; g['K'].clear(); g['K'].scissor = box; g['K'].use(); put(g['prog']['dab'], col=0, rad=float(dab)); g['vao']['dab'].render(moderngl.TRIANGLES, 3)
        g['M'].use(); g['vao']['mask'].render(moderngl.TRIANGLES, 3); g['mask'].use(4); paint and g['dab'].use(0); g['I'].use(); g['vao']['ink'].render(moderngl.TRIANGLES, 3); g['O'].use(); g['O'].viewport = (0, 0, *size); g['fin'].use(0); put(g['prog']['copy'], s=0, full=tuple(map(float, size))); g['O'].scissor = (x0, size[1] - y1, x1 - x0, y1 - y0); g['vao']['copy'].render(moderngl.TRIANGLES, 3)
        raw = np.frombuffer(g['O'].read(viewport=(x0, size[1] - y1, x1 - x0, y1 - y0), components=4, alignment=1), 'u1').reshape(y1 - y0, x1 - x0, 4)[::-1].copy(); return skia.Image.fromarray(raw, skia.kRGBA_8888_ColorType, skia.AlphaType.kPremul_AlphaType), x0, y0
