"""A drawn mouth that speaks, for any head whose mouth is a line (lip= in the words of the solid), from any side it is drawn from.

  stamp bo@0 640,300 0 1 mood=smile:.2,open:.8,round:.3

  open    the jaw falls and the mouth opens below its own line, 1 is a shout;  round  the corners draw in (oh, oo);  spread  they pull out (ee)
  teeth   the upper teeth come down to the lip (f, s);  tongue  it lifts behind them (l, d, th)

Nothing is drawn for this on the character: the line of the mouth at rest is the upper lip, whatever feeling bends it, and what lies below it, muzzle, cheek
and chin, goes down with the jaw. engine/speech.py says which sound needs which shape."""
import numpy as np
SHAPES = ('open', 'round', 'spread', 'teeth', 'tongue')
def able(o): return bool(o['marks'].get('lip'))
def item(kind, name, words, P, sharp=()):
    from .keys import Item
    return Item(kind, name, words, ' '.join(f'{x:.2f},{y:.2f}' + ('!' if k in sharp else '') for k, (x, y) in enumerate(P)))
def speak(D, o, w, main, mid):
    """D with its mouth open as far as w says. main: the line of the mouth, or its two halves; mid: where the nose is."""
    from .keys import resample, trace
    op, ro, sp, te, to = (min(1., max(0., w[k])) for k in SHAPES)
    if op < .02 and ro < .02 and sp < .02 or not main: return D
    A = sorted((resample(trace(D[n]), 9) for n in main), key=lambda q: q[:, 0].mean()); A = [q if q[0, 0] < q[-1, 0] else q[::-1] for q in A]; U = np.vstack([A[0]] + [q[1:] for q in A[1:]])
    x0, x1 = U[0, 0], U[-1, 0]; side = len(main) == 1 and not x0 + .15 * (x1 - x0) < mid < x1 - .15 * (x1 - x0); c = x1 if side and mid >= (x0 + x1) / 2 else x0 if side else mid if x0 < mid < x1 else (x0 + x1) / 2
    far = lambda x: np.where(x < c, (c - x) / max(1., c - x0), (x - c) / max(1., x1 - c)).clip(0, 1); yc = float(np.interp(c, U[:, 0], U[:, 1]))
    holds = [n for n, i in D.items() if i.kind == 'fill' and i.P[:, 0].min() < U[:, 0].mean() < i.P[:, 0].max() and i.P[:, 1].min() < yc < i.P[:, 1].max() and not i.opt.get('in') and i.g != 'neck']
    if not holds: return D
    mz = min(holds, key=lambda n: np.ptp(D[n].P[:, 0]) * np.ptp(D[n].P[:, 1])); P = D[mz].P; H = P[:, 1].max() - U[:, 1].max(); R = max(P[:, 0].max() - c, c - P[:, 0].min()); deep = .92 * H * op; jaw = .62 * deep
    line = lambda x: np.interp(x, [x0, x1], [U[0, 1], U[-1, 1]]); sag = float((U[:, 1] - line(U[:, 0])).max()); arch = lambda x: line(x) + (sag * .5 - .12 * deep) * (1 - far(x) ** 2)
    draw = lambda Q: np.stack([c + (Q[:, 0] - c) * (1 - .42 * ro + .10 * sp * (1 - ro)), Q[:, 1] + .85 * ro * (arch(Q[:, 0]) - Q[:, 1])], 1)              # for oh and oo the two bows of the lip run into one
    for n in main: D[n] = D[n].copy(); D[n].P = draw(D[n].P)
    g = D[mz].g
    for n, i in list(D.items()):                                                             # what lies under the mouth goes with the jaw
        if i.g != g or i.P[:, 1].max() <= yc: continue
        u = ((i.P[:, 1] - yc) / max(1., H)).clip(0, 1); u = u * u * (3 - 2 * u); v = np.exp(-((i.P[:, 0] - c) / (1.15 * R)) ** 2); D[n] = i = i.copy(); i.P = i.P + np.stack([(-1 if c >= (x0 + x1) / 2 else 1) * .35 * jaw * u * v if side else 0 * u, jaw * u * v], 1)
    if op < .05: return D
    U2 = draw(U); f = far(U[:, 0]); bow = (1 - ro) * (1 - f ** 2.3) + ro * np.sqrt(1 - f ** 2) if not side else (1 - f) ** .75; ends = np.interp(U2[:, 0], U2[[0, -1], 0], U2[[0, -1], 1]); L = np.stack([U2[:, 0], np.maximum(U2[:, 1] + .3 * deep * bow, ends + (max(0., sag) * (1 - .5 * ro) + deep) * bow)], 1); new = []; k = len(U2)
    ring = np.vstack([U2, L[1:-1][::-1] if not side else (L[1:][::-1] if c == x1 else L[:-1][::-1])]); new.append(item('fill', 'spk', ['5b1f2b', 'w=2.4', 'c=ink', f'g={D[main[0]].g}'] + ([f'in={mz}'] if side else []), ring, (0, k - 1, k) if side else (0, k - 1)))
    q = (c + (U2[0, 0] if c == x1 else U2[-1, 0])) / 2 if side else c; half = (U2[-1, 0] - U2[0, 0]) / 2; low = float(np.interp(q, L[:, 0], L[:, 1])); top = float(np.interp(q, U2[:, 0], U2[:, 1])); a = np.linspace(0, 2 * np.pi, 12, endpoint=False); lift = to * .45 * (low - top)
    if op > .16: new.append(item('fill', 'spkt', ['c9626a', 'w=0', 'in=spk', f'g={D[main[0]].g}'], np.stack([q + .62 * half * np.cos(a), low - .02 * H - lift + (.34 * (low - top) + .25 * lift) * np.sin(a)], 1)))
    t = max(.16 * min(1, op / .4), .30 * te) * H * min(1., op / .12); new.append(item('fill', 'spkh', ['f7f0e4', 'w=0', 'in=spk', f'g={D[main[0]].g}'], np.vstack([U2 - (0, 3), (U2 + np.stack([0 * f, t * (1 - f ** 4)], 1))[::-1]]), (0, k - 1, k, 2 * k - 1)))
    out = {}; first = next(n for n in D if n in o['marks']['lip'])
    for n, i in D.items():
        if n == first: out.update({j.name: j for j in new})
        out[n] = i
    D.clear(); D.update(out); return D
