#!/usr/bin/env python3
"""Export a validated spec for the tools that consume it.

tokens: Design Tokens Community Group colour tokens (2025.10 format).
css: custom properties. linear: colours as linear Rec.709 floats plus light and lens data, for 3D scripts.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artcolor  # noqa: E402
import validate_spec  # noqa: E402


def tokens(spec: dict) -> dict:
    group: dict = {"$type": "color"}
    for c in spec["palette"]["colours"]:
        rgb = artcolor.parse_hex(c["hex"])
        group[c["id"]] = {"$value": {"colorSpace": "srgb", "components": [round(v, 6) for v in rgb],
                                     "hex": c["hex"].lower()},
                          "$description": f"{c['name']} ({c['role']})"}
    return {"palette": group}


def css(spec: dict) -> str:
    lines = [":root {"]
    lines += [f"  --look-{c['id']}: {c['hex'].upper()};" for c in spec["palette"]["colours"]]
    return "\n".join(lines + ["}"]) + "\n"


def linear(spec: dict) -> dict:
    colours = {c["id"]: [round(v, 6) for v in artcolor.linear(artcolor.parse_hex(c["hex"]))]
               for c in spec["palette"]["colours"]}
    materials = {m["id"]: {"base_color_linear": colours[m["colour"]], "metallic": m["metallic"],
                           "roughness": round(sum(m["roughness"]) / 2, 4), "ior": m.get("ior", 1.5),
                           "coat_weight": m.get("coat", 0.0)} for m in spec["materials"]}
    lighting = spec["lighting"]
    return {"colours_linear_rec709": colours, "materials": materials,
            "lighting": lighting, "lit_to_shadow_ratio": round(2 ** lighting["contrast_stops"], 3),
            "camera": spec["camera"], "view_transform": spec["grade"]["view_transform"]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Export an art-direction spec for other tools.")
    parser.add_argument("spec", type=Path)
    parser.add_argument("--format", choices=("tokens", "css", "linear"), required=True)
    parser.add_argument("--out", type=Path, help="output file (default: print)")
    args = parser.parse_args(argv)
    try:
        spec = validate_spec.load(args.spec)
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    if args.format == "css":
        text = css(spec)
    else:
        text = json.dumps(tokens(spec) if args.format == "tokens" else linear(spec), indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {args.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
