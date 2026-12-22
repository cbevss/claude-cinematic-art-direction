#!/usr/bin/env python3
"""Turn the outputs of the three examples into the preview images shown in the README."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def labelled(path: Path, caption: str, width: int = 480) -> Image.Image:
    with Image.open(path) as source:
        picture = source.convert("RGB").resize((width, width * 9 // 16), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (width, picture.height + 32), "#141414")
    tile.paste(picture, (0, 0))
    ImageDraw.Draw(tile).text((10, picture.height + 7), caption, font=ImageFont.load_default(size=15), fill="#F1EFEA")
    return tile


def shrink(source: Path, target: Path, width: int = 960) -> None:
    with Image.open(source) as image:
        image = image.convert("RGB")
        if image.width > width:
            image = image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS)
        image.save(target, optimize=True, **({"quality": 90} if target.suffix == ".jpg" else {}))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the README previews from the example outputs.")
    parser.add_argument("--out", type=Path, default=Path("out"), help="folder the examples wrote to")
    parser.add_argument("--previews", type=Path, default=Path("assets/previews"))
    args = parser.parse_args()
    args.previews.mkdir(parents=True, exist_ok=True)
    frames = [labelled(args.out / "frame-first.png", "1. First pass: clay table, measures mid-key"),
              labelled(args.out / "frame-low-key.png", "2. Revised: background-colour table, low-key"),
              labelled(args.out / "frame-high-key.png", "3. Second direction from its own spec, high-key")]
    board = Image.new("RGB", (960, frames[0].height * 2 + 8), "#141414")
    board.paste(frames[0], (0, 0))
    board.paste(frames[1], (480, 0))
    board.paste(frames[2], (240, frames[0].height + 8))
    board.save(args.previews / "style-frames.jpg", quality=90, optimize=True)
    shrink(args.out / "lookbook" / "02-palette.png", args.previews / "lookbook-palette.png")
    shrink(args.out / "lookbook" / "03-lighting.png", args.previews / "lookbook-lighting.png")
    shrink(args.out / "moodboard.png", args.previews / "moodboard.jpg")
    shrink(args.out / "drift.png", args.previews / "view-transform-drift.png")
    print(f"wrote 5 previews to {args.previews.as_posix()}")


if __name__ == "__main__":
    main()
