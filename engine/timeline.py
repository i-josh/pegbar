"""Keyframed channels with animator-style easing, layering and exposure (ones / twos)."""
import math, bisect
EASE = {
    'linear': lambda t: t,
    'inout': lambda t: t * t * (3 - 2 * t),
    'in': lambda t: t * t,                                  # slow out of the pose
    'out': lambda t: 1 - (1 - t) ** 2.4,                    # snap, then cushion in
    'snap': lambda t: 1 - (1 - t) ** 4,
    'over': lambda t: (lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2)(t ** 1.7),  # overshoot then settle
    'hold': lambda t: 0.0 if t < 1 else 1.0,
}
class Track:
    def __init__(self, default=0.0): self.d = default; self.k = []
    def key(self, f, v, ease='inout'):
        self.k = [q for q in self.k if q[0] != f]; bisect.insort(self.k, (f, v, ease)); return self
    def to(self, f0, f1, v, ease='inout'):
        """Move from whatever is current at f0 to v by f1."""
        cur = self.at(f0); self.k = [q for q in self.k if q[0] < f0]
        self.key(f0, cur, 'hold' if self.k and abs(self.k[-1][1] - cur) < 1e-9 else 'inout'); return self.key(f1, v, ease)
    def at(self, f):
        k = self.k
        if not k: return self.d
        if f <= k[0][0]: return k[0][1]
        if f >= k[-1][0]: return k[-1][1]
        i = bisect.bisect_right(k, (f, math.inf, '')) - 1
        a, b = k[i], k[i + 1]
        return a[1] + (b[1] - a[1]) * EASE[b[2]]((f - a[0]) / (b[0] - a[0]))
class Timeline:
    def __init__(self, defaults): self.t = {n: Track(v) for n, v in defaults.items()}
    def __getitem__(self, n): return self.t[n]
    def at(self, f): return {n: t.at(f) for n, t in self.t.items()}
def exposure(f, twos):
    """Drawing number shown on frame f, given [(start,end)] ranges held on twos."""
    for a, b in twos:
        if a <= f < b: return a + (f - a) // 2 * 2
    return f
