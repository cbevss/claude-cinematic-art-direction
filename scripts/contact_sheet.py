#!/usr/bin/env python3
"""Assemble a captioned moodboard contact sheet from a manifest, and refuse references with no rights note.

The manifest is a CSV with the columns file, take, reject, rights and an optional group.
Needs Pillow.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_lookbook  # noqa: E402
import extract_palette  # noqa: E402

COLUMNS = ("file", "take", "reject", "rights")


def read_manifest(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("the manifest has no rows")
    missing = [c for c in COLUMNS if c not in rows[0]]
    if missing:
        raise ValueError(f"the manifest is missing the column(s): {', '.join(missing)}")
    for number, row in enumerate(rows, 2):
        empty = [c for c in COLUMNS if not (row.get(c) or "").strip()]
        if empty:
            raise ValueError(f"line {number}: fill in {', '.join(empty)}")
        image = path.parent / row["file"]
        if not image.is_file():
            raise ValueError(f"line {number}: no such image: {row['file']}")
        row["path"] = image
        row["group"] = (row.get("group") or "").strip()
    return sorted(rows, key=lambda r: r["group"])


def wrap(draw, font, text: str, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and draw.textlength(candidate, font=font) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + ([line] if line else [])


def sheet(rows: list[dict], columns: int = 3, width: int = 1440, title: str = "Moodboard"):
    Image, ImageDraw, ImageFont = build_lookbook.pil()
    from PIL import ImageOps
    gap = 24
    cell = (width - gap * (columns + 1)) // columns
    picture = cell * 9 // 16
    font, small, head = (ImageFont.load_default(size=s) for s in (17, 14, 30))
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    captions = []
    for row in rows:
        lines = [(line, font, build_lookbook.INK) for line in wrap(probe, font, f"Take: {row['take']}", cell)]
        lines += [(line, font, "#D9A38F") for line in wrap(probe, font, f"Not: {row['reject']}", cell)]
        label = f"{row['group']} | {row['rights']}" if row["group"] else row["rights"]
        lines += [(line, small, build_lookbook.DIM) for line in wrap(probe, small, label, cell)]
        captions.append(lines)
    count = (len(rows) + columns - 1) // columns
    text_height = [max(len(c) for c in captions[r * columns:(r + 1) * columns]) * 24 + 12 for r in range(count)]
    height = 90 + sum(picture + t + gap for t in text_height)
    image = Image.new("RGB", (width, height), build_lookbook.PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((gap, 28), title, font=head, fill=build_lookbook.INK)
    y = 90
    for r in range(count):
        for c, row in enumerate(rows[r * columns:(r + 1) * columns]):
            x = gap + c * (cell + gap)
            with Image.open(row["path"]) as source:
                # Contain, never crop: cropping a reference changes its composition.
                # Phone photographs carry their rotation in EXIF and are usually Display P3.
                upright = extract_palette.to_srgb(ImageOps.exif_transpose(source)).convert("RGBA")
                backing = Image.new("RGBA", upright.size, "#000000")
                fitted = ImageOps.contain(Image.alpha_composite(backing, upright).convert("RGB"),
                                          (cell, picture), Image.Resampling.LANCZOS)
            draw.rectangle([x, y, x + cell - 1, y + picture - 1], fill="#000000")
            image.paste(fitted, (x + (cell - fitted.width) // 2, y + (picture - fitted.height) // 2))
            ty = y + picture + 8
            for line, face, fill in captions[r * columns + c]:
                draw.text((x, ty), line, font=face, fill=fill)
                ty += 24
        y += picture + text_height[r] + gap
    return image


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build a moodboard contact sheet from a CSV manifest.")
    parser.add_argument("manifest", type=Path, help="CSV: file, take, reject, rights[, group]; paths relative to it")
    parser.add_argument("--out", type=Path, required=True, help="output PNG or JPEG")
    parser.add_argument("--columns", type=int, default=3)
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--title", default="Moodboard")
    args = parser.parse_args(argv)
    if not 1 <= args.columns <= 8 or args.width < 320:
        parser.error("--columns must be 1 to 8 and --width at least 320")
    try:
        rows = read_manifest(args.manifest)
        image = sheet(rows, args.columns, args.width, args.title)
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.out, **({"quality": 88} if args.out.suffix.lower() in (".jpg", ".jpeg", ".webp") else {"optimize": True}))
    print(f"wrote {args.out.name}: {len(rows)} references, {image.width}x{image.height}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
