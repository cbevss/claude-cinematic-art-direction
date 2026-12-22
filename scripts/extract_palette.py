#!/usr/bin/env python3
"""Extract a palette from reference images with seeded k-means in Oklab.

Deterministic for the same input files, settings and library versions.
Needs NumPy and Pillow.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artcolor  # noqa: E402


def need():
    try:
        import numpy as np
        from PIL import Image
    except ImportError as problem:
        raise SystemExit(f"error: {problem.name} is not installed; run: python -m pip install numpy pillow")
    return np, Image


def to_srgb(image):
    """Honour an embedded ICC profile (phone photographs are usually Display P3) and refuse float or 16-bit data."""
    if image.mode.startswith(("I", "F")):
        raise ValueError(f"{Path(getattr(image, 'filename', '') or 'image').name}: mode {image.mode} is not 8-bit; "
                         "export an 8-bit sRGB PNG first")
    profile = image.info.get("icc_profile")
    if not profile or image.mode not in ("RGB", "RGBA"):
        return image
    from PIL import ImageCms
    try:
        return ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                         ImageCms.createProfile("sRGB"), outputMode=image.mode)
    except ImageCms.PyCMSError as problem:
        print(f"warning: ignored an unusable ICC profile: {problem}", file=sys.stderr)
        return image


def image_to_oklab(path: Path, max_side: int = 256, trim_black: bool = True):
    """Load an image, downscale it, drop transparent pixels and black bars; return an (N, 3) Oklab array."""
    np, Image = need()
    with Image.open(path) as source:
        image = to_srgb(source).convert("RGBA")
    scale = max_side / max(image.size)
    if scale < 1:
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(size, Image.Resampling.NEAREST)
    data = np.asarray(image, dtype=np.float64) / 255.0
    if trim_black:
        data = trim_bars(np, data)
    pixels = data.reshape(-1, 4)
    pixels = pixels[pixels[:, 3] >= 0.5][:, :3]
    return srgb_array_to_oklab(np, pixels)


def trim_bars(np, data, threshold: float = 6 / 255):
    """Remove fully black rows and columns at the edges (letterbox and pillarbox bars)."""
    bright = (data[:, :, :3].max(axis=2) > threshold)
    rows, cols = np.flatnonzero(bright.any(axis=1)), np.flatnonzero(bright.any(axis=0))
    if rows.size == 0 or cols.size == 0:
        return data
    return data[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def srgb_array_to_oklab(np, rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return np.cbrt(lin @ m1.T) @ m2.T


def nearest(np, points, centres):
    distances = ((points[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
    labels = distances.argmin(axis=1)
    return labels, distances[np.arange(len(points)), labels]


def kmeans(np, points, weights, k: int, rng, iterations: int = 100):
    """Weighted Lloyd iteration with k-means++ seeding."""
    centres = [points[rng.choice(len(points), p=weights / weights.sum())]]
    while len(centres) < k:
        _, d2 = nearest(np, points, np.array(centres))
        mass = d2 * weights
        if mass.sum() <= 1e-18:
            break
        centres.append(points[rng.choice(len(points), p=mass / mass.sum())])
    centres = np.array(centres)
    for _ in range(iterations):
        labels, _ = nearest(np, points, centres)
        updated = centres.copy()
        for i in range(len(centres)):
            member = labels == i
            if member.any():
                updated[i] = np.average(points[member], axis=0, weights=weights[member])
        if np.abs(updated - centres).max() < 1e-6:
            centres = updated
            break
        centres = updated
    labels, d2 = nearest(np, points, centres)
    return centres, labels, float((d2 * weights).sum())


def extract(points, k: int = 6, seed: int = 7, restarts: int = 4, chroma_weight: float = 0.0,
            merge: float = 0.03, sample: int = 20000) -> list[dict]:
    """Cluster Oklab points; return colours sorted by share of pixels."""
    np, _ = need()
    if len(points) == 0:
        raise ValueError("no opaque pixels to cluster")
    rng = np.random.default_rng(seed)
    if len(points) > sample:
        points = points[np.sort(rng.choice(len(points), sample, replace=False))]
    chroma = np.hypot(points[:, 1], points[:, 2])
    weights = 1.0 + chroma_weight * chroma / max(float(chroma.max()), 1e-9)
    best = None
    for _ in range(restarts):
        result = kmeans(np, points, weights, min(k, len(points)), rng)
        if best is None or result[2] < best[2] - 1e-12:
            best = result
    centres, labels, _ = best
    clusters = [{"centre": centres[i], "count": int((labels == i).sum())} for i in range(len(centres))]
    clusters = [c for c in clusters if c["count"]]
    clusters.sort(key=lambda c: (-c["count"], tuple(c["centre"])))
    merged: list[dict] = []
    for cluster in clusters:
        for kept in merged:
            if np.linalg.norm(cluster["centre"] - kept["centre"]) < merge:
                total = kept["count"] + cluster["count"]
                kept["centre"] = (kept["centre"] * kept["count"] + cluster["centre"] * cluster["count"]) / total
                kept["count"] = total
                break
        else:
            merged.append(dict(cluster))
    out = []
    for c in sorted(merged, key=lambda c: (-c["count"], tuple(c["centre"]))):
        rgb = artcolor.oklab_to_srgb(tuple(float(v) for v in c["centre"]))
        L, C, h = artcolor.oklch(rgb)
        out.append({"hex": artcolor.to_hex(rgb), "share": round(c["count"] / len(points), 4),
                    "oklch": [round(L, 4), round(C, 4), round(h, 1)]})
    return out


def swatch_image(palette: list[dict], width: int = 960, height: int = 200):
    np, Image = need()
    from PIL import ImageDraw, ImageFont
    image = Image.new("RGB", (width, height), "#101010")
    draw = ImageDraw.Draw(image)
    cell = width / len(palette)
    font = ImageFont.load_default(size=max(11, min(18, int(cell / 8))))
    for i, colour in enumerate(palette):
        left, right = round(i * cell), round((i + 1) * cell)
        draw.rectangle([left, 0, right - 1, height - 50], fill=colour["hex"])
        draw.text((left + 8, height - 44), colour["hex"], fill="#F0F0F0", font=font)
        draw.text((left + 8, height - 22), f"{colour['share'] * 100:.1f}%", fill="#A8A8A8", font=font)
    return image


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Extract a deterministic palette from one or more reference images.")
    parser.add_argument("images", nargs="+", type=Path, help="reference images; pixels are pooled with equal weight per image")
    parser.add_argument("--k", type=int, default=6, help="number of clusters before merging (default 6)")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--chroma-weight", type=float, default=0.0,
                        help="0 to 8; raise to keep small saturated accents from being absorbed (default 0)")
    parser.add_argument("--merge", type=float, default=0.03, help="merge clusters closer than this deltaEOK")
    parser.add_argument("--keep-bars", action="store_true", help="do not trim black letterbox or pillarbox bars")
    parser.add_argument("--json", type=Path, help="write the palette as JSON")
    parser.add_argument("--swatch", type=Path, help="write a swatch PNG")
    args = parser.parse_args(argv)
    if not 1 <= args.k <= 24:
        parser.error("--k must be between 1 and 24")
    missing = [str(p) for p in args.images if not p.is_file()]
    if missing:
        print(f"error: no such file: {', '.join(missing)}", file=sys.stderr)
        return 2
    # Sampling walks the images in turn, so fix the order: the result must not depend on how they were listed.
    args.images = sorted(args.images, key=lambda p: (p.name, p.as_posix()))
    np, _ = need()
    try:
        sets = [image_to_oklab(p, trim_black=not args.keep_bars) for p in args.images]
        sets = [s for s in sets if len(s)]
        if not sets:
            raise ValueError("no opaque pixels to cluster")
        n = min(len(s) for s in sets)
        rng = np.random.default_rng(args.seed)
        points = np.concatenate([s[np.sort(rng.choice(len(s), n, replace=False))] for s in sets])
        palette = extract(points, k=args.k, seed=args.seed, chroma_weight=args.chroma_weight, merge=args.merge)
    except (ValueError, OSError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    data = {"sources": [p.name for p in args.images], "k": args.k, "seed": args.seed,
            "chroma_weight": args.chroma_weight,
            "hue_scheme": artcolor.hue_scheme([artcolor.parse_hex(c["hex"]) for c in palette]),
            "palette": palette}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    if args.swatch:
        args.swatch.parent.mkdir(parents=True, exist_ok=True)
        swatch_image(palette).save(args.swatch, optimize=True)
    for c in palette:
        print(f"{c['hex']}  {c['share'] * 100:5.1f}%  oklch({c['oklch'][0]:.3f} {c['oklch'][1]:.3f} {c['oklch'][2]:.1f})")
    print(f"hue scheme: {data['hue_scheme']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
