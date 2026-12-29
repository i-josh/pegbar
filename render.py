"""python render.py shot.json out.mp4        full shot, all cores
   python render.py shot.json sheet.png 10,20,30   chosen frames as a contact sheet

   Before a full shot the engine looks it over (pasted arms, strokes that jump, heads whose views disagree, feet that slide ...).
   If something is wrong it says what and does not render; --anyway renders all the same."""
import sys, json, os, time, pickle, subprocess, tempfile, math, shutil
from multiprocessing import get_context
import skia
from engine.performance import solve
from engine.timeline import exposure
from engine import place, stage_paper, stage, talk, stage_lounge, play, stage_open, stage_garage, act, fight, stage_temple, keys, bout
is_fight = lambda shot: shot.get('kind') == 'fight'
is_keys = lambda shot: shot.get('kind') == 'keys'
is_bout = lambda shot: shot.get('kind') == 'bout'
is_talk = lambda shot: shot.get('kind') == 'talk'
is_drawn = lambda shot: shot.get('kind') == 'drawn'
is_cast = lambda shot: shot.get('kind') in ('cast', 'drawn')
is_place = lambda shot: str(shot.get('set', '')).endswith('.set')
cast_set = lambda shot: {'garage': stage_garage, 'paper': stage_paper}.get(shot.get('set'), stage_open)
G = {}
def frame(f):
    shot, P = G['shot'], G['P']; g = exposure(f, shot.get('twos', [])); p = dict(P[g]); p['now'] = P[f]
    s = skia.Surface(*shot['size']); G['stage'].draw(s.getCanvas(), f, p); return s.makeImageSnapshot()
def init(*a):                                                                             # a worker that dies here would be restarted for ever: keep the error and let the first job raise it
    try: setup(*a)
    except Exception as e: G['error'] = e
def setup(shot, P, cache):
    L = pickle.load(open(cache, 'rb')); G.update(shot=shot, P=P, stage=(bout if is_bout(shot) else keys if is_keys(shot) else fight if is_fight(shot) else stage_paper if shot.get('set') == 'paper' else place if is_place(shot) else act if is_drawn(shot) else cast_set(shot) if is_cast(shot) else stage_lounge if is_talk(shot) else stage).Stage(shot, {k: (skia.Image.MakeFromEncoded(skia.Data(b)).makeRasterImage(), p) for k, (b, p) in L.items()}))
def job(a):
    if 'error' in G: raise G['error']
    f, path = a; frame(f).save(path, skia.kPNG) if path.endswith('png') else frame(f).save(path, skia.kJPEG, 97); return f
def plates(shot):
    if is_keys(shot) or is_bout(shot):                                                                    # its paintings are made with the frames
        os.makedirs('.cache', exist_ok=True); fn = '.cache/none.pkl'; pickle.dump({}, open(fn, 'wb')); return fn
    if is_place(shot): [place.bake(shot['set'], m) for m in {c.get('mood') or shot.get('mood') or next(iter(place.Set(shot['set']).moods)) for c in shot['cuts']}]        # its light, solved once
    import hashlib; from engine import forest, lounge, stage_open; forest, src = (stage_temple, 'stage_temple') if is_fight(shot) else (cast_set(shot), cast_set(shot).__name__.split('.')[-1]) if is_cast(shot) else (lounge, 'lounge') if is_talk(shot) else (forest, 'forest'); h = hashlib.md5(b''.join(open(f'engine/{n}.py', 'rb').read() for n in (src,))).hexdigest()[:10]; os.makedirs('.cache', exist_ok=True); fn = f'.cache/plates_{h}.pkl'
    if not os.path.exists(fn):
        with get_context('spawn').Pool(6) as pool: L = {n: (b, p) for n, b, p in pool.imap_unordered(forest.build, sorted(forest.PLATES, key=lambda n: -forest.PLATES[n][0]))}
        pickle.dump(L, open(fn, 'wb'))
    return fn
def faults(shot, P):
    """What the check of this kind of shot finds. Kept until the shot, its art or the engine changes."""
    import hashlib, glob, io, re, contextlib
    names = {str(v) for v in _strings(shot)}; names |= {f for v in names if re.fullmatch(r'\w+', v) for f in glob.glob(f'art/{v}.*')}                    # a character is named by the start of its files
    art = json.dumps(shot, sort_keys=True).encode() + b''.join(open(v, 'rb').read() for v in sorted(names) if os.path.isfile(v)) + b''.join(open(f, 'rb').read() for f in sorted(glob.glob('engine/*.py'))); fn = f'.cache/check_{hashlib.md5(art).hexdigest()[:16]}.json'
    if os.path.exists(fn): return json.load(open(fn))
    M = bout if is_bout(shot) else keys if is_keys(shot) else fight if is_fight(shot) else act if is_drawn(shot) else play if is_cast(shot) else talk if is_talk(shot) else None
    if M is None: return []
    if M is keys:
        from engine import turn
        B = keys.load(shot['art']); r = M.check(shot) + [q for n, u in B['used'].items() for q in turn.check(n, B['solids'][n], u)]
    elif M in (play, talk):                                                                 # these speak instead of returning
        s = io.StringIO()
        with contextlib.redirect_stdout(s): M.check(shot)
        r = [q for q in s.getvalue().splitlines() if re.match(r'[A-Z]{3,} ', q)]
    else: r = M.check(shot, P) if M in (act, fight) else M.check(shot)
    os.makedirs('.cache', exist_ok=True); json.dump(r, open(fn, 'w')); return r
def _strings(v): return [v] if isinstance(v, str) else [q for x in (v.values() if isinstance(v, dict) else v) for q in _strings(x)] if isinstance(v, (dict, list)) else []
if __name__ == '__main__':
    anyway = '--anyway' in sys.argv; sys.argv = [a for a in sys.argv if a != '--anyway']
    t = time.time(); shot = json.load(open(sys.argv[1])); out = sys.argv[2]; P = bout.solve(shot) if is_bout(shot) else keys.solve(shot) if is_keys(shot) else fight.solve(shot) if is_fight(shot) else act.solve(shot) if is_drawn(shot) else play.solve(shot) if is_cast(shot) else talk.solve(shot) if is_talk(shot) else solve(shot); pl = plates(shot); print(f'solve + sets {time.time() - t:.1f}s', flush=True); t = time.time()
    t = time.time(); bad = faults(shot, P); print(f'checked in {time.time() - t:.1f}s: ' + (f'{len(bad)} faults' if bad else 'nothing wrong'), *bad[:40], sep='\n  ' if bad else '', flush=True); t = time.time()
    if bad and not anyway and not out.endswith('png'): sys.exit('Not rendered. Put these right, or add --anyway.')
    sheet = out.endswith('png'); fr = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(shot['frames'])); tmp = tempfile.mkdtemp(prefix='frames_', dir='.cache')
    with get_context('spawn').Pool(min(7, len(fr)), init, (shot, P, pl)) as pool: list(pool.imap_unordered(job, [(f, f'{tmp}/{i:05d}.jpg') for i, f in enumerate(fr)]))
    if sheet:
        n = len(fr); cols = min(3, n); w, h = 960, 540; s = skia.Surface(cols * w, math.ceil(n / cols) * h); c = s.getCanvas()
        for i in range(n): c.drawImageRect(skia.Image.open(f'{tmp}/{i:05d}.jpg'), skia.Rect.MakeXYWH(i % cols * w, i // cols * h, w, h), stage.SMP)
        s.makeImageSnapshot().save(out, skia.kPNG)
    else: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(shot['fps']), '-i', f'{tmp}/%05d.jpg', *(['-i', shot['sound'], '-c:a', 'aac', '-b:a', '256k', '-shortest'] if len(sys.argv) < 4 and os.path.exists(shot.get('sound', '')) else []), '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
    shutil.rmtree(tmp); print(f'{len(fr)} frames in {time.time() - t:.1f}s')
