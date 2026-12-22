# Quality control

Sign off in this order. A later list cannot rescue an earlier failure.

## Concept

- [ ] The single-minded idea is one sentence with no "and".
- [ ] 3 to 5 adjectives, each with a consequence in light, colour, lens or material.
- [ ] 3 or more "never" items, specific enough to reject a frame.

## Spec

- [ ] `validate_spec.py --strict` exits 0.
- [ ] Palette of 3 to 7 working colours; shares total 1.00 within 0.01.
- [ ] One accent with a stated job, share 0.2 or less.
- [ ] Text pairs 4.5:1 or more (7:1 for text on screen under 3 s, a rule of this skill); graphics 3:1.
- [ ] Subject against ground: `tonal` difference 0.2 or more.
- [ ] Colour-coded meaning passes `distinct` and has a second cue.
- [ ] Lit-to-shadow stops, exposure, key motivation written.
- [ ] One or two lenses, each with a job; camera height stated.
- [ ] Every material names a palette colour and a surface detail.
- [ ] View transform and look chosen.

## Style frame

- [ ] Key measured matches `key_style`.
- [ ] Clipped pixels under 1% (deliberate sources excepted); crushed under 5%.
- [ ] Accent-like pixels 0.2 of the frame or less (meaningful only for chromatic accents).
- [ ] Silhouette reads at 160 px wide and in greyscale.
- [ ] Perspective: verticals calm, no stretched near parts unless intended.
- [ ] Depth of field keeps the named features sharp.
- [ ] Nothing on the "never" list is present.
- [ ] Safe areas clear for titles (3.5% action, 5% graphics for 16:9).

## Bible and handoff

- [ ] Every page is generated from the current spec (rebuild after any edit).
- [ ] Every reference has take, reject, rights; no unlicensed image leaves the team.
- [ ] Exports regenerated; consumers told the version.
- [ ] Approval recorded with a name and date in the project's own records.
