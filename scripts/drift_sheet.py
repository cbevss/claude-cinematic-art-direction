#!/usr/bin/env python3
"""Draw the report from view_drift_blender.py as a sheet: intended colour against each rendered result.

Needs Pillow.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_lookbook  # noqa: E402


def sheet(data: dict):
    Image, ImageDraw, ImageFont = build_lookbook.pil()
    rows = data["colours"]
    names = list(rows[0]["results"])
    cell, left, top, height = 210, 100, 80, 80
    image = Image.new("RGB", (left + cell * (len(names) + 1) + 20, top + height * len(rows) + 20), build_lookbook.PAPER)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=16)
    draw.text((20, 16), f"Emission colour through view transforms, Blender {data['blender']}", font=font,
              fill=build_lookbook.INK)
    for i, name in enumerate(["intended"] + names):
        draw.text((left + i * cell, 52), name, font=font, fill=build_lookbook.DIM)
    for r, row in enumerate(rows):
        y = top + r * height
        draw.text((20, y + 28), row["id"], font=font, fill=build_lookbook.INK)
        values = [(row["intended"], "")] + [(row["results"][n]["hex"], f"  dE {row['results'][n]['delta_eok']:.3f}")
                                           for n in names]
        for i, (colour, note) in enumerate(values):
            x = left + i * cell
            draw.rectangle([x, y, x + cell - 8, y + height - 8], fill=colour)
            draw.text((x + 10, y + height - 32), colour + note, font=font, fill=build_lookbook.ink_on(colour))
    return image


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Draw a view-transform drift report as a PNG.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        image = sheet(json.loads(args.report.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, IndexError) as problem:
        print(f"error: not a drift report: {problem}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.out, optimize=True)
    print(f"wrote {args.out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
