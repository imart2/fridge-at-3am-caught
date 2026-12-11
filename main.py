"""One Image: The Fridge at 3 A.M. — "Caught Frosting-Handed".

A deterministic, standard-library-only program that draws one 1024x1024
PNG: inside a dark fridge lit by its bulb, a big cake is missing a slice,
a trail of pink frosting footprints crosses the shelf, and the cheese
wedge at the end of the trail stands with frosting smeared round its
mouth and both arms up, while the milk carton points at it and the eggs
gasp. The story reads at thumbnail size with no words.

The image is rasterised by hand (supersampled shapes, box downsample)
and encoded as a PNG with zlib/struct, so it runs anywhere Python does.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for anti-aliased edges
CW, CH = W * SS, H * SS

# Palette
NAVY = (10, 14, 38)
WALL = (196, 226, 232)
WALL_DARK = (150, 196, 210)
SHELF = (232, 244, 246)
SHELF_EDGE = (120, 170, 188)
BULB = (255, 224, 130)
GLOW = (255, 240, 180)
INK = (32, 34, 58)
WHITE = (255, 255, 255)
CAKE_PINK = (244, 128, 164)
CAKE_DEEP = (214, 84, 128)
CREAM = (255, 243, 214)
SPONGE = (250, 214, 150)
CHERRY = (198, 30, 58)
CHEESE = (250, 190, 60)
CHEESE_DARK = (226, 158, 34)
MILK_BLUE = (70, 130, 200)
CARROT = (240, 120, 40)
GREEN = (70, 170, 90)
EGG = (255, 250, 238)
JAR = (120, 190, 120)

canvas = bytearray(bytes(NAVY) * (CW * CH))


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
            row = bytes(color) * (xb - xa)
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


def rounded_rect(x0, y0, x1, y1, r, color, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color, alpha)


def outline_ellipse(cx, cy, rx, ry, width, color):
    steps = 90
    prev = None
    for s in range(steps + 1):
        a = 2 * math.pi * s / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def eyes(cx, cy, gap, r, look_x=0, look_y=0, wide=False):
    for sgn in (-1, 1):
        ex = cx + sgn * gap
        ellipse(ex, cy, r, r * (1.25 if wide else 1.1), WHITE)
        ellipse(ex + look_x, cy + look_y, r * 0.45, r * 0.5, INK)
        ellipse(ex + look_x + r * 0.15, cy + look_y - r * 0.18,
                r * 0.14, r * 0.14, WHITE)


def draw():
    # --- fridge interior -------------------------------------------------
    rounded_rect(46, 30, 978, 994, 42, WALL_DARK)          # door frame
    rounded_rect(78, 62, 946, 962, 30, WALL)               # inner wall
    # night pressing in at the very corners only
    ellipse(70, 70, 150, 110, NAVY, 55)
    ellipse(954, 70, 150, 110, NAVY, 55)

    # bulb + glow, top centre
    for gr, ga in ((360, 26), (300, 34), (240, 44), (180, 56), (125, 70)):
        ellipse(512, 140, gr, gr * 0.68, GLOW, ga)
    rect(492, 62, 532, 96, INK)
    ellipse(512, 128, 46, 52, BULB)
    ellipse(496, 112, 15, 20, WHITE)
    for ang in (-0.9, -0.45, 0.45, 0.9):
        line(512 + 70 * math.sin(ang), 128 + 60 * math.cos(ang),
             512 + 130 * math.sin(ang), 128 + 120 * math.cos(ang),
             7, BULB, 160)

    # clock showing 3:00, top right
    ellipse(852, 168, 52, 52, WHITE)
    outline_ellipse(852, 168, 52, 52, 7, INK)
    line(852, 168, 852, 132, 8, INK)       # minute hand up
    line(852, 168, 882, 168, 8, INK)       # hour hand at 3
    ellipse(852, 168, 7, 7, CHERRY)

    # back shelf with sleepy jars (quiet background cast)
    rect(110, 330, 914, 348, SHELF)
    rect(110, 348, 914, 358, SHELF_EDGE)
    for jx, jc in ((180, JAR), (262, (240, 170, 80)), (700, (200, 120, 200))):
        rounded_rect(jx - 34, 238, jx + 34, 330, 12, jc)
        rect(jx - 38, 224, jx + 38, 242, INK)
        line(jx - 16, 286, jx + 16, 286, 6, INK)          # closed eyes
    # a bottle lying low, label blank
    rounded_rect(770, 252, 838, 330, 14, (90, 160, 220))
    rect(792, 222, 816, 254, (90, 160, 220))
    rect(788, 210, 820, 224, CHERRY)

    # main shelf the story happens on
    rect(96, 742, 928, 766, SHELF)
    rect(96, 766, 928, 782, SHELF_EDGE)
    rect(96, 782, 928, 962, WALL_DARK, 120)
    # lower shelf the witnesses stand on
    rect(96, 946, 928, 962, SHELF)

    # --- the cake, missing a slice (left, the victim) --------------------
    ellipse(300, 748, 196, 34, (170, 205, 220))            # plate shadow
    ellipse(300, 738, 196, 32, WHITE)                      # plate
    ellipse(300, 734, 168, 26, (214, 232, 238))
    # cake body: layered cylinder
    rect(150, 560, 450, 726, CAKE_PINK)
    ellipse(300, 726, 150, 30, CAKE_PINK)
    rect(150, 612, 450, 640, CREAM)                        # cream layer
    rect(150, 668, 450, 692, CAKE_DEEP)
    ellipse(300, 560, 150, 34, CAKE_PINK)                  # top
    ellipse(300, 556, 132, 28, (252, 168, 196))
    # dripping icing down the front
    for dx, dl in ((-120, 34), (-70, 52), (-18, 30), (36, 48), (88, 32)):
        ellipse(300 + dx, 566 + dl / 2, 17, dl / 2 + 12, CREAM)
    # the missing slice: the wedge is GONE — plate shows through, with
    # crumbs and a frosting smear where the slice used to sit
    polygon([(300, 548), (452, 600), (452, 742), (300, 730)], WALL)
    polygon([(372, 700), (452, 712), (452, 742), (372, 730)], NAVY, 30)
    # cut faces of the remaining cake (sponge + layers, in profile)
    polygon([(300, 548), (372, 574), (372, 730), (300, 730)], SPONGE)
    polygon([(300, 606), (372, 624), (372, 652), (300, 640)], CREAM)
    polygon([(300, 548), (372, 574), (372, 592), (300, 572)], CAKE_PINK)
    line(300, 548, 372, 574, 6, CAKE_DEEP)
    line(372, 574, 372, 730, 6, CAKE_DEEP)
    # empty plate where the slice sat: smear + crumbs
    ellipse(428, 736, 46, 12, CAKE_PINK, 170)
    for cx, cy in ((402, 722), (438, 714), (462, 728), (420, 706)):
        ellipse(cx, cy, 7, 6, SPONGE)
    # cherries that survived
    for cx, cy in ((205, 540), (268, 528), (330, 540)):
        ellipse(cx, cy, 19, 19, CHERRY)
        ellipse(cx - 6, cy - 7, 6, 6, WHITE)
        line(cx, cy - 16, cx + 12, cy - 34, 5, GREEN)
    # cake's shocked face, staring at the gap
    eyes(238, 648, 30, 17, look_x=7, wide=True)
    ellipse(238, 692, 13, 17, INK)                         # open mouth
    line(196, 616, 222, 626, 7, INK)                       # brows
    line(280, 616, 254, 626, 7, INK)

    # --- milk carton, the witness who points (centre back) ---------------
    polygon([(520, 470), (560, 412), (632, 412), (664, 470)], MILK_BLUE)
    rect(520, 470, 664, 742, WHITE)
    rect(520, 470, 664, 512, MILK_BLUE)
    ellipse(592, 648, 44, 44, MILK_BLUE)                   # label badge
    ellipse(592, 640, 17, 22, WHITE)                       # milk drop
    polygon([(592, 612), (578, 638), (606, 638)], WHITE)
    eyes(592, 560, 30, 16, look_x=8)                       # glaring right
    line(548, 528, 576, 540, 8, INK)                       # angry brows
    line(636, 528, 608, 540, 8, INK)
    line(574, 600, 612, 592, 7, INK)                       # flat accusing mouth
    # pointing arm toward the cheese
    line(656, 596, 712, 622, 20, MILK_BLUE)
    ellipse(718, 624, 16, 16, WHITE)
    outline_ellipse(718, 624, 16, 16, 4, MILK_BLUE)
    line(728, 620, 756, 612, 12, MILK_BLUE)                # pointing finger
    # other arm on hip
    line(528, 590, 486, 646, 20, MILK_BLUE)
    line(486, 646, 522, 668, 20, MILK_BLUE)

    # --- cheese wedge, caught (right) ------------------------------------
    # raised surrender arms behind the body
    line(730, 640, 676, 522, 20, CHEESE_DARK)
    line(856, 668, 918, 540, 20, CHEESE_DARK)
    ellipse(674, 514, 17, 17, CHEESE_DARK)
    ellipse(920, 532, 17, 17, CHEESE_DARK)
    # wedge body
    polygon([(716, 742), (716, 540), (910, 742)], CHEESE)
    polygon([(716, 742), (716, 540), (770, 742)], CHEESE_DARK)
    line(716, 540, 910, 742, 7, CHEESE_DARK)
    # holes
    for hx, hy, hr in ((762, 640, 20), (828, 700, 24), (768, 712, 14),
                       (852, 742 - 26, 12)):
        ellipse(hx, hy, hr, hr * 0.85, CHEESE_DARK)
    # guilty face: eyes darting back at the cake
    eyes(798, 596, 27, 15, look_x=-7, wide=True)
    line(762, 572, 786, 564, 7, INK)                       # worried brows
    line(834, 572, 810, 564, 7, INK)
    # frosting smeared all round the mouth — the evidence
    ellipse(798, 652, 40, 30, CAKE_PINK)
    ellipse(770, 636, 18, 14, CAKE_PINK)
    ellipse(828, 640, 16, 13, CAKE_PINK)
    ellipse(798, 678, 20, 12, CAKE_PINK)
    ellipse(786, 642, 12, 8, (252, 168, 196))
    ellipse(798, 650, 15, 11, INK)                         # mouth inside smear
    ellipse(798, 656, 9, 5, (220, 90, 110))
    # sweat drops flying
    for sx, sy in ((716, 512), (884, 520), (742, 470)):
        polygon([(sx, sy - 20), (sx - 11, sy + 8), (sx + 11, sy + 8)],
                (110, 190, 240))
        ellipse(sx, sy + 8, 11, 11, (110, 190, 240))
    # little feet, mid tiptoe
    ellipse(752, 748, 26, 11, CHEESE_DARK)
    ellipse(856, 748, 26, 11, CHEESE_DARK)

    # --- frosting footprints, drawn last so the trail reads over the
    # shelf edge: empty plate -> under the milk -> the cheese's feet
    trail = [(486, 758), (540, 772), (594, 758), (648, 772), (700, 758)]
    for fx, fy in trail:
        ellipse(fx, fy, 24, 13, CAKE_PINK)
        ellipse(fx - 7, fy - 4, 9, 6, (252, 168, 196))
        for toe in (-14, 0, 14):
            ellipse(fx + toe, fy - 17, 7, 7, CAKE_PINK)

    # --- eggs gasping in their carton (front left) -----------------------
    polygon([(128, 946), (128, 812), (330, 812), (330, 946)], (196, 150, 96))
    rect(128, 884, 330, 946, (170, 126, 76))
    for i, ex in enumerate((172, 230, 288)):
        ellipse(ex, 792, 34, 44, EGG)
        eyes(ex, 786, 13, 9, look_x=4, wide=True)
        ellipse(ex, 812, 7, 9, INK)

    # --- carrot, second witness (front right) ----------------------------
    polygon([(742, 812), (800, 812), (771, 946)], CARROT)
    for gx, gy in ((752, 796), (771, 782), (790, 796)):
        line(771, 814, gx, gy, 10, GREEN)
    eyes(771, 852, 14, 9, look_x=-4, wide=True)
    ellipse(771, 880, 8, 10, INK)
    line(748, 862, 712, 830, 11, CARROT)                   # pointing too
    # pickle jar spectating from the door side
    rounded_rect(852, 812, 930, 946, 14, (150, 210, 150), 200)
    rect(848, 796, 934, 816, INK)
    for px in (876, 906):
        rounded_rect(px - 13, 838, px + 13, 932, 12, GREEN)
        eyes(px, 866, 0, 0) if False else None
    eyes(891, 862, 16, 9, look_x=-4, wide=True)

    # sparkle of the bulb on the shelf edge
    for sx, sy in ((470, 420), (660, 380), (380, 380)):
        line(sx - 14, sy, sx + 14, sy, 6, BULB, 200)
        line(sx, sy - 14, sx, sy + 14, 6, BULB, 200)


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
