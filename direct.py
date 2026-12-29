"""Pegbar 1.0. A film from one page, of any length. Nothing else need be known: the engine keeps the parts, the music, the joins and the continuity.

  1. python direct.py words                          everything a page can say
  2. write scenes/NAME.scene                         one page, however long the film: more shots, more film
  3. python direct.py scenes/NAME.scene              says what is wrong, with its line, and what is worth a look
     Does somebody speak? python direct.py scenes/NAME.scene --voices   makes the takes (needs a key, see README)
  4. python direct.py scenes/NAME.scene --look       pictures of every shot: out/NAME_look1.png ... Look at every sheet
  5. python direct.py scenes/NAME.scene --render     the film: out/NAME.mp4. Only shots that changed are made again; if it stops, run it again

Add people, places and things in tools/book.py, not in a page."""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = ['tools']
def ready():
    """What this computer still needs, said before anything else."""
    import importlib.util as u, shutil
    miss = [n for n in ('numpy', 'skia', 'shapely') if not u.find_spec(n)]; own = os.path.exists('.venv/bin/python') and os.path.abspath(sys.prefix) != os.path.abspath('.venv')
    if sys.version_info < (3, 12) and miss: sys.exit('Pegbar needs Python 3.12 or newer, and this is %d.%d. Run:\n  python3.12 -m venv .venv\n  .venv/bin/pip install -r requirements.txt\nThen: .venv/bin/python direct.py' % sys.version_info[:2])
    if miss: sys.exit('Run it with its own Python: .venv/bin/python direct.py' if own else 'Not set up yet. Run these two, once:\n  python3.12 -m venv .venv\n  .venv/bin/pip install -r requirements.txt\nThen: .venv/bin/python direct.py')
    if not shutil.which('ffmpeg'): sys.exit('ffmpeg is missing; it writes the film. Install it (macOS: brew install ffmpeg, Debian: apt install ffmpeg) and run this again.')
def words():
    import book
    from engine import scene
    doc = scene.__doc__; print('A PAGE\n' + doc[doc.index('  title'):doc.index('`python')].rstrip() + '\n'); print('PEOPLE'); [print(f'  {k}: {a.about}') for k, a in book.actors.items()]; print('PLACES'); [print(f'  {k}: {p.about}\n    ' + '\n    '.join(p.words)) for k, p in book.places.items()]
    print('VERBS'); [print('  ' + v) for v in scene.VERBS.values()]; walks = lambda k: scene.read(f'place {next(iter(book.places))}\nshot a: 2s, wide\n{k} walks right from 0', book)[0].shots[0].cast[k].gait.v * 24 / 12.8
    print('  A walk covers in one second, in a wide shot: ' + ', '.join(f'{k} {walks(k):.0f}' for k in book.actors) + '; far, less than half of that'); print('CANNOT (cut instead)\n' + scene.LIMITS); print('FEELINGS  ' + ', '.join(scene.FEELS)); print('POSES     ' + ', '.join(scene.CAN)); print('SIZES'); [print(f'  {k}: {v}') for k, v in scene.SIZES.items()]; print('LIGHT     ' + ', '.join(scene.LIGHTS) + ' (in this order within a scene)'); print('WEATHER   ' + ', '.join(f'{w} ({k})' for k, p in book.places.items() for w in p.weather)); print('CAMERA    ' + ', '.join(scene.MOVES) + ', follow NAME (the ground runs under a walker)'); print('MUSIC     ' + ', '.join(scene.MUSIC)); print('HOLDING   ' + ', '.join(book.items)); print('SHOTS     1s to 12s each, 3s to 6s as a rule')
def voices(fn, mute):
    """A sound for every line that has none, several takes of each; the page says which is used."""
    from concurrent.futures import ThreadPoolExecutor
    from engine import voice
    k = voice.key(); jobs = [(S, e, n) for S, e in mute for n in range(1, voice.TAKES + 1) if not os.path.exists(voice.name(e.who, e.V, e.text, e.feel, n) + '.mp3')]
    print(f'{len(mute)} lines, {len(jobs)} takes to make', flush=True); bad = 0
    def one(j):
        S, e, n = j
        try: return S, e, n, voice.make(e.V, e.text, e.feel, voice.name(e.who, e.V, e.text, e.feel, n), k)
        except (RuntimeError, OSError) as b: return S, e, n, str(b)                               # one take that fails does not cost the others
    with ThreadPoolExecutor(4) as x:
        for S, e, n, b in x.map(one, jobs): bad += bool(b); print(f'  {S.name}: {e.who} "{e.text}" take {n}: ' + (f'not kept, {b}' if b else voice.name(e.who, e.V, e.text, e.feel, n) + '.mp3'), flush=True)
    print(f'Listen to them. The first of them is used unless the line ends in: take 2.' + (f' {bad} were not kept; run this again for more.' if bad else '') + f'\nNext: python direct.py {fn} --look')
def main(fn, look=False, film=False, speak=False):
    import book
    from engine import reel, scene
    if not os.path.exists(fn): sys.exit(f'there is no {fn}; there is ' + ', '.join(sorted('scenes/' + q for q in os.listdir('scenes') if q.endswith('.scene'))))
    name = os.path.splitext(os.path.basename(fn))[0]; F, bad = scene.read(open(fn).read(), book); stop = lambda b: sys.exit('Not made. Put these right and run it again:\n  ' + '\n  '.join(b))
    if bad: stop(bad)
    mute = [(S, e) for S in F.shots for e in S.said if not e.clip]
    if mute and speak: return voices(fn, mute)
    if mute: sys.exit('These lines have no voice yet:\n  ' + '\n  '.join(f'shot {S.name}: {e.who} says "{e.text}"  ({e.fn})' for S, e in mute) + f'\nMake them: python direct.py {fn} --voices   (it needs a key, see engine/voice.py)')
    if speak: print('Every line has its voice.')
    if F.notes: print('Worth a look, made all the same:\n  ' + '\n  '.join(F.notes), flush=True)
    bad = reel.make(fn, F, name, look, film)
    if bad: stop(bad)
    if not film: print(f'Next: python direct.py {fn} ' + ('--render, once every sheet looks right' if look else '--look'))
if __name__ == '__main__':
    ready()
    a = [q for q in sys.argv[1:] if not q.startswith('--')]; odd = [q for q in sys.argv[1:] if q.startswith('--') and q not in ('--look', '--render', '--voices')]
    if odd: sys.exit(f'{odd[0]} means nothing; there is --look, --render, --voices')
    if a == ['words']: words()
    elif len(a) == 1: main(a[0], '--look' in sys.argv, '--render' in sys.argv, '--voices' in sys.argv)
    else: print(__doc__)
