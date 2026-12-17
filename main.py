#!/usr/bin/env python3
"""No Comment: a golden retriever sits proudly in the wreckage of an
exploded sofa cushion, hiding behind a newspaper whose headline reads
SOFA EXPLODES / NO COMMENT, eyes sliding sideways. Pure stdlib,
deterministic, 1024x1024 PNG to /output/entry.png (./entry.png fallback).
Drawn at 2x and box-downsampled for clean cartoon edges.
"""
import math
import os
import struct
import zlib

S = 2
N = 1024 * S
px = bytearray(N * N * 3)

INK = (46, 34, 40)
WALL = (168, 190, 158)
WALL_D = (146, 170, 136)
WALL_L = (190, 208, 178)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 64)
RUG = (224, 178, 92)
RUG_D = (198, 148, 66)
SOFA = (128, 44, 66)
SOFA_D = (102, 32, 52)
SOFA_L = (156, 66, 88)
CRATER = (58, 22, 36)
GOLD = (236, 168, 72)
GOLD_D = (196, 118, 42)
GOLD_L = (252, 202, 116)
CREAM = (255, 236, 196)
WHITE = (255, 253, 247)
FLUFF_S = (206, 216, 232)
PINK = (246, 150, 152)
PAPER = (250, 244, 224)
PAPER_S = (232, 222, 196)
RED = (196, 52, 52)


def span(y, x0, x1, c):
    if 0 <= y < N:
        x0, x1 = max(0, int(x0)), min(N - 1, int(x1))
        if x1 >= x0:
            i = (y * N + x0) * 3
            px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, c)


def ell(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) <= 1:
            dx = rx * math.sqrt(1 - t * t)
            span(yy, (cx - dx) * S, (cx + dx) * S, c)


def circ(cx, cy, r, c):
    ell(cx, cy, r, r, c)


def rrect(x, y, w, h, r, c):
    for yy in range(int(y * S), int((y + h) * S)):
        py = yy / S
        inset = 0.0
        if py < y + r:
            inset = r - math.sqrt(max(0.0, r * r - (y + r - py) ** 2))
        elif py > y + h - r:
            d = py - (y + h - r)
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        span(yy, (x + inset) * S, (x + w - inset) * S - 1, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        py, xs = yy / S, []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= py < y2) or (y2 <= py < y1):
                xs.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * S, xs[i + 1] * S, c)


def stroke(pts, w, c):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / (w * 0.3)))
        for i in range(steps + 1):
            t = i / steps
            circ(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    pts = [(cx + rx * math.cos(math.radians(a)),
            cy + ry * math.sin(math.radians(a)))
           for a in [a0 + (a1 - a0) * i / 44 for i in range(45)]]
    stroke(pts, w, c)


def oell(cx, cy, rx, ry, fill, ow=6):
    ell(cx, cy, rx + ow, ry + ow, INK)
    ell(cx, cy, rx, ry, fill)


def orrect(x, y, w, h, r, fill, ow=6):
    rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
    rrect(x, y, w, h, r, fill)


def opoly(pts, fill, ow=6):
    poly(pts, fill)
    stroke(pts + [pts[0]], ow * 1.5, INK)


# 5x7 pixel font for the newspaper headline only.
FONT = {
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "X": ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    " ": ["00000"] * 7,
}


def text(s, cx, y, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    rect(x + col * scale, y + row * scale, scale, scale, c)
        x += 6 * scale


def puff(cx, cy, r):
    """One cloud of cushion stuffing with a shaded underside."""
    ell(cx, cy + r * 0.34, r * 1.05, r * 0.62, FLUFF_S)
    for dx, dy, rr in ((-0.62, 0.12, 0.62), (0.0, -0.28, 0.78),
                       (0.62, 0.12, 0.62), (-0.3, 0.3, 0.58),
                       (0.34, 0.3, 0.58)):
        circ(cx + dx * r, cy + dy * r, rr * r, WHITE)
    arc(cx - r * 0.3, cy + r * 0.1, r * 0.34, r * 0.24, 20, 160, 4, FLUFF_S)
    arc(cx + r * 0.38, cy + r * 0.16, r * 0.3, r * 0.2, 20, 160, 4, FLUFF_S)


def spring(cx, cy, hgt):
    """A cushion spring boinging out of the wreckage."""
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((cx + 26 * math.sin(t * math.pi * 6), cy - hgt * t))
    stroke(pts, 9, INK)
    stroke(pts, 5, (196, 204, 216))


def room():
    rect(0, 0, 1024, 700, WALL)
    for i in range(9):  # wallpaper stripes
        if i % 2 == 0:
            rect(i * 128, 0, 64, 700, WALL_L)
    for x in range(48, 1024, 96):  # wallpaper dots
        for y in range(44, 680, 96):
            circ(x + (24 if (y // 96) % 2 else 0), y, 5, WALL_D)
    rect(0, 688, 1024, 16, WALL_D)
    rect(0, 704, 1024, 320, FLOOR)
    for y in (756, 824, 900, 972):
        rect(0, y, 1024, 6, FLOOR_D)
    for x, y in ((120, 790), (420, 862), (760, 790), (250, 936), (640, 936)):
        rect(x, y, 150, 5, FLOOR_D)  # floor grain
    ell(512, 916, 470, 104, RUG_D)
    ell(512, 908, 440, 94, RUG)
    ell(512, 908, 360, 70, RUG_D)
    ell(512, 908, 330, 60, RUG)
    # framed good boy certificate, top left: character evidence
    orrect(48, 60, 212, 164, 10, PAPER, 6)
    rect(72, 86, 164, 9, GOLD_D)
    rect(92, 108, 124, 7, (168, 162, 146))
    rect(92, 126, 124, 7, (168, 162, 146))
    ell(154, 178, 30, 24, GOLD)
    for dx in (-38, -13, 13, 38):
        ell(154 + dx, 146, 11, 15, GOLD)
    circ(228, 192, 17, RED)
    poly([(220, 204), (212, 232), (228, 220), (242, 232), (236, 204)], RED)
    # trophy shelf, top right: the pride is documented
    rect(772, 228, 216, 14, FLOOR_D)
    opoly([(828, 108), (932, 108), (918, 176), (842, 176)], (250, 196, 64), 5)
    arc(828, 132, 30, 30, 90, 270, 10, GOLD_D)
    arc(932, 132, 30, 30, -90, 90, 10, GOLD_D)
    rect(868, 176, 24, 30, GOLD_D)
    rect(838, 206, 84, 22, INK)
    ell(880, 140, 20, 16, GOLD_D)
    for dx in (-26, 0, 26):
        ell(880 + dx, 118, 8, 11, GOLD_D)


def sofa():
    ell(512, 812, 462, 54, (120, 84, 54))  # ground shadow
    orrect(84, 318, 856, 392, 84, SOFA, 7)  # backrest
    rrect(118, 350, 356, 300, 56, SOFA_L)   # surviving back cushions
    rrect(550, 350, 356, 300, 56, SOFA_L)
    for x in (200, 296, 392, 632, 728, 824):
        circ(x, 500, 11, SOFA_D)            # buttons
    for x in range(140, 900, 44):           # stitching dashes
        rect(x, 344, 22, 5, SOFA_D)
    # the exploded seat: dark crater where the middle cushion was
    ell(512, 712, 330, 104, CRATER)
    ell(512, 700, 286, 84, (44, 16, 28))
    # torn fabric flaps curling out of the crater, both sides
    opoly([(196, 668), (330, 612), (356, 700), (240, 748)], SOFA_L, 5)
    opoly([(828, 668), (694, 612), (668, 700), (784, 748)], SOFA_L, 5)
    opoly([(300, 640), (392, 588), (404, 668), (330, 706)], SOFA, 5)
    opoly([(724, 640), (632, 588), (620, 668), (694, 706)], SOFA, 5)
    ell(252, 706, 92, 62, CRATER)           # crater visible beside the dog
    ell(772, 706, 92, 62, CRATER)
    spring(238, 676, 150)
    spring(786, 676, 164)
    orrect(40, 528, 168, 304, 66, SOFA, 7)   # arms
    orrect(816, 528, 168, 304, 66, SOFA, 7)
    rrect(64, 552, 120, 120, 48, SOFA_L)
    rrect(840, 552, 120, 120, 48, SOFA_L)
    rect(120, 826, 34, 44, INK)              # feet
    rect(870, 826, 34, 44, INK)
    puff(178, 640, 62)                       # stuffing bursting at seams
    puff(846, 640, 62)
    puff(300, 586, 46)
    puff(724, 586, 46)


def dog():
    # tail sweeping up over the arm, wagging, fluff stuck to the tip
    stroke([(648, 780), (800, 760), (892, 652)], 66, INK)
    stroke([(648, 780), (800, 760), (892, 652)], 50, GOLD)
    stroke([(812, 748), (892, 652)], 34, GOLD_L)
    arc(902, 612, 56, 42, -70, 40, 7, INK)   # wag motion arcs
    arc(918, 612, 80, 60, -65, 40, 6, INK)
    puff(896, 646, 40)
    # haunches and big hind paws planted either side of the paper
    oell(330, 806, 118, 100, GOLD, 6)
    oell(694, 806, 118, 100, GOLD, 6)
    oell(268, 898, 84, 42, GOLD_L, 6)
    oell(756, 898, 84, 42, GOLD_L, 6)
    for x in (228, 268, 308, 716, 756, 796):
        arc(x, 884, 16, 14, 180, 360, 6, GOLD_D)  # toe lines
    # proud upright body, chest out
    oell(512, 640, 196, 238, GOLD, 7)
    ell(512, 672, 122, 180, CREAM)
    for i in range(4):  # soft chest feathering
        arc(512, 556 + i * 46, 58 - i * 6, 26, 25, 155, 7, (240, 214, 160))
    # long silky ears
    oell(352, 446, 66, 142, GOLD_D, 6)
    oell(672, 446, 66, 142, GOLD_D, 6)
    for x in (330, 356, 668, 694):
        stroke([(x, 360), (x - 8, 500)], 8, GOLD)
    # head held high, chin up
    oell(512, 396, 168, 152, GOLD, 7)
    ell(512, 330, 118, 62, GOLD_L)           # forehead sheen
    ell(404, 478, 58, 48, GOLD_L)           # cheeks
    ell(620, 478, 58, 48, GOLD_L)
    # muzzle, nose, smug sideways smirk
    oell(512, 478, 96, 70, CREAM, 5)
    oell(512, 446, 42, 30, INK, 3)
    ell(496, 436, 13, 8, WHITE)
    stroke([(512, 474), (512, 496)], 7, INK)
    arc(512, 486, 52, 36, 24, 128, 9, INK)   # lopsided smirk
    ell(596, 516, 24, 14, PINK)             # cheek blush
    ell(428, 516, 24, 14, PINK)
    # eyes sliding hard sideways under proud half lids: denial in the glance
    for cx in (442, 582):
        oell(cx, 398, 38, 40, WHITE, 5)
        circ(cx + 19, 404, 16, INK)         # pupils at the far corner
        circ(cx + 25, 396, 6, WHITE)
        poly([(cx - 44, 398), (cx - 30, 352), (cx + 30, 352),
              (cx + 44, 398), (cx, 378)], GOLD)  # heavy proud eyelid
        arc(cx, 392, 42, 34, 180, 360, 7, INK)
    arc(442, 338, 44, 26, 200, 330, 11, GOLD_D)  # one brow raised high
    arc(582, 352, 44, 24, 210, 340, 11, GOLD_D)  # the other stays calm
    puff(512, 252, 44)                      # fluff toupee, worn with pride
    puff(356, 330, 30)                      # tuft on the ear
    puff(562, 492, 15)                      # incriminating bit on the muzzle


def newspaper():
    # held low in both front paws, headline doing the talking
    opoly([(292, 648), (732, 624), (748, 884), (308, 908)], PAPER, 6)
    poly([(292, 648), (512, 636), (512, 896), (308, 908)], PAPER_S)
    stroke([(512, 636), (512, 896)], 5, (196, 186, 158))  # centre fold
    rect(340, 682, 344, 6, INK)
    text("SOFA EXPLODES", 512, 700, 5, INK)
    text("NO COMMENT", 512, 750, 6, RED)
    rect(340, 802, 344, 5, INK)
    for col_x in (348, 464, 580):           # news columns of grey lines
        for i in range(4):
            rect(col_x, 820 + i * 17, 96, 7, (168, 162, 146))
    # front legs come down to grip the very top corners, clear of the headline
    stroke([(408, 624), (318, 640)], 62, INK)
    stroke([(408, 624), (318, 640)], 46, GOLD)
    stroke([(616, 624), (706, 632)], 62, INK)
    stroke([(616, 624), (706, 632)], 46, GOLD)
    oell(310, 642, 44, 36, GOLD_L, 6)       # paws over the paper edge
    oell(714, 634, 44, 36, GOLD_L, 6)
    for x in (288, 310, 332, 692, 714, 736):
        stroke([(x, 620), (x, 646)], 6, GOLD_D)  # toe lines


def foreground():
    puff(128, 946, 84)                      # the fluff sea, hind paws clear
    puff(896, 946, 84)
    puff(512, 978, 76)
    puff(268, 972, 56)
    puff(756, 972, 56)
    puff(88, 828, 50)
    puff(936, 828, 50)
    for x, y, r in ((180, 560, 26), (856, 520, 30), (140, 380, 22),
                    (884, 330, 24), (238, 262, 20), (792, 240, 22),
                    (512, 150, 18), (96, 660, 24), (928, 664, 24)):
        puff(x, y, r)                       # fluff still in the air
    opoly([(118, 868), (182, 842), (196, 898), (136, 914)], SOFA_L, 5)
    stroke([(132, 884), (184, 862)], 5, SOFA_D)
    opoly([(906, 868), (842, 842), (828, 898), (888, 914)], SOFA, 5)
    stroke([(892, 884), (840, 862)], 5, SOFA_L)
    for x, y in ((392, 946), (632, 946)):   # paw prints in the fluff
        ell(x, y, 22, 16, FLUFF_S)
        for dx in (-24, 0, 24):
            ell(x + dx, y - 24, 9, 12, FLUFF_S)


def save(path):
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * N + x * S) * 3
                for dx in range(S):
                    j = base + dx * 3
                    acc[0] += px[j]
                    acc[1] += px[j + 1]
                    acc[2] += px[j + 2]
            k = (y * 1024 + x) * 3
            out[k:k + 3] = bytes(v // (S * S) for v in acc)
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    room()
    sofa()
    dog()
    newspaper()
    foreground()
    path = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    print(path, save(path))


if __name__ == "__main__":
    main()
