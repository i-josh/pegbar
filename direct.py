"""A film from one page.

  python direct.py scenes/keeper.scene              read it, check it, write art/, shots/ and its sound
  python direct.py scenes/keeper.scene --look       also a sheet with three frames of every shot: out/NAME_look.png
  python direct.py scenes/keeper.scene --render     also the film: out/NAME.mp4
  python direct.py words                            everything a page can say

How a page is written: engine/scene.py. People and places: tools/book.py."""
import json, os, subprocess, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools')]
import book
from engine import scene
from engine.arms import POSES
def words():
    print('A PAGE\n' + scene.__doc__.split('\n\n')[1].rstrip() + '\n'); print('PEOPLE'); [print(f'  {k}: {a.about}') for k, a in book.actors.items()]; print('PLACES'); [print(f'  {k}: {p.about}\n    ' + '\n    '.join(p.words)) for k, p in book.places.items()]
    print('VERBS'); [print('  ' + v) for v in scene.VERBS.values()]; print('FEELINGS  ' + ', '.join(scene.FEELS)); print('POSES     ' + ', '.join(POSES)); print('SIZES'); [print(f'  {k}: {v}') for k, v in scene.SIZES.items()]; print('LIGHT     ' + ', '.join(scene.LIGHTS) + ', and rain'); print('CAMERA    ' + ', '.join(scene.MOVES) + ', follow NAME (the road runs under a walker)'); print('MUSIC     waltz, sad, quiet, none'); print('HOLDING   lantern')
def main(fn, look=False, film=False):
    name = os.path.splitext(os.path.basename(fn))[0]; F, bad = scene.read(open(fn).read(), book)
    if bad: sys.exit('Not drawn. Put these right:\n  ' + '\n  '.join(bad))
    art, js = f'art/{name}.keys', f'shots/{name}.json'
    if os.path.exists(js) and json.load(open(js)).get('scene') != fn: sys.exit(f'{js} belongs to something else; give the page another name')
    L, cuts = scene.build(F, book); open(art, 'w').write('\n'.join(L) + '\n'); wav = f'out/{name}.wav'
    json.dump(dict(title=F.title, kind='keys', art=art, scene=fn, sound=wav, fps=scene.FPS, frames=F.frames, size=[1920, 1080], fade=[14, 26], cuts=cuts), open(js, 'w'), indent=1); os.makedirs('out', exist_ok=True)
    l, p = scene.sound(F, book, wav); print(f'{F.title}: {len(F.shots)} shots, {F.frames / scene.FPS:.1f} s; sound {l:.1f} LUFS, peak {p:.1f} dB', flush=True)
    if look: fr = ','.join(str(S.at + int(S.n * k)) for S in F.shots for k in (.12, .5, .9)); subprocess.run([sys.executable, 'render.py', js, f'out/{name}_look.png', fr], check=True)
    if film: subprocess.run([sys.executable, 'render.py', js, f'out/{name}.mp4'], check=True)
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if not q.startswith('--')]
    if a == ['words']: words()
    elif len(a) == 1: main(a[0], '--look' in sys.argv, '--render' in sys.argv)
    else: print(__doc__)
