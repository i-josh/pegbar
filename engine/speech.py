"""A spoken line moves the mouth, the brows and the body of whoever speaks it.

  C = clip('voices/bo_1f2e3d.mp3')          the sound and when each word is heard
  T = act(C, 24)                            for every frame of the line: the shape of the mouth (engine/mouth.py), brows, nod and breath

What a word sounds like is read from its letters, where in the word each sound lies from how long such sounds last, and how far the mouth opens from how loud
the voice is at that moment. A breath, a sigh or a laugh that is no word opens the mouth too."""
import functools, json, re, subprocess
from types import SimpleNamespace as NS
import numpy as np
SR = 24000
#            open round spread teeth tongue, and how long it lasts against the others
SOUND = dict(AH=(.90, 0, 0, 0, 0, 2.6), AE=(.72, 0, .3, 0, 0, 2.5), EH=(.52, 0, .35, 0, 0, 2.2), IH=(.36, 0, .4, 0, 0, 1.8), EE=(.32, 0, .8, .4, 0, 2.5), OH=(.68, .8, 0, 0, 0, 2.6), AW=(.74, .5, 0, 0, 0, 2.6), OO=(.32, 1, 0, 0, 0, 2.4),
             UH=(.46, 0, 0, 0, 0, 1.8), ER=(.32, .45, 0, 0, 0, 2.2), M=(0, 0, 0, 0, 0, 1.2), F=(.13, 0, 0, 1, 0, 1.1), L=(.30, 0, 0, 0, 1, 1.), TH=(.22, 0, 0, 0, .8, 1.), S=(.14, 0, .3, .9, 0, 1.2), N=(.20, 0, 0, 0, .6, .9), SH=(.20, .5, 0, .8, 0, 1.2),
             K=(.30, 0, 0, 0, 0, .8), W=(.15, .9, 0, 0, 0, .9), R=(.24, .55, 0, 0, 0, .9), H=(.36, 0, 0, 0, 0, .6))
VOWEL = {'AH', 'AE', 'EH', 'IH', 'EE', 'OH', 'AW', 'OO', 'UH', 'ER'}
ODD = {k: v.split() for k, v in dict(the='TH UH', a='UH', i='AH EE', you='EE OO', your='EE OH R', youre='EE OH R', one='W UH N', once='W UH N S', two='N OO', to='N OO', do='N OO', who='H OO', of='UH F', was='W UH S', said='S EH N', some='S UH M', come='K UH M', are='AH R', were='W ER',
       have='H AE F', give='K IH F', gone='K AW N', what='W UH N', there='TH EH R', their='TH EH R', where='W EH R', here='H EE R', been='M IH N', any='EH N EE', anything='EH N EE TH IH N', many='M EH N EE', nobody='N OH M AH N EE', somebody='S UH M M AH N EE', people='M EE M L', friend='F R EH N', love='L UH F', eyes='AH EE S', hello='H EH L OH', oh='OH', no='N OH', so='S OH', go='K OH', every='EH F R EE', ever='EH F ER', never='N EH F ER', im='AH EE M').items()}
RULES = [(re.compile(a), b.split()) for a, b in (('tion', 'SH UH N'), ('igh', 'AH EE'), ('ough', 'AW'), ('augh', 'AW'), ('eigh', 'EH EE'), ('oo', 'OO'), ('ee|ea|ie', 'EE'), ('ou|ow', 'AH OO'), ('oi|oy', 'OH EE'), ('ai|ay|ey', 'EH EE'), ('au|aw|all', 'AW L'), ('oa', 'OH'), ('ew|ue|ui', 'OO'), ('ar', 'AH R'), ('or', 'OH R'), ('er|ir|ur', 'ER'),
         ('th', 'TH'), ('sh|ch|tch', 'SH'), ('ph', 'F'), ('wh|qu', 'W'), ('kn', 'N'), ('wr', 'R'), ('ng|ck|gh', 'K'), ('a(?=[^aeiou]e$)', 'EH EE'), ('i(?=[^aeiou]e$)', 'AH EE'), ('o(?=[^aeiou]e$)', 'OH'), ('u(?=[^aeiou]e$)', 'OO'), ('y$', 'EE'), ('o$', 'OH'), ('i$', 'EE'),
         ('[mbp]+', 'M'), ('[fv]+', 'F'), ('l+', 'L'), ('[tdn]+', 'N'), ('[szc]+(?=[ei])|[sz]+', 'S'), ('j', 'SH'), ('[kgcqx]+', 'K'), ('w', 'W'), ('r+', 'R'), ('h', 'H'), ('y', 'EE'), ('a', 'AE'), ('e', 'EH'), ('i', 'IH'), ('o', 'AH'), ('u', 'UH'))]
def sounds(word):
    w = re.sub(r"[^a-z]", '', word.lower()); i = 0; out = []
    if w in ODD: return ODD[w]
    if not w: return []
    silent = w.endswith('e') and len(re.findall('[aeiouy]', w)) > 1
    while i < len(w):
        if silent and i == len(w) - 1: break
        if w[i:] == 'e' and not VOWEL & set(out): out.append('EE'); break
        m, s = next(((m, s) for r, s in RULES if (m := r.match(w, i))), (None, None))
        if not m: i += 1; continue
        out += s; i = m.end()
    if w[-1:] == 'y' and [q for q in out if q in VOWEL] == ['EE']: out = out[:-1] + ['AH', 'EE']         # my, why
    return out
@functools.lru_cache(None)
def clip(fn):
    """The sound of a take, cleaned of silence at its ends, and its words: (word, from, to) in seconds."""
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', fn, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
    q = json.load(open(fn.rsplit('.', 1)[0] + '.json')); q = q if isinstance(q, dict) else q[0]; W = [(w['text'], float(w['start']), float(w['end'])) for w in q['words'] if w.get('type', 'word') == 'word' and re.search(r'\w', w['text'])]
    n = SR // 100; e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)); e = np.convolve(e, np.ones(3) / 3, 'same'); top = max(1e-6, float(np.percentile(e, 95))); on = np.where(e > .03 * top)[0]; a = max(0, on[0] - 4); b = min(len(e), on[-1] + 12)
    return NS(x=x[a * n:b * n], e=(e / top)[a:b].clip(0, 1.2), words=[(w, s - a / 100, t - a / 100) for w, s, t in W], d=(b - a) / 100)
def level(x, sr, much=.5):
    """The quiet words come up towards the loud ones by half of what lies between them, as a sound engineer rides the fader."""
    n = sr // 50; e = np.sqrt(np.convolve(x ** 2, np.ones(3 * n) / (3 * n), 'same')) + 1e-9; top = np.percentile(e, 90); g = np.clip((top / e) ** much, .7, 2.6); g = np.where(e < .02 * top, 1., g); return x * np.convolve(g, np.ones(2 * n) / (2 * n), 'same')
def act(C, fps=24, text=''):
    """What the voice does to a face, frame by frame, from the breath before the line (T.lead frames early) to its end."""
    K = []; loud = lambda a, b: float(C.e[max(0, int(a * 100)):max(int(a * 100) + 1, int(b * 100))].max(initial=0.)); rest = (0,) * 5
    ends = [0.] + [w[2] for w in C.words]; starts = [w[1] for w in C.words] + [C.d]
    for a, b in zip(ends, starts):                                                           # between the words: shut, or open for a breath or a sigh
        if b - a < .10: continue
        s = loud(a + .05, b - .05) if b - a > .2 else 0.; K += [(a + .05, rest), ((a + b) / 2, (min(.42, .10 + .6 * s),) + rest[1:] if s > .06 else rest), (b - .05, rest)]
    for w, a, b in C.words:
        Q = sounds(w); W = [SOUND[q][5] for q in Q]; t = a
        for q, d in zip(Q, W):
            d *= (b - a) / sum(W); v = SOUND[q][:5]; g = .66 + .50 * loud(t, t + d) if q in VOWEL else 1.; v = (v[0] * g,) + v[1:]
            if q in VOWEL and d > .16 or q == 'M' and d > .05: h = .30 * d if q in VOWEL else .025; K += [(t + d / 2 - h, v), (t + d / 2 + h, (v[0] * (.85 if q in VOWEL else 1),) + v[1:])]
            else: K.append((t + d / 2, v))
            t += d
    K.append((max(C.d, K[-1][0]) + .11, rest)); K.sort(key=lambda k: k[0]); T = np.array([k[0] for k in K]); V = np.array([k[1] for k in K]); lead = 9; n = int(np.ceil(C.d * fps)) + 14; f = np.arange(-lead, n) / fps + .03                          # the mouth is there a moment before the sound
    M = np.stack([np.interp(f, T, V[:, j]) for j in range(5)], 1); M[f < 0] = 0; F = f * fps
    for t in T[(V[:, 0] == 0) & np.isin(np.arange(len(T)), [i for i, k in enumerate(K) if k[1] == SOUND['M'][:5]])]: M[np.argmin(np.abs(f - t)), 0] = 0                                                 # m, b, p: the lips meet, whatever is around them
    bump = lambda c, w: np.exp(-((F - c) / w) ** 2); nod = np.zeros(len(F)); brow = nod.copy(); bob = nod.copy(); lids = nod.copy()
    M[:, 0] = np.maximum(M[:, 0], .16 * bump(-3, 2.4)); bob += -5 * bump(-2, 4.5)                                                                                                                       # a breath before speaking
    P = [loud(a, b) for _, a, b in C.words]; m = max(P + [1e-6]); last = -99
    asks = [bool(re.search(re.escape(re.sub(r'\W', '', w)) + r'\W*\?', text, re.I)) for w, _, _ in C.words]
    for (w, a, b), p, ask in zip(C.words, P, asks):                                          # the head dips on the words that weigh, the brows go up with a question
        c = (a + min(.25, (b - a) * .5)) * fps
        if ask: brow += .75 * bump((a + b) / 2 * fps + 3, 9); nod += -3.5 * bump((a + b) / 2 * fps + 2, 8)
        elif p > .72 * m and c - last > 9 and len(re.sub(r'\W', '', w)) > 2: nod += 5.5 * bump(c + 2, 4.5); brow += .28 * bump(c, 5); last = c
    for a, b in zip(ends[1:], starts[1:]):                                                   # a sigh lets the shoulders down and the lids with them
        if b - a > .22 and loud(a + .05, b - .03) > .10: c = (a + b) / 2 * fps; bob += 7 * bump(c + 6, 8); lids += .30 * bump(c + 3, 7)
    return NS(lead=lead, n=len(F), mouth=M, nod=nod, brow=brow, bob=bob, squint=lids)
