"""Acting for built characters: footsteps, turns, gaze, gestures and expressions from a list of beats per actor.
Positions are [x, depth] in head units, angles in degrees (0 faces the viewer, 90 screen right, 180 away)."""
import math, random
import numpy as np
from .geom import Spring, clamp, lerp
from .talk import EASE, EMOTE, LAG
from .cast import Actor, ARMS
from .solid import wrap
PI = math.pi; ez = EASE['inout']; EYE = 4.6                                   # camera height; 46 * the body tilt, so planted feet stay planted
def persp(z): return 1 / (1 - z / 46)
def ground(z): return EYE * (persp(z) - 1)
def pack(a): return np.array([*a[0], *a[1], *a[2], *a[3], a[4], a[5]], float)
def unpack(q): return (tuple(q[0:3]), tuple(q[3:6]), tuple(q[6:9]), tuple(q[9:12]), float(q[12]), float(q[13]))
KEYS = dict(gx=0, gy=0, lid=0, low=0, brow=0, sad=0, anger=0, smile=.35, open=0, wide=0, blush=0, press=0, pitch=0, roll=0, lean=0, side=0, drop=0, wave=0, wind=0, hip=0, cock=0, wink=0, swag=0)
def prop_x(q, f):
    """Where a rolling prop is: still, then moving off, gathering speed."""
    t = max(0, f - q.get('at', 0)); return q['x'] + q.get('speed', 0) * t + q.get('push', 0) * t * t
def solve(shot):
    N, fps = shot['frames'], shot['fps']; out = [{} for _ in range(N)]; W = {}
    for ai, (who, A) in enumerate(shot['actors'].items()):
        act = Actor(A['char']); leg = act.b['legs']; rnd = random.Random(shot.get('seed', 3) * 31 + ai); ch = {k: np.full(N, float(v)) for k, v in KEYS.items()}; arm = {k: np.tile(pack(ARMS['down']), (N, 1)) for k in 'LR'}; busy = {k: np.zeros(N) for k in 'LR'}; x = np.full(N, float(A['x'])); z = np.full(N, float(A.get('z', 0))); yaw = np.full(N, math.radians(A.get('yaw', 0))); walk = np.zeros(N); phase = np.zeros(N); hop = np.zeros(N); gaze = []; blinks = []; jabs = []; pins = {k: (np.zeros(N), None) for k in 'LR'}; hold = np.zeros(N, int)
        W_ = .26 * act.b['hips'] * act.k0; fp = lambda k, X, Z, Y: np.array([X + (1 if k == 'L' else -1) * W_ * math.cos(Y), Z - (1 if k == 'L' else -1) * W_ * math.sin(Y), Y]); plants = {k: [(0, 0, None, fp(k, x[0], z[0], yaw[0]), 0)] for k in 'LR'}
        def key(a, at, v, over, e='inout'):
            at = int(max(0, at)); 
            if at >= N: return
            if over <= 0: a[at:] = v; return
            v0 = np.array(a[at]); n = min(N - at, int(over)); t = np.array([EASE[e](q) for q in (np.arange(n) + 1) / over]); a[at:at + n] = v0 + (np.asarray(v) - v0) * (t[:, None] if a.ndim > 1 else t); a[at + n:] = v
        def step(k, a, b, X, Z, Y, lift): plants[k].append((a, b, plants[k][-1][3], fp(k, X, Z, Y), lift))
        for b in sorted(A['beats'], key=lambda b: b['at']):
            f, d, ov, e = b['at'], b['do'], b.get('over', 12), b.get('ease', 'inout'); g = min(f, N - 1)
            if d == 'walk':
                X0, Z0, (X1, Z1) = x[g], z[g], b['to']; D = math.hypot(X1 - X0, Z1 - Z0); L = b.get('step', .50 * leg * act.k0); n = max(2, round(D / L)); L = D / n; B = b.get('beat', 12); th = math.atan2(X1 - X0, Z1 - Z0); Y1 = yaw[g] if b.get('face') else yaw[g] + wrap(th - yaw[g]); key(yaw, f - 2, Y1, 10 + 12 * abs(Y1 - yaw[g]) / PI); T = n * B; u = np.clip((np.arange(N) - f) / B, 0, n); r = .9; go = lambda u: np.where(u < r, u * u / (2 * r), np.where(u > n - r, (n - r) - (n - u) ** 2 / (2 * r), u - r / 2)) / (n - r); s = go(u); i = np.arange(N) >= f; x[i], z[i] = (X0 + (X1 - X0) * s)[i], (Z0 + (Z1 - Z0) * s)[i]
                m = (np.arange(N) >= f) & (np.arange(N) < f + T); key(ch['swag'], f, b.get('swagger', 0), 6); key(ch['swag'], f + T, 0, 8); walk = np.maximum(walk, (.35 if b.get('face') else 1) * np.clip(np.minimum((np.arange(N) - f) / 7, (f + T - np.arange(N)) / 7), 0, 1)); first = b.get('first', 'L'); phase[m] = u[m] + (0 if first == 'L' else 1)
                for j in range(n): k = first if j % 2 == 0 else ('R' if first == 'L' else 'L'); q = min(1.0, float(go(np.array(j + 1.0))) + .5 / n) if j < n - 1 else 1.0; step(k, f + j * B, f + (j + 1) * B, X0 + (X1 - X0) * q, Z0 + (Z1 - Z0) * q, Y1, .34 * leg / 3.7)
                k = 'R' if (first if (n - 1) % 2 == 0 else ('R' if first == 'L' else 'L')) == 'L' else 'L'; step(k, f + T, f + T + 9, X1, Z1, Y1, .16)
            elif d == 'turn':
                Y0 = yaw[g]; Y1 = Y0 + (math.radians(b['by']) if 'by' in b else wrap(math.radians(b['to']) - Y0)); abs(Y1 - Y0) > 3.3 and gaze.extend([(f, dict(ahead=1)), (f + ov - 8, dict(to=math.degrees(Y1)))]); key(yaw, f, Y1, ov, e); n = max(2, int(round(abs(Y1 - Y0) / 1.0))); n += n % 2; lead = 'L' if Y1 > Y0 else 'R'; sd = ov / n
                for j in range(n): k = lead if j % 2 == 0 else ('R' if lead == 'L' else 'L'); q = EASE[e](min(1, (j + 1.6) / n)) if j < n - 2 else 1; step(k, f + j * sd, f + (j + 1) * sd + 1, x[g], z[g], Y0 + (Y1 - Y0) * q, .15)
            elif d == 'look': gaze.append((f, b)); b.get('blink') and blinks.append(f)
            elif d == 'emote': [key(ch[c], f + LAG.get(c, 0), v, ov, e) for c, v in EMOTE[b['name']].items()]
            elif d == 'arms':
                for k in {'both': 'LR', 'left': 'L', 'right': 'R'}[b.get('side', 'both')]: key(arm[k], f + (2 if k == 'R' and b.get('side', 'both') == 'both' else 0), pack(ARMS[b['pose']]), ov, e); key(busy[k], f, 0 if b['pose'] == 'down' else 1, ov)
                key(ch['wave'], f + ov - 4, 1 if b['pose'] == 'wave' else 0, 6)
            elif d == 'hop':
                h, n = b.get('height', .6), b.get('air', 11); key(ch['drop'], f, .34, 5); key(ch['drop'], f + 5, 0, 4, 'out'); t = np.arange(n) / (n - 1); a, b_ = f + 7, min(N, f + 7 + n); hop[a:b_] = np.maximum(hop[a:b_], (4 * h * t * (1 - t))[:b_ - a]); key(ch['drop'], f + 7 + n, .30, 4, 'out'); key(ch['drop'], f + 12 + n, 0, 9)
            elif d == 'jab': jabs.append((f, {'both': 'LR', 'left': 'L', 'right': 'R'}[b.get('side', 'both')], b.get('by', 1)))
            elif d == 'pin': k = {'left': 'L', 'right': 'R'}[b['side']]; pins[k] = (pins[k][0], b.get('prop') and b or pins[k][1]); key(pins[k][0], f, 1, ov, e); key(pins[k][0], b['until'], 0, 9); key(busy[k], f, 1, ov)
            elif d == 'hold': hold[f:] = {'left': 1, 'right': 2, None: 0}[b['side']]
            elif d == 'blink': blinks.append(f)
            else: key(ch[d], f, b['value'], ov, e)
        f = rnd.randint(18, 50)
        while f < N: all(abs(f - b) > 24 for b in blinks) and blinks.append(f); f += rnd.randint(50, 100)
        B_ = np.zeros(N)
        for b in blinks:
            for i, v in enumerate((.45, 1, 1, .6, .2)):
                if b + i < N: B_[b + i] = v
        W[who] = dict(act=act, ch=ch, arm=arm, busy=busy, x=x, z=z, yaw=yaw, walk=walk, phase=phase, hop=hop, gaze=gaze, B=B_, plants=plants, jabs=jabs, pins=pins, hold=hold, ph=rnd.uniform(0, 6))
    for who, w in W.items():
        act, ch = w['act'], w['ch']; S = {}
        for f in range(N):
            t = f / fps; p = {k: float(a[f]) for k, a in ch.items()}; Y, X, Z, wk = float(w['yaw'][f]), float(w['x'][f]), float(w['z'][f]), float(w['walk'][f]); u = w['phase'][f]; osc = math.sin(PI * u); foot = {}; si = math.sin
            for k in 'LR':
                P = w['plants'][k]; q = [o for o in P if o[0] <= f][-1]; prev = [o for o in P if o[1] <= f][-1][3]
                if q[2] is not None and f < q[1]: v = (f - q[0]) / max(1e-6, q[1] - q[0]); a = ez(clamp(v * 1.06)); pos = lerp(q[2], q[3], a); y = -q[4] * si(PI * clamp(v * 1.02)) ** .9 * (1.25 - .5 * v); big = q[4] > .2; tip = (.62 * (1 - v / .42) if v < .42 else -.34 * si(PI * (v - .42) / .58)) if big else .18 * si(PI * v)
                else: pos, y, tip = q[3] if f >= q[1] or q[2] is None else prev, 0.0, 0.0; nx = [o for o in P if o[0] > f]; (nx and nx[0][4] > .2 and nx[0][0] - f < 4) and (tip := .62 * (1 - (nx[0][0] - f) / 4))
                foot[k] = (np.array([(pos[0] - X) / act.k0, y - w['hop'][f], (pos[1] - Z) / act.k0]), float(pos[2] - Y), float(tip))
            spread = max(math.hypot(*(foot['L'][0][[0, 2]])), math.hypot(*(foot['R'][0][[0, 2]]))); leg = act.b['legs']; ll = leg - .27; need = ll - math.sqrt(max(.1, (ll * 1.004) ** 2 - max(0, spread - .1) ** 2)); br = .5 + .5 * si(t * 1.7 + w['ph'])
            sw_ = float(ch['swag'][f]); tgt = Y; g = [q for q in sorted(w['gaze'], key=lambda q: q[0]) if q[0] <= f]; pit = 0.0
            if g:
                b = g[-1][1]
                if b.get('at_') or b.get('who'): o = W[b.get('who')]; dx, dz = o['x'][f] - X, o['z'][f] - Z; tgt = math.atan2(dx, max(dz, -40) + (.0)); hh = lambda q: q.height - .9; pit = clamp((hh(act) * act.k0 - hh(o['act']) * o['act'].k0) / max(1.5, math.hypot(dx, dz)), -.9, .9)
                elif b.get('prop'): pr = shot['props'][b['prop']]; tgt = math.atan2(prop_x(pr, f) - X, max(2.0, pr['z'] - Z + 2.5)); pit = b.get('pitch', 0)
                elif b.get('ahead'): tgt = Y
                else: tgt = math.radians(b.get('to', 0)); pit = b.get('pitch', 0)
            true = wrap(tgt); ch_ = math.radians(shot.get('cheat', 90))                       # screen acting: faces turn toward the camera and the eyes do the rest
            if shot.get('cheat') and ch_ < abs(true) < PI * .75 and g and not g[-1][1].get('ahead'): tgt = math.copysign(ch_, true)
            S['cheat'] = lerp(S.get('cheat', 0.0), wrap(true - tgt), .25)
            rel = clamp(wrap(tgt - Y), -1.35, 1.35); D = np.array([rel, pit]); 
            if 'g' not in S: S.update(h=Spring(D * .8, 1.9, .82, fps), g=Spring(D, 6.5, .95, fps), hip=Spring(0, 4, .8, fps), hair=None, arm={k: Spring(w['arm'][k][0], 4.4, .62, fps) for k in 'LR'}, tw=Spring(0, 3.5, .8, fps))
            S['D'] = lerp(S.get('D', D), D, .45); D = S['D']
            G, H = S['g'].step(D), S['h'].step(D * .82); p['gx'] = float(np.clip(ch['gx'][f] + 1.1 * S.get('cheat', 0) + 1.7 * si(G[0] - H[0]) + .05 * si(t * 1.3 + w['ph'] * 5), -1, 1)); p['gy'] = float(np.clip(p['gy'] + 1.2 * (G[1] - H[1] * .7), -1, 1)); p['pitch'] = p['pitch'] + float(H[1]) + .10 * wk * abs(osc); p['lid'] = max(p['lid'], float(w['B'][f])) if w['B'][f] else p['lid']; p['lid'] += .10 * max(0, p['gy'])
            hipx = S['hip'].step((.10 if u % 2 < 1 else -.10) * wk * (-1) * (1 + 1.3 * sw_)) + float(ch['hip'][f]); tw = float(S['tw'].step(.16 * math.cos(PI * u) * wk * (1 + 1.1 * sw_))); p['lean'] += (.05 - .17 * sw_) * wk + .05 * sw_ * wk * abs(osc) + .008 * si(t * .8 + w['ph']); p['side'] += .010 * si(t * .62 + w['ph'] * 2) + .02 * wk * osc; p['roll'] += .012 * si(t * .9 + w['ph']) - .02 * wk * osc
            p['drop'] = max(0, need) + p['drop'] - w['hop'][f] - .025 * br * (1 - wk) - .05 * wk * abs(osc) + .16 * sw_ * wk * max(0, math.cos(2 * PI * u)) ; p['pitch'] += .10 * sw_ * wk * math.cos(2 * PI * u)
            for k, sg in (('L', 1), ('R', -1)):
                q = S['arm'][k].step(w['arm'][k][f]).copy(); sw = -sg * math.cos(PI * u) * wk * (1 - w['busy'][k][f]); q[2] += sw * .95 * act.b['arms']; q[0] += .22 * sw_ * wk; q[1] -= .30 * sw_ * wk; q[9:12] += .4 * sw_ * wk; q[1] -= abs(sw) * .22; q[5] += sw * .5; q[1] += .03 * br * (1 - w['busy'][k][f])
                if p['wave'] > 0 and w['busy'][k][f] > .5 and w['arm'][k][f][1] < 0: o = si(t * 13); q[0] += .22 * o * p['wave']; q[3] += .45 * o * p['wave']
                if p['wind'] > 0: o = t * 13 + (0 if k == 'L' else PI * .8); q[0] += (.35 * math.cos(o)) * p['wind']; q[1] += .75 * si(o) * p['wind']; q[4] += .8 * si(o) * p['wind']
                for jf, js, jb in w['jabs']:
                    if k in js and 0 <= f - jf < 12: v = f - jf; e_ = jb * (v / 2 if v < 2 else math.exp(-(v - 2) / 2.6)); q[4] -= .75 * e_; q[1] -= .26 * e_; q[2] -= .20 * e_
                p['arm' + k] = unpack(q); W_p, b_ = w['pins'][k]
                if W_p[f] > 0: pr = shot['props'][b_['prop']]; p['pin' + k] = (float(W_p[f]), ((prop_x(pr, f) + b_['off'][0] - X) / act.k0, -b_['off'][1] / act.k0, (pr['z'] + b_['off'][2] - Z) / act.k0))
            p.update(hop=float(w['hop'][f]), yaw=Y, head=Y + float(H[0]), twist=tw, feet=foot, hipx=float(hipx), x=X, z=Z); hp = np.array([X + 2.0 * math.sin(p['head']) * .3 + p['roll'] * 2 + p['side'] * 3, p['drop']])
            cp = X / act.k0 + float(hipx) * math.cos(Y) + p['side'] * 1.5; S.setdefault('cloth', Spring(cp, 2.6, .30, fps)); p['cloth'] = float(np.clip((S['cloth'].step(cp) - cp) * .45, -.26, .26)); p['hold'] = (None, 'L', 'R')[w['hold'][f]]
            if S['hair'] is None: S['hair'] = Spring(hp, 2.4, .38, fps)
            hv = (S['hair'].step(hp) - hp) * .55; ang = -(S.get('ly', p['head']) - p['head']) ; S['ly'] = p['head']; p['hx'], p['hy'] = float(np.clip(hv[0] - ang * .9 * math.cos(p['head']), -.30, .30)), float(np.clip(hv[1], -.2, .2)); out[f][who] = p
    return out
def check(shot):
    """Pops, sliding feet and lost hands over the whole shot."""
    P = solve(shot); bad = 0; cuts = {c['from'] for c in shot['cuts']}
    for who in shot['actors']:
        k0 = Actor(shot['actors'][who]['char']).k0
        for nm, get, lim in (('root', lambda p: (p['x'], p['z']), .10), ('height', lambda p: (p['drop'],), .30), ('head turn', lambda p: (p['head'],), .14), ('left hand', lambda p: p['armL'][0], .30), ('right hand', lambda p: p['armR'][0], .30)):
            a = np.array([get(f[who]) for f in P], float); j = np.sqrt((np.diff(a, 2, axis=0) ** 2).sum(1)); w = np.where(j > lim)[0]; bad += len(w)
            for f in w[:3]: print(f'POP {who} {nm} frame {f + 1}: {j[f]:.2f}')
        for k in 'LR':
            q = np.array([[f[who]['feet'][k][0][0] * k0 + f[who]['x'], f[who]['feet'][k][0][1], f[who]['feet'][k][0][2] * k0 + f[who]['z']] for f in P]); down = (q[1:, 1] > -.004) & (q[:-1, 1] > -.004); s = np.hypot(np.diff(q[:, 0]), np.diff(q[:, 2])); w = np.where(down & (s > .05))[0]; bad += len(w); len(w) and print(f'SLIDE {who} {k} frame {w[0]}: {s[w[0]]:.2f}')
    print('issues:', bad)
def flicker(job):
    """Draws one actor alone on every frame and looks for a drawing that jumps, or differs from both its neighbours while they agree.
    The second test is done with jump height taken out: a body looks the same just before and just after the top of a jump."""
    import skia; from .draw import col
    shot, who = job; act = Actor(shot['actors'][who]['char']); P = solve(shot); H = 210; k = (H - 54) / act.height; F, R = [], []; cuts = {c['from'] for c in shot['cuts']}
    def shot_(p, up): s = skia.Surface(150, H); c = s.getCanvas(); c.clear(col('#6fae7a')); act.draw(c, p, (75, H - 8 + up * k), k); return s.toarray()[..., :3].astype(np.int16)
    for p in P: q = p[who]; F.append(shot_(q, q['hop'])); R.append(shot_(q, 0) if q['hop'] else F[-1])
    d = np.array([np.abs(b - a).mean() for a, b in zip(F, F[1:])]); real = np.array([np.abs(b - a).mean() for a, b in zip(R, R[1:])]); d2 = np.array([np.abs(b - a).mean() for a, b in zip(F, F[2:])]); bad = {}
    for i in range(1, len(F) - 1):
        lo = min(d[i - 1], d[i])
        if lo > 1.0 and lo > 1.15 * d2[i - 1]: bad[i] = f'FLICKER {who} frame {i}: {lo:.2f} from both neighbours, which differ by {d2[i - 1]:.2f}'
    for i in range(len(d)):
        near = np.median(np.concatenate([real[max(0, i - 4):i], real[i + 1:i + 5]]))
        if real[i] > 2.4 * near + 1.5: bad.setdefault(i + 1, f'JUMP {who} frame {i + 1}: {real[i]:.2f} against {near:.2f} nearby')
    return who, [bad[k] for k in sorted(bad)]
def check_drawing(shot):
    from multiprocessing import Pool
    with Pool(min(5, len(shot['actors']))) as pool: R = pool.map(flicker, [(shot, w) for w in shot['actors']])
    for who, b in R: print('\n'.join(b[:8] + ([f'... {len(b) - 8} more for {who}'] if len(b) > 8 else [])) or f'{who}: every drawing follows from the last')
    print('drawing issues:', sum(len(b) for _, b in R))
if __name__ == '__main__':
    import json, sys; S_ = json.load(open(sys.argv[1])); check(S_); check_drawing(S_)
