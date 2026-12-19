#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A tiny twin-bell alarm clock strains on a scissor jack, trying to pry open
the eyelid of a giant, deeply asleep orange cat. The eyelid does not budge.

Standard library only. Renders at 2x supersampling with hand-rolled shape
rasterizers, box-downsamples to 1024x1024, and writes a PNG with a small
zlib/struct encoder. No text anywhere in the image.

Usage: python3 main.py [output_path]   (default: /output/entry.png)
"""

import binascii
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS
BUF = bytearray(IW * IH * 3)

# Palette
INK = (92, 50, 30)
CAT = (246, 154, 46)
CAT_DARK = (222, 116, 28)
CAT_DEEP = (196, 94, 22)
CREAM = (255, 246, 228)
PINK = (244, 130, 150)
TEAL = (18, 162, 172)
TEAL_DARK = (12, 122, 134)
RED = (224, 62, 55)
RED_DARK = (178, 40, 38)
GRAY = (150, 158, 168)
GRAY_DARK = (96, 104, 116)
BLUE = (110, 190, 235)


def s(v):
    return int(round(v * SS))


def span(y, x0, x1, color):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW, x1)
    if x1 <= x0:
        return
    i = (y * IW + x0) * 3
    BUF[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def fill_rect(x0, y0, x1, y1, color):
    for y in range(s(y0), s(y1)):
        span(y, s(x0), s(x1), color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    if rot == 0.0:
        for y in range(s(cy - ry), s(cy + ry) + 1):
            dy = (y / SS - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            span(y, s(cx - dx), s(cx + dx), color)
    else:
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        r = max(rx, ry)
        for y in range(s(cy - r), s(cy + r) + 1):
            for x in range(s(cx - r), s(cx + r) + 1):
                px, py = x / SS - cx, y / SS - cy
                u = (px * ca + py * sa) / rx
                v = (-px * sa + py * ca) / ry
                if u * u + v * v <= 1.0:
                    span(y, x, x + 1, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def alpha_ellipse(cx, cy, rx, ry, color, alpha):
    for y in range(s(cy - ry), s(cy + ry) + 1):
        if y < 0 or y >= IH:
            continue
        dy = (y / SS - cy) / ry
        if abs(dy) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        for x in range(max(0, s(cx - dx)), min(IW, s(cx + dx))):
            i = (y * IW + x) * 3
            for k in range(3):
                BUF[i + k] = int(BUF[i + k] * (1 - alpha) + color[k] * alpha)


def polygon(points, color):
    pts = [(s(x), s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(int(x0 + (y - y0) * (x1 - x0) / (y1 - y0)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def line(x0, y0, x1, y1, width, color):
    """Thick line with round caps (capsule)."""
    r = width / 2.0
    minx, maxx = min(x0, x1) - r, max(x0, x1) + r
    miny, maxy = min(y0, y1) - r, max(y0, y1) + r
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for y in range(s(miny), s(maxy) + 1):
        py = y / SS
        for x in range(s(minx), s(maxx) + 1):
            px = x / SS
            t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / length2))
            ex, ey = px - (x0 + t * dx), py - (y0 + t * dy)
            if ex * ex + ey * ey <= r * r:
                span(y, x, x + 1, color)


def outlined_line(x0, y0, x1, y1, width, color, outline=INK, extra=7):
    line(x0, y0, x1, y1, width + extra, outline)
    line(x0, y0, x1, y1, width, color)


def arc(cx, cy, r, start, end, width, color):
    steps = max(8, int(abs(end - start) * r / 40))
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2.0, color)


def bezier(p0, p1, p2, width, color):
    steps = 40
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        circle(x, y, width / 2.0, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    fill_rect(x0 + r, y0, x1 - r, y1, color)
    fill_rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def outlined_ellipse(cx, cy, rx, ry, color, outline=INK, extra=9, rot=0.0):
    ellipse(cx, cy, rx + extra, ry + extra, outline, rot)
    ellipse(cx, cy, rx, ry, color, rot)


def teardrop(cx, cy, r, color=BLUE):
    polygon([(cx - r * 0.75, cy + r * 0.35), (cx, cy - r * 1.5),
             (cx + r * 0.75, cy + r * 0.35)], color)
    circle(cx, cy + r * 0.35, r * 0.75, color)
    circle(cx - r * 0.28, cy + r * 0.2, r * 0.22, (225, 245, 255))


def draw():
    # --- dawn background gradient ---
    top, bottom = (255, 205, 155), (255, 242, 214)
    for y in range(IH):
        t = y / IH
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        span(y, 0, IW, c)

    # --- window with rising sun (top left) ---
    rounded_rect(44, 44, 436, 368, 38, (146, 96, 64))
    rounded_rect(68, 68, 412, 344, 26, (196, 228, 238))
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        line(158 + 66 * math.cos(a), 158 + 66 * math.sin(a),
             158 + 92 * math.cos(a), 158 + 92 * math.sin(a), 10, (255, 196, 92))
    outlined_ellipse(158, 158, 56, 56, (255, 208, 84), outline=(240, 168, 60), extra=6)
    for cx, cy, rx in ((300, 130, 62), (352, 142, 46), (262, 146, 42)):
        ellipse(cx, cy, rx, 26, (255, 252, 244))
    fill_rect(232, 68, 248, 344, (146, 96, 64))
    fill_rect(68, 196, 412, 212, (146, 96, 64))

    # --- bed: blanket + pillow ---
    rounded_rect(-30, 848, 1054, 1070, 40, TEAL_DARK)
    rounded_rect(-30, 848, 1054, 906, 40, TEAL)
    rounded_rect(22, 752, 612, 920, 52, INK)
    rounded_rect(32, 762, 602, 910, 46, CREAM)
    ellipse(660, 892, 330, 52, (240, 216, 182))  # cat shadow on bedding

    # --- giant cat: ears, then head filling the right ~70% ---
    polygon([(560, 320), (632, 96), (772, 238)], INK)
    polygon([(578, 306), (640, 128), (748, 238)], CAT)
    polygon([(622, 262), (650, 168), (712, 238)], PINK)
    polygon([(838, 258), (958, 88), (1024, 316)], INK)
    polygon([(856, 248), (956, 120), (1012, 306)], CAT)
    polygon([(898, 238), (954, 158), (988, 282)], PINK)

    outlined_ellipse(738, 578, 362, 348, CAT, extra=11)

    # forehead + cheek stripes
    for x0, x1 in ((648, 676), (738, 742), (828, 804)):
        bezier((x0, 292), ((x0 + x1) / 2, 330), (x1, 372), 17, CAT_DARK)
    for y0, y1 in ((620, 648), (700, 716)):
        bezier((1012, y0), (952, (y0 + y1) / 2), (912, y1), 15, CAT_DARK)
    bezier((452, 640), (496, 656), (528, 690), 14, CAT_DARK)

    # muzzle, nose, mouth
    ellipse(698, 718, 98, 72, CREAM)
    ellipse(818, 718, 98, 72, CREAM)
    polygon([(714, 646), (802, 646), (758, 706)], INK)
    polygon([(724, 654), (792, 654), (758, 696)], PINK)
    ellipse(744, 664, 16, 8, (255, 196, 208))
    bezier((758, 700), (724, 742), (686, 728), 9, INK)
    bezier((758, 700), (792, 742), (830, 728), 9, INK)

    # whiskers (right side long, left side short to stay clear of the jack)
    for (x0, y0, x1, y1) in ((852, 692, 1016, 656), (858, 722, 1020, 724),
                             (846, 752, 1002, 792)):
        line(x0, y0, x1, y1, 7, (255, 244, 220))
    for (x0, y0, x1, y1) in ((664, 692, 540, 664), (658, 726, 548, 736)):
        line(x0, y0, x1, y1, 7, (255, 244, 220))

    # sleepy eyelid bulges + firmly shut eyes
    for cx in (568, 878):
        ellipse(cx, 508, 80, 44, CAT_DARK)
        ellipse(cx, 500, 72, 38, (238, 140, 40))
        arc(cx, 498, 64, 18, 162, 15, INK)          # closed eye curve
        arc(cx, 486, 84, 205, 335, 8, CAT_DEEP)     # eyelid crease above

    # snore bubbles drifting from the muzzle
    alpha_ellipse(848, 688, 27, 25, (170, 220, 245), 0.55)
    arc(848, 688, 27, 0, 360, 6, (120, 190, 225))
    alpha_ellipse(932, 638, 64, 60, (170, 220, 245), 0.5)
    arc(932, 638, 62, 0, 360, 7, (120, 190, 225))
    ellipse(908, 612, 18, 11, (240, 252, 255))

    # --- scissor jack under the left eyelid (eyelid not budging) ---
    rounded_rect(448, 786, 618, 824, 12, INK)
    rounded_rect(456, 792, 610, 818, 9, GRAY_DARK)
    outlined_line(486, 792, 602, 588, 25, GRAY, extra=8)
    outlined_line(602, 792, 486, 588, 25, GRAY, extra=8)
    for cx, cy in ((486, 792), (602, 792), (486, 588), (602, 588)):
        circle(cx, cy, 17, GRAY_DARK)
        circle(cx, cy, 8, CREAM)
    line(448, 690, 640, 690, 13, INK)               # screw shaft
    outlined_ellipse(544, 690, 27, 27, RED, extra=7)  # pivot
    circle(544, 690, 10, CREAM)
    # top pad pressing up under the eyelid
    rounded_rect(492, 556, 640, 594, 12, INK)
    rounded_rect(500, 562, 632, 588, 9, RED)
    # compression marks where pad meets the unmoved eyelid
    for x in (528, 566, 604):
        line(x, 540, x, 556, 7, CAT_DEEP)
    # crank handle reaching left toward the clock
    outlined_line(448, 690, 424, 636, 13, GRAY_DARK, outline=INK, extra=6)
    outlined_line(424, 636, 376, 646, 15, RED, outline=INK, extra=6)
    # strain / shaking arcs around the jack
    arc(544, 690, 118, 150, 205, 8, (200, 120, 70))
    arc(544, 690, 142, 155, 200, 8, (200, 120, 70))

    # --- tiny alarm clock, leaning in and straining ---
    # legs + feet braced on the pillow
    outlined_line(198, 772, 168, 838, 19, TEAL_DARK, extra=7)
    outlined_line(322, 772, 358, 838, 19, TEAL_DARK, extra=7)
    outlined_ellipse(156, 848, 44, 21, RED, extra=7)
    outlined_ellipse(372, 848, 44, 21, RED, extra=7)
    # braced left arm
    outlined_line(146, 706, 76, 772, 20, TEAL, extra=7)
    outlined_ellipse(70, 780, 24, 24, CREAM, extra=7)
    # bell stems, bells, hammer
    outlined_line(196, 548, 156, 500, 15, GRAY_DARK, extra=6)
    outlined_line(322, 548, 362, 500, 15, GRAY_DARK, extra=6)
    outlined_ellipse(146, 478, 74, 43, RED, extra=8, rot=-34)
    outlined_ellipse(372, 478, 74, 43, RED, extra=8, rot=34)
    ellipse(128, 462, 30, 14, (255, 150, 140), rot=-34)
    ellipse(390, 462, 30, 14, (255, 150, 140), rot=34)
    line(259, 512, 259, 452, 13, INK)
    outlined_ellipse(259, 438, 22, 22, RED_DARK, extra=6)
    # body + face
    outlined_ellipse(259, 656, 134, 134, TEAL, extra=11)
    outlined_ellipse(259, 656, 107, 107, CREAM, outline=TEAL_DARK, extra=6)
    for i in range(12):                              # tick dots, no numerals
        a = math.radians(i * 30)
        circle(259 + 88 * math.cos(a), 656 + 88 * math.sin(a), 6, INK)
    ellipse(188, 700, 24, 15, (250, 178, 178))       # flushed cheeks
    ellipse(330, 700, 24, 15, (250, 178, 178))
    # squeezed-shut straining eyes (chevrons)
    line(178, 606, 208, 622, 11, INK)
    line(208, 622, 178, 638, 11, INK)
    line(340, 606, 310, 622, 11, INK)
    line(310, 622, 340, 638, 11, INK)
    # clock hands between the eyes, pointing at wake-up time
    line(259, 656, 259, 578, 12, INK)
    line(259, 656, 302, 694, 14, INK)
    outlined_ellipse(259, 656, 15, 15, RED, extra=5)
    # grimacing mouth with clenched teeth
    rounded_rect(216, 716, 302, 748, 12, INK)
    rounded_rect(224, 722, 294, 742, 8, (255, 255, 255))
    for x in (242, 259, 276):
        line(x, 722, x, 742, 5, INK)
    line(224, 732, 294, 732, 5, INK)
    # right arm hauling on the crank grip
    outlined_line(382, 688, 404, 650, 20, TEAL, extra=7)
    outlined_ellipse(398, 646, 25, 25, CREAM, extra=7)
    line(384, 632, 412, 660, 7, INK)                # gripping fingers

    # sweat drops flying off the clock
    teardrop(92, 560, 20)
    teardrop(428, 552, 18)
    teardrop(104, 668, 16)
    teardrop(446, 726, 15)

    # ringing arcs around the bells + body shake arcs
    arc(146, 478, 104, 150, 235, 9, (216, 110, 60))
    arc(146, 478, 132, 158, 228, 9, (216, 110, 60))
    arc(372, 478, 104, -55, 30, 9, (216, 110, 60))
    arc(372, 478, 132, -48, 22, 9, (216, 110, 60))
    arc(259, 656, 168, 130, 190, 9, (216, 110, 60))
    arc(259, 656, 168, -10, 50, 9, (216, 110, 60))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        row0 = (2 * y) * IW * 3
        row1 = (2 * y + 1) * IW * 3
        o = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for k in range(3):
                out[o + k] = (BUF[i0 + k] + BUF[i0 + 3 + k]
                              + BUF[i1 + k] + BUF[i1 + 3 + k] + 2) // 4
            o += 3
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    write_png(out_path, downsample())


if __name__ == "__main__":
    main()
