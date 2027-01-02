"""Re-derive the processed pictures in src/ from their originals in originals/, with the same steps
and numbers used when the share image was made. make.py reads only src/; run this to redo a
derived picture from its original.

    uv run --with pillow python derive.py OUTDIR [name ...]

Writes into OUTDIR (give src to replace the pictures in place). With names, only those are made.
copyright.png also needs Google Chrome (it is rendered by the browser from copyright.html).
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

HERE = Path(__file__).parent
ORIG = HERE / "originals"


def trim(im):
    """As ImageMagick's -trim on a transparent picture: crop away the fully transparent border."""
    return im.crop(ImageChops.difference(im, Image.new("RGBA", im.size, (0, 0, 0, 0))).getbbox())


def apple():
    return trim(Image.open(ORIG / "apple-rainbow.png").convert("RGBA"))


def tremens_logo():
    return trim(Image.open(ORIG / "tremens-logo.png").convert("RGBA"))


def jumbo():
    im = Image.open(ORIG / "jumbo.png").convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())


def ohio():
    """The buckeyes: a crop of the screenshot (1340x980 from 30,20)."""
    return Image.open(ORIG / "ohio-screenshot.png").convert("RGB").crop((30, 20, 30 + 1340, 20 + 980))


def ii():
    """The Apple ][ brackets: the dark pixels of the drawing, in black, the pink left out."""
    im = Image.open(ORIG / "ii.png").convert("RGBA")
    px = im.load()
    a = Image.new("L", im.size, 0)
    ap = a.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, al = px[x, y]
            if al > 0 and max(r, g, b) < 110:
                ap[x, y] = 255
    a = a.crop(a.getbbox())
    out = Image.new("RGBA", a.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", a.size, (0, 0, 0, 255)), (0, 0), a)
    return out


def ii_plus(g=None):
    """][ and a + drawn in the brackets' stroke widths: upright 42 wide, crossbar 35 thick, 112
    across, 2px from the ]. The canvas is as wide as with a 10px gap, so the layout kept its scale."""
    g = g or ii()
    W, H = g.size
    plus, gap = 112, 2
    out = Image.new("RGBA", (W + 4 + 10 + plus, H), (0, 0, 0, 0))
    out.paste(g, (0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle((W, 0, W + 3, 34), fill=(0, 0, 0, 255))            # the [ arms, as long as the ] arms
    d.rectangle((W, H - 36, W + 3, H - 1), fill=(0, 0, 0, 255))
    x0, cy = W + 4 + gap, H // 2
    d.rectangle((x0, cy - 17, x0 + plus - 1, cy + 17), fill=(0, 0, 0, 255))
    d.rectangle((x0 + plus // 2 - 21, cy - plus // 2, x0 + plus // 2 + 20, cy + plus // 2 - 1), fill=(0, 0, 0, 255))
    return out


def germany_mj():
    """The Midjourney picture recoloured band by band to the German flag: black dimmed to greys,
    red and gold by colorize. The band edges are found where the rows' average colour jumps most."""
    im = Image.open(ORIG / "germany-mj.png").convert("RGB")
    W, H = im.size
    rows = [im.crop((0, y, W, y + 1)).resize((1, 1), Image.BOX).getpixel((0, 0)) for y in range(H)]

    def jump(y):
        return sum(abs(a - b) for a, b in zip(rows[y - 1], rows[y + 1]))
    e1 = max(range(H // 3 - 40, H // 3 + 40), key=jump)              # 330
    e2 = max(range(2 * H // 3 - 40, 2 * H // 3 + 40), key=jump)      # 673

    def tone(band, dark, mid, light):
        return ImageOps.colorize(band.convert("L"), black=dark, white=light, mid=mid)
    out = Image.new("RGB", (W, H))
    out.paste(tone(im.crop((0, 0, W, e1)), (0, 0, 0), (25, 25, 25), (120, 120, 120)), (0, 0))
    out.paste(tone(im.crop((0, e1, W, e2)), (70, 0, 0), (221, 0, 0), (255, 150, 140)), (0, e1))
    out.paste(tone(im.crop((0, e2, W, H)), (90, 60, 0), (255, 206, 0), (255, 240, 170)), (0, e2))
    return out


def sloth():
    """The sloth cut from its flat background (the colour at the top right corner): transparent
    within 40 of it, opaque beyond 80, a ramp between, median-smoothed, cropped."""
    im = Image.open(ORIG / "sloth.png").convert("RGB")
    px = im.load()
    a = Image.new("L", im.size, 255)
    ap = a.load()
    bg = px[im.width - 10, 10]
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            d = abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])
            ap[x, y] = 0 if d < 40 else (255 if d > 80 else int((d - 40) * 255 / 40))
    a = a.filter(ImageFilter.MedianFilter(3))
    out = im.convert("RGBA")
    out.putalpha(a)
    return out.crop(a.getbbox())


def sloth_ext(im=None):
    """The sloth's branch extended 800px at each end, so it can reach Costa Rica's border: the
    first 24 columns repeated up and left, a 24-column slice near the end repeated down and right."""
    im = im or sloth()
    W, H = im.size
    E, R = 800, 800
    out = Image.new("RGBA", (W + E + R, H + E + R), (0, 0, 0, 0))
    patch = im.crop((0, 0, 24, 440))
    k = 1
    while k * 24 <= E + 24:
        out.alpha_composite(patch, (E - k * 24, max(0, E - k * 23)))
        k += 1
    x0 = W - 65
    patch = im.crop((x0, 840, x0 + 24, H))
    k = 1
    while k * 24 <= R + 65:
        out.alpha_composite(patch, (E + x0 + k * 24, E + 840 + round(k * 8.2)))
        k += 1
    out.alpha_composite(im, (E, E))
    return out


def pikes_drawing():
    """The Pikes Peak drawing: its near-black strokes (below 90) in black, the grid and paper dropped."""
    im = Image.open(ORIG / "pikes-drawing.png").convert("L")
    a = im.point(lambda v: 255 if v < 90 else 0).filter(ImageFilter.MedianFilter(3))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (0, 0), a)
    return out.crop(a.getbbox())


def russian_stylized():
    """The light lettering off its dark speckled ground (alpha from brightness, 90 to 150), the
    cut-off bottom row (the last 7%) dropped. make.py recolours it blood red."""
    im = Image.open(ORIG / "russian-stylized.png").convert("RGB")
    im = im.crop((0, 0, im.width, int(im.height * 0.93)))
    a = im.convert("L").point(lambda v: 0 if v < 90 else (255 if v > 150 else int((v - 90) * 255 / 60)))
    a = a.filter(ImageFilter.MedianFilter(3))
    out = im.convert("RGBA")
    out.putalpha(a)
    return out.crop(a.getbbox())


def dragnon():
    """The Dragnon logo off its near-black ground: alpha from how green and how bright a pixel is."""
    im = Image.open(ORIG / "dragnon.png").convert("RGB")
    r, g, b = im.split()
    greenness = ImageChops.subtract(g, ImageChops.lighter(r, b))
    a = ImageChops.lighter(greenness.point(lambda v: min(255, v * 6)),
                           g.point(lambda v: 0 if v < 70 else min(255, (v - 70) * 4)))
    a = a.point(lambda v: 0 if v < 60 else v).filter(ImageFilter.MedianFilter(3))
    out = im.convert("RGBA")
    out.putalpha(a)
    return out.crop(a.point(lambda v: 255 if v > 120 else 0).getbbox())


def copyright_(outdir):
    """The copyright line, rendered by Chrome from copyright.html (TrippyPix's lit-switch CSS) at
    2x on a transparent page, cropped to the glow plus 2px. make.py halves it."""
    raw = outdir / "copyright-raw.png"
    subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
                    "--hide-scrollbars", "--default-background-color=00000000", "--force-device-scale-factor=2",
                    "--window-size=600,60", f"--screenshot={raw}", (HERE / "copyright.html").resolve().as_uri()],
                   check=True, stderr=subprocess.DEVNULL)
    im = Image.open(raw).convert("RGBA")
    raw.unlink()
    bb = im.getchannel("A").point(lambda v: 255 if v > 3 else 0).getbbox()
    return im.crop((bb[0] - 2, bb[1] - 2, bb[2] + 2, bb[3] + 2))


MAKE = {
    "apple.png": apple, "tremens-logo.png": tremens_logo, "jumbo.png": jumbo, "ohio.jpg": ohio,
    "ii.png": ii, "ii-plus.png": ii_plus, "germany-mj.png": germany_mj, "sloth.png": sloth,
    "sloth-ext.png": sloth_ext, "pikes-drawing.png": pikes_drawing, "russian-stylized.png": russian_stylized,
    "dragnon.png": dragnon, "copyright.png": copyright_,
}

if __name__ == "__main__":
    outdir = Path(sys.argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or MAKE:
        fn = MAKE[name]
        im = fn(outdir) if fn is copyright_ else fn()
        im.save(outdir / name, quality=95) if name.endswith(".jpg") else im.save(outdir / name)
        print(name, im.size)
