#!/usr/bin/env python3
"""Measure a reference image or a style frame: key, contrast, chroma, warm/cool balance and palette coverage.

Measures the encoded image as delivered (assumed sRGB). Needs NumPy and Pillow.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artcolor  # noqa: E402
import extract_palette  # noqa: E402


def measure(path: Path, spec: dict | None = None, max_side: int = 384, keep_bars: bool = False) -> dict:
    """With a spec the image is a frame, so black edges are picture and are kept; without one, bars are trimmed."""
    np, _ = extract_palette.need()
    lab = extract_palette.image_to_oklab(path, max_side=max_side, trim_black=not (keep_bars or spec))
    if not len(lab):
        raise ValueError(f"{path.name}: no opaque pixels")
    lin = np.clip(np.array([artcolor.oklab_to_linear(tuple(p)) for p in lab]), 0, 1)
    Y = lin @ np.array([0.2126, 0.7152, 0.0722])
    p5, p50, p95 = (float(v) for v in np.percentile(Y, [5, 50, 95]))
    L50 = float(np.median(lab[:, 0]))
    chroma = np.hypot(lab[:, 1], lab[:, 2])
    hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    tinted = chroma >= 0.012
    warm = tinted & ((hue < 110) | (hue >= 330))
    cool = tinted & (hue >= 180) & (hue < 300)
    out = {
        "file": path.name,
        "key": "low" if L50 < 0.4 else "high" if L50 > 0.7 else "mid",
        "median_oklab_L": round(L50, 3),
        "luminance_p5_p50_p95": [round(p5, 4), round(p50, 4), round(p95, 4)],
        "contrast_stops_p95_p5": round(math.log2((p95 + 0.001) / (p5 + 0.001)), 2),
        "mean_chroma": round(float(chroma.mean()), 4),
        "warm_fraction": round(float(warm.mean()), 3),
        "cool_fraction": round(float(cool.mean()), 3),
        "crushed_fraction": round(float((Y <= 0.0015).mean()), 4),
        "clipped_fraction": round(float((lin.max(axis=1) >= 0.99).mean()), 4),
    }
    if spec:
        out["palette"] = coverage(np, lab, spec["palette"]["colours"])
    return out


def coverage(np, lab, colours, tolerance: float = 0.06) -> dict:
    """Assign pixels to the palette colour with the nearest hue and chroma, ignoring shading.

    Lightness is weighted at one quarter, because a lit surface keeps roughly its hue and chroma while its
    lightness changes across the form.
    """
    weight = np.array([0.25, 1.0, 1.0])
    centres = np.array([artcolor.oklab(artcolor.parse_hex(c["hex"])) for c in colours]) * weight
    labels, d2 = extract_palette.nearest(np, lab * weight, centres)
    close = np.sqrt(d2) <= tolerance * 2
    shares = {c["id"]: round(float(((labels == i) & close).mean()), 3) for i, c in enumerate(colours)}
    return {"shares": shares, "unmatched": round(float((~close).mean()), 3)}


def judge(stats: dict, spec: dict) -> list[str]:
    """Compare a style frame with the intent. Findings are prompts to look again, not proof of a fault."""
    notes = []
    wanted = spec["lighting"]["key_style"].split("-")[0]
    if stats["key"] != wanted:
        notes.append(f"spec is {wanted}-key but the frame measures {stats['key']}-key (median L {stats['median_oklab_L']})")
    if stats["clipped_fraction"] > 0.01:
        notes.append(f"{stats['clipped_fraction']:.1%} of pixels are clipped")
    if stats["crushed_fraction"] > 0.05:
        notes.append(f"{stats['crushed_fraction']:.1%} of pixels are crushed to black")
    # A near-neutral accent cannot be told from other neutrals by colour, so only chromatic accents are judged.
    accents = [c["id"] for c in spec["palette"]["colours"]
               if c["role"] == "accent" and artcolor.oklch(artcolor.parse_hex(c["hex"]))[1] >= 0.04]
    share = sum(stats["palette"]["shares"][a] for a in accents)
    if accents and share > 0.2:
        notes.append(f"accent-like pixels cover {share:.0%} of the frame")
    if stats["palette"]["unmatched"] > 0.15:
        notes.append(f"{stats['palette']['unmatched']:.0%} of pixels are far from every palette colour")
    return notes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Measure reference images or style frames.")
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--spec", type=Path, help="art-direction spec to compare against")
    parser.add_argument("--keep-bars", action="store_true",
                        help="count black edges as picture (always on with --spec)")
    parser.add_argument("--json", type=Path, help="write the measurements as JSON")
    args = parser.parse_args(argv)
    try:
        spec = None
        if args.spec:
            import validate_spec
            spec = validate_spec.load(args.spec)
        results = []
        for image in args.images:
            stats = measure(image, spec, keep_bars=args.keep_bars)
            if spec:
                stats["findings"] = judge(stats, spec)
            results.append(stats)
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for r in results:
        p5, p50, p95 = r["luminance_p5_p50_p95"]
        print(f"{r['file']}: {r['key']}-key, L50 {r['median_oklab_L']}, Y p5/p50/p95 {p5}/{p50}/{p95}, "
              f"{r['contrast_stops_p95_p5']} stops, chroma {r['mean_chroma']}, warm {r['warm_fraction']:.0%}, "
              f"cool {r['cool_fraction']:.0%}, crushed {r['crushed_fraction']:.1%}, clipped {r['clipped_fraction']:.1%}")
        if "palette" in r:
            print("  palette: " + ", ".join(f"{k} {v:.0%}" for k, v in r["palette"]["shares"].items())
                  + f", unmatched {r['palette']['unmatched']:.0%}")
        for note in r.get("findings", []):
            print(f"  look again: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
