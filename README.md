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
| `engine/stage.py` | Set, lighting, multiplane camera, grade |
| `engine/draw.py`, `geom.py`, `timeline.py` | Ink and paint; curves, IK and physics; keyframes |
| `render.py`, `critic.py`, `sheet.py` | Renderer, motion checks, pose sheets |

## Directions

`walk`, `turn` (degrees: 0 faces the viewer, 90 right, 180 away), `look`, `emote`, `hands` (`pose`, optional `side`),
`take`, `giggle`, `blink`, or any channel by name (`lean`, `roll`, `crouch`, ...).

## Status

Two shots done. Known gaps: no sound or lip sync, painted detail is plain in close-up, walking is
sideways only. The engine is still tied to one character, one set and one prop.
