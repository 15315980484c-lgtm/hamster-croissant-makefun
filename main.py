#!/usr/bin/env python3
"""Wordless comedy scene: a tiny hamster drags a giant croissant.

Pure Python standard library. The renderer draws a 1024x1024 PNG pixel by
pixel (no PIL needed) and, when run as a script, copies the bundled
``entry.png`` to ``/output/entry.png`` -- or regenerates it there if the
bundled copy is missing. It never writes beside the script.
"""

import math
import os
import random
import shutil
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
OUTPUT_PATH = "/output/entry.png"

# Warm storybook palette (RGB tuples).
CREAM = (255, 243, 214)
WALL_TOP = (255, 236, 199)
WALL_BOTTOM = (247, 205, 154)
TILE_LINE = (232, 190, 138)
SKY = (168, 220, 240)
SKY_DEEP = (116, 190, 226)
SUN = (255, 214, 90)
HILL = (140, 205, 140)
CURTAIN = (214, 84, 84)
WOOD = (196, 132, 74)
WOOD_DARK = (158, 98, 52)
WOOD_LIGHT = (222, 166, 102)
OUTLINE = (96, 54, 32)
CROISSANT_DARK = (146, 82, 30)
CROISSANT = (216, 138, 52)
CROISSANT_LIGHT = (242, 178, 84)
CROISSANT_PALE = (252, 210, 130)
HAMSTER = (240, 178, 110)
HAMSTER_DARK = (205, 132, 70)
HAMSTER_CREAM = (255, 238, 210)
PINK = (244, 150, 160)
BLUSH = (248, 170, 160)
RED = (205, 62, 62)
ROPE = (150, 108, 62)
ROPE_DARK = (112, 78, 42)
TEAL = (74, 160, 158)
LEAF = (92, 168, 96)
LEAF_DARK = (64, 132, 74)
WHITE = (255, 252, 244)
BLACK = (48, 32, 26)
SWEAT = (110, 190, 235)
SHADOW = (120, 72, 40)


class Canvas:
    """A tiny RGB canvas with shape helpers and PNG export."""

    def __init__(self, width=WIDTH, height=HEIGHT):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)

    def blend(self, x, y, color, alpha=1.0):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            if alpha >= 1.0:
                self.pixels[i:i + 3] = bytes(color)
            elif alpha > 0.0:
                keep = 1.0 - alpha
                self.pixels[i] = int(self.pixels[i] * keep + color[0] * alpha)
                self.pixels[i + 1] = int(self.pixels[i + 1] * keep + color[1] * alpha)
                self.pixels[i + 2] = int(self.pixels[i + 2] * keep + color[2] * alpha)

    def fill_rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, int(y0)), min(self.height, int(y1))):
            for x in range(max(0, int(x0)), min(self.width, int(x1))):
                self.blend(x, y, color, alpha)

    def vertical_gradient(self, y0, y1, top, bottom):
        span = max(1, y1 - y0)
        for y in range(max(0, y0), min(self.height, y1)):
            t = (y - y0) / span
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
            row = bytes(color) * self.width
            start = y * self.width * 3
            self.pixels[start:start + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color, angle=0.0, alpha=1.0):
        """Filled ellipse, optionally rotated by ``angle`` degrees."""
        rad = math.radians(angle)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        reach = int(max(rx, ry)) + 2
        for y in range(int(cy) - reach, int(cy) + reach + 1):
            for x in range(int(cx) - reach, int(cx) + reach + 1):
                dx, dy = x - cx, y - cy
                local_x = dx * cos_a + dy * sin_a
                local_y = -dx * sin_a + dy * cos_a
                if (local_x / rx) ** 2 + (local_y / ry) ** 2 <= 1.0:
                    self.blend(x, y, color, alpha)

    def ellipse_ring(self, cx, cy, rx, ry, width, color, angle=0.0, alpha=1.0,
                     start_deg=0.0, end_deg=360.0):
        rad = math.radians(angle)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        reach = int(max(rx, ry)) + int(width) + 2
        inner = max(0.0, 1.0 - width / max(1.0, min(rx, ry)))
        for y in range(int(cy) - reach, int(cy) + reach + 1):
            for x in range(int(cx) - reach, int(cx) + reach + 1):
                dx, dy = x - cx, y - cy
                local_x = dx * cos_a + dy * sin_a
                local_y = -dx * sin_a + dy * cos_a
                norm = (local_x / rx) ** 2 + (local_y / ry) ** 2
                if inner * inner <= norm <= 1.0:
                    if end_deg - start_deg < 360.0:
                        deg = math.degrees(math.atan2(local_y / ry, local_x / rx)) % 360.0
                        lo, hi = start_deg % 360.0, end_deg % 360.0
                        inside = lo <= deg <= hi if lo <= hi else (deg >= lo or deg <= hi)
                        if not inside:
                            continue
                    self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha=alpha)

    def capsule(self, x1, y1, x2, y2, width, color, alpha=1.0):
        """Thick line segment with round caps."""
        radius = width / 2.0
        min_x, max_x = int(min(x1, x2) - radius - 1), int(max(x1, x2) + radius + 2)
        min_y, max_y = int(min(y1, y2) - radius - 1), int(max(y1, y2) + radius + 2)
        dx, dy = x2 - x1, y2 - y1
        length_sq = dx * dx + dy * dy or 1.0
        for y in range(min_y, max_y):
            for x in range(min_x, max_x):
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length_sq))
                px, py = x1 + t * dx, y1 + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= radius * radius:
                    self.blend(x, y, color, alpha)

    def polyline(self, points, width, color, alpha=1.0):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.capsule(x1, y1, x2, y2, width, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        min_x = int(min(p[0] for p in points))
        max_x = int(max(p[0] for p in points)) + 1
        min_y = int(min(p[1] for p in points))
        max_y = int(max(p[1] for p in points)) + 1
        count = len(points)
        for y in range(min_y, max_y):
            for x in range(min_x, max_x):
                inside = False
                j = count - 1
                for i in range(count):
                    xi, yi = points[i]
                    xj, yj = points[j]
                    if (yi > y) != (yj > y):
                        cross_x = xi + (y - yi) * (xj - xi) / (yj - yi)
                        if x < cross_x:
                            inside = not inside
                    j = i
                if inside:
                    self.blend(x, y, color, alpha)

    def polygon_outline(self, points, width, color, alpha=1.0):
        self.polyline(list(points) + [points[0]], width, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, radius, color, alpha=1.0):
        self.fill_rect(x0 + radius, y0, x1 - radius, y1, color, alpha)
        self.fill_rect(x0, y0 + radius, x1, y1 - radius, color, alpha)
        for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                       (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
            self.circle(cx, cy, radius, color, alpha)

    def bezier(self, p0, p1, p2, p3, width, color, alpha=1.0, steps=40):
        points = []
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            x = u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0]
            y = u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]
            points.append((x, y))
        self.polyline(points, width, color, alpha)

    def droplet(self, cx, cy, size, color, alpha=1.0, tilt=0.0):
        """Teardrop: a circle plus a tapered tip, rotated by ``tilt`` degrees."""
        rad = math.radians(tilt)
        tip_x = cx + math.sin(rad) * size * 1.7
        tip_y = cy - math.cos(rad) * size * 1.7
        left_x = cx - math.cos(rad) * size * 0.82
        left_y = cy - math.sin(rad) * size * 0.82
        right_x = cx + math.cos(rad) * size * 0.82
        right_y = cy + math.sin(rad) * size * 0.82
        self.polygon([(tip_x, tip_y), (left_x, left_y), (right_x, right_y)], color, alpha)
        self.circle(cx, cy, size, color, alpha)
        self.circle(cx - size * 0.32, cy - size * 0.2, size * 0.28, WHITE, alpha * 0.75)

    def sparkle(self, cx, cy, size, color, alpha=1.0):
        points = []
        for i in range(8):
            angle = math.radians(i * 45)
            radius = size if i % 2 == 0 else size * 0.32
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
        self.polygon(points, color, alpha)

    def to_png_bytes(self):
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)  # filter type: none
            raw.extend(self.pixels[y * stride:(y + 1) * stride])

        def chunk(kind, data):
            body = kind + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        header = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", header)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


def draw_kitchen(c):
    """Wall, window, shelf, lamp and the wooden counter."""
    c.vertical_gradient(0, 660, WALL_TOP, WALL_BOTTOM)
    # Subtle wall tiles.
    for x in range(0, WIDTH + 1, 128):
        c.capsule(x, 0, x, 652, 3, TILE_LINE, 0.55)
    for y in range(0, 660, 108):
        c.capsule(0, y, WIDTH, y, 3, TILE_LINE, 0.45)

    # Window with morning sky, sun, hills and gingham curtains.
    c.rounded_rect(78, 66, 398, 392, 26, WHITE)
    c.rounded_rect(96, 84, 380, 374, 18, SKY)
    c.fill_rect(96, 250, 380, 374, SKY_DEEP, 0.35)
    c.circle(318, 140, 40, SUN)
    c.circle(318, 140, 52, SUN, 0.25)
    for cx, cy, r in ((150, 150, 30), (190, 140, 38), (232, 152, 28),
                      (130, 226, 22), (164, 218, 28), (198, 228, 20)):
        c.ellipse(cx, cy, r + 14, r * 0.62, WHITE, alpha=0.92)
    for cx, rx, ry, color in ((192, 94, 58, HILL), (312, 66, 64, LEAF)):
        arc = [(cx + rx * math.cos(math.radians(a)),
                374 + ry * math.sin(math.radians(a))) for a in range(180, 361, 10)]
        c.polygon(arc + [(cx + rx, 374), (cx - rx, 374)], color, alpha=0.9)
    c.capsule(238, 84, 238, 374, 12, WHITE)
    c.capsule(96, 229, 380, 229, 12, WHITE)
    c.rounded_rect(70, 56, 406, 84, 12, WOOD_DARK)
    for side_x in (78, 330):
        c.polygon([(side_x, 78), (side_x + 68, 78), (side_x + 54, 300),
                   (side_x + 66, 392), (side_x, 392)], CURTAIN)
        for dot_y in range(112, 380, 44):
            for dot_x in range(side_x + 16, side_x + 60, 30):
                c.circle(dot_x, dot_y, 6, WHITE, 0.55)
    c.rounded_rect(62, 386, 414, 412, 10, WOOD)
    # Tiny plant on the sill.
    c.polygon([(178, 386), (226, 386), (218, 348), (186, 348)], RED)
    for angle, length in ((-55, 52), (-25, 64), (5, 70), (35, 60), (62, 48)):
        rad = math.radians(angle - 90)
        tip = (202 + math.cos(rad) * length, 350 + math.sin(rad) * length)
        c.capsule(202, 352, tip[0], tip[1], 9, LEAF_DARK)
        c.ellipse(tip[0], tip[1], 20, 11, LEAF, angle=angle)

    # Shelf with jars, bowls and a trailing plant (no labels, no letters).
    c.rounded_rect(548, 252, 962, 278, 10, WOOD_DARK)
    c.rounded_rect(548, 244, 962, 258, 8, WOOD_LIGHT)
    jars = [(596, 150, 58, 94, (250, 196, 92)), (676, 168, 50, 76, (238, 140, 120)),
            (744, 142, 62, 102, (168, 214, 170)), (828, 172, 48, 72, (250, 226, 160))]
    for x, y, w, h, fill in jars:
        c.rounded_rect(x, y, x + w, y + h, 14, WHITE, 0.88)
        c.rounded_rect(x + 6, y + 26, x + w - 6, y + h - 6, 10, fill)
        c.rounded_rect(x - 3, y - 14, x + w + 3, y + 6, 8, WOOD_DARK)
        c.circle(x + w * 0.32, y + h * 0.55, 7, WHITE, 0.5)
    c.ellipse(930, 232, 34, 16, TEAL)
    c.ellipse(930, 224, 30, 13, WHITE)
    for i, sway in enumerate((-26, -8, 12, 30)):
        start = (916 + i * 10, 196)
        c.bezier(start, (start[0] + sway, 250), (start[0] - sway, 300),
                 (start[0] + sway * 0.6, 348 + i * 14), 6, LEAF_DARK)
        for t in (0.35, 0.65, 0.95):
            lx = start[0] + sway * math.sin(t * 3.0)
            ly = 196 + t * (152 + i * 14)
            c.ellipse(lx, ly, 17, 9, LEAF, angle=sway)

    # Hanging lamp with a warm glow.
    c.capsule(512, 0, 512, 92, 7, OUTLINE)
    c.circle(512, 196, 150, SUN, 0.16)
    c.circle(512, 196, 96, SUN, 0.18)
    c.polygon([(442, 168), (582, 168), (540, 92), (484, 92)], TEAL)
    c.ellipse(512, 170, 70, 16, (52, 122, 122))
    c.circle(512, 182, 26, SUN)
    c.circle(504, 174, 9, WHITE, 0.85)

    # Counter: top surface, plank seams, wood grain and front edge.
    c.polygon([(0, 648), (WIDTH, 648), (WIDTH, HEIGHT), (0, HEIGHT)], WOOD)
    c.fill_rect(0, 648, WIDTH, 676, WOOD_LIGHT)
    c.capsule(0, 650, WIDTH, 650, 6, WOOD_DARK)
    for x_top, x_bottom in ((-160, -320), (90, -40), (340, 260), (590, 560),
                            (840, 880), (1090, 1200)):
        c.capsule(x_top, 676, x_bottom, HEIGHT, 5, WOOD_DARK, 0.5)
    rng = random.Random(7)
    for _ in range(26):
        y = rng.randint(700, 990)
        x = rng.randint(0, 820)
        length = rng.randint(90, 220)
        c.bezier((x, y), (x + length * 0.3, y - 7), (x + length * 0.7, y + 7),
                 (x + length, y), 4, WOOD_DARK, 0.28, steps=24)
    c.fill_rect(0, 958, WIDTH, HEIGHT, WOOD_DARK)
    c.fill_rect(0, 958, WIDTH, 972, WOOD_LIGHT, 0.7)
    for knob_x in (170, 512, 854):
        c.circle(knob_x, 992, 11, SUN)
        c.circle(knob_x - 3, 988, 4, WHITE, 0.8)


def draw_props(c):
    """Counter props behind the action: mug, jam jar, plate, spoon."""
    # Steaming mug, far left.
    c.ellipse(70, 656, 54, 14, SHADOW, alpha=0.35)
    c.rounded_rect(24, 566, 110, 652, 18, TEAL)
    c.ellipse_ring(116, 608, 26, 32, 12, TEAL, start_deg=-80, end_deg=95)
    c.ellipse(67, 572, 38, 12, (120, 72, 40))
    c.ellipse(67, 570, 32, 9, (160, 102, 58))
    c.circle(67, 612, 16, SUN)
    c.circle(67, 612, 9, CURTAIN)
    for offset in (-20, 12):
        c.bezier((67 + offset, 548), (48 + offset, 518), (86 + offset, 494),
                 (64 + offset, 462), 7, WHITE, 0.7)

    # Jam jar, far right.
    c.ellipse(946, 660, 52, 13, SHADOW, alpha=0.35)
    c.rounded_rect(904, 548, 988, 654, 20, WHITE, 0.9)
    c.rounded_rect(912, 574, 980, 646, 16, (196, 44, 66))
    c.rounded_rect(898, 524, 994, 556, 10, CURTAIN)
    for dot_x in range(916, 990, 24):
        c.circle(dot_x, 540, 6, WHITE, 0.8)
    c.circle(946, 610, 16, WHITE, 0.92)
    c.circle(946, 610, 9, (196, 44, 66))

    # Small plate and spoon in the foreground corners.
    c.ellipse(128, 902, 104, 34, SHADOW, alpha=0.3)
    c.ellipse(128, 892, 104, 36, WHITE)
    c.ellipse(128, 890, 76, 25, (238, 228, 210))
    c.ellipse(128, 888, 48, 16, WHITE)
    c.capsule(852, 918, 946, 862, 15, (196, 202, 210))
    c.ellipse(958, 856, 30, 20, (216, 222, 230), angle=-32)
    c.ellipse(954, 852, 19, 11, WHITE, angle=-32, alpha=0.8)


def draw_croissant(c):
    """The giant croissant: fat golden segments on a checkered cloth."""
    cloth = [(408, 724), (972, 668), (1002, 806), (452, 866)]
    c.polygon([(x, y + 16) for x, y in cloth], SHADOW, alpha=0.35)
    c.polygon(cloth, WHITE)
    # Gingham checks, clipped roughly by shrinking each square to the cloth.
    for row in range(5):
        for col in range(11):
            if (row + col) % 2 == 0:
                x = 436 + col * 52 - row * 6
                y = 706 + row * 32 - col * 2
                c.polygon([(x, y), (x + 50, y - 5), (x + 54, y + 28), (x + 4, y + 33)],
                          CURTAIN, alpha=0.55)
    c.polygon_outline(cloth, 7, CURTAIN, 0.8)

    c.ellipse(700, 742, 300, 52, SHADOW, alpha=0.4)
    segments = [
        (472, 628, 58, 44, -38),
        (542, 572, 88, 72, -24),
        (632, 540, 112, 98, -10),
        (726, 544, 118, 104, 4),
        (820, 578, 96, 82, 20),
        (890, 632, 66, 54, 40),
    ]
    for cx, cy, rx, ry, angle in segments:
        c.ellipse(cx, cy + 7, rx + 7, ry + 7, CROISSANT_DARK, angle=angle)
    for cx, cy, rx, ry, angle in segments:
        c.ellipse(cx, cy, rx, ry, CROISSANT, angle=angle)
        c.ellipse(cx - rx * 0.18, cy - ry * 0.34, rx * 0.72, ry * 0.52,
                  CROISSANT_LIGHT, angle=angle, alpha=0.9)
        c.ellipse(cx - rx * 0.3, cy - ry * 0.48, rx * 0.4, ry * 0.26,
                  CROISSANT_PALE, angle=angle, alpha=0.95)
        # Flaky layer lines following the segment curve.
        for scale, alpha in ((0.78, 0.65), (0.55, 0.5)):
            c.ellipse_ring(cx, cy, rx * scale, ry * scale, 7, CROISSANT_DARK,
                           angle=angle, alpha=alpha, start_deg=150, end_deg=330)
    # Deep grooves between segments.
    for x, y, tilt in ((508, 596, -30), (588, 552, -16), (680, 540, -2),
                       (774, 558, 12), (858, 602, 30)):
        rad = math.radians(tilt + 90)
        dx, dy = math.cos(rad) * 74, math.sin(rad) * 74
        c.capsule(x - dx, y - dy, x + dx, y + dy, 13, CROISSANT_DARK, 0.75)
        c.capsule(x - dx + 12, y - dy, x + dx + 12, y + dy, 6, CROISSANT_PALE, 0.7)
    # Toasted speckles.
    rng = random.Random(42)
    for _ in range(130):
        cx, cy, rx, ry, angle = rng.choice(segments)
        t = rng.uniform(0, math.tau)
        rr = math.sqrt(rng.uniform(0.05, 0.8))
        rad = math.radians(angle)
        lx, ly = math.cos(t) * rx * rr, math.sin(t) * ry * rr
        x = cx + lx * math.cos(rad) - ly * math.sin(rad)
        y = cy + lx * math.sin(rad) + ly * math.cos(rad)
        c.circle(x, y, rng.randint(2, 5), CROISSANT_DARK, 0.4)
    # A few glossy highlights so it looks buttery.
    for x, y, rx, ry, angle in ((610, 492, 52, 18, -14), (716, 492, 58, 20, -4),
                                (812, 532, 40, 15, 14)):
        c.ellipse(x, y, rx, ry, WHITE, angle=angle, alpha=0.4)


def draw_rope(c):
    """Taut harness rope from the hamster to the croissant's near tip."""
    # One thick taut rope from the harness ring to the croissant tip.
    c.capsule(362, 624, 494, 622, 21, ROPE_DARK)
    c.capsule(362, 624, 494, 622, 13, (196, 152, 96))
    c.circle(494, 622, 18, ROPE_DARK)
    c.circle(494, 622, 13, (196, 152, 96))
    c.capsule(484, 612, 504, 632, 6, ROPE_DARK, 0.8)
    # Twist marks along the rope.
    for t in (0.2, 0.4, 0.6, 0.8):
        x = 362 + (494 - 362) * t
        c.capsule(x - 5, 615, x + 5, 631, 5, ROPE_DARK, 0.8)


def draw_hamster(c):
    """Tiny determined hamster, leaning hard into the pull."""
    c.ellipse(286, 812, 196, 34, SHADOW, alpha=0.38)

    # Back leg braced behind, pushing; front leg reaching forward.
    c.capsule(360, 736, 432, 792, 46, HAMSTER_DARK)
    c.ellipse(446, 800, 42, 22, PINK, angle=18)
    for toe in (-16, 0, 16):
        c.capsule(468 + toe * 0.4, 788 + toe, 486 + toe * 0.4, 792 + toe, 6, OUTLINE, 0.55)
    c.capsule(238, 752, 168, 806, 42, HAMSTER_DARK)
    c.ellipse(150, 814, 44, 22, PINK, angle=-8)
    for toe in (-14, 2, 18):
        c.capsule(122, 802 + toe, 104, 806 + toe, 6, OUTLINE, 0.55)
    # Little round tail.
    c.circle(414, 668, 30, HAMSTER_CREAM)
    c.ellipse_ring(414, 668, 30, 30, 6, HAMSTER_DARK, alpha=0.7)

    # Body leaning left into the effort, cream belly, fur strokes.
    c.ellipse(300, 682, 138, 112, OUTLINE, angle=-16)
    c.ellipse(298, 678, 132, 106, HAMSTER, angle=-16)
    c.ellipse(268, 716, 92, 72, HAMSTER_CREAM, angle=-16, alpha=0.95)
    c.ellipse(330, 612, 96, 56, HAMSTER_DARK, angle=-16, alpha=0.55)
    rng = random.Random(11)
    for _ in range(34):
        x = rng.randint(210, 400)
        y = rng.randint(590, 700)
        c.capsule(x, y, x + rng.randint(14, 30), y + rng.randint(4, 12), 5,
                   HAMSTER_DARK, 0.35)

    # Red harness band across the body with a brass ring.
    c.bezier((342, 600), (366, 648), (372, 684), (368, 722), 32, RED)
    c.bezier((342, 600), (366, 648), (372, 684), (368, 722), 11, (232, 104, 104))
    c.ellipse_ring(362, 626, 24, 24, 9, SUN)
    c.ellipse_ring(362, 626, 24, 24, 4, CROISSANT_DARK, alpha=0.7)

    # Head: big cheek pouches, determined face.
    c.circle(196, 618, 104, OUTLINE)
    c.circle(194, 614, 98, HAMSTER)
    c.ellipse(150, 668, 66, 52, HAMSTER_CREAM, angle=-12)
    c.ellipse(238, 676, 52, 44, HAMSTER_CREAM, angle=10, alpha=0.9)
    c.ellipse(226, 548, 62, 34, HAMSTER_DARK, angle=-18, alpha=0.5)
    # Ear with pink inner.
    c.circle(252, 524, 44, OUTLINE)
    c.circle(250, 522, 39, HAMSTER_DARK)
    c.circle(250, 526, 24, PINK)
    c.circle(242, 518, 9, WHITE, 0.55)
    # Squinting eye, slanted brow, blush.
    c.ellipse(168, 612, 17, 21, BLACK, angle=-14)
    c.circle(162, 604, 6, WHITE)
    c.capsule(132, 572, 196, 590, 13, OUTLINE)
    c.ellipse(214, 652, 30, 18, BLUSH, alpha=0.75)
    # Nose, gritted teeth, whiskers.
    c.ellipse(102, 642, 20, 15, PINK, angle=-10)
    c.circle(96, 636, 6, WHITE, 0.8)
    c.bezier((104, 656), (118, 676), (138, 680), (156, 674), 7, OUTLINE)
    c.rounded_rect(118, 668, 162, 698, 8, WHITE)
    c.capsule(120, 683, 160, 683, 5, OUTLINE, 0.7)
    c.polygon_outline([(118, 668), (162, 668), (162, 698), (118, 698)], 5, OUTLINE, 0.8)
    for y_off, tilt in ((-18, -16), (0, -2), (18, 14)):
        c.capsule(112, 646 + y_off * 0.4, 34, 646 + y_off + tilt, 5, OUTLINE, 0.65)

    # Arms: one gripping the rope over the shoulder, one pumping forward.
    c.capsule(300, 648, 366, 612, 38, HAMSTER)
    c.circle(372, 610, 27, PINK)
    for finger in (-14, 0, 14):
        c.capsule(386, 596 + finger, 402, 600 + finger, 7, OUTLINE, 0.6)
    c.capsule(232, 700, 152, 724, 36, HAMSTER)
    c.circle(142, 728, 26, PINK)
    for finger in (-12, 2, 16):
        c.capsule(124, 716 + finger, 108, 720 + finger, 7, OUTLINE, 0.6)


def draw_motion_and_crumbs(c):
    """Speed lines, flying sweat, sparkles and a trail of crumbs."""
    for x, y, length, width in ((880, 452, 110, 11), (910, 500, 84, 9),
                                (470, 806, 96, 9), (520, 846, 72, 8)):
        c.capsule(x, y, x + length, y, width, WHITE, 0.85)
        c.capsule(x, y, x + length, y, width - 5, TEAL, 0.55)
    # Effort arcs around the braced foot.
    for radius in (52, 78):
        c.ellipse_ring(446, 800, radius, radius * 0.55, 7, WHITE, alpha=0.8,
                       start_deg=300, end_deg=60)
    # Sweat drops flying off the straining head.
    c.droplet(120, 512, 17, SWEAT, tilt=-38)
    c.droplet(196, 462, 14, SWEAT, tilt=-12)
    c.droplet(286, 478, 12, SWEAT, tilt=22)
    c.droplet(70, 586, 12, SWEAT, tilt=-58)
    # Sparkles of pure determination.
    c.sparkle(96, 420, 26, SUN)
    c.sparkle(452, 452, 20, SUN, 0.9)
    c.sparkle(936, 398, 24, SUN, 0.9)
    c.sparkle(560, 862, 18, SUN, 0.85)
    # Crumb trail from the croissant across the counter.
    rng = random.Random(99)
    for _ in range(46):
        t = rng.random()
        x = 500 + t * 430 + rng.randint(-26, 26)
        y = 756 + t * 60 + rng.randint(-16, 42)
        size = rng.randint(4, 11)
        color = rng.choice((CROISSANT, CROISSANT_LIGHT, CROISSANT_DARK))
        c.polygon([(x, y - size), (x + size, y), (x + size * 0.3, y + size),
                   (x - size, y + size * 0.4)], color)
    for x, y in ((428, 838), (356, 866), (640, 884), (768, 852)):
        c.circle(x, y, 9, CROISSANT_LIGHT)
        c.circle(x - 3, y - 3, 4, CROISSANT_PALE)


def render():
    """Draw the full scene and return the canvas."""
    canvas = Canvas()
    draw_kitchen(canvas)
    draw_props(canvas)
    draw_croissant(canvas)
    draw_hamster(canvas)
    draw_rope(canvas)  # over the gripping paw, so the taut pull stays readable
    draw_motion_and_crumbs(canvas)
    return canvas


def write_png(path):
    """Render the scene and write it as a PNG to ``path``."""
    data = render().to_png_bytes()
    with open(path, "wb") as handle:
        handle.write(data)
    return len(data)


def main():
    """Copy the bundled entry.png to /output, or regenerate it there."""
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    bundled = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    if os.path.isfile(bundled) and os.path.abspath(bundled) != OUTPUT_PATH:
        shutil.copyfile(bundled, OUTPUT_PATH)
    else:
        write_png(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    main()
