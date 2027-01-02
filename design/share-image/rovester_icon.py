"""Rovester's app icon: a glowing wireframe globe in the app's green-terminal colours, a dashed route
between four coloured stops, and a scroll wrapped around the globe's lower half."""
import math
import random
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 1024
BG, FG, DIM = (5, 10, 5), (57, 255, 106), (79, 122, 88)
STOP_COLOURS = [(70, 140, 255), (255, 60, 60), (210, 90, 10), (180, 80, 255), (255, 225, 40), (40, 225, 255)]
# blue, red, burnt orange, purple, yellow, cyan; each a little bigger or smaller
STOP_SIZES = [1.0, .8, 1.12, .9, .78, 1.05]
cx, cy, r = 512, 500, 380
tilt = math.radians(-20)


def proj(lat, lon, rot=25):
    la, lo = math.radians(lat), math.radians(lon + rot)
    x, y, z = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
    y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
    return cx + r * x, cy - r * y, z


def polar(rad, ang):  # ang in degrees, 0 east, 90 down
    a = math.radians(ang)
    return cx + rad * math.cos(a), cy + rad * math.sin(a)


lines = Image.new("L", (S, S), 0); dim = Image.new("L", (S, S), 0)
dl, dd = ImageDraw.Draw(lines), ImageDraw.Draw(dim)
for lat in range(-60, 90, 30):
    pts = [proj(lat, lo) for lo in range(-180, 181, 3)]
    for a, b in zip(pts, pts[1:]):
        if a[2] > 0 and b[2] > 0: dd.line((a[0], a[1], b[0], b[1]), fill=255, width=7)
for lon in range(-180, 180, 30):
    pts = [proj(la, lon) for la in range(-90, 91, 3)]
    for a, b in zip(pts, pts[1:]):
        if a[2] > 0 and b[2] > 0: dd.line((a[0], a[1], b[0], b[1]), fill=255, width=7)
dl.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=14)
stops = [(44, -95), (50, -38), (28, 8), (2, -30), (14, -78), (-12, 0)]
for p, q in zip(stops, stops[1:]):
    seg = [proj(p[0] + (q[0] - p[0]) * t / 40, p[1] + (q[1] - p[1]) * t / 40) for t in range(41)]
    for i in range(0, 40, 4):
        a, b = seg[i], seg[i + 2]
        dl.line((a[0], a[1], b[0], b[1]), fill=255, width=12)

img = Image.new("RGB", (S, S), BG)
glow = ImageChops.lighter(lines, dim.point(lambda v: v // 2)).filter(ImageFilter.GaussianBlur(14))
img.paste(FG, (0, 0), glow.point(lambda v: int(v * .6)))
img.paste(DIM, (0, 0), dim)
img.paste(FG, (0, 0), lines)
# The scroll: a roughly square sheet of parchment with a roll at top and bottom, lying over the lower
# part of the globe at a slight angle; olive, darker than the globe.
OLIVE, OLIVE_DIM, OLIVE_BODY = (140, 160, 60), (95, 110, 45), (20, 26, 10)
SW_, SH_ = 360, 330
sl = Image.new("L", (SW_ + 120, SH_ + 120), 0); sdim = Image.new("L", sl.size, 0); body = Image.new("L", sl.size, 0)
L_, D_, B_ = ImageDraw.Draw(sl), ImageDraw.Draw(sdim), ImageDraw.Draw(body)
ox, oy = 60, 60
wob = lambda y: 7 * math.sin(y / SH_ * 2.3 * math.pi + .6)     # the sheet's edges not quite straight
top, bot = oy + 34, oy + SH_ - 34
leftE = [(ox + 20 + wob(y), y) for y in range(top, bot + 1, 6)]
rightE = [(ox + SW_ - 20 + wob(y + 40) * .8, y) for y in range(top, bot + 1, 6)]
B_.polygon(leftE + rightE[::-1], fill=255)
L_.line(leftE, fill=255, width=10, joint="curve"); L_.line(rightE, fill=255, width=10, joint="curve")
for yy, w_ in ((oy + 20, SW_ + 10), (oy + SH_ - 20, SW_ - 10)):   # the rolls, a little different from each other
    x0_, x1_ = ox + (SW_ - w_) / 2, ox + (SW_ + w_) / 2
    B_.rounded_rectangle((x0_, yy - 22, x1_, yy + 22), radius=22, fill=255)
    L_.rounded_rectangle((x0_, yy - 22, x1_, yy + 22), radius=22, outline=255, width=10)
    for ex_, turn in ((x0_ + 22, 1), (x1_ - 22, -1)):
        sp = [(ex_ + (3 + 1.1 * a) * math.cos(turn * a), yy + (3 + 1.1 * a) * math.sin(turn * a)) for a in [q / 10 for q in range(0, 160)]]
        L_.line(sp, fill=255, width=6, joint="curve")
srnd = random.Random(3)
for row in range(6):   # lines of script: squiggles, ragged at the ends
    y = top + 30 + row * (bot - top - 60) / 5
    x = ox + 50 + srnd.uniform(0, 20)
    end = ox + SW_ - 50 - srnd.uniform(0, 50)
    while x < end:
        wlen = srnd.uniform(25, 60)
        pts = [(x + k * wlen / 8, y + 5 * math.sin(k * 1.7 + srnd.uniform(0, 1))) for k in range(9)]
        D_.line(pts, fill=255, width=6, joint="curve")
        x += wlen + srnd.uniform(10, 18)
ang = 7
SCROLL_SCALE = .7
sl, sdim, body = (im_.rotate(ang, resample=Image.BICUBIC, expand=False) for im_ in (sl, sdim, body))
sl, sdim, body = (im_.resize((int(im_.width * SCROLL_SCALE), int(im_.height * SCROLL_SCALE)), Image.LANCZOS) for im_ in (sl, sdim, body))
px_, py_ = 600 - sl.width // 2, 665 - sl.height // 2
def at(im_):
    out = Image.new("L", (S, S), 0); out.paste(im_, (px_, py_)); return out
sl, sdim, body = at(sl), at(sdim), at(body)
img.paste(OLIVE_BODY, (0, 0), body)
img.paste(OLIVE, (0, 0), sl.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .5)))
img.paste(OLIVE_DIM, (0, 0), sdim)
img.paste(OLIVE, (0, 0), sl)
import random
rnd = random.Random(11)
# A Gothic cathedral's west front, on the globe's lower left: two towers with spires, a gable with a
# rose window, a pointed portal and lancet windows; pale stone gold, with a dark body hiding the globe.
STONE, STONE_DIM, STONE_BODY = (225, 205, 140), (150, 135, 90), (14, 14, 8)
cat = Image.new("L", (S, S), 0); catd = Image.new("L", (S, S), 0); catb = Image.new("L", (S, S), 0)
C_, Cd, Cb = ImageDraw.Draw(cat), ImageDraw.Draw(catd), ImageDraw.Draw(catb)
bx_, base, u = 335, 760, 15   # centre, ground line, unit


def pointed_arch(x0, x1, ytop_straight, peak, draw, width, fill=None):
    """A lancet: straight sides up to ytop_straight, then two arcs meeting in a point."""
    mid = (x0 + x1) / 2
    pts = [(x0, base if fill is None else fill), (x0, ytop_straight)]
    for k in range(1, 11):
        t = k / 10
        pts.append((x0 + (mid - x0) * math.sin(t * math.pi / 2), ytop_straight - (ytop_straight - peak) * (1 - math.cos(t * math.pi / 2))))
    for k in range(9, -1, -1):
        t = k / 10
        pts.append((x1 - (x1 - mid) * math.sin(t * math.pi / 2), ytop_straight - (ytop_straight - peak) * (1 - math.cos(t * math.pi / 2))))
    pts.append((x1, base if fill is None else fill))
    draw.line(pts, fill=255, width=width, joint="curve")
    return pts


towers = [(bx_ - 7 * u, bx_ - 3.6 * u), (bx_ + 3.6 * u, bx_ + 7 * u)]
tower_top, spire_top = base - 14 * u, base - 21 * u
for x0, x1 in towers:
    Cb.polygon([(x0, base), (x0, tower_top), ((x0 + x1) / 2, spire_top), (x1, tower_top), (x1, base)], fill=255)
    C_.line([(x0, base), (x0, tower_top), (x1, tower_top), (x1, base)], fill=255, width=7)
    C_.line([(x0 + 2, tower_top), ((x0 + x1) / 2, spire_top), (x1 - 2, tower_top)], fill=255, width=7)   # spire
    for px in (x0, x1):   # pinnacles at the tower's corners
        C_.line([(px, tower_top), (px, tower_top - 1.6 * u)], fill=255, width=5)
    C_.ellipse(((x0 + x1) / 2 - 4, spire_top - 10, (x0 + x1) / 2 + 4, spire_top - 2), fill=255)   # finial
    m_ = (x0 + x1) / 2
    for yy in (base - 11.5 * u, base - 7.5 * u):   # lancets up the tower
        pointed_arch(m_ - .8 * u, m_ + .8 * u, yy + 2 * u, yy, Cd, 4, fill=yy + 2.6 * u)
# the nave's front between the towers: a steep gable
gx0, gx1, gtop = bx_ - 3.6 * u, bx_ + 3.6 * u, base - 15.5 * u
Cb.polygon([(gx0, base), (gx0, base - 9 * u), (bx_, gtop), (gx1, base - 9 * u), (gx1, base)], fill=255)
C_.line([(gx0, base - 9 * u), (bx_, gtop), (gx1, base - 9 * u)], fill=255, width=7)
C_.line([(bx_, gtop), (bx_, gtop - 1.4 * u)], fill=255, width=5)   # a cross
C_.line([(bx_ - .6 * u, gtop - .9 * u), (bx_ + .6 * u, gtop - .9 * u)], fill=255, width=5)
# rose window
rcx, rcy, rr = bx_, base - 9.6 * u, 2.2 * u
C_.ellipse((rcx - rr, rcy - rr, rcx + rr, rcy + rr), outline=255, width=6)
Cd.ellipse((rcx - rr * .35, rcy - rr * .35, rcx + rr * .35, rcy + rr * .35), outline=255, width=4)
for k in range(12):
    a_ = k * math.pi / 6
    Cd.line([(rcx + rr * .35 * math.cos(a_), rcy + rr * .35 * math.sin(a_)), (rcx + rr * .95 * math.cos(a_), rcy + rr * .95 * math.sin(a_))], fill=255, width=3)
# portal: a deep pointed arch, with an inner arch
pointed_arch(bx_ - 2.2 * u, bx_ + 2.2 * u, base - 3.6 * u, base - 6.2 * u, C_, 7)
pointed_arch(bx_ - 1.3 * u, bx_ + 1.3 * u, base - 3 * u, base - 4.8 * u, Cd, 4)
C_.line([(bx_ - 7.6 * u, base), (bx_ + 7.6 * u, base)], fill=255, width=7)   # ground
img.paste(STONE_BODY, (0, 0), catb)
img.paste(STONE, (0, 0), cat.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .45)))
img.paste(STONE_DIM, (0, 0), catd)
img.paste(STONE, (0, 0), cat)

for s_, col, sc in zip(stops, STOP_COLOURS, STOP_SIZES):
    x, y, _ = proj(*s_)
    R, RW, C, CW = 44 * sc, max(3, int(6 * sc)), 12 * sc, 6 * sc
    # the ring, with a fuzzy glow spreading outward from its outside edge only
    ring = Image.new("L", (S, S), 0)
    ImageDraw.Draw(ring).ellipse((x - R, y - R, x + R, y + R), outline=255, width=RW)
    halo = ring.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(16)).point(lambda v: min(255, int(v * 1.6)))
    inside = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inside).ellipse((x - R, y - R, x + R, y + R), fill=255)
    halo = ImageChops.subtract(halo, inside)
    img.paste(col, (0, 0), halo)
    img.paste(col, (0, 0), ring)
    # the centre: a star, points of light shooting out at random like a starburst in a photo
    star = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(star)
    for _ in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        length = rnd.uniform(14, 40) * sc
        steps = 12
        for k in range(steps):   # a ray fading and thinning outward
            t0, t1 = k / steps, (k + 1) / steps
            sd.line((x + length * t0 * math.cos(a), y + length * t0 * math.sin(a),
                     x + length * t1 * math.cos(a), y + length * t1 * math.sin(a)),
                    fill=int(255 * (1 - t0) ** 1.5), width=max(1, int(5 * (1 - t0))))
    sd.ellipse((x - C, y - C, x + C, y + C), fill=255)
    core_glow = star.filter(ImageFilter.GaussianBlur(6))
    img.paste(col, (0, 0), core_glow)
    img.paste(col, (0, 0), star.filter(ImageFilter.GaussianBlur(1)))
    white = Image.new("L", (S, S), 0)   # a white-hot middle, as a bright light photographs
    ImageDraw.Draw(white).ellipse((x - CW, y - CW, x + CW, y + CW), fill=255)
    img.paste((255, 255, 255), (0, 0), white.filter(ImageFilter.GaussianBlur(2)))
img.save(sys.argv[1])
