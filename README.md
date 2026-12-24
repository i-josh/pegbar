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
