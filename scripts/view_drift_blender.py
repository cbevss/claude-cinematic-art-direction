#!/usr/bin/env python3
"""Measure what Blender's view transforms do to the palette: flat emission patches in, pixel values out.

Run:  blender -b -t 4 --python-exit-code 1 --python view_drift_blender.py -- --spec look.json --out drift.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artcolor  # noqa: E402
import validate_spec  # noqa: E402

TRANSFORMS = ("Standard", "AgX", "Khronos PBR Neutral", "ACES 2.0")


def measure(spec_path: Path, out: Path) -> dict:
    import bpy

    spec = validate_spec.load(spec_path)
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.dither_intensity = 0.0
    scene.render.resolution_x = scene.render.resolution_y = 8
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    camera_data = bpy.data.cameras.new("c")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1.0
    camera = bpy.data.objects.new("c", camera_data)
    camera.location = (0, 0, 2)
    scene.collection.objects.link(camera)
    scene.camera = camera
    mesh = bpy.data.meshes.new("patch")
    mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new("emit")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.remove(nodes["Principled BSDF"])
    emission = nodes.new("ShaderNodeEmission")
    mat.node_tree.links.new(emission.outputs[0], nodes["Material Output"].inputs["Surface"])
    mesh.materials.append(mat)
    scene.collection.objects.link(bpy.data.objects.new("patch", mesh))
    scratch = out.with_name(out.stem + "-patch.png")
    scene.render.filepath = str(scratch)
    rows = []
    for colour in spec["palette"]["colours"]:
        intended = artcolor.parse_hex(colour["hex"])
        emission.inputs["Color"].default_value = (*artcolor.linear(intended), 1.0)
        row = {"id": colour["id"], "intended": colour["hex"].upper(), "results": {}}
        for transform in TRANSFORMS:
            scene.view_settings.view_transform = transform
            scene.view_settings.look = "None"
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(str(scratch), check_existing=False)
            pixel = tuple(image.pixels[:3])
            bpy.data.images.remove(image)
            row["results"][transform] = {"hex": artcolor.to_hex(pixel),
                                         "delta_eok": round(artcolor.delta_eok(intended, pixel), 4)}
        rows.append(row)
    scratch.unlink()
    data = {"blender": bpy.app.version_string, "colours": rows}
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="view_drift_blender.py", description="Measure palette drift through Blender view transforms (run inside Blender).")
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="JSON report")
    args = parser.parse_args(argv)
    try:
        import bpy  # noqa: F401
    except ImportError:
        print("error: run inside Blender: blender -b -t 4 --python-exit-code 1 --python view_drift_blender.py -- ...",
              file=sys.stderr)
        return 2
    for row in measure(args.spec, args.out)["colours"]:
        print(row["id"], row["intended"],
              "  ".join(f"{k}: {v['hex']} dE {v['delta_eok']:.3f}" for k, v in row["results"].items()))
    return 0


if __name__ == "__main__":
    code = main()
    if code:
        sys.exit(code)
