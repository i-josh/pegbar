# Pegbar

A 2D animation engine built to be directed by AI agents. A shot script goes in ("walk here",
"look at that", "giggle"); a finished, rendered cartoon shot comes out.

## Setup

Needs Python 3.12 and FFmpeg.

    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt

## Use

    .venv/bin/python render.py shots/firefly.json out/shot.mp4              # full shot
    .venv/bin/python render.py shots/firefly.json out/sheet.png 24,100,206  # chosen frames
    .venv/bin/python critic.py shots/firefly.json                           # motion checks
    .venv/bin/python sheet.py turn out/turn.png                             # character from twelve angles
    .venv/bin/python sheet.py hands out/hands.png                           # every hand pose
    .venv/bin/python sheet.py shot out/poses.png shots/goodbye.json 30,60   # poses from a shot

## Layout

| File | Role |
|---|---|
| `shots/*.json` | Shot scripts: beats, prop path, camera, exposure (ones / twos) |
| `engine/performance.py` | Directions to a solved pose per frame: feet, weight, gaze, overlap |
| `engine/rig_kid.py` | Pip, the first character rig: turns through 360 degrees |
| `engine/hand.py` | Jointed hand and the pose library (point, wave, cup, clasp, fists...) |
| `engine/space.py` | Shallow 3D joints and limb IK behind the 2D drawing |
| `engine/forest.py` | The forest set, painted leaf by leaf and cached |
| `engine/stage.py` | Lighting, multiplane camera, character depth, grade |
| `engine/draw.py`, `geom.py`, `timeline.py` | Ink and paint; curves, IK and physics; keyframes |
| `render.py`, `critic.py`, `sheet.py` | Renderer, motion checks, pose sheets |

## Directions

`walk` (`to` an x position, or `[x, depth]` to walk toward or away from the camera), `turn` (degrees: 0 faces the viewer, 90 right, 180 away), `look`, `emote`, `hands` (`pose`, optional `side`),
`take`, `giggle`, `blink`, or any channel by name (`lean`, `roll`, `crouch`, ...).

## Two-person scenes

Shots with `"kind": "talk"` are acted by two seated adults in a lounge, in a bold-ink cel style.
`him` and `her` each take a list of beats (`emote`, `look`, `blink`, `gulp`, or any pose channel such as
`lean`, `roll`, `reach`), and `cuts` lists the camera set-ups. Example: `shots/across_the_table.json`.

| File | Job |
|---|---|
| `engine/cel.py` | Cornered contours, thick-thin ink, clipped cel shading |
| `engine/duo.py` | Both character rigs |
| `engine/talk.py` | Acting, secondary motion, cuts; `python -m engine.talk shot.json` checks motion |
| `engine/lounge.py`, `engine/stage_lounge.py` | The set; camera, focus, light and grade |

These rigs turn only a little from their drawn angle; they cannot yet stand, walk or face away.

## Status

Four shots, two art styles. Current focus is picture quality; voice and sound come later.

## Building characters

A character is one file in `cast/`: head shape, hair, eyes, nose, body proportions, clothes and colours. The engine turns it into a figure that can be drawn from any angle and can walk, turn, look, gesture and react.

    .venv/bin/python model_sheet.py dele sheet.png      # turnaround, expressions, poses
    .venv/bin/python model_sheet.py dele --check        # turns it in 3 degree steps and reports any jump in the drawing

To add someone, copy a file in `cast/`, change it, and run both commands.

A scene for these characters uses `"kind": "cast"`. Each actor has a character file, a starting place and a list of beats: `walk`, `turn`, `look`, `emote`, `arms`, `hop`, `blink`. See `shots/meet_the_cast.json`.

    .venv/bin/python render.py shots/meet_the_cast.json out/meet_the_cast.mp4
    .venv/bin/python -m engine.play shots/meet_the_cast.json     # pops, sliding feet, and one-frame drawing faults

| File | Job |
|---|---|
| `engine/solid.py` | Forms built from rings, seen from any angle; shape merging |
| `engine/cast_head.py` | Head, face, hair |
| `engine/cast.py` | Body, clothes, limbs, arm poses |
| `engine/play.py` | Footsteps, turns, gaze, gestures, and the checks |
| `engine/stage_open.py` | The rehearsal stage |

### Drawn characters: following a reference

This is the way to make finished characters. The turnaround builder in `engine/cast.py` is for blocking and height charts, not final art.

1. **Trace** the reference into `art/NAME.draw`, curve by curve in the picture's own pixels. The format is at the top of `engine/drawn.py`: colours, bones, welded shapes, hard shadows, rim light, pattern lines, ink, eyes, alternate hands and mouths, named poses.
2. **Match**: `python -m engine.match art/NAME.draw out.png REF.png@x,y,span` puts reference, drawing and difference side by side and scores line, stray ink and tone. Add `--scene` if the reference has a background. Correct the drawing until it holds.
3. **Act**: write a scene with `"kind": "drawn"` and beats (`pose`, `to`, `swap`, `blink`, `walk`, `pin`), listed at the top of `engine/act.py`. Example: `shots/finger_guns.json`.
4. **Check**: `python -m engine.act shots/NAME.json` finds jumps, sliding feet and overstretched legs.

The Fly's art and scene are generated. Edit the files in `tools/`, not the results:

    .venv/bin/python tools/slacker.py tools/slacker.src art/slacker.draw
    .venv/bin/python tools/the_fly.py

#### Timing (measured from broadcast television)

- Acting is drawn **on twos** (one drawing for two frames). Walks, props in motion and `"ones": N` get a new drawing every frame. A shot that lists its own `twos` ranges keeps them.
- A pose change is 3 to 5 drawings: it leaves at once, overshoots slightly and settles. Then the figure is **completely still**. Nothing breathes unless the actor sets `"breath": 1`.
- Keep a long hold alive with a slow camera push, a blink or the eyes, not by drifting the body.
- `{"turn": "left"}` turns a character: eyes and head lead, the lids shut, every drawn view on the way gets one drawing, the weight lands. See Views below.
- **Pen and wash look**: in the art file `nib` gives uneven dip-pen lines that shiver between drawings, `wash` puts pigment and brush streaks inside the shapes, and `"set": "paper"` draws the scene on textured paper. Example: `shots/the_fly.json`, `art/slacker.draw`.
- **Rubber tubes**: `noodle` joins two bones with a neck or hose that arcs, stretches and carries a travelling lump (`neck.lump`, `neck.swell`).
- On paper, `look` makes each pupil follow a prop separately, and a prop can fly a path, sit on a character and hide (`engine/stage_paper.py`).
- `{"face": "left"}` turns only the head, through a front drawing of it when the art has one (`if=look:front`).
- `{"put": "armN", "elbow": [x, y], "at": [x, y], "hand": degrees}` sends an arm to a place. Bones listed as `rubber` stretch to reach it. Swap slots such as `arms:cross|free|up` change which drawing of the arm is used.
  Add `"firm": 1` for anything that touches or strikes, so the wrist does not trail.
- **Shoulders** (`girdle`): the shoulder rises and swings in as the arm lifts, two frames ahead of it, and pulls the cloth along. `armN.lift` shrugs.
- **Drawings by angle** (`key=armN at=7;30;55 : d | d | d`): a sleeve is drawn at several angles of the arm and the engine draws the rest between them.
- **Arms**: draw arm and hand as one outline on `armN+foreN+handN+fingN`. `elbow` sets how much bone shows, `foreN.roll` twists the forearm and picks the hand
  (`roll`, slot set to `auto`), `follow` makes wrist and fingers trail the swing and carry past it.
- **Heads**: parts on a `ball` slide round the skull with `turn` and `pitch`. With a ball and a front drawing, `{"face": "left"}` makes every frame of the turn its own drawing.
  `fillet=R` on the face rounds the join of neck and jaw; `show=head:14,45` brings a tendon line in as the head tilts.
- `rise` makes the chest lift with the breath. `core` on a tube shows what is travelling inside it.
- `walk` sets hip height from the planted leg. A slow-motion walk is `"step": 30` or more; `swing`, `lean`, `heel` and `lift` give it character.
- A cut can have `"follow": "ACTOR"` (camera locked to a walker) and `"lens": "glow"` (white dream vignette).
- `python -m engine.act` also reports the share of new drawings and the typical hold. Example: `shots/the_walk.json`.

#### Views

One file per side: `NAME.draw` (three-quarter), `NAME.front.draw`, `NAME.side.draw`, `NAME.back.draw`. Start each with `like NAME.draw` to share colours and line; `take PART dx,dy flip=X swap=1` reuses a part that looks the same from there. Every view uses the same bone and pose names, and says what each pose looks like from its side.

- `{"turn": "front"}`, `"back"`, `"left"`, `"right"`; add `"view": "side"` for a profile or `"via": "back"` to go round the far side.
- An actor can start with `"facing": "side left"`.
- Front and back views set `knees toward`, so a bent leg gets shorter instead of folding sideways.
- With no extra views drawn, a turn still works by mirroring the three-quarter drawing.
- Example: `shots/about_face.json`.

`art/roadie.draw` (thin even line, flat tones) and `art/diner_man.draw` (thick tapered ink, rim light, blush) are two different styles through the same engine.

## Fights

`"kind": "fight"` scenes use a different body from the drawn characters: a 3D skeleton inked again for every frame, so a fist can come at the lens and the camera can circle a clash.

- `engine/body.py`: skeleton, poses, timing (`hit`, `out`, `glide`), inverse kinematics, camera
- `engine/sculpt.py`: the GPU cel renderer. Muscles, cloth and hair are smooth-blended into one body, then shaded in two flat tones and inked from the form, so parts stay joined at every angle
- `engine/figure.py`: a fighter's anatomy, face, hair, hands and costume. Faces, folds and seams are flat drawings wrapped on the body
- `engine/cloth.py`: scarves, coats and long hair. Coats are draped as one surface after the simulation, so they cannot fold through themselves
- `engine/acting.py`: expressions as muscles that blend, and named moods (`focus`, `snarl`, `roar`, `struck`, `pain`, `spent`, ...)
- `engine/fx.py`: smears, impact stars, dust, debris, shock rings, cracks, auras, speed lines, impact drawings
- `engine/fight.py`: the director: hit-stop, slow motion, contacts, camera, checks. The scene format is in its docstring
- `engine/stage_temple.py`: the arena, painted all the way round
- `art/fight.poses`: poses shared by every fighter. `art/NAME.fighter.json`: a fighter's design

A blow is written as `"hit": {"by": "RH", "on": "kai", "part": "head"}`; the engine bends the pose until the fist lands, and the check reports any that miss.
Hands are posed with `GR=` and `GL=` (right, left) as `grip,spread,point,bend`: `1` is a fist, `.1,.2,0,34` an open guard, `.35,.9` a claw, `.1,1` splayed, `1,0,1` pointing. Cloth takes `creases` (drawn fold lines with their shadow) and `band` (a sewn edge). Hair locks are parted by a pen line that swells toward the split; `sweep` draws hair pulled back into a tie. Lines are thin on the lit side and heavy in shadow and in hollows.

Faces are directed with `"face": [{"f": 40, "mood": "strain"}]`; a fighter who strikes, blocks or is hit reacts even with no key. The check reports `CLOTH` that folds through itself, cuts into the body, stretches or hangs upward.
The check also reports `OFF MODEL` when a limb changes length. Follow-through, overshoot and breathing are added between written poses and fade out around each blow, so hits still land exactly.
Impact drawings invert once and never alternate, because strobing can trigger photosensitive seizures.

    python -m engine.fight shots/last_light.json      # misses, jumps, bodies overlapping
    python render.py shots/last_light.json out/last_light.mp4
