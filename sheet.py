"""Pose sheet: python sheet.py out.png 10,20,30 [zoom] [center_y]"""
import sys, json, skia, math, time
from engine.performance import solve
from engine import rig_kid
t=time.time(); shot=json.load(open('shots/firefly.json')); P=solve(shot); print('solve %.1fs'%(time.time()-t)); t=time.time()
fr=[int(x) for x in sys.argv[2].split(',')]; z=float(sys.argv[3]) if len(sys.argv)>3 else .8; cy=float(sys.argv[4]) if len(sys.argv)>4 else -240
cols=min(5,len(fr)); w,h=int(380*max(1,z*.9)),int(520*max(1,z*.8)); rows=math.ceil(len(fr)/cols); s=skia.Surface(cols*w,rows*h); c=s.getCanvas(); c.clear(0xFF8fb0b5)
for i,f in enumerate(fr):
    c.save(); c.translate(i%cols*w,i//cols*h); c.clipRect(skia.Rect(0,0,w,h)); c.translate(w/2,h/2); c.scale(z,z); c.translate(-float(P[f]['hip'][0]),-cy)
    c.drawLine(-3000,0,3000,0,skia.Paint(Color=0xFF446066)); rig_kid.draw(c,P[f]); c.restore()
s.makeImageSnapshot().save(sys.argv[1],skia.kPNG); print('draw %.2fs/frame'%((time.time()-t)/len(fr)))
