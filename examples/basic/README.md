# Basic: a palette from references

Demonstrates seeded palette extraction and a contrast report. The references are synthetic studies, so nothing third-party is needed.

```bash
python examples/intermediate/make_references.py --out out/refs
python scripts/extract_palette.py out/refs/window-study.png out/refs/glaze-study.png out/refs/accent-study.png out/refs/bounce-study.png --chroma-weight 3 --json out/palette.json --swatch out/swatch.png
python scripts/artcolor.py "#C9A266" "#1B1A19" "#D9CBB5"
```

Expected: six clusters, darkest first at roughly a third of the pixels, scheme `monochromatic` (the references are all warm neutrals); then `#C9A266` on `#1B1A19` at 7.32:1.

What to notice: the thin brass line is too small to become a cluster of its own. Extraction reports what covers area; the accent is a decision, added by hand with its intended share.

Status: Tested, Python 3.13, NumPy 2.5.5, Pillow 13.0.0.
