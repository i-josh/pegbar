"""Curves, inverse kinematics and secondary-motion physics."""
import math
import numpy as np

def V(x, y): return np.array([x, y], float)
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return V(v[0] * c - v[1] * s, v[0] * s + v[1] * c)
def norm(v):
    n = math.hypot(v[0], v[1])
    return v / n if n > 1e-9 else V(0, 0)

def spline(pts, closed=False, n=10):
    """Centripetal-ish Catmull-Rom through every point."""
    P = np.asarray(pts, float)
    k = len(P)
    if k < 3: return P
    if closed: Q = np.vstack([P[-1], P, P[0], P[1]]); segs = k
    else: Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); segs = k - 1
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(segs):
        a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: out.append(P[-1:])
    return np.vstack(out)

def normals(L):
    d = np.gradient(L, axis=0)
    ln = np.hypot(d[:, 0], d[:, 1])[:, None]
    d = d / np.maximum(ln, 1e-9)
    return np.stack([-d[:, 1], d[:, 0]], 1)

def tube(center, widths, cap_end=True, cap_start=True, n=9):
    """Curve deformer: a limb of varying radius swept along a bent spine."""
    L = spline(center, n=n) if len(center) > 2 else np.linspace(center[0], center[1], n)
    N = normals(L)
    u = np.linspace(0, 1, len(L))
    W = np.interp(u, np.linspace(0, 1, len(widths)), widths)[:, None]
    A, B = L + N * W, L - N * W
    def cap(c, frm, r, sgn):
        a0 = math.atan2(frm[1], frm[0])
        return [c + r * V(math.cos(a0 + sgn * t), math.sin(a0 + sgn * t)) for t in np.linspace(0, math.pi, 9)[1:-1]]
    out = [A]
    if cap_end: out.append(np.array(cap(L[-1], N[-1], W[-1, 0], -1)))
    out.append(B[::-1])
    if cap_start: out.append(np.array(cap(L[0], -N[0], W[0, 0], -1)))
    return np.vstack(out)

def ik(a, target, l1, l2, bend):
    """Two-bone IK. Returns (joint, end, overreach). bend=+1/-1 picks the side."""
    d = target - a
    dist = math.hypot(*d)
    reach = (l1 + l2) * 0.9995
    over = max(0.0, dist - reach)
    D = clamp(dist, abs(l1 - l2) + 1e-3, reach)
    dirn = norm(d)
    end = a + dirn * D
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    return a + dirn * x + V(-dirn[1], dirn[0]) * h * bend, end, over

class Spring:
    """Damped follower. freq in Hz, damp<1 overshoots. Integrated in sub-steps so it is stable and deterministic."""
    def __init__(self, x, freq, damp, fps=24):
        self.x = np.array(x, float); self.v = self.x * 0; self.w = freq * 2 * math.pi; self.z = damp; self.dt = 1 / fps / 8
    def step(self, target):
        t = np.asarray(target, float)
        for _ in range(8):
            self.v = self.v + (self.w ** 2 * (t - self.x) - 2 * self.z * self.w * self.v) * self.dt
            self.x = self.x + self.v * self.dt
        return self.x.copy()

class Chain:
    """Verlet strand for scarves, hair, ropes."""
    def __init__(self, root, n, seg, rest_dir, stiff=0.12, drag=0.90, grav=0.5):
        self.rest = rest_dir; self.seg = seg; self.stiff = stiff; self.drag = drag; self.grav = grav
        self.p = np.array([root + rest_dir * seg * i for i in range(n)], float); self.q = self.p.copy()
    def step(self, root, wind=V(0, 0), rest_dir=None, floor=None):
        rd = self.rest if rest_dir is None else rest_dir
        old_root = self.p[0].copy()
        for s in range(4):
            r = lerp(old_root, root, (s + 1) / 4)
            v = (self.p - self.q) * self.drag ** 0.25
            self.q = self.p.copy()
            self.p = self.p + v + (V(0, self.grav) + wind) / 16
            tgt = r + np.outer(np.arange(len(self.p)) * self.seg, rd)
            self.p += (tgt - self.p) * self.stiff / 4
            for _ in range(14):
                self.p[0] = r
                d = self.p[1:] - self.p[:-1]
                for i in range(len(d)):
                    e = self.p[i + 1] - self.p[i]; L = math.hypot(*e) or 1e-6
                    c = e * (1 - self.seg / L)
                    if i == 0: self.p[1] -= c
                    else: self.p[i] += c * .5; self.p[i + 1] -= c * .5
            if floor is not None: self.p[:, 1] = np.minimum(self.p[:, 1], floor)
        return self.p.copy()
