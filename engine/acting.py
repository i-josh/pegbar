"""Expressions as muscles, so one face flows into the next instead of switching.

A face key names a mood and may change any muscle: {"f": 40, "mood": "strain", "gx": .5}. Every value holds until the next key that names it.
  anger 0..1  brows press down on the eyes        worry 0..1  inner brows lift            up -1..1   both brows
  open 0..1.3 upper lids      wink -1..1  shuts one eye (+ their left)     squint 0..1  lower lids push up     tight 0..1  creases of an eye forced shut
  iris .5..1.1 size: small reads as shock          gx gy  where they look                 mouth  a name from MOUTHS
  knit, snarl, sweat, scuff 0..1  lines between the brows, nose and cheek creases, sweat, scratches
"""
import numpy as np
# mouths: five points along the upper edge (their right to their left), five along the lower; then how much upper teeth, lower teeth, clench, tongue, and jaw drop
MOUTHS = {
    'flat':  ([(-.17, -.012), (-.09, .004), (-.02, .012), (.08, -.002), (.17, -.020)], None, 0, 0, 0, 0, 0),
    'press': ([(-.19, -.050), (-.10, -.008), (0, .010), (.10, -.008), (.19, -.050)], None, 0, 0, 0, 0, 0),
    'smirk': ([(-.17, -.020), (-.08, -.026), (.02, -.018), (.12, .015), (.20, .060)], None, 0, 0, 0, 0, 0),
    'grit':  ([(-.27, .070), (-.13, .048), (0, .040), (.13, .048), (.27, .070)], [(-.245, -.075), (-.12, -.118), (0, -.126), (.12, -.118), (.245, -.075)], 0, 0, 1, 0, .02),
    'strain': ([(-.30, .090), (-.16, .078), (0, .058), (.16, .078), (.30, .090)], [(-.285, -.105), (-.15, -.165), (0, -.160), (.15, -.165), (.285, -.105)], 0, 0, 1, 0, .06),
    'snarl': ([(-.20, .010), (-.10, .030), (.03, .056), (.16, .110), (.28, .125)], [(-.185, -.030), (-.09, -.085), (.03, -.110), (.16, -.085), (.265, .000)], 0, 0, 1, 0, .02),
    'yell':  ([(-.23, .100), (-.11, .112), (0, .108), (.11, .112), (.23, .100)], [(-.215, -.080), (-.13, -.215), (0, -.245), (.13, -.215), (.215, -.080)], .075, 0, 0, 1, .13),
    'roar':  ([(-.29, .115), (-.15, .150), (0, .135), (.15, .150), (.29, .115)], [(-.270, -.130), (-.17, -.300), (0, -.345), (.17, -.300), (.270, -.130)], .085, .070, 0, 1, .23),
    'gasp':  ([(-.10, .050), (-.05, .080), (0, .086), (.05, .080), (.10, .050)], [(-.095, -.075), (-.05, -.118), (0, -.128), (.05, -.118), (.095, -.075)], .030, 0, 0, 0, .07),
    'struck': ([(-.10, .085), (.00, .105), (.10, .085), (.20, .045), (.30, .000)], [(-.120, -.090), (-.01, -.205), (.12, -.220), (.22, -.160), (.305, -.050)], .060, 0, 0, .8, .13),
    'pain':  ([(-.25, .000), (-.12, .055), (0, .068), (.12, .060), (.23, .020)], [(-.270, -.105), (-.14, -.140), (0, -.128), (.14, -.140), (.250, -.090)], .055, .050, .75, 0, .05),
    'pant':  ([(-.13, .025), (-.06, .044), (0, .046), (.06, .044), (.13, .025)], [(-.120, -.030), (-.06, -.085), (0, -.098), (.06, -.085), (.120, -.030)], .028, 0, 0, .5, .05)}
REST = dict(anger=.4, worry=0, up=0, open=1, wink=0, squint=0, tight=0, iris=1, gx=0, gy=0, knit=0, snarl=0, sweat=0, scuff=0, mouth='flat')
MOODS = {
    'calm': {}, 'cold': dict(anger=.45, open=.78, mouth='flat'), 'focus': dict(anger=.85, squint=.15, knit=.4, mouth='press'), 'glare': dict(anger=1, open=.86, squint=.30, knit=.8, mouth='press'),
    'smirk': dict(anger=.8, open=.86, squint=.25, mouth='smirk'), 'grit': dict(anger=1, squint=.25, knit=.7, snarl=.4, mouth='grit'), 'snarl': dict(anger=1, squint=.40, iris=.88, knit=1, snarl=1, mouth='snarl'),
    'strain': dict(anger=1, open=.80, squint=.55, iris=.86, knit=1, snarl=1, sweat=1, mouth='strain'), 'yell': dict(anger=1, open=1.04, iris=.90, knit=.8, snarl=.6, mouth='yell'), 'roar': dict(anger=1, open=1.12, squint=.12, iris=.74, knit=1, snarl=1, mouth='roar'),
    'shock': dict(anger=0, worry=.35, up=1, open=1.26, iris=.60, mouth='gasp'), 'struck': dict(anger=.2, worry=1, open=.55, wink=.9, squint=.45, tight=1, iris=.66, knit=.8, snarl=.5, mouth='struck'),
    'pain': dict(anger=.5, worry=1, open=.40, wink=-.75, squint=.6, tight=1, iris=.85, knit=1, snarl=.7, sweat=1, mouth='pain'), 'brace': dict(anger=1, open=.62, squint=.6, knit=1, snarl=.7, iris=.9, mouth='strain'),
    'spent': dict(anger=.1, worry=.7, open=.62, sweat=1, mouth='pant'), 'dazed': dict(anger=0, worry=.9, up=.3, open=.45, gy=-.2, mouth='pant'), 'respect': dict(anger=.25, open=.86, squint=.2, mouth='smirk')}
MUSCLES = [k for k in REST if k != 'mouth']
def mouth(n):
    t, b, *r = MOUTHS[n]; return np.concatenate([np.ravel(t), np.ravel(b if b else t), r])
def vector(look):
    """A look (mood and changes) as numbers."""
    q = {**REST, **MOODS[look.get('mood', 'calm')], **{k: v for k, v in look.items() if k in REST}}; return np.concatenate([[float(q[k]) for k in MUSCLES], mouth(q['mouth'])])
def face(v):
    """Numbers back to a face that figure.Face can draw."""
    n = len(MUSCLES); E = {k: round(float(x), 2) for k, x in zip(MUSCLES, v)}; m = np.round(v[n:], 3); E.update(top=m[:10].reshape(5, 2).tolist(), bot=m[10:20].reshape(5, 2).tolist(), teeth=float(m[20]), lower=float(m[21]), clench=float(round(m[22], 1)), tongue=float(round(m[23], 1)), jaw=float(round(m[24], 2))); return E
def looks(keys, tau, cuts=(), blows=()):
    """The face on every frame. blows: (story frame, 'struck' | 'brace' | 'give'): reactions nobody has to write. A written key within 3 frames of a blow wins."""
    ks = [dict(k) for k in sorted(keys, key=lambda k: k['f'])]; own = [k['f'] for k in ks]; A = []
    for f, w in blows:
        if any(abs(f - o) <= 3 for o in own): continue
        a, b = (f - 3, f + 4) if w == 'give' else (f, f + (9 if w == 'struck' else 6)); A.append((a, min([b] + [o for o in own if o > a]), w))
    out = []; v = None; blink = 40
    for i, t in enumerate(tau):
        L = {}
        for k in ks:
            if k['f'] > t + 1e-6: break
            if 'mood' in k: L = {q: x for q, x in L.items() if q in ('scuff', 'sweat')}                      # a new mood clears the old one, but not the marks of the fight
            L.update({q: x for q, x in k.items() if q != 'f'})
        r = next((w for a, b, w in A if a <= t < b), None); L = dict({q: x for q, x in L.items() if q == 'scuff'}, mood={'give': 'grit'}.get(r, r)) if r else L; g = vector(L); held = i and tau[i] == tau[i - 1]
        fast = L.get('mood') in ('struck', 'shock') or i in cuts or v is None; v = g if fast else v if held else v + (g - v) * .5; w = v.copy(); blink -= 0 if held else 1; j = MUSCLES.index('open')
        if L.get('mood', 'calm') in ('calm', 'cold', 'focus', 'glare', 'smirk', 'respect', 'spent', 'dazed') and -3 < blink <= 0: w[j] *= {0: .45, -1: .05, -2: .55}[blink]
        if blink <= -3: blink = 62 + (i * 37) % 41
        out.append(face(w))
    return out
