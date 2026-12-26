"""python model_sheet.py dele sheet.png    turnaround, expressions and poses for a character file in cast/
   python model_sheet.py dele --check      turns the character through every 3 degrees and reports any angle where the drawing jumps"""
import sys, math, skia
import numpy as np
from engine.cast import Actor, ARMS
from engine.draw import paint, col
from engine.talk import EMOTE
def pose(a, yaw=0, **k): p = a.rest(); y = math.radians(yaw); p.update(yaw=y, head=y, smile=.6); p.update(k); return p
def sheet(name, out):
    a = Actor(name); W, H = 1920, 1080; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(col('#f1e2c6')); c.drawRect(skia.Rect(0, 470, W, H), paint('#e8d3ae')); f = skia.Font(skia.Typeface('Helvetica Neue'), 22); k = 375 / a.height
    c.drawString(a.d['name'], 40, 48, skia.Font(skia.Typeface('Helvetica Neue', skia.FontStyle.Bold()), 40), paint('#3a2320'))
    for i, y in enumerate((0, 45, 90, 135, 180, -135, -90, -45)): a.draw(c, pose(a, y), (150 + i * 231, 448), k)
    for i, e in enumerate(('happy', 'laugh', 'tender', 'startled', 'concern', 'uneasy')):
        c.save(); x = 40 + i * 205; c.clipRect(skia.Rect(x, 500, x + 195, 740)); c.drawRect(skia.Rect(x, 500, x + 195, 740), paint('#f6ead2')); p = pose(a, (18, -30, 25, 0, -20, 35)[i], **{q: v for q, v in EMOTE[e].items() if q != 'press'}); hk = 92; a.draw(c, p, (x + 97, 630 + (a.b['legs'] + a.T + a.b['neck'] + .85) * hk), hk); c.drawRect(skia.Rect(x, 712, x + 195, 740), paint('#f6ead2')); c.drawString(e, x + 10, 733, f, paint('#3a2320')); c.restore()
    for i, (n, y) in enumerate((('wave', 0), ('cheer', 20), ('hips', -25), ('guns', 40), ('open', 10), ('chin', 30))): q = {'armL': ARMS[n], 'armR': ARMS[n if n in ('cheer', 'hips', 'open') else 'down']}; a.draw(c, pose(a, y, **q), (145 + i * 215, 1050), 275 / a.height)
    S = [a.head.skin, a.head.sh, a.head.hc, a.top.get('color'), a.d.get('bottom', {}).get('color'), a.d.get('shoes', {}).get('color')]
    for i, q in enumerate([q for q in S if q]): c.drawRoundRect(skia.Rect(1330 + i * 92, 520, 1410 + i * 92, 600), 10, 10, paint(q))
    a.draw(c, pose(a, 30, smile=1, open=.3), (1620, 1050), 400 / a.height); s.makeImageSnapshot().save(out, skia.kPNG)
def check(name, step=3):
    a = Actor(name); F = []
    for y in range(0, 360 + step, step): s = skia.Surface(200, 380); c = s.getCanvas(); c.clear(col('#f1e2c6')); a.draw(c, pose(a, y), (100, 366), 340 / a.height); F.append(s.toarray()[..., :3].astype(np.int16))
    d = np.array([np.abs(q - p).mean() for p, q in zip(F, F[1:])]); bad = 0
    for i, v in enumerate(d):
        near = np.median(np.concatenate([d[max(0, i - 5):i], d[i + 1:i + 6]]))
        if v > near * 1.9 + .25: bad += 1; print(f'JUMP {name} at {i * step}-{(i + 1) * step} deg: {v:.2f} against {near:.2f} nearby')
    print(f'{name}: {len(d)} angles, typical change {np.median(d):.2f}, largest {d.max():.2f}, issues: {bad}')
if __name__ == '__main__': check(sys.argv[1]) if sys.argv[2] == '--check' else sheet(*sys.argv[1:3])
