#!/usr/bin/env python3
"""News-image 20261128 — draws a dense newspaper front page for Saturday
28 November 2026 from stories.json. Pure Pillow, no network, deterministic.
Renders master2048.png (2048x2048) and entry.png (1024x1024, <=1 MiB)."""

import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 2048
M = 46                      # outer margin
INNER = W - 2 * M           # 1956

# ---- palette: cream newspaper, navy, brick red, teal -----------------------
CREAM = (247, 243, 233)
PAPER = (252, 249, 240)
INK = (26, 26, 24)
NAVY = (31, 58, 95)
BRICK = (178, 58, 38)
TEAL = (31, 118, 110)
GOLD = (197, 148, 44)
GREY = (110, 105, 92)
LIGHT_LINE = (201, 192, 172)
MAP_SEA = (226, 235, 228)
MAP_LAND = (205, 214, 196)
MAP_EDGE = (120, 130, 110)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap returning a list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(draw, x, y, lines, fnt, fill=INK, leading=None, align="left",
               width=None):
    """Draw lines of text; returns y just below the last line."""
    if leading is None:
        leading = int(fnt.size * 1.22)
    for ln in lines:
        if align == "center":
            draw.text((x + width // 2, y), ln, font=fnt, fill=fill,
                      anchor="ma")
        else:
            draw.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y


def rule(draw, x0, y, x1, color=INK, width=3):
    draw.line([(x0, y), (x1, y)], fill=color, width=width)


def thin_rule(draw, x0, y, x1, color=LIGHT_LINE, width=2):
    draw.line([(x0, y), (x1, y)], fill=color, width=width)


def num_badge(draw, cx, cy, n, r=26, fill=BRICK):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill,
                 outline=(255, 255, 255), width=3)
    f = font(SANS_B, int(r * 1.05))
    draw.text((cx, cy), str(n), font=f, fill=(255, 255, 255), anchor="mm")


# ---- world map: rough continent polygons in lon/lat ------------------------
# (lon, lat) points, equirectangular projection into a rect.
CONTINENTS = [
    # North America
    [(-168, 66), (-158, 58), (-140, 60), (-130, 54), (-125, 49), (-124, 42),
     (-120, 34), (-114, 29), (-110, 24), (-105, 20), (-97, 16), (-92, 15),
     (-86, 12), (-83, 9), (-79, 9), (-77, 8), (-80, 13), (-84, 16),
     (-87, 21), (-90, 21), (-91, 19), (-97, 26), (-93, 30), (-89, 30),
     (-84, 30), (-81, 26), (-80, 32), (-76, 35), (-74, 40), (-70, 42),
     (-68, 45), (-65, 44), (-60, 47), (-55, 52), (-60, 55), (-65, 60),
     (-68, 58), (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68),
     (-125, 70), (-140, 70), (-155, 71), (-165, 68)],
    # Greenland
    [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68), (-22, 70),
     (-25, 74), (-32, 76), (-45, 76), (-55, 76), (-58, 72), (-60, 68)],
    # South America
    [(-77, 8), (-72, 11), (-64, 10), (-60, 8), (-54, 6), (-51, 4),
     (-50, 0), (-44, -3), (-38, -5), (-35, -8), (-39, -13), (-41, -22),
     (-48, -27), (-52, -33), (-58, -38), (-62, -41), (-65, -45),
     (-68, -50), (-70, -54), (-73, -50), (-73, -44), (-72, -37),
     (-71, -30), (-70, -23), (-70, -18), (-75, -15), (-79, -8),
     (-81, -4), (-80, 1), (-77, 4)],
    # Africa
    [(-17, 15), (-16, 20), (-13, 27), (-9, 31), (-5, 35), (0, 36),
     (10, 37), (11, 34), (19, 32), (25, 32), (32, 31), (34, 28),
     (35, 24), (37, 22), (39, 21), (43, 12), (48, 11), (51, 12),
     (46, 5), (41, 1), (40, -5), (39, -10), (36, -18), (33, -26),
     (28, -33), (20, -35), (17, -32), (15, -27), (12, -18), (13, -10),
     (12, -6), (9, -1), (9, 4), (-8, 5), (-13, 8), (-17, 12)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 44), (-2, 48), (-4, 48), (0, 50),
     (2, 51), (5, 53), (8, 57), (10, 59), (5, 60), (6, 62),
     (12, 64), (18, 69), (25, 71), (30, 70), (32, 68), (40, 68),
     (44, 68), (50, 69), (55, 68), (60, 69), (68, 73), (75, 73),
     (80, 73), (68, 72), (55, 70), (48, 68), (45, 66), (42, 66),
     (40, 63), (38, 60), (35, 60), (30, 60), (28, 59), (24, 59),
     (21, 55), (19, 54), (14, 54), (12, 54), (8, 55), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 58), (28, 59), (30, 60),
     (32, 60), (30, 62), (25, 65), (20, 70), (15, 68), (12, 65),
     (10, 62), (5, 58), (3, 58), (0, 57), (-2, 55), (-5, 50),
     (-5, 48), (-2, 47), (-1, 44), (-2, 43), (-9, 43), (-9, 38),
     (-8, 37)],
    # Asia (simplified, includes Middle East, India, SE Asia, China, Siberia)
    [(26, 38), (30, 36), (36, 36), (36, 31), (39, 31), (43, 29),
     (48, 30), (50, 29), (54, 27), (57, 26), (58, 25), (61, 25),
     (66, 25), (67, 23), (70, 21), (72, 20), (76, 10), (77, 8),
     (80, 8), (80, 13), (85, 19), (88, 22), (91, 22), (93, 17),
     (94, 16), (97, 16), (98, 10), (100, 8), (101, 6), (103, 2),
     (104, 1), (106, 3), (108, 11), (109, 15), (106, 20), (108, 22),
     (111, 22), (114, 22), (117, 24), (120, 27), (122, 31), (120, 35),
     (122, 38), (124, 40), (127, 40), (130, 42), (132, 43), (135, 44),
     (138, 46), (141, 50), (142, 54), (141, 59), (137, 59), (136, 61),
     (142, 62), (150, 60), (156, 60), (158, 56), (162, 56), (162, 60),
     (170, 66), (178, 65), (178, 68), (170, 68), (160, 69), (150, 71),
     (140, 72), (130, 72), (120, 73), (110, 74), (100, 76), (90, 75),
     (80, 73), (70, 73), (68, 70), (60, 69), (52, 68), (45, 68),
     (40, 67), (35, 66), (32, 66), (30, 64), (28, 62), (26, 60),
     (24, 58), (22, 56), (20, 54), (18, 52), (16, 50), (14, 48),
     (12, 46), (10, 44), (8, 43), (6, 42), (3, 42), (0, 40),
     (-2, 38), (10, 37), (20, 36), (26, 38)],
    # Australia
    [(114, -22), (114, -30), (115, -33), (118, -35), (124, -33),
     (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
     (145, -38), (147, -39), (150, -37), (153, -32), (153, -27),
     (150, -23), (146, -19), (142, -15), (142, -11), (137, -12),
     (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20), (114, -22)],
    # UK + Japan + Indonesia dots handled as small blobs
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (0, 53), (1, 51), (-2, 50)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (140, 39),
     (141, 41), (143, 43), (145, 44), (142, 45), (140, 42), (139, 39),
     (136, 36), (133, 34), (130, 32)],
    [(95, 5), (98, 4), (101, 0), (104, -2), (106, -6), (110, -7),
     (114, -8), (118, -9), (120, -10), (119, -8), (115, -6),
     (110, -6), (106, -3), (102, 1), (98, 3), (95, 5)],
]

PINS = {  # story number -> (lon, lat)
    1: (70.6, 34.9), 2: (32.0, 49.5), 3: (47.5, 23.5), 4: (121.5, 25.0),
    5: (145.0, -37.8), 6: (39.7, -4.0), 7: (-100.0, 39.0), 8: (-74.0, 40.7),
    9: (34.5, 31.5), 10: (-3.7, 40.4), 11: (-80.0, 36.0), 12: (13.4, 52.5),
    13: (-87.2, 14.8),
}

# ---- illustrations: flat vector scenes, drawn from scratch -----------------
def illo_school_blast(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(233, 224, 200))
    # mountains
    d.polygon([(x, y + h), (x + w * 0.25, y + h * 0.42), (x + w * 0.5, y + h),
               (x + w * 0.75, y + h * 0.35), (x + w, y + h)], fill=(176, 168, 142))
    # school building
    bx, by, bw, bh = x + w * 0.12, y + h * 0.52, w * 0.5, h * 0.42
    d.rectangle([bx, by, bx + bw, by + bh], fill=(247, 243, 233),
                outline=INK, width=3)
    d.polygon([(bx - 8, by), (bx + bw / 2, by - h * 0.16), (bx + bw + 8, by)],
              fill=BRICK)
    for i in range(3):
        wx = bx + 14 + i * (bw - 28) / 2
        d.rectangle([wx, by + 16, wx + 22, by + 44], fill=NAVY)
    d.rectangle([bx + bw / 2 - 14, by + bh - 52, bx + bw / 2 + 14, by + bh],
                fill=(90, 70, 50))
    # explosion burst
    cx, cy = x + w * 0.78, y + h * 0.34
    for r, col in [(int(h * 0.30), (240, 140, 40)),
                   (int(h * 0.22), (245, 180, 60)),
                   (int(h * 0.14), (255, 220, 120))]:
        pts = []
        for k in range(16):
            import math
            ang = k * math.pi / 8
            rr = r if k % 2 == 0 else r * 0.55
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill=col)


def illo_drones(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(28, 34, 54))
    import math
    for i in range(28):
        sx = x + 12 + (i * 37) % (w - 24)
        sy = y + 10 + (i * 23) % (h - 40)
        d.ellipse([sx, sy, sx + 3, sy + 3], fill=(220, 220, 200))
    # moon
    d.ellipse([x + w * 0.76, y + h * 0.10, x + w * 0.92, y + h * 0.30],
              fill=(240, 232, 200))
    # drones: small quadcopters with dotted paths
    for j, (dx, dy) in enumerate([(0.16, 0.55), (0.42, 0.34), (0.66, 0.62)]):
        cx, cy = x + w * dx, y + h * dy
        for k in range(6):
            px = cx - 90 + k * 18
            d.ellipse([px, cy - 26 - j * 8, px + 4, cy - 22 - j * 8],
                      fill=(240, 200, 80))
        d.line([(cx - 26, cy), (cx + 26, cy)], fill=(220, 220, 210), width=4)
        d.line([(cx, cy - 14), (cx, cy + 14)], fill=(220, 220, 210), width=4)
        for ox, oy in [(-26, -12), (26, -12), (-26, 12), (26, 12)]:
            d.ellipse([cx + ox - 8, cy + oy - 8, cx + ox + 8, cy + oy + 8],
                      outline=(240, 200, 80), width=3)
        d.rectangle([cx - 10, cy - 8, cx + 10, cy + 8], fill=(200, 60, 50))


def illo_missile(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(214, 228, 232))
    # city skyline
    for i, bh in enumerate([0.42, 0.58, 0.36, 0.66, 0.5, 0.62]):
        bx = x + 10 + i * (w - 20) / 6
        d.rectangle([bx, y + h * (1 - bh), bx + (w - 20) / 6 - 6, y + h],
                    fill=(90, 110, 130))
    # shield dome
    d.arc([x + w * 0.08, y + h * 0.12, x + w * 0.92, y + h * 1.15],
          180, 360, fill=TEAL, width=6)
    # incoming missile with trail
    mx, my = x + w * 0.72, y + h * 0.22
    d.line([(mx - 50, my - 28), (mx, my)], fill=BRICK, width=5)
    d.polygon([(mx, my - 16), (mx + 34, my), (mx, my + 16)], fill=BRICK)
    d.rectangle([mx - 4, my - 8, mx + 8, my + 8], fill=(60, 60, 60))
    # interceptor burst
    cx, cy = x + w * 0.62, y + h * 0.42
    for r, col in [(34, (240, 180, 60)), (20, (255, 230, 140))]:
        pts = []
        for k in range(12):
            import math
            ang = k * math.pi / 6
            rr = r if k % 2 == 0 else r * 0.5
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill=col)


def illo_taiwan_vote(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 222))
    # ballot box
    bx, by, bw, bh = x + w * 0.28, y + h * 0.42, w * 0.44, h * 0.44
    d.rectangle([bx, by, bx + bw, by + bh], fill=(31, 58, 95),
                outline=INK, width=3)
    d.rectangle([bx - 12, by - 16, bx + bw + 12, by], fill=BRICK)
    d.rectangle([bx + bw / 2 - 26, by - 16, bx + bw / 2 + 26, by - 6],
                fill=INK)
    # ballot paper: small slip sticking out of the slot, inside the art
    d.polygon([(bx + bw * 0.30, by - 24), (bx + bw * 0.72, by - 24),
               (bx + bw * 0.72, by - 6), (bx + bw * 0.30, by - 6)],
              fill=(255, 255, 255), outline=INK)
    d.line([(bx + bw * 0.38, by - 15), (bx + bw * 0.64, by - 15)],
           fill=INK, width=3)
    # sun emblem
    cx, cy = x + w * 0.80, y + h * 0.34
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(240, 240, 240),
              outline=BRICK, width=4)
    for k in range(12):
        import math
        ang = k * math.pi / 6
        d.line([(cx + 22 * math.cos(ang), cy + 22 * math.sin(ang)),
                (cx + 28 * math.cos(ang), cy + 28 * math.sin(ang))],
               fill=BRICK, width=3)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=NAVY)


def illo_victoria(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(228, 238, 226))
    # parliament building
    bx, by, bw, bh = x + w * 0.16, y + h * 0.46, w * 0.68, h * 0.44
    d.rectangle([bx, by, bx + bw, by + bh], fill=(247, 243, 233),
                outline=INK, width=3)
    d.polygon([(bx + bw / 2 - 60, by), (bx + bw / 2, by - h * 0.18),
               (bx + bw / 2 + 60, by)], fill=NAVY)
    for i in range(5):
        cx = bx + 16 + i * (bw - 32) / 4
        d.line([(cx, by + 14), (cx, by + bh - 14)], fill=GREY, width=5)
    # rising sun + checkmark
    cx, cy = x + w * 0.78, y + h * 0.30
    d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(245, 180, 60))
    d.line([(cx - 14, cy + 2), (cx - 3, cy + 12), (cx + 16, cy - 12)],
           fill=TEAL, width=7)


def illo_gavel(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(232, 226, 210))
    # forest silhouette
    for i, th in enumerate([0.55, 0.7, 0.5, 0.78, 0.62]):
        tx = x + 8 + i * (w - 16) / 5
        d.polygon([(tx, y + h * 0.95), (tx + 22, y + h * (1 - th)),
                   (tx + 44, y + h * 0.95)], fill=(52, 90, 66))
    # gavel
    d.line([(x + w * 0.30, y + h * 0.42), (x + w * 0.68, y + h * 0.28)],
           fill=(120, 84, 50), width=10)
    d.rectangle([x + w * 0.24, y + h * 0.30, x + w * 0.44, y + h * 0.48],
                fill=(90, 60, 34), outline=INK, width=2)
    d.rectangle([x + w * 0.62, y + h * 0.16, x + w * 0.76, y + h * 0.30],
                fill=(90, 60, 34), outline=INK, width=2)
    # sound block
    d.rectangle([x + w * 0.42, y + h * 0.72, x + w * 0.72, y + h * 0.82],
                fill=(150, 118, 74))
    # scales
    cx, cy = x + w * 0.82, y + h * 0.60
    d.line([(cx, cy - 40), (cx, cy + 34)], fill=INK, width=4)
    d.line([(cx - 34, cy - 40), (cx + 34, cy - 40)], fill=INK, width=4)
    d.polygon([(cx - 44, cy - 8), (cx - 24, cy - 8), (cx - 34, cy + 6)],
              fill=GOLD)
    d.polygon([(cx + 24, cy - 8), (cx + 44, cy - 8), (cx + 34, cy + 6)],
              fill=GOLD)


def illo_black_friday(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(30, 34, 44))
    # shopping bags
    for j, (bx, col) in enumerate([(0.12, BRICK), (0.42, TEAL),
                                   (0.68, GOLD)]):
        px, py = x + w * bx, y + h * 0.42
        bw, bh = w * 0.24, h * 0.42
        d.polygon([(px, py), (px + bw, py), (px + bw - 8, py + bh),
                   (px + 8, py + bh)], fill=col)
        d.arc([px + bw * 0.2, py - 26, px + bw * 0.8, py + 10], 180, 360,
              fill=(240, 240, 230), width=4)
    # price tag
    tx, ty = x + w * 0.56, y + h * 0.10
    d.polygon([(tx, ty), (tx + 66, ty), (tx + 66, ty + 34),
               (tx, ty + 34)], fill=(245, 200, 60))
    d.polygon([(tx, ty), (tx - 18, ty + 17), (tx, ty + 34)], fill=(220, 170, 40))
    d.ellipse([tx + 8, ty + 12, tx + 16, ty + 20], fill=INK)
    # stars / sparkles
    for sx, sy in [(0.1, 0.18), (0.88, 0.3), (0.3, 0.12)]:
        cx, cy = x + w * sx, y + h * sy
        d.line([(cx - 10, cy), (cx + 10, cy)], fill=(245, 200, 60), width=3)
        d.line([(cx, cy - 10), (cx, cy + 10)], fill=(245, 200, 60), width=3)


def illo_markets(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(236, 240, 230))
    # candlesticks
    base = y + h * 0.82
    for i, (op, cl) in enumerate([(0.55, 0.42), (0.48, 0.55), (0.60, 0.40),
                                  (0.45, 0.30), (0.38, 0.20), (0.30, 0.12)]):
        cx = x + 22 + i * (w - 44) / 6
        col = TEAL if cl < op else BRICK
        d.line([(cx, y + h * cl), (cx, y + h * op)], fill=col, width=4)
        d.rectangle([cx - 12, y + h * min(op, cl), cx + 12,
                     y + h * max(op, cl)], fill=col)
    # rising arrow
    pts = [(x + 16, y + h * 0.62), (x + w * 0.34, y + h * 0.44),
           (x + w * 0.52, y + h * 0.52), (x + w * 0.86, y + h * 0.16)]
    d.line(pts, fill=TEAL, width=7, joint="curve")
    hx, hy = x + w * 0.86, y + h * 0.16
    d.polygon([(hx, hy), (hx - 26, hy + 4), (hx - 6, hy + 26)], fill=TEAL)


def illo_msf(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(240, 238, 228))
    # tent
    tx, ty, tw, th = x + w * 0.14, y + h * 0.38, w * 0.72, h * 0.5
    d.polygon([(tx, ty + th), (tx + tw / 2, ty), (tx + tw, ty + th)],
              fill=(250, 250, 246), outline=INK, width=3)
    d.rectangle([tx + tw / 2 - 16, ty + th - 52, tx + tw / 2 + 16, ty + th],
                fill=(70, 70, 66))
    # red cross emblem
    cx, cy = tx + tw / 2, ty + th * 0.42
    d.rectangle([cx - 10, cy - 30, cx + 10, cy + 30], fill=(200, 40, 30))
    d.rectangle([cx - 30, cy - 10, cx + 30, cy + 10], fill=(200, 40, 30))
    # ground + small cross flag
    d.line([(x, y + h * 0.9), (x + w, y + h * 0.9)], fill=GREY, width=4)
    fx, fy = x + w * 0.86, y + h * 0.16
    d.line([(fx, fy), (fx, fy + 56)], fill=INK, width=4)
    d.polygon([(fx, fy), (fx + 34, fy + 10), (fx, fy + 20)], fill=BRICK)


def illo_spain_vote(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 234, 220))
    # flag stripes
    d.rectangle([x + w * 0.08, y + h * 0.10, x + w * 0.92, y + h * 0.30],
                fill=BRICK)
    d.rectangle([x + w * 0.08, y + h * 0.16, x + w * 0.92, y + h * 0.24],
                fill=(245, 200, 60))
    # ballot box
    bx, by, bw, bh = x + w * 0.26, y + h * 0.44, w * 0.48, h * 0.44
    d.rectangle([bx, by, bx + bw, by + bh], fill=(31, 58, 95),
                outline=INK, width=3)
    d.rectangle([bx - 12, by - 16, bx + bw + 12, by], fill=BRICK)
    d.rectangle([bx + bw / 2 - 26, by - 16, bx + bw / 2 + 26, by - 6],
                fill=INK)
    d.polygon([(bx + bw * 0.30, by - 24), (bx + bw * 0.70, by - 24),
               (bx + bw * 0.70, by - 6), (bx + bw * 0.30, by - 6)],
              fill=(255, 255, 255), outline=INK)
    d.line([(bx + bw * 0.38, by - 16), (bx + bw * 0.48, by - 9),
            (bx + bw * 0.64, by - 20)], fill=TEAL, width=5)


def illo_cyber(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(26, 34, 48))
    # laptop
    lx, ly, lw, lh = x + w * 0.18, y + h * 0.30, w * 0.64, h * 0.46
    d.rectangle([lx, ly, lx + lw, ly + lh], fill=(60, 70, 90),
                outline=(200, 200, 190), width=3)
    d.rectangle([lx - 14, ly + lh, lx + lw + 14, ly + lh + 12],
                fill=(90, 100, 120))
    # shield with keyhole
    cx, cy = lx + lw / 2, ly + lh / 2
    d.polygon([(cx - 30, cy - 22), (cx + 30, cy - 22), (cx + 30, cy + 4),
               (cx, cy + 34), (cx - 30, cy + 4)], fill=GOLD)
    d.ellipse([cx - 8, cy - 12, cx + 8, cy + 4], fill=INK)
    d.rectangle([cx - 4, cy + 2, cx + 4, cy + 16], fill=INK)
    # warning triangles
    for j, (wx, wy) in enumerate([(0.10, 0.14), (0.84, 0.55)]):
        px, py = x + w * wx, y + h * wy
        d.polygon([(px, py), (px + 26, py + 34), (px - 26, py + 34)],
                  fill=(245, 200, 60))
        d.text((px, py + 8), "!", font=font(SANS_B, 26), fill=INK,
               anchor="ma")


def illo_bundestag(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(234, 230, 216))
    # Reichstag-like building
    bx, by, bw, bh = x + w * 0.12, y + h * 0.46, w * 0.76, h * 0.44
    d.rectangle([bx, by, bx + bw, by + bh], fill=(247, 243, 233),
                outline=INK, width=3)
    for i in range(6):
        cx = bx + 14 + i * (bw - 28) / 5
        d.line([(cx, by + 12), (cx, by + bh - 12)], fill=GREY, width=5)
    # glass dome — wide and flat so it stays inside the art
    cx, cy = bx + bw / 2, by
    d.pieslice([cx - w * 0.25, cy - h * 0.28, cx + w * 0.25, cy + 4],
               180, 360, fill=TEAL, outline=INK, width=2)
    d.line([(cx, cy - h * 0.28), (cx, cy - h * 0.36)], fill=INK, width=3)
    # euro symbol
    ex, ey = x + w * 0.82, y + h * 0.30
    f = font(SERIF_B, int(h * 0.42))
    d.text((ex, ey), "€", font=f, fill=NAVY, anchor="mm")


def illo_bus(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(228, 234, 228))
    # winding road
    d.line([(x, y + h * 0.78), (x + w * 0.4, y + h * 0.62),
            (x + w * 0.7, y + h * 0.72), (x + w, y + h * 0.5)],
           fill=(90, 88, 84), width=16, joint="curve")
    # cliff edge
    d.polygon([(x + w * 0.62, y + h), (x + w, y + h * 0.5), (x + w, y + h)],
              fill=(150, 132, 108))
    # bus tilted
    bx, by = x + w * 0.30, y + h * 0.34
    d.rectangle([bx, by, bx + w * 0.4, by + h * 0.26], fill=(220, 150, 40),
                outline=INK, width=3)
    for i in range(3):
        wx = bx + 12 + i * (w * 0.4 - 24) / 3
        d.rectangle([wx, by + 10, wx + 26, by + 34], fill=(180, 220, 235))
    d.ellipse([bx + 16, by + h * 0.26 - 12, bx + 40, by + h * 0.26 + 12],
              fill=INK)
    d.ellipse([bx + w * 0.4 - 40, by + h * 0.26 - 12,
               bx + w * 0.4 - 16, by + h * 0.26 + 12], fill=INK)


ILLOS = {
    "school_blast": illo_school_blast, "drones": illo_drones,
    "missile": illo_missile, "taiwan_vote": illo_taiwan_vote,
    "victoria": illo_victoria, "gavel": illo_gavel,
    "black_friday": illo_black_friday, "markets": illo_markets,
    "msf": illo_msf, "spain_vote": illo_spain_vote, "cyber": illo_cyber,
    "bundestag": illo_bundestag, "bus": illo_bus,
}

# ---- layout ----------------------------------------------------------------
def draw_story(d, x, y, w, h, s, art_h, hl_size, dek_size, lab_size,
               badge_r=24, max_dek=2):
    """One numbered story card: illustration, region/topic label, headline,
    dek, status line — all flowed top to bottom, nothing overlapping."""
    ILLOS[s["art"]](d, x, y, w, art_h)
    num_badge(d, x + badge_r + 6, y + badge_r + 6, s["num"], r=badge_r)
    ty = y + art_h + 10
    lab_f = font(SANS_B, lab_size)
    d.text((x, ty), f'{s["region"]} · {s["topic"]}', font=lab_f, fill=NAVY)
    ty += lab_size + 8
    hl_f = font(SERIF_B, hl_size)
    lines = wrap(d, s["headline"], hl_f, w)
    ty = text_block(d, x, ty, lines, hl_f, leading=int(hl_size * 1.16))
    ty += 4
    dek_f = font(SERIF, dek_size)
    lines = wrap(d, s["dek"], dek_f, w)[:max_dek]
    ty = text_block(d, x, ty, lines, dek_f, leading=int(dek_size * 1.28))
    ty += 6
    st_f = font(SANS_B, max(14, lab_size - 2))
    d.text((x, ty), s["status"], font=st_f, fill=BRICK)


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=MAP_SEA, outline=INK, width=3)
    for poly in CONTINENTS:
        pts = [(x + (lon + 180) / 360 * w, y + (90 - lat) / 180 * h)
               for lon, lat in poly]
        d.polygon(pts, fill=MAP_LAND, outline=MAP_EDGE)
    for n, (lon, lat) in PINS.items():
        px = x + (lon + 180) / 360 * w
        py = y + (90 - lat) / 180 * h
        num_badge(d, px, py, n, r=15, fill=NAVY)


def main():
    with open(os.path.join(HERE, "stories.json")) as f:
        data = json.load(f)
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    # paper + double border
    d.rectangle([M - 14, M - 14, W - M + 14, H - M + 14], outline=INK,
                width=5)
    d.rectangle([M - 4, M - 4, W - M + 4, H - M + 4], outline=INK, width=2)
    x0, x1 = M, W - M

    # ---- kicker ----
    y = 58
    kf = font(SANS_B, 25)
    d.text((x0, y), "ONE DAY OF WORLD NEWS, ONE PICTURE", font=kf, fill=INK)
    right = f"{data['total']} STORIES · 7 REGIONS · EVERY ONE FROM THIS SATURDAY"
    d.text((x1, y), right, font=kf, fill=BRICK, anchor="ra")
    y += 38
    rule(d, x0, y, x1, width=4)
    y += 12

    # ---- masthead ----
    mf = font(SERIF_B, 92)
    d.text((W // 2, y), data["date"], font=mf, fill=INK, anchor="ma")
    y += 112
    rule(d, x0, y, x1, width=4)
    y += 12

    # ---- region bar ----
    rf = font(SANS_B, 24)
    parts = []
    for reg in ["ASIA", "MIDDLE EAST", "EUROPE", "AMERICAS", "AFRICA",
                "OCEANIA", "GLOBAL"]:
        parts.append(f"{reg} {data['regions'][reg]}")
    bar = "  ·  ".join(parts)
    d.text((W // 2, y), bar, font=rf, fill=NAVY, anchor="ma")
    y += 34
    thin_rule(d, x0, y, x1)
    y += 10

    # ---- timeline strip ----
    tf = font(SANS_B, 21)
    d.text((x0, y), "THE DAY IN UTC", font=tf, fill=BRICK)
    y += 28
    slot_w = INNER // 6
    lab_f = font(SANS_B, 20)
    txt_f = font(SERIF, 22)
    top = y
    for i, slot in enumerate(data["timeline"]):
        sx = x0 + i * slot_w
        d.text((sx + 4, top), slot["slot"], font=lab_f, fill=NAVY)
        lines = wrap(d, slot["text"], txt_f, slot_w - 12)
        text_block(d, sx + 4, top + 26, lines[:2], txt_f,
                   leading=26)
        if i:
            d.line([(sx, top - 4), (sx, top + 72)], fill=LIGHT_LINE, width=2)
    y = top + 72
    thin_rule(d, x0, y, x1)
    y += 12

    # ---- numbers strip ----
    d.text((x0, y), "THE DAY IN NUMBERS", font=tf, fill=BRICK)
    y += 30
    num_w = INNER // 6
    big_f = font(SERIF_B, 54)
    lab2_f = font(SANS, 19)
    for i, item in enumerate(data["numbers"]):
        sx = x0 + i * num_w
        d.text((sx + 6, y), item["n"], font=big_f, fill=NAVY)
        lines = wrap(d, item["label"], lab2_f, num_w - 14)
        text_block(d, sx + 6, y + 62, lines[:2], lab2_f, leading=23)
        if i:
            d.line([(sx, y - 4), (sx, y + 100)], fill=LIGHT_LINE, width=2)
    y += 100
    rule(d, x0, y, x1, width=4)
    y += 16

    # ---- 3 leads ----
    lead_w = (INNER - 2 * 24) // 3
    lead_h = 340
    for i, s in enumerate(data["leads"]):
        lx = x0 + i * (lead_w + 24)
        draw_story(d, lx, y, lead_w, lead_h, s, art_h=150, hl_size=32,
                   dek_size=22, lab_size=19, badge_r=26)
        if i:
            d.line([(lx - 12, y), (lx - 12, y + lead_h)], fill=LIGHT_LINE,
                   width=2)
    y += lead_h + 14
    thin_rule(d, x0, y, x1)
    y += 14

    # ---- 10 cards, 5 x 2 ----
    card_w = (INNER - 4 * 20) // 5
    card_h = 248
    for row in range(2):
        for col in range(5):
            s = data["cards"][row * 5 + col]
            cx = x0 + col * (card_w + 20)
            cy = y + row * (card_h + 12)
            draw_story(d, cx, cy, card_w, card_h, s, art_h=84, hl_size=24,
                       dek_size=18, lab_size=16, badge_r=21)
    y += 2 * card_h + 12 + 12
    rule(d, x0, y, x1, width=4)
    y += 14

    # ---- bottom row: map + date check / how to read ----
    map_w, side_w = 940, INNER - 940 - 28
    d.text((x0, y), "WHERE IT HAPPENED", font=font(SANS_B, 24), fill=BRICK)
    y += 32
    map_h = 192
    draw_map(d, x0, y, map_w, map_h)
    d.text((x0, y + map_h + 8), "Pins 1–13 match the numbered stories above.",
           font=font(SANS, 17), fill=GREY)
    # right column: date check box, then how-to-read box
    sx = x0 + map_w + 28
    dcf = font(SERIF, 18)
    dc = data["date_check"]
    dc_lines = (["Left out — " + " ".join(dc["left_out"])] +
                ["Not yet — " + " ".join(dc["not_yet"])])
    dc_wrapped = []
    for ln in dc_lines:
        dc_wrapped += wrap(d, ln, dcf, side_w - 28)
    dc_h = 30 + len(dc_wrapped) * 22 + 12
    d.rectangle([sx, y, sx + side_w, y + dc_h], outline=BRICK, width=3)
    d.text((sx + 14, y + 6), "DATE CHECK", font=font(SANS_B, 19),
           fill=BRICK)
    text_block(d, sx + 14, y + 30, dc_wrapped, dcf, leading=22)
    hy = y + dc_h + 14
    d.rectangle([sx, hy, sx + side_w, hy + 118], outline=NAVY, width=2)
    d.text((sx + 14, hy + 6), "HOW TO READ", font=font(SANS_B, 19),
           fill=NAVY)
    htf = font(SERIF, 18)
    how = ["CONFIRMED — reported by the named source.",
           "CLAIM — one side's account, not verified.",
           "Numbers are the day's own figures."]
    text_block(d, sx + 14, hy + 30, how, htf, leading=24)
    y += map_h + 40
    rule(d, x0, y, x1, width=4)
    y += 12

    # ---- briefs: full width, 3 columns ----
    d.text((x0, y), "ALSO ON SATURDAY", font=font(SANS_B, 24), fill=BRICK)
    y += 32
    briefs = data["briefs"]
    ncol = 3
    per = (len(briefs) + ncol - 1) // ncol
    col_w = (INNER - (ncol - 1) * 24) // ncol
    bf = font(SERIF, 17)
    max_by = y
    for ci in range(ncol):
        cx = x0 + ci * (col_w + 24)
        by = y
        for b in briefs[ci * per:(ci + 1) * per]:
            lines = wrap(d, f"{b['num']}. {b['text']}", bf, col_w)
            by = text_block(d, cx, by, lines, bf, leading=20)
            by += 1
        max_by = max(max_by, by)
    y = max_by + 10
    rule(d, x0, y, x1, width=4)
    y += 10

    # ---- footer (one line, must stay inside the page frame) ----
    ff = font(SERIF, 15)
    foot = ("Every story here happened or was first reported on Saturday "
            "28 November 2026. Contested claims are marked as claims. "
            "Sources: " + ", ".join(data["sources"]) + ". Original drawings.")
    d.text((x0, y), foot, font=ff, fill=INK)
    print("final y:", y + 18, "canvas:", H, "frame:", H - M + 4)

    img.save(os.path.join(HERE, "master2048.png"))
    small = img.resize((1024, 1024), Image.LANCZOS)
    small.save(os.path.join(HERE, "entry.png"), optimize=True)
    print("wrote master2048.png and entry.png")


if __name__ == "__main__":
    main()
