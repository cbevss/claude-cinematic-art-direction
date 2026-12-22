#!/usr/bin/env python3
"""Validate an art-direction spec against the bundled JSON schema and the look rules a schema cannot express.

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artcolor  # noqa: E402

SCHEMA_PATH = HERE.parent / "templates" / "art-direction.schema.json"
VIEW_TRANSFORMS = tuple(json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
                        ["properties"]["grade"]["properties"]["view_transform"]["enum"])
TEXT_MINIMUMS = {"text": 4.5, "large-text": 3.0, "graphic": 3.0}

TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
}


def check_schema(value, schema: dict, root: dict, path: str, errors: list[str]) -> None:
    """The subset of JSON Schema 2020-12 that the bundled schema uses."""
    if "$ref" in schema:
        check_schema(value, root["$defs"][schema["$ref"].rsplit("/", 1)[-1]], root, path, errors)
        return
    kind = schema.get("type")
    if kind and not TYPES[kind](value):
        errors.append(f"{path}: expected {kind}")
        return
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: must not be empty")
    if TYPES["number"](value):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} is below {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} is above {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: allows at most {schema['maxItems']} items")
        for i, item in enumerate(value):
            check_schema(item, schema.get("items", {}), root, f"{path}[{i}]", errors)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing '{key}'")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                check_schema(item, properties[key], root, f"{path}.{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unknown field '{key}'")


def check_rules(spec: dict) -> tuple[list[str], list[str], list[dict]]:
    """Cross-field checks. Assumes the schema has already passed."""
    errors: list[str] = []
    warnings: list[str] = []
    measured: list[dict] = []
    colours = spec["palette"]["colours"]
    by_id: dict[str, tuple] = {}
    for c in colours:
        if c["id"] in by_id:
            errors.append(f"palette: duplicate colour id '{c['id']}'")
        by_id[c["id"]] = artcolor.parse_hex(c["hex"])

    def resolve(ref: str, where: str):
        if ref not in by_id:
            errors.append(f"{where}: '{ref}' is not a palette colour id")
            return None
        return by_id[ref]

    total = sum(c["share"] for c in colours)
    if abs(total - 1) > 0.01:
        errors.append(f"palette: shares add up to {total:.2f}, not 1.00")
    accent = sum(c["share"] for c in colours if c["role"] == "accent")
    if accent > 0.2:
        warnings.append(f"palette: accent colours cover {accent:.0%}; above about 20% an accent stops reading as one")
    roles = {c["role"] for c in colours}
    if "background" not in roles:
        errors.append("palette: no colour has the role 'background'")

    for i, pair in enumerate(spec["palette"]["pairs"]):
        where = f"palette.pairs[{i}]"
        fg, bg = resolve(pair["fg"], where), resolve(pair["bg"], where)
        if fg is None or bg is None:
            continue
        use = pair["use"]
        if use in TEXT_MINIMUMS:
            need = max(pair.get("min", 0), TEXT_MINIMUMS[use])
            value, metric = artcolor.contrast(fg, bg), "contrast ratio"
        elif use == "tonal":
            need = pair.get("min", 0.2)
            if need > 1:
                errors.append(f"{where}: 'tonal' is an Oklab lightness difference from 0 to 1, not a contrast ratio")
                continue
            value, metric = abs(artcolor.oklab(fg)[0] - artcolor.oklab(bg)[0]), "Oklab lightness difference"
        else:  # distinct: colour carries meaning, so it must survive colour-vision deficiency
            need = pair.get("min", 0.1)
            seen = [artcolor.delta_eok(fg, bg)]
            seen += [artcolor.delta_eok(artcolor.simulate_cvd(fg, k), artcolor.simulate_cvd(bg, k))
                     for k in artcolor.CVD_MATRICES]
            value, metric = min(seen), "worst-case deltaEOK including colour-vision simulation"
        ok = value + 1e-9 >= need
        measured.append({"fg": pair["fg"], "bg": pair["bg"], "use": use, "value": round(value, 3),
                         "minimum": need, "pass": ok})
        if not ok:
            errors.append(f"{where}: {pair['fg']} on {pair['bg']} has {metric} {value:.3f}; '{use}' needs {need}")

    light = spec["lighting"]
    stops = light["contrast_stops"]
    if light["key_style"] == "high-key" and stops > 1.5:
        warnings.append(f"lighting: high-key with {stops} stops between lit and shadow sides reads as dramatic, not high-key")
    if light["key_style"] == "low-key" and stops < 2:
        warnings.append(f"lighting: low-key with only {stops} stops of contrast will look flat; 2 to 4 stops is usual")

    lens_ids = [lens["id"] for lens in spec["camera"]["lenses"]]
    if len(set(lens_ids)) != len(lens_ids):
        errors.append("camera.lenses: duplicate lens id")
    if len(lens_ids) > 4:
        warnings.append("camera.lenses: more than four lenses weakens a lens language")

    for i, material in enumerate(spec["materials"]):
        where = f"materials[{i}] ({material['id']})"
        rgb = resolve(material["colour"], where)
        low, high = material["roughness"]
        if low > high:
            errors.append(f"{where}: roughness range is reversed")
        if rgb is None:
            continue
        channels = [round(v * 255) for v in rgb]
        if material["metallic"] >= 0.5:
            if max(channels) < 170:
                warnings.append(f"{where}: metal base colour {artcolor.to_hex(rgb)} is darker than measured metals "
                                "(brightest channel about 170 or more)")
        elif max(channels) > 240 or max(channels) < 30:
            warnings.append(f"{where}: non-metal base colour {artcolor.to_hex(rgb)} is outside the 30 to 240 "
                            "range of physical surfaces")

    for ref in spec["grade"]["protect"]:
        resolve(ref, "grade.protect")

    fps = [d["fps"] for d in spec["project"]["deliverables"]]
    if len(set(fps)) > 1:
        warnings.append("project.deliverables: mixed frame rates; decide the master rate before animating")
    for i, ref in enumerate(spec.get("references", [])):
        if not ref["reject"].strip():
            errors.append(f"references[{i}]: say what must not be copied from this reference")
    return errors, warnings, measured


def validate(spec) -> dict:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    check_schema(spec, schema, schema, "spec", errors)
    warnings: list[str] = []
    measured: list[dict] = []
    if not errors:
        errors, warnings, measured = check_rules(spec)
    return {"ok": not errors, "errors": errors, "warnings": warnings, "pairs": measured}


def load(path: Path) -> dict:
    """Read a spec and raise ValueError with every problem if it is invalid."""
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    result = validate(spec)
    if not result["ok"]:
        raise ValueError("invalid spec:\n  " + "\n  ".join(result["errors"]))
    return spec


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate an art-direction spec (JSON).")
    parser.add_argument("spec", type=Path)
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--strict", action="store_true", help="fail on warnings as well")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        print(f"error: cannot read {args.spec.name}: {problem}", file=sys.stderr)
        return 2
    result = validate(spec)
    failed = not result["ok"] or (args.strict and bool(result["warnings"]))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for p in result["pairs"]:
            print(f"{'pass' if p['pass'] else 'FAIL'}  {p['use']:<10} {p['fg']} on {p['bg']}: {p['value']} (min {p['minimum']})")
        for line in result["errors"]:
            print(f"ERROR  {line}")
        for line in result["warnings"]:
            print(f"warn   {line}")
        print(f"{len(result['errors'])} error(s), {len(result['warnings'])} warning(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
