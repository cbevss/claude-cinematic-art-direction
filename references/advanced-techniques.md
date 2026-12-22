# Advanced techniques

## Design with the view transform in the loop

Measured here with flat emission patches (Blender 5.3.1, look None, Cycles CPU):

| Intended | AgX gives | Khronos PBR Neutral gives | ACES 2.0 gives |
|---|---|---|---|
| `#1B1A19` | `#141312` | `#060402` | `#030302` |
| `#5A4A40` | `#56453B` | `#4A3423` | `#3D2E24` |
| `#D9CBB5` | `#B7B0A7` | `#D3C5AE` | `#A19A90` |
| `#C9A266` | `#B3976F` | `#C39A56` | `#9B7F55` |
| `#F3EBDD` | `#C1BEB9` | `#EAE3D4` | `#AEABA6` |

Standard returns every input exactly, which validates the measurement. Reading the table:

- AgX compresses highlights and lowers their chroma. It is kind to lit products and unkind to flat cream or white graphics.
- Khronos PBR Neutral stays close in mid and light colours and deepens darks noticeably. A dark ground approved as `#1B1A19` arrives nearly black.
- ACES 2.0 darkens the whole palette at the same exposure, lights and darks alike. Moving an approved look to ACES means re-exposing and re-approving, not switching a menu.
- Consequence: keep two columns in the bible where it matters, the design hex for graphics and the approved rendered value for surfaces. Composite logos and titles after the transform.
- Looks such as `AgX - Punchy` or `AgX - Medium High Contrast` change these numbers. Name the look in `grade.intent` and re-measure.

## Meter, then adjust shares

A lighting rig can hit the ratio exactly and still miss the look, because key style is mostly the area of bright and dark surfaces. The advanced example shows it: with the same lights, a clay table measures mid-key (median L 0.45) and a background-colour table measures low-key (0.31). Order of repair:

1. Change what large surfaces are made of.
2. Flag or light-link the key off them.
3. Reframe so the dark takes more area.
4. Only then change exposure, and only if the subject itself is wrong.

## Value design

- Keep a clear gap, about 0.3 or more in L, between subject and ground on the side that defines the silhouette. A low-key film may let the shadow side merge and use a rim to redraw one edge.
- Check at thumbnail size. Downscale a frame to 160 px wide: if the subject and the accent are not obvious, neither is the hierarchy.
- Reserve the highest chroma and the highest local contrast for the same place. Splitting them splits attention.

## Neutrals carry the temperature

Tint neutrals towards one side (Oklch chroma 0.005 to 0.02) so shadows and grounds belong to the light. Choose the direction from the light design: warm key with cool fill suggests warm mid-tones and slightly cool shadows. A pure grey inside a warm set reads as blue.

## Campaign and multi-format looks

- Write what is constant (palette ids, key direction, lens distance, never list) and what may vary per film (accent share, set, move).
- Vertical crops change frame shares: the ground that gave 50% quiet space in 16:9 may give 20% in 9:16. State shares per deliverable in `composition` and check each crop.
- When a second film needs a new colour, add a role; do not repurpose the accent.

## Accessibility beyond the pair check

- Do not rely on hue for states in UI shown on screen.
- Large, fast luminance changes are a safety matter, not a style: WCAG's general flash limit is three flashes in any one second (subject to area thresholds). Keep it out of the motion language.

## Using a spec in a real scene

The bundled vessel only tests the look. For the product: import its geometry, build materials from `materials`, place lights by `azimuth_deg` and `elevation_deg` about the product's centre, then meter a grey card to set powers. `styleframe_blender.py` shows each step (`make_light`, `meter`, `calibrate`) and can be read as a recipe. Temperature uses the Blender 5.x light properties `use_temperature` and `temperature`.
