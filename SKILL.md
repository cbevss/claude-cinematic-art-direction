---
name: cinematic-art-direction
description: "Turns a brief into a look bible and a validated art-direction spec: palette with roles and contrast checks, lighting mood, lens and composition language, materials, texture and reference analysis. Use before rendering, or when a film looks generic, inconsistent or muddy, colours clash, or moodboards need structure. Not for shot planning (cinematic-storyboarding), brand rules (brand-identity-consistency) or grading (cinematic-colour-grading)."
license: MIT
compatibility: "Guidance needs nothing. Scripts need Python 3.10+, with NumPy and Pillow 10.1+ for image tools. The two Blender scripts need Blender 5.x (tested 5.3.1)."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: direction
---

# Cinematic Art Direction

Decide what a film looks like before anything is rendered, write it down as numbers that other work can obey, then prove it on one frame. The deliverables are a spec (`art-direction.json`), a look bible built from it, and a style frame that has been measured against it.

The core principle: **every adjective needs a consequence**. "Warm and tactile" is not art direction until it says a key colour temperature, a contrast in stops, a roughness range and something that is forbidden.

## Settle first

Inspect the project: existing brand colours and fonts, product CAD or photography, previous films, delivery sizes, the renderer and its view transform, any spec file already present.

Ask only what changes the look, at most these:

1. What must the viewer believe about the product after watching? (one sentence)
2. Where does it play, and next to what? (feed, broadcast, keynote screen, store display)
3. Which colours, type or marks are fixed, and what must it never resemble?
4. Who approves, and do they need one direction or two to choose between?

If the answers are unavailable, state the assumption in `project` or `concept` and continue. Start from `templates/brief.md`.

## Choose the approach

| Need | Use | Avoid |
|---|---|---|
| Colours from supplied references | `extract_palette.py`, then assign roles by hand | Shipping raw k-means output as the palette |
| Palette from nothing | Value structure first, one hue family, one accent | Picking five attractive swatches of similar lightness |
| Brand already fixed | Brand colours as accent or primary; art direction builds the neutrals around them | Recolouring the brand to suit the mood |
| Client cannot describe a look | Two specs that differ in key and value structure, one frame each | Two palettes of the same lighting |
| On-screen text | WCAG contrast pairs, checked on the frame behind the text | Judging legibility by eye on a calibrated monitor |
| Flat brand colour must match exactly | Composite it after the view transform, or render with Standard | Typing the hex into an emission shader under AgX |

## Workflow

1. **Brief.** Fill `templates/brief.md`. Exit: one-sentence idea, 3 to 5 adjectives, at least 3 "never" items.
2. **References.** Collect 4 to 12, each for one property (light direction, material, colour relationship, framing). Record take, reject and rights. Build the sheet with `contact_sheet.py`. Exit: no reference without all three notes.
3. **Value structure.** Decide key style and which things are darkest, lightest and in between, before hue. Exit: the subject separates from the background in greyscale (`tonal` pair).
4. **Palette.** Five or six colours with roles and frame shares summing to 1. Declare the pairs that must work. Exit: `validate_spec.py` passes with no errors.
5. **Light.** Key direction, softness, colour temperature, lit-to-shadow contrast in stops, exposure relative to middle grey. Exit: a motivation is written for the key.
6. **Lens and composition.** One or two focal lengths with jobs, camera height, composition and movement rules. Check distances with `lenses.py`. Exit: the camera distance fits the set.
7. **Materials, texture, motion, grade.** Base colour, metallic, roughness range, surface detail; grain, bloom, halation, vignette; easing character and shutter; view transform. Exit: every material names a palette colour.
8. **Prove it.** Render one style frame (`styleframe_blender.py`, or the project's own scene) and measure it with `frame_stats.py --spec`. Fix the scene or the spec until they agree, and record which changed.
9. **Publish.** `build_lookbook.py`, then `export_spec.py` for the consumers. Exit: approval recorded; later changes bump the spec under version control.

## Rules and reasons

- **Value before hue.** A frame that fails in greyscale fails in colour: lightness carries form and hierarchy, and it survives colour-vision deficiency and poor screens.
- **Frame share is part of a colour.** A palette without shares lets the accent become the background. Accents above about 20% of the frame stop reading as accents.
- **One accent.** Two saturated notes compete for the first fixation. A second needs its own job.
- **Temperature contrast comes from the difference between key and fill**, not from either alone. 3800 K against 6500 K is visible and believable; a saturated orange and teal pair is a grade, and reads as one.
- **Specify contrast in stops, meter it, do not type light powers.** Wattage depends on distance and size; a ratio is portable between scenes and renderers.
- **Perspective comes from camera distance, not focal length.** Choose the distance for the perspective you want, then the lens that frames it. Long lenses for product truth (80 to 120 mm on a 36 mm sensor) keep verticals and proportions calm.
- **The view transform is part of the palette.** Measured on Blender 5.3.1, an emission of `#F3EBDD` leaves AgX as `#C1BEB9`. Decide the transform before approving colours, and measure with `view_drift_blender.py`.
- **WCAG ratios are a floor for text, not a taste metric.** They say nothing about two surfaces in a lit scene; use the `tonal` pair for that.
- **A "distinct" colour code needs a second cue** (shape, label, position) even when it passes simulation.
- **Every reference has a "do not copy" line.** Without it a moodboard becomes a plagiarism brief.
- **Harmony labels describe; they do not approve.** Research supports similar hues reading as harmonious, but preference also depends on lightness contrast and on the colours themselves.

## Failure, cause, fix

| Failure | Cause | Fix |
|---|---|---|
| Everything reads as mid-grey mush | Palette chosen by hue; lightness bunched | Spread lightness; add a `tonal` pair of 0.3 or more |
| Low-key spec renders mid-key | Large lit surfaces (table, sweep) take the frame | Darken or unlight the surface; do not lower exposure on the subject |
| Palette matches in the bible, not in the render | View transform and lighting | Measure drift; approve the rendered frame, keep hex for graphics |
| Looks like every other product film | Adjectives with no consequences; category references only | Write the "never" list; take one reference from outside the category |
| Extracted palette loses the small accent | Clustering favours area | `--chroma-weight 3`, or add the accent by hand with its true share |
| Metal looks like plastic | Base colour too dark or roughness too high | Metals: bright base colour, metallic 1, something to reflect |
| Lens language ignored downstream | Given as mm with no framing or distance | State frame width at subject and camera height |
| Two directions look the same | Only hue changed | Change key style, value structure or lens |

## Acceptance criteria

- `validate_spec.py --strict` exits 0.
- Text pairs at 4.5:1 or more (3:1 for large text: at least 18 pt, or 14 pt bold); meaningful graphics at 3:1.
- Palette shares total 1.00; accent share 0.2 or less.
- A style frame exists; `frame_stats.py --spec` reports the intended key, under 1% clipped pixels, and every "look again" line is either fixed or explained.
- Every reference has take, reject and rights.
- A reader of the bible alone can answer: where the key comes from, which lens shoots the hero, what the accent is used for, what is forbidden.

## Scripts

Image tools need NumPy and Pillow. Every script has `--help`.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/validate_spec.py" art-direction.json --strict
python "${CLAUDE_SKILL_DIR}/scripts/artcolor.py" "#C9A266" "#1B1A19" "#D9CBB5"
python "${CLAUDE_SKILL_DIR}/scripts/extract_palette.py" refs/a.png refs/b.png --chroma-weight 3 --json palette.json --swatch swatch.png
python "${CLAUDE_SKILL_DIR}/scripts/contact_sheet.py" refs/manifest.csv --out moodboard.png --columns 2
python "${CLAUDE_SKILL_DIR}/scripts/lenses.py" 50 85 105 --width 0.8 --f-stop 4
python "${CLAUDE_SKILL_DIR}/scripts/build_lookbook.py" art-direction.json --out lookbook
python "${CLAUDE_SKILL_DIR}/scripts/frame_stats.py" styleframe.png --spec art-direction.json
python "${CLAUDE_SKILL_DIR}/scripts/export_spec.py" art-direction.json --format linear --out look.linear.json
blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/styleframe_blender.py" -- --spec art-direction.json --out styleframe.png
blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/view_drift_blender.py" -- --spec art-direction.json --out drift.json
python "${CLAUDE_SKILL_DIR}/scripts/drift_sheet.py" drift.json --out drift.png
```

`styleframe_blender.py` uses its own vessel, about 0.4 m wide, as the subject; the first three `materials` become its body, base and trim, in that order. For a vertical master add `--width 540 --height 960`; `--lens` picks a lens and `--frame-width` (default 0.78 m) sets the framing. It tests the look, not the product; for the real product, apply the exported values in the project's scene.

## Read when

| File | Open it when |
|---|---|
| `references/fundamentals.md` | Choosing numbers: contrast, Oklab, stops, colour temperature, lens, materials |
| `references/workflows.md` | Running a brief end to end, analysing references, presenting two directions, handing off |
| `references/spec-format.md` | Writing or consuming the spec; field meanings and units |
| `references/advanced-techniques.md` | View transforms, metering, value design, multi-format and campaign looks |
| `references/quality-control.md` | Before asking for approval |
| `references/troubleshooting.md` | A script fails or a frame disagrees with the bible |
| `references/compatibility.md` | Versions and what was actually tested |
| `references/sources.md` | Checking where a number comes from |
| `templates/art-direction.example.json` | Starting a low-key spec; `art-direction.high-key.json` for a high-key one |
| `templates/art-direction.schema.json` | Validating a spec in another tool |
| `templates/brief.md`, `templates/moodboard-manifest.csv` | Collecting the brief and the references |
| `examples/basic/`, `examples/intermediate/`, `examples/advanced/` | Palette from references; brief to bible; bible proven in Blender |

## Related skills

If a neighbour is not installed, say where the boundary is and carry on with the basics.

- `creative-video-director`: the concept and treatment this look serves.
- `cinematic-storyboarding`: shot list and timing; receives lens and composition rules.
- `cinematic-lighting`: builds the real light rig from the `lighting` block.
- `photorealistic-materials`: builds shaders from the `materials` block.
- `cinematic-colour-grading`: owns the technical grade, ACES, LUTs and scopes.
- `brand-identity-consistency`: enforces existing brand rules across films.
- `premium-design-critique`: scores finished work.
