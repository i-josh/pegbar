"""Music for a film of any length, laid so that the tune comes in on one moment of the picture and the full chord opens on another.

  score(track, 'waltz', tune=15.6, swell=33.5)       tune, swell: seconds; without them they are placed by the length of the film

waltz: a harp, strings and a slow tune in D;  sad: the same in D minor, darker;  quiet: harp and a few bells, no tune.  The bars are 2.2 to 3 seconds and fit both moments."""
from .sound import *
CH = ['D2 A2 D3 F#3 A3 E4', 'B1 F#2 B2 D3 A3 D4', 'G1 D2 B2 D3 F#3 B3', 'A1 E2 A2 D3 E3 A3', 'B1 F#2 B2 D3 F#3 C#4', 'A1 E2 A2 D3 E3 B3', 'D2 A2 D3 F#3 A3 E4', 'G1 D2 G2 B2 D3 A3',
      'F#1 D2 A2 D3 F#3 A3', 'B1 F#2 B2 D3 F#3 A3', 'G1 D2 G2 B2 F#3 B3', 'A1 E2 A2 C#3 E3 A3', 'G1 E2 B2 D3 G3 B3', 'D2 A2 D3 F#3 A3 D4', 'D2 A2 D3 F#3 A3 E4']
TUNE = {6: [(0, 'A4', 1), (1, 'D5', 1), (2, 'E5', 1)], 7: [(0, 'F#5', 2), (2, 'E5', 1)], 8: [(0, 'D5', 1.5), (1.5, 'E5', .5), (2, 'A4', 1)], 9: [(0, 'B4', 2), (2, 'D5', 1)], 10: [(0, 'B4', 1), (1, 'D5', 1), (2, 'G5', 1)], 11: [(0, 'F#5', 1.5), (1.5, 'E5', 1.5)],
        12: [(0, 'D5', 1), (1, 'E5', 1), (2, 'G5', 1)], 13: [(0, 'A5', 2.6)], 14: [(0, 'F#5', 1), (1, 'D5', 2)]}
STYLES = ('waltz', 'sad', 'quiet', 'none')
def plan(D, tune=None, swell=None):
    """The bars: (when each begins, which one it is, how long a bar lasts)."""
    if tune is None: tune = max(0, (swell if swell is not None else D * .85) - 2.55 * max(2, round(((swell if swell is not None else D * .85)) * .6 / 2.55)))
    if swell is None or swell <= tune + 2: swell = max(tune + 5.1, min(D - 4, tune + 2.55 * round((D - 4.5 - tune) / 2.55)))
    n = max(1, round((swell - tune) / 2.55)); bar = (swell - tune) / n; body = ([6, 7, 8, 9, 10, 11] * n)[:n - 1] + [12]; k = 0; out = [(tune + j * bar, c) for j, c in enumerate(body + [13])]; t = swell + bar
    while t < D - 1.2: out.append((t, 14 if k % 2 == 0 else 7)); k += 1; t += bar
    t = tune - bar; j = 0
    while t > -.8 * bar: out.append((t, 5 if j == 0 and tune > 2 * bar else (3, 2, 1, 0)[(j - 1) % 4])); j += 1; t -= bar
    return sorted(out), bar
KEYS = (0, 5, -2, 3, -4)                                                                    # each further piece in another key
def score(M, style='waltz', tune=None, swell=None, piece=0):
    if style == 'none': return
    if M.d < 6: return
    if tune is not None and tune > M.d - 9: tune = None                                       # a tune needs room
    if swell is not None and (swell > M.d - 1 or swell < 4): swell = None
    B, bar = plan(M.d, tune, swell); up = 2 ** (KEYS[piece % 5] / 12); lead = piece % 3; q = bar / 3; first = next(t for t, c in B if c >= 6); calm = style == 'quiet'; sad = style == 'sad'
    def note(n): n = {'F#': 'F', 'B': 'Bb'}.get(n[:-1], n[:-1]) + n[-1] if sad else n; return hz(n) * up
    for i, (t, c) in enumerate(B):
        N = [note(v) for v in CH[c].split()]; after = t >= first - .01; last = i == len(B) - 1; g = .42 if c in (13, 14) else .36 if after else .24 if c == 5 else .34
        for j, k in enumerate([0, 1, 2, 3, 4, 5] if c >= 13 else [0, 2, 3, 4, 5, 3]):
            if (c == 5 and j not in (0, 3)) or (last and j > 4): continue
            if t + j * q / 2 > .05: M.add(pluck(N[k], 3.6, .68 if not sad else .58), t + j * q / 2 + .012 * ((j * 5 + i) % 3 - 1), g * (.66 if j else .7), -.35 + .12 * k, room=.5)
        if t > 0 and (after or i % 2 == 0): M.add(keys(N[0] * (2 if N[0] < 50 else 1), 4.), t, .20 if after else .11, -.1, room=.4)
        if (after or c in (3, 5)) and t > 0 and not calm:
            V = [N[1], N[3], N[4]] if not after else [N[0] * (2 if N[0] < 60 else 1), N[1] * 2, N[3], N[4]] + ([N[3] * 2, N[4] * 2] if c >= 13 else []); M.add(strings(V, (bar + 1.3) if not last else max(1.6, M.d - t + .3), .25 if c == 6 and t == first else .7, 1.3, 1300 if not after else (1700 if sad else 2600) if c < 13 else 4200, i), t - (.05 if t == first else .25), {3: .10, 5: .16, 12: .30, 13: .40, 14: .34}.get(c, .23), room=.6)
        for b, n, l in TUNE.get(c, ()) if after else ():
            f = note(n)
            if calm:
                if b == 0: M.add(bell(f, 3.5), t, .16, .2, room=.9)
                continue
            if lead == 1: M.add(flute(f, l * q + .22, i), t + b * q - .03, .34, -.1, room=.75); M.add(pluck(f, 2.6, .6), t + b * q, .16, .15, room=.6); continue
            if lead == 2: M.add(strings([f, f / 2], l * q + .5, .25, .5, 2600, i), t + b * q - .08, .36, .1, room=.7); M.add(bell(f * 2, 2.5), t + b * q, .06, .25, room=.8); continue
            M.add(keys(f, 3.4), t + b * q, .50, .08, room=.55); M.add(bell(f * 2, 2.5), t + b * q, .10 if not sad else .05, .25, room=.8)
            if c >= 10 or sad: M.add(flute(f, l * q + .22, i), t + b * q - .03, .18 if c >= 13 else .13, -.15, room=.7)
