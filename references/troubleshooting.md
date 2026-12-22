# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `error: numpy is not installed` | image tools need it | `python -m pip install numpy pillow` |
| `load_default() got an unexpected keyword argument 'size'` | Pillow older than 10.1 | upgrade Pillow |
| A colour is missing from the command line | `#` starts a comment in shells | quote hex values: `"#C9A266"` |
| `spec: unknown field 'x'` | typo or a private extension | rename it; the schema is closed on purpose |
| `shares add up to 0.96` | rounding or a colour added without rebalancing | make `share` values total 1 |
| Palette has near-duplicate greys | grain and gradients in the reference | raise `--merge` to 0.05 or lower `--k` |
| Small accent absent | little area | `--chroma-weight 3`, or add by hand |
| Palette differs between machines | different NumPy or Pillow version, or different input files | pin versions; commit the chosen palette, not only the command |
| `frame_stats` shares look wrong for greys and whites | matching weights lightness at one quarter, so neutrals are confused with each other | trust shares only for chromatic colours |
| Meter or render raises `ZeroDivisionError` | a light's reading is zero: it is behind the card or blocked | check azimuth and elevation in the spec |
| `mode I;16 is not 8-bit` | 16-bit greyscale or float reference | export an 8-bit sRGB PNG; the image tools do not tone-map |
| `page ... runs off the bottom` | long text in the spec | shorten the field; `look-bible.md` always holds the full text |
| `frame_stats` ignores black areas at the frame edge | without `--spec` it trims letterbox bars | pass `--keep-bars`; with `--spec` edges are always counted |
| Frame much warmer or cooler than expected | colour temperatures are absolute in Blender; 6500 K is close to neutral | change `cct_k`, not light colour |
| Python error but Blender exits 0 | missing `--python-exit-code 1` | add it before `--python` |
| `run inside Blender` message | script started with system Python | use the `blender -b ... -- ` form |
| `DeprecationWarning: use_nodes` on Blender 5.3 | the property is scheduled for removal in 6.0 | harmless today |
