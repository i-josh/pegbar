"""How closely does an art file follow its reference?
   python -m engine.match art/NAME.draw out.png REF[@x,y,span] [REF@...]
Each reference picture covers a square (or the whole drawing) in the art's own coordinates. Writes reference | drawing |
difference (add --scene when the reference has a background), and prints two scores: line (share of inked reference pixels that have ink within one unit) and tone."""
import sys, skia
import numpy as np
from . import drawn
def arr(im): return im.toarray(colorType=skia.kRGBA_8888_ColorType)[:, :, :3].astype(float)
def grow(m, r):
    o = m.copy()
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1: o |= np.roll(np.roll(m, dx, 1), dy, 0)
    return o
def view(art, box, n, pose=None, under=None):
    x, y, w = box; s = skia.Surface(n, n); c = s.getCanvas(); c.clear(skia.ColorWHITE); under and c.drawImage(under, 0, 0); c.scale(n / w, n / w); c.translate(-x, -y); drawn.draw(c, art, pose); return s.makeImageSnapshot()
def compare(art, ref, box, n=1000, scene=False):
    R = skia.Image.open(ref).resize(n, n, skia.FilterQuality.kHigh_FilterQuality) if hasattr(skia, 'FilterQuality') else skia.Image.open(ref).resize(n, n); M = view(art, box, n, under=R if scene else None); a, b = arr(R), arr(M); k = n / box[2]
    dark = lambda v: v.mean(2) < 70; r = max(1, round(k)); A, B = dark(a), dark(b); line = (A & grow(B, r)).sum() / max(1, A.sum()); extra = (B & ~grow(A, r)).sum() / max(1, B.sum())
    if scene:                                                                           # judge only where the character is
        m = np.abs(arr(view(art, box, n)) - 255).max(2) > 3; line = (A & m & grow(B & m, r)).sum() / max(1, (A & m).sum()); extra = (B & m & ~grow(A, r)).sum() / max(1, (B & m).sum())
    body = (a.min(2) < 235) | (b.min(2) < 235); d = np.abs(a - b).mean(2); flat = body & ~grow(A | B, r); flat = flat & m if scene else flat; tone = (d[flat] < 26).mean()
    return R, M, np.clip(255 - d * 2.2, 0, 255), line, extra, tone
if __name__ == '__main__':
    scene = '--scene' in sys.argv; sys.argv = [q for q in sys.argv if q != '--scene']; art = drawn.load(sys.argv[1]); refs = sys.argv[3:]; n = 1000; S = skia.Surface(n * 3, n * len(refs)); c = S.getCanvas()
    for i, r in enumerate(refs):
        fn, _, b = r.partition('@'); box = tuple(map(float, b.split(','))) if b else (0, 0, max(art.size)); R, M, D, line, extra, tone = compare(art, fn, box, n, scene)
        c.drawImage(R, 0, i * n); c.drawImage(M, n, i * n); g = np.dstack([D, D, D, np.full_like(D, 255)]).astype(np.uint8).copy(order='C'); c.drawImage(skia.Image.fromarray(g, colorType=skia.kRGBA_8888_ColorType), 2 * n, i * n)
        print(f'{b or "whole"}: line {line:.1%}, stray ink {extra:.1%}, tone {tone:.1%}')
    S.makeImageSnapshot().save(sys.argv[2], skia.kPNG)
