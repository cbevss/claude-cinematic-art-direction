<p align="center">
  <img src="assets/banner.svg" alt="Cinematic Art Direction: Define a film's visual language before a single frame is rendered" width="100%">
</p>

# Cinematic Art Direction

> Claude can turn a brief into a look bible and a machine-readable art-direction spec, then test the look on a rendered frame before production starts.

[![Validate](https://github.com/cbevss/claude-cinematic-art-direction/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-cinematic-art-direction/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-cinematic-art-direction?sort=semver)](https://github.com/cbevss/claude-cinematic-art-direction/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

Art direction usually fails in the gap between a moodboard and a render: "warm, premium, tactile" reaches the 3D scene as whatever the person building it imagines. This skill closes the gap with numbers. Colours carry roles, frame shares and required contrast; light is a direction, a colour temperature and a contrast in stops; materials are roughness ranges tied to palette colours.

The spec is checked by a validator, printed as a bible, exported for other tools, and can be rendered and measured.

![Three rendered style frames of a fictional kettle](assets/previews/style-frames.jpg)

Rendered by `scripts/styleframe_blender.py` (Blender 5.3.1, Cycles CPU) from the two specs in `templates/`; assembled by `examples/advanced/make_previews.py`. The first pass missed its own low-key intent; `frame_stats.py` reported it and the table material was changed, with the lights untouched.

## What it does

- Extracts palettes from reference images with seeded k-means in Oklab, with optional weighting for small saturated accents.
- Checks required colour pairs: WCAG 2.2 contrast for text and graphics, lightness separation for subject and ground, and a colour-vision simulation for colour-coded meaning.
- Validates an art-direction spec against a JSON schema and cross-field rules.
- Builds a look bible (PNG pages, PDF, Markdown) and a captioned moodboard that refuses references without a rights note.
- Compares lenses at matched framing: distance, angle of view, depth of field.
- Renders a style frame in Blender with lights metered to the specified ratio, measures frames, and shows what view transforms do to the palette.
- Exports colour tokens, CSS properties and linear values for 3D scripts.

## Use cases

- A product film has a script but no agreed look, and lighting and material work is about to start.
- A client needs to choose between two directions on evidence.
- Renders look generic, muddy or unlike the approved moodboard.
- Several people or agents build shots and must agree on colour, light and lens.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-cinematic-art-direction --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-cinematic-art-direction --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-cinematic-art-direction.git ~/.claude/skills/cinematic-art-direction
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-cinematic-art-direction.git "$HOME\.claude\skills\cinematic-art-direction"`. For a single project, clone into `.claude/skills/cinematic-art-direction` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/cinematic-art-direction`.

To update: `npx skills update cinematic-art-direction --global`. To remove: `npx skills remove cinematic-art-direction --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a task is about deciding or fixing a visual language. You can also call it: `/cinematic-art-direction` followed by the task.

```text
Here is the brief for a 30 second film about a desk lamp. Write the art-direction spec and a look bible.
Pull a palette from the six stills in refs/ and tell me which colour should be the accent and why.
Our brand orange is fixed. Build the rest of the palette around it and check the title colours.
The render looks muddy and nothing like the moodboard. Work out why.
Give the client two clearly different directions for the same product, with one style frame each.
Turn refs/manifest.csv into a moodboard sheet for Thursday's review.
Export the approved spec so the Blender scene and the web end card use the same colours.
```

## Example output

The bible's palette page for the fictional Orrin kettle, produced by `scripts/build_lookbook.py` (Pillow 13.0.0):

![Palette page with roles, shares, contrast pairs and colour-vision simulation](assets/previews/lookbook-palette.png)

The light page from the same run:

![Lighting plan view with key, fill and rim](assets/previews/lookbook-lighting.png)

Moodboard from `scripts/contact_sheet.py`, using synthetic studies painted by `examples/intermediate/make_references.py`:

![Four captioned reference studies](assets/previews/moodboard.jpg)

Palette drift through Blender's view transforms, from `scripts/view_drift_blender.py` and `scripts/drift_sheet.py` (Blender 5.3.1):

![Intended colours against Standard, AgX, Khronos PBR Neutral and ACES 2.0 results](assets/previews/view-transform-drift.png)

## Compatibility

| Component | Status |
|---|---|
| Python 3.13, NumPy 2.5.5, Pillow 13.0.0 on Windows 11 | Tested |
| Blender 5.3.1, background mode, Cycles CPU | Tested |
| DTCG token and CSS export in consuming tools | Documented, not tested |
| Other Blender versions, Linux, macOS (local runs) | Conceptual |

Details are in `references/compatibility.md`.

## Requirements

To use the guidance: Claude Code. Nothing else.

To run the scripts:

- Python 3.10 or newer (tested on 3.13). `validate_spec.py`, `artcolor.py`, `lenses.py` and `export_spec.py` use the standard library only.
- NumPy and Pillow 10.1 or newer for palette extraction, frame measurement, the bible and the sheets.
- Blender 5.x for `styleframe_blender.py` and `view_drift_blender.py` (tested on 5.3.1).

## Repository structure

```text
SKILL.md                     working instructions for Claude
references/                  fundamentals, workflows, spec format, advanced, QC, troubleshooting, compatibility, sources
scripts/                     colour maths, palette, validator, bible, moodboard, lenses, frame measures, exports, Blender
templates/                   spec schema, two example specs, brief, moodboard manifest
examples/                    basic, intermediate, advanced
tests/                       pytest suite
assets/                      banner and previews
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests cover known WCAG contrast ratios, Oklab reference values, Planckian chromaticities, hue-scheme classification, the depth-of-field limits against the thin-lens blur disc, the light-power arithmetic, palette recovery and determinism, the schema (with `jsonschema` as a second opinion), every cross-field rule, ICC and EXIF handling of reference photographs, the builders and each script's `--help`.

Last local run (Windows 11, Python 3.13, NumPy 2.5.5, Pillow 13.0.0): 70 passed, 1 skipped. The skipped test needs `blender` on PATH; the same script was run separately against Blender 5.3.1 and its Standard transform returned every colour exactly. The style-frame script has no automated test beyond its arithmetic; it was run by hand for the three frames above. CI runs the validator and the tests on Ubuntu, without Blender.

## Troubleshooting

- Quote hex colours in a shell: `"#C9A266"`.
- `numpy is not installed`: `python -m pip install numpy pillow`.
- A Blender script error that still exits 0: add `--python-exit-code 1` before `--python`.
- Palette misses a small accent: `--chroma-weight 3`, or add it by hand.

More in `references/troubleshooting.md`.

## FAQ

**Does it pick the colours for me?** It measures and checks. Choosing roles is Claude's and your judgement.

**Why no APCA?** Its published code is licensed for limited uses. See `references/fundamentals.md`.

**Can it analyse a film still I did not make?** Yes, locally. Do not redistribute the image without the right to.

**Is a passing spec a good look?** No. It is a consistent one. Approval is of the style frame.

**Do I need Blender?** Only to render the bundled style frame and drift measurement.

## Known limitations

- The style frame uses one built-in vessel. It tests light, palette and material values, not your product.
- Frame measurements read the encoded image. They cannot recover lenses or lighting ratios from references.
- Palette coverage in frames cannot separate greys and whites from one another.
- The metered ratio is measured on a grey card and assumes a broad fill near the lens axis.
- Harmony labels, chroma bands and the `tonal` and `distinct` thresholds are conventions, not standards.
- The bible uses one built-in typeface and a fixed layout; long text in a spec can overflow a page (the builder warns, and the Markdown version is complete).
- Reference images must be 8-bit. Embedded ICC profiles are converted to sRGB; HDR and 16-bit greyscale files are refused.
- Text in non-Latin scripts may not render with the built-in font.

## Related skills

- [creative-video-director](https://github.com/cbevss/claude-creative-video-director): concept, treatment and pacing.
- [cinematic-storyboarding](https://github.com/cbevss/claude-cinematic-storyboarding): shot lists and timing.
- [cinematic-lighting](https://github.com/cbevss/claude-cinematic-lighting): the production light rig.
- [photorealistic-materials](https://github.com/cbevss/claude-photorealistic-materials): shader construction.
- [cinematic-colour-grading](https://github.com/cbevss/claude-cinematic-colour-grading): the technical grade and colour management.
- [brand-identity-consistency](https://github.com/cbevss/claude-brand-identity-consistency): enforcing existing brand rules.
- [premium-design-critique](https://github.com/cbevss/claude-premium-design-critique): scoring finished work.

The collection hub is [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report problems and propose changes.

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). No third-party media is bundled; previews are generated by this repository's code, with Pillow's built-in font.
