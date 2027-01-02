"""Compose the 1200x630 share image: globe, four app icons, eight places filled with their flags."""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

SRC = Path(__file__).parent / "src"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "og.png"
W, H = 1200, 630
BG = (27, 27, 27)  # the globe screenshot's background, so it has no edge
SS = 4  # supersampling for smooth edges

PLACES = [  # (label, source, match key, value, flag file)
    ("Oregon", "states", "name", "Oregon", "oregon.jpg"),  # my photo, not the flag
    ("Colorado", "states", "name", "Colorado", "Colorado"),
    ("Ohio", "states", "name", "Ohio", "ohio.jpg"),  # buckeyes, not the flag
    ("Massachusetts", "states", "name", "Massachusetts", "#4169e1"),  # royal blue, with Jumbo
    ("Costa Rica", "countries", "ADMIN", "Costa Rica", "Costa_Rica"),
    ("Belgium", "countries", "ADMIN", "Belgium", "belgium-flowers.png"),  # the flag in flowers
    ("Germany", "countries", "ADMIN", "Germany", "germany-mj.png"),  # Midjourney picture, recoloured to the flag
    ("Hungary", "countries", "ADMIN", "Hungary", "hungary-embroidery.png"),  # the flag as embroidery
]


# Colorado: the C (at x 66-206, y 37-182 of the 330x220 flag) centred, nearly touching the edges.
FIT_HEIGHT = {"hungary-embroidery.png": 1.0}  # picture height as a multiple of the shape's
FOCUS = {"Colorado": (136 / 330, 109.5 / 220, 145 / 220 / 0.94), "oregon.jpg": (0.5, 0.5, 0.75)}


def feature(source, key, value):
    data = json.loads((SRC / f"{source}.geojson").read_text())
    for f in data["features"]:
        props = f["properties"]
        if props.get(key) == value and (source != "states" or props.get("admin") == "United States of America"):
            return f["geometry"]
    raise SystemExit(f"not found: {value}")


def rings(geom, min_share=0.002):
    """Outer rings only; drop specks (tiny islands) that would be noise at this size."""
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    outers = [p[0] for p in polys]

    def area(r):
        return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]))) / 2
    total = sum(area(r) for r in outers)
    return [r for r in outers if area(r) >= min_share * total]


def shape_tile(geom, flag, box):
    """The place's outline, filled with its flag, fitted into box (w, h)."""
    rs = rings(geom)
    lat0 = sum(y for r in rs for _, y in r) / sum(len(r) for r in rs)
    k = math.cos(math.radians(lat0))
    pts = [[(x * k, -y) for x, y in r] for r in rs]
    xs = [x for r in pts for x, _ in r]
    ys = [y for r in pts for _, y in r]
    bw, bh = box
    scale = min(bw / (max(xs) - min(xs)), bh / (max(ys) - min(ys)))
    P = 2  # room for the outline where the shape is straight along the tile's edge
    sw, sh = int((max(xs) - min(xs)) * scale) + 1 + 2 * P, int((max(ys) - min(ys)) * scale) + 1 + 2 * P
    mask = Image.new("L", (sw * SS, sh * SS), 0)
    d = ImageDraw.Draw(mask)
    for r in pts:
        d.polygon([(((x - min(xs)) * scale + P) * SS, ((y - min(ys)) * scale + P) * SS) for x, y in r], fill=255)
    mask = mask.resize((sw, sh), Image.LANCZOS)
    if flag.startswith("#"):  # a plain colour instead of a flag
        f = Image.new("RGBA", (sw, sh), flag)
    else:
        f = Image.open(SRC / (flag if "." in flag else f"flag_{flag}.png")).convert("RGBA")
    f = Image.alpha_composite(Image.new("RGBA", f.size, (255, 255, 255, 255)), f).convert("RGB")  # Ohio's swallowtail
    if flag in FIT_HEIGHT:  # the whole picture's height, repeated mirrored across the width
        fh = int(sh * FIT_HEIGHT[flag])
        f = f.resize((round(f.width * fh / f.height), fh), Image.LANCZOS)
        strip = Image.new("RGB", (sw + 2 * f.width, fh))
        mirrored = f.transpose(Image.FLIP_LEFT_RIGHT)
        for k in range(strip.width // f.width + 1):
            strip.paste(f if k % 2 == 0 else mirrored, (k * f.width, 0))
        x0 = (strip.width - sw) // 2
        f = strip.crop((x0, (fh - sh) // 2, x0 + sw, (fh - sh) // 2 + sh))
    elif flag in FOCUS:  # zoom in on part of the flag: its centre and height, as fractions
        fx, fy, fh = FOCUS[flag]
        ch_ = fh * f.height
        cw_ = ch_ * sw / sh
        f = f.crop((int(fx * f.width - cw_ / 2), int(fy * f.height - ch_ / 2),
                    int(fx * f.width + cw_ / 2), int(fy * f.height + ch_ / 2))).resize((sw, sh), Image.LANCZOS)
    else:
        fr = max(sw / f.width, sh / f.height)  # cover the shape, centred
        f = f.resize((math.ceil(f.width * fr), math.ceil(f.height * fr)), Image.LANCZOS)
        f = f.crop(((f.width - sw) // 2, (f.height - sh) // 2, (f.width - sw) // 2 + sw, (f.height - sh) // 2 + sh))
    tile = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    tile.paste(f, (0, 0), mask)
    edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(3)), mask.filter(ImageFilter.MinFilter(3)))
    white = Image.new("RGBA", (sw, sh), (255, 255, 255, 230))
    tile.paste(white, (0, 0), edge)
    tile.info["edge"] = edge  # to redraw the outline over anything put on top
    tile.info["at"] = lambda lon, lat: ((lon * k - min(xs)) * scale + P, (-lat - min(ys)) * scale + P)  # a place's pixel
    return tile


def rounded(img, size, radius):
    img = img.convert("RGBA").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * SS, size * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * SS - 1, size * SS - 1), radius * SS, fill=255)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), m.resize((size, size), Image.LANCZOS)))   # keep its own transparency
    return img


canvas = Image.new("RGBA", (W, H), BG + (255,))

# Every item is a layer, so the arrangement can be edited by dragging (edit.html). A layout.json
# saved from there overrides the positions worked out below, by layer name.
LAYOUT_FILE = Path(__file__).parent / "layout.json"
LAYOUT = json.loads(LAYOUT_FILE.read_text()) if LAYOUT_FILE.exists() else {}
LAYERS = []  # (name, image, (x, y)), bottom first


def place(name, im, xy, pad=0):
    """Record a layer; layout.json entries are [x, y, stacking order, width]. pad is a margin added
    around the item after its layout was saved (e.g. an outline): the saved width and position
    refer to the item without it, so it keeps its size and place."""
    z = len(LAYERS)
    if name in LAYOUT:
        x, y, z, w = LAYOUT[name]
        k = w / (im.width - 2 * pad)
        xy = (x - pad * k, y - pad * k)
        w = round(im.width * k)
        if w != im.width:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    LAYERS.append((z, name, im, (int(xy[0]), int(xy[1]))))

# Globe: rotated 48° so its equator (the ring) runs steeply diagonal, cropped to the sphere and the
# whole ring, so the equator stays in the picture.
g = Image.open(SRC / "globe.png").convert("RGBA")
g = g.rotate(48, resample=Image.BICUBIC, expand=True, fillcolor=BG + (255,))
diff = ImageChops.difference(g.convert("RGB"), Image.new("RGB", g.size, BG)).convert("L").point(lambda v: 255 if v > 24 else 0)
bx0, by0, bx1, by1 = diff.getbbox()
m = 12
g = g.crop((bx0 - m, by0 - m, bx1 + m, by1 + m))
gh = 440
g = g.resize((int(g.width * gh / g.height), gh), Image.LANCZOS)
place("globe", g, (0, H - gh - 8))

# App icons: a 2x2 grid in the middle.
icons = ["brdzai", "morsor", "snooze", "polyglit"]
isz, gap = 112, 18
ix0 = g.width + 24
iy0 = (H - (2 * isz + gap)) // 2
for i, name in enumerate(icons):
    icon = rounded(Image.open(SRC / f"{name}.png"), isz, 26)
    place(f"icon {name}", icon, (ix0 + (i % 2) * (isz + gap), iy0 + (i // 2) * (isz + gap)))

# Rovester, round (cut from its square Midjourney picture along the globe's glow), in the middle of
# the four: the five on a die.
rv = Image.open(SRC / "rovester-mj.png").convert("RGBA")
cm = Image.new("L", (rv.width * SS, rv.height * SS), 0)
ImageDraw.Draw(cm).ellipse((rv.width * SS * .04, rv.height * SS * .04, rv.width * SS * .96, rv.height * SS * .96), fill=255)
rv.putalpha(cm.resize(rv.size, Image.LANCZOS))
rv = rv.resize((isz, isz), Image.LANCZOS)
place("icon rovester", rv, (ix0 + (isz + gap) // 2, iy0 + (isz + gap) // 2))

# Greetings above and below the icons, in the languages I speak; the Russian in a Church
# Slavonic face (Ponomar).
from PIL import ImageFont  # noqa: E402
font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf", 36)
slavonic = ImageFont.truetype(str(SRC / "ponomar.ttf"), 44)
COLOR = {"Glagolitic": (191, 64, 255), "Hola!": (196, 181, 253), "Szia!": (125, 211, 252), "Здравствуй!": (252, 211, 77),
         "Hi!": (134, 239, 172), "Salut!": (249, 168, 212), "Hallo!": (30, 144, 255), "Oi!": (165, 180, 252)}
lines_above = [["Glagolitic"], ["Hola!", "Szia!"], ["Здравствуй!"]]
lines_below = [["Hi!", "Salut!"], ["Hallo!", "Oi!"]]
d = ImageDraw.Draw(canvas)
mid = ix0 + (2 * isz + gap) // 2
ci = 0


rovas = ImageFont.truetype(str(SRC / "NotoSansOldHungarian-Regular.ttf"), 40)
# Szia! in Old Hungarian rovás: capital ESZ, small I, small A. Rovás runs right to left and Pillow
# here has no bidi layout, so this is in visual order, the ! at the left where the sentence ends.
SHOWN = {"Szia!": "!\U00010CC0\U00010CD0\U00010CA5"}
# Здравствуй! again, in Glagolitic, letter for letter: capital zemlja, then dobro, ritsi, azu, vede, slovo,
# tvrido, vede, uku, and i for й (Glagolitic has no й).
# Krčka notarska škola, a medieval Croatian notary's hand. An older font: its Glagolitic letters sit on
# Latin keys (in their Croatian forms), so the word is typed in Latin below.
glagolitic = ImageFont.truetype(str(SRC / "KrckaNotarskaSkola.ttf"), 40)
chatnoir = ImageFont.truetype(str(SRC / "ChatNoir-Regular.ttf"), 44)  # French: Chat Noir
hippie = ImageFont.truetype(str(SRC / "1960sHippie.ttf"), 44)  # English: 1960s Hippie
mayan = ImageFont.truetype(str(SRC / "Mayan.ttf"), 40)  # Spanish: Mayan, by Karla Vazquez
fraktur = ImageFont.truetype(str(SRC / "Plakat-Fraktur.ttf"), 44)  # German: Plakat-Fraktur
bbq = ImageFont.truetype(str(SRC / "BrazillianBbq.ttf"), 44)  # Portuguese: Brazillian BBQ
SHOWN["Glagolitic"] = "Radui se!"  # OCS радѹи сѧ, "rejoice", in Croatian form (e for ę). Was "Zdravstvui!"  # in Unicode: "\u2C08\u2C34\u2C43\u2C30\u2C32\u2C44\u2C45\u2C32\u2C46\u2C3B!"


def font_for(w):
    if w == "Szia!":
        return rovas
    if w == "Glagolitic":
        return glagolitic
    if w == "Salut!":
        return chatnoir
    if w == "Hi!":
        return hippie
    if w == "Hola!":
        return mayan
    if w == "Hallo!":
        return fraktur
    if w == "Oi!":
        return bbq
    return slavonic if any("\u0400" <= c <= "\u04ff" for c in w) else font


RAINBOW = {"Hi!"}
BOLD = {"Здравствуй!": 1, "Glagolitic": 0.5, "Hola!": 0.33}  # neither Ponomar nor the Krčka font has a bold weight
SLANT = {"Glagolitic": 0.2}  # Glagolica Missal DB has no italic  # Ponomar has no bold weight
# Fuzzy outlines: a darker shade of the word's own colour, or a colour of its own.
OUTLINE = {"Hallo!": "dark", "Salut!": "dark", "Здравствуй!": (204, 119, 34)}  # the last ochre
OUTLINE_BLUR = {"Здравствуй!": 0.9}  # thinner and crisper than the default 2.2


def dark_outline(word, color, pad=5, shade=True, blur=2.2):
    """A fuzzy outline in color, or in a darker shade of the word's colour when given "dark"."""
    dark = tuple(int(c * .35) for c in color) if shade else tuple(color)
    out = Image.new("RGBA", (word.width + 2 * pad, word.height + 2 * pad), (0, 0, 0, 0))
    halo = Image.new("L", out.size, 0)
    halo.paste(word.getchannel("A").filter(ImageFilter.MaxFilter(3)), (pad, pad))
    halo = halo.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * 2.2)))
    out.paste(Image.new("RGBA", out.size, dark + (255,)), (0, 0), halo)
    out.alpha_composite(word, (pad, pad))
    return out
CRISP = {"Hola!"}  # a crisp, very thin black outline
INNER_SHADE = {"Hola!": ((110, 80, 190), 1.6, .6)}  # colour, blur, strength: a shade just inside the letters' edges


def inner_shade(word, colour, blur, strength):
    """A darker colour along the inside of the letters' edges, blurred inward only: nothing outside."""
    a = word.getchannel("A")
    outside = a.point(lambda v: 255 - v).filter(ImageFilter.GaussianBlur(blur))
    m = ImageChops.multiply(outside, a).point(lambda v: min(255, int(v * 2 * strength)))
    out = word.copy()
    out.paste(Image.new("RGBA", word.size, colour + (255,)), (0, 0), m)
    out.putalpha(a)
    return out


def crisp_outline(word, pad=2):
    """A sharp black line about a pixel wide round the letters, with no blur."""
    out = Image.new("RGBA", (word.width + 2 * pad, word.height + 2 * pad), (0, 0, 0, 0))
    a = Image.new("L", out.size, 0)
    a.paste(word.getchannel("A"), (pad, pad))
    ring = a.filter(ImageFilter.MaxFilter(3))
    out.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (0, 0), ring)
    out.alpha_composite(word, (pad, pad))
    return out


TATTOO = {"Szia!"}


def tattoo(word):
    """The letters as ochre tattoo ink, slightly bled and uneven, with no skin behind them."""
    pad = 4
    w, h = word.width + 2 * pad, word.height + 2 * pad
    ink = Image.new("L", (w, h), 0)
    ink.paste(word.getchannel("A"), (pad, pad))
    bleed = ink.filter(ImageFilter.GaussianBlur(1.6))
    ink = ImageChops.lighter(ink.filter(ImageFilter.GaussianBlur(0.6)), bleed.point(lambda v: int(v * .55)))
    speck = Image.effect_noise((w, h), 60).point(lambda v: 255 if v > 95 else 200)  # uneven take-up
    out = Image.new("RGBA", (w, h), (204, 119, 34, 255))  # ochre
    out.putalpha(ImageChops.multiply(ink, speck))
    return out


# Colours of Byzantine and Orthodox icons: gold leaf, cinnabar red, lapis blue, malachite green.
ICON_COLOURS = [(230, 190, 70), (178, 34, 34), (222, 180, 60), (38, 80, 160), (245, 205, 90),
                (40, 125, 75), (225, 185, 65), (150, 20, 40), (240, 200, 80)]  # gold between each colour, a touch of green
GOLD = (235, 195, 75)
# Mostly gold: the other colours only as short tints, each half mixed with gold.
GLAG_COLOURS = [GOLD, GOLD, tuple((a + b) // 2 for a, b in zip((178, 34, 34), GOLD)), GOLD, GOLD,
                tuple((a + b) // 2 for a, b in zip((38, 80, 160), GOLD)), GOLD, GOLD,
                tuple((a + b) // 2 for a, b in zip((40, 125, 75), GOLD)), GOLD, GOLD,
                tuple((a + b) // 2 for a, b in zip((150, 20, 40), GOLD)), GOLD]
GRADIENT = {"Glagolitic": ICON_COLOURS}  # GLAG_COLOURS (mostly gold) was tried and undone


def gradient_fill(word, stops):
    """The letters as a stencil over colours fading into each other left to right."""
    bands = Image.new("RGBA", word.size)
    bd = ImageDraw.Draw(bands)
    n = len(stops) - 1
    for x in range(word.width):
        t = n * x / max(1, word.width - 1)
        i = min(int(t), n - 1)
        f = t - i
        c = tuple(int(a + (b - a) * f) for a, b in zip(stops[i], stops[i + 1]))
        bd.line((x, 0, x, word.height), fill=c + (255,))
    bands.putalpha(word.getchannel("A"))
    return bands


def rainbow_fill(word):
    import colorsys
    bands = Image.new("RGBA", word.size)
    bd = ImageDraw.Draw(bands)
    for x in range(word.width):
        r, g, b = colorsys.hsv_to_rgb(0.8 * x / max(1, word.width - 1), 0.75, 1.0)  # red to violet
        bd.line((x, 0, x, word.height), fill=(int(r * 255), int(g * 255), int(b * 255), 255))
    bands.putalpha(word.getchannel("A"))
    return bands


def draw_lines(lines, top):
    global ci
    for row, words in enumerate(lines):
        text_w = sum(d.textlength(SHOWN.get(w, w), font=font_for(w)) for w in words) + 24 * (len(words) - 1)
        x = mid - text_w / 2
        for w in words:
            f_ = font_for(w)
            sw_ = BOLD.get(w, 0)  # faux bold: a stroke in the word's own colour
            ss_ = round(1 / sw_) if 0 < sw_ < 1 else 1  # a fraction of a pixel: draw at 1/sw x with 1px, then shrink
            fb_ = f_.font_variant(size=f_.size * ss_) if ss_ > 1 else f_
            swi_ = 1 if ss_ > 1 else int(sw_)
            l_, t_, r_, b_ = fb_.getbbox(SHOWN.get(w, w), stroke_width=swi_)
            word = Image.new("RGBA", (r_ - l_ + 4 * ss_, b_ - t_ + 4 * ss_), (0, 0, 0, 0))
            ImageDraw.Draw(word).text((2 * ss_ - l_, 2 * ss_ - t_), SHOWN.get(w, w), font=fb_, fill=COLOR[w],
                                      stroke_width=swi_, stroke_fill=COLOR[w])
            if ss_ > 1:
                word = word.resize((word.width // ss_, word.height // ss_), Image.LANCZOS)
                l_, t_ = l_ // ss_, t_ // ss_
            if w in RAINBOW:  # the letters as a stencil over a rainbow fading left to right
                word = rainbow_fill(word)
            if w in GRADIENT:  # the same, over fading colours of its own
                word = gradient_fill(word, GRADIENT[w])
            if w in TATTOO:
                word = tattoo(word)
            if w in SLANT:  # faux italic: shear right, the baseline fixed
                k = SLANT[w]
                extra = int(k * word.height) + 1
                word = word.transform((word.width + extra, word.height), Image.AFFINE,
                                      (1, k, -k * word.height, 0, 1, 0), resample=Image.BICUBIC)
            pad = 0
            if w in OUTLINE:
                oc = COLOR[w] if OUTLINE[w] == "dark" else OUTLINE[w]
                word, pad = dark_outline(word, oc, shade=OUTLINE[w] == "dark", blur=OUTLINE_BLUR.get(w, 2.2)), 5
            if w in INNER_SHADE:
                word = inner_shade(word, *INNER_SHADE[w])
            if w in CRISP:
                word, pad = crisp_outline(word), pad + 2
            place(f"word {w}", word, (int(x) + l_ - 2 - pad, top + row * 52 + t_ - 2 - pad), pad)
            x += d.textlength(SHOWN.get(w, w), font=font_for(w)) + 24
            ci += 1


draw_lines(lines_above, iy0 - 3 * 52 - 24)
draw_lines(lines_below, iy0 + 2 * isz + gap + 22)


# What goes on top of each place's flag.
def photo(name, w):
    im = Image.open(SRC / name).convert("RGB")
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    framed = Image.new("RGBA", (im.width + 6, im.height + 6), (255, 255, 255, 255))
    framed.paste(im, (3, 3))
    return framed


def logo(name, w):
    im = Image.open(SRC / name).convert("RGBA")
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def tinted(im, dark):
    """im with its black recoloured to dark (lighter tones shaded between dark and white), alpha kept."""
    out = ImageOps.colorize(im.convert("L"), dark, (255, 255, 255)).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def glow(im, pad=14, blur=6, color=(255, 255, 255)):
    """im with a glow (white by default) fading out around its outline."""
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    halo = Image.new("L", out.size, 0)
    halo.paste(im.getchannel("A").filter(ImageFilter.MaxFilter(5)), (pad, pad))
    halo = halo.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * 1.6)))
    out.paste(Image.new("RGBA", out.size, color + (255,)), (0, 0), halo)
    out.alpha_composite(im, (pad, pad))
    return out


def faded(name, h, outline=False):
    """An image at height h, fading out towards its edges into what's behind it; optionally with a
    very thin black outline around its silhouette (drawn at 4x and scaled down, so under a pixel)."""
    src = Image.open(SRC / name).convert("RGBA")
    pad = 2
    im = src.resize((int(src.width * h / src.height), h), Image.LANCZOS)
    fade = Image.new("L", im.size, 0)
    ImageDraw.Draw(fade).ellipse((im.width * .02, im.height * .02, im.width * .98, im.height * .98), fill=255)
    fade = fade.filter(ImageFilter.GaussianBlur(min(im.size) * .08))
    im.putalpha(ImageChops.multiply(im.getchannel("A"), fade))
    if not outline:
        return im
    big = src.resize((im.width * 4, im.height * 4), Image.LANCZOS).getchannel("A").point(lambda v: 255 if v > 128 else 0)
    big = ImageOps.expand(big, pad * 4, 0)
    ring = ImageChops.subtract(big.filter(ImageFilter.MaxFilter(5)), big)
    ring = ring.resize((im.width + 2 * pad, im.height + 2 * pad), Image.LANCZOS)
    out = Image.new("RGBA", ring.size, (0, 0, 0, 0))
    out.alpha_composite(im, (pad, pad))
    out.paste(Image.new("RGBA", ring.size, (0, 0, 0, 255)), (0, 0), ring)
    return out


def sloth(w):
    """My sloth, its branch extended 800px at each end (see sloth-ext.png); w is the width
    of the sloth without the extension. Returns the image and where its unextended corner is."""
    im = Image.open(SRC / "sloth-ext.png").convert("RGBA")
    scale = w / 1460  # the painting's own width
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    return im, (int(800 * scale), int(800 * scale))


def elephant(w):
    """The Delirium Tremens elephant."""
    im = Image.open(SRC / "tremens-logo.png").convert("RGBA")
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def formula(w):
    """Erdős–Rényi's connectivity threshold, typeset as in maths (variables italic, ln upright),
    in bold bright yellow over the embroidered flag."""
    parts = [("p", "i"), (" > ", "r"), ("ln", "r"), (" n", "i"), (" / ", "r"), ("n", "i")]
    fonts = {"i": "Georgia Bold Italic.ttf", "r": "Georgia Bold.ttf"}
    size = 22
    while True:
        fs = {k: ImageFont.truetype(f"/System/Library/Fonts/Supplemental/{v}", size) for k, v in fonts.items()}
        width = sum(d.textlength(t, font=fs[k]) for t, k in parts)
        if width <= w or size <= 10:
            break
        size -= 1
    asc, desc = fs["r"].getmetrics()
    im = Image.new("RGBA", (int(width) + 4, asc + desc), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    x = 2
    for t, k in parts:
        dd.text((x, 0), t, font=fs[k], fill=(255, 230, 0, 255))
        x += dd.textlength(t, font=fs[k])
    # a fuzzy black outline, so it reads over the embroidery
    pad = 6
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    halo = Image.new("L", out.size, 0)
    halo.paste(im.getchannel("A").filter(ImageFilter.MaxFilter(3)), (pad, pad))
    halo = halo.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: min(255, int(v * 2.2)))
    out.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (0, 0), halo)
    out.alpha_composite(im, (pad, pad))
    return out


CLIP = {"Massachusetts", "Costa Rica"}
NUDGE = {"Belgium": (0.07, -0.07), "Massachusetts": (0.09, -0.17), "Costa Rica": (0.09, -0.09), "Hungary": (-0.06, 0), "Colorado": (0, 0.03)}  # up and right

def star_mark(colour, size=72):
    """A map stop as on Rovester's icon: a ring of the colour with a glow, round an orange starburst
    (four long points, four short ones, thin rays reaching past the ring), size x size, centred."""
    SSx = 4
    Z = size * SSx
    c = Z / 2
    R = Z * .26
    ring = Image.new("L", (Z, Z), 0)
    ImageDraw.Draw(ring).ellipse((c - R, c - R, c + R, c + R), outline=255, width=int(Z * .028))
    burst = Image.new("L", (Z, Z), 0)
    bd = ImageDraw.Draw(burst)
    pts = []
    for j in range(16):   # eight points: long on the axes, short on the diagonals, narrow valleys between
        a = j * math.pi / 8
        rad = (R * .95 if j % 4 == 0 else R * .6) if j % 2 == 0 else R * .14
        pts.append((c + rad * math.sin(a), c - rad * math.cos(a)))
    bd.polygon(pts, fill=255)
    bd.ellipse((c - R * .3, c - R * .3, c + R * .3, c + R * .3), fill=255)
    for a in (0, math.pi / 2):   # the thin rays past the ring
        dx, dy = math.sin(a), math.cos(a)
        bd.line((c - dx * R * 1.55, c - dy * R * 1.55, c + dx * R * 1.55, c + dy * R * 1.55), fill=200, width=int(Z * .008) + 1)
    ring, burst = (im.resize((size, size), Image.LANCZOS) for im in (ring, burst))
    inside = Image.new("L", (size, size), 0)
    ImageDraw.Draw(inside).ellipse((size / 2 - R / SSx, size / 2 - R / SSx, size / 2 + R / SSx, size / 2 + R / SSx), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    solid = lambda col: Image.new("RGBA", (size, size), col + (255,))
    out.paste(solid(colour), (0, 0), ring.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(4)).point(lambda v: min(255, int(v * 1.5))))
    out.paste(solid(colour), (0, 0), ImageChops.multiply(inside, inside.filter(ImageFilter.GaussianBlur(0))).point(lambda v: v // 5))   # faint fill inside
    out.paste(solid((255, 170, 60)), (0, 0), burst.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: v // 2))   # the burst's own glow
    out.paste(solid(colour), (0, 0), ring)
    out.paste(solid((255, 185, 90)), (0, 0), burst)
    return out


MARKS = {"Germany": ((6.7735, 51.2277), (30, 245, 215))}  # Düsseldorf, near cyan

OVERLAYS = {
    "Colorado": lambda tw: glow(tinted(logo("pikes-drawing.png", int(tw * .9)), (20, 90, 40)), pad=10, blur=4),
    "Massachusetts": lambda tw, th: faded("jumbo.png", int(th * .4), outline=True).rotate(-97, resample=Image.BICUBIC, expand=True),  # Tufts's Jumbo
    "Belgium": lambda tw: elephant(int(tw * .38)),
    "Costa Rica": lambda tw: sloth(int(tw * .58)),
    "Hungary": lambda tw: formula(int(tw * .6)),
}

def apple2plus(h):
    """The rainbow Apple logo, height h, with the Apple ][ brackets (from the logo) and a + in the
    same stroke widths, in black across its middle."""
    im = Image.open(SRC / "apple.png").convert("RGBA")
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    t = Image.open(SRC / "ii-plus.png").convert("RGBA")
    tw = int(im.width * .52)
    t = t.resize((tw, int(t.height * tw / t.width)), Image.LANCZOS)
    im.alpha_composite(t, ((im.width - t.width) // 2 + int(im.width * .06), int(im.height * .6) - t.height // 2))
    return im


# Places: a 3x3 grid on the right (the last row has two), each outline filled with its flag.
px0 = ix0 + 2 * isz + gap + 20
cols = 3
cw, ch = (W - px0 - 12) // cols, (H - 24) // 3
for i, (label, source, key, value, flag) in enumerate(PLACES):
    tile = shape_tile(feature(source, key, value), flag, (cw - 14, ch - 14))
    if label in OVERLAYS:
        fn = OVERLAYS[label]
        o = fn(tile.width, tile.height) if fn.__code__.co_argcount == 2 else fn(tile.width)
        ex, ey = 0, 0
        if isinstance(o, tuple):  # an image that reaches beyond its nominal box, and its box's corner
            o, (ex, ey) = o
        shape_alpha = tile.getchannel("A")
        edge = tile.info["edge"]
        dx, dy = NUDGE.get(label, (0, 0))  # fractions of the tile
        ox = min(max(0, (tile.width - o.width) // 2 + int(dx * tile.width)), tile.width - o.width)
        oy = min(max(0, (tile.height - o.height) // 2 + int(dy * tile.height)), max(0, tile.height - o.height))
        if ex or ey:
            core_w, core_h = int(o.width * 1460 / 3060), int(o.height * 1144 / 2744)  # the sloth's own box
            ox = (tile.width - core_w) // 2 + int(dx * tile.width) - ex
            oy = (tile.height - core_h) // 2 + int(dy * tile.height) - ey
            layer = Image.new("RGBA", tile.size, (0, 0, 0, 0))
            layer.paste(o, (ox, oy), o)
            tile.alpha_composite(layer)
        else:
            tile.alpha_composite(o, (ox, oy))
        if label in CLIP:  # kept inside the outline
            tile.putalpha(ImageChops.multiply(tile.getchannel("A"), shape_alpha.point(lambda v: 255 if v > 200 else 0).filter(ImageFilter.MinFilter(3))))
            tile.paste(Image.new("RGBA", tile.size, (255, 255, 255, 255)), (0, 0), edge)
    mpad = 0
    if label in MARKS:  # a glowing star at a city, with room round the tile for it to reach past the border
        (lon, lat), colour = MARKS[label]
        sx, sy = tile.info["at"](lon, lat)
        mpad = 36
        big = Image.new("RGBA", (tile.width + 2 * mpad, tile.height + 2 * mpad), (0, 0, 0, 0))
        big.alpha_composite(tile, (mpad, mpad))
        big.alpha_composite(star_mark(colour), (round(sx), round(sy)))
        tile = big
    row, col = divmod(i, cols)
    left = px0
    cx = left + col * cw + (cw - tile.width) // 2
    cy = 12 + row * ch + (ch - tile.height) // 2
    place(f"place {label}", tile, (cx - mpad, cy - mpad), pad=mpad)

# Top left: my name and Dragnon, in a blackletter like the logo's (Pirata One) and its greens,
# then the Dragnon logo to its right.
def dragnon_credit():
    lines = [("Carlton Schuyler", 32), ("creator of Dragnon.com,", 21), ("among other things", 21)]
    fonts_ = [ImageFont.truetype(str(SRC / "PirataOne-Regular.ttf"), sz) for _, sz in lines]
    gap = 4
    boxes = [f_.getbbox(t) for (t, _), f_ in zip(lines, fonts_)]
    width = max(b_[2] - b_[0] for b_ in boxes) + 4
    height = sum(b_[3] - b_[1] for b_ in boxes) + gap * (len(lines) - 1) + 4
    mask = Image.new("L", (width, height), 0)
    md = ImageDraw.Draw(mask)
    y = 2
    for (t, _), f_, b_ in zip(lines, fonts_, boxes):
        tw = b_[2] - b_[0]
        md.text(((width - tw) // 2 - b_[0], y - b_[1]), t, font=f_, fill=255)
        y += b_[3] - b_[1] + gap
    fill = Image.new("RGBA", (width, height))
    fd = ImageDraw.Draw(fill)
    top, bottom = (140, 215, 125), (35, 135, 90)  # the logo's light and deep greens
    for yy in range(height):
        k = yy / max(1, height - 1)
        fd.line((0, yy, width, yy), fill=tuple(int(a_ + (b2 - a_) * k) for a_, b2 in zip(top, bottom)) + (255,))
    fill.putalpha(mask)
    return fill


cr = dragnon_credit()
dl = Image.open(SRC / "dragnon.png").convert("RGBA")
dl = dl.resize((round(dl.width * 125 / dl.height), 125), Image.LANCZOS)
place("dragnon credit", cr, (10, 6 + (125 - cr.height) // 2))
place("dragnon logo", dl, (10 + cr.width + 12, 6))

# Stylized Russian lettering (from a screenshot), top right to start with.
sr = Image.open(SRC / "russian-stylized.png").convert("RGBA")
sr = sr.resize((220, round(sr.height * 220 / sr.width)), Image.LANCZOS)
# blood red: keep the print's light-dark texture as shading, darkest ink a deep maroon
shade = sr.convert("L")
red = Image.merge("RGB", (shade.point(lambda v: int(90 + v * .55)), shade.point(lambda v: int(v * .04)),
                          shade.point(lambda v: int(v * .06)))).convert("RGBA")
red.putalpha(sr.getchannel("A"))
sr = red
place("russian lettering", sr, (900, 8))

# Bottom right: the copyright, styled as TrippyPix's equator labels are: an old terminal's pale blue,
# monospace, uppercase, letter-spaced 0.08em, glowing.
def terminal_text(text, size=14):
    f_ = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", size)
    text = text.upper()
    spacing = 0.08 * size
    width = int(sum(f_.getlength(c) for c in text) + spacing * (len(text) - 1))
    asc, desc = f_.getmetrics()
    pad = 8
    mask = Image.new("L", (width + 2 * pad, asc + desc + 2 * pad), 0)
    md = ImageDraw.Draw(mask)
    x = pad
    for c in text:
        md.text((x, pad), c, font=f_, fill=255)
        x += f_.getlength(c) + spacing
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    glow = mask.filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, int(v * 1.8)))
    out.paste(Image.new("RGBA", mask.size, (100, 149, 237, 255)), (0, 0), glow)   # #6495ed
    out.paste(Image.new("RGBA", mask.size, (169, 196, 255, 255)), (0, 0), mask)   # #a9c4ff
    return out


# Rendered by a browser (copyright.html, TrippyPix's CSS, at 2x), so it matches the app exactly.
cp = Image.open(SRC / "copyright.png").convert("RGBA")
cp = cp.resize((cp.width // 2, cp.height // 2), Image.LANCZOS)
place("copyright", cp, (W - cp.width - 4, H - cp.height - 2))

# The last cell: the Apple ][+.
a2 = apple2plus(ch - 30)
place("apple ][+", a2, (px0 + 2 * cw + (cw - a2.width) // 2, 12 + 2 * ch + (ch - a2.height) // 2))

LAYERS = [(name, im, xy) for _, name, im, xy in sorted(LAYERS, key=lambda t: t[0])]
for _, im, (x, y) in LAYERS:
    # alpha_composite needs a position on the canvas: crop off whatever is past the top or left
    cx0, cy0 = max(0, -x), max(0, -y)
    if cx0 < im.width and cy0 < im.height and x < W and y < H:
        canvas.alpha_composite(im.crop((cx0, cy0, im.width, im.height)), (x + cx0, y + cy0))
canvas.convert("RGB").save(OUT, optimize=True)
print(OUT, canvas.size)

# The drag editor: one self-contained page, the layers embedded, so it opens from disk.
import base64  # noqa: E402
import io  # noqa: E402

items = []
for name, im, (x, y) in LAYERS:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    items.append({"name": name, "x": x, "y": y, "w": im.width, "h": im.height,
                  "src": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()})
html = (Path(__file__).parent / "edit-template.html").read_text()
html = html.replace("/*ITEMS*/[]", json.dumps(items)).replace("/*W*/0", str(W)).replace("/*H*/0", str(H))
html = html.replace("/*BG*/", "rgb%s" % (BG,))
(Path(__file__).parent / "edit.html").write_text(html)
print(Path(__file__).parent / "edit.html")
