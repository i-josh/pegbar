"""Loose cloth and long hair for fighters: chains of points that trail the body, blown by wind. Solved once for a whole shot."""
import math
import numpy as np
from .body import V
UNIT = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def anchor(S, spec, D):
    """Where the cloth is sewn on, and which way it hangs off."""
    J, R = S['J'], S['R']; w = spec['from']
    if w == 'neck': B = R['chest']; return (J['top'] + B[1] * .05 + B[0] * -.055 + B[2] * spec.get('left', .03))[None], (-B[0])[None]
    if w == 'crown': B = R['head']; r = .106; f, u, l = spec['at']; return (J['head'] + (B[0] * f + B[1] * u + B[2] * l) * r)[None], (-B[0] * .8 + B[1] * .3)[None]
    B = R['pelvis']; h, a, b = spec.get('ring', (.06, .125, .10)); ph = np.radians(spec['round']); P = J['hip'] + B[1] * h + np.sin(ph)[:, None] * B[2] * a + np.cos(ph)[:, None] * B[0] * b; return P, np.sin(ph)[:, None] * B[2] + np.cos(ph)[:, None] * B[0]
def turn(o, a, d):
    """Offsets o carried by the rotation that swings direction a onto each d."""
    x = np.cross(a, d); return o + np.cross(x, o) + np.cross(x, np.cross(x, o)) / np.maximum(1 + d @ a, .3)[..., None]
def soften(X, w, ax):
    k = np.exp(-.5 * (np.arange(-4, 5) / w) ** 2); k /= k.sum(); X = np.moveaxis(X, ax, 0); q = np.pad(X, ((4, 4),) + ((0, 0),) * (X.ndim - 1), 'edge'); return np.moveaxis(sum(k[i] * q[i:i + len(X)] for i in range(9)), 0, ax)
def drape(spec, X, S):
    """One clean surface from many loose strands: the simulation says how the cloth swings, this spreads the swing across the panels, fans them out from the waist and lays folds in the hem. It cannot turn inside out."""
    A, O = anchor(S, spec, None); n = X.shape[1] - 1; L = spec['length'] / n; T = X[:, 1:] - X[:, :-1]; T = soften(soften(UNIT(T), spec.get('spread', 2.6), 0), .8, 1); d = UNIT(T); u = (np.arange(n) + 1) / n
    fold = np.sin(np.arange(len(A)) * math.pi * spec.get('folds', .9))[:, None] * u * spec.get('fold', .13); D = UNIT(d + turn(np.broadcast_to(O[:, None], d.shape), -S['R']['pelvis'][1], d) * (spec.get('fan', .30) + fold)[..., None]); Y = np.concatenate([A[:, None], A[:, None] + np.cumsum(D * L, 1)], 1)
    for _ in range(10):
        p = np.zeros_like(Y)
        for i, j, r in LIMBS:
            a = S['J'][i]; ab = S['J'][j] - a; t = np.clip(((Y - a) @ ab) / (ab @ ab), 0, 1)[..., None]; q = Y - a - ab * t; m = np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9; p += q / m * np.maximum(0, r - m)
        p[:, 0] = 0; Y = Y + (.5 * p + .8 * soften(soften(p, 1., 0), 1., 1)); Y[:, 0] = A; T = Y[:, 1:] - Y[:, :-1]; T = .4 * T + .6 * soften(soften(T, .9, 0), .7, 1); Y[:, 1:] = A[:, None] + np.cumsum(UNIT(T) * np.clip(np.linalg.norm(T, axis=-1, keepdims=True), .85 * L, 1.12 * L), 1)
    Y[..., 1] = np.maximum(Y[..., 1], .012); return Y
def simulate(solve_at, frames, specs, D, wind, cuts=(), sub=4, floor=0.012):
    """solve_at(t) -> skeleton. Returns per frame {name: [chain, link, 3]}."""
    out = [{} for _ in range(frames)]; dt = 1 / 24 / sub
    for spec in specs:
        n, L = spec['links'], spec['length'] / spec['links']; X = Y = None; G = V(0, -9.8 * spec.get('weight', .55), 0); air = spec.get('air', 2.6)
        def reset(t, warm=True):
            A, O = anchor(solve_at(t), spec, D); return np.stack([A + (O * .25 + V(0, -.9, 0)) * L * i for i in range(n + 1)], 1)
        def step(X, Y, t, real):
            S = solve_at(t); A, O = anchor(S, spec, D); W = wind(real); u = np.arange(n + 1) / n; ph = real * 5.2 * spec.get('flap', 1); wav = np.sin(ph - u * 7 + np.arange(len(A))[:, None] * spec.get('ripple', .35))[..., None] * V(.0, .55, .8) + np.sin(ph * 1.7 - u * 11)[None, :, None] * V(0, .3, -.3)
            vel = (X - Y) / dt; vel = np.clip(vel, -16, 16); acc = G + ((W + wav * np.linalg.norm(W) * .55) - vel) * air; N = X + vel * dt + acc * dt * dt; N[:, 0] = A; Lk = L
            for _ in range(spec.get('iters', 7)):
                d = N[:, 1:] - N[:, :-1]; m = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; k = d * (1 - Lk / m) * .5; N[:, :-1] += k; N[:, 1:] -= k; N[:, 0] = A
                b = N[:, 2:] - N[:, :-2]; m = np.linalg.norm(b, axis=-1, keepdims=True) + 1e-9; s = np.maximum(0, 1 - 2 * Lk * spec.get('stiff', .72) / m) * 0 + np.minimum(0, 1 - 2 * Lk * spec.get('stiff', .72) / m) * .40; N[:, :-2] += b * s; N[:, 2:] -= b * s
                if len(A) > 1:
                    d = N[1:] - N[:-1]; m = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; w0 = np.linalg.norm(A[1:] - A[:-1], axis=-1)[:, None, None] * (1 + u[None, :, None] * spec.get('flare', .8)); k = d * (1 - w0 / m) * .35; N[:-1] += k; N[1:] -= k; N[:, 0] = A
                b = N[:, 3:] - N[:, :-3]; m = np.linalg.norm(b, axis=-1, keepdims=True) + 1e-9; s = np.minimum(0, 1 - 3 * Lk * spec.get('stiff', .72) * .88 / m) * .3; N[:, :-3] += b * s; N[:, 3:] -= b * s; N[:, 0] = A
                for a, b_, r in [(S['J'][i], S['J'][j], r) for i, j, r in LIMBS] + ([(S['J']['head'], S['J']['head'] + 1e-3, .175)] if spec['from'] == 'neck' else []):                                  # keep out of the body
                    ab = b_ - a; t_ = np.clip(((N - a) @ ab) / (ab @ ab), 0, 1)[..., None]; q = N - (a + ab * t_); m = np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9; push = np.maximum(0, r - m) * .95; push[:, 0] = 0; N += q / m * push
                if spec['from'] == 'neck' and S['R']['chest'][1][1] > .4:                    # a scarf thrown forward by a sudden stop slides off behind the shoulders; it does not wrap the head
                    F, U = S['R']['chest'][0], S['R']['chest'][1]; q = N - S['J']['top']; over = np.maximum(0, q @ U - .04 - .8 * np.maximum(0, -(q @ F) - .06))[..., None]; over[:, 0] = 0; N -= (U * .5 + F * .5) * over * .5
                N[..., 1] = np.maximum(N[..., 1], floor); N[:, 0] = A
            B = N.copy()
            for i in range(1, n + 1): d = N[:, i] - N[:, i - 1]; m = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; N[:, i] = N[:, i - 1] + d * np.minimum(1, 1.06 * L / m)      # cloth does not stretch, however fast the body goes
            return N, X + (N - B) * .92                                                # the correction moves cloth without throwing it
        for f in range(frames):
            if X is None or f in cuts:
                X = reset(f); Y = X.copy()
                for i in range(70): X, Y = step(X, Y, f, (f - 70 / sub + i / sub) / 24)
            else:
                for i in range(sub): X, Y = step(X, Y, f - 1 + (i + 1) / sub, (f - 1 + (i + 1) / sub) / 24)
            out[f][spec['name']] = drape(spec, X, solve_at(f)) if len(X) > 1 else X.copy()
    return out
LIMBS = (('hip', 'top', .15), ('Rhp', 'Rkn', .128), ('Lhp', 'Lkn', .128), ('Rkn', 'Ran', .105), ('Lkn', 'Lan', .105))
def faults(spec, X, S):
    """What is wrong with one frame of cloth: share folded back through itself, deepest cut into the body (m), and the longest link against its length."""
    X = np.asarray(X, float); T = UNIT(X[:, 1:] - X[:, :-1]); long = float(np.linalg.norm(X[:, 1:] - X[:, :-1], axis=-1).max() * spec['links'] / spec['length'])
    if len(X) > 1:
        a = X[1:, :-1] - X[:-1, :-1]; N = UNIT(np.cross(a + X[1:, 1:] - X[:-1, 1:], T[1:] + T[:-1])); fold = max(np.mean((N[1:] * N[:-1]).sum(-1) < -.1), np.mean((N[:, 1:] * N[:, :-1]).sum(-1) < -.1))
    else: fold = np.mean((T[:, 1:] * T[:, :-1]).sum(-1) < .1)
    deep = 0.
    for i, j, r in LIMBS:
        a, b = S['J'][i], S['J'][j]; ab = b - a; Q = X[:, 2:].reshape(-1, 3); t = np.clip((Q - a) @ ab / (ab @ ab), 0, 1)[:, None]; deep = max(deep, r * .75 - float(np.linalg.norm(Q - a - ab * t, axis=1).min()))
    return float(fold), deep, long
def check(spec, Xs, Ss):
    """Problems over a whole shot. Hanging wrong is judged over two seconds: cloth may fly up in a fall but must come down again."""
    out = []; F = np.array([faults(spec, X, S) for X, S in zip(Xs, Ss)]); n = spec['name']; run = lambda b: [(g[0], len(g)) for g in np.split(np.where(b)[0], np.where(np.diff(np.where(b)[0]) > 1)[0] + 1) if len(g)]
    for b, k, w in ((F[:, 0] > .10, 2, 'folds through itself'), (F[:, 1] > .04, 2, 'cuts into the body'), (F[:, 2] > 1.25, 1, 'stretches')): out += [f'CLOTH {n} {w} from frame {f} for {c}' for f, c in run(b) if c >= k]
    up = np.array([float(np.mean(UNIT(X[:, -1] - X[:, 0])[:, 1])) for X in Xs]); return out + [f'CLOTH {n} hangs upward from frame {f} for {c}' for f, c in run(up > .35) if c > 48]
