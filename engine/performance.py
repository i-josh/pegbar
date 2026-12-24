"""Turns directions ("walk to", "turn", "look at", "wave") into a solved pose for every frame.

The agent writes beats; anticipation, weight, footwork, gaze and follow-through are the engine's job."""
import math
import numpy as np
from .geom import V, lerp, clamp, smooth, rot, norm, spline, Spring, Chain
from .space import V3, unit, proj, axes, ik3, wrap, persp, TILT
from .timeline import Timeline, Track, EASE
from .hand import POSES, relaxed, solve_hand

FACE = dict(open=1.0, squint=0.0, happy=0.0, brow=0.0, brow_tilt=0.0, m_open=0.0, m_smile=0.35, m_w=0.17, m_round=0.0, m_skew=0.0, brow_asym=0.0, pupil=1.0, blush=0.35)
EMOTE = {
    'content':  {},
    'curious':  dict(open=1.05, brow=.35, brow_tilt=.12, brow_asym=.35, m_smile=.12, m_w=.11, m_skew=.4),
    'startled': dict(open=1.28, brow=.95, m_open=.55, m_round=.9, m_smile=0, m_w=.09, pupil=.74),
    'wonder':   dict(open=1.18, brow=.7, m_open=.42, m_smile=.7, m_w=.15, pupil=1.16, blush=.6),
    'held':     dict(open=1.12, brow=.55, brow_tilt=.25, m_smile=.1, m_w=.08, pupil=1.0, blush=.7),
    'delight':  dict(open=1.0, squint=.4, brow=.6, m_open=.85, m_smile=1.0, m_w=.24, pupil=1.12, blush=.95),
    'laugh':    dict(open=0.0, happy=1.0, squint=.5, brow=.65, m_open=1.0, m_smile=1.0, m_w=.25, blush=1.0),
    'warm':     dict(open=.94, squint=.28, brow=.3, brow_tilt=.1, m_smile=.95, m_w=.21, pupil=1.12, blush=.8),
    'puzzled':  dict(open=.96, squint=.2, brow=.1, brow_tilt=.35, brow_asym=.6, m_smile=-.35, m_w=.10, m_skew=.9),
    'worried':  dict(open=1.1, brow=.45, brow_tilt=1.0, m_smile=-.45, m_w=.10, pupil=.92, blush=.3),
    'tender':   dict(open=.90, squint=.30, brow=.35, brow_tilt=.65, m_smile=.80, m_w=.17, m_skew=.25, pupil=1.18, blush=.75),
    'idea':     dict(open=1.15, brow=.85, brow_asym=.25, m_open=.30, m_smile=.85, m_w=.18, pupil=1.05, blush=.6),
    'proud':    dict(open=0.0, happy=.75, squint=.3, brow=.4, m_smile=1.0, m_w=.20, blush=.85),
    'wistful':  dict(open=.86, brow=.35, brow_tilt=.6, m_smile=.45, m_w=.13, blush=.5),
}
BASE = dict(FACE, look=0.0, yaw=0.0, pitch=0.0, roll=0.0, lean=0.0, crouch=0.0, stretch=1.0, blink=0.0, walk=0.0, turn=0.0)
ANK = 24.0; HEEL = V(-15, 24); TOE = V(30, 24); LEG = 69.0; ARM = 43.0
WALK_YAW = math.radians(52); STANCE = 17.0; SIDE = {'L': 1, 'R': -1}

def walk_facing(t):
    """Body heading for a travel direction. Sideways walks open up toward the audience, as in stage and animation blocking."""
    a = abs(t); f = a * (52 / 90) if a <= math.pi / 2 + .05 else math.pi - (math.pi - a) * (52 / 90); return math.copysign(f, t)

class Feet:
    """Footprints on the ground plane. A foot is planted at (x, z, facing) or swinging between two prints."""
    def __init__(s, x, yaw): s.p = np.array([*x, 0.0][:2] if isinstance(x, (list, tuple)) else [x, 0.0], float); s.yaw = yaw; s.sw = {'L': [], 'R': []}; s.now = {k: s.stand(k, s.p, yaw) for k in 'LR'}; s.first = dict(s.now)
    @staticmethod
    def stand(k, g, yaw): a, _ = axes(yaw); p = a * STANCE * SIDE[k]; return np.array([g[0] + p[0], g[1] + p[2], yaw + .20 * SIDE[k]])
    def swing(s, k, t0, t1, to, kind): s.sw[k].append((t0, t1, s.now[k], to, kind)); s.now[k] = to
    def walk(s, at, to, step, T):
        to = np.array(to if isinstance(to, (list, tuple)) else [to, s.p[1]], float); d = to - s.p; u = d / max(1e-6, math.hypot(*d)); trav = math.atan2(u[0], u[1]); yaw = walk_facing(trav); near, far = ('R', 'L') if u[0] >= 0 else ('L', 'R')
        endn, endf = s.stand(near, to, yaw), s.stand(far, to, yaw); D = math.hypot(*d) + 11 * abs(u[0]); n = max(3, round(D / step) + 1); st = D / (n - 1); la = np.array([math.cos(trav), -math.sin(trav)]); toe = trav * .86 if abs(trav) < 1.6 else trav
        put = lambda k, r: np.array([*(s.p + u * r + la * 9.0 * SIDE[k]), toe])
        foot = lambda i: near if (n - 1 - i) % 2 == 0 else far
        f0 = foot(0); f1 = far if f0 == near else near
        if at <= 0 and not s.sw['L'] and not s.sw['R']:                             # already mid-stride as the shot opens
            for k, off in ((f0, -st), (f1, 0)): s.now[k] = put(k, off)
            s.first = dict(s.now)
        for i in range(n):
            k = foot(i); last = i >= n - 2; t1 = at + (i + 1) * T
            tgt = (endn if k == near else endf) if last else put(k, st * (i + 1))
            s.swing(k, t1 - T + 2, t1, tgt, 'close' if i == n - 1 else 'walk')
        s.p = to; s.yaw = yaw; return at + n * T, u
    def turn(s, at, yaw, over):
        """Step around on the spot: the foot on the turning side opens first, the other follows."""
        d = yaw - s.yaw; n = max(1, math.ceil(abs(d) / math.radians(75))); T = over / n; first = 'L' if d > 0 else 'R'; other = 'R' if d > 0 else 'L'
        first, other = (other, first) if math.cos(s.yaw) < -.3 else (first, other)
        ends = {k: (s.sw[k][-1][1] if s.sw[k] else -99) for k in 'LR'}
        if max(ends.values()) > at - 10 and ends[first] > ends[other]: first, other = other, first      # never step twice on the same foot
        for i in range(n):
            y = s.yaw + d * (i + 1) / n; t = at + i * T
            s.swing(first, t + .02 * T, t + .56 * T, s.stand(first, s.p, y), 'step'); s.swing(other, t + .48 * T, t + .99 * T, s.stand(other, s.p, y), 'step')
        s.yaw = yaw
    @staticmethod
    def place(g, a):
        """Ankle for a print g with the sole pitched a about toe (a>0) or heel."""
        P = TOE if a > 0 else HEEL; o = V(0, -ANK) + P + rot(-P, a); sf, cf = math.sin(g[2]), math.cos(g[2]); return V3(g[0] + o[0] * sf, o[1], g[1] + o[0] * cf)
    def at(s, k, f):
        """-> ankle, sole pitch, facing, planted?, print"""
        g = s.first[k]; prev = None
        for t0, t1, A, B, kind in s.sw[k]:
            roll = {'walk': .7, 'close': .45, 'step': .28}[kind]; pre = 4 if kind != 'step' else 1.5; c1 = -.32 if kind == 'walk' else 0.0
            if f < t0:
                a = smooth((f - (t0 - pre)) / pre) * roll if f > t0 - pre else 0.0
                if a == 0 and prev and prev[4] == 'walk' and f < prev[1] + 3: a = -.32 * (1 - (f - prev[1]) / 3) ** 2
                return s.place(g, a), a, g[2], True, g
            if f < t1:
                u = (f - t0) / (t1 - t0); p0, p1 = s.place(A, roll), s.place(B, c1); e = lerp(u, smooth(u), .85 if kind == 'walk' else 1)
                p = lerp(p0, p1, e); p[1] = lerp(p0[1], p1[1], smooth(u)) - {'walk': 17, 'close': 9, 'step': 11}[kind] * math.sin(math.pi * u ** .85)
                ang = float(np.interp(u, [0, .22, .7, 1], [roll, roll * 1.15, -.1 if kind == 'walk' else .1, c1])); return p, ang, lerp(A[2], B[2], smooth(u)), False, lerp(A, B, e)
            g = B; prev = (t0, t1, A, B, kind)
        a = -.32 * (1 - (f - prev[1]) / 3) ** 2 if prev and prev[4] == 'walk' and f < prev[1] + 3 else 0.0
        return s.place(g, a), a, g[2], True, g

def compile_shot(shot):
    """Beats -> channels, footprints and hand poses."""
    A = shot['actor']; yaw0 = math.radians(A.get('facing', 52)); tl = Timeline(dict(BASE, turn=yaw0)); feet = Feet(A['x'], yaw0); walks = []; hands = {'L': [], 'R': []}
    for b in sorted(shot['beats'], key=lambda b: b['at']):
        f, do = b['at'], b['do']; over = b.get('over', 8); amt = b.get('amount', 1.0)
        if do == 'walk':
            T = b.get('beat', 11); yaw = tl['turn'].at(f); to = b['to'] if isinstance(b['to'], (list, tuple)) else [b['to'], feet.p[1]]; goal = yaw + wrap(walk_facing(math.atan2(to[0] - feet.p[0], to[1] - feet.p[1])) - yaw)
            if abs(goal - yaw) > .02: tl['turn'].to(f, f + 12, goal)
            end, u = feet.walk(f, to, b.get('step', 104), T); feet.yaw = goal; walks.append((f, end, T, u))
            if f <= 0: tl['walk'].key(f, 1); tl['lean'].key(f, .075)
            else: tl['walk'].to(f, f + 9, 1); tl['lean'].to(f, f + 5, -.04).to(f + 5, f + 14, .075)
            tl['walk'].to(end - 9, end + 5, 0); tl['lean'].to(end - 12, end - 2, -.05).to(end - 2, end + 5, .05).to(end + 5, end + 14, 0)
            tl['crouch'].to(end - 3, end + 2, 9, 'out').to(end + 2, end + 13, 0)
        elif do == 'turn':                                                                    # dip, step around, rise
            over = b.get('over', 16); goal = math.radians(b['to']); d = goal - tl['turn'].at(f); tl['turn'].to(f + 1, f + over, goal); feet.turn(f, goal, over); k = min(1, abs(d) / 1.6)
            tl['crouch'].to(f, f + over * .4, 9 * k).to(f + over * .55, f + over + 4, 0)
        elif do == 'look': tl['look'].to(f, f + over, b.get('weight', 1.0))
        elif do == 'emote':
            for k, v in {**FACE, **EMOTE[b['name']]}.items(): d = 0 if over < 5 else 0 if k in ('open', 'pupil', 'squint', 'happy') else 1 if k.startswith('brow') else 3; tl[k].to(f + d, f + d + over, v, b.get('ease', 'out'))
        elif do == 'blink': tl['blink'].to(f, f + 2, 1, 'linear').to(f + 3, f + 3 + b.get('open', 4), 0, 'out')
        elif do == 'take':                                                                    # squash, pop, settle
            tl['blink'].to(f, f + 3, 1, 'linear').to(f + 5, f + 7, 0, 'out')
            tl['pitch'].to(f, f + 4, -.26).to(f + 5, f + 11, .16).to(f + 13, f + 22, 0)
            tl['stretch'].to(f, f + 4, 1 - .075 * amt).to(f + 5, f + 10, 1 + .06 * amt).to(f + 11, f + 21, 1)
            tl['crouch'].to(f, f + 4, 13 * amt).to(f + 4, f + 10, -4 * amt).to(f + 11, f + 20, 0)
            tl['lean'].to(f, f + 4, .06).to(f + 5, f + 11, -.12 * amt).to(f + 16, f + 30, -.03)
        elif do == 'hands':
            for i, k in enumerate({'left': 'L', 'right': 'R'}.get(b.get('side'), 'LR')): hands[k].append((f + 2 * i, b['pose'], b.get('over', 14)))   # never both arms on the same frame
            if b['pose'] != 'down' and b['pose'] not in POSES: raise ValueError(f"unknown hand pose: {b['pose']} (have {', '.join(POSES)}, down)")
        elif do == 'giggle':
            n = b.get('count', 4); T = b.get('beat', 6)
            for i in range(n):
                a = amt * (1 - .13 * i); g = f + i * T
                tl['crouch'].to(g, g + T // 2, 6 * a).to(g + T // 2, g + T, -2 * a); tl['stretch'].to(g, g + T // 2, 1 - .02 * a).to(g + T // 2, g + T, 1 + .012 * a)
            tl['crouch'].to(f + n * T, f + n * T + 6, 0); tl['stretch'].to(f + n * T, f + n * T + 6, 1)
        elif do in BASE: tl[do].to(f, f + over, b['value'], b.get('ease', 'inout'))
        else: raise ValueError(f'unknown direction: {do}')
    return tl, feet, walks, hands

class Body:
    """Body space (out/lateral, down from the neck, forward) -> stage depth space, carrying lean, turn and drag."""
    def __init__(s, neck, yaw, lean, tilt): s.n = neck; s.a, s.f = axes(yaw); s.l = lean; s.t = tilt; s.yaw = yaw
    def vec(s, x, y, z):
        c, k = math.cos(s.l), math.sin(s.l); y, z = y * c + z * k * .6, z * c - y * k; v = s.a * x + s.f * z + V3(0, y, 0); c, k = math.cos(s.t), math.sin(s.t); return V3(v[0] * c - v[1] * k, v[0] * k + v[1] * c, v[2])
    def at(s, x, y, z): return s.n + s.vec(x, y, z)

def neutral(yaw): return yaw - .36 * math.sin(yaw)                                            # faces cheat toward the audience

def solve(shot):
    fps, N = shot['fps'], shot['frames']; tl, feet, walks, hands = compile_shot(shot); from .rig_kid import nose_tip
    keys = np.array([k if len(k) > 3 else [*k, 0] for k in shot['prop']['path']], float); fly = np.stack([np.interp(np.arange(N), *_dense(keys, k)) for k in (1, 2, 3)], 1)
    lands = shot['prop'].get('land', []); lands = [lands] if isinstance(lands, dict) else lands
    mean = np.array([(feet.at('L', f)[4][:2] + feet.at('R', f)[4][:2]) / 2 for f in range(-12, N + 12)]); g = np.exp(-.5 * (np.arange(-9, 10) / 3.0) ** 2); g /= g.sum()
    hipx, hipz = (np.convolve(mean[:, i], g, 'same')[12:-12] for i in (0, 1)); hv = np.convolve(np.gradient(np.gradient(hipx)), [.25, .5, .25], 'same'); out = []; S = {}; want = None; saccade = -99; dart = (-99, V(0, 0)); spots = dict(nose=V3(0, -330, 60), hands=V3(0, -240, 60))
    for f in range(N):
        c = tl.at(f); t = f / fps; hy, cyaw = tl['turn'].at(f - 1), tl['turn'].at(f + 1); wk = c['walk']; dr = 1 if math.sin(cyaw) >= 0 else -1
        # ---- hips and legs. Walking: pelvis and ribcage counter-rotate, weight rolls over the planted foot
        G0 = {k: feet.at(k, f) for k in 'LR'}; gu = next((u for a, b, T, u in walks if a <= f < b + 6), np.array([0.0, 0.0])); spread = clamp(sum(SIDE[k] * (G0[k][0][0] * gu[0] + G0[k][0][2] * gu[1]) for k in 'LR') / 95, -1, 1)
        S.setdefault('twist', Spring(0, 4.2, .75, fps)); tw = float(S['twist'].step(spread * wk)); rise = {k: clamp((-24 - G0[k][0][1]) / 17) for k in 'LR'}; S.setdefault('shift', Spring(0, 3.6, .8, fps)); shift = float(S['shift'].step((rise['R'] - rise['L']) * wk))
        cyaw += .17 * tw; hy -= .13 * tw
        bob = 0.0; go = np.array([0.0, 0.0])
        for a, b, T, u in walks:
            if a <= f < b + 6: go = u
            if a <= f < b + 6: bob = 5.5 * math.cos(2 * math.pi * (((f - a) / T) % 1 - .16)) * wk
        rz = float(hipz[f]); k0 = persp(rz); still = 1 - min(1, wk * 3); sway = still * 2.6 * math.sin(t * 1.15 + .6 * math.sin(t * .41))      # weight never sits perfectly still
        hip = V3(hipx[f] + 5 * wk * go[0] + sway * math.cos(hy), -157 + bob + c['crouch'] + .8 * math.sin(t * 2.4) + .25 * abs(sway), 5 * wk * go[1] - sway * math.sin(hy)); la, lf = axes(hy); F = {k: list(feet.at(k, f)) for k in 'LR'}; legs = {}
        hip = hip + la * 6.5 * shift
        for k in 'LR': F[k][0] = F[k][0] - V3(0, 0, rz)                                # everything below is solved around the character's own depth
        local = lambda q: V3((q[0] - hipx[f]) / k0 + hipx[f], (q[1] - TILT * rz) / k0, q[2] - rz); world = lambda q: V3((q[0] - hipx[f]) * k0 + hipx[f], q[1] * k0 + TILT * rz, q[2] + rz)
        for k in 'LR':
            h = hip + la * 11 * SIDE[k]; d = F[k][0] - h; hip[1] = max(hip[1], F[k][0][1] - math.sqrt(max(1, (2 * LEG * .996) ** 2 - d[0] ** 2 - d[2] ** 2)))
        for k in 'LR':
            h = hip + la * 11 * SIDE[k]; ank, ang, face, pl, pr = F[k]; _, ff = axes(face); knee, _, ov = ik3(h, ank, LEG, LEG, lf + ff * .8 + la * .12 * SIDE[k], soft=.07); legs[k] = dict(hip=h, knee=knee, ankle=ank, ang=ang, face=face, planted=pl, over=ov, ground=pr)
        # ---- torso: keyed lean, drag from real acceleration
        S.setdefault('drag', Spring(0, 2.0, .45, fps)); drag = float(S['drag'].step(-hv[f] * .028)) - .045 * shift * math.cos(cyaw); breath = math.sin(t * 2.4 + .6); up = 127 * c['stretch'] + .9 * breath
        top = Body(hip, cyaw, c['lean'], drag); neck = top.at(0, -up, 3); body = Body(neck, cyaw, c['lean'], drag); tilt = c['lean'] * math.sin(cyaw) + drag
        # ---- gaze first, head after
        L = {'nose': 0.0, 'hands': 0.0}
        for l in lands: L[l.get('on', 'nose')] = max(L[l.get('on', 'nose')], smooth((f - l['from']) / 6) * (1 - smooth((f - l['to']) / 5)))
        fp = local(lerp(lerp(fly[f], spots['nose'], L['nose']), spots['hands'], L['hands'])); hc = out[-1]['head3'] if out else neck + V3(0, -72, 0); d = fp - hc
        base = neutral(tl['turn'].at(f + 4)) + c['yaw']; dz = 190 + d[2] if d[2] > -150 else d[2] * .6 + 50
        ay = base + wrap(math.atan2(d[0], dz) - base); ay = clamp(ay, base - 1.25, base + 1.25); ap = clamp(math.atan2(-d[1], 200 + abs(d[0]) * .4), -.8, .8)
        if L['nose'] > .4: ay, ap = base - .18 * dr, -.02
        ty = lerp(base, ay, c['look']); tp = lerp(0.0, ap, c['look']); new = np.array([ty, tp])
        if want is None or np.abs(new - want).max() > .09 or f - saccade > 9:
            if want is not None and np.abs(new - want).max() > .5: tl['blink'].to(f, f + 2, .9, 'linear').to(f + 2, f + 6, 0, 'out')
            want = new; saccade = f
            if still > .9 and f - dart[0] > 16 + 9 * math.sin(f * 1.7): dart = (f, V(math.sin(f * 2.31), math.sin(f * 1.13)) * .10)        # living eyes flick around what they hold
        S.setdefault('head', Spring([base, 0], 1.75, .80, fps)); h = S['head'].step([base + (ty - base) * .88, tp * .62]); yaw = float(h[0]); pitch = float(h[1]) + c['pitch'] - .02 * bob / 5.5
        gz = V(clamp((want[0] - h[0]) / .62 + .12 * dr * wk, -1, 1), clamp(-(want[1] - h[1]) / .6, -1, 1)) + dart[1] * still; S['eye'] = lerp(S.get('eye', gz.copy()), gz, .72)
        S.setdefault('roll', Spring(0, 1.8, .55, fps)); roll = c['roll'] + tilt * .55 + float(S['roll'].step(drag * .8 + (yaw - base) * .05)); hq = rot(V(3 + 9 * math.sin(yaw), -71 * lerp(1, c['stretch'], .8)), roll)
        head3 = neck + V3(hq[0], hq[1], 4 * math.cos(yaw)); n2 = proj(neck); head = n2 + hq
        # ---- overlap
        drive = head + V(math.sin(yaw) * 62, -pitch * 48)
        S.setdefault('hair', Spring(drive, 2.7, .30, fps)); hair = np.clip(S['hair'].step(drive) - drive, -26, 26); S.setdefault('cow', Spring(drive, 3.6, .20, fps)); cow = np.clip(S['cow'].step(drive) - drive, -30, 30)
        hp = hip[:2] + V(math.sin(hy) * 26, 0); S.setdefault('hem', Spring(hp, 2.5, .38, fps)); hem = np.clip(S['hem'].step(hp) - hp, -20, 20)
        wind = V(-.55 + .5 * math.sin(t * 2.1) + .3 * math.sin(t * 5.3), .12 * math.sin(t * 3.7)); root = proj(body.at(-8, 5, -25)); rd = norm(V(-.75 * math.sin(cyaw), .85))
        if 'scarf' not in S:
            S['scarf'] = Chain(root, 8, 14.5, rd, stiff=.05, drag=.90, grav=.9)
            for _ in range(40): S['scarf'].step(root, wind)
        scarf = S['scarf'].step(root, wind * 1.2, rd)
        # ---- arms: hanging and swinging, blended through hand poses
        arms = {}
        for k in 'LR':
            sd = SIDE[k]; sh = body.at(34 * sd, 25, 0); stride = (F[k][0][0] - hip[0]) * go[0] + (F[k][0][2] - hip[2]) * go[1]; S.setdefault('sw' + k, Spring(0, 3.2, .55, fps)); sw = float(S['sw' + k].step(clamp(stride / 60, -1.1, 1.1) * wk * .62 - drag * dr * 1.4)) + .03
            Q = relaxed((41 - 15 * max(0, -sw) + 3 * max(0, sw), 25 + 81 * math.cos(sw) - 9 * max(0, -sw), -81 * math.sin(sw) + 12 * max(0, -sw))); busy = 0.0
            for at, name, over in hands[k]:
                u = clamp((f - at) / over)
                if u <= 0: continue
                T = POSES[name] if name != 'down' else relaxed((41, 106, -2)); w = EASE['inout'](u) if u < 1 else 1.0; Q = lerp(Q, T, w); bump = 4 * w * (1 - w); Q[0] += 9 * bump; Q[2] += 12 * bump; busy = lerp(busy, float(name != 'down'), w)
            osc, aim = Q[15], Q[16]; ph = t * 2 * math.pi * 1.9
            tgt = body.at((Q[0] + 9 * osc * math.sin(ph)) * sd, Q[1] + 1.2 * breath * busy - 3 * osc * math.cos(ph) ** 2, Q[2]); dv = body.vec((Q[3] + .55 * osc * math.sin(ph - .75)) * sd, Q[4], Q[5]); nv = body.vec(Q[6] * sd, Q[7], Q[8])
            if aim > .01: to = unit(fp - sh); tgt = lerp(tgt, sh + to * ARM * 1.93 * (1 + .24 * aim), aim); dv = lerp(unit(dv), to, aim)
            pole = body.vec(.55 * sd, .55 * busy + .1, -.85); bl = ARM * (1 + .24 * aim + .10 * osc); el, wr, ov = ik3(sh, tgt, bl, bl, pole)      # cartoon cheat: arms lengthen to clear a big head; fore = unit(wr - el); dv = lerp(unit(dv), fore, max(Q[14], .15))
            S.setdefault('w' + k, wr.copy()); vel = wr - S['w' + k]; S['w' + k] = wr.copy(); S['d' + k] = lerp(S.get('d' + k, vel * 0), vel, .5); dv = unit(dv) - S['d' + k] * .028        # fingers trail the wrist
            arms[k] = dict(sh=sh, el=el, wr=wr, over=max(0, ov) if aim < .01 else 0, busy=busy, hand=solve_hand(wr, dv, nv, sd, Q[9:12], Q[12], Q[13]))
        p = dict(f=f, rz=rz, k=k0, hx=float(hipx[f]), hip3=hip, hip=hip[:2].copy(), neck3=neck, neck=n2, head=head, head3=head3, lean=tilt, yaw=yaw, body=cyaw, hips=hy, pitch=pitch, roll=roll, eye=S['eye'].copy(), cross=L['nose'], legs=legs, arms=arms, hair=hair, cow=cow, hem=hem,
                 scarf=scarf, breath=breath, stretch=c['stretch'], fly=fly[f], land=L, face={k: c[k] for k in FACE}, blink=tl['blink'].at(f), walk=wk)
        nt = nose_tip(p); m = [arms[k]['hand']['m'] + arms[k]['hand']['d'] * 5 for k in 'LR']; hm = (m[0] + m[1]) / 2; hs = proj(hm); spots = dict(nose=world(V3(nt[0], nt[1], 95)), hands=world(V3(hs[0], hs[1] - 15, max(20, hm[2] + 14)))); p['spots'] = spots; out.append(p)
    return out

def fly_at(now, pose, f):
    """Prop position on frame f against the drawing actually shown (which may be held on twos)."""
    p = lerp(lerp(now['fly'], pose['spots']['nose'], now['land']['nose']), pose['spots']['hands'], now['land']['hands']); return p, max(now['land'].values())

def _dense(keys, k):
    L = spline(keys[:, [0, k]], n=24); return np.maximum.accumulate(L[:, 0]) + np.arange(len(L)) * 1e-7, L[:, 1]
