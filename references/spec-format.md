# Spec format

`templates/art-direction.schema.json` (JSON Schema 2020-12) is the contract; `validate_spec.py` applies it plus the cross-field rules. Unknown fields are rejected, so typos cannot pass silently. `spec_version` is `"1.0"`.

| Block | Field | Meaning and unit | Main consumer |
|---|---|---|---|
| `project` | `title`, `audience`, `single_minded_idea` | text | director, storyboard |
| | `deliverables[]` | `name`, `width`, `height`, `fps` | render, delivery |
| `concept` | `logline`, `adjectives` (3 to 5), `never` (3 or more) | the look in words | everyone |
| `palette.colours[]` | `id`, `name`, `hex`, `role`, `share`, `note` | sRGB hex; `share` is the intended fraction of frame area, 0 to 1 | all |
| `palette.pairs[]` | `fg`, `bg`, `use`, `min` | `use`: text, large-text, graphic, tonal, distinct. `min` raises a WCAG minimum but cannot lower it; for `tonal` and `distinct` it replaces the default, on the metric's own scale (`tonal` is 0 to 1) | validator |
| `lighting` | `key_style` | high-key, mid-key, low-key | lighting |
| | `contrast_stops` | lit side to shadow side, stops; ratio is `2^stops` | lighting |
| | `exposure_stops` | reading of a grey card facing the key, key plus fill, relative to 0.18 linear | lighting |
| | `key`, `fill`, `rim` (optional) | `azimuth_deg` (0 at the camera, negative camera left), `elevation_deg`, `softness`, `cct_k`, `motivation` | lighting |
| | `environment`, `shadow_detail` | text | lighting, materials |
| `camera` | `sensor_width_mm`, `lenses[]` (`id`, `focal_mm`, `f_stop`, `use`), `height`, `composition[]`, `movement[]` | | camera, storyboard |
| `materials[]` | `id`, `name`, `colour` (palette id), `metallic`, `roughness` [low, high], `ior`, `coat`, `surface` | order matters to the style frame: first is the body, second the base, third the trim. Maps to Principled BSDF Base Color, Metallic, Roughness, IOR, Coat Weight | materials |
| `texture` | `grain`, `bloom`, `halation`, `vignette` | text | compositing |
| `motion` | `character`, `easing`, `typical_move_s`, `shutter_angle_deg` | | animation |
| `grade` | `view_transform` (`Standard`, `AgX`, `Khronos PBR Neutral`, `ACES 2.0`, `ACES 1.3`, `Filmic`: Blender 5.3 names), `intent`, `protect[]` | `protect` holds palette ids; an unknown id is an error | grading |
| `references[]` | `source`, `rights`, `take`, `reject` | | approval, legal |

## Metering convention

The fill reading is taken on a card facing the camera and the key reading on a card facing the key, as with an incident meter. `styleframe_blender.py` sets `fill = lit / ratio` and `key = lit - fill`, assuming a broad fill near the lens axis also reaches the key-facing card at full strength. With a fill far off axis the delivered ratio on the object differs; meter the object if it matters.

## Linear export

`export_spec.py --format linear` writes `colours_linear_rec709`, `materials` (mean of each roughness range), `lighting`, `lit_to_shadow_ratio`, `camera` and `view_transform`. Feed the linear values to shader sockets; do not convert them again.
