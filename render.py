"""python render.py shot.json out.mp4        full shot, all cores
   python render.py shot.json sheet.png 10,20,30   chosen frames as a contact sheet"""
import sys, json, os, time, pickle, subprocess, tempfile, math, shutil
from multiprocessing import get_context
import skia
from engine.performance import solve
from engine.timeline import exposure
from engine import stage_paper, stage, talk, stage_lounge, play, stage_open, stage_garage, act, fight, stage_temple
is_fight = lambda shot: shot.get('kind') == 'fight'
is_talk = lambda shot: shot.get('kind') == 'talk'
is_drawn = lambda shot: shot.get('kind') == 'drawn'
is_cast = lambda shot: shot.get('kind') in ('cast', 'drawn')
cast_set = lambda shot: {'garage': stage_garage, 'paper': stage_paper}.get(shot.get('set'), stage_open)
G = {}
def frame(f):
    shot, P = G['shot'], G['P']; g = exposure(f, shot.get('twos', [])); p = dict(P[g]); p['now'] = P[f]
    s = skia.Surface(*shot['size']); G['stage'].draw(s.getCanvas(), f, p); return s.makeImageSnapshot()
def init(shot, P, cache):
    L = pickle.load(open(cache, 'rb')); G.update(shot=shot, P=P, stage=(fight if is_fight(shot) else stage_paper if shot.get('set') == 'paper' else act if is_drawn(shot) else cast_set(shot) if is_cast(shot) else stage_lounge if is_talk(shot) else stage).Stage(shot, {k: (skia.Image.MakeFromEncoded(skia.Data(b)).makeRasterImage(), p) for k, (b, p) in L.items()}))
def job(a): f, path = a; frame(f).save(path, skia.kPNG) if path.endswith('png') else frame(f).save(path, skia.kJPEG, 97); return f
def plates(shot):
    import hashlib; from engine import forest, lounge, stage_open; forest, src = (stage_temple, 'stage_temple') if is_fight(shot) else (cast_set(shot), cast_set(shot).__name__.split('.')[-1]) if is_cast(shot) else (lounge, 'lounge') if is_talk(shot) else (forest, 'forest'); h = hashlib.md5(b''.join(open(f'engine/{n}.py', 'rb').read() for n in (src,))).hexdigest()[:10]; os.makedirs('.cache', exist_ok=True); fn = f'.cache/plates_{h}.pkl'
    if not os.path.exists(fn):
        with get_context('spawn').Pool(6) as pool: L = {n: (b, p) for n, b, p in pool.imap_unordered(forest.build, sorted(forest.PLATES, key=lambda n: -forest.PLATES[n][0]))}
        pickle.dump(L, open(fn, 'wb'))
    return fn
if __name__ == '__main__':
    t = time.time(); shot = json.load(open(sys.argv[1])); out = sys.argv[2]; P = fight.solve(shot) if is_fight(shot) else act.solve(shot) if is_drawn(shot) else play.solve(shot) if is_cast(shot) else talk.solve(shot) if is_talk(shot) else solve(shot); pl = plates(shot); print(f'solve + sets {time.time() - t:.1f}s', flush=True); t = time.time()
    sheet = out.endswith('png'); fr = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(shot['frames'])); tmp = tempfile.mkdtemp(prefix='frames_', dir='.cache')
    with get_context('spawn').Pool(min(7, len(fr)), init, (shot, P, pl)) as pool: list(pool.imap_unordered(job, [(f, f'{tmp}/{i:05d}.jpg') for i, f in enumerate(fr)]))
    if sheet:
        n = len(fr); cols = min(3, n); w, h = 960, 540; s = skia.Surface(cols * w, math.ceil(n / cols) * h); c = s.getCanvas()
        for i in range(n): c.drawImageRect(skia.Image.open(f'{tmp}/{i:05d}.jpg'), skia.Rect.MakeXYWH(i % cols * w, i // cols * h, w, h), stage.SMP)
        s.makeImageSnapshot().save(out, skia.kPNG)
    else: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(shot['fps']), '-i', f'{tmp}/%05d.jpg', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
    shutil.rmtree(tmp); print(f'{len(fr)} frames in {time.time() - t:.1f}s')
