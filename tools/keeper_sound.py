"""The track of The Keeper: a slow waltz in D, the sea, the wind and their steps. The bars are laid so that he knows her on a downbeat, and the lighthouse is lit on another."""
import os, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from engine.sound import *
import keeper as k
at = {}; t = 0
for n, v in k.CUTS.items(): at[n] = t / 24; t += v
D = t / 24; KNOWS = at['face'] + 50 / 24; LIT = at['light'] + 34 / 24; BAR = (LIT - KNOWS) / 7; T0 = KNOWS - 6 * BAR; Q = BAR / 3; B = lambda bar, beat=0.: T0 + bar * BAR + beat * Q
CH = ['D2 A2 D3 F#3 A3 E4', 'B1 F#2 B2 D3 A3 D4', 'G1 D2 B2 D3 F#3 B3', 'A1 E2 A2 D3 E3 A3', 'B1 F#2 B2 D3 F#3 C#4', 'A1 E2 A2 D3 E3 B3', 'D2 A2 D3 F#3 A3 E4', 'G1 D2 G2 B2 D3 A3',
      'F#1 D2 A2 D3 F#3 A3', 'B1 F#2 B2 D3 F#3 A3', 'G1 D2 G2 B2 F#3 B3', 'A1 E2 A2 C#3 E3 A3', 'G1 E2 B2 D3 G3 B3', 'D2 A2 D3 F#3 A3 D4', 'D2 A2 D3 F#3 A3 E4']
TUNE = [(6, 0, 'A4', 1), (6, 1, 'D5', 1), (6, 2, 'E5', 1), (7, 0, 'F#5', 2), (7, 2, 'E5', 1), (8, 0, 'D5', 1.5), (8, 1.5, 'E5', .5), (8, 2, 'A4', 1), (9, 0, 'B4', 2), (9, 2, 'D5', 1), (10, 0, 'B4', 1), (10, 1, 'D5', 1), (10, 2, 'G5', 1), (11, 0, 'F#5', 1.5), (11, 1.5, 'E5', 1.5),
        (12, 0, 'D5', 1), (12, 1, 'E5', 1), (12, 2, 'G5', 1), (13, 0, 'A5', 2.6), (14, 0, 'F#5', 1), (14, 1, 'D5', 2)]
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out/keeper.wav'
def track():
    M = Track(D)
    # what is there: sea and wind, nearer in the wide shots
    M.add(sea(D + .1), 0, .62, room=.05, fade=[(0, 1), (at['her'], .85), (at['face'], .8), (at['face'] + 1, .45), (at['both'], .45), (at['both'] + 1, .75), (at['light'], .8), (D, 1)]); M.add(wind(D + .1), 0, .20, room=.05)
    for s, a, p in ((1.5, .020, .5), (2.15, .015, .55), (6.9, .008, -.6)): M.add(gull(), s, a, p, room=1.2)
    # steps: a heel comes down at phase 0 for one foot and at a half for the other
    def steps(shot, cycle, phase, gain, heavy, pan, n0=0):
        c = cycle / 2; q = (-phase * 2) % 1; j = 0
        while (f := (q + j) * c) < k.CUTS[shot]:
            if f >= n0: M.add(step(int(f * 7) + int(heavy * 100), heavy), at[shot] + f / 24, 2.6 * gain * (.85 + .3 * ((j * 7) % 5) / 5), pan(f) if callable(pan) else pan, room=.08)
            j += 1
    steps('road', 28, 0, .10, .3, lambda f: -.5 + f / 240); steps('her', 24, 0, .26, .3, -.05); steps('smile', 24, 0, .14, .3, 0); steps('both', k.CY, 0, .24, .3, lambda f: -.8 + f / 110, 8)
    for shot, g in (('along', .26), ('light', .10)): steps(shot, k.CY, .2, g, .3, .2); steps(shot, k.HC, 0, g * 1.25, .85, -.2)
    # the lantern: its handle as it is lifted, a small swing now and then
    h = at['him']
    for f, a in ((30, .05), (41, .07), (49, .05), (61, .03)): M.add(clink(f), h + f / 24, a, -.3, room=.3)
    for j in range(9): M.add(clink(j, 1800), at['along'] + (6 + j * 14.5) / 24, .014 + .006 * (j % 2), -.2, room=.3)
    # the music: a harp that walks, strings from the moment he looks, the tune when he knows her
    for b, c in enumerate(CH):
        N = [hz(q) for q in c.split()]; thin = b == 5; g = .34 if b < 4 else .24 if b < 6 else .36 if b < 13 else .42; o = [0, 2, 3, 4, 5, 3] if b < 13 else [0, 1, 2, 3, 4, 5]
        for j, i in enumerate(o):
            if thin and j not in (0, 3): continue
            if b == 14 and j > 4: continue
            M.add(pluck(N[i], 3.6, .68), B(b, j * .5) + .012 * ((j * 5 + b) % 3 - 1), g * (.66 if j else .7), -.35 + .12 * i, room=.5)
        if b >= 6 or b in (0, 2, 4): M.add(keys(N[0] * (2 if N[0] < 50 else 1), 4.), B(b), .20 if b >= 6 else .11, -.1, room=.4)
    for b in range(3, 15):
        N = [hz(q) for q in CH[b].split()]; g = {3: .10, 4: .13, 5: .16, 6: .24, 12: .30, 13: .40, 14: .34}.get(b, .23); V = [N[1], N[3], N[4]] if b < 6 else [N[0] * (2 if N[0] < 60 else 1), N[1] * 2, N[3], N[4]] + ([N[3] * 2, N[4] * 2] if b >= 13 else [])
        M.add(strings(V, BAR + 1.3 if b < 14 else 3.4, .7 if b != 6 else .25, 1.3, 1300 if b < 6 else 2600 if b < 13 else 4200, b), B(b) - (.25 if b != 6 else .05), g, room=.6)
    for b, q, n, l in TUNE:
        f = hz(n); M.add(keys(f, 3.4), B(b, q), .50, .08, room=.55); M.add(bell(f * 2, 2.5), B(b, q), .10, .25, room=.8)
        if b >= 10: M.add(flute(f, l * Q + .22, b), B(b, q) - .03, .13 if b < 13 else .18, -.15, room=.7)
    # the light: a switch thrown, and the whole chord opens
    M.add(knock(), LIT - .03, .34, .45, room=.6); M.add(clink(3, 900), LIT - .10, .10, .45, room=.6)
    for j, n in enumerate('D5 F#5 A5 D6 F#6 A6'.split()): M.add(bell(hz(n), 4.), LIT + .05 + j * .085, .085 - .007 * j, .5 - .15 * j, room=1.)
    os.makedirs('out', exist_ok=True); return M.write(OUT, -16.)
if __name__ == '__main__': l, p = track(); print(f'{D:.2f} s, bar {BAR:.2f} s, he knows her at {KNOWS:.2f}, lit at {LIT:.2f}; {l:.1f} LUFS, peak {p:.1f} dB')
