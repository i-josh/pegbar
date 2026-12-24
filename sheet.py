"""Model sheets.
  python sheet.py turn  out.png                      character from twelve angles
  python sheet.py hands out.png [facing]             every pose in the hand library
  python sheet.py shot  out.png shot.json 10,20,30 [zoom] [center_y]"""
import sys, json, skia, math
from engine.performance import solve
from engine.hand import POSES
from engine import rig_kid
STILL = dict(fps=24, frames=30, prop=dict(path=[[0, 500, -400], [30, 500, -400]]))
def still(facing, beats=()): return solve(dict(STILL, actor=dict(x=0, facing=facing), beats=list(beats)))[-1]
def sheet(out, poses, names, z, cy, cols, w, h, follow=lambda p: p['hip'][0]):
    s = skia.Surface(cols * w, math.ceil(len(poses) / cols) * h); c = s.getCanvas(); c.clear(0xFF8fb0b5); font = skia.Font(skia.Typeface('Helvetica'), 17)
    for i, p in enumerate(poses):
        c.save(); c.translate(i % cols * w, i // cols * h); c.clipRect(skia.Rect(0, 0, w, h)); c.drawString(names[i], 10, 24, font, skia.Paint(Color=0xFF203040, AntiAlias=True)); c.translate(w / 2, h / 2); c.scale(z, z); c.translate(-float(follow(p)), -cy)
        c.drawLine(-3000, 0, 3000, 0, skia.Paint(Color=0xFF7598a0)); rig_kid.draw(c, p); c.restore()
    s.makeImageSnapshot().save(out, skia.kPNG)
if __name__ == '__main__':
    mode, out = sys.argv[1:3]
    if mode == 'turn': A = [0, 25, 52, 75, 90, 110, 140, 180, 220, 270, 285, 308]; sheet(out, [still(a) for a in A], [f'{a} deg' for a in A], .95, -228, 6, 330, 500)
    elif mode == 'hands': fc = float(sys.argv[3]) if len(sys.argv) > 3 else 40; N = list(POSES) + ['down']; sheet(out, [still(fc, [dict(at=0, do='hands', pose=n, over=8), dict(at=0, do='look', over=2)]) for n in N], N, 1.75, -262, 5, 480, 560)
    else:
        P = solve(json.load(open(sys.argv[3]))); F = [int(x) for x in sys.argv[4].split(',')]; z = float(sys.argv[5]) if len(sys.argv) > 5 else .8; cy = float(sys.argv[6]) if len(sys.argv) > 6 else -228; sheet(out, [P[f] for f in F], [f'frame {f}' for f in F], z, cy, min(8, len(F)), int(330 * max(1, z * .8)), int(520 * max(.9, z * .8)))
