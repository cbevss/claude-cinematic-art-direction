#!/usr/bin/env python3
"""Build a look bible (PNG pages, a PDF and Markdown) from a validated art-direction spec.

Needs Pillow 10.1 or newer (for the built-in scalable font).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artcolor  # noqa: E402
import lenses  # noqa: E402
import validate_spec  # noqa: E402

W, H, M = 1600, 900, 80
PAPER, INK, DIM, RULE = "#141414", "#F1EFEA", "#A5A29B", "#3A3936"


def pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise SystemExit("error: Pillow is not installed; run: python -m pip install pillow")
    return Image, ImageDraw, ImageFont


class Page:
    def __init__(self, title: str, spec_title: str, number: int):
        Image, ImageDraw, ImageFont = pil()
        self.font_module = ImageFont
        self.image = Image.new("RGB", (W, H), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.bottom = 0
        self.text(M, 46, spec_title, 20, DIM)
        self.text(W - M - 40, 46, str(number), 20, DIM)
        self.text(M, 82, title, 48)
        self.draw.line([M, 152, W - M, 152], fill=RULE, width=2)

    def font(self, size: int):
        return self.font_module.load_default(size=size)

    def text(self, x, y, value, size=24, fill=INK) -> int:
        self.draw.text((x, y), str(value), font=self.font(size), fill=fill)
        self.bottom = max(self.bottom, y + size)
        return int(y + size * 1.4)

    def wrap(self, x, y, value, width, size=24, fill=INK) -> int:
        font = self.font(size)
        line = ""
        for word in str(value).split():
            candidate = f"{line} {word}".strip()
            if line and font.getlength(candidate) > width:
                y = self.text(x, y, line, size, fill)
                line = word
            else:
                line = candidate
        return self.text(x, y, line, size, fill) if line else y

    def field(self, x, y, label, value, width=640, size=24) -> int:
        y = self.text(x, y, label.upper(), 16, DIM)
        return self.wrap(x, y, value, width, size) + 14


def ink_on(hex_colour: str) -> str:
    rgb = artcolor.parse_hex(hex_colour)
    return "#000000" if artcolor.contrast(rgb, (0, 0, 0)) > artcolor.contrast(rgb, (1, 1, 1)) else "#FFFFFF"


def page_cover(spec, page: Page) -> None:
    p, c = spec["project"], spec["concept"]
    y = page.wrap(M, 200, c["logline"], 1200, 40) + 30
    y = page.field(M, y, "Single-minded idea", p["single_minded_idea"], 800)
    y = page.field(M, y, "Audience", p["audience"], 800)
    page.field(M, y, "Deliverables", "; ".join(f"{d['name']} {d['width']}x{d['height']} at {d['fps']:g} fps"
                                             for d in p["deliverables"]), 800, 20)
    y = page.field(1000, 330, "This film is", ", ".join(c["adjectives"]), 500, 32) + 20
    y = page.text(1000, y, "NEVER", 16, DIM)
    for item in c["never"]:
        y = page.wrap(1000, y, f"- {item}", 500, 22)
    x = M
    for colour in spec["palette"]["colours"]:
        width = (W - 2 * M) * colour["share"]
        page.draw.rectangle([x, 800, x + width, 850], fill=colour["hex"])
        x += width


def page_palette(spec, page: Page, result) -> None:
    colours = spec["palette"]["colours"]
    cell = (W - 2 * M) / len(colours)
    for i, colour in enumerate(colours):
        x = M + i * cell
        page.draw.rectangle([x, 185, x + cell - 10, 420], fill=colour["hex"])
        on = ink_on(colour["hex"])
        page.text(x + 14, 196, f"{colour['share']:.0%}", 28, on)
        y = page.text(x, 434, colour["name"], 22)
        y = page.text(x, y, f"{colour['role']}  {colour['hex'].upper()}", 18, DIM)
        L, C, h = artcolor.oklch(artcolor.parse_hex(colour["hex"]))
        y = page.text(x, y, f"oklch {L:.2f} {C:.3f} {h:.0f}", 16, DIM)
        if "note" in colour:
            page.wrap(x, y, colour["note"], cell - 14, 16)
    ids = {c["id"]: c["hex"] for c in colours}
    y = page.text(M, 590, "REQUIRED PAIRS", 16, DIM) + 6
    for pair in result["pairs"][:5]:
        page.draw.rectangle([M, y, M + 120, y + 40], fill=ids[pair["bg"]])
        page.text(M + 16, y + 8, "Aa 10", 24, ids[pair["fg"]])
        page.text(M + 140, y + 9, f"{pair['fg']} on {pair['bg']}   {pair['use']}: {pair['value']} "
                  f"(minimum {pair['minimum']})", 22)
        y += 50
    if len(result["pairs"]) > 5:
        page.text(M, y, f"{len(result['pairs']) - 5} more pair(s) listed in look-bible.md", 18, DIM)
    x = 1000
    page.text(x, 590, "PROTAN / DEUTAN / TRITAN SIMULATION", 16, DIM)
    for row, kind in enumerate(artcolor.CVD_MATRICES):
        for i, colour in enumerate(colours):
            seen = artcolor.to_hex(artcolor.simulate_cvd(artcolor.parse_hex(colour["hex"]), kind))
            step = 520 / len(colours)
            page.draw.rectangle([x + i * step, 625 + row * 70, x + (i + 1) * step - 4, 685 + row * 70], fill=seen)


def page_lighting(spec, page: Page) -> None:
    light = spec["lighting"]
    cx, cy, radius = 430, 520, 270
    d = page.draw
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=RULE, width=2)
    d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill="#8A8780")
    d.polygon([(cx - 28, cy + radius + 48), (cx + 28, cy + radius + 48), (cx, cy + radius + 14)], fill=INK)
    page.text(cx - 120, cy + radius + 26, "camera", 18, DIM)
    page.text(M, 172, "Plan view, azimuth 0 is the camera", 18, DIM)
    y = 180
    for name in ("key", "fill", "rim"):
        if name not in light:
            continue
        lamp = light[name]
        angle = math.radians(lamp["azimuth_deg"])
        x1, y1 = cx + radius * math.sin(angle), cy + radius * math.cos(angle)
        swatch = artcolor.to_hex(artcolor.kelvin_to_srgb(lamp["cct_k"]))
        d.line([x1, y1, cx + 46 * math.sin(angle), cy + 46 * math.cos(angle)], fill=swatch, width=3)
        size = {"hard": 12, "medium": 22, "soft": 36}[lamp["softness"]]
        d.ellipse([x1 - size, y1 - size, x1 + size, y1 + size], fill=swatch)
        page.text(x1 - 16, y1 + size + 4, name, 20)
        d.rectangle([840, y + 4, 880, y + 64], fill=swatch)
        page.text(900, y, f"{name}: {lamp['cct_k']:g} K, {lamp['softness']}", 28)
        y = page.wrap(900, y + 40, f"azimuth {lamp['azimuth_deg']:g}, elevation {lamp['elevation_deg']:g}. "
                      f"{lamp.get('motivation', '')}", 620, 20, DIM) + 22
    stops = light["contrast_stops"]
    y = page.field(840, y + 6, "Contrast", f"{light['key_style']}: lit side to shadow side {2 ** stops:.0f}:1 "
                   f"({stops:g} stops); exposure {light['exposure_stops']:+g} stops from middle grey")
    y = page.field(840, y, "Environment", light["environment"], 660, 20)
    if "shadow_detail" in light:
        page.field(840, y, "Shadows", light["shadow_detail"], 660, 20)


def page_lens(spec, page: Page) -> None:
    camera = spec["camera"]
    sensor = camera["sensor_width_mm"]
    x = M
    step = (W - 2 * M) / len(camera["lenses"])
    for lens in camera["lenses"]:
        angle = lenses.angle_of_view(lens["focal_mm"], sensor)
        half = math.radians(angle / 2)
        apex = (x + step / 2, 460)
        length = 250
        spread = length * math.tan(half)
        page.draw.polygon([apex, (apex[0] - spread, apex[1] - length), (apex[0] + spread, apex[1] - length)],
                          outline=INK, width=2)
        y = page.text(x, 490, f"{lens['id']}: {lens['focal_mm']:g} mm  f/{lens['f_stop']:g}", 30)
        y = page.text(x, y, f"{angle:.1f} degrees across a {sensor:g} mm sensor", 18, DIM)
        page.wrap(x, y, lens["use"], step - 30, 20)
        x += step
    y = page.field(M, 620, "Camera height", camera["height"], 660, 20)
    page.field(M, y, "Movement", "; ".join(camera["movement"]), 660, 20)
    page.field(840, 620, "Composition", "; ".join(camera["composition"]), 660, 20)


def page_materials(spec, page: Page) -> None:
    ids = {c["id"]: c["hex"] for c in spec["palette"]["colours"]}
    step = (W - 2 * M) / len(spec["materials"])
    for i, m in enumerate(spec["materials"]):
        x = M + i * step
        page.draw.ellipse([x, 190, x + 200, 390], fill=ids[m["colour"]])
        y = page.wrap(x, 420, m["name"], step - 30, 28)
        y = page.field(x, y + 10, "Base colour", f"{m['colour']} {ids[m['colour']].upper()}", step - 30, 20)
        y = page.field(x, y, "Metallic / roughness",
                       f"{m['metallic']:g} / {m['roughness'][0]:g} to {m['roughness'][1]:g}", step - 30, 20)
        page.field(x, y, "Surface", m["surface"], step - 30, 20)


def page_finish(spec, page: Page) -> None:
    y = 190
    for label, value in spec["texture"].items():
        y = page.field(M, y, label, value, 640, 22)
    motion, grade = spec["motion"], spec["grade"]
    y = page.field(840, 190, "Motion", f"{motion['character']}; {motion['easing']}", 660, 22)
    y = page.field(840, y, "Typical move and shutter",
                   f"{motion['typical_move_s']:g} s; {motion['shutter_angle_deg']:g} degree shutter", 660, 22)
    y = page.field(840, y, "View transform", grade["view_transform"], 660, 22)
    y = page.field(840, y, "Grade intent", grade["intent"], 660, 22)
    if grade["protect"]:
        page.field(840, y, "Protect in the grade", ", ".join(grade["protect"]), 660, 22)


def page_references(spec, page: Page) -> None:
    y = 180
    for ref in spec["references"]:
        y = page.wrap(M, y, ref["source"], 1400, 26)
        y = page.wrap(M, y, f"Take: {ref['take']}", 1400, 20)
        y = page.wrap(M, y, f"Do not copy: {ref['reject']}", 1400, 20)
        y = page.wrap(M, y, f"Rights: {ref['rights']}", 1400, 18, DIM) + 24


def pages(spec: dict) -> list:
    result = validate_spec.validate(spec)
    plan = [("cover", spec["project"]["title"], page_cover), ("palette", "Palette and roles", None),
            ("lighting", "Light", page_lighting), ("lens", "Lens and composition", page_lens),
            ("materials", "Materials", page_materials), ("finish", "Texture, motion, grade", page_finish)]
    refs = spec.get("references", [])
    for start in range(0, len(refs), 4):
        chunk = {**spec, "references": refs[start:start + 4]}
        name = "references" if start == 0 else f"references-{start // 4 + 1}"
        plan.append((name, "References", lambda _, page, chunk=chunk: page_references(chunk, page)))
    out = []
    for number, (name, title, draw) in enumerate(plan, 1):
        page = Page("Look bible" if name == "cover" else title, spec["project"]["title"], number)
        if name == "palette":
            page_palette(spec, page, result)
        else:
            draw(spec, page)
        if page.bottom > H - 10:
            print(f"warning: page {number:02d}-{name} runs off the bottom; shorten its text "
                  "(look-bible.md has it in full)", file=sys.stderr)
        out.append((f"{number:02d}-{name}", page.image))
    return out


def markdown(spec: dict) -> str:
    p, c, light = spec["project"], spec["concept"], spec["lighting"]
    lines = [f"# {p['title']}: look bible", "", c["logline"], "",
             f"- Idea: {p['single_minded_idea']}", f"- Audience: {p['audience']}",
             f"- This film is: {', '.join(c['adjectives'])}", f"- Never: {'; '.join(c['never'])}", "",
             "## Palette", "", "| id | name | hex | role | share | note |", "|---|---|---|---|---|---|"]
    lines += [f"| {x['id']} | {x['name']} | {x['hex']} | {x['role']} | {x['share']:.0%} | {x.get('note', '')} |" for x in spec["palette"]["colours"]]
    lines += ["", "Required pairs:", ""]
    lines += [f"- {x['fg']} on {x['bg']}: {x['use']}, {x['value']} (minimum {x['minimum']})"
              for x in validate_spec.validate(spec)["pairs"]]
    lines += ["", "## Light", "", f"{light['key_style']}, {light['contrast_stops']:g} stops lit to shadow, "
              f"exposure {light['exposure_stops']:+g} stops from middle grey. "
              f"{light['environment']}. {light.get('shadow_detail', '')}".strip(), ""]
    lines += [f"- {n}: {light[n]['cct_k']:g} K, {light[n]['softness']}, azimuth {light[n]['azimuth_deg']:g}, "
              f"elevation {light[n]['elevation_deg']:g}. {light[n].get('motivation', '')}".rstrip() for n in ("key", "fill", "rim") if n in light]
    lines += ["", "## Lens and composition", ""]
    lines += [f"- {x['id']}: {x['focal_mm']:g} mm at f/{x['f_stop']:g}, {x['use']}" for x in spec["camera"]["lenses"]]
    lines += [f"- camera height: {spec['camera']['height']}"]
    lines += [f"- {x}" for x in spec["camera"]["composition"] + spec["camera"]["movement"]]
    lines += ["", "## Materials", ""]
    lines += [f"- {m['name']}: {m['colour']}, metallic {m['metallic']:g}, roughness {m['roughness'][0]:g} to "
              f"{m['roughness'][1]:g}; {m['surface']}" for m in spec["materials"]]
    lines += ["", "## Texture, motion, grade", ""]
    lines += [f"- {k}: {v}" for k, v in spec["texture"].items()]
    lines += [f"- motion: {spec['motion']['character']}; {spec['motion']['easing']}; typical move "
              f"{spec['motion']['typical_move_s']:g} s, {spec['motion']['shutter_angle_deg']:g} degree shutter",
              f"- view transform: {spec['grade']['view_transform']}; {spec['grade']['intent']}",
              f"- protect in the grade: {', '.join(spec['grade']['protect']) or 'nothing named'}"]
    if spec.get("references"):
        lines += ["", "## References", ""]
        lines += [f"- {r['source']}. Take: {r['take']}. Do not copy: {r['reject']}. Rights: {r['rights']}."
                  for r in spec["references"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build a look bible from an art-direction spec.")
    parser.add_argument("spec", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="output folder")
    parser.add_argument("--no-pdf", action="store_true")
    args = parser.parse_args(argv)
    try:
        spec = validate_spec.load(args.spec)
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    built = pages(spec)
    for name, image in built:
        image.save(args.out / f"{name}.png", optimize=True)
    if not args.no_pdf:
        built[0][1].save(args.out / "look-bible.pdf", save_all=True, append_images=[i for _, i in built[1:]],
                         resolution=144)
    (args.out / "look-bible.md").write_text(markdown(spec), encoding="utf-8", newline="\n")
    print(f"wrote {len(built)} pages to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
