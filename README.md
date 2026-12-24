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
    .venv/bin/python sheet.py out/poses.png 30,60,90 1.5 -290               # character only

## Layout

| File | Role |
|---|---|
| `shots/*.json` | Shot scripts: beats, prop path, camera, exposure (ones / twos) |
| `engine/performance.py` | Directions to a solved pose per frame: feet, weight, gaze, overlap |
| `engine/rig_kid.py` | Pip, the first character rig |
| `engine/stage.py` | Set, lighting, multiplane camera, grade |
| `engine/draw.py`, `geom.py`, `timeline.py` | Ink and paint; curves, IK and physics; keyframes |
| `render.py`, `critic.py`, `sheet.py` | Renderer, motion checks, pose sheets |

## Status

First shot done. Known gaps: simple hands, no body turns, no sound or lip sync, painted detail is
plain in close-up. The engine is still tied to one character, one set and one prop.

Next: quality pass on Pip, a spoken line with lip sync, then a blind comparison with professional clips.
