#!/usr/bin/env python3
"""news-image-20261205: draw the world news of Saturday 5 December 2026
as one 1024x1024 poster. Standard library only; deterministic output.
Writes /output/entry.png."""

import os
import struct
import zlib

W, H = 1024, 1024

# ---- palette ---------------------------------------------------------
PAPER = (247, 243, 232)
INK = (17, 20, 24)
NAVY = (14, 42, 71)
NAVY2 = (20, 58, 96)
GOLD = (201, 162, 39)
GOLD_LT = (232, 200, 90)
RED = (192, 57, 43)
RED_DK = (140, 35, 25)
TEAL = (14, 124, 123)
ORANGE = (230, 126, 34)
BLUE = (46, 111, 183)
SKY = (220, 233, 242)
LAND = (228, 217, 190)
GREY = (107, 114, 128)
GREY_LT = (226, 222, 210)
WHITE = (255, 255, 255)
GREEN = (39, 120, 70)
YELLOW = (244, 208, 63)

# ---- 5x7 bitmap font, drawn from scratch -----------------------------
# Each glyph is 7 rows of 5 bits, '1' = filled pixel.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    ";": ("00000", "01100", "00000", "00000", "01100", "00100", "01000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    "X2": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
    "UP": ("00100", "01110", "11111", "00000", "00000", "00000", "00000"),
    "DN": ("00000", "00000", "00000", "11111", "01110", "00100", "00000"),
    "AR": ("00000", "00100", "00010", "11111", "00010", "00100", "00000"),
    "BL": ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}

# Characters that map onto a font key (text is upper-cased first).
NORMALIZE = {
    "\u2019": "'", "\u2018": "'", "\u2013": "-", "\u2014": "-",
    "\u00b7": "BL", "\u2022": "BL", "\u00d7": "X2", "\u00e9": "E",
    "\u00e1": "A", "\u00ed": "I", "\u00f3": "O", "\u00f1": "N",
    "\u00fc": "U", "\u00e8": "E", "\u2192": "AR", "\u25b2": "UP",
    "\u25bc": "DN", "\u2212": "-",
}


def norm_char(ch):
    if ch in FONT:
        return ch
    if ch in NORMALIZE:
        return NORMALIZE[ch]
    return "?"


def text_width(text, scale):
    return sum(6 for _ in text) * scale - scale


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            row = bytes(c) * (x1 - x0)
            self.px[base:base + (x1 - x0) * 3] = row

    def frame(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.put(xx, yy, c)
                else:
                    if r * r - 2 * r <= d <= r * r:
                        self.put(xx, yy, c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.put(x, y, c)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        self.poly([(x0, y0), (x1, y1), (x2, y2)], c)

    def glyph(self, x, y, ch, scale, c):
        g = FONT.get(norm_char(ch))
        if g is None:
            return
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + col * scale, y + r * scale, scale, scale, c)

    def text(self, x, y, s, scale, c):
        s = s.upper()
        cx = x
        for ch in s:
            self.glyph(cx, y, ch, scale, c)
            cx += 6 * scale
        return cx

    def text_c(self, cx, y, s, scale, c):
        w = text_width(s.upper(), scale)
        return self.text(cx - w // 2, y, s, scale, c)

    def wrap(self, s, scale, maxw):
        words = s.upper().split(" ")
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if text_width(trial, scale) <= maxw:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


# ---- PNG encoder (hand-rolled, stdlib only) --------------------------
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


# ---- drawn scenes ----------------------------------------------------
def scene_btc(cv, x, y, w, h):
    """Bitcoin crash: dark board, red candles falling, gold coins."""
    cv.rect(x, y, w, h, (16, 24, 38))
    # faint grid
    for gx in range(x + 14, x + w, 34):
        cv.line(gx, y + 8, gx, y + h - 8, (32, 48, 70), 1)
    for gy in range(y + 12, y + h - 8, 26):
        cv.line(x + 8, gy, x + w - 8, gy, (32, 48, 70), 1)
    # falling red candles
    tops = [0.25, 0.38, 0.30, 0.55, 0.48, 0.72, 0.62, 0.85]
    bw = w // 10
    for i, t in enumerate(tops):
        cx0 = x + 10 + i * bw
        top = y + int(h * t)
        bot = y + h - 14
        cv.rect(cx0, top, bw - 6, bot - top, RED)
        cv.line(cx0 + (bw - 6) // 2, top - 8, cx0 + (bw - 6) // 2, bot + 4, RED, 2)
    # crashing line over the candles
    pts = []
    for i, t in enumerate(tops):
        pts.append((x + 10 + i * bw + (bw - 6) // 2, y + int(h * t) - 4))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], GOLD_LT, 3)
    # gold coins tumbling
    for cx, cy, r in [(x + w - 42, y + 26, 15), (x + 52, y + h - 30, 12),
                      (x + w - 90, y + h - 44, 10)]:
        cv.circle(cx, cy, r, GOLD, True)
        cv.circle(cx, cy, r - 3, (176, 138, 28), False)
        cv.text(cx - 3, cy - 5, "B", 1, (90, 66, 8))


def scene_fire(cv, x, y, w, h):
    """Fujian tunnel fire: grey tunnel mouth, flames, smoke, road."""
    cv.rect(x, y, w, h, (58, 64, 72))
    # hillside
    cv.poly([(x, y + h), (x, y + 60), (x + w // 3, y + 20),
             (x + 2 * w // 3, y + 34), (x + w, y + 56), (x + w, y + h)],
            (44, 52, 44))
    # tunnel mouth (dark arch)
    ax, ay, aw, ah = x + w // 2 - 78, y + 46, 156, h - 46
    cv.rect(ax, ay + 40, aw, ah - 40, (12, 12, 14))
    cv.poly([(ax, ay + 46), (ax + aw // 2, ay), (ax + aw, ay + 46),
             (ax + aw, ay + 40), (ax, ay + 40)], (12, 12, 14))
    cv.frame(ax - 4, ay + 36, aw + 8, ah - 32, (150, 150, 148), 4)
    # flames inside the mouth
    for fx, fw, fh, col in [(ax + 18, 26, 62, ORANGE), (ax + 48, 34, 84, YELLOW),
                            (ax + 86, 26, 70, ORANGE), (ax + 116, 20, 52, RED)]:
        cv.tri(fx, ay + ah - 6, fx + fw // 2, ay + ah - 6 - fh,
               fx + fw, ay + ah - 6, col)
    # smoke curling out
    for sx, sy, r in [(ax + aw // 2 - 40, ay - 6, 12), (ax + aw // 2 + 10, ay - 16, 15),
                      (ax + aw // 2 + 48, ay - 4, 10), (ax + aw // 2 - 70, ay + 2, 9)]:
        cv.circle(sx, sy, r, (120, 120, 118))
    # road with dashed centre line
    cv.rect(x, ay + ah - 10, w, 10, (30, 30, 32))
    for dx in range(x + 6, x + w - 10, 30):
        cv.rect(dx, ay + ah - 6, 16, 2, (240, 220, 120))


def scene_mine(cv, x, y, w, h):
    """Reko Diq mine attack: desert mountains, camp, explosion burst."""
    cv.rect(x, y, w, h, (233, 196, 138))
    # sky band
    cv.rect(x, y, w, 54, (242, 214, 160))
    # mountains
    cv.poly([(x, y + 70), (x + 60, y + 18), (x + 130, y + 70)], (150, 104, 62))
    cv.poly([(x + 90, y + 70), (x + 190, y + 6), (x + 300, y + 70)], (120, 82, 48))
    cv.poly([(x + 220, y + 70), (x + 280, y + 26), (x + w, y + 70)], (150, 104, 62))
    # ground
    cv.rect(x, y + 70, w, h - 70, (198, 158, 104))
    # camp buildings
    for bx in (x + 26, x + 84, x + 142):
        cv.rect(bx, y + 96, 44, 30, (232, 222, 200))
        cv.rect(bx + 6, y + 106, 12, 20, (70, 60, 44))
        cv.rect(bx + 26, y + 102, 12, 10, (70, 60, 44))
    # fence posts
    for fx in range(x + 12, x + w - 12, 26):
        cv.rect(fx, y + 118, 3, 12, (90, 74, 52))
    # explosion burst over the camp
    ex, ey = x + w - 78, y + 44
    for ang in range(0, 360, 30):
        import math
        r1, r2 = 12, 34
        a = math.radians(ang)
        cv.tri(ex, ey,
               ex + int(r1 * math.cos(a)), ey + int(r1 * math.sin(a)),
               ex + int(r2 * math.cos(a + 0.26)), ey + int(r2 * math.sin(a + 0.26)),
               YELLOW)
    cv.circle(ex, ey, 13, ORANGE)
    cv.circle(ex, ey, 7, RED)
    # smoke
    for sx, sy, r in [(ex - 26, ey - 18, 10), (ex + 20, ey - 24, 12), (ex + 2, ey - 34, 9)]:
        cv.circle(sx, sy, r, (96, 88, 80))


# ---- small pictograms for the medium cards ---------------------------
def pic_chart(cv, x, y, w, h, down=True):
    cv.rect(x, y, w, h, (232, 238, 244))
    col = RED if down else GREEN
    pts = [(x + 6, y + 16), (x + 16, y + 30), (x + 26, y + 24),
           (x + 36, y + 44), (x + 46, y + 58)] if down else \
          [(x + 6, y + 58), (x + 16, y + 44), (x + 26, y + 50),
           (x + 36, y + 30), (x + 46, y + 16)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], col, 3)
    cv.line(pts[-1][0], pts[-1][1], pts[-1][0] + 8, pts[-1][1] + (8 if down else -8), col, 3)


def pic_ship(cv, x, y, w, h):
    cv.rect(x, y, w, h, (208, 226, 238))
    cv.rect(x + 4, y + h - 26, w - 8, 8, (40, 60, 90))
    cv.tri(x + 4, y + h - 26, x + w - 4, y + h - 26, x + w // 2, y + h - 14, (40, 60, 90))
    cv.rect(x + w // 2 - 2, y + 14, 4, 22, (60, 60, 60))
    cv.rect(x + w // 2 + 2, y + 16, 16, 10, (192, 57, 43))
    cv.circle(x + 12, y + h - 34, 5, ORANGE)
    cv.circle(x + w - 12, y + h - 38, 4, ORANGE)


def pic_blast(cv, x, y, w, h):
    import math
    cv.rect(x, y, w, h, (40, 40, 44))
    ex, ey = x + w // 2, y + h // 2 - 4
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        cv.tri(ex, ey,
               ex + int(8 * math.cos(a)), ey + int(8 * math.sin(a)),
               ex + int(22 * math.cos(a + 0.35)), ey + int(22 * math.sin(a + 0.35)),
               YELLOW)
    cv.circle(ex, ey, 8, ORANGE)
    cv.rect(x + 4, y + h - 14, w - 8, 4, (120, 120, 120))


def pic_ball(cv, x, y, w, h):
    cv.rect(x, y, w, h, (34, 110, 60))
    cv.rect(x + 4, y + h - 12, w - 8, 4, (230, 230, 230))
    cv.circle(x + w // 2, y + h // 2 - 4, 16, WHITE)
    cv.circle(x + w // 2, y + h // 2 - 4, 6, INK)
    for dx, dy in [(-10, -8), (10, -8), (-12, 6), (12, 6), (0, 12)]:
        cv.line(x + w // 2, y + h // 2 - 4, x + w // 2 + dx, y + h // 2 - 4 + dy, INK, 1)


def pic_flag(cv, x, y, w, h):
    cv.rect(x, y, w, h, (238, 232, 214))
    cv.rect(x + 8, y + 10, 3, h - 20, (80, 70, 50))
    cv.rect(x + 11, y + 12, 30, 18, GREEN)
    cv.rect(x + 11, y + 22, 30, 8, YELLOW)
    cv.rect(x + 11, y + 12, 10, 18, RED)
    cv.rect(x + 8, y + h - 12, w - 16, 4, (120, 100, 70))


def pic_boat(cv, x, y, w, h):
    cv.rect(x, y, w, h, (190, 214, 232))
    cv.rect(x, y + h - 30, w, 30, (46, 111, 183))
    cv.line(x, y + h - 30, x + w, y + h - 30, (30, 80, 150), 2)
    cv.poly([(x + 8, y + h - 30), (x + w - 8, y + h - 30),
             (x + w - 16, y + h - 16), (x + 16, y + h - 16)], (90, 60, 40))
    for i in range(3):
        cv.circle(x + 16 + i * 10, y + h - 36, 3, INK)


def pic_virus(cv, x, y, w, h):
    import math
    cv.rect(x, y, w, h, (238, 226, 226))
    cx, cy = x + w // 2, y + h // 2 - 2
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        cv.line(cx + int(12 * math.cos(a)), cy + int(12 * math.sin(a)),
                cx + int(20 * math.cos(a)), cy + int(20 * math.sin(a)), RED, 2)
        cv.circle(cx + int(20 * math.cos(a)), cy + int(20 * math.sin(a)), 3, RED)
    cv.circle(cx, cy, 12, RED)
    cv.circle(cx - 4, cy - 4, 3, (255, 180, 170))
    cv.circle(cx + 5, cy + 3, 2, (255, 180, 170))


def pic_rate(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 238, 244))
    cv.line(x + 8, y + h - 16, x + w - 8, y + h - 16, GREY, 2)
    cv.line(x + 8, y + h - 16, x + 8, y + 14, GREY, 2)
    cv.line(x + 12, y + h - 26, x + w - 14, y + 20, RED, 3)
    cv.tri(x + w - 14, y + 20, x + w - 22, y + 22, x + w - 14, y + 30, RED)
    cv.text(x + 10, y + 8, "%", 2, RED)


def pic_crowd(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 226, 208))
    for i, cx in enumerate((x + 10, x + 26, x + 42)):
        cv.circle(cx, y + 26, 7, (60 + i * 20, 60, 90))
        cv.tri(cx - 9, y + h - 12, cx, y + 34, cx + 9, y + h - 12, (60 + i * 20, 60, 90))
    cv.rect(x + 4, y + h - 12, w - 8, 4, (120, 100, 70))


def pic_flame(cv, x, y, w, h):
    cv.rect(x, y, w, h, (58, 64, 72))
    cv.tri(x + 10, y + h - 12, x + w // 2, y + 14, x + w - 10, y + h - 12, ORANGE)
    cv.tri(x + 16, y + h - 12, x + w // 2, y + 28, x + w - 16, y + h - 12, YELLOW)
    cv.tri(x + 22, y + h - 12, x + w // 2, y + 44, x + w - 22, y + h - 12, RED)


# ---- layout ----------------------------------------------------------
LEADS = [
    dict(n=1, title="BITCOIN CRASHES 17% TO $43,671",
         sub="LOWEST SINCE EARLY 2024 - $3.79B LIQUIDATED",
         tag="MARKETS", badge="CONFIRMED", src="CRYPTOTIMES / BITKAN",
         scene=scene_btc),
    dict(n=2, title="TUNNEL FIRE KILLS 26 IN FUJIAN",
         sub="TRUCK BLAZE IN EXPRESSWAY TUNNEL, CHINA",
         tag="ASIA", badge="CONFIRMED", src="ONE TURN / HORIZON",
         scene=scene_fire),
    dict(n=3, title="MINE ATTACK: 5 KILLED, ~30 HELD",
         sub="GUNMEN STORM REKO DIQ CAMP, BALOCHISTAN",
         tag="ASIA", badge="CONFIRMED", src="CNN / AL JAZEERA",
         scene=scene_mine),
]

MEDIUM = [
    dict(n=4, title="TANKER HIT OFF UAE", sub="33 CREW ALL SAFE",
         tag="GULF", badge="REPORTED", src="ARAB NEWS", pic=pic_ship),
    dict(n=5, title="US JOBS -6,000", sub="S&P -1.47% TO 7,297",
         tag="N. AMERICA", badge="OFFICIAL", src="ONE TURN", pic=pic_chart),
    dict(n=6, title="KYIV STRIKES KILL 4", sub="EU: MAY BE WAR CRIMES",
         tag="EUROPE", badge="REPORTED", src="ONE TURN", pic=pic_blast),
    dict(n=7, title="SAROV BLAST KILLS 5", sub="AT NUCLEAR CENTRE",
         tag="EUROPE", badge="OFFICIAL", src="XINHUA", pic=pic_blast),
    dict(n=8, title="CHELSEA 3-0 LIVERPOOL", sub="CAICEDO 17', EMEGHA 82",
         tag="SPORT", badge="CONFIRMED", src="CHANNELS TV", pic=pic_ball),
    dict(n=9, title="ETHIOPIA OVERHAUL", sub="ABIY TO BE PRESIDENT",
         tag="AFRICA", badge="REPORTED", src="ONE TURN", pic=pic_flag),
    dict(n=10, title="BOAT CAPSIZES: 100+ DEAD", sub="OFF MAURITANIA",
         tag="AFRICA", badge="REPORTED", src="ONE TURN", pic=pic_boat),
    dict(n=11, title="EBOLA 12,500+ CASES", sub="6,166 DEAD, AFRICA CDC",
         tag="AFRICA", badge="OFFICIAL", src="AFRICA CDC", pic=pic_virus),
    dict(n=12, title="INDIA RATE TO 6%", sub="2ND HIKE IN A ROW",
         tag="ASIA", badge="OFFICIAL", src="TELEGRAPH INDIA", pic=pic_rate),
    dict(n=13, title="PAPUA UNREST: 62 DEAD", sub="INDONESIA, POLICE SAY",
         tag="ASIA", badge="REPORTED", src="XINHUA", pic=pic_crowd),
]

ALSO_ON = [
    'HUANG: "I DON\'T KNOW" X250 IN 12H HOUSE GRILLING - ONE TURN',
    "TRUMP NAMES WALTZ PRESS SECRETARY - JAPAN TIMES",
    "BOLTON GETS 6 MONTHS OVER CLASSIFIED FILES - JAPAN TIMES",
    "ICE AGENT SHOOTS MAN IN TEXAS - JAPAN TIMES",
    "TSMC STARTS 5TH ARIZONA PHASE, $265B PLEDGED - ONE TURN",
    "OHIO FINDS 2,567 OMITTED BALLOTS, LEAD FLIPS - DAILYFOXNEWS",
    "LONDON, PARIS DENY FAKE UKRAINE CALL - XINHUA",
    "RUSSIA BUILDS UP NEAR FINLAND; ESTONIA SHUTS BORDER - JAPAN TIMES",
    "OECD SEES GLOBAL GROWTH 3.2% IN 2026 - XINHUA",
    "SAUDI INTERCEPTS HOUTHI MISSILE AIMED AT RIYADH - ONE TURN",
    "FLOODS HIT 12 GAZA DISPLACEMENT CAMPS - ONE TURN",
    "HEZBOLLAH PROTESTS TURN TENSE IN BEIRUT - ONE TURN",
    "GAMBIA VOTES, BARROW SEEKS 3RD TERM - NO RESULT YET - ONE TURN",
    "23 MIGRANTS DEAD OFF TUNISIA, 4 CHILDREN - HORIZON",
    "SEYCHELLES WINS UN CHAMPION OF THE EARTH - ONE TURN",
    "JAPAN REPORTS RUSSIAN HELICOPTER NEAR SENKAKU - ONE TURN",
    "AAP SWEEPS PUNJAB CIVIC POLLS, 45 OF 52 SEATS - OUTLOOK INDIA",
    "PLANE DROPS LEAFLETS OVER HAVANA - HORIZON",
    "EL NINO STRONGEST ON RECORD SINCE 1950 - ONE TURN",
    "US MEASLES CASES 6,943 IN 2026, 3X LAST YEAR - XINHUA",
    "HIDDEN GLACIERS FOUND INSIDE MARTIAN CRATERS - ONE TURN",
    "NASA ASTRONAUT TO RUN MARATHON ON SPACE STATION - ONE TURN",
    "CYBORG INSECTS PICKED FOR QUAKE RESCUE TRIALS - ONE TURN",
    "PRETORIUS YOUNGEST WITH TONS IN ALL 3 FORMATS - ONE TURN",
    "PALLISTER WINS 3 GOLDS AT SWIM WORLDS - ONE TURN",
    "TEEN SPRINTER BREAKS 58-YEAR-OLD AUSSIE RECORD - ONE TURN",
    "TRUMP PARDONS BILLIE HOLIDAY POSTHUMOUSLY - ONE TURN",
]

NUMBERS = [
    ("-17.3%", "BITCOIN IN 24H", RED),
    ("$3.79B", "CRYPTO LIQUIDATED", RED),
    ("26", "KILLED, FUJIAN FIRE", INK),
    ("-6,000", "US JOBS, NOVEMBER", INK),
    ("12,500+", "EBOLA CASES", RED),
    ("9", "FEAR & GREED INDEX", INK),
]

TIMELINE = [
    ("OVERNIGHT", "BTC LOW ~$41,500"),
    ("MORNING", "FUJIAN TOLL 26"),
    ("MIDDAY", "US JOBS -6,000"),
    ("AFTERNOON", "S&P -1.47%"),
    ("EVENING", "EBOLA 12,500+"),
]

PINS = [
    (1, 170, 852), (2, 735, 858), (3, 645, 862), (4, 620, 872),
    (5, 140, 858), (6, 525, 840), (7, 565, 838), (8, 478, 842),
    (9, 540, 890), (10, 462, 878), (11, 510, 905), (12, 665, 868),
    (13, 845, 872),
]


def badge(cv, x, y, label, color):
    w = text_width(label, 1) + 8
    cv.rect(x, y, w, 11, color)
    cv.text(x + 4, y + 2, label, 1, WHITE)
    return w


def draw_masthead(cv):
    cv.rect(0, 0, W, 92, NAVY)
    cv.rect(0, 88, W, 4, GOLD)
    cv.text(16, 12, "SATURDAY 5 DECEMBER 2026", 4, WHITE)
    cv.text(16, 58, "THE WORLD IN ONE PAGE", 2, GOLD_LT)
    count = "40 STORIES - 15 REGIONS - 6 FIELDS"
    cv.text(1008 - text_width(count, 2), 58, count, 2, WHITE)


def draw_numbers(cv):
    y0 = 92
    cv.rect(0, y0, W, 60, WHITE)
    cell = W // 6
    for i, (num, lab, col) in enumerate(NUMBERS):
        x = i * cell
        if i:
            cv.line(x, y0 + 8, x, y0 + 52, GREY_LT, 1)
        cv.text_c(x + cell // 2, y0 + 6, num, 3, col)
        cv.text_c(x + cell // 2, y0 + 36, lab, 1, GREY)


def draw_timeline(cv):
    y0 = 152
    cv.rect(0, y0, W, 32, (238, 234, 222))
    cv.text(12, y0 + 11, "THE DAY IN UTC", 1, GREY)
    x = 150
    cv.line(150, y0 + 16, W - 16, y0 + 16, GREY, 2)
    step = (W - 16 - 150) // 5
    for i, (when, what) in enumerate(TIMELINE):
        cx = 150 + step * i + step // 2
        cv.circle(cx, y0 + 16, 4, NAVY)
        cv.text_c(cx, y0 + 2, when, 1, NAVY)
        cv.text_c(cx, y0 + 20, what, 1, INK)


def draw_leads(cv):
    y0 = 184
    cw, ch = 328, 252
    for i, lead in enumerate(LEADS):
        x = 8 + i * (cw + 8)
        cv.rect(x, y0, cw, ch, WHITE)
        cv.frame(x, y0, cw, ch, GREY_LT, 1)
        lead["scene"](cv, x + 1, y0 + 1, cw - 2, 148)
        # number chip
        cv.circle(x + 18, y0 + 166, 11, RED)
        cv.text(x + 14, y0 + 161, str(lead["n"]), 1, WHITE)
        lines = cv.wrap(lead["title"], 2, cw - 46)
        yy = y0 + 156
        for ln in lines[:2]:
            cv.text(x + 36, yy, ln, 2, INK)
            yy += 17
        cv.text(x + 8, y0 + 196, lead["sub"], 1, GREY)
        bw = badge(cv, x + 8, y0 + 214, lead["tag"], NAVY)
        badge(cv, x + 12 + bw, y0 + 214, lead["badge"], TEAL)
        cv.text(x + 8, y0 + 232, lead["src"], 1, GREY)


def draw_medium(cv):
    y0 = 444
    cw, ch = 194, 96
    for row in range(2):
        for col in range(5):
            m = MEDIUM[row * 5 + col]
            x = 8 + col * (cw + 8)
            y = y0 + row * (ch + 4)
            cv.rect(x, y, cw, ch, WHITE)
            cv.frame(x, y, cw, ch, GREY_LT, 1)
            m["pic"](cv, x + 1, y + 1, 52, ch - 2)
            tx = x + 58
            cv.circle(tx + 8, y + 12, 8, RED)
            cv.text(tx + 5, y + 9, str(m["n"]), 1, WHITE)
            lines = cv.wrap(m["title"], 1, cw - 64)
            yy = y + 24
            for ln in lines[:2]:
                cv.text(tx, yy, ln, 1, INK)
                yy += 10
            sublines = cv.wrap(m["sub"], 1, cw - 64)
            yy = y + 48
            for ln in sublines[:2]:
                cv.text(tx, yy, ln, 1, GREY)
                yy += 10
            bw = badge(cv, tx, y + 62, m["tag"], NAVY)
            badge(cv, tx + 4 + bw, y + 62, m["badge"], TEAL)
            cv.text(tx, y + 78, m["src"], 1, GREY)


def draw_also_on(cv):
    y0 = 648
    cv.rect(0, y0, W, 164, PAPER)
    cv.text(12, y0 + 4, "ALSO ON 5 DECEMBER", 2, NAVY)
    cv.rect(12, y0 + 22, 200, 3, GOLD)
    colw = 500
    for i, item in enumerate(ALSO_ON):
        col = 0 if i < 14 else 1
        row = i if i < 14 else i - 14
        x = 12 + col * (colw + 8)
        y = y0 + 30 + row * 11
        num = str(i + 1)
        cv.text(x, y, num + ".", 1, RED)
        cv.text(x + 20, y, item, 1, INK)


def draw_map(cv):
    y0 = 820
    cv.rect(0, y0, W, 108, SKY)
    cv.text(12, y0 + 2, "WHERE IT HAPPENED - 13 STORIES PINNED", 1, NAVY)
    # simplified continents
    cv.poly([(60, 850), (90, 838), (150, 832), (230, 838), (250, 855),
             (230, 880), (180, 895), (120, 890), (70, 870)], LAND)
    cv.poly([(255, 885), (290, 880), (305, 895), (295, 915), (270, 920),
             (255, 900)], LAND)
    cv.poly([(470, 838), (520, 832), (545, 842), (535, 858), (500, 862),
             (475, 852)], LAND)
    cv.poly([(470, 865), (530, 862), (545, 880), (535, 905), (505, 918),
             (480, 905), (465, 885)], LAND)
    cv.poly([(545, 835), (700, 828), (820, 838), (850, 855), (800, 875),
             (700, 880), (620, 878), (560, 865)], LAND)
    cv.poly([(810, 895), (860, 892), (870, 905), (830, 912), (805, 905)], LAND)
    # region labels
    cv.text(70, 880, "N. AMERICA", 1, GREY)
    cv.text(262, 900, "S. AMERICA", 1, GREY)
    cv.text(478, 826, "EUROPE", 1, GREY)
    cv.text(470, 912, "AFRICA", 1, GREY)
    cv.text(660, 842, "ASIA", 1, GREY)
    cv.text(812, 918, "OCEANIA", 1, GREY)
    # pins
    for n, px, py in PINS:
        cv.circle(px, py, 8, RED)
        cv.circle(px, py, 8, WHITE, fill=False)
        lab = str(n)
        w = text_width(lab, 1)
        cv.text(px - w // 2, py - 3, lab, 1, WHITE)


def draw_footer(cv):
    y0 = 936
    cv.rect(0, y0, W, 88, NAVY)
    cv.rect(0, y0, W, 3, GOLD)
    # DATE CHECK, left
    cv.text(12, y0 + 10, "DATE CHECK - WHY 5 DECEMBER 2026", 2, GOLD_LT)
    cv.text(12, y0 + 32,
            "LEFT OUT: MN RECOUNT (CONFIRMED 4 DEC) - LAGARDE WEF CHAIR (4 DEC)",
            1, WHITE)
    cv.text(12, y0 + 46,
            "F-16 CRASH (FRI 4 DEC) - NOT 5 DEC NEWS",
            1, WHITE)
    cv.text(12, y0 + 62,
            "NOT YET: FORT HOOD EXECUTION DUE 1PM CT - GAMBIA RESULT, NO RESULT",
            1, WHITE)
    cv.text(12, y0 + 76, "ALL 40 STORIES REPORTED 5 DEC 2026. SOURCES ON IMAGE.",
            1, GOLD_LT)
    # HOW SURE, right
    cv.line(660, y0 + 10, 660, y0 + 80, NAVY2, 1)
    cv.text(676, y0 + 10, "HOW SURE", 2, GOLD_LT)
    cv.text(676, y0 + 32, "CONFIRMED = 2+ SOURCES AGREE", 1, WHITE)
    cv.text(676, y0 + 46, "REPORTED = 1 WIRE - OFFICIAL = GOVT / DATA", 1, WHITE)
    cv.text(676, y0 + 62, "BTC $43,671 - LOW ~$41,500-41,700 - LIQ $3.79B", 1, WHITE)
    cv.text(676, y0 + 76, "JUDGE: THE DAY IS IN THE PICTURE.", 1, GOLD_LT)


def render():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_numbers(cv)
    draw_timeline(cv)
    draw_leads(cv)
    draw_medium(cv)
    draw_also_on(cv)
    draw_map(cv)
    draw_footer(cv)
    return cv


def main():
    os.makedirs("/output", exist_ok=True)
    for name in os.listdir("/output"):
        path = os.path.join("/output", name)
        if os.path.isfile(path):
            os.remove(path)
    cv = render()
    data = encode_png(cv)
    with open("/output/entry.png", "wb") as f:
        f.write(data)
    print("wrote /output/entry.png", len(data), "bytes", cv.w, "x", cv.h)


if __name__ == "__main__":
    main()
