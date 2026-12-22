# Intermediate: brief to look bible

A fictional pour-over kettle, the Orrin. The spec is `templates/art-direction.example.json`.

```bash
python examples/intermediate/make_references.py --out out/refs
python scripts/frame_stats.py out/refs/window-study.png out/refs/bounce-study.png
python scripts/validate_spec.py templates/art-direction.example.json --strict
python scripts/contact_sheet.py out/refs/manifest.csv --out out/moodboard.png --columns 2 --width 960 --title "Orrin First Light: references"
python scripts/build_lookbook.py templates/art-direction.example.json --out out/lookbook
python scripts/export_spec.py templates/art-direction.example.json --format tokens --out out/look.tokens.json
```

Expected: four passing pairs and `0 error(s), 0 warning(s)`; a two-column moodboard of 960x804; seven bible pages, `look-bible.pdf` and `look-bible.md`.

| Decision | In the spec |
|---|---|
| "quiet" | 52% dark ground, locked camera or one slow push |
| "tactile" | 85 and 105 mm, roughness above 0.3, speckle and throwing rings |
| "warm" | 3800 K key against 6500 K fill, one brass accent at 6% |

Status: Tested, Python 3.13, NumPy 2.5.5, Pillow 13.0.0.
