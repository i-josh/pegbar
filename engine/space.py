"""Shallow 3D for a 2D rig: x right, y down, z toward the viewer. Joints live here, drawings are made from their projection."""
import math
import numpy as np
TILT = .12                                              # how far depth drops down the picture (camera slightly above)
PERSP = 700.0                                           # distance at which size halves
def persp(z): return 1.0 / (1.0 - z / PERSP)
def V3(x, y, z=0.0): return np.array([x, y, z], float)
def unit(v): n = math.sqrt(float(v @ v)); return v / n if n > 1e-9 else v * 0
def proj(p): return np.array([p[0], p[1] + TILT * p[2]])
def axes(yaw):
    """(lateral, forward) of a body facing yaw: 0 = viewer, +90deg = screen right, 180 = away."""
    s, c = math.sin(yaw), math.cos(yaw); return V3(c, 0, -s), V3(s, 0, c)
def spin(v, axis, a):
    c, s = math.cos(a), math.sin(a); return v * c + np.cross(axis, v) * s + axis * (axis @ v) * (1 - c)
def ik3(a, target, l1, l2, pole, soft=0.0):
    """Two bones in depth, joint pushed toward `pole`. -> joint, end, overreach
    soft: ease into full extension (bones give a few percent) so the joint never snaps straight."""
    d = target - a; dist = math.sqrt(float(d @ d)); ds = soft * (l1 + l2); da = l1 + l2 - ds
    if soft and dist > da: k = dist / (da + ds * (1 - math.exp(-(dist - da) / ds))); l1, l2 = l1 * k, l2 * k
    reach = (l1 + l2) * .9995; over = max(0.0, dist - reach)
    D = max(abs(l1 - l2) + 1e-3, min(dist, reach)); u = unit(d) if dist > 1e-6 else V3(0, 1, 0)
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = pole - u * (pole @ u); return a + u * x + unit(p) * h, a + u * D, over
def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi
