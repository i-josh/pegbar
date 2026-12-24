"""Turns directions ("walk to", "look at", "take") into a solved pose for every frame.

The agent writes beats; anticipation, weight, gaze, follow-through and planted feet are the engine's job."""
import math
import numpy as np
from .geom import V, lerp, clamp, smooth, rot, norm, ik, spline, Spring, Chain
from .timeline import Timeline, Track

FACE = dict(open=1.0, squint=0.0, happy=0.0, brow=0.0, brow_tilt=0.0, m_open=0.0, m_smile=0.35, m_w=0.17, m_round=0.0, pupil=1.0, blush=0.35)
EMOTE = {
    'content':  {},
    'curious':  dict(open=1.05, brow=.35, brow_tilt=.12, m_smile=.12, m_w=.11),
    'startled': dict(open=1.28, brow=.95, m_open=.55, m_round=.9, m_smile=0, m_w=.09, pupil=.74),
    'wonder':   dict(open=1.18, brow=.7, m_open=.42, m_smile=.7, m_w=.15, pupil=1.16, blush=.6),
    'held':     dict(open=1.12, brow=.55, brow_tilt=.25, m_smile=.1, m_w=.08, pupil=1.0, blush=.7),
    'delight':  dict(open=1.0, squint=.4, brow=.6, m_open=.85, m_smile=1.0, m_w=.24, pupil=1.12, blush=.95),
    'laugh':    dict(open=0.0, happy=1.0, squint=.5, brow=.65, m_open=1.0, m_smile=1.0, m_w=.25, blush=1.0),
    'warm':     dict(open=.94, squint=.28, brow=.3, brow_tilt=.1, m_smile=.95, m_w=.21, pupil=1.12, blush=.8),
}
HANDS = {  # offsets from the neck, in body space: (near, far)
    'chest': (V(36, 57), V(54, 50)), 'cheeks': (V(-4, 8), V(82, 6)), 'reach': (V(20, 74), V(104, 6)), 'wave': (V(10, 84), V(110, -4)),
}
BASE = dict(FACE, look=0.0, yaw=.55, pitch=0.0, roll=0.0, lean=0.0, crouch=0.0, stretch=1.0, blink=0.0,
            hand_n=0.0, hand_f=0.0, bob=0.0, walk=0.0, lift=0.0, shake=0.0)
ANK = 24.0; HEEL = V(-15, 24); TOE = V(30, 24); LEG = 69.0; ARM = 43.0

class Feet:
    def __init__(self, x):
        self.sw = {'near': [], 'far': []}; self.pos = {'near': x - 20, 'far': x + 24}
        self.first = dict(self.pos)
    def walk(self, at, x0, to, step, T):
        n = max(3, round((to + 24 - x0) / step) + 1); s = (to + 24 - x0) / (n - 1)
        for i in range(n):
            foot = 'near' if (n - 1 - i) % 2 == 0 else 'far'
            if i == 0:
                self.pos[foot] = x0 - s; self.pos['far' if foot == 'near' else 'near'] = x0
                self.first = dict(self.pos)
            t1 = at + (i + 1) * T; last = i == n - 1
            x1 = to - 20 if last else x0 + s * (i + 1)
            self.sw[foot].append((t1 - T + 2, t1, self.pos[foot], x1, last)); self.pos[foot] = x1
        return at + n * T, s
    @staticmethod
    def planted(x, ang):
        P = TOE if ang > 0 else HEEL
        return V(x, -ANK) + P + rot(-P, ang)
    def at(self, foot, f):
        """-> ankle position, foot angle, planted?"""
        x = self.first[foot]
        for t0, t1, x0, x1, last in self.sw[foot]:
            roll = .7 if not last else .45
            if f < t0:
                r = smooth((f - (t0 - 4)) / 4) * roll
                a = r if f > t0 - 4 else 0.0
                return self._land(foot, f, x0, t0, a)
            if f < t1:
                u = (f - t0) / (t1 - t0); A = self.planted(x0, roll); c1 = -.32 if not last else 0.0; B = self.planted(x1, c1)
                e = lerp(u, smooth(u), .65)
                p = V(lerp(A[0], B[0], e), lerp(A[1], B[1], smooth(u)) - (17 if not last else 9) * math.sin(math.pi * u ** .85))
                ang = np.interp(u, [0, .22, .7, 1], [roll, roll * 1.15, -.1 if not last else .1, c1])
                return p, float(ang), False
            x = x1
        return self._land(foot, f, x, 1e9, 0.0)
    def _land(self, foot, f, x, t0, a):
        if a == 0.0:
            for s0, s1, _, x1, last in self.sw[foot]:
                if s1 <= f < s1 + 3 and not last: a = -.32 * (1 - (f - s1) / 3) ** 2
        return self.planted(x, a), a, True

def compile_shot(shot):
    """Beats -> channels."""
    A = shot['actor']; tl = Timeline(BASE); feet = Feet(A['x']); x = A['x']
    pose_n, pose_f = [(0, 'chest')], [(0, 'chest')]
    walk = None
    for b in sorted(shot['beats'], key=lambda b: b['at']):
        f, do = b['at'], b['do']; over = b.get('over', 8); amt = b.get('amount', 1.0)
        if do == 'walk':
            end, s = feet.walk(f, x, b['to'], b.get('step', 104), b.get('beat', 11)); walk = (f, end, b.get('beat', 11), s); x = b['to']
            tl['walk'].key(f, 1).to(end - 9, end + 5, 0); tl['lean'].key(f, .075)
            tl['lean'].to(end - 12, end - 2, -.05).to(end - 2, end + 5, .05).to(end + 5, end + 14, 0)      # brake, rock forward, settle
            tl['crouch'].to(end - 3, end + 2, 9, 'out').to(end + 2, end + 13, 0)
        elif do == 'look': tl['look'].to(f, f + over, b.get('weight', 1.0))
        elif do == 'emote':
            for k, v in {**FACE, **EMOTE[b['name']]}.items(): tl[k].to(f, f + over, v, b.get('ease', 'out'))
        elif do == 'blink': tl['blink'].to(f, f + 2, 1, 'linear').to(f + 3, f + 3 + b.get('open', 4), 0, 'out')
        elif do == 'take':                                                                    # squash, pop, settle
            tl['blink'].to(f, f + 3, 1, 'linear').to(f + 5, f + 7, 0, 'out')
            tl['pitch'].to(f, f + 4, -.26).to(f + 5, f + 11, .16).to(f + 13, f + 22, 0)
            tl['stretch'].to(f, f + 4, 1 - .075 * amt).to(f + 5, f + 10, 1 + .06 * amt).to(f + 11, f + 21, 1)
            tl['crouch'].to(f, f + 4, 13 * amt).to(f + 4, f + 10, -4 * amt).to(f + 11, f + 20, 0)
            tl['lean'].to(f, f + 4, .06).to(f + 5, f + 11, -.12 * amt).to(f + 16, f + 30, -.03)
        elif do == 'hands':
            for side, arr in (('hand_n', pose_n), ('hand_f', pose_f)):
                if b.get('side', 'both') in ('both', 'near' if side == 'hand_n' else 'far'):
                    d = 0 if side == 'hand_f' else 2                                          # never move both arms together
                    if b['pose'] == 'down': tl[side].to(f + d, f + d + over, 0)
                    else: arr.append((f + d, b['pose'], over)); tl[side].to(f + d, f + d + over, 1, 'over' if tl[side].at(f) < .5 else 'inout')
        elif do == 'giggle':
            n = b.get('count', 4); T = b.get('beat', 6)
            for i in range(n):
                a = amt * (1 - .13 * i); g = f + i * T
                tl['crouch'].to(g, g + T // 2, 6 * a).to(g + T // 2, g + T, -2 * a)
                tl['stretch'].to(g, g + T // 2, 1 - .02 * a).to(g + T // 2, g + T, 1 + .012 * a)
            tl['crouch'].to(f + n * T, f + n * T + 6, 0); tl['stretch'].to(f + n * T, f + n * T + 6, 1)
        elif do in BASE: tl[do].to(f, f + over, b['value'], b.get('ease', 'inout'))
        else: raise ValueError(f'unknown direction: {do}')
    return tl, feet, walk, (pose_n, pose_f)

def hand_pose(arr, f, i):
    v = HANDS[arr[0][1]][i]
    for a in arr[1:]: v = lerp(v, HANDS[a[1]][i], smooth((f - a[0]) / a[2]))
    return v

def solve(shot):
    fps, N = shot['fps'], shot['frames']; tl, feet, walk, hp = compile_shot(shot)
    pr = shot['prop']; keys = np.array(pr['path'], float)
    fly = np.stack([np.interp(np.arange(N), *_dense(keys, k)) for k in (1, 2)], 1)
    land = pr.get('land')
    mean = np.array([(feet.at('near', f)[0][0] + feet.at('far', f)[0][0]) / 2 for f in range(-12, N + 12)])
    g = np.exp(-.5 * (np.arange(-9, 10) / 3.0) ** 2); g /= g.sum()
    hipx = np.convolve(mean, g, 'same')[12:-12] - 2
    hv = np.gradient(np.gradient(hipx)); out = []; nose = V(0, -330); S = {}
    want = None; saccade = -99
    for f in range(N):
        c = tl.at(f); t = f / fps
        # ---- hips and legs
        bob = 0.0
        if walk:
            ph = ((f - walk[0]) / walk[2]) % 1; bob = 5.5 * math.cos(2 * math.pi * (ph - .16)) * c['walk']
        hip = V(hipx[f] + 5 * c['walk'], -157 + bob + c['crouch'] + .8 * math.sin(t * 2.4))
        legs = {}; F = {k: feet.at(k, f) for k in ('near', 'far')}
        for k, ox in (('near', -9), ('far', 11)):
            a = F[k][0]; dx = a[0] - (hip[0] + ox); need = a[1] - math.sqrt(max(1, (2 * LEG * .996) ** 2 - dx * dx))
            hip[1] = max(hip[1], need)
        for k, ox in (('near', -9), ('far', 11)):
            h = hip + V(ox, 0); knee, ank, ov = ik(h, F[k][0], LEG, LEG, -1); legs[k] = dict(hip=h, knee=knee, ankle=ank, ang=F[k][1], planted=F[k][2], over=ov)
        # ---- torso: keyed lean plus drag from real acceleration
        acc = np.convolve(hv, [.25, .5, .25], 'same')[f]
        S.setdefault('lean', Spring(0, 2.0, .45, fps)); drag = float(S['lean'].step(-acc * .028))
        breath = math.sin(t * 2.4 + .6)
        lean = c['lean'] + drag; up = 127 * c['stretch'] + .9 * breath
        neck = hip + rot(V(3, -up), lean); chest = hip + rot(V(-1, -up * .55), lean * .7)
        # ---- gaze first, head after
        L = land and (smooth((f - land['from']) / 6) * (1 - smooth((f - land['to']) / 5))) or 0.0
        fp = lerp(fly[f], nose, L)
        hc0 = out[-1]['head'] if out else neck + V(8, -72)
        d = fp - hc0; ay = clamp(math.atan2(d[0], 190), -1.0, 1.0); ap = clamp(math.atan2(-d[1], 200 + abs(d[0]) * .4), -.8, .8)
        if L > .4: ay, ap = .42, -.02
        ty = lerp(.62, ay, c['look']); tp = lerp(0.0, ap, c['look'])
        new = np.array([ty, tp])
        if want is None or np.abs(new - want).max() > .09 or f - saccade > 9:
            if want is not None and np.abs(new - want).max() > .5: tl['blink'].to(f, f + 2, .9, 'linear').to(f + 2, f + 6, 0, 'out')
            want = new; saccade = f
        S.setdefault('head', Spring([.62 + c['yaw'] - .55, 0], 1.7, .78, fps))
        h = S['head'].step([ty * .86 + c['yaw'] - .55, tp * .62])
        yaw, pitch = float(h[0]), float(h[1]) + c['pitch'] - .02 * bob / 5.5
        gz = V(clamp((want[0] - h[0]) / .62 + .12, -1, 1), clamp(-(want[1] - h[1]) / .6, -1, 1))
        S.setdefault('eye', gz.copy()); S['eye'] = lerp(S['eye'], gz, .72); eye = S['eye'].copy()
        S.setdefault('roll', Spring(0, 1.8, .55, fps))
        roll = c['roll'] + lean * .55 + float(S['roll'].step(drag * .8 + (yaw - .55) * .05))
        head = neck + rot(V(7 + yaw * 7 - 4, -71 * lerp(1, c['stretch'], .8)), roll)
        # ---- overlap
        drive = head + V(yaw * 62, -pitch * 48)
        S.setdefault('hair', Spring(drive, 2.7, .30, fps)); hair = np.clip(S['hair'].step(drive) - drive, -26, 26)
        S.setdefault('cow', Spring(drive, 3.6, .20, fps)); cow = np.clip(S['cow'].step(drive) - drive, -30, 30)
        S.setdefault('hem', Spring(hip, 2.5, .38, fps)); hem = np.clip(S['hem'].step(hip) - hip, -20, 20)
        wind = V(-.55 + .5 * math.sin(t * 2.1) + .3 * math.sin(t * 5.3), .12 * math.sin(t * 3.7))
        root = neck + rot(V(-20, 6), lean)
        if 'scarf' not in S:
            S['scarf'] = Chain(root, 8, 14.5, norm(V(-.62, .85)), stiff=.05, drag=.90, grav=.9)
            for _ in range(40): S['scarf'].step(root, wind)
        scarf = S['scarf'].step(root, wind * 1.2)
        # ---- arms
        arms = {}
        for i, (k, off) in enumerate((('near', V(-24, 27)), ('far', V(31, 25)))):
            sh = neck + rot(off, lean); leg = F[k][0][0] - hip[0]
            S.setdefault('sw' + k, Spring(0, 3.2, .55, fps))
            sw = float(S['sw' + k].step(clamp(leg / 60, -1.1, 1.1) * c['walk'] * .62 - drag * 1.4))
            hang = sh + rot(V(1, 82), sw + .08) + V(7 + 5 * max(0, -sw), -9 * max(0, -sw))
            w = c['hand_n' if i == 0 else 'hand_f']
            tgt = neck + rot(hand_pose(hp[i], f, i), lean * .8 + (head[0] - neck[0]) * .001) + V(0, 1.2 * breath)
            swing = 4 * clamp(w) * (1 - clamp(w))
            H = lerp(hang, tgt, w) + V(16 * swing, 4 * swing)
            el, hd, ov = ik(sh, H, ARM, ARM, 1)
            arms[k] = dict(sh=sh, el=el, hand=hd, w=w)
        p = dict(f=f, hip=hip, chest=chest, neck=neck, head=head, lean=lean, yaw=yaw, pitch=pitch, roll=roll, eye=eye, cross=L, legs=legs, arms=arms,
                 hair=hair, cow=cow, hem=hem, scarf=scarf, breath=breath, stretch=c['stretch'], fly=fly[f], land=L, face={k: c[k] for k in FACE}, blink=tl['blink'].at(f), walk=c['walk'])
        from .rig_kid import nose_tip
        nose = nose_tip(p); p['nose'] = nose; out.append(p)
    return out

def _dense(keys, k):
    P = keys[:, [0, k]]; L = spline(P, n=24)
    t = np.maximum.accumulate(L[:, 0]) + np.arange(len(L)) * 1e-7
    return t, L[:, 1]
