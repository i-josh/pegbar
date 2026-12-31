"""From a page to a finished film of any length. The page is one text; the work is done shot by shot.

Every shot is drawn, checked, rendered and kept by what it contains (.cache/reel/NAME), so a changed line renders one shot again, a render that was
interrupted goes on where it stopped, and an eleven-minute film needs no more memory than a short one. The sound is made once, for the whole film, and
the shots are joined at their cuts without being compressed again."""
import hashlib, glob, json, os, re, shutil, subprocess, sys, time
from multiprocessing import get_context
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORKERS = max(1, min(7, (os.cpu_count() or 4) - 2)); SIZE = (1920, 1080); STEP = 12; G = {}
md5 = lambda *b: hashlib.md5(b'\0'.join(q if isinstance(q, bytes) else str(q).encode() for q in b)).hexdigest()[:16]
def source(): return b''.join(open(f'{HERE}/engine/{n}.py', 'rb').read() for n in ('keys', 'turn', 'face', 'cel', 'geom', 'energy', 'draw'))  # what turns a drawing into a picture, as in keys.load
def init(page):
    G['parent'] = os.getppid()
    try:
        sys.path[:0] = [HERE, f'{HERE}/tools']; import book; from . import scene
        G.update(book=book, F=scene.read(open(page).read(), book)[0])
        t = 0
        for S in G['F'].shots: S.at = t; t += S.n
        G['F'].frames = t
    except Exception as e: G['error'] = e
def shot(P, f0=0): return dict(kind='keys', art=P['art'], fps=24, frames=P['n'], size=list(SIZE), fade=P['fade'], cuts=[{'shot': P['name'], 'from': 0}])
def forget(P):
    """What one shot leaves in memory and beside it goes before the next."""
    from . import keys
    if G.get('last') not in (None, P['art']): keys.load.cache_clear(); keys.backdrop.cache_clear()
    G['last'] = P['art']
def work(a):
    if os.getppid() != G['parent']: os._exit(1)                                         # the film was stopped: do not go on alone
    if 'error' in G: raise G['error']
    k, P, x = a
    if k == 'draw':
        from . import give, keys, scene, turn
        F = G['F']; S = F.shots[P['i']]; text = '\n'.join(G['book'].header(F.title, S.cast) + scene.one(S, G['book'])) + '\n'; key = md5(text, source(), P['fade']); art = f'{x}/{key}.keys'; P = dict(P, key=key, art=art, film=f'{x}/{key}.mp4'); ok = f'{x}/{key}.json'
        if os.path.exists(ok) and os.path.exists(art): return k, P, json.load(open(ok))
        open(art, 'w').write(text); forget(P); B = keys.load(art); bad = keys.check(shot(P)) + [q for n, u in B['used'].items() for q in turn.check(n, B['solids'][n], u)] + (give.check(S, text.split('\n')) if S.give else []); json.dump(bad, open(ok, 'w')); return k, P, bad
    if k == 'sound':
        from . import scene
        return k, P, scene.sound(G['F'], G['book'], x)
    from . import keys
    import skia
    forget(P); sh = shot(P); s = skia.Surface(*SIZE)
    for f, fn in x: keys.draw(s.getCanvas(), f, {}, sh); s.makeImageSnapshot().save(fn, skia.kJPEG, 97)
    return k, P, len(x)
def look(fn, cuts=()):
    """The finished picture seen small: how many frames, and those that jump without a cut."""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', fn, '-vf', 'scale=320:180,format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE); d = []; was = None; n = 0
    while len(b := p.stdout.read(320 * 180)) == 320 * 180:
        q = np.frombuffer(b, np.uint8).astype(np.float32); n += 1
        if was is not None: d.append(float(np.abs(q - was).mean()))
        was = q
    p.wait(); bad = [f + 1 for f in range(len(d)) if f + 1 not in cuts and d[f] > 2.2 * np.median(d[max(0, f - 6):f + 7]) + .5]; return n, bad
def clock(s): return f'{int(s // 60)}:{int(s % 60):02d}'
def make(page, F, name, sheet=False, film=False):
    """Draw and check every shot; then, if asked, sheets of frames and the film."""
    import book as _; from . import scene
    d = f'.cache/reel/{name}'; os.makedirs(d, exist_ok=True); os.makedirs('out', exist_ok=True); t0 = time.time(); N = len(F.shots); total = sum(S.n for S in F.shots); at = 0; todo = []
    for i, S in enumerate(F.shots): todo.append(dict(i=i, name=S.name, n=S.n, at=at, mid=(S.give.t + 39) / S.n if S.give else .5, fade=[14 if i == 0 else 9 if S.opens else 0, 26 if i == N - 1 else 11 if F.shots[i + 1].opens else 0])); at += S.n
    with get_context('spawn').Pool(min(WORKERS, max(N, 2)), init, (page,)) as pool:
        Q = [None] * N; bad = []
        for _, P, b in pool.imap_unordered(work, [('draw', P, d) for P in todo]): Q[P['i']] = P; bad += [(P['i'], f"shot {P['name']}: {q}") for q in b]
        print(f'{N} shots, {clock(total / 24)}, drawn and checked: ' + (f'{len(bad)} faults' if bad else 'nothing wrong'), flush=True)
        if bad: return [q for _, q in sorted(bad)]
        if sheet: sheets(pool, Q, d, name)
        if film:
            miss = [P for P in Q if not os.path.exists(P['film'])]; left = {P['i']: -(-P['n'] // STEP) for P in miss}; jobs = []; done = 0; need = sum(P['n'] for P in miss)
            wav = f'{d}/' + md5(open(page, 'rb').read(), *(open(e.fn, 'rb').read() for S in F.shots for e in S.said), *(open(f, 'rb').read() for f in sorted(glob.glob(f'{HERE}/engine/*.py') + glob.glob(f'{HERE}/tools/*.py')))) + '.wav'
            if not os.path.exists(wav): jobs.append(('sound', None, wav + '.part'))
            for P in miss:
                e = f"{d}/{P['key']}"; shutil.rmtree(e, ignore_errors=True); os.makedirs(e); jobs += [('frames', P, [(f, f'{e}/{f:05d}.jpg') for f in range(a, min(a + STEP, P['n']))]) for a in range(0, P['n'], STEP)]
            print(f'rendering {len(miss)} shots, {N - len(miss)} are ready: about {max(1, round(need * 1.15 / WORKERS / 60))} min. If this stops, run it again and it goes on from here.', flush=True); t = time.time()
            for k, P, x in pool.imap_unordered(work, jobs):
                if k == 'sound': os.replace(wav + '.part', wav); continue
                left[P['i']] -= 1; done += x
                if left[P['i']]: continue
                e = f"{d}/{P['key']}"; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', f'{e}/%05d.jpg', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-video_track_timescale', '12288', '-threads', '3', f'{e}.part.mp4'], check=True)
                n, j = look(f'{e}.part.mp4')
                if n != P['n']: raise RuntimeError(f"shot {P['name']} has {n} frames instead of {P['n']}")
                os.replace(f'{e}.part.mp4', P['film']); shutil.rmtree(e); print(f"  {P['name']} ready ({done / need:.0%}, {clock(time.time() - t)})", flush=True)
            out = f'out/{name}.mp4'; open(f'{d}/list.txt', 'w').write(''.join(f"file '{os.path.basename(P['film'])}'\n" for P in Q))
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{d}/list.txt', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True)
            n, j = look(out, {P['at'] for P in Q} | {P['at'] + e + k for P, S in zip(Q, F.shots) for e in getattr(S, 'events', []) for k in range(24)})              # a lamp may flicker when it is lit: asked for, no fault
            if n != total: raise RuntimeError(f'{out} has {n} frames instead of {total}')
            where = lambda f: next(P for P in reversed(Q) if P['at'] <= f)
            keep = {P['key'] for P in Q} | {os.path.basename(wav)[:-4]}; [os.remove(q) for q in glob.glob(f'{d}/*') if os.path.isfile(q) and os.path.basename(q).split('.')[0] not in keep and not q.endswith('list.txt')]; [os.remove(q) for q in glob.glob('.cache/keys_*.pkl') if (m := re.match(r'keys_([0-9a-f]{16})_', os.path.basename(q))) and m[1] not in keep]
            print(f'{out}: {clock(total / 24)}, 1920x1080, made in {clock(time.time() - t0)}. ' + ('No frame jumps.' if not j else 'Look at these frames, the picture jumps: ' + ', '.join(f"{clock(f / 24)} ({where(f)['name']})" for f in j[:12])), flush=True)
    return []
def sheets(pool, Q, d, name):
    """Three frames of every shot with its name, eight shots to a sheet."""
    import skia
    # the middle picture shows a thing while it changes hands
    w, h, top = 640, 360, 26; jobs = [('frames', P, [(int(P['n'] * u), f"{d}/look_{P['i']}_{c}.jpg") for c, u in enumerate((.12, P['mid'], .9))]) for P in Q]; list(pool.imap_unordered(work, jobs)); [os.remove(f) for f in glob.glob(f'out/{name}_look*.png')]; font = skia.Font(skia.Typeface('Helvetica'), 17)
    for k in range(0, len(Q), 8):
        R = Q[k:k + 8]; s = skia.Surface(3 * w, len(R) * (h + top)); c = s.getCanvas(); c.clear(0xff15161c)
        for r, P in enumerate(R):
            c.drawString(f"{P['name']}   {clock(P['at'] / 24)}   {P['n'] / 24:g}s", 10, r * (h + top) + 19, font, skia.Paint(Color=0xffe8e4d8, AntiAlias=True))
            for q in range(3): fn = f"{d}/look_{P['i']}_{q}.jpg"; c.drawImageRect(skia.Image.open(fn), skia.Rect.MakeXYWH(q * w, r * (h + top) + top, w, h), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)); os.remove(fn)
        fn = f'out/{name}_look{k // 8 + 1}.png'; s.makeImageSnapshot().save(fn, skia.kPNG); print(f'  {fn}', flush=True)
