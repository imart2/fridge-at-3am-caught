"""One Image: The Fridge at 3 A.M. — "Cannonball at 3 A.M.".

A deterministic, standard-library-only program that draws one
1024x1024 PNG: inside a dark fridge lit by its bulb, a single cherry
has climbed a spoon diving board and is mid-cannonball into a huge
open tub of ice cream, splash crown waiting below, clock at 3:00.
One actor, one story, no words — readable at thumbnail size.

The image is rasterised by hand (supersampled shapes, box
downsample) and encoded as a PNG with zlib/struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS

# Palette: deep night fridge, one warm bulb, loud focal colours.
NIGHT = (8, 12, 34)
WALL = (22, 44, 74)
WALL_LOW = (16, 34, 60)
SHELF = (44, 78, 112)
SHELF_EDGE = (96, 150, 190)
BULB = (255, 222, 120)
GLOW = (255, 238, 170)
INK = (18, 20, 44)
WHITE = (255, 255, 255)
CHERRY = (216, 26, 60)
CHERRY_DARK = (168, 14, 44)
CHERRY_LIGHT = (255, 120, 140)
STEM = (70, 44, 26)
LEAF = (52, 178, 92)
TUB = (244, 114, 164)
TUB_DARK = (206, 76, 130)
TUB_STRIPE = (255, 214, 230)
CREAM = (255, 240, 214)
MINT = (150, 230, 190)
SPOON = (196, 214, 228)
SPOON_DARK = (130, 156, 180)
JAR = (36, 64, 96)
JAR_LID = (24, 40, 66)

canvas = bytearray(bytes(NIGHT) * (CW * CH))


def _blend(x, y, color, alpha):
    i = (y * CW + x) * 3
    if alpha >= 255:
        canvas[i:i + 3] = bytes(color)
    else:
        a = alpha / 255.0
        canvas[i] = int(canvas[i] * (1 - a) + color[0] * a)
        canvas[i + 1] = int(canvas[i + 1] * (1 - a) + color[1] * a)
        canvas[i + 2] = int(canvas[i + 2] * (1 - a) + color[2] * a)


def rect(x0, y0, x1, y1, color, alpha=255):
    x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
    x1, y1 = min(CW, int(x1 * SS)), min(CH, int(y1 * SS))
    if x1 <= x0 or y1 <= y0:
        return
    if alpha >= 255:
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * CW + x0) * 3
            canvas[i:i + len(row)] = row
    else:
        for y in range(y0, y1):
            for x in range(x0, x1):
                _blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS)
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for y in range(max(0, y0), min(CH, y1)):
        dy = ((y / SS) - cy) / ry
        if abs(dy) >= 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        xa, xb = int((cx - half) * SS), int((cx + half) * SS)
        if alpha >= 255:
            row = bytes(color) * max(0, xb - xa)
            i = (y * CW + xa) * 3
            canvas[i:i + len(row)] = row
        else:
            for x in range(max(0, xa), min(CW, xb)):
                _blend(x, y, color, alpha)


def polygon(points, color, alpha=255):
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for y in range(max(0, y0), min(CH, y1)):
        yy = y / SS
        xs = []
        for i in range(n):
            x_a, y_a = points[i]
            x_b, y_b = points[(i + 1) % n]
            if (y_a <= yy < y_b) or (y_b <= yy < y_a):
                xs.append(x_a + (yy - y_a) * (x_b - x_a) / (y_b - y_a))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa, xb = int(xs[k] * SS), int(xs[k + 1] * SS)
            if alpha >= 255:
                row = bytes(color) * max(0, xb - xa)
                i = (y * CW + xa) * 3
                canvas[i:i + len(row)] = row
            else:
                for x in range(max(0, xa), min(CW, xb)):
                    _blend(x, y, color, alpha)


def line(x0, y0, x1, y1, width, color, alpha=255):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for s in range(steps + 1):
        t = s / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                width / 2, width / 2, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=255):
    steps = 60
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


def rounded_rect(x0, y0, x1, y1, r, color, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color, alpha)


def draw():
    # --- dark fridge interior -------------------------------------------
    rounded_rect(36, 24, 988, 1000, 46, (52, 92, 132))     # door frame
    rounded_rect(70, 58, 954, 966, 34, WALL)               # inner wall
    rect(70, 700, 954, 966, WALL_LOW)                      # darker low wall

    # bulb top-left + warm glow cone against the dark
    for gr, ga in ((330, 12), (260, 18), (195, 26), (135, 38)):
        ellipse(210, 150, gr, gr * 0.72, GLOW, ga)
    polygon([(210, 170), (60, 720), (760, 720)], GLOW, 14)
    rect(188, 58, 232, 96, INK)
    ellipse(210, 140, 48, 54, BULB)
    ellipse(194, 122, 15, 20, WHITE)
    for ang in (-0.85, -0.4, 0.4, 0.85):
        line(210 + 72 * math.sin(ang), 140 + 62 * math.cos(ang),
             210 + 128 * math.sin(ang), 140 + 118 * math.cos(ang),
             8, BULB, 170)

    # clock at 3:00, top right, big enough for a thumbnail
    ellipse(836, 168, 74, 74, WHITE)
    arc(836, 168, 74, 74, 0, 2 * math.pi, 10, INK)
    line(836, 168, 836, 118, 11, INK)      # minute hand up
    line(836, 168, 880, 168, 11, INK)      # hour hand at 3
    ellipse(836, 168, 9, 9, CHERRY)

    # quiet background: two faceless jars asleep on a high shelf
    rect(96, 330, 928, 346, SHELF)
    rect(96, 346, 928, 356, SHELF_EDGE)
    for jx in (700, 800):
        rounded_rect(jx - 36, 244, jx + 36, 330, 12, JAR)
        rect(jx - 40, 228, jx + 40, 248, JAR_LID)
    # main shelf the tub stands on
    rect(84, 896, 940, 918, SHELF)
    rect(84, 918, 940, 932, SHELF_EDGE)

    # --- spoon diving board from the left -------------------------------
    # handle wedged on the high shelf, bowl of the spoon as the board
    polygon([(96, 336), (408, 446), (400, 478), (96, 388)], SPOON_DARK)
    polygon([(96, 328), (408, 438), (400, 466), (96, 374)], SPOON)
    ellipse(452, 458, 82, 34, SPOON)
    ellipse(452, 450, 64, 24, SPOON_DARK)
    ellipse(452, 446, 48, 16, (222, 234, 244))
    # wet footprints along the board: it climbed up here
    for fx, fy in ((190, 350), (272, 380), (352, 408)):
        ellipse(fx, fy, 17, 9, CHERRY_LIGHT, 200)

    # --- the huge open ice-cream tub (the pool) -------------------------
    polygon([(252, 700), (808, 700), (788, 896), (272, 896)], TUB)
    polygon([(252, 700), (808, 700), (804, 748), (256, 748)], TUB_DARK)
    rect(262, 792, 798, 852, TUB_STRIPE)
    ellipse(530, 822, 118, 26, WHITE)
    ellipse(530, 822, 96, 18, (255, 196, 214))
    # rim and the ice-cream surface with big scoops
    ellipse(530, 700, 292, 62, TUB_DARK)
    ellipse(530, 692, 278, 56, CREAM)
    ellipse(372, 676, 108, 48, MINT)
    ellipse(692, 676, 108, 48, (255, 196, 214))
    ellipse(530, 668, 120, 50, CREAM)
    # a few sprinkles, chunky enough to survive shrinking
    for px, py, pc in ((420, 664, CHERRY), (486, 648, LEAF),
                       (612, 652, (70, 130, 220)), (668, 682, CHERRY),
                       (352, 690, (250, 190, 60))):
        ellipse(px, py, 13, 7, pc)

    # splash crown rising where the cherry is about to land
    ellipse(530, 674, 104, 26, WHITE)
    ellipse(530, 670, 78, 18, CREAM)
    for dx, dy, dr in ((-92, 640, 17), (-52, 606, 20), (0, 592, 22),
                       (52, 606, 20), (92, 640, 17), (-122, 668, 13),
                       (122, 668, 13)):
        ellipse(530 + dx, dy, dr, dr * 1.25, WHITE)
    for dx, dy in ((-70, 562), (70, 562)):
        ellipse(530 + dx, dy, 11, 15, WHITE)

    # the tub lid, tossed aside on the shelf: somebody opened it
    ellipse(862, 884, 76, 22, TUB_DARK)
    ellipse(862, 876, 76, 22, TUB)
    ellipse(862, 868, 26, 12, TUB_DARK)

    # --- the cherry, mid-cannonball (the one actor) ---------------------
    # soft landing shadow on the cream, directly under the cherry,
    # so the drop target reads even at thumbnail size
    ellipse(530, 694, 118, 20, INK, 64)
    ellipse(530, 692, 78, 13, INK, 52)

    # motion arcs trailing from the board
    arc(560, 500, 210, 150, math.pi * 1.05, math.pi * 1.55, 9, WHITE, 150)
    arc(560, 500, 262, 192, math.pi * 1.08, math.pi * 1.48, 7, WHITE, 100)

    cx, cy, r = 530, 408, 118
    # arms thrown wide, legs tucked: cannonball pose
    line(cx - 96, cy + 6, cx - 176, cy - 66, 30, CHERRY_DARK)
    ellipse(cx - 182, cy - 72, 24, 24, CHERRY)
    line(cx + 96, cy + 6, cx + 176, cy - 66, 30, CHERRY_DARK)
    ellipse(cx + 182, cy - 72, 24, 24, CHERRY)
    line(cx - 52, cy + 104, cx - 104, cy + 150, 30, CHERRY_DARK)
    ellipse(cx - 112, cy + 156, 26, 20, CHERRY)
    line(cx + 52, cy + 104, cx + 104, cy + 150, 30, CHERRY_DARK)
    ellipse(cx + 112, cy + 156, 26, 20, CHERRY)

    ellipse(cx, cy, r, r * 0.96, CHERRY)
    ellipse(cx, cy + 34, r * 0.82, r * 0.62, CHERRY_DARK, 90)
    # warm rim light on the bulb side, separating the cherry
    # from the dark interior when the image shrinks
    arc(cx, cy, r - 6, r * 0.96 - 6, math.pi * 0.78, math.pi * 1.28,
        11, CHERRY_LIGHT, 210)
    ellipse(cx - 44, cy - 52, 34, 22, CHERRY_LIGHT)
    ellipse(cx - 56, cy - 62, 14, 9, WHITE)
    # stem and leaf streaming upward
    arc(cx + 6, cy - 128, 52, 66, math.pi * 0.95, math.pi * 1.75,
        15, STEM)
    polygon([(cx + 30, cy - 168), (cx + 128, cy - 196),
             (cx + 96, cy - 128), (cx + 34, cy - 128)], LEAF)
    line(cx + 38, cy - 142, cx + 112, cy - 182, 7, (34, 140, 70))

    # face: eyes squeezed shut with joy, huge open grin
    arc(cx - 46, cy - 16, 26, 20, math.pi * 1.08, math.pi * 1.92, 11, INK)
    arc(cx + 46, cy - 16, 26, 20, math.pi * 1.08, math.pi * 1.92, 11, INK)
    ellipse(cx, cy + 42, 44, 36, INK)
    ellipse(cx, cy + 58, 30, 18, (255, 110, 140))
    rect(cx - 44, cy + 8, cx + 44, cy + 30, CHERRY)
    arc(cx, cy + 30, 44, 34, 0.15, math.pi - 0.15, 10, INK)
    ellipse(cx - 82, cy + 30, 20, 13, CHERRY_LIGHT, 170)
    ellipse(cx + 82, cy + 30, 20, 13, CHERRY_LIGHT, 170)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            o = (y * W + x) * 3
            n = SS * SS
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png", rgb)
    assert size <= 1_048_576, "entry.png over the 1 MiB gate"


if __name__ == "__main__":
    main()
