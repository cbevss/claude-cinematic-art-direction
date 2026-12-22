# Fundamentals

## Colour: the three quantities to control

| Quantity | Measure | Used for |
|---|---|---|
| Lightness | Oklab L, 0 to 1 | Value structure, separation, key |
| Chroma | Oklch C (roughly 0 to 0.37 in sRGB) | Where attention goes; how loud |
| Hue | Oklch h, degrees | Families and temperature |

Oklab (Ottosson, 2020; the basis of CSS `oklab()` and `oklch()`) is used because equal steps look roughly equal and hue stays put when lightness changes. Hue angles are not those of a painter's wheel: red is near 29, yellow near 110, green near 142, blue near 264. "Complementary" in Oklch is therefore not the RYB pairing learned at art school.

Practical chroma bands for art direction (studio convention, not a standard): neutrals below 0.02, tinted neutrals 0.02 to 0.06, colours 0.06 to 0.15, signal colours above 0.15.

### WCAG contrast

For 8-bit sRGB, with each channel divided by 255:

```
linear(c) = c / 12.92                      if c <= 0.04045
            ((c + 0.055) / 1.055) ^ 2.4    otherwise
L = 0.2126 R + 0.7152 G + 0.0722 B
ratio = (L_lighter + 0.05) / (L_darker + 0.05)        1 to 21
```

| Requirement (WCAG 2.2) | Minimum |
|---|---|
| Text (1.4.3, AA) | 4.5:1 |
| Large text: at least 18 pt (24 CSS px), or 14 pt bold (about 18.7 CSS px) | 3:1 |
| Text (1.4.6, AAA) | 7:1, large 4.5:1 |
| Graphics needed to understand the content (1.4.11, AA) | 3:1 |

These were written for web content. For titles in film they are a sound floor, not a guarantee: motion blur, compression, thin weights and short screen time all cost legibility, so aim for 7:1 on anything read once.

**Why there is no APCA here.** APCA is a perceptual contrast method with a licence that limits the published code to web content, asks for a signed licence for most commercial use and ties the name to exact conformance. It is not part of WCAG 2.2. This skill therefore does not ship it. For tonal separation between surfaces the tools use the plain difference in Oklab L, which is an art-direction heuristic and not an accessibility measure.

### Separation thresholds used by the validator

| Pair `use` | Metric | Default minimum | Origin |
|---|---|---|---|
| `text` | WCAG ratio | 4.5 | standard |
| `large-text`, `graphic` | WCAG ratio | 3.0 | standard |
| `tonal` | difference in Oklab L | 0.2 | heuristic of this skill |
| `distinct` | smallest deltaEOK, normal and simulated | 0.1 | heuristic of this skill |

Colour-vision simulation uses the Machado, Oliveira and Fernandes (2009) matrices at severity 1.0, applied to linear RGB. The authors treat the tritan case as an approximation.

### What harmony research supports

Schloss and Palmer (2011) separated three judgments that older colour theory mixed: preference for a pair, its harmony, and preference for a figure colour on its ground. Harmony and pair preference rose with hue similarity; preference also depended on how much people liked each colour and on lightness contrast; figure preference rose with hue contrast against the ground. For art direction: build grounds and surfaces from one hue family, then give the thing you want seen a contrasting hue and lightness.

## Light

**Contrast ratio** here means lit side to shadow side, `(key + fill) : fill`, which is `2 ^ stops`.

| Stops | Ratio | Reads as |
|---|---|---|
| 0.5 to 1 | 1.4:1 to 2:1 | open, high-key, beauty, friendly |
| 1.5 | 2.8:1 | gentle shape |
| 2 | 4:1 | defined, premium, serious |
| 3 | 8:1 | dramatic, low-key |
| 4 and more | 16:1 and more | shadow detail gone unless the surface is bright |

Labels for particular ratios vary between textbooks; give the number.

**Key style** (exposure distribution) is not the same as contrast. A high-contrast frame can be high-key. `frame_stats.py` labels key from median Oklab L: below 0.4 low, above 0.7 high. These cut points are this skill's convention.

**Softness** is the angular size of the source seen from the subject: a 0.6 m disc at 2.2 m subtends about 16 degrees, a 2 m disc about 49, a 0.08 m disc about 2.

**Colour temperature** guide: candle 1900 K, tungsten 2700 to 3200 K, low sun 3500 to 4500 K, daylight 5500 to 6500 K, open shade and overcast 6500 to 8000 K. Differences read more clearly in mireds (`1e6 / K`): 3800 to 6500 K is 109 mired, an obvious warm-against-cool; 5600 to 6500 K is 25 mired, barely there.

## Lens

```
angle of view = 2 atan(sensor / (2 f))          rectilinear, focused far
distance      = frame_width * f / sensor        distance much larger than f
H             = f^2 / (N c) + f                 hyperfocal
near          = s (H - f) / (H + s - 2 f)
far           = s (H - f) / (H - s)             infinite when s >= H
```

On a 36 mm wide sensor with a circle of confusion c of 0.030 mm:

| Focal length | Horizontal angle | Job in product and brand film |
|---|---|---|
| 24 mm | 73.7 | environment, scale, deliberate distortion |
| 35 mm | 54.4 | product in its room, a person using it |
| 50 mm | 39.6 | neutral viewpoint |
| 85 mm | 23.9 | hero portrait, calm proportions |
| 105 mm | 19.5 | detail, texture, compressed layers |

At product scale depth of field is thin even at f/4: a 0.6 m wide frame at 85 mm has about 6 cm in focus. Decide what must be sharp, then the f-stop.

## Materials

The spec records base colour, metallic, a roughness range, IOR, coat and a sentence about surface.

| Surface | Metallic | Roughness (starting range) | Note |
|---|---|---|---|
| Gloss plastic, lacquer | 0 | 0.05 to 0.2 | reflections are the look |
| Satin glaze, painted metal | 0 | 0.25 to 0.45 | broad soft highlight |
| Unglazed clay, paper, fabric | 0 | 0.65 to 0.95 | shape comes from light direction |
| Brushed metal | 1 | 0.25 to 0.45 | anisotropy sells it |
| Polished metal | 1 | 0.02 to 0.15 | needs something to reflect |

Roughness ranges are starting points from practice. Base colour has physical limits: Filament lists 10 to 240 (sRGB) for non-metals and 170 to 255 for metals; Adobe's PBR guide advises 30 to 50 as the dark floor, 240 as the ceiling and about 180 to 255 for metals. The validator warns outside 30 to 240 for non-metals and below 170 for metals.

## Texture, motion and finish

| Element | Decide | Typical restraint |
|---|---|---|
| Grain | size and where it shows | visible in shadows, not on text |
| Bloom | which sources | speculars and practicals only |
| Halation | yes or no | a period device; off by default |
| Vignette | strength in stops | under 0.5 stop |
| Shutter | degrees | 180 is the film norm: exposure = angle / 360 / fps |
| Move | seconds and easing | slower reads as heavier and more expensive |

## Safe areas

For 16:9 television (EBU R 95) keep essential action inside 3.5% and graphics inside 5% on every edge. Vertical platforms cover parts of the frame with their own interface; that belongs to `multi-aspect-ratio-production`.
