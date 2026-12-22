# Advanced: prove the bible in a frame

Renders the spec, measures the frame, revises, compares a second direction and measures view-transform drift. Run from the repository root; Blender 5.x must be on PATH.

```bash
blender -b -t 4 --python-exit-code 1 --python scripts/styleframe_blender.py -- --spec templates/art-direction.example.json --table secondary --out out/frame-first.png
blender -b -t 4 --python-exit-code 1 --python scripts/styleframe_blender.py -- --spec templates/art-direction.example.json --out out/frame-low-key.png
blender -b -t 4 --python-exit-code 1 --python scripts/styleframe_blender.py -- --spec templates/art-direction.high-key.json --out out/frame-high-key.png
python scripts/frame_stats.py out/frame-first.png out/frame-low-key.png --spec templates/art-direction.example.json
python scripts/frame_stats.py out/frame-high-key.png --spec templates/art-direction.high-key.json
blender -b -t 4 --python-exit-code 1 --python scripts/view_drift_blender.py -- --spec templates/art-direction.example.json --out out/drift.json
python scripts/drift_sheet.py out/drift.json --out out/drift.png
```

For the previews, run the intermediate example first (lookbook and moodboard), then `python examples/advanced/make_previews.py`.

Observed results:

| Frame | Metered ratio (target) | Median Oklab L | Verdict |
|---|---|---|---|
| first pass, clay table | 8.0 (8) | 0.449 | mid-key, contradicts the spec |
| table in background colour | 8.0 (8) | 0.313 | low-key |
| high-key direction | 2.0 (2) | 0.79 | high-key |

The lights were identical in the first two frames. The correction was a surface, not an exposure. The "metered" figures confirm the script's own calibration on a grey card; they are not an independent measurement of the ratio across the vessel.

In the high-key frame `frame_stats` credits the pale table and wall partly to "steel" and "stone": neutrals cannot be told apart by colour, so read shares there with caution.

Status: Tested, Blender 5.3.1 (Cycles CPU, 64 samples, 960x540), Python 3.13.
