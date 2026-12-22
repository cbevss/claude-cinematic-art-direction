# Compatibility

Statuses: **Tested** (run here), **Documented, not tested**, **Conceptual**.

| Component | Version | Status |
|---|---|---|
| Python scripts | 3.13 on Windows 11 | Tested |
| Python 3.10 to 3.12 | standard library features used exist there | Conceptual |
| NumPy | 2.5.5 | Tested |
| Pillow | 13.0.0 | Tested |
| Pillow 10.1 to 12 | `ImageFont.load_default(size=)` added in 10.1 | Documented, not tested |
| jsonschema (tests only) | 4.26.0 | Tested |
| Blender scripts | 5.3.1, Cycles CPU, background mode | Tested |
| Blender 5.0 to 5.2 | same property names expected | Conceptual |
| Blender 4.x | not run; the scripts set 5.x light and shader properties that were not checked against 4.x | Conceptual |
| `ACES 1.3` and `Filmic` as the spec's view transform | 5.3.1 lists both names; no frame was rendered with them | Documented, not tested |
| AgX and Khronos PBR Neutral view transforms in other renderers | | Conceptual |
| Linux and macOS | standard library and pathlib only | Conceptual (CI runs the Python tests on Ubuntu when the repository is pushed; not run here) |
| `export_spec.py --format tokens` against a token tool | DTCG Color Module 2025.10 | Documented, not tested |
| `export_spec.py --format css` in a browser | | Documented, not tested |
| Look bible PDF | written by Pillow; file header checked, not reviewed in several viewers | Tested (creation only) |

Blender notes: light colour temperature is `Light.use_temperature` and `Light.temperature`. View transform names are exactly `Standard`, `AgX`, `Khronos PBR Neutral`, `ACES 2.0`, `ACES 1.3`, `Filmic` (read from Blender 5.3.1; earlier releases offer fewer); AgX looks are prefixed, for example `AgX - Punchy`. The scripts set `view_settings.look` to `None`.
