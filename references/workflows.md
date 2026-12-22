# Workflows

## A. Brief to approved bible

1. Fill `templates/brief.md` with the client or from the material supplied.
2. Turn each adjective into a row before touching colour:

   | Adjective | Light | Colour | Lens and move | Material | Forbidden |
   |---|---|---|---|---|---|
   | quiet | one source, 3 stops | low chroma ground | locked or slow push | matte | orbit, strobe |

   An adjective whose row is empty is decoration; replace it.
3. Sketch the value structure as three greys: ground, subject, accent. Decide which is darkest.
4. Assign hue: one family for ground and surfaces, one accent with a named job (the control you touch, the thing that glows, the call to action).
5. Write the spec from `templates/art-direction.example.json`. Run `validate_spec.py` after each block.
6. Render the style frame, measure it, revise. Show the frame first and the bible second: approvers react to pictures, and the bible records what they approved.
7. Freeze: commit the spec, export for consumers. A change after approval is a new version with a one-line reason.

## B. Analysing references

For each image, write what it does in measurable terms, then what you take.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/frame_stats.py" refs/*.png --json refs/stats.json
python "${CLAUDE_SKILL_DIR}/scripts/extract_palette.py" refs/one.png --chroma-weight 3
```

| Read | From | Then ask |
|---|---|---|
| key | median L | is our subject meant to sit above or below this |
| p95 to p5 stops | contrast | is it the light or the objects that differ |
| warm and cool fractions | temperature design | which side is warm |
| crushed, clipped | finish | is it intentional |
| palette shares | hierarchy | how little accent does the work |

The numbers describe the encoded picture after someone's grade and compression. They do not recover the lighting ratio or the lens. Judge those by eye: shadow direction and edge hardness, reflections in eyes and glossy surfaces, the size relation between near and far objects.

Take one property from each reference. A film assembled from one reference is a copy of it. Reference images you did not make stay in the private working folder unless you hold the right to redistribute them.

## C. Two directions

Make them differ on at least two of: key style, value structure (subject lighter or darker than ground), lens distance, material emphasis. Keep the product, copy and framing fixed so the comparison is about the look. `templates/art-direction.example.json` and `art-direction.high-key.json` are such a pair; render both with the same command and put the frames side by side. Recommend one and say why in terms of the single-minded idea.

## D. Fixed brand colours

1. Put the brand colour in the palette with its true hex and role `accent` or `primary`.
2. Run `artcolor.py` against candidate grounds. Saturated mid-lightness brand colours often fail 4.5:1 for text: use them for shapes and set text in a neutral.
3. Decide how the brand colour is protected: list its id in `grade.protect`, and for flat graphics composite after the view transform.
4. Disagreements about the brand rules themselves go to `brand-identity-consistency`.

## E. Handing off

| Consumer | Give | Command |
|---|---|---|
| 3D scene (lighting, materials, camera) | linear colours, roughness, ratio, lenses | `export_spec.py --format linear` |
| Motion graphics, web | CSS custom properties | `export_spec.py --format css` |
| Design tools | DTCG colour tokens | `export_spec.py --format tokens` |
| Storyboard | `camera` and `concept.never` | the spec itself |
| Grade | `grade`, `lighting`, the approved frame | the spec and the PNG |

Consumers read the spec; they do not edit it. If a shot needs to break a rule, record the exception in the storyboard with a reason.
