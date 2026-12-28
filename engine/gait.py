"""How a drawn character gets about: walks, runs, starts, stops and jumps.

  {"walk": {"to": 3, "steps": 6, "style": "strut"}}            "step" is frames per step; each style has its own
  {"walk": {"to": 30, "legs": [["walk", 4], ["run", 9]]}}       one journey, several gaits: the walk breaks into the run
  {"walk": {"to": [2, 8], "steps": 7}}                          to x 2 and 8 toward the camera; they turn to face where they go
  {"jump": {"to": 6, "high": 1.6, "air": 13}}                   crouch, spring, hang, land, recover

Every step is built the way an animator keys it: CONTACT (longest reach, front leg straight, heel first), DOWN (the weight lands and the
knee gives), PASSING (standing leg straight, the other knee through), UP (rising off the ball of the foot). A run has a push and a flight
instead of a moment with both feet down. From those the engine works out the rest:
  feet    planted feet never slide: they rock from the heel, lie flat, then peel off the ball with the toes left behind on the ground
  legs    nothing is forced: when a leg can't reach, the heel comes up or the hips come down
  hips    the hip goes forward with its own leg and drops on the side that hangs; the shoulders turn against it
  arms    swing against the legs, the elbow later than the shoulder and the hand later still
  start   the weight goes back, then falls into the first step; steps grow to full length.  stop  they shorten, the body tips past and settles
Any style number can be given in the beat: "lean": 6, "swing": 0 (arms stay in their pose), "bounce": 1.5, "heel", "lift", "crouch" ..."""
import math
import numpy as np
from .drawn import parse

# frames a step; duty: how long a foot stays down (in steps, >1 both feet share the ground, <1 the body flies); reach: how far in front a foot lands (share of a step)
# rise, give: hips over the passing leg and under the landing one (share of leg); lift: foot clearance; heel, toe: roll angles; hang, swing, flex, pump: arms; twist: hips and shoulders
BASE = dict(step=12, stride=.84, duty=1.2, reach=.5, rise=0., give=.022, lift=.09, heel=46, toe=20, lean=2.5, rock=1.4, swing=25, hang=-2, flex=14, pump=16, lag=.16, twist=.034, tilt=.018, crouch=0., nod=1.6, squash=.012, bounce=1., ramp=(.5,), up=.62, down=.13)
STYLES = {
    'walk':   {},
    'stroll': dict(step=15, stride=.72, lean=-1, swing=20, flex=10, pump=10, twist=.04, nod=2.2, heel=40),
    'strut':  dict(step=12, stride=.92, lean=-5, swing=34, flex=22, pump=30, rise=.012, give=.04, twist=.055, tilt=.03, lift=.13, toe=26, nod=3.5, bounce=1.2),
    'trudge': dict(step=17, stride=.55, lean=11, swing=9, hang=8, flex=6, pump=4, give=.05, lift=.035, heel=30, toe=6, crouch=.03, nod=4, twist=.02, tilt=.035),
    'march':  dict(step=12, stride=.80, lean=-1, swing=38, flex=8, pump=30, lift=.34, toe=10, rise=.01, twist=.02),
    'sneak':  dict(step=22, stride=.80, lean=13, swing=12, hang=24, flex=72, pump=12, lift=.24, toe=-14, heel=52, crouch=.11, give=.03, rock=4, nod=3, duty=1.12),
    'jog':    dict(step=9, stride=1.1, duty=0.62, reach=0.27, rise=0.03, give=0.05, lift=0.22, heel=54, toe=6, lean=6, swing=30, hang=-8, flex=82, pump=12, twist=.05, lag=.10, squash=.025, ramp=(.45, .85), up=0.8, down=0.26),
    'run':    dict(step=7, stride=1.6, duty=0.45, reach=0.19, rise=0.05, give=0.06, lift=0.36, heel=62, toe=3, lean=12, swing=46, hang=-10, flex=88, pump=16, twist=.07, lag=.10, squash=.035, ramp=(.4, .75), up=0.72, down=0.2, rock=2.5),
    'sprint': dict(step=5, stride=1.95, duty=0.4, reach=0.15, rise=0.04, give=0.05, lift=0.42, heel=66, toe=0, lean=20, swing=58, hang=-8, flex=92, pump=20, twist=.08, lag=.08, squash=.04, ramp=(.35, .65, .9), up=0.7, down=0.2, rock=2),
}
smooth = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., t)))
def mix(a, b, t): return a + (b - a) * t
def deg(v): return math.degrees(math.atan2(v[1], v[0]))
def near(a): return (a + 180) % 360 - 180

class Path:
    """A smooth line through (time, value) that never swings past its points."""
    def __init__(s, T, V):
        s.T, s.V = np.asarray(T, float), np.asarray(V, float); h = np.diff(s.T); d = np.diff(s.V) / h; m = np.zeros(len(s.T))
        for i in range(1, len(m) - 1):
            if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
        s.m = m
    def __call__(s, t):
        if t <= s.T[0]: return float(s.V[0])
        if t >= s.T[-1]: return float(s.V[-1])
        i = int(np.searchsorted(s.T, t, 'right')) - 1; h = s.T[i + 1] - s.T[i]; u = (t - s.T[i]) / h; a, b = s.V[i], s.V[i + 1]
        return float((2 * u ** 3 - 3 * u * u + 1) * a + (u ** 3 - 2 * u * u + u) * h * s.m[i] + (3 * u * u - 2 * u ** 3) * b + (u ** 3 - u * u) * h * s.m[i + 1])

class Leg:
    def __init__(s, art, limb):
        u, l, e = s.names = limb; s.hip, s.knee, s.ank, s.tip = (np.array(p, float) for p in (art.bones[u][1], art.bones[l][1], art.bones[e][1], art.bones[e][2])); s.l1, s.l2 = np.hypot(*(s.knee - s.hip)), np.hypot(*(s.ank - s.knee)); s.L = s.l1 + s.l2
        d = s.tip - s.ank; s.toe = 'toe' + e[4:] if 'toe' + e[4:] in art.bones else None; s.fw = 1 if d[0] >= 0 else -1
        shoe = [parse(q['d'])[0] - s.ank for P in art.parts if P['kind'] == 'part' and s.toe and P['bones'] == e + '+' + s.toe for q in P['items'] if q['kind'] == 'shape']; O = np.vstack(shoe) if shoe else np.array([d, -.34 * d]); sole = float(O[:, 1].max()); X = O[:, 0] * s.fw      # the sole, from the drawing of the shoe
        ball = np.array(art.bones[s.toe][1], float) - s.ank if s.toe else d; s.d = np.array([X.max() * s.fw, sole]); s.ball = np.array([ball[0], sole]); s.heel = np.array([X.min() * s.fw, sole])
        a, b = s.ank - s.hip, s.knee - s.hip; s.side = np.sign(a[0] * b[1] - a[1] * b[0]) or 1
    def roll(s, r, ahead):
        """Where the ankle goes when the planted foot rocks by r degrees: back on the heel (r < 0) or up on the ball (r > 0)."""
        p = s.heel if r < 0 else s.ball; q = math.radians(r * ahead); c, n = math.cos(q), math.sin(q); return p - np.array([p[0] * c - p[1] * n, p[0] * n + p[1] * c])
    def bent(s, hip, ank):
        """Where the knee is."""
        d = ank - hip; D = min(max(np.hypot(*d), abs(s.l1 - s.l2) + 1e-3), s.L * .9995); al = math.acos(np.clip((s.l1 ** 2 + D * D - s.l2 ** 2) / (2 * s.l1 * D), -1, 1)); th = math.atan2(d[1], d[0]) + s.side * al; return hip + s.l1 * np.array([math.cos(th), math.sin(th)])
    def shin(s, hip, ank):
        """How far the shin has turned from its drawn angle, in degrees, once the knee is where the leg puts it."""
        d = ank - hip; D = min(max(np.hypot(*d), abs(s.l1 - s.l2) + 1e-3), s.L * .9995); al = math.acos(np.clip((s.l1 ** 2 + D * D - s.l2 ** 2) / (2 * s.l1 * D), -1, 1)); th = math.atan2(d[1], d[0]) + s.side * al
        return near(deg(hip + d / max(1e-6, np.hypot(*d)) * D - hip - s.l1 * np.array([math.cos(th), math.sin(th)])) - deg(s.ank - s.knee))

def plan(w):
    """The style of every step."""
    legs = w.get('legs') or [[w.get('style', 'walk'), w['steps']]]; own = {k: v for k, v in w.items() if k in BASE}; out = []
    for st, n in legs:
        q = {**BASE, **STYLES[st], **own}; q['lift'] = q['lift'] / 190 if q['lift'] > 2 else q['lift']; out += [q] * n                         # a lift above 2 is in the old unit, drawing pixels
    return out

class Gait:
    """The motion itself, before any drawing: where the body, each foot, each hip and the arms are at time t (frames).
    Legs are seen from the side and forward is `ahead`; a drawing, a front view or a 3D fighter each take what they need from it.
    go: the run does not stop at its end but carries on into whatever comes next."""
    def __init__(s, w, legs, total, ahead, line=None, go=False):
        S = s.S = plan(w); n = s.n = len(S); s.legs, s.total, s.ahead = legs, total, ahead; L = s.L = float(np.mean([g.L for g in legs])); s.memo = {}
        T = s.T = np.concatenate([[0], np.cumsum([q['step'] for q in S])]).astype(float); end = s.end = T[-1]; W = np.array([q['stride'] for q in S])
        for i, r in enumerate(S[0]['ramp']): W[min(i, n - 1)] *= r
        if not go:
            for i, r in enumerate(S[-1]['ramp']): W[max(0, n - 1 - i)] *= r
        D = W / W.sum() * total; B = s.B = np.concatenate([[0], np.cumsum(D)]); s.body = Path(T, B); s.go = go
        if go: s.body.m[-1] = D[-1] / S[-1]['step']
        line = line or [0, 0]; hx = float(np.mean([g.hip[0] for g in legs])); s.pel = [.7 * (hx - g.hip[0]) if any(line) else 0. for g in legs]; lead = float(np.mean([g.hip[0] - g.ank[0] for g in legs]))                                   # feet drawn a little behind the hips step out from under them
        # where and when each foot comes down, and when it leaves
        land = s.land = [total if i >= n - 2 and not go else B[i + 1] + S[i]['reach'] * (abs(D[i]) + abs(D[min(n - 1, i + 1)])) / 2 * ahead + lead + line[i % 2] for i in range(n)]
        off = [T[i] + (S[i]['duty'] - 1) * S[i]['step'] if i else max(.16 * S[0]['step'], min(2.6, .42 * S[0]['step'])) for i in range(n)]; off = s.off = [max(o, .1) for o in off]
        if S[0]['duty'] < 1 and n > 1: off[1] = max(off[1], T[1] - .3 * S[1]['step'])
        small = s.small = [min(1., abs(D[i]) / L / .55) for i in range(n)]                    # little steps roll little
        def must(m, x, r, fw, up=0):
            """How low the hips have to be for leg m to reach a foot x in front of the body, rocked by r. fw: how far its hip has gone with it."""
            g = legs[m]; at = g.ank + (x, 0) + g.roll(r, ahead) - g.hip - (fw * L * ahead + s.pel[m], 0); return (at[1] - math.sqrt(max(0, (.985 * g.L) ** 2 - at[0] ** 2))) / L + up
        # the hips: low as the weight lands, high over the standing leg
        KT, KV = [0, .32 * T[1]], [0., .028 if S[0]['duty'] > 1 else .075]                    # a dip to push off from
        for i in range(n):
            q = S[i]; g = small[i]; b = q['bounce']; nx = S[min(n - 1, i + 1)]; m = i % 2; tu = T[i] + q['up'] * q['step']; last_ = land[i - 1] if i else 0.; fin = i == n - 1 and not go
            up = q['crouch'] + .004 - q['rise'] * b * g
            if q['duty'] > 1 or i == 0 or fin: up = max(up, must(1 - m, last_ - s.body(tu), 16 * g, -.4 * q['twist'], .3 * q['tilt']))
            need = up if fin else max(up, must(m, land[i] - B[i + 1], -q['toe'] * g, q['twist']))
            if q['duty'] > 1 and i < n - 1: need = max(need, must(1 - m, last_ - B[i + 1], .8 * nx['heel'] * small[i + 1], -q['twist']))
            KT += [tu, T[i + 1], T[i + 1] + nx['down'] * nx['step']]; KV += [up, need, need + q['give'] * b * max(g, .4)]      # both legs reach at contact, the front one straight; then it gives
        KT += [KT[-1] + 7]; KV += [0.]; s.hips = Path(KT, np.array(KV) * L); s.last = int(math.ceil(end if go else KT[-1]))
        s.hard = 1 + 1.4 * (S[-1]['duty'] < 1); s.fast = 1 + .5 * (S[0]['duty'] < 1)
        for i in range(n):                                                                   # a foot that can no longer reach has to go
            g = legs[i % 2]; j = i - 2 if i >= 2 else -1; t = (T[i - 1] if i >= 2 else 0) + 1.
            while t < off[i]:
                a, r = s.planted(i % 2, j, t)
                if np.hypot(*(a + g.ank - (s.body(t), 0) - g.hip - s.hipat(i % 2, t) - (s.sway(t), s.hips(t)))) > .998 * g.L: off[i] = max(.5 * T[1] if i < 2 else .1, t - .5); break
                t += .5
        stay = [off[i] - T[i - 1] for i in range(n)]                                         # both legs leave alike, or one step looks shorter than the other
        for i in range(2, n - 1):
            if S[i]['duty'] < 1 and S[i]['step'] == S[i - 1]['step'] and S[i]['duty'] == S[i - 1]['duty']: off[i] = T[i - 1] + min(stay[i], stay[i - 1] if i > 2 else 1e9, stay[i + 1])
    def u(s, t): return float(np.interp(t, s.T, np.arange(s.n + 1)))
    def par(s, key, t): return float(np.interp(s.u(t), np.arange(s.n) + .5, [q[key] for q in s.S]))
    def env(s, t): return smooth(t / (.8 * s.T[1])) * (1 if s.go else smooth((s.end - t) / (.8 * (s.end - s.T[-2]))))
    def back(s, t): return -math.sin(math.pi * t / (.42 * s.T[1])) if t < .42 * s.T[1] else 0
    def over(s, t): z = (t - s.end) / 7; return math.sin(math.pi * z) * (1 - z) if 0 <= z < 1 and not s.go else 0
    def sway(s, t): return (4 * s.back(t) * s.fast + 3 * s.hard * s.over(t)) * s.ahead * s.L / 190
    def hipat(s, m, t):
        """The leg's own hip: forward with the leg, low on the side that hangs."""
        e = s.env(t); u = s.u(t); sg = 1 if m == 0 else -1; fw = -math.cos(math.pi * (u - .04)) * sg; hang = math.sin(math.pi * (u - .02)) * sg; hang *= 1 if hang > 0 else .3; return np.array([(s.par('twist', t) * s.L * fw * s.ahead + s.pel[m]) * e, s.par('tilt', t) * s.L * hang * e])
    def planted(s, m, i, t):
        """A foot that has landed: i is the step that put it there (-1: it was there from the start)."""
        g = s.legs[m]; S, n = s.S, s.n; x = s.land[i] if i >= 0 else 0.; t0 = s.T[i + 1] if i >= 0 else 0.; nxt = i + 2 if i >= 0 else m; r = 0.; soft = .28 * S[min(n - 1, i + 1)]['step']
        t1 = s.off[nxt] if nxt < n else 1e9
        if i >= 0 and t < t0 + soft: r = -S[i]['toe'] * s.small[i] * (1 - smooth((t - t0) / soft)) * (.5 if i == n - 1 else 1)
        if nxt < n:
            p = (t - t0) / max(1e-6, t1 - t0); s0 = .52 if i >= 0 else .2; q = smooth((p - s0) / (1 - s0)) if p > s0 else 0
            r = max(r, S[nxt]['heel'] * s.small[nxt] * q) if q > 0 else r
            if r >= 0 and p > .3:                                                             # the leg runs out: the heel has to come up
                h = g.hip + s.hipat(m, t) + (s.sway(t), s.hips(t)); top = S[nxt]['heel'] + 14
                while r < top and np.hypot(*(g.ank + (x - s.body(t), 0) + g.roll(r, s.ahead) - h)) > .988 * g.L: r += 1
        return np.array([x, 0.]) + g.roll(r, s.ahead), r
    def foot(s, m, t):
        """Ankle (moved this far from its drawn place, seen from the body), how far the foot is rocked, how far the toes bend back, on the ground?"""
        g = s.legs[m]; i = max([-1] + [q for q in range(m, s.n, 2) if s.off[q] <= t]); T, off, X, L, ahead = s.T, s.off, s.body, s.L, s.ahead
        if i < 0 or t >= T[i + 1]: a, r = s.planted(m, i, t); return a - (X(t), 0), r, min(max(r, 0), 58), True
        h = s.hipat(m, t); a0, r0 = s.planted(m, i - 2 if i >= 2 else -1, off[i]); a1, r1 = s.planted(m, i, T[i + 1]); span = T[i + 1] - off[i]; z = (t - off[i]) / span; q = s.S[i]; p0, p1 = a0[0] - X(off[i]), a1[0] - X(T[i + 1]); v0, v1 = ((X(y + .5) - X(y - .5)) * span * c for y, c in ((off[i], .8), (T[i + 1], .55)))
        x = (2 * z ** 3 - 3 * z * z + 1) * p0 - (z ** 3 - 2 * z * z + z) * v0 + (3 * z * z - 2 * z ** 3) * p1 - (z ** 3 - z * z) * v1
        y = mix(a0[1], a1[1], smooth(z)) - q['lift'] * L * max(s.small[i], .35) * math.sin(math.pi * z ** (.80 if q['duty'] > 1 else .72)) ** 1.15; hp = g.hip + h + (s.sway(t), s.hips(t)); P = g.ank + (x, y); v = P - hp; d = np.hypot(*v)
        if d > .99 * g.L: P = hp + v / d * .99 * g.L
        if d < .69 * g.L: P = hp + (v[0], math.sqrt(max(0, (.69 * g.L) ** 2 - v[0] ** 2)))    # a knee folds only so far
        hangs = near(g.shin(hp, P)) * ahead + (5 if q['duty'] > 1 else 16); r = mix(r0, hangs, smooth(z / .45)) if z < .45 else mix(hangs, r1, smooth((z - .45) / .36)); o = P - g.ank; bend = min(r0, 55) * (1 - smooth(z / .4))
        for e in (g.heel, g.ball, g.d):                                                      # nothing goes through the floor
            c_, s_ = math.cos(math.radians(r * ahead)), math.sin(math.radians(r * ahead)); deep = o[1] + e[0] * s_ + e[1] * c_ - e[1]
            if deep > -.5 and .12 < z < .9: o = o - (0, deep + .5)
        return o, r, bend, False
    def narrow(s, m, t):
        """0 standing with the feet apart, 1 walking with them on one line. It changes only while the foot is in the air."""
        i = max([-1] + [q for q in range(m, s.n, 2) if s.off[q] <= t]); on = lambda j: 0. if j < 0 or (j >= s.n - 2 and not s.go) else 1.
        return on(i) if i < 0 or t >= s.T[i + 1] else mix(on(i - 2), on(i), smooth((t - s.off[i]) / (s.T[i + 1] - s.off[i])))
    def torso(s, t):
        """Lean (degrees, forward), head against it, how much the body is squashed, how far the head is dragged (share of a leg)."""
        par, u = s.par, s.u(t); beat = math.cos(2 * math.pi * (u - par('down', t))); lag = math.cos(2 * math.pi * (u - par('down', t) - .2)); e = s.env(t); S = s.S
        go = smooth(t / s.T[1]) * (1 if s.go else smooth((s.end - t) / max(4., .7 * S[-1]['step']))); stop = 0. if s.go else max(0., 1 - abs(t - (s.end - .35 * S[-1]['step'])) / S[-1]['step'])
        lean = par('lean', t) * go + par('rock', t) * beat * e + 3.2 * s.back(t) * s.fast - 3.4 * s.hard * smooth(stop) + 3.6 * s.hard * s.over(t)
        return lean, -.72 * lean + par('nod', t) * lag * e, par('squash', t) * par('bounce', t) * beat * e, max(-.0185, min(.0185, (s.hips(t - 1.5) - s.hips(t)) * .3 / s.L))
    def swing(s, m, t):
        """Against the leg on its own side. Upper arm forward of hanging, elbow bent, hand bent, and how far forward the shoulder is (-1 .. 1)."""
        sg = 1 if m == 0 else -1; u, lag, par = s.u(t), s.par('lag', t), s.par; fw = lambda late: math.cos(math.pi * (u - late)) * sg
        return par('hang', t) + par('swing', t) * fw(.05), par('flex', t) + par('pump', t) * (.5 + .5 * fw(.05 + lag)), 6 + 9 * math.sin(math.pi * (u - .05 - 1.6 * lag)) * sg, fw(.06)

def lens(cam, O, k):
    """How a camera sees a point beside, above or in front of someone standing at O, in their drawing's own pixels (x right, y down)."""
    b = cam(O); K = cam.scale(O) * k
    def seen(v): return (cam(O + np.array(v, float)) - b) / K
    seen.big = lambda v: cam.scale(O + np.array(v, float)) / cam.scale(O); return seen

def walk(w, f0, N, art, ch, track, feet, k, stepping, face, slots=None, prof=None, see=None, three=None):
    """Puts a journey into a drawing's channels. "to": x, or [x, z] to go toward or away from the camera as well. Any camera: what the
    drawing cannot show flat (a leg coming at us) is worked out in depth and foreshortened. see(f, O) -> (right, seen) is the camera."""
    x0, z0 = float(ch['x'][f0]), float(ch['z'][f0]); to = w['to'] if isinstance(w['to'], (list, tuple)) else [w['to'], z0]; way = np.array([to[0] - x0, to[1] - z0], float); dist = float(np.hypot(*way)); way /= max(dist, 1e-6); names = [l for l in art.limbs if l[2] in feet]; toward = art.knees == 'toward'
    own = [Leg(art, l) for l in names]; mid = float(np.mean([g.ank[0] for g in own])); made = {}
    def gait(ahead, deep):
        if (ahead, deep) not in made:
            legs = [Leg(prof, l) for l in prof.limbs if l[2] in feet] if deep and toward else own; ahead_ = legs[0].fw if deep else ahead; r = legs[0].L / own[0].L
            made[ahead, deep] = Gait(w, legs, dist / k * r * ahead_, ahead_, None if deep else [1. * (np.mean([q.ank[0] for q in legs]) - g.ank[0]) for g in legs])
        return made[ahead, deep]
    first = gait(1, True); S, n, T, end = first.S, first.n, first.T, first.end
    # hands in pockets stay there for a walk and come out for a run
    held = {l[0]: slots[0](l[0], f0) if slots else None for l in art.limbs}; busy = {a for a, v in held.items() if v == 'pocket'}
    gone = set()
    for a in list(held if toward else busy):
        if any(q['duty'] < 1 for q in S) and any(f'{a}:' in P['kv'].get('if', '') and 'swing' in P['kv']['if'] for P in art.parts):
            r0 = next(i for i, q in enumerate(S) if q['duty'] < 1); slots[1](a, min(N - 1, f0 + int(T[r0]) + 2), 'swing'); slots[1](a, min(N - 1, f0 + int(end) + 5), held[a]); busy.discard(a); gone.add(a)
    A = {b: track(b) for b in ('drop', 'sway', 'spine', 'head')}; size = track('spine.sx', 1.); hdy = track('head.dy'); base = {c: a.copy() for c, a in ch.items()}; last = first.last
    for f in range(f0, min(N, f0 + last + 1)):
        t = float(f - f0); stepping[f] = 1; q = min(t, end); go = first.body(q) / first.total if first.total else 0; ch['x'][f] = x0 + (to[0] - x0) * go; ch['z'][f] = z0 + (to[1] - z0) * go
        O = np.array([ch['x'][f], 0, ch['z'][f]], float); right, seen = see(f, O); side = float(way @ right[[0, 2]]); deep = toward or abs(side) < .93; fc = face[f]; g = gait(1 if side * fc >= 0 else -1, deep); ahead = g.ahead; L = own[0].L; r = L / g.L
        lean, nod, squash, drag = g.torso(t); d = g.hips(t) * r; A['drop'][f] += d; A['sway'][f] += g.sway(t) * r * (side * fc * ahead if deep else 1); size[f] *= 1 - squash; hdy[f] += drag * L
        flat = abs(side) if deep else 1.; sd = (1 if side * fc >= 0 else -1) if deep else ahead; A['spine'][f] += lean * sd * flat; A['head'][f] += nod * sd * flat
        if deep and flat < .7: tip = math.sin(math.radians(lean)) * (1 - flat); size[f] *= 1 - .28 * max(0, tip); hdy[f] += 46 * tip * L / 190
        e = g.env(t); u = g.u(t); over = math.sin(math.pi * u) * e
        if toward:                                                                           # seen from the front the weight goes from side to side
            s1 = 1 if own[1].hip[0] > own[0].hip[0] else -1; lat = over * s1 * (1 - flat); A['sway'][f] += .040 * L * lat; A['spine'][f] -= 1.9 * lat; A['head'][f] += 1.5 * lat
        for m, (l, G) in enumerate(zip(names, own)):
            o, roll, bend, down = g.foot(m, t); h = g.hipat(m, t); p = g.legs[m]
            if not deep:
                feet[l[2]][f] = (o[0], o[1], roll * ahead)
                if G.toe: track(G.toe)[f] = -bend * ahead
                for c, v in zip(('.dx', '.dy'), h): track(l[0] + c)[f] = v
                continue
            hp = p.hip + h + (g.sway(t), g.hips(t)); an = p.ank + o; kn = p.bent(hp, an); lead = (p.hip[0] - p.ank[0]) * ahead; fwd = lambda P_, c: ((P_[0] - p.hip[0]) * ahead + lead * c) * r
            inward = (mid - G.ank[0]) * (.42 if toward else 1.) * g.narrow(m, t); put = []
            for P_, rest, home, c in ((kn, p.knee, G.knee, .5), (an, p.ank, G.ank, 1.)):       # each joint: where it is in the room, then where the camera sees it
                fw = fwd(P_, c) * k; up = max(0., (p.ank[1] + p.d[1] - P_[1]) * r * k); v = seen((way[0] * fw, up, way[1] * fw)); flat_ = seen((0, up, 0)); gx = art.ground[0]; put.append(np.array([gx + (home[0] + inward * c - gx) * (seen.big((way[0] * fw, 0, way[1] * fw)) if toward else 1.) + (v[0] - flat_[0]) * fc, home[1] + (P_[1] - rest[1]) * r + v[1] - flat_[1]]))
            fw = fwd(an, 1.) * k; near_ = min(2., seen.big((way[0] * fw, 0, way[1] * fw))); s_ = math.sin(math.radians(roll)); tall = 1 + ((.42 if s_ > 0 else .30) * s_) * (1 - flat); three[l[2]][f] = (*put[0], *put[1], roll * sd * flat, tall * near_, near_)
            floor = seen((way[0] * fw, 0, way[1] * fw)); feet[l[2]][f] = (put[1][0] - G.ank[0], -1e-3 if down else min(-1e-3, o[1] * r), roll * sd * flat); three[l[2] + '@'][f] = (floor[1], float(down and abs(roll) < .5), 0, 0, 0, 0, 0)
            if G.toe: track(G.toe)[f] = -bend * sd * flat
            track(l[0] + '.dx')[f] = h[0] * r * ahead * sd * flat; track(l[0] + '.dy')[f] = h[1] * r
        arms(art, ch, track, base, f, g, t, smooth(t / (1.7 * T[1])) * smooth((end - t) / (2.4 * (end - T[-2]))) if toward else e, sd, flat, L, toward, busy | (gone if toward else set()) if g.S[min(n - 1, int(u))]['swing'] else {l[0] for l in art.limbs}, three)
    z = min(N, f0 + last + 1); ch['x'][min(N, f0 + int(end)):] = to[0]; ch['z'][min(N, f0 + int(end)):] = to[1]
    for l, G in zip(names, own):
        feet[l[2]][z:] = 0
        for c in [l[0] + '.dx', l[0] + '.dy'] + ([G.toe] if G.toe else []): track(c)[z:] = 0

def arms(art, ch, track, base, f, g, t, e, ahead, flat, L, toward, still, three):
    u = g.u(t)
    for l in art.limbs:
        if not l[0].startswith(('arm', 'swarm')): continue
        m = 0 if l[0][-1] == 'N' else 1; th, bend, hand, fw = g.swing(m, t); ends = [np.array(art.bones[q][1], float) for q in l] + [np.array(art.bones[l[2]][2], float)]
        if not toward: track(l[0] + '.dx')[f] = .8 * g.par('twist', t) * L * fw * ahead * flat * e
        if l[0] in still:                                                                    # hands full: only the jolt of each step reaches them
            track(l[0])[f] += 1.1 * math.cos(2 * math.pi * (u - .3)) * e; track(l[1])[f] += 1.6 * math.cos(2 * math.pi * (u - .42)) * e; continue
        if toward:                                                                           # it swings at us and away: drawn shorter, the hand coming up across the body
            a, b = math.radians(th), math.radians(th + bend); v0, v1 = ends[1] - ends[0], ends[2] - ends[1]; n1 = np.hypot(*v1); inn = 1 if ends[0][0] < art.ground[0] else -1; up = np.array([v0[0] * (1.15 - .15 * math.cos(a)), v0[1] * math.cos(a)]); fo = np.array([v1[0] * math.cos(b) + inn * (.46 * n1) * max(0, math.sin(b)), n1 * math.cos(b)])
            up, fo = (v * math.hypot(1, .45 * np.hypot(*q) / max(1e-6, np.hypot(*v))) / 1.097 for v, q in ((up, v0), (fo, v1))); three[l[2]][f] = (*up, *fo, e, 1 + .14 * math.sin(b), 1 + .14 * math.sin(b)); continue
        rest = [deg(b - a) for a, b in zip(ends, ends[1:])]
        want = [90 - ahead * th, 90 - ahead * (th + bend), 90 - ahead * (th + bend + hand)]; sp = float(ch['spine'][f]); r = [near(want[0] - rest[0] - sp)]; r.append(near(want[1] - rest[1] - sp - r[0])); r.append(near(want[2] - rest[2] - sp - r[0] - r[1]))
        for q, v in zip(l, r):
            b0 = float(base[q][f]) if q in base else float(track(q)[f]); track(q)[f] = b0 + near(v - b0) * e
            if q + '.sx' in ch: ch[q + '.sx'][f] = mix(float(base.get(q + '.sx', ch[q + '.sx'])[f]), 1., e)

def jump(w, f0, N, art, ch, track, feet, k, stepping, face=1):
    """Crouch with the arms back, spring to full stretch, tuck, reach for the ground, give, and come up."""
    legs = [Leg(art, L) for L in art.limbs if L[2] in feet]; L = legs[0].L; x0 = float(ch['x'][f0]); to = w.get('to', x0); total = (to - x0) / k * face; ahead = 1 if total > 0 or (total == 0 and legs[0].fw > 0) else -1; wind, air, land = w.get('wind', 9), w.get('air', 12), w.get('land', 11); high = w.get('high', 1.2) / k; a, b, c = wind + 4, wind + 4 + air, wind + 4 + air + land
    y0 = float(ch['y'][f0]); hips = Path([0, wind, a, a + air * .5, b, b + 3, c], np.array([0, .27, -.02, .05, .03, .27, 0]) * L); lean = Path([0, wind, a, a + air * .5, b, b + 3, c], [0, 17, 7, 4, -3, 13, 0]); arm = Path([0, wind, a, a + air * .55, b, b + 4, c], [0, -52 * min(1, wind / 8), 104, 95, 62, -14, 0]); flex = Path([0, wind, a, b, c], [0, 20, 12, 30, 0]); base = {q: v.copy() for q, v in ch.items()}
    for q in ('drop', 'spine', 'head'): track(q)
    for f in range(f0, min(N, f0 + c + 1)):
        t = f - f0; s = min(1, max(0, (t - a) / air)); fly = 4 * s * (1 - s); ch['x'][f] = x0 + s * (to - x0); ch['y'][f] = y0 - fly * high * k; stepping[f] = 1; d = hips(t); ch['drop'][f] += d; ln = lean(t); ch['spine'][f] += ln * ahead; ch['head'][f] -= .7 * ln * ahead
        for m, g in enumerate(legs):
            r = 0.; o = np.zeros(2)
            if wind < t < a: r = 46 * smooth((t - wind) / 2.5); o = g.roll(r, ahead)
            elif a <= t < b:
                tuck = math.sin(math.pi * s ** .85); fwd = (-.30 * (1 - smooth(s / .6)) * smooth(s * 6) + .30 * smooth((s - .5) / .4) * (1 - smooth((s - .86) / .14))) * (1 if total else 0); o = np.array([fwd * L * ahead + (.10 * L * tuck * (1 if m == 0 else -1)) * ahead, -(.30 + .10 * m) * L * tuck]) + g.roll(46, ahead) * (1 - smooth(s / .3)); r = mix(50, -8, smooth(s / .85)) * (1 - smooth((s - .9) / .1))
            feet[g.names[2]][f] = (o[0], o[1], r * ahead)
            if g.toe: track(g.toe)[f] = -min(max(r, 0), 55) * ahead * (1 - smooth(s / .3))
        e = smooth(t / 5) * smooth((c - t) / 6)
        for l in art.limbs:
            if not l[0].startswith('arm') or w.get('arms') == 'still': continue
            ends = [np.array(art.bones[q][1], float) for q in l] + [np.array(art.bones[l[2]][2], float)]; rest = [deg(z - y) for y, z in zip(ends, ends[1:])]; th = arm(t) * (1 if l[0] == 'armN' else .88); sp = float(ch['spine'][f]); hang = [near(90 - rest[0]), near(rest[0] - rest[1]), near(rest[1] - rest[2])]; r = [hang[0] - sp - ahead * th, hang[1] - ahead * flex(t), hang[2] - ahead * 6]
            for q, v in zip(l, r): b0 = float(base[q][f]) if q in base else 0.; track(q)[f] = b0 + (v - b0) * e
    z = min(N, f0 + c + 1); ch['x'][z - 1:] = to; ch['y'][z:] = y0
    for g in legs:
        feet[g.names[2]][z:] = 0
        if g.toe: track(g.toe)[z:] = 0

def sheet(fn, move, out, view='side', frames=12):
    """A motion sheet: one full cycle (or a jump, a start, a stop) drawn pose by pose, as an animator would pin it up."""
    import skia
    from . import act, drawn
    art = drawn.load(fn); w = json.loads(move) if move[0] == '{' else {'style': move, 'steps': 7}; k = .0145; way = 1 if art.faces == 'right' else -1
    if 'high' in w or 'air' in w: b = {'f': 1, 'jump': w}; a, z = 1, 1 + w.get('wind', 9) + w.get('air', 12) + w.get('land', 11) + 4
    else:
        S = plan(w); L = float(np.mean([Leg(art, l).L for l in art.limbs if l[2].startswith('foot')])); w.setdefault('to', way * k * L * sum(q['stride'] for q in S[1:])); b = {'f': 1, 'walk': w}; T = np.cumsum([0] + [q['step'] for q in S]) + 1; a, z = (int(T[2]), int(T[4])) if 'from' not in w else (w['from'], w['until'])
    P = act.solve({'fps': 24, 'size': [1920, 1080], 'frames': z + 40, 'cuts': [{'from': 0, 'cam': [[0, 0, 0, 10]]}], 'actors': {'a': {'art': fn, 'facing': (view + ' ' if view else '') + art.faces, 'beats': [b]}}}); A = drawn.view(fn, view); W, H = A.size[0] * .95, A.size[1] * 1.28; cols = min(6, frames); rows = -(-frames // cols); s = skia.Surface(int(W * cols), int(H * rows)); c = s.getCanvas(); c.clear(skia.ColorWHITE)
    for i in range(frames):
        f = round(a + (z - a) * i / (frames if 'jump' not in b else frames - 1)); p = P[f]['a']; c.save(); c.translate(W * (i % cols + .5), H * (i // cols + .95)); c.drawLine(-W / 2, 0, W / 2, 0, skia.Paint(Color=0xff9aa4b0, StrokeWidth=2)); c.drawString(str(f), -W / 2 + 8, -H * .9, skia.Font(skia.Typeface('Helvetica'), 20), skia.Paint(Color=0xff607080)); c.scale(p['face'], 1); c.translate(-A.ground[0], -A.ground[1] + p['y'] / p['k']); drawn.draw(c, A, act.pose(A, p), skip=('shadow',)); c.restore()
    s.makeImageSnapshot().save(out, skia.kPNG)
if __name__ == '__main__':
    import json, sys
    sheet(*sys.argv[1:5])
