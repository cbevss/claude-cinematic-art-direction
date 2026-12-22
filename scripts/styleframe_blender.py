#!/usr/bin/env python3
"""Render a style frame that tests an art-direction spec on a simple vessel, in Blender.

Run:  blender -b -t 4 --python-exit-code 1 --python styleframe_blender.py -- --spec look.json --out frame.png

The first three spec materials are used as primary body, secondary base and accent trim.
Light powers are not typed in: they are metered on a grey card until the scene matches the spec's
contrast and exposure, and the achieved values are written next to the frame as JSON.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artcolor  # noqa: E402
import lenses  # noqa: E402
import validate_spec  # noqa: E402

LIGHT_SIZE_M = {"hard": 0.08, "medium": 0.6, "soft": 2.0}
LIGHT_DISTANCE_M = 2.2
SUBJECT = (0.0, 0.0, 0.16)


def direction(azimuth_deg: float, elevation_deg: float):
    """Unit vector from the subject towards a light; azimuth 0 is the camera side (-Y), negative is camera left."""
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    return (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))


def light_powers(key_unit: float, fill_unit: float, rim_unit: float, ratio: float, exposure_stops: float,
                 rim_ratio: float) -> dict:
    """Watts for key, fill and rim from the reading each gives at 1 W.

    key_unit: card facing the key. fill_unit: card facing the camera under fill only.
    fill_on_key is assumed equal to the fill reading, as with a broad fill near the lens axis.
    The lit side (key + fill) is ratio times the fill and lands exposure_stops from 0.18.
    """
    lit = 0.18 * 2 ** exposure_stops
    fill_reading = lit / ratio
    return {"key": (lit - fill_reading) / key_unit, "fill": fill_reading / fill_unit,
            "rim": rim_ratio * (lit - fill_reading) / rim_unit}


def aim(obj, target) -> None:
    from mathutils import Vector
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def material(bpy, name, spec_colour, metallic, roughness, ior=1.5, coat=0.0, speckle=0.0, rings=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    base = (*artcolor.linear(artcolor.parse_hex(spec_colour)), 1.0)
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Coat Weight"].default_value = coat
    coords = nodes.new("ShaderNodeTexCoord")
    if speckle:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 260.0
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.66
        ramp.color_ramp.elements[1].position = 0.72
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        colour_a = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
        colour_b = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
        colour_a.default_value = base
        colour_b.default_value = tuple(v * (1 - speckle) for v in base[:3]) + (1.0,)
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], mix.inputs[0])
        links.new(next(s for s in mix.outputs if s.type == "RGBA"), bsdf.inputs["Base Color"])
    if rings:
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 28.0
        wave.inputs["Distortion"].default_value = 0.6
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = rings
        bump.inputs["Distance"].default_value = 0.002
        links.new(coords.outputs["Object"], wave.inputs["Vector"])
        links.new(wave.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mesh_object(bpy, name, vertices, faces, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = smooth
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def smooth_profile(points, steps: int = 8):
    """Catmull-Rom through (radius, height) points, so a lathed form has no facets."""
    p = [points[0], *points, points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            out.append(tuple(
                0.5 * (2 * p[i][k] + (p[i + 1][k] - p[i - 1][k]) * t
                       + (2 * p[i - 1][k] - 5 * p[i][k] + 4 * p[i + 1][k] - p[i + 2][k]) * t * t
                       + (3 * p[i][k] - p[i - 1][k] - 3 * p[i + 1][k] + p[i + 2][k]) * t * t * t)
                for k in (0, 1)))
    out.append(points[-1])
    return [(max(0.0, r), z) for r, z in out]


def lathe(bpy, name, profile, mat, segments=128):
    """Revolve (radius, height) points about Z."""
    vertices, faces = [], []
    for radius, z in profile:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            vertices.append((radius * math.cos(a), radius * math.sin(a), z))
    for row in range(len(profile) - 1):
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((row * segments + i, row * segments + j, (row + 1) * segments + j, (row + 1) * segments + i))
    return mesh_object(bpy, name, vertices, faces, mat)


def tube(bpy, name, points, radii, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 1.0
    curve.bevel_resolution = 8
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, co, radius in zip(spline.bezier_points, points, radii):
        point.co = co
        point.radius = radius
        point.handle_left_type = point.handle_right_type = "AUTO"
    curve.materials.append(mat)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_set(bpy, spec, table: str = "background") -> None:
    colours = {c["id"]: c["hex"] for c in spec["palette"]["colours"]}
    mats = spec["materials"]
    primary, base = mats[0], mats[min(1, len(mats) - 1)]
    accent = mats[min(2, len(mats) - 1)]

    def make(m, name, **extra):
        return material(bpy, name, colours[m["colour"]], m["metallic"], sum(m["roughness"]) / 2,
                        m.get("ior", 1.5), m.get("coat", 0.0), **extra)

    glaze, clay, metal = make(primary, "primary", speckle=0.55, rings=0.2), make(base, "secondary"), make(accent, "accent")
    background = next(c["hex"] for c in spec["palette"]["colours"] if c["role"] == "background")
    wall = material(bpy, "backdrop", background, 0.0, 0.9)

    lathe(bpy, "foot", [(0.0, 0.0), (0.082, 0.0), (0.096, 0.012), (0.108, 0.058)], clay)
    lathe(bpy, "body", smooth_profile([(0.108, 0.058), (0.122, 0.11), (0.118, 0.17), (0.096, 0.23), (0.068, 0.268),
                                       (0.060, 0.278), (0.064, 0.286), (0.058, 0.296), (0.030, 0.308),
                                       (0.0, 0.312)]), glaze)
    lathe(bpy, "band", [(0.108, 0.054), (0.1115, 0.058), (0.1115, 0.066), (0.1092, 0.069)], metal)
    lathe(bpy, "knob", [(0.010, 0.305), (0.009, 0.320), (0.022, 0.330), (0.022, 0.340), (0.0, 0.346)], metal, 64)
    tube(bpy, "handle", [(0.055, 0, 0.248), (0.175, 0, 0.255), (0.195, 0, 0.17), (0.116, 0, 0.095)],
         [0.014, 0.015, 0.014, 0.012], glaze)
    tube(bpy, "spout", [(-0.085, 0, 0.095), (-0.165, 0, 0.145), (-0.185, 0, 0.235), (-0.235, 0, 0.285)],
         [0.024, 0.017, 0.011, 0.008], glaze)

    s = 6.0
    mesh_object(bpy, "table", [(-s, -s, 0), (s, -s, 0), (s, 1.6, 0), (-s, 1.6, 0)], [(0, 1, 2, 3)],
                wall if table == "background" else clay, False)
    mesh_object(bpy, "wall", [(-s, 1.6, -0.1), (s, 1.6, -0.1), (s, 1.6, s), (-s, 1.6, s)], [(0, 1, 2, 3)], wall, False)


def make_light(bpy, name, lamp):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "DISK"
    data.size = LIGHT_SIZE_M[lamp["softness"]]
    data.use_temperature = True
    data.temperature = lamp["cct_k"]
    data.color = (1.0, 1.0, 1.0)
    data.energy = 1.0
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    d = direction(lamp["azimuth_deg"], lamp["elevation_deg"])
    obj.location = tuple(SUBJECT[i] + LIGHT_DISTANCE_M * d[i] for i in range(3))
    aim(obj, SUBJECT)
    return obj


def meter(bpy, towards, scratch: Path) -> float:
    """Linear luminance of an 18 percent diffuse card at the subject, facing `towards`, per unit albedo 0.18."""
    scene = bpy.context.scene
    mat = bpy.data.materials.new("grey-card")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.remove(nodes["Principled BSDF"])
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1)
    mat.node_tree.links.new(diffuse.outputs[0], nodes["Material Output"].inputs["Surface"])
    card = mesh_object(bpy, "card", [(-0.05, -0.05, 0), (0.05, -0.05, 0), (0.05, 0.05, 0), (-0.05, 0.05, 0)],
                       [(0, 1, 2, 3)], mat, False)
    from mathutils import Vector
    normal = Vector(towards).normalized()
    card.location = SUBJECT
    card.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
    camera_data = bpy.data.cameras.new("meter")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 0.04
    camera_data.clip_start = 0.001
    camera = bpy.data.objects.new("meter", camera_data)
    scene.collection.objects.link(camera)
    camera.location = Vector(SUBJECT) + normal * 0.05
    aim(camera, SUBJECT)
    scene.camera = camera
    r = scene.render
    r.resolution_x = r.resolution_y = 8
    r.image_settings.file_format = "OPEN_EXR"
    r.filepath = str(scratch)
    scene.cycles.samples = 64
    scene.cycles.use_denoising = False
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(scratch), check_existing=False)
    pixels = list(image.pixels)
    values = [0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2] for i in range(0, len(pixels), 4)]
    bpy.data.images.remove(image)
    bpy.data.objects.remove(card)
    bpy.data.objects.remove(camera)
    scratch.unlink()
    return sum(values) / len(values)


def calibrate(bpy, spec, scratch: Path, rim_ratio: float) -> tuple[dict, dict]:
    """Create the lights, meter each at 1 W with everything else hidden, then set powers."""
    lighting = spec["lighting"]
    lights = {n: make_light(bpy, n, lighting[n]) for n in ("key", "fill", "rim") if n in lighting}
    scene_objects = [o for o in bpy.context.scene.collection.objects if o.type != "LIGHT"]
    for obj in scene_objects:
        obj.hide_render = True
    camera_side = direction(0, lighting["fill"]["elevation_deg"])
    towards = {n: direction(lighting[n]["azimuth_deg"], lighting[n]["elevation_deg"]) for n in lights}

    def reading(name, facing):
        for other, obj in lights.items():
            obj.hide_render = other != name
        return meter(bpy, facing, scratch)

    units = {"key": reading("key", towards["key"]), "fill": reading("fill", camera_side),
             "rim": reading("rim", towards["rim"]) if "rim" in lights else 1.0}
    ratio = 2 ** lighting["contrast_stops"]
    if ratio <= 1.0:
        ratio = 1.001
    powers = light_powers(units["key"], units["fill"], units["rim"], ratio, lighting["exposure_stops"], rim_ratio)
    for name, obj in lights.items():
        obj.data.energy = powers[name]
    key = reading("key", towards["key"])
    fill = reading("fill", camera_side)
    for obj in list(lights.values()) + scene_objects:
        obj.hide_render = False
    achieved = {"lit_to_shadow": round((key + fill) / fill, 3), "target_lit_to_shadow": round(ratio, 3),
                "lit_card_stops_from_grey": round(math.log2((key + fill) / 0.18), 3),
                "target_stops": lighting["exposure_stops"]}
    return {n: round(powers[n], 3) for n in lights}, achieved


def render(spec_path: Path, out: Path, lens_id: str | None, width_m: float, elevation: float, samples: int,
           resolution: tuple[int, int], rim_ratio: float, view_transform: str | None,
           table: str = "background") -> dict:
    import bpy

    spec = validate_spec.load(spec_path)
    lens = next((x for x in spec["camera"]["lenses"] if x["id"] == lens_id), None) if lens_id else spec["camera"]["lenses"][0]
    if lens is None:
        raise ValueError(f"no lens '{lens_id}' in the spec")
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.seed = 7
    scene.world = bpy.data.worlds.new("black")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    build_set(bpy, spec, table)
    powers, achieved = calibrate(bpy, spec, out.with_name(out.stem + "-meter.exr"), rim_ratio)

    sensor = spec["camera"]["sensor_width_mm"]
    camera_data = bpy.data.cameras.new("hero")
    camera_data.sensor_width = sensor
    camera_data.sensor_fit = "HORIZONTAL"
    camera_data.lens = lens["focal_mm"]
    distance = lenses.distance_for_width(width_m, lens["focal_mm"], sensor)
    camera_data.dof.use_dof = True
    camera_data.dof.focus_distance = distance - 0.08
    camera_data.dof.aperture_fstop = lens["f_stop"]
    camera_data.shift_x = -0.13
    camera = bpy.data.objects.new("hero", camera_data)
    scene.collection.objects.link(camera)
    d = direction(0, elevation)
    camera.location = tuple(SUBJECT[i] + distance * d[i] for i in range(3))
    aim(camera, SUBJECT)
    scene.camera = camera

    transform = view_transform or spec["grade"]["view_transform"]
    scene.view_settings.view_transform = transform
    r = scene.render
    r.resolution_x, r.resolution_y = resolution
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.filepath = str(out)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    bpy.ops.render.render(write_still=True)
    record = {"blender": bpy.app.version_string, "view_transform": transform, "lens_mm": lens["focal_mm"],
              "camera_distance_m": round(distance, 3), "samples": samples, "table": table, "light_watts": powers,
              "metered": achieved}
    out.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="styleframe_blender.py", description="Render a style frame from an art-direction spec (run inside Blender).")
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="PNG to write; a JSON record is written beside it")
    parser.add_argument("--lens", help="lens id from the spec (default: the first)")
    parser.add_argument("--frame-width", type=float, default=0.78, help="frame width at the subject, metres")
    parser.add_argument("--camera-elevation", type=float, default=15.0, help="degrees above the subject")
    parser.add_argument("--rim-ratio", type=float, default=1.0, help="rim reading relative to key reading")
    parser.add_argument("--table", choices=("background", "secondary"), default="background",
                        help="what the table is made of: the background colour or the second material")
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--view-transform", choices=validate_spec.VIEW_TRANSFORMS,
                        help="override the spec, for comparison")
    args = parser.parse_args(argv)
    try:
        import bpy  # noqa: F401
    except ImportError:
        print("error: run inside Blender: blender -b -t 4 --python-exit-code 1 --python styleframe_blender.py -- ...",
              file=sys.stderr)
        return 2
    record = render(args.spec, args.out, args.lens, args.frame_width, args.camera_elevation, args.samples,
                    (args.width, args.height), args.rim_ratio, args.view_transform, args.table)
    print(json.dumps(record))
    return 0


if __name__ == "__main__":
    code = main()
    if code:
        sys.exit(code)
