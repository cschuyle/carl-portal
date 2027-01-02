# Share image

The 1200×630 link-preview image (`og.png`). Everything needed to rebuild it is in this directory:
the composer, the layout, every input picture and font, the originals that pictures were derived
from, and the steps that derived them.

## Build

```sh
uv run --with pillow python make.py            # writes og.png here, and edit.html
uv run --with pillow python make.py out.png    # or anywhere
```

Only `src/` and `layout.json` are read. The result is pixel-identical to the committed `og.png`.
A few fonts come from macOS itself and are not copied here: Georgia Bold and Bold Italic
(`/System/Library/Fonts/Supplemental/`) and Menlo (`/System/Library/Fonts/Menlo.ttc`).

## Files

| Path | What it is |
|---|---|
| `make.py` | The composer. Every element, style and effect is set here. |
| `layout.json` | Positions and sizes saved from the editor (see below). Overrides `make.py`'s own placement. |
| `edit-template.html` | The drag-and-resize editor. `make.py` writes `edit.html` from it, with every layer embedded. |
| `derive.py` | Re-derives each processed picture in `src/` from its original in `originals/`. |
| `copyright.html` | The copyright line as TrippyPix styles it. `derive.py` renders it in Chrome. |
| `rovester_icon.py` | Draws `src/rovester.png`, the first hand-made Rovester icon: an earlier design, not used in the image. |
| `src/` | Every input `make.py` reads. |
| `originals/` | The pictures as received, before `derive.py` processed them. |
| `og.png` | The image as built. |

## Layout and the editor

Each element is a named layer. `layout.json` maps a layer's name to `[x, y, z, width]`:
- x and y are the top-left corner;
- z is the stacking order (higher is in front);
- width is the layer's width, and the height follows from its aspect.

A layer without an entry is placed where `make.py` puts it. Those are the Glagolitic greeting, the
Dragnon credit and logo, and the copyright.

To rearrange, open `edit.html` in a browser after a build. You can drag layers, resize them with the
corner handle or `+`/`-`, nudge them with the arrow keys, and bring them to the front or send them to
the back. Then download `layout.json`, put it here, and build again. A layer given a margin after its
layout was saved, such as an outline or a marker reaching past a border, passes `pad` to `place()`, so
its saved size and place still refer to the layer without the margin.

## Elements

### Background and globe
- The background is `(27, 27, 27)`, the globe screenshot's own background, so the globe has no edge.
- The globe is `src/globe.png`, a screenshot. It is rotated 48° so the equator runs steeply
  diagonal, then cropped to the sphere with a 12 px margin. It is 440 px high before the layout
  resizes it.

### App icons: a die's five
- The four corner icons are `src/brdzai.png`, `morsor.png`, `snooze.png` and `polyglit.png`. They
  are copied from the apps' own icons:
  - `~/Yew/brdzai/apple/App/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png`
  - `~/Yew/morsor/frontend/public/apple-touch-icon.png`
  - `~/Yew/pnit/ui/apple-touch-icon.png`
  - `~/Yew/polyglit/frontend/public/apple-touch-icon.png`
- The corner icons have rounded corners (radius 26 at 112 px). Each icon's own transparency is kept,
  which matters for Morsor.
- Rovester, `src/rovester-mj.png`, is a Midjourney picture. It is cut round along its globe's glow (a
  circle inset 4%) and sits in the middle, overlapping the four slightly.
- The Midjourney prompt that produced it:
  > A round app icon, flat vector line art in the style of a glowing green-phosphor computer
  > terminal, on a near-black background (#050A05). A large wireframe globe fills the circle. Its
  > thick outer rim glows bright neon green (#39FF6A), and the latitude and longitude grid lines are
  > thin, dim sage green (#4F7A58), with the globe tilted slightly toward the viewer. Everything has
  > a soft neon glow, like light on an old CRT screen. Across the upper half of the globe, a dashed
  > bright-green travel route links six glowing map stops. Each stop is a thin coloured ring with a
  > fuzzy halo spreading outward from the ring. At its centre is a starburst: a white-hot core with
  > uneven rays of light shooting out, like a bright light photographed through a lens. The stops
  > are blue, red, burnt orange, purple, yellow and cyan, in slightly different sizes. On the
  > globe's lower left stands the west front of a Gothic cathedral, drawn in pale stone-gold line
  > art (#E1CD8C) with a dark interior. It has two tall towers with pointed spires, pinnacles and
  > finials, narrow lancet windows, a steep central gable with a small cross on top, a round rose
  > window with radiating spokes, and a deep pointed-arch doorway. On the globe's lower right,
  > tilted a few degrees, is a small, roughly square parchment scroll in dark olive line art
  > (#8CA03C), with a rolled cylinder at the top and bottom, tiny spirals at the roll ends, and rows
  > of squiggly handwritten script. Its body is a very dark olive. Minimal, symmetrical and
  > centred, with clean lines and no text: a travel and exploration theme. --ar 1:1 --style raw

### Greetings
There are two lines above the icons and two below. Each greeting's font, colour and effects are set
in `make.py` (`font_for`, `COLOR`, and the effect tables).

| Greeting | Font (in `src/`) | Colour | Effects |
|---|---|---|---|
| Радуй се! (Old Church Slavonic, in Glagolitic) | Krčka notarska škola, 40 (a Latin-mapped Glagolitic font: typed as `Radui se!`) | the icon colours below | a gradient fill of Byzantine-icon colours (gold, red, blue, green, crimson); faux bold 0.5 px; faux italic, shear 0.2 |
| Hola! | Mayan, 40 | (196, 181, 253) | faux bold 0.33 px; a darker purple (110, 80, 190) shade blurred inward from the letters' edges (blur 1.6, strength 0.6); a crisp black 1 px outline |
| Szia! | Noto Sans Old Hungarian, 40, as Old Hungarian runes (rovás), written right to left and reversed by hand | ochre ink (204, 119, 34) | tattoo ink: bled and uneven |
| Здравствуй! | Ponomar, 44 | (252, 211, 77) | faux bold 1 px; an ochre (204, 119, 34) outline with blur 0.9 |
| Hi! | 1960s Hippie, 44 | — | the letters as a stencil over a rainbow fading left to right |
| Salut! | Chat Noir, 44 | (249, 168, 212) | a fuzzy outline in a darker shade of its colour (blur 2.2) |
| Hallo! | Plakat-Fraktur, 44 | (30, 144, 255) | a fuzzy darker outline (blur 2.2) |
| Oi! | Brazillian BBQ, 44 | (165, 180, 252) | — |

The Glagolitic gradient stops are (230,190,70), (178,34,34), (222,180,60), (38,80,160),
(245,205,90), (40,125,75), (225,185,65), (150,20,40) and (240,200,80).

Fractional faux bold draws the word at 1/width scale with a 1 px stroke in its own colour, then
shrinks it back. Fuzzy outlines dilate the letters by 1 px, blur them, boost them, and put them
behind the letters.

### Top left
- **Credit:** "Carlton Schuyler / creator of Dragnon.com, / among other things" in Pirata One (32,
  then 21 and 21), centred, with a vertical gradient from (140, 215, 125) to (35, 135, 90), the
  logo's greens.
- **Logo:** `src/dragnon.png`, 125 px high, to the right of the credit.
- **Russian lettering:** `src/russian-stylized.png`, recoloured blood red, under the credit. The
  lettering reads roughly ЕДБІВУЙ, not Здравствуй: it is decoration.

### Places: maps filled with pictures
- **Outlines:** from Natural Earth 1:50m (`src/countries.geojson`, `src/states.geojson`). Each is
  drawn with an equirectangular projection corrected by the cosine of its mean latitude, 4×
  supersampled.
- **Fill:** each outline is filled with its picture, scaled to cover the outline and centred, unless
  `FOCUS` or `FIT_HEIGHT` says otherwise.
- **Border:** a white 1 px edge (alpha 230). The tiles have 2 px of padding so straight borders keep
  their edge.

| Place | Fill | Over it |
|---|---|---|
| Oregon | `oregon.jpg`, my sunset photo, zoomed to the middle 75% of its height | — |
| Colorado | `flag_Colorado.png`, zoomed so the C (x 66–206, y 37–182 of the 330×220 flag) nearly touches the edges | `pikes-drawing.png` at 90% of the tile's width, tinted dark green (20, 90, 40), with a white glow (pad 10, blur 4), moved down 3% |
| Ohio | `ohio.jpg`, buckeyes | — |
| Massachusetts | royal blue `#4169e1` | `jumbo.png` (Tufts's Jumbo) at 40% of the tile's height, faded into the blue, with a very thin black outline, rotated 33° counter-clockwise, moved 5% right and 15% up, clipped to the outline |
| Costa Rica | `flag_Costa_Rica.png` | the sloth, `sloth-ext.png`, at 58% of the tile's width (its branch extended to reach the borders), moved 9% right and 9% up, clipped to the outline with the white edge redrawn over it |
| Belgium | `belgium-flowers.png`, the flag in flowers (Midjourney) | `tremens-logo.png` (the Delirium elephant) at 38% of the tile's width, moved 7% right and 7% up |
| Germany | `germany-mj.png`, a Midjourney picture recoloured to the flag | a map stop at Düsseldorf (51.2277° N, 6.7735° E): a near-cyan (30, 245, 215) ring with a glow, around an orange starburst (four long points, four short, thin rays past the ring), drawn at 72 px |
| Hungary | `hungary-embroidery.png`, the flag as embroidery (Midjourney), fitted to the outline's height and repeated, mirrored, across its width | the Erdős–Rényi threshold "p > ln n / n", 60% of the tile's width, in Georgia Bold and Bold Italic, yellow (255, 230, 0), with a fuzzy black outline, moved 6% left |

### Bottom right
- **Apple ][+:** `src/apple.png` (the rainbow Apple) with `src/ii-plus.png` in black across its
  middle. The ][+ is 52% of the apple's width, offset 6% right.
- **Copyright:** `src/copyright.png`, rendered in Chrome at 2× and halved, 4 px from the right
  edge and 2 px from the bottom.

## Derived pictures

`derive.py` makes each of these from its original, with the same steps and numbers as first used:

```sh
uv run --with pillow python derive.py OUTDIR [name ...]
```

All of them reproduce pixel for pixel, except `ohio.jpg`, which differs slightly through JPEG
re-encoding.

| `src/` | From `originals/` | Steps |
|---|---|---|
| `apple.png` | `apple-rainbow.png` | transparent border trimmed |
| `tremens-logo.png` | `tremens-logo.png` | transparent border trimmed |
| `jumbo.png` | `jumbo.png` | cropped to where alpha > 20 |
| `ohio.jpg` | `ohio-screenshot.png` | 1340×980 crop from (30, 20) |
| `ii.png` | `ii.png` | the dark pixels only (max channel < 110), in black; the pink dropped; cropped |
| `ii-plus.png` | (`ii.png`) | the [ arms extended to match the ], and a + in the same stroke widths (upright 42, crossbar 35, 112 across, 2 px gap) |
| `germany-mj.png` | `germany-mj.png` | each band recoloured: the black band to dim greys; red by colorize (70,0,0), (221,0,0), (255,150,140); gold by colorize (90,60,0), (255,206,0), (255,240,170). The band edges (rows 330 and 673) are found automatically. |
| `sloth.png` | `sloth.png` | cut from its flat background (the colour at the top right): a ramp 40–80, median 3, cropped |
| `sloth-ext.png` | (`sloth.png`) | the branch extended 800 px at each end by repeating 24-px slices along it |
| `pikes-drawing.png` | `pikes-drawing.png` | strokes darker than 90 kept in black; the grid and paper dropped |
| `russian-stylized.png` | `russian-stylized.png` | the bottom 7% dropped; alpha from brightness (ramp 90–150), median 3 |
| `dragnon.png` | `dragnon.png` | alpha from greenness and brightness, off the black ground |
| `copyright.png` | `copyright.html` | Chrome headless at 2× on a transparent page, cropped to the glow plus 2 px |

These are used as received: `globe.png`, `oregon.jpg`, `belgium-flowers.png`,
`hungary-embroidery.png`, `rovester-mj.png`, the app icons, and the flags
(`flag_Colorado.png`, `flag_Costa_Rica.png`, from Wikimedia Commons).

## Sources and licences

| Item | Source | Licence |
|---|---|---|
| Natural Earth outlines | github.com/nvkelso/natural-earth-vector, `geojson/ne_50m_admin_0_countries` and `ne_50m_admin_1_states_provinces` | public domain |
| Flags | Wikimedia Commons | public domain |
| Noto Sans Old Hungarian, Pirata One, Ponomar | Google Fonts (github.com/google/fonts, `ofl/`) | SIL OFL |
| Krčka notarska škola | croatianhistory.net/glagoljica | none stated |
| Chat Noir | fenotype.com (the downloaded copy says "All rights reserved") | free, per its author |
| 1960s Hippie, Mayan (Karla Vazquez), Plakat-Fraktur, Brazillian BBQ | downloaded zips | free, as downloaded |
| Oregon photo, sloth | mine | mine |
| Dragnon logo, Belgium, Germany and Hungary fills, Rovester icon | Midjourney, at my prompts | mine |
| Globe, Pikes Peak drawing, Russian lettering, Apple ][ drawing, buckeyes (`ohio-screenshot.png`) | screenshots | origin not recorded |
| Delirium Tremens elephant, Tufts's Jumbo, rainbow Apple logo | downloads | origin not recorded; their owners' trademarks |
