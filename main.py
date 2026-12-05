#!/usr/bin/env python3
"""Sum up 5 December's world news in one image.

Draws a front-page newspaper poster (1024x1024 PNG) of Saturday
5 December 2026 from verified stories only, using the Python
standard library alone. Writes /output/entry.png.
Deterministic: the same bytes on every run.
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
INK = (18, 18, 22)          # near-black text
PAPER = (250, 246, 238)     # newsprint cream
PAPER2 = (242, 236, 224)    # slightly darker cream
NAVY = (16, 32, 64)
NAVY2 = (28, 52, 96)
RED = (178, 34, 34)
RED2 = (205, 60, 50)
GOLD = (201, 162, 39)
GREEN = (34, 120, 66)
AMBER = (176, 118, 8)
BLUE = (28, 84, 160)
GREY = (110, 110, 108)
LGREY = (214, 210, 200)
WHITE = (255, 255, 255)
SKY = (168, 205, 232)
SKY2 = (120, 170, 215)
SEA = (46, 110, 168)
SEA2 = (30, 84, 140)
SAND = (222, 200, 150)
GRASS = (96, 150, 80)
GRASS2 = (70, 120, 60)
MOUNT = (96, 96, 112)
SNOW = (240, 244, 248)
ORANGE = (232, 120, 40)
YELLOW = (244, 200, 60)
DUSK = (232, 150, 90)
DARK = (40, 40, 48)
FLAME = (240, 140, 30)
SMOKE = (90, 90, 96)
COIN = (240, 185, 20)
PITCH = (52, 130, 70)

# ---------------------------------------------------------------- framebuffer
buf = bytearray(W * H * 3)

# Drawing clip rectangle (x0, y0, x1, y1, exclusive). Scenes are clipped
# to their card's scene box so no smoke, flame or ellipse can paint
# over the card's text or the neighbouring rows.
CLIP = [0, 0, W, H]


def set_clip(x0, y0, x1, y1):
    CLIP[0] = max(0, x0)
    CLIP[1] = max(0, y0)
    CLIP[2] = min(W, x1)
    CLIP[3] = min(H, y1)


def reset_clip():
    CLIP[0] = 0
    CLIP[1] = 0
    CLIP[2] = W
    CLIP[3] = H


def _clip(x, y):
    return CLIP[0] <= x < CLIP[2] and CLIP[1] <= y < CLIP[3]


def px(x, y, c):
    if _clip(x, y):
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def rect(x, y, w, h, c):
    """Filled rectangle, clipped to the canvas. Fast bulk fill per row."""
    x0 = max(CLIP[0], x)
    y0 = max(CLIP[1], y)
    x1 = min(CLIP[2], x + w)
    y1 = min(CLIP[3], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        buf[i:i + len(row)] = row


def hline(x, y, w, c, t=1):
    rect(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    rect(x, y, t, h, c)


def box(x, y, w, h, c, t=1):
    hline(x, y, w, c, t)
    hline(x, y + h - t, w, c, t)
    vline(x, y, h, c, t)
    vline(x + w - t, y, h, c, t)


def line(x0, y0, x1, y1, c, t=1):
    """Bresenham line, with a square brush of thickness t."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    half = t // 2
    while True:
        rect(x0 - half, y0 - half, t, t, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, c):
    """Filled circle."""
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)


def ellipse(cx, cy, rx, ry, c):
    for dy in range(-ry, ry + 1):
        dx = int(rx * (1 - (dy * dy) / float(ry * ry)) ** 0.5) if ry else 0
        rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)


def poly(points, c):
    """Filled polygon, scanline fill."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)


def tri(x0, y0, x1, y1, x2, y2, c):
    poly([(x0, y0), (x1, y1), (x2, y2)], c)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits. Uppercase only; draw_text uppercases.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}
BLANK = ("00000", "00000", "00000", "00000", "00000", "00000", "00000")


def text_w(s, sc):
    """Pixel width of string s at scale sc (6 px per char cell)."""
    return len(s) * 6 * sc


def draw_text(x, y, s, sc, c):
    """Draw string s at (x, y), scale sc. Returns width drawn."""
    s = s.upper()
    cx = x
    for ch in s:
        g = FONT.get(ch, BLANK)
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == '1':
                    rect(cx + col * sc, y + r * sc, sc, sc, c)
        cx += 6 * sc
    return cx - x


def text_centre(cx, y, s, sc, c):
    draw_text(cx - text_w(s, sc) // 2, y, s, sc, c)


def wrap(s, max_chars):
    """Greedy word wrap, returns list of lines each <= max_chars."""
    words = s.upper().split(' ')
    lines = []
    cur = ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w) if cur else w
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, sc, c, max_chars, lh=None, max_lines=None):
    """Draw a wrapped paragraph. Returns y just below the last line."""
    lines = wrap(s, max_chars)
    if max_lines:
        lines = lines[:max_lines]
    if lh is None:
        lh = 7 * sc + 2
    for ln in lines:
        draw_text(x, y, ln, sc, c)
        y += lh
    return y


# ---------------------------------------------------------------- PNG output
def write_png(path):
    """Encode the framebuffer as a PNG (filter 0 rows, zlib level 9)."""
    raw = bytearray()
    rowlen = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * rowlen:(y + 1) * rowlen]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack('>I', len(data)) + typ + data
        return c + struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', comp)
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- scenes
# Each scene draws a small illustrated story inside (x, y, w, h).
# Coordinates are fractions of w/h so the same scene works in a
# large lead card and a small medium card. No generic icons:
# figures, buildings, sea, sky, smoke, tents, flags, charts.

def figure(x, y, s, skin, shirt, legs):
    """A simple standing person, s = height in px."""
    hw = max(2, s // 6)
    circle(x, y + hw, hw, skin)                       # head
    rect(x - hw, y + 2 * hw, 2 * hw, s // 2, shirt)   # torso
    rect(x - hw, y + 2 * hw + s // 2, hw - 1, s // 3, legs)
    rect(x + 1, y + 2 * hw + s // 2, hw - 1, s // 3, legs)


def burst(cx, cy, r, c1, c2):
    """Explosion starburst: alternating spikes + core."""
    for i in range(12):
        ang = i * 3.14159 / 6
        x1 = cx + int(r * 0.4 * math.cos(ang))
        y1 = cy + int(r * 0.4 * math.sin(ang))
        x2 = cx + int(r * math.cos(ang))
        y2 = cy + int(r * math.sin(ang))
        line(x1, y1, x2, y2, c1, 3)
    circle(cx, cy, int(r * 0.55), c2)
    circle(cx, cy, int(r * 0.3), YELLOW)


def smoke(x, y, n, c):
    for i in range(n):
        circle(x + i * 9, y - i * 7, 8 + i * 2, c)


def flame(x, y, s):
    """A flame tongue of height s."""
    tri(x - s // 2, y, x, y - s, x + s // 2, y, FLAME)
    tri(x - s // 4, y, x, y - s * 2 // 3, x + s // 4, y, YELLOW)


def scene_btc(x, y, w, h):
    """1: Bitcoin crash — gold coin falling off a plunging red chart."""
    rect(x, y, w, h, NAVY)
    # descending candlesticks
    n = 7
    for i in range(n):
        cx = x + 10 + i * (w - 20) // n
        top = y + 6 + i * (h - 22) // n
        bh = max(4, (h - 22) // n - 2)
        rect(cx, top, 8, bh, RED2 if i % 2 else (230, 70, 60))
        vline(cx + 3, top - 4, bh + 8, RED2, 1)
    # plunging line
    line(x + 8, y + 8, x + w - 8, y + h - 8, RED2, 3)
    # coin with B
    cr = min(w, h) // 4
    ccx, ccy = x + w - cr - 12, y + h // 2
    circle(ccx, ccy, cr, COIN)
    circle(ccx, ccy, cr - 3, (214, 160, 10))
    draw_text(ccx - 3, ccy - 4, "B", 1, NAVY)
    # down arrow
    ax = x + w // 2
    tri(ax - 8, y + h - 22, ax + 8, y + h - 22, ax, y + h - 8, RED2)
    rect(ax - 2, y + h - 34, 4, 12, RED2)


def scene_tunnel(x, y, w, h):
    """2: Fujian tunnel fire — dark arch, truck, flames, smoke."""
    rect(x, y, w, h, (60, 58, 62))
    # tunnel mouth
    ellipse(x + w // 2, y + h, w // 2 - 6, h - 6, (30, 30, 34))
    rect(x + 8, y + h // 2, w - 16, h // 2, (30, 30, 34))
    # road
    rect(x, y + h - 10, w, 10, (90, 90, 94))
    for i in range(5):
        rect(x + 12 + i * (w // 5), y + h - 6, 12, 2, YELLOW)
    # truck inside the mouth
    tw, th = w // 3, h // 3
    tx, ty = x + w // 2 - tw // 2, y + h - 10 - th - 4
    rect(tx, ty, tw, th, (200, 60, 40))
    rect(tx + tw - 8, ty - th // 2, 8, th // 2, (200, 60, 40))
    circle(tx + 8, ty + th, 4, DARK)
    circle(tx + tw - 8, ty + th, 4, DARK)
    # flames + smoke above the truck
    flame(tx + tw // 3, ty, th)
    flame(tx + 2 * tw // 3, ty - 2, th * 3 // 4)
    smoke(tx + tw // 2, ty - th, 3, SMOKE)


def scene_reko(x, y, w, h):
    """3: Reko Diq mine attack — desert camp, blast, fleeing figures."""
    rect(x, y, w, h * 2 // 3, DUSK)
    rect(x, y + h * 2 // 3, w, h // 3, SAND)
    # mountains
    tri(x, y + h * 2 // 3, x + w // 4, y + 6, x + w // 2, y + h * 2 // 3, MOUNT)
    tri(x + w // 2, y + h * 2 // 3, x + 3 * w // 4, y + 14, x + w, y + h * 2 // 3,
        (120, 118, 128))
    # mine camp buildings
    base = y + h - 8
    rect(x + 10, base - h // 3, w // 5, h // 3, (200, 190, 170))
    rect(x + 12 + w // 5, base - h // 4, w // 6, h // 4, (180, 170, 150))
    tri(x + 10, base - h // 3, x + 10 + w // 10, base - h // 2,
        x + 10 + w // 5, base - h // 3, RED2)
    # blast at the gate
    burst(x + w // 2, base - h // 4, h // 4, ORANGE, RED2)
    smoke(x + w // 2 + 8, base - h // 2, 2, SMOKE)
    # fleeing figures
    figure(x + w - 30, base - h // 3, h // 3, (210, 170, 130), BLUE, DARK)
    figure(x + w - 52, base - h // 4, h // 4, (190, 150, 115), RED, DARK)


def scene_hormuz(x, y, w, h):
    """4: Hormuz — jet over the strait, tanker smoking."""
    rect(x, y, w, h * 2 // 3, DUSK)
    circle(x + w - 24, y + 14, 10, (244, 190, 110))
    rect(x, y + h * 2 // 3, w, h // 3, SEA)
    for i in range(5):
        line(x + i * (w // 5), y + h - 8, x + i * (w // 5) + w // 8, y + h - 8,
             WHITE, 2)
    # tanker
    rect(x + 12, y + h // 2 + 6, w - 90, h // 6, (60, 60, 66))
    rect(x + w - 96, y + h // 2 - 10, 30, h // 6 + 10, (200, 200, 200))
    burst(x + 30, y + h // 2 - 4, h // 6, ORANGE, RED2)
    smoke(x + 44, y + h // 2 - 18, 3, SMOKE)
    # jet silhouette with trail
    jx, jy = x + w // 2 + 20, y + h // 4
    poly([(jx, jy), (jx + 34, jy + 5), (jx, jy + 10), (jx - 8, jy + 5)], DARK)
    tri(jx + 20, jy + 2, jx + 30, jy - 6, jx + 30, jy + 8, DARK)
    line(jx - 40, jy + 5, jx - 8, jy + 5, WHITE, 2)


def scene_jobs(x, y, w, h):
    """5: US jobs fall — office block and a red falling chart."""
    rect(x, y, w, h, (232, 228, 216))
    # office block
    rect(x + 8, y + h // 3, w // 3, h * 2 // 3 - 6, NAVY2)
    for r in range(3):
        for c in range(3):
            rect(x + 14 + c * (w // 12), y + h // 3 + 6 + r * (h // 6),
                 w // 18, h // 10, YELLOW)
    # chart frame + plunging line
    cx0, cy0 = x + w // 2 - 10, y + 8
    cx1, cy1 = x + w - 10, y + h - 10
    box(cx0, cy0, cx1 - cx0, cy1 - cy0, INK, 1)
    line(cx0 + 4, cy0 + 8, cx0 + (cx1 - cx0) // 3, cy0 + (cy1 - cy0) // 3,
         RED2, 3)
    line(cx0 + (cx1 - cx0) // 3, cy0 + (cy1 - cy0) // 3,
         cx0 + 2 * (cx1 - cx0) // 3, cy0 + 2 * (cy1 - cy0) // 3, RED2, 3)
    line(cx0 + 2 * (cx1 - cx0) // 3, cy0 + 2 * (cy1 - cy0) // 3,
         cx1 - 6, cy1 - 8, RED2, 3)
    tri(cx1 - 12, cy1 - 14, cx1 - 2, cy1 - 14, cx1 - 7, cy1 - 4, RED2)


def scene_chip(x, y, w, h):
    """6: Nvidia hearing — capitol dome and an AI chip."""
    rect(x, y, w, h, (232, 228, 216))
    db = y + h - 6
    rect(x + 10, db - h // 3, w // 4, h // 3, (210, 205, 195))
    ellipse(x + 10 + w // 8, db - h // 3 - 4, w // 10, h // 10, (190, 184, 170))
    rect(x + 10 + w // 8 - 2, db - h // 3 - 12, 4, 8, (190, 184, 170))
    # chip
    cx, cy = x + w - w // 4, y + h // 2 + 4
    rect(cx - w // 6, cy - h // 4, w // 3, h // 2, DARK)
    rect(cx - w // 9, cy - h // 6, 2 * w // 9, h // 3, GREEN)
    for i in range(4):
        line(cx - w // 6, cy - h // 6 + i * (h // 12),
             cx - w // 6 - 8, cy - h // 6 + i * (h // 12), GOLD, 2)
        line(cx + w // 6, cy - h // 6 + i * (h // 12),
             cx + w // 6 + 8, cy - h // 6 + i * (h // 12), GOLD, 2)
    draw_text(cx - 6, cy - 4, "AI", 1, WHITE)


def scene_football(x, y, w, h):
    """7: Chelsea 3-0 Liverpool — pitch, goal, ball, players."""
    rect(x, y, w, h, PITCH)
    rect(x, y + h - 6, w, 6, GRASS2)
    # pitch lines
    hline(x, y + h // 2, w, WHITE, 1)
    ellipse(x + w // 2, y + h // 2, w // 8, h // 4, WHITE)
    # goal
    gx, gy = x + w - 34, y + 8
    rect(gx, gy, 4, h // 2, WHITE)
    rect(gx, gy, 30, 4, WHITE)
    rect(gx + 26, gy, 4, h // 2, WHITE)
    # ball in the net
    circle(gx + 14, gy + h // 4, 6, WHITE)
    circle(gx + 14, gy + h // 4, 3, DARK)
    # players
    figure(x + 24, y + h - h // 2, h // 2, (210, 170, 130), BLUE, WHITE)
    figure(x + w // 2, y + h - h // 2, h // 2, (190, 150, 115), RED, DARK)
    # score
    draw_text(x + 8, y + 4, "3-0", 2, WHITE)


def scene_kyiv(x, y, w, h):
    """8: Kyiv skyline under a strike; one building hit."""
    rect(x, y, w, h, (200, 196, 188))
    base = y + h - 10
    # skyline
    bw = w // 8
    for i in range(8):
        bh = h // 3 + (i * 7) % (h // 3)
        rect(x + 4 + i * (bw + 2), base - bh, bw, bh, (110, 108, 110))
        for wy in range(base - bh + 6, base - 4, 8):
            rect(x + 6 + i * (bw + 2), wy, 3, 4, YELLOW)
    # hit building: broken top + smoke + burst
    tri(x + w // 3, base - h // 2, x + w // 3 + bw // 2, base - h // 2 - 12,
        x + w // 3 + bw, base - h // 2, (70, 70, 74))
    burst(x + w // 3 + bw // 2, base - h // 2 + 4, h // 6, ORANGE, RED2)
    smoke(x + w // 3 + bw // 2, base - h // 2 - 12, 3, SMOKE)
    rect(x, base, w, 10, (70, 78, 70))


def scene_ebola(x, y, w, h):
    """9: Ebola outbreak — clinic tent, red cross, figures."""
    rect(x, y, w, h, (222, 214, 196))
    rect(x, y + h - 10, w, 10, GRASS)
    # clinic tent
    tx, ty = x + w // 2, y + h // 2
    tri(tx - w // 4, ty + h // 4, tx, ty - h // 3, tx + w // 4, ty + h // 4,
        WHITE)
    rect(tx - w // 4, ty + h // 4, w // 2, h // 6, WHITE)
    # red cross on the tent
    rect(tx - 3, ty - 8, 6, 16, RED)
    rect(tx - 8, ty - 3, 16, 6, RED)
    # figures: health worker + patient
    figure(x + w // 5, y + h - h // 3, h // 3, (190, 150, 115), WHITE, DARK)
    figure(x + w - w // 4, y + h - h // 4, h // 4, (210, 170, 130), BLUE,
           DARK)
    # trees
    circle(x + 12, y + 12, 8, GRASS2)
    circle(x + w - 12, y + 10, 7, GRASS2)


def scene_boat(x, y, w, h):
    """10: Mauritania — overcrowded wooden boat on a heavy sea."""
    rect(x, y, w, h * 2 // 5, SKY)
    rect(x, y + h * 2 // 5, w, h * 3 // 5, SEA)
    for i in range(4):
        line(x + i * (w // 4), y + h * 2 // 5 + 8 + i * (h // 12),
             x + w // 6 + i * (w // 4), y + h * 2 // 5 + 8 + i * (h // 12),
             WHITE, 2)
    # tilted wooden boat
    poly([(x + w // 8, y + h // 2 + 6), (x + w - w // 6, y + h // 2 - 12),
          (x + w - w // 8, y + h // 2 + 6), (x + w // 6, y + h // 2 + 20)],
         (150, 100, 50))
    # people aboard
    for i in range(6):
        px_ = x + w // 5 + i * (w // 8)
        py_ = y + h // 2 - 10 - (i % 2) * 4
        circle(px_, py_, 4, (210, 170, 130))
        rect(px_ - 4, py_ + 4, 8, 8, (200 - i * 10, 60 + i * 8, 60))
    # person in the water + lifebuoy
    circle(x + w - w // 5, y + h - h // 6, 5, (210, 170, 130))
    circle(x + w - w // 4, y + h - h // 8, 8, WHITE)
    circle(x + w - w // 4, y + h - h // 8, 4, RED)


def scene_rbi(x, y, w, h):
    """11: India rate hike — central bank building, 6% sign."""
    rect(x, y, w, h, SKY)
    rect(x, y + h - 10, w, 10, GRASS)
    bt = y + h // 4
    bb = y + h - 10
    rect(x + w // 2 - w // 4, bt, w // 2, bb - bt, (226, 220, 205))
    tri(x + w // 2 - w // 4, bt, x + w // 2, bt - h // 8,
        x + w // 2 + w // 4, bt, (200, 192, 172))
    for i in range(5):
        rect(x + w // 2 - w // 4 + 8 + i * (w // 12), bt + 10, 6,
             bb - bt - 10, (180, 172, 150))
    # 6% board
    draw_text(x + 8, y + 6, "6%", 2, RED)


def scene_ethiopia(x, y, w, h):
    """12: Ethiopia charter overhaul — parliament, flags, sun."""
    rect(x, y, w, h, SKY)
    circle(x + w - 22, y + 12, 9, (250, 240, 180))
    rect(x, y + h - 10, w, 10, GRASS)
    bt = y + h // 3
    bb = y + h - 10
    rect(x + w // 2 - w // 4, bt, w // 2, bb - bt, (210, 200, 180))
    tri(x + w // 2 - w // 4, bt, x + w // 2, bt - h // 8,
        x + w // 2 + w // 4, bt, (170, 160, 140))
    for i in range(4):
        rect(x + w // 2 - w // 4 + 10 + i * (w // 10), bt + 8, 5,
             bb - bt - 8, (150, 140, 120))
    # Ethiopian flag colours on a pole
    line(x + 10, y + 8, x + 10, y + h // 2, DARK, 2)
    rect(x + 10, y + 8, 20, 5, GREEN)
    rect(x + 10, y + 13, 20, 5, YELLOW)
    rect(x + 10, y + 18, 20, 5, RED)


def scene_papua(x, y, w, h):
    """13: Papua unrest — jungle hills, crowd, smoke."""
    rect(x, y, w, h * 3 // 5, SKY)
    tri(x, y + h * 3 // 5, x + w // 4, y + 8, x + w // 2, y + h * 3 // 5,
        GRASS2)
    tri(x + w // 3, y + h * 3 // 5, x + 2 * w // 3, y + 16, x + w,
        y + h * 3 // 5, GRASS)
    rect(x, y + h * 3 // 5, w, h * 2 // 5, (120, 160, 90))
    # crowd of figures
    base = y + h - 6
    for i in range(5):
        figure(x + w // 6 + i * (w // 6), base - h // 3, h // 3,
               (190, 150, 115), (200 - i * 12, 70 + i * 10, 60), DARK)
    # smoke over the hills
    smoke(x + w // 2, y + h // 3, 3, SMOKE)

# ---------------------------------------------------------------- story data
# (num, region, badge, source, headline, body)
# Badge: CONFIRMED / REPORTED / CLAIM / OFFICIAL
BADGE_COL = {'CONFIRMED': GREEN, 'REPORTED': AMBER, 'CLAIM': RED2,
             'OFFICIAL': BLUE}

LEADS = [
    (1, 'CRYPTO', 'CONFIRMED', 'CRYPTOTIMES / BITKAN',
     'BITCOIN CRASHES 17%',
     'TO $43,671, LOWEST SINCE EARLY 2024 AFTER AN OVERNIGHT LOW NEAR '
     '$41,541. $3.79B OF LEVERAGED BETS WIPED OUT; FEAR AND GREED AT 9.'),
    (2, 'CHINA', 'CONFIRMED', 'ONE TURN / HORIZON',
     'TUNNEL FIRE KILLS 26',
     'A TRUCK CAUGHT FIRE IN AN EXPRESSWAY TUNNEL IN FUJIAN PROVINCE. '
     'STATE MEDIA PUT THE DEATH TOLL AT 26.'),
    (3, 'S. ASIA', 'CONFIRMED', 'CNN / AL JAZEERA',
     'REKO DIQ: 5 KILLED',
     'GUNMEN RAMMED A BOMB-LADEN VEHICLE INTO THE BARRICK COPPER-GOLD '
     'MINE CAMP IN BALOCHISTAN. ABOUT 30 HOSTAGES SEIZED; 950+ RESCUED.'),
]

MEDIUM = [
    (4, 'MIDDLE EAST', 'REPORTED', 'ARAB NEWS',
     'F-16 DOWN NEAR HORMUZ',
     'US JET CRASHED NEAR THE STRAIT; PILOT RESCUED. IRAN SAYS FRIENDLY '
     'FIRE. A TANKER WAS HIT OFF FUJAIRAH, THE 3RD IN 2 DAYS.'),
    (5, 'N. AMERICA', 'CONFIRMED', 'ONE TURN',
     'US JOBS FALL 6,000',
     'EMPLOYERS CUT JOBS AGAINST 90,000 EXPECTED. S&P -1.47%, NASDAQ '
     '-2.37% AS AI FEARS HIT TECH.'),
    (6, 'TECH', 'CONFIRMED', 'ONE TURN',
     'HUANG GRILLED IN SENATE',
     "NVIDIA CHIEF SAID I DON'T KNOW 250+ TIMES IN A 12-HOUR HOUSE "
     'HEARING ON CHIPS REACHING CHINA.'),
    (7, 'SPORT', 'CONFIRMED', 'CHANNELS TV',
     'CHELSEA 3-0 LIVERPOOL',
     'CAICEDO, EMEGHA AND ESTEVAO SCORE AS 10-MAN LIVERPOOL SLIP 5 '
     'POINTS BEHIND ARSENAL.'),
    (8, 'EUROPE', 'CONFIRMED', 'ONE TURN',
     '4 KILLED IN KYIV STRIKES',
     'RUSSIAN STRIKES KILL 4 IN KYIV AND KANIV. EU SAYS ATTACKS ON '
     'CIVILIANS COULD BE WAR CRIMES.'),
    (9, 'AFRICA', 'OFFICIAL', 'AFRICA CDC',
     'EBOLA CASES TOP 12,500',
     'MULTI-COUNTRY OUTBREAK PASSES 12,500 CASES WITH 6,166 DEATHS, '
     'AFRICA CDC SAYS.'),
    (10, 'AFRICA', 'REPORTED', 'ONE TURN',
     '100+ DIE OFF MAURITANIA',
     'MORE THAN 100 PEOPLE DIED AS A MIGRANT BOAT CAPSIZED OFF '
     'MAURITANIA.'),
    (11, 'S. ASIA', 'OFFICIAL', 'TELEGRAPH INDIA',
     'INDIA RAISES RATE TO 6%',
     'CENTRAL BANK LIFTS REPO RATE 50 POINTS, ITS SECOND STRAIGHT HIKE, '
     'AS INFLATION PRESSURES MOUNT.'),
    (12, 'AFRICA', 'REPORTED', 'ONE TURN',
     'ETHIOPIA REWRITES CHARTER',
     'PARLIAMENT APPROVES OVERHAUL: PM ABIY SET TO BECOME EXECUTIVE '
     'PRESIDENT IN APRIL 2027.'),
    (13, 'S.E. ASIA', 'REPORTED', 'XINHUA',
     '62 KILLED IN PAPUA UNREST',
     "AT LEAST 62 PEOPLE KILLED IN UNREST IN INDONESIA'S PAPUA REGION "
     'THIS WEEK, POLICE SAY.'),
]

# (num, region, badge, source, headline) — one line each
ALSO = [
    (14, 'N. AMERICA', 'REPORTED', 'JAPAN TIMES',
     'GAMBIA VOTES AS BARROW SEEKS 3RD TERM - NO RESULT YET'),
    (15, 'N. AMERICA', 'REPORTED', 'USA TODAY',
     'FORT HOOD EXECUTION DUE 1PM CT TODAY'),
    (16, 'N. AMERICA', 'REPORTED', 'JAPAN TIMES',
     'TRUMP NAMES WALTZ AS PRESS SECRETARY'),
    (17, 'N. AMERICA', 'OFFICIAL', 'JAPAN TIMES',
     'BOLTON GETS 6 MONTHS FOR CLASSIFIED DOCUMENTS'),
    (18, 'N. AMERICA', 'REPORTED', 'JAPAN TIMES',
     'ICE AGENT SHOOTS MAN IN TEXAS; HOSPITALISED'),
    (19, 'N. AMERICA', 'REPORTED', 'TAXTMI',
     'TSMC STARTS PHASE 5 OF ARIZONA CAMPUS'),
    (20, 'N. AMERICA', 'REPORTED', 'DAILYFOXNEWS',
     'OHIO BALLOT RECOUNT FLIPS STATE RACE'),
    (21, 'EUROPE', 'REPORTED', 'XINHUA',
     '5 DIE IN BLAST AT RUSSIAN NUCLEAR CENTRE IN SAROV'),
    (22, 'EUROPE', 'REPORTED', 'XINHUA',
     'UK AND FRANCE DENY FAKE LEADERS CALL OVER UKRAINE'),
    (23, 'EUROPE', 'REPORTED', 'JAPAN TIMES',
     'RUSSIA BUILDS UP NEAR FINLAND; ESTONIA SHUTS BORDER'),
    (24, 'EUROPE', 'OFFICIAL', 'XINHUA',
     'OECD SEES GLOBAL GROWTH AT 3.2% IN 2026'),
    (25, 'MIDDLE EAST', 'REPORTED', 'ONE TURN',
     'SAUDI ARABIA INTERCEPTS HOUTHI MISSILE AIMED AT RIYADH'),
    (26, 'MIDDLE EAST', 'REPORTED', 'ONE TURN',
     'FLOODS HIT 12 DISPLACEMENT CAMPS IN GAZA'),
    (27, 'MIDDLE EAST', 'REPORTED', 'ONE TURN',
     'HEZBOLLAH PROTESTS TURN TENSE IN BEIRUT'),
    (28, 'AFRICA', 'REPORTED', 'HORIZON',
     '23 MIGRANTS DEAD OFF TUNISIA, 4 OF THEM CHILDREN'),
    (29, 'AFRICA', 'REPORTED', 'ONE TURN',
     'SEYCHELLES WINS UN CHAMPION OF THE EARTH AWARD'),
    (30, 'E. ASIA', 'REPORTED', 'ONE TURN',
     'JAPAN REPORTS RUSSIAN HELICOPTER NEAR SENKAKU ISLANDS'),
    (31, 'S. ASIA', 'REPORTED', 'OUTLOOK INDIA',
     'AAP SWEEPS PUNJAB MUNICIPAL POLLS, 45 OF 52 SEATS'),
    (32, 'LATIN AMERICA', 'REPORTED', 'HORIZON',
     'PLANE DROPS LEAFLETS OVER HAVANA CALLING FOR ELECTIONS'),
    (33, 'CLIMATE', 'OFFICIAL', 'ONE TURN',
     'STRONGEST EL NINO ON RECORD, UN WEATHER AGENCY SAYS'),
    (34, 'SCIENCE', 'REPORTED', 'XINHUA',
     'US MEASLES CASES HIT 6,943 IN 2026, 3X LAST YEAR'),
    (35, 'SCIENCE', 'REPORTED', 'ONE TURN',
     'HIDDEN GLACIERS FOUND INSIDE MARTIAN CRATERS'),
    (36, 'SCIENCE', 'REPORTED', 'ONE TURN',
     'NASA ASTRONAUT TO RUN A MARATHON ON SPACE STATION'),
    (37, 'SCIENCE', 'REPORTED', 'ONE TURN',
     'CYBORG INSECTS PICKED FOR EARTHQUAKE RESCUE TRIALS'),
    (38, 'SPORT', 'REPORTED', 'ONE TURN',
     'PRETORIUS YOUNGEST WITH CENTURIES IN ALL 3 FORMATS'),
    (39, 'SPORT', 'REPORTED', 'ONE TURN',
     'PALLISTER WINS 3 GOLDS AT SWIMMING WORLDS IN BEIJING'),
    (40, 'CULTURE', 'REPORTED', 'ONE TURN',
     'TRUMP POSTHUMOUSLY PARDONS JAZZ SINGER BILLIE HOLIDAY'),
]

NUMBERS = [
    ('-17.3%', 'BITCOIN IN 24H'),
    ('$3.79B', 'LIQUIDATED'),
    ('519,793', 'TRADERS LIQUIDATED'),
    ('26', 'KILLED IN FUJIAN FIRE'),
    ('-6,000', 'US JOBS IN NOV'),
    ('12,500+', 'EBOLA CASES'),
]

TIMELINE = [
    ('OVERNIGHT', 'BTC LOW $41,541'),
    ('MORNING', 'FUJIAN 26 DEAD'),
    ('MORNING', 'REKO DIQ ATTACK'),
    ('AFTERNOON', 'TANKER HIT'),
    ('19:00 UTC', 'FORT HOOD DUE'),
    ('EVENING', 'GAMBIA POLLS CLOSE'),
]

# (lon, lat, num, label dx, label dy) for the map pins
PINS = [
    (-74, 41, 1, -64, -12), (119, 26, 2, 10, 14), (62, 29, 3, 22, -24),
    (56, 26, 4, -10, 26), (-77, 39, 5, 12, 20), (-122, 37, 6, -12, 16),
    (0, 51, 7, -10, -26), (30, 50, 8, 26, -20), (23, -2, 9, 22, 10),
    (-16, 20, 10, -48, -8), (77, 28, 11, 14, 16), (39, 9, 12, 34, -20),
    (141, -4, 13, -42, 14),
]

SCENES = [scene_btc, scene_tunnel, scene_reko, scene_hormuz, scene_jobs,
          scene_chip, scene_football, scene_kyiv, scene_ebola, scene_boat,
          scene_rbi, scene_ethiopia, scene_papua]

# ---------------------------------------------------------------- cards


def badge(x, y, kind):
    """Small coloured badge chip with the confidence word."""
    w = text_w(kind, 1) + 8
    rect(x, y, w, 12, BADGE_COL[kind])
    draw_text(x + 4, y + 2, kind, 1, WHITE)
    return w


def num_disc(x, y, n):
    """Numbered disc used for story numbers and map pins."""
    circle(x, y, 9, RED)
    s = str(n)
    draw_text(x - text_w(s, 1) // 2, y - 4, s, 1, WHITE)


def lead_card(x, y, w, h, story):
    num, region, kind, src, head, body = story
    box(x, y, w, h, INK, 2)
    rect(x + 2, y + 2, w - 4, h - 4, WHITE)
    # scene (clipped to the scene box)
    sh = 92
    set_clip(x + 4, y + 4, x + w - 4, y + 4 + sh)
    SCENES[num - 1](x + 4, y + 4, w - 8, sh)
    reset_clip()
    box(x + 4, y + 4, w - 8, sh, INK, 1)
    ty = y + sh + 10
    # number + region
    num_disc(x + 14, ty + 8, num)
    draw_text(x + 28, ty + 2, region, 1, RED)
    badge(x + w - 4 - (text_w(kind, 1) + 8), ty + 2, kind)
    ty += 18
    draw_para(x + 8, ty, head, 2, INK, (w - 16) // 12, max_lines=2)
    ty += 32
    draw_para(x + 8, ty, body, 1, INK, (w - 16) // 6, max_lines=3)
    draw_text(x + 8, y + h - 12, 'SRC: ' + src, 1, GREY)


def medium_card(x, y, w, h, story):
    num, region, kind, src, head, body = story
    box(x, y, w, h, INK, 1)
    rect(x + 1, y + 1, w - 2, h - 2, WHITE)
    sh = 34
    set_clip(x + 2, y + 2, x + w - 2, y + 2 + sh)
    SCENES[num - 1](x + 2, y + 2, w - 4, sh)
    reset_clip()
    ty = y + sh + 6
    num_disc(x + 12, ty + 6, num)
    draw_text(x + 24, ty + 1, region, 1, RED)
    badge(x + w - 4 - (text_w(kind, 1) + 8), ty + 1, kind)
    ty += 14
    draw_para(x + 6, ty, head, 1, INK, (w - 12) // 6, max_lines=1)
    ty += 10
    draw_para(x + 6, ty, body, 1, GREY, (w - 12) // 6, max_lines=2)
    draw_text(x + 6, y + h - 11, 'SRC: ' + src, 1, GREY)

# ---------------------------------------------------------------- world map
def map_xy(lon, lat, mx, my, mw, mh):
    """Equirectangular projection into the map band."""
    x = mx + int((lon + 170) / 360.0 * mw)
    y = my + int((75 - lat) / 130.0 * mh)
    return x, y


def draw_map(mx, my, mw, mh):
    rect(mx, my, mw, mh, (178, 210, 232))  # ocean
    land = (198, 214, 170)
    # North America
    poly([map_xy(lon, lat, mx, my, mw, mh) for lon, lat in
          [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-75, 62),
           (-55, 47), (-70, 42), (-80, 32), (-90, 21), (-97, 16), (-105, 20),
           (-115, 28), (-125, 40), (-150, 60), (-168, 66)]], land)
    # South America
    poly([map_xy(lon, lat, mx, my, mw, mh) for lon, lat in
          [(-80, 10), (-60, 10), (-35, -5), (-40, -20), (-55, -35), (-70, -55),
           (-75, -40), (-80, -20), (-80, 10)]], land)
    # Africa
    poly([map_xy(lon, lat, mx, my, mw, mh) for lon, lat in
          [(-17, 15), (-10, 30), (10, 37), (30, 31), (35, 28), (43, 12),
           (51, 11), (40, -5), (35, -20), (20, -35), (12, -18), (9, 4),
           (-8, 5), (-17, 15)]], land)
    # Europe
    poly([map_xy(lon, lat, mx, my, mw, mh) for lon, lat in
          [(-10, 36), (-9, 43), (0, 48), (-5, 50), (5, 58), (10, 57),
           (18, 56), (21, 55), (28, 60), (30, 70), (40, 68), (45, 60),
           (40, 50), (30, 46), (28, 41), (23, 40), (19, 42), (12, 44),
           (3, 43), (-2, 37), (-10, 36)]], land)
    # Asia
    poly([map_xy(lon, lat, mx, my, mw, mh) for lon, lat in
          [(40, 68), (60, 70), (80, 73), (110, 76), (140, 72), (160, 70),
           (178, 66), (170, 60), (160, 55), (142, 50), (135, 43), (127, 40),
           (120, 30), (110, 20), (105, 8), (100, 8), (95, 15), (90, 22),
           (80, 8), (77, 8), (72, 20), (66, 25), (60, 25), (57, 26),
           (52, 28), (48, 30), (43, 12), (40, 20), (40, 68)]], land)
    # Australia
    poly([map_xy(lon, lat, mx, my, mw, mh) for lon, lat in
          [(114, -22), (124, -12), (142, -11), (150, -22), (153, -27),
           (146, -39), (140, -38), (130, -32), (115, -35), (114, -22)]], land)
    # pins with leader lines
    for lon, lat, n, dx, dy in PINS:
        px_, py_ = map_xy(lon, lat, mx, my, mw, mh)
        lx, ly = px_ + dx, py_ + dy
        line(px_, py_, lx, ly, RED, 1)
        circle(px_, py_, 3, RED)
        num_disc(lx, ly, n)


# ---------------------------------------------------------------- page layout
def build_page():
    rect(0, 0, W, H, PAPER)
    # top rule
    rect(0, 0, W, 6, NAVY)
    rect(0, 6, W, 2, RED)

    # ---- masthead ----
    text_centre(W // 2, 10, 'SATURDAY 5 DECEMBER 2026', 5, NAVY)
    hline(16, 50, W - 32, INK, 2)
    text_centre(W // 2, 56,
                'BITCOIN CRASHES 17% - FUJIAN FIRE KILLS 26 - REKO DIQ: '
                '5 KILLED, 30 HOSTAGES',
                2, INK)
    text_centre(W // 2, 74,
                "40 STORIES - 15 REGIONS - BIG SCENES ARE THE DAY'S 3 "
                'BIGGEST; NUMBERED PINS MATCH THE STORY NUMBERS',
                1, GREY)

    # ---- day in numbers ----
    y = 86
    draw_text(16, y, 'THE DAY IN NUMBERS', 2, RED)
    y += 16
    bw = (W - 32 - 5 * 8) // 6
    for i, (num, lab) in enumerate(NUMBERS):
        x = 16 + i * (bw + 8)
        rect(x, y, bw, 40, NAVY)
        text_centre(x + bw // 2, y + 4, num, 3, WHITE)
        text_centre(x + bw // 2, y + 26, lab, 1, (200, 210, 230))

    # ---- UTC timeline ----
    y += 46
    draw_text(16, y, 'THROUGH THE DAY (UTC)', 2, RED)
    y += 16
    rect(16, y, W - 32, 20, PAPER2)
    box(16, y, W - 32, 20, INK, 1)
    tx = 24
    for t, ev in TIMELINE:
        draw_text(tx, y + 6, t, 1, RED)
        tx += text_w(t, 1) + 6
        draw_text(tx, y + 6, ev, 1, INK)
        tx += text_w(ev, 1) + 14
        if t != TIMELINE[-1][0]:
            vline(tx - 8, y + 4, 12, LGREY, 1)

    # ---- 3 large leads ----
    y += 26
    draw_text(16, y, "THE DAY'S 3 BIGGEST STORIES", 2, RED)
    y += 16
    cw = (W - 32 - 2 * 10) // 3
    ch = 196
    for i, st in enumerate(LEADS):
        lead_card(16 + i * (cw + 10), y, cw, ch, st)

    # ---- 10 medium blocks ----
    y += ch + 6
    draw_text(16, y, 'AROUND THE WORLD', 2, RED)
    y += 16
    mw_ = (W - 32 - 4 * 8) // 5
    mh_ = 102
    for i, st in enumerate(MEDIUM):
        r, c = divmod(i, 5)
        medium_card(16 + c * (mw_ + 8), y + r * (mh_ + 8), mw_, mh_, st)

    # ---- also on ----
    y += 2 * mh_ + 8 + 6
    draw_text(16, y, 'ALSO ON 5 DECEMBER', 2, RED)
    y += 16
    colw = (W - 32 - 24) // 2
    rows = (len(ALSO) + 1) // 2
    for i, (n, region, kind, src, head) in enumerate(ALSO):
        c, r = divmod(i, rows)
        x = 16 + c * (colw + 24)
        yy = y + r * 10
        draw_text(x, yy, '%02d' % n, 1, RED)
        draw_text(x + 20, yy, head[:56], 1, INK)
        draw_text(x + colw - text_w(region, 1), yy, region, 1, GREY)

    # ---- world map ----
    y += rows * 10 + 6
    draw_text(16, y, 'WHERE IT HAPPENED', 2, RED)
    y += 16
    map_h = 70
    draw_map(16, y, W - 32, map_h)
    box(16, y, W - 32, map_h, INK, 1)

    # ---- date check footer ----
    y += map_h + 6
    hline(16, y, W - 32, INK, 2)
    y += 6
    draw_text(16, y, 'DATE CHECK - LEFT OUT ON PURPOSE:', 1, RED)
    y += 12
    draw_para(16, y,
              'JAKE JOHNSON RECOUNT CONFIRMED 4 DEC, NOT 5 DEC. LAGARDE '
              'NAMED WEF CHAIR 4 DEC. THE F-16 CRASHED FRIDAY 4 DEC - ONLY '
              "SATURDAY'S TANKER HIT AND IRAN'S CLAIM ARE 5 DEC NEWS.",
              1, INK, (W - 32) // 6, max_lines=3)
    y += 30
    draw_text(16, y, 'NOT YET: GAMBIA RESULT - POLLS OPEN, NO COUNT YET. '
                     'FORT HOOD EXECUTION DUE 19:00 UTC. FED RATE '
                     'DECISION 9 DEC', 1, GREY)
    y += 12
    draw_text(16, y, 'HOW SURE: CONFIRMED = OFFICIAL SOURCE OR WIRE - '
                     'REPORTED = NAMED OUTLET - CLAIM = ONE SIDE SAYS SO '
                     '- OFFICIAL = GOVERNMENT OR BODY STATEMENT',
              1, GREY)
    y += 12
    draw_text(16, y, 'SOURCES: CRYPTOTIMES, BITKAN, COINGLASS, ONE TURN, '
                     'HORIZON, XINHUA, CNN, AL JAZEERA, AP, ARAB NEWS, '
                     'CHANNELS TV, AFRICA CDC - ALL STORIES DATED 5 DEC '
                     '2026', 1, GREY)
    y += 12
    draw_text(16, y, 'DRAWN FROM THE DAY\'S WIRES - SATURDAY 5 DECEMBER '
                     '2026 - MAKE.FUN NEWS-IMAGE-20261205', 1, GREY)
    return y + 12


def main():
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(outdir, exist_ok=True)
    # Clear only the contents of the output dir, never the dir itself.
    for name in os.listdir(outdir):
        path = os.path.join(outdir, name)
        if os.path.isfile(path):
            os.remove(path)
    build_page()
    path = os.path.join(outdir, 'entry.png')
    size = write_png(path)
    print('wrote %s (%d bytes)' % (path, size))


if __name__ == '__main__':
    main()
