# Pegbar

A 2D animation engine built to be directed by AI agents. A shot script goes in ("walk here",
"look at that", "giggle"); a finished, rendered cartoon shot comes out.

## Version 1

Pegbar 1.0 makes short cartoons from one written page: `direct.py`. Tested from a clean copy, and by an AI agent that had never seen it.

**It does:** films of any length, shot by shot, 1080p at 24 frames; two people at a time who walk, stand, look, feel and gesture; continuity, pacing, light, weather, music and sound; and it refuses what it cannot draw, with the line and what to write instead.

**New:** spoken lines, for Bo and Miso. Tried on one close-up (`scenes/for_me.scene`) and one half-minute conversation (`scenes/your_name.scene`). See *Spoken lines* below.

**It does not, yet:** voices for the others; two people talking at once; more than two people in a shot with confidence; a body that turns round within a shot (cut instead); people who sit, run or touch; a thing handed over while they face us (from the side it works: `2 miso gives parcel to bo`).

**In its library:** Miso (a red panda courier), Bo (a bear who runs a station), Oriel (a storm courier), Harl (a lighthouse keeper); a snow station with a train and northern lights, and a sea road with a lighthouse; a lantern and a parcel. People and places mix freely.

Everything else here, the scripts in `shots/`, `render.py`, the fights, the talk scenes and the forest, are **experiments** the engine grew from. They run, but are not part of version 1. Known faults, found by `critic.py`: The Ring (28), Last Light (2), The Storm (1).

## Setup

Needs Python 3.12 and FFmpeg.

    python3.12 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python direct.py

## A film from one page

Whoever directs, a person or an AI, writes one page of plain lines, of any length; the engine works out everything else.

```
python direct.py                                    # what to do, step by step
python direct.py words                              # everything a page can say
python direct.py scenes/last_parcel.scene --look         # check it and see three frames of every shot
python direct.py scenes/last_parcel.scene --render       # the film
```

```
shot finds: 5.4s, wide, evening, push
  harl stands at 68 facing us, holding lantern low, feeling asleep
  oriel walks right from -8 to 38
  3.6 oriel feels suspicious
  4.2 oriel does hip
```

Places across the picture run from 0 to 100; a number in front is a second within the shot. What a page asks for and the engine cannot do is said with its line and what there is instead, and nothing is drawn.

What a long film needs is the engine's business, not the writer's:

- **Parts.** Every shot is drawn, checked, rendered and kept on its own by what it contains (`engine/reel.py`, `.cache/reel`). A changed line renders one shot again, an interrupted render goes on, and the shots are joined at their cuts without being compressed again.
- **Continuity** (`story` in `engine/scene.py`). Refused: a lit lighthouse that is dark again, a thing in somebody's hand that vanishes (unless somebody else holds it now), two people who change sides, time that runs back. A line `scene NAME` says time has passed; then all of it may change, and the picture fades.
- **Pacing.** Pointed out, not refused: a film longer or shorter than its `length`, a picture with nobody in it, no face near the camera for long, the same size again and again, shots staged alike, nothing happening.
- **Music** (`sections` there, `engine/score.py`). A piece for each scene and for about every minute of a long one, each in its own key and led by its own instrument, chosen by what people feel, laid on the marks `tune` and `swell` and on what happens in the place.

`tools/book.py` is the library. A figure seen from the side can set off, walk and stop (`Gait` in `engine/stride.py`); it cannot turn its body round within a shot: cut instead.

**Spoken lines.** `1.5 bo says "For... me? [sighs] Nobody... ever sends me anything."` What stands in brackets is acted, not read out; what the character feels at that moment goes along as a direction.

```
python direct.py scenes/for_me.scene --voices        # makes three takes of every line that has none; needs AI33_API_KEY, or PEGBAR_KEYS=the file it is in
```

Takes are kept in `voices/` (not in git: whose they are depends on the service), so a line is paid for once; the first good one is used, and `take 2` after the quotes picks another. A take that says other words than the page is thrown away. Any other recording works in its place, an actor's too, with a `.json` of its words and their times. `engine/voice.py` is the only file that knows the service. `engine/speech.py` reads the recording: letters give the shape of the mouth, loudness how far it opens, weight and pauses the nods, brows, breath and sighs; `engine/mouth.py` draws it onto any drawn head. Music and place step back so that the voice stands clear. Refused: a line longer than its shot, two people speaking at once, somebody who has no voice (`voice=` in `tools/book.py`), a mouth that folds or leaves the face, a hand or a parcel in front of the mouth of whoever speaks.

**Adding somebody.** Draw a head from the front, at 40 degrees and from the side, a body from the front and the side, one leg from the front, and give the measures of the walk: `tools/miso.py` is the model, `tools/figure.py` does the rest. `python tools/miso.py out/miso` draws every angle and a walk on two pages and says what is out of proportion. Then one line in `tools/book.py`.

**Adding a place.** A subclass of `Place` (`engine/scene.py` lists what it can answer); `tools/station.py` is the model. What the place remembers from shot to shot (a train that stands there, lamps that are lit) it keeps in `held`, so that no writer has to repeat it. `tint` and `rim` say what light people stand in; lit windows are drawn without a tint and so stay bright behind them.

**Adding a thing to hold.** A drawing hanging from 0,0 (`PARCEL` in `tools/station.py`) and one line in `items`.

The first Keeper was made by hand: `python tools/keeper.py` writes its drawing, `python tools/keeper_sound.py` its sound.

## Experiments: shot scripts

    .venv/bin/python render.py shots/firefly.json out/shot.mp4              # full shot
    .venv/bin/python render.py shots/firefly.json out/sheet.png 24,100,206  # chosen frames
    .venv/bin/python critic.py shots/firefly.json                           # motion checks
    .venv/bin/python sheet.py turn out/turn.png                             # character from twelve angles
    .venv/bin/python sheet.py hands out/hands.png                           # every hand pose
    .venv/bin/python sheet.py shot out/poses.png shots/goodbye.json 30,60   # poses from a shot

## Layout

| File | Role |
|---|---|
| `direct.py`, `scenes/*.scene` | Version 1: a page in, a film out |
| `engine/scene.py`, `reel.py`, `score.py`, `sound.py` | The page, its rules and continuity; shots kept, rendered and joined; music; sounds |
| `engine/keys.py`, `turn.py`, `face.py`, `arms.py`, `stride.py` | Drawings; turning heads; feelings; arms and hands; walks |
| `tools/book.py`, `figure.py`, `miso.py`, `bo.py`, `station.py` | The library: who, where and what there is |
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

### Places: one drawing, any camera, any light

A set is a text file, like a character. `art/garage.set` is a garage, its street and its weather. It has real size, so it can be filmed from
any side, and one light falls on the walls, the objects and the cast. The format is at the top of `engine/place.py`.

    .venv/bin/python -m engine.place art/garage.set dusk out.png -6,1.5,15,1,5,-1,17     # one still: camera x,y,z, looking at x,y,z, width of the picture there

- **Build** with `box`, `can` (round things), `card` (a drawing on a flat cel), `wire`, `tufts` and `beam`. `def` makes an object once; `put` places it, turned, tilted, mirrored or recoloured.
- **Draw** on every side of them: shapes and lines as in a character file, plus boards, siding, bricks, stains, cracks, drips, scuffs and leaves.
- **Light** has moods (`day`, `dusk`, `night`, `rain`). The key light throws hard shadows; sky, bounce and lamps are soft. It is solved once and kept until something moves.
- **In a scene**: `"set": "art/garage.set", "mood": "day"`. A cut can have its own `mood`. Old `cam` cuts still work; `"near"` is how far back the camera stands (46 is a long lens, 30 shows more depth).
- **Free camera** on a cut: `"view": [[frame, x,y,z, x,y,z, width], ...]`, with `"tilt": 1` for a camera that leans. Actors show the side of themselves that camera would see.
- **Cast in the light**: a wall's shadow falls across an actor, and an actor's shadow, in the shape of the drawing, falls on floors and walls.
- **Knocks and sways**: objects placed with `as=` and `swing=` answer to `"moves": {"shop": [{"f": 270, "amp": 8, "speed": 0.28, "damp": 0.03}]}`.

`shots/all_day.json` uses all of it (`tools/all_day.py` writes it). Walks work from any camera, from behind included.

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
- **Getting about** is `engine/gait.py`. `{"walk": {"to": 3, "steps": 6, "style": "strut"}}`: styles are `walk`, `stroll`, `strut`, `trudge`, `march`, `sneak`, `jog`, `run`, `sprint`. `"legs": [["walk", 4], ["run", 9]]` changes gait on the way. Any style number can be set in the beat (`lean`, `swing`, `bounce`, `heel`, `lift`, `crouch`...); `"swing": 0` leaves the arms in their pose; `"step": 45` is slow motion.
- `"to": [2, 8]` walks to x 2 and 8 toward the camera (z). They turn to face where they go, the engine picks the drawing that fits the camera, legs and arms are foreshortened, and the leg nearer to us is drawn in front. Planted feet are checked in depth too (`SLIDE ... in depth`). Example: `shots/out_front.json`.
- Free arms for running from the front or back are parts marked `if=armF:swing`, on a limb whose bones start with `sw` (see `art/daughter.front.draw`).
- `{"jump": {"to": 6, "high": 1.6}}` crouches, springs, hangs, lands and recovers.
- A shoe with a `toe` bone (`bone toeN footN ball tip`, drawn on `footN+toeN`) peels off the ground. Keep steps near `stride` leg lengths: too many small steps look like shuffling.
- Motion sheet, twelve drawings of one cycle: `.venv/bin/python -m engine.gait art/roadie.draw run out.png` (add `""` for the three-quarter view).
- All of them in one film: `shots/on_the_move.json`, written by `tools/on_the_move.py`.
- A cut can have `"follow": "ACTOR"` (camera locked to a walker) and `"lens": "glow"` (white dream vignette).
- `python -m engine.act` also reports the share of new drawings and the typical hold. Example: `shots/the_walk.json`.

#### Loose things

`sway BONE STIFF DAMP MAX STRETCH [AIR]` puts a weight on the end of a bone: hair, a shirt tail, hood strings. It is left behind when the body moves, bounces with the steps and swings on after a stop. Draw the hanging shape on a chain (`spine+hem`, `head+locks`) so only its loose end moves.

#### Views

One file per side: `NAME.draw` (three-quarter), `NAME.front.draw`, `NAME.side.draw`, `NAME.back.draw`. Start each with `like NAME.draw` to share colours and line; `take PART dx,dy flip=X swap=1` reuses a part that looks the same from there. Every view uses the same bone and pose names, and says what each pose looks like from its side.

- `{"turn": "front"}`, `"back"`, `"left"`, `"right"`; add `"view": "side"` for a profile or `"via": "back"` to go round the far side.
- An actor can start with `"facing": "side left"`.
- Front and back views set `knees toward`, so a bent leg gets shorter instead of folding sideways.
- With no extra views drawn, a turn still works by mirroring the three-quarter drawing.
- Example: `shots/about_face.json`.

`art/roadie.draw` (thin even line, flat tones) and `art/diner_man.draw` (thick tapered ink, rim light, blush) are two different styles through the same engine.

## Full animation: every pose a drawing

`engine/keys.py` has no joints at all. Each pose is a whole drawing in a `.keys` text file, and the engine is the
inbetweener, the cameraman and the light. Use it when a shot has to look like a particular film, or when a body does
something no puppet can. Start from [art/storm.keys](art/storm.keys); the format is at the top of `engine/keys.py`.

- **Keys**: `key B like A` copies a drawing; redraw what changes, `drop`, `move`, or slip a new piece in with `under=`.
- **Inbetweens**: items with the same `g=` turn as one solid thing first, then change shape, so nothing shrinks on the way.
- **Exposure sheet**: `sheet 0 A 14 B/3out 20 C` reaches B on frame 14 through three frames; C pops. Hits should pop.
- **Light**: `rim` strokes glow, `air` hangs haze over paint and ink, `dusk` darkens, `bolt` and `negative` are lightning.
- **Check**: `.venv/bin/python -m engine.keys shots/the_storm.json` finds strokes that turn inside out and parts that come
  apart between two keys.

**The television look.** `look clean 1.9` at the top of a `.keys` file swaps brush ink and film grain for one even outline,
flat paint and holds that really hold. Characters are drawn once as `prop` blocks (heads per expression, bodies per pose)
and placed with `stamp head 640,300 0 .8 flip`; `layer room of wide` reuses a set, and `0-24 A,B:2` cycles two drawings.
[art/thermostat.keys](art/thermostat.keys) is an original gag made this way: six shots, two characters, no dialogue. The cast is in
`art/thermostat.cast`; `python tools/thermostat.py` poses it and writes the `.keys` file.

**Arms and legs.** `limb arm coat 300,200 330,270 290,330 40,34,26 on=torso` is a shoulder, an elbow, a wrist and the widths there. The arm
grows out of the body like cloth: no line across the shoulder, the armpit filled to a curve, a round elbow. Between keys it swings in arcs and
keeps its length. Hands, cuffs and shoes are drawn once lying flat (`fill hand skin at=arm : ...`) and follow the wrist.

`shots/the_storm.json` is a study: five shots redrawn from *HERO* (Blender Studio, directed by Daniel M. Lara,
https://studio.blender.org/projects/hero/). The designs, staging and timing are theirs; it is here to test the engine.

**The anime look.** `look anime` gives crisp tapered ink over painted colour, with no grain, and holds that really hold. Fills can run from one colour
into another (`to=`) with dry-brush grain (`tex=`). `shade=` cuts a hard shadow along the side away from the light, `folds=` gathers the cloth of a
limb at its bend and cuff, and `edge` on a layer lights its whole outline. [art/morning.keys](art/morning.keys) is drawn this way.

**Moving light.** `fx beam`, `fx splash` and `fx nerve` (`engine/energy.py`) are redrawn frame by frame and sit between layers like any drawing.
`path` carries a layer's drawings along a measured line, so a run cycle can cross the screen. `python tools/run.py` writes
[art/run.keys](art/run.keys), which uses all of it: a man running and leaping ahead of a beam.

**Heads that turn.** Draw a head from the front and from the side, better also from three-quarters; `solid` in a `.keys` file makes one solid of them and
`stamp head@22` draws it at any angle between (`engine/turn.py`). The drawings on either side of an angle are both carried round to it and blended stroke by
stroke, so a turn never cuts from one picture to another. A stroke needs the same name in every view (`same90=wr:wl` and `join0=jr:jl+jr` map names that
differ). It turns to the side that is drawn; the other side needs views of its own. The check walks the whole turn and names any stroke that jumps or vanishes.

    .venv/bin/python -m engine.turn art/oriel_head.keys                     # do the views agree? skull depth, eye line, far eye, heads to the body
    .venv/bin/python -m engine.turn art/oriel_head.keys head art/strip.keys  # the head at seven angles

**A turn in one line.** In a shot, `turn man 0:harl@90 20:harl@28 72:harl@90` says where the head looks and from which frame. The wind-up, the ease, the dip,
the blink and the late hair are the engine's; a character without a drawing of closed eyes gets its lids closed. `shoot` draws it as a layer, `stamp man@f12` puts it
into a figure drawn anew on every frame. See the top of `engine/turn.py`, and `tools/turning.py` for both.

**Every render is checked first.** `render.py` runs the checks for that kind of shot and does not render a full film with faults in it; it says what is wrong.
`--anyway` renders all the same. Contact sheets are drawn regardless.

**Walking and cloth for drawn parts.** `engine/stride.py`: a `Stride` takes a character's own leg, hip and stride and gives planted feet, knees, boots and the
warps that carry coat, cape and head; `Stride.sleeve()` grows a whole arm out of the body, with a cuff and a hand (`HANDS`: relaxed, mitten) that comes out of it; `wind()` and `sway()` move hair and cloth. `Stride.check()` reports sliding feet and legs that do not reach.

**Arms and hands from any side.** `engine/arms.py`: a pose says where the hand is, and the engine draws the sleeve, cuff and hand for the angle the body is turned to: front,
three-quarters, side or back. Sixteen poses (`rest`, `hip`, `wave`, `point`, `aside`, `present`, `chin`, `chest`, `fist`, `thumb`, `hold`, `stop`, `shrug`, `up`, `cheer`, `back`) and twelve hand shapes,
or a `mitten`; `pose()` makes more. `Act([(0, 'rest'), (20, 'wave', 12)], arms).at(f)` moves between them in arcs, the wrist late. `marks=dict(chin=...)` puts the fingertips on a character's own chin.
`drape=` makes a cape ride on the upper arm and lift with it. `stroll(S, p)` is the arm of a walk as a pose, so an arm can leave the swing, wave, and fall back into it.
`draw(..., hold=Prop(drawing, hang=True), swing=8)` puts a thing in the hand; `arms.pendulum(act, frames, side)` works out how far a hanging one swings. `Arms.check()` also reports a broken wrist.

    .venv/bin/python -m engine.arms out/hands_any_view.png      # every hand from five sides
    .venv/bin/python tools/gestures.py                          # Oriel and Harl on the same poses: writes shots/gestures.json
    .venv/bin/python tools/lantern.py                           # a wave in mid-walk, a lantern lifted and carried: writes shots/lantern.json

`python -m engine.keys shots/NAME.json` reports an arm that is pasted onto a body instead of growing out of it, a hand that has left its sleeve or leaps, and an arm that jumps from under a cape to over it.

**Expressions.** `stamp harl@20 640,300 0 .3 mood=smile:.8,wide:.2,gaze:.4/0` puts a mood on any turned head, mixed from weights: `smile`, `squint`, `wide`, `brow`, `worry`, `frown`, `shut`, `drop`, `gaze`.
`engine/face.py` moves the drawn eyes, brows, moustache or mouth, cheeks and wrinkles, so one set of drawings gives every face; `mix(marks)(f)` acts them over a shot. The check tries every mood on every view
for crossed lids, a lost pupil or a brow over an eye.

**Evening light.** `fx dusk` darkens what lies below it, `fx lamp` is a flame and the warm light it throws, `fx sweep` a lighthouse beam (`engine/energy.py`). `mirror 640` in a layer turns its drawings round.

**Sound.** `engine/sound.py` makes instruments, sea, wind and steps from numbers, without samples. A shot with `"sound": "out/NAME.wav"` gets that track when `render.py` renders it.

    .venv/bin/python tools/keeper.py            # The Keeper, 38 s with both characters: writes art/keeper.keys and shots/keeper.json
    .venv/bin/python tools/keeper_sound.py      # its music and sound: writes out/keeper.wav; run it before rendering

**Two characters on it.** [tools/oriel.py](tools/oriel.py): Oriel Vane, a storm courier (four views, six moods, a walk). [tools/harl.py](tools/harl.py): Harl, who keeps
the light, with three drawings of his head. `python tools/oriel.py`, then `tools/harl.py`, then `tools/turning.py` write `art/` and `shots/`.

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

Fighters travel on the same strides as the drawn characters: `{"f": 157, "x": -1.2, "run": {"style": "sprint", "steps": 7, "lean": 50, "hands": "dashA"}}` is a key that runs from the key before it to x, and the next key can strike straight off the last step. Between standing poses feet stay planted and then step; `"slide": 1` or `"ease": "out"` lets them skid. The check reports a foot that `SKATES`.

Faces are directed with `"face": [{"f": 40, "mood": "strain"}]`; a fighter who strikes, blocks or is hit reacts even with no key. The check reports `CLOTH` that folds through itself, cuts into the body, stretches or hangs upward.
The check also reports `OFF MODEL` when a limb changes length. Follow-through, overshoot and breathing are added between written poses and fade out around each blow, so hits still land exactly.
Impact drawings invert once and never alternate, because strobing can trigger photosensitive seizures.

    python -m engine.fight shots/last_light.json      # misses, jumps, bodies overlapping
    python render.py shots/last_light.json out/last_light.mp4

## Painted fights, traced from film

`"kind": "bout"` scenes are fights in a painted look (soft light in brush strokes, carved muscle, cloth folds) performed from a take traced off film.

- `engine/trace.py`: joints marked on film become a 3D performance. `fit` finds the pose behind the marks, `steady` removes jitter and keeps the hits, `settle` and `plant` hold the feet on the floor, and `pose` places one body by hand when a close-up shows too little to trace
- `engine/painted.py`, `engine/anatomy.py`: painted fighters, with muscles and folds as height maps carved into the body
- `engine/stage_arena.py`: a dark arena under one lamp, for any camera
- `engine/brush.py`: dry-brush rings, bursts, spray, streaks, trails and beads
- `engine/bout.py`: cuts, lenses, hands, faces, effects, ripples through flesh and cloth. The scene format is in its docstring

`shots/the_ring.json` is a study: 21 shots restaged from a fight clip by @MAG.ARTOO. The choreography, staging and designs are theirs; it is here to test the engine.

    python -m engine.bout shots/the_ring.json      # limbs, jumps, feet that slide
    python render.py shots/the_ring.json out/the_ring.mp4
