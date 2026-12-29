"""Sound made from numbers: a few instruments, the sea, wind, steps and a room, for the track of a film. No samples, no voice.

  T = Track(38.3)                          seconds
  T.add(pluck(293.7, 3), 4.2, .5, -.2)     a sound, when it starts, how loud, where it stands (-1 left, 1 right)
  T.add(pluck(293.7, 3), 4.2, .5, room=.4)   how much of it the room gives back
  T.write('out/film.wav', lufs=-16)        a shot with "sound": "out/film.wav" gets it from render.py

hz('D4') is a note. pluck: harp or guitar; keys: felt piano; bell: glass, music box; strings: slow bows on a list of notes; flute; sea, wind, step, crunch, clink, paper, knock, gull, rain, rails, hiss, horn."""
import math, re, subprocess, wave
import numpy as np
SR = 48000
def hz(n): m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', n); return 440 * 2 ** ((dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]] + 12 * int(m[3]) - 57) / 12)
def secs(d): return np.arange(int(d * SR)) / SR
def smooth(t, a, b): u = np.clip((t - a) / max(1e-9, b - a), 0, 1); return u * u * (3 - 2 * u)
def band(x, lo=0, hi=1e9, soft=.35):
    """Keep what lies between two frequencies; the edges are gentle (soft: in octaves)."""
    F = np.fft.rfft(x, axis=0); f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1e-3); g = 1 / (1 + (lo / f) ** (2 / soft)) if lo else np.ones(len(f)); g = g / (1 + (f / hi) ** (2 / soft)); return np.fft.irfft(F * (g if x.ndim == 1 else g[:, None]), len(x), axis=0)
def noise(d, seed): return np.random.default_rng(seed).standard_normal(int(d * SR))
def tones(f, d, parts):
    """Partials: (multiple, level, seconds it takes to fade)."""
    t = secs(d); return sum(a * np.sin(2 * math.pi * f * m * t + m) * np.exp(-t / k) for m, a, k in parts if f * m < 16000)
def pluck(f, d=3., bright=.5):
    t = secs(d); k = min(3., 420 / f) + .25; x = tones(f, d, [(n * math.sqrt(1 + 9e-5 * n * n), (bright ** (n - 1)) * abs(math.sin(math.pi * n * .19)) * 1.9, k / (1 + .45 * (n - 1))) for n in range(1, 14)]); return x * smooth(t, 0, .004) * (1 - smooth(t, d - .15, d))
def keys(f, d=4.):
    t = secs(d); k = min(3.4, 520 / f) + .4; x = tones(f, d, [(n * math.sqrt(1 + 4e-4 * n * n), .42 ** (n - 1) * v, k / (1 + .6 * (n - 1))) for v in (.6,) for n in range(1, 9)]) + tones(f * 1.0009, d, [(1, .4, k * .8), (2, .12, k * .5)]); th = band(noise(d, int(f)), 80, 700) * np.exp(-t / .02) * .10; return (x + th) * smooth(t, 0, .009) * (1 - smooth(t, d - .3, d))
def bell(f, d=4.): t = secs(d); return tones(f, d, [(1, .7, 1.5), (2.0, .12, 1.0), (2.76, .20, .55), (5.4, .09, .22), (8.9, .04, .1)]) * smooth(t, 0, .002) * (1 - smooth(t, d - .3, d))
def flute(f, d, seed=1):
    t = secs(d); vib = 1 + .0045 * np.sin(2 * math.pi * 4.8 * t) * smooth(t, .25, .9); ph = 2 * math.pi * np.cumsum(f * vib) / SR; x = np.sin(ph) + .22 * np.sin(2 * ph + .4) + .09 * np.sin(3 * ph + 1) + band(noise(d, seed), f * .8, f * 2.6) * .05; return x * smooth(t, 0, .11) * (1 - smooth(t, d - .28, d)) * (.85 + .15 * np.sin(2 * math.pi * 4.8 * t + 1) * smooth(t, .3, 1.))
def strings(notes, d, rise=.9, fall=1.2, bright=1500, seed=0):
    """A small section: five players a note, none quite in tune, left to right."""
    t = secs(d); r = np.random.default_rng(seed); out = np.zeros((len(t), 2))
    for f in notes:
        for p in range(5):
            w = 1 + r.normal(0, .0016) + .0022 * np.sin(2 * math.pi * r.uniform(4.6, 5.6) * t + r.uniform(0, 6)); ph = np.cumsum(f * w) / SR + r.uniform(); n = int(min(14, 9000 / f)); x = sum(np.sin(2 * math.pi * k * ph) / k for k in range(1, n + 1)); q = .5 + .42 * (p - 2) / 2; out += x[:, None] * (math.cos(q * math.pi / 2), math.sin(q * math.pi / 2))
    return band(out, 60, bright, .6) * (smooth(t, 0, rise) * (1 - smooth(t, d - fall, d)))[:, None] / (5 * len(notes) ** .6)
def sea(d, seed=3, every=6.5):
    """Waves that come in, break and drain off, no two alike, over a low roll."""
    r = np.random.default_rng(seed); n = int(d * SR); t = secs(d)[:n]; out = np.stack([band(noise(d, seed + k), 50, 320) * .5 for k in (1, 2)], 1); at = -3.
    hiss = np.stack([band(noise(d, seed + k), 500, 5200, 1.2) for k in (3, 4)], 1); wash = np.stack([band(noise(d, seed + k), 180, 1300, .9) for k in (5, 6)], 1); a = np.zeros(n); b = np.zeros(n)
    while at < d: q = r.uniform(.6, 1.); u = t - at; a += q * smooth(u, .8, 2.4) * np.exp(-np.maximum(0, u - 2.4) / 1.5); b += q * smooth(u, 0, 2.) * np.exp(-np.maximum(0, u - 2.) / 1.1); at += every * r.uniform(.75, 1.25)
    return out * .4 + hiss * a[:, None] * 1.1 + wash * b[:, None] * 1.2 + hiss * .05
def wind(d, seed=8): t = secs(d); a = .5 + .28 * np.sin(2 * math.pi * t / 9.1) + .2 * np.sin(2 * math.pi * t / 5.3 + 2); return np.stack([band(noise(d, seed + k), 170, 520, .6) * a * .5 for k in (0, 1)], 1)
def step(seed=0, heavy=.5):
    """A boot on a dirt road: the heel, then grit under the sole."""
    d = .32; t = secs(d); r = np.random.default_rng(seed); f = 95 - 30 * heavy; x = np.sin(2 * math.pi * f * t * (1 - .5 * t)) * np.exp(-t / .035) * (.5 + .5 * heavy); g = band(noise(d, seed), 700, 3800, .8); e = np.exp(-t / .03) * .3 + smooth(t, .05, .09) * np.exp(-np.maximum(0, t - .09) / .05) * r.uniform(.25, .5); return (x * .8 + g * e * 1.9) * (1 - smooth(t, d - .05, d))
def clink(seed=0, f=2100): d = .9; t = secs(d); return tones(f * (1 + .02 * (seed % 5)), d, [(1, .5, .09), (1.51, .35, .13), (2.34, .3, .06), (3.7, .15, .03)]) + band(noise(d, seed), 1500, 7000) * np.exp(-t / .008) * .2
def knock(f=62, d=2.4): t = secs(d); return np.sin(2 * math.pi * f * t + 2.2 * np.exp(-t / .03)) * np.exp(-t / .45) + band(noise(d, 5), 120, 900) * np.exp(-t / .03) * .5
def gull(seed=0):
    d = .62; t = secs(d); f = 1050 + 420 * np.sin(math.pi * np.clip(t / d, 0, 1) ** .6) - 260 * t / d; ph = 2 * math.pi * np.cumsum(f * (1 + .012 * np.sin(2 * math.pi * 31 * t))) / SR; return (np.sin(ph) + .5 * np.sin(2 * ph) + .25 * np.sin(3 * ph)) * smooth(t, 0, .06) * (1 - smooth(t, d * .55, d))
class Track:
    def __init__(s, d): s.d = d; s.dry = np.zeros((int(d * SR), 2)); s.wet = np.zeros((int(d * SR), 2))
    def add(s, x, at, gain=1., pan=0., room=.25, fade=None):
        """fade: (seconds of the film, level) marks that ride the volume."""
        if x.ndim == 1: q = (pan + 1) * math.pi / 4; x = x[:, None] * (math.cos(q) * 1.3, math.sin(q) * 1.3)
        i = int(round(at * SR)); a, b = max(0, -i), min(len(x), len(s.dry) - i)
        if b <= a: return
        x = x[a:b] * gain; i = max(0, i)
        if fade: x = x * np.interp((i + np.arange(len(x))) / SR, *zip(*fade))[:, None]
        s.dry[i:i + len(x)] += x; s.wet[i:i + len(x)] += x * room
    def part(s, a, b):
        """The seconds a to b as a track of their own; what still rings at b rings on."""
        p = object.__new__(Track); i = int(a * SR); p.d = b - a; j = min(len(s.dry), i + int((b - a + 4) * SR)); p.dry, p.wet = s.dry[i:j], s.wet[i:j]; return p
    def mix(s, tail=2.6, end=1.4):
        n = len(s.dry); r = np.random.default_rng(1); m = int(tail * SR); t = np.arange(m) / SR; ir = band(r.standard_normal((m, 2)), 160, 4200, 1.) * (np.exp(-t / (tail / 5.5)) * smooth(t, .012, .03))[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); N = n + m
        out = s.dry + np.fft.irfft(np.fft.rfft(s.wet, N, axis=0) * np.fft.rfft(ir, N, axis=0), N, axis=0)[:n]; t = np.arange(n) / SR; return band(out, 28, 1e9) * (smooth(t, 0, .25) * (1 - smooth(t, s.d - end, s.d)))[:, None]
    def write(s, fn, lufs=-16., **k):
        x = s.mix(**k); x /= np.abs(x).max() * 1.2; save(fn, x); g = lufs - loud(fn)[0]; y = x * 10 ** (g / 20); top = .84; y = np.where(np.abs(y) > .6 * top, np.sign(y) * top * (.6 + .4 * np.tanh((np.abs(y) / top - .6) / .4)), y); save(fn, y); return loud(fn)
def save(fn, x):
    with wave.open(fn, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
def loud(fn):
    """Loudness (LUFS) and true peak (dB) of a file."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', fn, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[-1]; return float(re.search(r'I:\s+(-?[\d.]+)', r)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', r)[1])
def rain(d, seed=20):
    """Rain on earth and water: a wide hiss with single drops in it."""
    r = np.random.default_rng(seed); x = np.stack([band(noise(d, seed + k), 900, 9000, 1.5) for k in (0, 1)], 1) * .22 + np.stack([band(noise(d, seed + k), 200, 900, 1.) for k in (2, 3)], 1) * .12
    for _ in range(int(d * 26)): i = int(r.uniform(0, max(1, len(x) - 900))); f = r.uniform(1400, 4200); t = np.arange(900) / SR; x[i:i + 900] += (np.sin(2 * math.pi * f * t) * np.exp(-t / .003) * r.uniform(.05, .3))[:, None] * np.array([r.uniform(.2, 1), r.uniform(.2, 1)])
    return x
def crunch(seed=0, heavy=.5):
    """A boot in dry snow: it gives way in small squeaks and packs down."""
    d = .36; t = secs(d); r = np.random.default_rng(seed); g = band(noise(d, seed), 420 - 160 * heavy, 2600 - 700 * heavy, .7); e = smooth(t, 0, .02) * np.exp(-t / .05) * .55 + smooth(t, .07, .13) * np.exp(-np.maximum(0, t - .13) / .06); grain = .45 + .55 * np.abs(band(r.standard_normal(len(t)), 25, 90)) / .05 * .2; return (g * e * np.clip(grain, 0, 1.6) * 1.5 + np.sin(2 * math.pi * 62 * t) * np.exp(-t / .04) * .35 * heavy) * (1 - smooth(t, d - .05, d))
def paper(seed=0): d = .34; t = secs(d); r = np.random.default_rng(seed); e = sum(r.uniform(.3, 1) * np.exp(-np.maximum(0, t - a) / .018) * (t >= a) for a in np.sort(r.uniform(0, .22, 6))); return band(noise(d, seed), 1800, 7500) * e * .5
def rails(d, speed):
    """A train on its rails. speed(t): 0 standing, 1 as fast as it goes; the joints beat as quickly as it runs."""
    t = secs(d); v = np.clip(np.array([speed(q) for q in np.arange(0, d + .05, .05)]), 0, 1); v = np.interp(t, np.arange(len(v)) * .05, v); roll = np.stack([band(noise(d, 60 + k), 45, 330, .7) for k in (0, 1)], 1) * (v ** .7)[:, None] * 1.1; hum = (np.sin(2 * math.pi * np.cumsum(46 + 40 * v) / SR) * .10 + np.sin(2 * math.pi * np.cumsum(92 + 80 * v) / SR) * .05) * (.35 + .65 * v); ph = np.cumsum(v * 1.9) / SR; hit = np.zeros(len(t)); k = 1
    for j in np.flatnonzero(np.diff(np.floor(ph)) > 0):
        for lag, g in ((0, 1.), (.13, .8)):
            i = int(j + lag * SR / max(.35, v[j])); m = min(len(t) - i, int(.16 * SR))
            if m > 0: q = np.arange(m) / SR; hit[i:i + m] += (np.sin(2 * math.pi * 88 * q) * np.exp(-q / .03) + band(noise(.16, k)[:m], 300, 1800) * np.exp(-q / .012) * .6) * g * v[j] ** .5 * .5; k += 1
    return roll + (hum + hit)[:, None]
def hiss(d=1.6, seed=31): t = secs(d); return band(noise(d, seed), 2200, 9500, 1.) * smooth(t, 0, .05) * np.exp(-t / (d / 3.2)) * .5
def horn(d=1.5):
    t = secs(d); return sum(a * np.sin(2 * math.pi * f * k * t + k) / k for f, a in ((277.2, .5), (349.2, .45), (415.3, .3)) for k in (1, 2, 3, 4)) * smooth(t, 0, .07) * (1 - smooth(t, d - .35, d)) * .5
