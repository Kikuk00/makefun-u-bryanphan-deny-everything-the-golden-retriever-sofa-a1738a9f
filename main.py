#!/usr/bin/env python3
"""Deny Everything: a golden retriever, a burst sofa cushion, total innocence.

Stdlib-only editorial cartoon. Shapes are scanline-filled polygons rendered
at 2x supersampling and box-downsampled to 1024x1024 for anti-aliasing,
then written with a hand-rolled PNG encoder (zlib + struct).
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024
SW = SH = W * SS
px = bytearray(SW * SH * 3)
_color_cache = {}


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (1, 3, 5))


# palette
INK = C("#38220f")
WALL_T, WALL_B = C("#0f4a56"), C("#1c6a70")
FLOOR_T, FLOOR_B = C("#9a6535"), C("#7c4c24")
SOFA, SOFA_L, SOFA_D = C("#a83a2e"), C("#bc4c3a"), C("#8c2e24")
SOFA_XD = C("#71241c")
CREAM = C("#f9e7bd")
FLUFF, FLUFF_SH, FLUFF_LINE = C("#ffffff"), C("#cfdde2"), C("#a9c2c9")
GOLD, GOLD_L, GOLD_D, GOLD_XD = C("#e0a23a"), C("#f2bc55"), C("#c07f24"), C("#9a621a")
MUZZLE = C("#fbe9c0")
NOSE = C("#33231c")
RED = C("#c62f3b")
MUSTARD = C("#e3a81c")
TEAL_ACC = C("#2a9d8f")


def _span(y, x0, x1, col):
    if x1 <= x0 or y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW, x1)
    if x1 <= x0:
        return
    key = (col, x1 - x0)
    data = _color_cache.get(key)
    if data is None:
        data = bytes(col) * (x1 - x0)
        if len(_color_cache) < 4000:
            _color_cache[key] = data
    i = (y * SW + x0) * 3
    px[i:i + len(data)] = data


def fill_poly(pts, col):
    """Scanline polygon fill; pts in output (1024) coordinates."""
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(math.floor(min(ys)))), min(SH - 1, int(math.ceil(max(ys))))
    edges = []
    n = len(pts)
    for i in range(n):
        x1, yy1 = pts[i]
        x2, yy2 = pts[(i + 1) % n]
        if yy1 != yy2:
            edges.append((x1, yy1, x2, yy2))
    for y in range(y0, y1 + 1):
        cy = y + 0.5
        xs = []
        for x1, yy1, x2, yy2 in edges:
            if (yy1 <= cy < yy2) or (yy2 <= cy < yy1):
                xs.append(x1 + (cy - yy1) * (x2 - x1) / (yy2 - yy1))
        if len(xs) < 2:
            continue
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(math.ceil(xs[i])), int(math.ceil(xs[i + 1])), col)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, seg=40, a0=0.0, a1=2 * math.pi):
    cr, sr = math.cos(rot), math.sin(rot)
    out = []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    return out


def ellipse(cx, cy, rx, ry, col, rot=0.0, seg=40):
    fill_poly(ellipse_pts(cx, cy, rx, ry, rot, seg), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col, seg=32)


def rrect(x, y, w, h, r, col, rot=0.0):
    cx, cy = x + w / 2, y + h / 2
    pts = []
    for ccx, ccy, a0 in ((x + w - r, y + r, -math.pi / 2), (x + w - r, y + h - r, 0),
                         (x + r, y + h - r, math.pi / 2), (x + r, y + r, math.pi)):
        for i in range(9):
            a = a0 + (math.pi / 2) * i / 8
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    if rot:
        cr, sr = math.cos(rot), math.sin(rot)
        pts = [(cx + (a - cx) * cr - (b - cy) * sr,
                cy + (a - cx) * sr + (b - cy) * cr) for a, b in pts]
    fill_poly(pts, col)
    return pts


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def shape(*segs):
    """Join bezier segments (each a list of points) into one outline."""
    out = []
    for s in segs:
        out.extend(s[:-1] if out else s)
    return out


def ribbon(pts, width, col, closed=False):
    """Thick stroke as an offset ribbon polygon, round joints/caps."""
    pts = list(pts)
    if closed:
        pts = pts + [pts[0]]
    left, right = [], []
    n = len(pts)
    for i in range(n):
        if closed:
            p_prev, p_next = pts[(i - 1) % (n - 1)], pts[(i + 1) % (n - 1)] if i < n - 1 else pts[1]
            if i == n - 1:
                p_prev, p_next = pts[n - 2], pts[1]
        else:
            p_prev = pts[max(0, i - 1)]
            p_next = pts[min(n - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        left.append((pts[i][0] + nx, pts[i][1] + ny))
        right.append((pts[i][0] - nx, pts[i][1] - ny))
    fill_poly(left + right[::-1], col)
    if not closed:
        circle(pts[0][0], pts[0][1], width / 2, col)
        circle(pts[-1][0], pts[-1][1], width / 2, col)


def line(p1, p2, width, col):
    ribbon([p1, p2], width, col)


def arc(cx, cy, rx, ry, a0, a1, width, col, rot=0.0, n=28):
    ribbon(ellipse_pts(cx, cy, rx, ry, rot, n, a0, a1), width, col)


def outlined_ellipse(cx, cy, rx, ry, col, rot=0.0, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)


def cloud(circles, shadow=True, arcs=True):
    """A puff of cushion stuffing: shadow layer, white lobes, grey creases."""
    if shadow:
        for cx, cy, r in circles:
            circle(cx, cy + r * 0.22, r * 0.96, FLUFF_SH)
    for cx, cy, r in circles:
        circle(cx, cy, r, FLUFF)
    if arcs:
        for cx, cy, r in circles[::2]:
            if r > 26:
                arc(cx, cy + r * 0.1, r * 0.62, r * 0.5,
                    math.radians(25), math.radians(140), 4, FLUFF_LINE)


def tuft(cx, cy, s, seed):
    rng = random.Random(seed)
    cs = [(cx, cy, s)]
    for _ in range(5):
        a = rng.uniform(0, 2 * math.pi)
        d = s * rng.uniform(0.55, 0.95)
        cs.append((cx + d * math.cos(a), cy + d * math.sin(a) * 0.75,
                   s * rng.uniform(0.45, 0.7)))
    cloud(cs)


def star(cx, cy, r, col):
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    fill_poly(pts, col)


def gradient(y0, y1, top, bot):
    for y in range(int(y0 * SS), int(y1 * SS)):
        t = (y / SS - y0) / max(1.0, (y1 - y0))
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _span(y, 0, SW, col)


# ---------------------------------------------------------------- scene
def draw():
    rng = random.Random(20261215)
    # wall + floor
    gradient(0, 800, WALL_T, WALL_B)
    gradient(800, 1024, FLOOR_T, FLOOR_B)
    # subtle wall dots
    for gy in range(60, 760, 92):
        for gx in range(46 + (gy // 92 % 2) * 46, 1024, 92):
            circle(gx, gy, 5, C("#18565f"))
    # floor planks
    for i, fy in enumerate((838, 884, 936, 992)):
        line((0, fy), (1024, fy), 4, C("#6e421e"))
    for fx in (140, 420, 700, 940):
        line((fx, 800), (fx - 60, 1024), 4, C("#6e421e"))
    rrect(0, 776, 1024, 26, 4, C("#0d3d47"))          # baseboard
    # rug
    ellipse(512, 946, 452, 82, C("#7e2a35"))
    ellipse(512, 946, 452, 82, C("#7e2a35"))
    arc(512, 946, 410, 68, 0, 2 * math.pi, 7, C("#c98a4b"))
    arc(512, 946, 350, 54, 0, 2 * math.pi, 5, C("#a8543f"))

    # crooked picture (left)
    pic = rrect(58, 108, 216, 158, 8, C("#5a3a1e"), rot=-0.13)
    rrect(74, 124, 184, 126, 5, CREAM, rot=-0.13)
    rrect(88, 138, 156, 98, 4, C("#8fc7c9"), rot=-0.13)
    circle(128, 168, 17, MUSTARD)
    fill_poly([(92, 232), (150, 178), (196, 232)], C("#2a7d6b"))
    fill_poly([(160, 232), (212, 186), (244, 232)], C("#1f6355"))
    line((196, 140), (214, 176), 3, C("#5a3a1e"))     # crack
    line((214, 176), (200, 204), 3, C("#5a3a1e"))

    # crooked clock (right)
    outlined_ellipse(862, 186, 74, 74, CREAM, ow=7)
    for i in range(12):
        a = i * math.pi / 6
        line((862 + 58 * math.cos(a), 186 + 58 * math.sin(a)),
             (862 + 66 * math.cos(a), 186 + 66 * math.sin(a)), 5, INK)
    line((862, 186), (862, 140), 8, INK)
    line((862, 186), (900, 204), 8, INK)
    circle(862, 186, 8, RED)

    # sofa shadow
    ellipse(512, 902, 462, 58, C("#5e3a1a"))
    # sofa back + back cushions
    back = rrect(104, 398, 816, 372, 76, INK)
    rrect(112, 406, 800, 356, 70, SOFA)
    rrect(146, 436, 330, 258, 44, SOFA_L)
    rrect(548, 436, 330, 258, 44, SOFA_L)
    for bx, by in ((228, 512), (311, 512), (394, 512), (630, 512), (713, 512), (796, 512),
                   (228, 612), (394, 612), (630, 612), (796, 612)):
        circle(bx, by, 9, SOFA_D)
        circle(bx - 2, by - 2, 3, C("#d4705c"))
    # seat base / front panel
    rrect(146, 716, 732, 172, 42, INK)
    rrect(154, 724, 716, 156, 38, SOFA_D)
    line((170, 762), (854, 762), 6, SOFA_XD)
    for lx in (196, 800):
        rrect(lx, 880, 30, 44, 8, C("#4a2c14"))
    # torn cushion back flaps bursting behind the dog
    for flap, col in (
        ([(352, 736), (222, 612), (292, 648), (252, 522), (356, 624), (392, 712)], SOFA_L),
        ([(672, 736), (802, 612), (732, 648), (772, 522), (668, 624), (632, 712)], SOFA_L),
        ([(366, 712), (282, 612), (340, 642), (338, 552), (420, 646)], CREAM),
        ([(658, 712), (742, 612), (684, 642), (686, 552), (604, 646)], CREAM),
    ):
        fill_poly(flap, INK)
        cx = sum(p[0] for p in flap) / len(flap)
        cy = sum(p[1] for p in flap) / len(flap)
        fill_poly([(cx + (x - cx) * 0.9, cy + (y - cy) * 0.9) for x, y in flap], col)

    # tail sweeping out to the right, cream tip
    tail = bez((660, 780), (820, 800), (908, 712), (892, 592), 28)
    ribbon(tail, 96, INK)
    ribbon(tail, 80, GOLD_D)
    ribbon(bez((700, 772), (830, 778), (896, 700), (888, 606), 24), 44, GOLD)
    tuft(892, 586, 34, 7)  # fluff caught on the tail tip

    # haunches
    outlined_ellipse(352, 742, 128, 142, GOLD, rot=0.28, ow=6)
    outlined_ellipse(672, 742, 128, 142, GOLD, rot=-0.28, ow=6)
    ellipse(330, 716, 74, 96, GOLD_L, rot=0.3)
    ellipse(694, 716, 74, 96, GOLD_D, rot=-0.3)

    # body
    body = shape(
        bez((398, 452), (338, 560), (322, 700), (348, 806)),
        bez((348, 806), (420, 852), (604, 852), (676, 806)),
        bez((676, 806), (702, 700), (686, 560), (626, 452)),
        bez((626, 452), (560, 420), (464, 420), (398, 452)),
    )
    fill_poly(body, GOLD)
    # right-side shading + left highlight
    fill_poly(shape(bez((596, 470), (660, 580), (664, 720), (640, 806)),
                    bez((640, 806), (596, 830), (566, 800), (572, 700)),
                    bez((572, 700), (576, 580), (582, 510), (596, 470))), GOLD_D)
    fill_poly(shape(bez((424, 480), (376, 590), (372, 710), (392, 792)),
                    bez((392, 792), (424, 806), (438, 740), (436, 630)),
                    bez((436, 630), (434, 545), (430, 505), (424, 480))), GOLD_L)
    ribbon(body, 9, INK, closed=True)
    # cream chest ruff (zigzag)
    chest = [(512, 492)]
    for i in range(7):
        t = i / 6
        chest.append((512 - 88 + 26 * t + (16 if i % 2 else -6), 520 + 218 * t))
    chest.append((512, 772))
    for i in range(6, -1, -1):
        t = i / 6
        chest.append((512 + 88 - 26 * t - (16 if i % 2 else -6), 520 + 218 * t))
    fill_poly(chest, MUZZLE)
    for fy in (580, 650, 716):
        arc(512, fy, 44, 30, math.radians(20), math.radians(160), 5, C("#e8cf96"))

    # left front leg planted in the fluff
    leg = shape(bez((404, 612), (392, 700), (398, 780), (410, 824)),
                bez((410, 824), (446, 842), (482, 836), (488, 812)),
                bez((488, 812), (490, 720), (484, 650), (470, 606)),
                bez((470, 606), (446, 590), (416, 592), (404, 612)))
    fill_poly(leg, GOLD_L)
    ribbon(leg, 8, INK, closed=True)

    # raised right paw: swearing innocence
    ribbon(bez((632, 566), (716, 612), (752, 640), (764, 586), 20), 92, INK)
    ribbon(bez((632, 566), (716, 612), (752, 640), (764, 586), 20), 76, GOLD)
    ribbon(bez((764, 600), (772, 540), (776, 510), (778, 492), 16), 84, INK)
    ribbon(bez((764, 600), (772, 540), (776, 510), (778, 492), 16), 68, GOLD_L)
    outlined_ellipse(782, 442, 60, 72, GOLD_L, rot=0.1, ow=6)
    # paw pads facing the viewer
    ellipse(782, 466, 30, 24, C("#8a4b3a"))
    for tx, ty in ((744, 416), (782, 402), (820, 416)):
        ellipse(tx, ty, 14, 18, C("#8a4b3a"))
    ellipse(782, 466, 18, 13, C("#a86a52"))

    # ears (long, floppy, wavy) - wide enough to clear the head silhouette
    for sgn in (-1, 1):
        cx = 512 + sgn * 196
        ear = shape(
            bez((512 + sgn * 96, 200), (cx + sgn * 78, 238), (cx + sgn * 72, 404),
                (cx + sgn * 22, 528)),
            bez((cx + sgn * 22, 528), (cx - sgn * 30, 566), (cx - sgn * 76, 512),
                (cx - sgn * 70, 416)),
            bez((cx - sgn * 70, 416), (cx - sgn * 84, 330), (cx - sgn * 52, 244),
                (512 + sgn * 96, 200)),
        )
        fill_poly(ear, GOLD_D)
        ribbon(ear, 9, INK, closed=True)
        inner = shape(
            bez((cx + sgn * 30, 282), (cx + sgn * 48, 378), (cx + sgn * 26, 472),
                (cx - sgn * 16, 508)),
            bez((cx - sgn * 16, 508), (cx - sgn * 44, 424), (cx - sgn * 40, 328),
                (cx + sgn * 30, 282)),
        )
        fill_poly(inner, GOLD_XD)
        for wy in (336, 406, 468):
            arc(cx + sgn * 6, wy, 38, 46, math.radians(60), math.radians(150),
                5, C("#7c4d12"))

    # head
    head = shape(
        bez((512, 168), (626, 168), (706, 244), (702, 356)),
        bez((702, 356), (700, 452), (640, 522), (556, 540)),
        bez((556, 540), (528, 546), (496, 546), (468, 540)),
        bez((468, 540), (384, 522), (324, 452), (322, 356)),
        bez((322, 356), (318, 244), (398, 168), (512, 168)),
    )
    fill_poly(head, GOLD)
    ellipse(512, 252, 128, 74, GOLD_L)                    # forehead light
    ellipse(648, 392, 56, 104, GOLD_D, rot=-0.2)          # cheek shade
    ribbon(head, 9, INK, closed=True)

    # muzzle, nose, guilty smirk
    outlined_ellipse(512, 448, 122, 84, MUZZLE, ow=5)
    ellipse(512, 412, 54, 38, NOSE)
    ellipse(494, 398, 17, 10, C("#7a6258"), rot=-0.5)
    line((512, 448), (512, 472), 7, INK)
    ribbon(bez((512, 472), (486, 492), (452, 494), (436, 478), 16), 8, INK)
    ribbon(bez((512, 472), (546, 496), (584, 490), (596, 464), 16), 8, INK)
    fill_poly([(556, 490), (578, 486), (568, 510)], C("#ffffff"))  # one tooth
    ribbon([(556, 490), (578, 486), (568, 510), (556, 490)], 4, INK)
    for dx, dy in ((-72, -6), (-52, 8), (66, -2), (84, 12)):
        circle(512 + dx, 452 + dy, 3.5, C("#c9a86a"))     # whisker dots
    ellipse(386, 438, 30, 17, C("#eda06a"))               # blush
    ellipse(638, 438, 30, 17, C("#eda06a"))

    # eyes: side-eye to the left, half-lidded, brows raised in innocence
    for ex, brow_y in ((432, 262), (592, 276)):
        outlined_ellipse(ex, 344, 37, 30, C("#ffffff"), ow=5)
        circle(ex - 13, 348, 17, C("#5a3418"))            # iris shoved left
        circle(ex - 14, 349, 9, C("#1c1008"))
        circle(ex - 19, 341, 5, C("#ffffff"))
        # heavy upper lid
        fill_poly(ellipse_pts(ex, 336, 39, 30, 0, 24, math.pi, 2 * math.pi)
                  + [(ex + 39, 336), (ex - 39, 336)], GOLD_D)
        arc(ex, 340, 40, 32, math.radians(195), math.radians(345), 8, INK)
        # raised brow
        ribbon(bez((ex - 44, brow_y + 16), (ex - 16, brow_y - 14),
                   (ex + 22, brow_y - 16), (ex + 46, brow_y + 8), 18), 11, GOLD_XD)

    # collar + tag
    ribbon(bez((414, 522), (470, 562), (554, 562), (610, 522), 24), 30, INK)
    ribbon(bez((414, 522), (470, 562), (554, 562), (610, 522), 24), 20, RED)
    outlined_ellipse(512, 574, 24, 24, MUSTARD, ow=4)
    circle(512, 578, 7, C("#a8740e"))
    for tx, ty in ((500, 564), (512, 560), (524, 564)):
        circle(tx, ty, 3.5, C("#a8740e"))

    # crooked halo + fluff tuft worn like a hat
    arc(512, 128, 122, 32, 0, 2 * math.pi, 17, INK, rot=-0.1)
    arc(512, 128, 122, 32, 0, 2 * math.pi, 11, C("#ffd94d"), rot=-0.1)
    star(356, 116, 20, C("#ffe9a3"))
    star(676, 96, 15, C("#ffe9a3"))
    tuft(462, 178, 40, 11)
    tuft(640, 452, 22, 12)                                # stuck to cheek
    tuft(566, 396, 15, 13)                                # on the nose edge

    # armrests (front of tail / haunch edges)
    for ax in (58, 794):
        rrect(ax, 540, 172, 336, 66, INK)
        rrect(ax + 8, 548, 156, 320, 60, SOFA)
        ellipse(ax + 86, 586, 72, 40, SOFA_L)
        arc(ax + 86, 640, 58, 150, math.radians(100), math.radians(260), 6, SOFA_D)
        circle(ax + 86, 700, 9, SOFA_D)

    # tail draped over the left armrest, cream tip up
    tail2 = bez((336, 812), (196, 836), (138, 748), (196, 656), 28)
    ribbon(tail2, 84, INK)
    ribbon(tail2, 68, GOLD_D)
    ribbon(bez((322, 800), (210, 812), (162, 742), (202, 670), 24), 36, GOLD)
    ellipse(202, 652, 32, 46, GOLD_L, rot=0.4)
    ribbon(ellipse_pts(202, 652, 32, 46, 0.4, 28), 7, INK, closed=True)
    ellipse(196, 638, 16, 30, MUZZLE, rot=0.4)
    for fy in (624, 648, 672):
        line((186, fy), (214, fy + 10), 5, GOLD_XD)

    # ---- exploded fluff: the great drift the dog sits in
    mound = []
    for i in range(46):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.uniform(0, 1))
        mound.append((512 + rr * 330 * math.cos(a),
                      838 + rr * 62 * math.sin(a) - 26 * (1 - rr),
                      rng.uniform(34, 72)))
    mound.sort(key=lambda c: c[1])
    cloud(mound)
    # drifts spilling to the floor, left and right
    for cx0, seed in ((168, 21), (856, 22)):
        r2 = random.Random(seed)
        cs = [(cx0 + r2.uniform(-95, 95), 928 + r2.uniform(-30, 34),
               r2.uniform(30, 62)) for _ in range(16)]
        cs.sort(key=lambda c: c[1])
        cloud(cs)
    cloud([(512 + rng.uniform(-260, 260), 962 + rng.uniform(-16, 26),
            rng.uniform(26, 50)) for _ in range(12)])

    # planted paw sunk into the fluff
    outlined_ellipse(446, 834, 56, 36, GOLD_L, ow=6)
    for tx in (418, 446, 474):
        circle(tx, 858, 13, GOLD_L)
        arc(tx, 858, 13, 13, math.radians(10), math.radians(170), 5, GOLD_XD)
    # haunch paws peeking out sideways
    outlined_ellipse(288, 856, 52, 32, GOLD, rot=0.25, ow=6)
    outlined_ellipse(736, 856, 52, 32, GOLD, rot=-0.25, ow=6)
    for tx in (266, 292, 318):
        arc(tx, 876, 12, 12, math.radians(10), math.radians(170), 5, GOLD_XD)
    for tx in (706, 732, 758):
        arc(tx, 876, 12, 12, math.radians(10), math.radians(170), 5, GOLD_XD)
    tuft(446, 866, 30, 51)      # fluff burying the paw bottoms
    tuft(288, 884, 26, 52)
    tuft(736, 884, 26, 53)

    # torn fabric flaps in front, cream lining + stitching
    for flap in (
        [(352, 872), (204, 806), (272, 838), (222, 752), (344, 806), (378, 856)],
        [(672, 872), (820, 806), (752, 838), (802, 752), (680, 806), (646, 856)],
    ):
        fill_poly(flap, INK)
        cx = sum(p[0] for p in flap) / len(flap)
        cy = sum(p[1] for p in flap) / len(flap)
        mid = [(cx + (x - cx) * 0.93, cy + (y - cy) * 0.93) for x, y in flap]
        fill_poly(mid, SOFA_L)
        lining = [(cx + (x - cx) * 0.44, cy + 10 + (y - cy) * 0.44) for x, y in flap]
        fill_poly(lining, CREAM)          # torn-open cream lining
        for i in range(len(mid)):
            p1, p2 = mid[i], mid[(i + 1) % len(mid)]
            for t in (0.2, 0.5, 0.8):
                circle(p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t,
                       3.2, CREAM)
    tuft(300, 866, 38, 61)      # fluff burying the flap bases
    tuft(724, 866, 38, 62)

    # fallen burst throw pillow, bottom-left foreground
    rrect(58, 866, 188, 122, 42, INK, rot=-0.24)
    rrect(66, 874, 172, 106, 38, MUSTARD, rot=-0.24)
    inner_seam = rrect(88, 892, 128, 70, 26, MUSTARD, rot=-0.24)
    ribbon(inner_seam, 6, C("#c98a12"), closed=True)
    for sx in (112, 152, 192):
        line((sx, 892), (sx - 22, 962), 10, C("#c62f3b"))
    circle(152, 927, 10, C("#c98a12"))
    circle(152, 927, 4, C("#8a5f08"))
    tuft(240, 882, 34, 31)
    # fabric shard, bottom-right
    shard = [(792, 952), (884, 884), (918, 962), (846, 990)]
    fill_poly(shard, INK)
    fill_poly([(800, 948), (882, 892), (908, 956), (848, 980)], SOFA_L)
    tuft(884, 900, 30, 32)

    # airborne fluff + drift arcs
    for cx, cy, s, seed in ((196, 392, 30, 41), (828, 330, 34, 42), (742, 196, 24, 43),
                            (268, 232, 22, 44), (140, 640, 26, 45), (896, 540, 24, 46),
                            (606, 120, 18, 47), (392, 96, 16, 48)):
        tuft(cx, cy, s, seed)
    for cx, cy, r, a0 in ((250, 470, 60, 200), (790, 262, 54, 300), (180, 716, 48, 160)):
        arc(cx, cy, r, r * 0.6, math.radians(a0), math.radians(a0 + 80),
            5, C("#7fb6ba"))

    # a few loose feathers of stuffing on the rug
    for fx, fy in ((360, 972), (640, 986), (512, 1000), (210, 986), (820, 976)):
        tuft(fx, fy, 16, int(fx))


def downsample():
    out = bytearray(W * H * 3)
    src = px
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = r0 + SW * 3
        o = y * W * 3
        for x in range(W):
            i = r0 + x * 6
            j = r1 + x * 6
            out[o] = (src[i] + src[i + 3] + src[j] + src[j + 3] + 2) >> 2
            out[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4] + 2) >> 2
            out[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5] + 2) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR")
               or os.environ.get("OUTPUT_DIR") or "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
