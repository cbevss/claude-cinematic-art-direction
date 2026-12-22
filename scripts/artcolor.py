#!/usr/bin/env python3
"""Colour maths for art direction: luminance, contrast, Oklab, colour-vision simulation, hue schemes.

Standard library only. Import it, or run it on two or more hex colours to get a report.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import sys

HEX_RE = re.compile(r"#?([0-9a-fA-F]{6})")

# Machado, Oliveira and Fernandes (2009), severity 1.0. Applied here to linear sRGB.
CVD_MATRICES = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def parse_hex(text: str) -> tuple[float, float, float]:
    """'#RRGGBB' to sRGB components in 0..1."""
    match = HEX_RE.fullmatch(text.strip())
    if not match:
        raise ValueError(f"not a #RRGGBB colour: {text!r}")
    value = match.group(1)
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_hex(rgb) -> str:
    return "#" + "".join(f"{min(255, max(0, round(c * 255))):02X}" for c in rgb)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def linear(rgb):
    return tuple(srgb_to_linear(c) for c in rgb)


def luminance(rgb) -> float:
    """WCAG 2.x relative luminance of an sRGB colour in 0..1."""
    r, g, b = linear(rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    """WCAG 2.x contrast ratio, 1.0 to 21.0. Order of arguments does not matter."""
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def cbrt(x: float) -> float:
    return math.copysign(abs(x) ** (1 / 3), x)


def linear_to_oklab(rgb):
    r, g, b = rgb
    l = cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab_to_linear(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def oklab(rgb):
    return linear_to_oklab(linear(rgb))


def oklab_to_srgb(lab):
    return tuple(linear_to_srgb(c) for c in oklab_to_linear(lab))


def oklch(rgb):
    """(lightness 0..1, chroma, hue in degrees)."""
    L, a, b = oklab(rgb)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def delta_eok(a, b) -> float:
    """Euclidean distance in Oklab (CSS Color 4 calls this deltaEOK)."""
    return math.dist(oklab(a), oklab(b))


def simulate_cvd(rgb, kind: str):
    """Approximate appearance for full dichromacy-strength deficiency of the given type."""
    lin = linear(rgb)
    matrix = CVD_MATRICES[kind]
    return tuple(linear_to_srgb(sum(matrix[i][j] * lin[j] for j in range(3))) for i in range(3))


def hue_gap(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)


def hue_scheme(colours, min_chroma: float = 0.04) -> str:
    """Describe the hue relationship of the chromatic colours (Oklch hues). Descriptive, not a score."""
    hues = sorted(oklch(c)[2] for c in colours if oklch(c)[1] >= min_chroma)
    if not hues:
        return "achromatic"
    if len(hues) == 1:
        return "single-accent"
    gaps = [(hues[(i + 1) % len(hues)] - h) % 360 for i, h in enumerate(hues)]
    span = 360 - max(gaps)
    if span <= 30:
        return "monochromatic"
    if span <= 90:
        return "analogous"
    # Group hues that lie within 30 degrees of each other, then look at the group centres.
    start = (gaps.index(max(gaps)) + 1) % len(hues)
    ordered = hues[start:] + hues[:start]
    groups = [[ordered[0]]]
    for h in ordered[1:]:
        if (h - groups[-1][0]) % 360 <= 30:
            groups[-1].append(h)
        else:
            groups.append([h])
    centres = [(g[0] + ((g[-1] - g[0]) % 360) / 2) % 360 for g in groups]
    pairs = [hue_gap(x, y) for x, y in itertools.combinations(centres, 2)]
    if len(centres) == 2 and pairs[0] >= 150:
        return "complementary"
    if len(centres) == 3:
        if all(abs(p - 120) <= 25 for p in pairs):
            return "triadic"
        ordered_pairs = sorted(pairs)
        if ordered_pairs[0] <= 80 and ordered_pairs[1] >= 135:
            return "split-complementary"
    return "mixed"


def kelvin_to_xy(kelvin: float) -> tuple[float, float]:
    """CIE 1931 chromaticity on the Planckian locus (Kim et al. cubic spline, 1667 K to 25000 K)."""
    if not 1667 <= kelvin <= 25000:
        raise ValueError("colour temperature must be between 1667 K and 25000 K")
    t = kelvin
    if t <= 4000:
        x = -0.2661239e9 / t**3 - 0.2343589e6 / t**2 + 0.8776956e3 / t + 0.179910
    else:
        x = -3.0258469e9 / t**3 + 2.1070379e6 / t**2 + 0.2226347e3 / t + 0.240390
    if t <= 2222:
        y = -1.1063814 * x**3 - 1.34811020 * x**2 + 2.18555832 * x - 0.20219683
    elif t <= 4000:
        y = -0.9549476 * x**3 - 1.37418593 * x**2 + 2.09137015 * x - 0.16748867
    else:
        y = 3.0817580 * x**3 - 5.87338670 * x**2 + 3.75112997 * x - 0.37001483
    return x, y


def kelvin_to_srgb(kelvin: float):
    """Display swatch for a blackbody colour relative to a D65 screen, brightest channel at 1."""
    x, y = kelvin_to_xy(kelvin)
    X, Y, Z = x / y, 1.0, (1 - x - y) / y
    rgb = (3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z,
           -0.9692660 * X + 1.8760108 * Y + 0.0415560 * Z,
           0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z)
    peak = max(rgb)
    return tuple(linear_to_srgb(max(0.0, c) / peak) for c in rgb)


def report(hex_colours: list[str]) -> dict:
    colours = [parse_hex(c) for c in hex_colours]
    singles = []
    for rgb in colours:
        L, C, h = oklch(rgb)
        singles.append({"hex": to_hex(rgb), "luminance": round(luminance(rgb), 4),
                        "oklch": [round(L, 4), round(C, 4), round(h, 1)]})
    pairs = []
    for a, b in itertools.combinations(colours, 2):
        item = {"a": to_hex(a), "b": to_hex(b), "contrast": round(contrast(a, b), 2),
                "delta_L": round(abs(oklab(a)[0] - oklab(b)[0]), 3), "delta_eok": round(delta_eok(a, b), 3)}
        for kind in CVD_MATRICES:
            item[f"delta_eok_{kind}"] = round(delta_eok(simulate_cvd(a, kind), simulate_cvd(b, kind)), 3)
        pairs.append(item)
    return {"colours": singles, "pairs": pairs, "hue_scheme": hue_scheme(colours)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Report contrast, Oklch and colour-vision separation for hex colours.")
    parser.add_argument("colours", nargs="+", help="two or more colours as #RRGGBB (quote them in a shell)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    if len(args.colours) < 2:
        parser.error("give at least two colours")
    try:
        data = report(args.colours)
    except ValueError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    for c in data["colours"]:
        print(f"{c['hex']}  Y={c['luminance']:.4f}  oklch({c['oklch'][0]:.3f} {c['oklch'][1]:.3f} {c['oklch'][2]:.1f})")
    print(f"hue scheme: {data['hue_scheme']}")
    print("pair                 ratio  dL     dE     protan deutan tritan")
    for p in data["pairs"]:
        print(f"{p['a']} {p['b']}  {p['contrast']:5.2f}  {p['delta_L']:.3f}  {p['delta_eok']:.3f}  "
              f"{p['delta_eok_protan']:.3f}  {p['delta_eok_deutan']:.3f}  {p['delta_eok_tritan']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
