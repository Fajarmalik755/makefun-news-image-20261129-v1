# main.py — "The World in One Day": Sunday 29 November 2026
# Draws a newspaper front page summing up 29 Nov 2026 world news.
# Stdlib only (os, struct, sys, zlib). No network. Deterministic output:
# the same bytes on every run. Writes entry.png to argv[1], else
# $MAKEFUN_OUTPUT_DIR, else /output if it exists, else ".".
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- PNG output
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out

def write_png(path, px):
    # px: bytes of RGB rows, W*3 per row, H rows, filter 0 per row.
    raw = b"".join(b"\x00" + px[y * W * 3:(y + 1) * W * 3] for y in range(H))
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw, 9))
        + _chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(data)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def fill(self, rgb):
        r, g, b = rgb
        self.px[:] = bytes((r, g, b)) * (W * H)

    def rect(self, x, y, w, h, rgb):
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(W, x + w)
        y1 = min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = rgb
        row = bytes((r, g, b)) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * W + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = row

    def hline(self, x, y, w, rgb, t=1):
        self.rect(x, y, w, t, rgb)

    def vline(self, x, y, h, rgb, t=1):
        self.rect(x, y, t, h, rgb)

    def line(self, x0, y0, x1, y1, rgb):
        # Bresenham.
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            if 0 <= x < W and 0 <= y < H:
                i = (y * W + x) * 3
                self.px[i:i + 3] = bytes(rgb)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, rgb, filled=True):
        if filled:
            for dy in range(-r, r + 1):
                half = int((r * r - dy * dy) ** 0.5)
                self.rect(cx - half, cy + dy, half * 2 + 1, 1, rgb)
        else:
            steps = max(8, int(6.28 * r))
            for k in range(steps):
                a = 6.28318 * k / steps
                x = int(cx + r * math.cos(a))
                y = int(cy + r * math.sin(a))
                if 0 <= x < W and 0 <= y < H:
                    i = (y * W + x) * 3
                    self.px[i:i + 3] = bytes(rgb)

    def poly(self, pts, rgb):
        # Filled polygon, scanline.
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
            xs = []
            n = len(pts)
            for k in range(n):
                x0, y0 = pts[k]
                x1, y1 = pts[(k + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(xs[k]), y, max(1, int(xs[k + 1]) - int(xs[k])), 1, rgb)

# ---------------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 cells, '#' = ink. Drawn at integer scale.
FONT = {
"A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
"B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
"C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
"D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
"E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
"F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
"G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
"H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
"I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
"J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
"K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
"L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
"M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
"N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
"O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
"P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
"Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
"R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
"S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
"T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
"U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
"V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
"W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
"X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
"Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
"Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
"0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
"1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
"2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
"3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
"4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
"5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
"6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
"7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
"8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
"9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
" ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
":": (".....", ".....", ".##..", ".....", ".....", ".##..", "....."),
";": (".....", ".....", ".##..", ".....", ".....", ".##..", ".#..."),
"!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
"?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
"'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
'"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
"-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
"(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
"/": ("....#", "...#.", "...#.", "..#..", ".#...", "#....", "#...."),
"&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
"%": ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
"+": (".....", ".....", "..#..", ".###.", "..#..", ".....", "....."),
"$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
"\u00b7": (".....", ".....", ".....", ".##..", ".##..", ".....", "....."),
}

# Lowercase glyphs (x-height rows 2-6, descenders on row 6).
FONT.update({
"a": (".....", ".....", ".####", "....#", ".####", "#...#", ".####"),
"b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
"c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
"d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
"e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
"f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
"g": (".....", ".####", "#...#", "#...#", "#...#", ".####", "....#"),
"h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
"i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
"j": (".....", "...#.", ".....", "..##.", "...#.", "...#.", ".##.."),
"k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
"l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
"m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
"n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
"o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
"p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
"q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
"r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
"s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
"t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
"u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".####"),
"v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
"w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
"x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
"y": (".....", ".....", "#...#", "#...#", "#...#", ".####", "....#"),
"z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
})

# ---------------------------------------------------------------- text
def text_width(s, scale):
    # Advance per glyph is 6*scale; the last glyph needs no trailing gap.
    if not s:
        return 0
    return len(s) * 6 * scale - scale

def draw_text(cv, x, y, s, scale, rgb, italic=False):
    """Draw string s with its top-left at (x, y). Returns the x after it."""
    cx = x
    shear = (scale // 3) if italic else 0
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            g = FONT["?"]
        for r in range(7):
            row = g[r]
            ox = cx + (6 - r) * shear
            for c in range(5):
                if row[c] == "#":
                    cv.rect(ox + c * scale, y + r * scale, scale, scale, rgb)
        cx += 6 * scale
    return cx

def draw_text_centered(cv, cx, y, s, scale, rgb, italic=False):
    draw_text(cv, cx - text_width(s, scale) // 2, y, s, scale, rgb, italic)

def wrap_text(s, scale, max_w):
    """Greedy word wrap; returns a list of lines, each <= max_w wide."""
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_lines(cv, x, y, lines, scale, rgb, leading, italic=False):
    for ln in lines:
        draw_text(cv, x, y, ln, scale, rgb, italic)
        y += leading
    return y

# ---------------------------------------------------------------- colours
PAPER = (246, 239, 220)
INK = (26, 42, 107)        # navy
INK_SOFT = (60, 60, 80)
RED = (185, 28, 28)
TAN = (217, 196, 143)
RULE = (138, 127, 92)
GREY = (110, 110, 100)
GREEN = (46, 125, 50)      # OFFICIAL
SLATE = (69, 90, 100)      # REPORTED
CLAIMRED = (198, 40, 40)   # CLAIM
WHITE = (255, 255, 255)
CREAM2 = (238, 230, 205)

REGION_COLORS = {
    "EUROPE": (26, 42, 107),
    "MIDDLE EAST": (139, 26, 26),
    "EAST ASIA": (46, 94, 140),
    "SOUTHEAST ASIA": (46, 125, 107),
    "SOUTH ASIA": (122, 90, 26),
    "AFRICA": (178, 106, 0),
    "NORTH AMERICA": (74, 74, 140),
    "LATIN AMERICA": (26, 122, 58),
    "OCEANIA": (0, 119, 163),
    "GLOBAL": (92, 46, 125),
}

PILL_COLORS = {"OFFICIAL": GREEN, "REPORTED": SLATE, "CLAIM": CLAIMRED}
PILL_LETTER = {"OFFICIAL": "O", "REPORTED": "R", "CLAIM": "C"}

def draw_pill(cv, x, y, status):
    """Full-word pill, scale 1, height 11. Returns width used."""
    col = PILL_COLORS[status]
    w = text_width(status, 1) + 8
    cv.rect(x, y, w, 11, col)
    draw_text(cv, x + 4, y + 2, status, 1, WHITE)
    return w

def draw_pill_dot(cv, x, y, status):
    """Small square with a 1-letter code (for the ALSO list). 12x11."""
    col = PILL_COLORS[status]
    cv.rect(x, y, 12, 11, col)
    draw_text(cv, x + 4, y + 2, PILL_LETTER[status], 1, WHITE)
    return 12

# ---------------------------------------------------------------- content
HEROES = [
    dict(num=1, region="EUROPE", kicker="EUROPE · ELECTION",
         headline="Spain votes in snap election",
         summary="Polls open 09:00-20:00 CET for 350 seats; 38.7m eligible. Results due tonight.",
         source="AP / Reuters", pill="OFFICIAL", banner="38.7M VOTERS",
         motif="ballot"),
    dict(num=2, region="MIDDLE EAST", kicker="MIDDLE EAST · ISRAEL",
         headline="Netanyahu meets Eisenkot",
         summary="PM meets ex-chief of staff on Sunday after offering him first turn as premier in a unity deal.",
         source="BBC", pill="REPORTED", banner="UNITY TALKS", motif="parliament"),
    dict(num=3, region="GLOBAL", kicker="GLOBAL · SPACE",
         headline="SpaceX wins nod for AI hub",
         summary="FCC clears Starmind, an AI data centre in orbit with up to a million satellites.",
         source="Reported 29 Nov", pill="REPORTED", banner="1M SATELLITES",
         motif="rocket"),
]

CARDS = [
    dict(num=4, region="EUROPE", kicker="EUROPE · UKRAINE",
         headline="Kyiv bans damage reports",
         summary="Zelensky bars reporting of strike damage.",
         source="Independent", pill="OFFICIAL"),
    dict(num=5, region="EAST ASIA", kicker="EAST ASIA · QUAKE",
         headline="M6.7 quake hits Kamchatka",
         summary="01:15 local Sunday; deep, no damage or casualties reported.",
         source="Wires", pill="OFFICIAL"),
    dict(num=6, region="EUROPE", kicker="EUROPE · UKRAINE",
         headline="Russia: 1,246 drones downed",
         summary="Overnight barrage kills 10 in Ukraine; seven die in Nizhyn.",
         source="Independent", pill="CLAIM"),
    dict(num=7, region="MIDDLE EAST", kicker="MIDDLE EAST · HORMUZ",
         headline="Tanker ablaze, mine hit",
         summary="Vessel ablaze east of Hormuz, Iran navy says.",
         source="Iran navy", pill="REPORTED"),
    dict(num=8, region="OCEANIA", kicker="OCEANIA · AUSTRALIA",
         headline="Bondi hero honoured",
         summary="Ahmed Al-Ahmed, who tackled a gunman, takes top honour.",
         source="Reuters", pill="OFFICIAL"),
    dict(num=9, region="EAST ASIA", kicker="EAST ASIA · CHINA",
         headline="China warns Taiwan",
         summary="Beijing warns Taipei after Taiwan's local elections.",
         source="Korea Times", pill="OFFICIAL"),
    dict(num=10, region="EAST ASIA", kicker="EAST ASIA · KOREA",
         headline="Seoul's market talks",
         summary="Chiefs meet after KOSPI jumped 4.34% on Friday.",
         source="Argus", pill="OFFICIAL"),
    dict(num=11, region="LATIN AMERICA", kicker="LATIN AMERICA · ECUADOR",
         headline="Ecuador votes amid floods",
         summary="Votes held as red alerts stand; 34 dead since August.",
         source="Wires", pill="OFFICIAL"),
    dict(num=12, region="EUROPE", kicker="EUROPE · BRITAIN",
         headline="UK to teach scams and AI",
         summary="Overhaul adds scams and AI literacy in England.",
         source="BBC", pill="OFFICIAL"),
    dict(num=13, region="MIDDLE EAST", kicker="MIDDLE EAST · SPORT",
         headline="Qatar GP: two stops forced",
         summary="Every driver must stop twice under a new safety rule.",
         source="Middle East Eye", pill="OFFICIAL"),
]

ALSO = [
    (14, "ITLOS rejects Argentina bid, 18-3", "Wires", "OFFICIAL"),
    (15, "Trump urged Putin to halt action", "Wires", "REPORTED"),
    (16, "WHO: lift US sanctions on Cuba", "Straits Times", "OFFICIAL"),
    (17, "Iran warns Iraq over Trump role", "CNA", "REPORTED"),
    (18, "Delhi house fire kills 4, injures 2", "ANI", "OFFICIAL"),
    (19, "Korea breaks ground on $22B AI hub", "SBS", "OFFICIAL"),
    (20, "Jeju gales cancel 64 flights", "Quick K", "OFFICIAL"),
    (21, "Innospace SEBIT rocket retry today", "Wires", "OFFICIAL"),
    (22, "Ruto's Western Kenya tour rolls on", "Wires", "OFFICIAL"),
    (23, "Eisenkot pushes minority government", "Wires", "REPORTED"),
    (24, "Bolt found in snack on Vande Bharat", "Wires", "REPORTED"),
    (25, "WWE honours Reed at Survivor Series", "Fox", "OFFICIAL"),
    (26, "Netflix may face BBC licence fee", "Sunday Times", "REPORTED"),
    (27, "UK weighs new terror-victim funding", "BBC", "REPORTED"),
    (28, "50+ Labour MPs back assisted-dying law", "BBC", "REPORTED"),
    (29, "UK sets new jury guidance on rape myths", "BBC", "OFFICIAL"),
    (30, "Man held over murder of girl, 16", "BBC", "OFFICIAL"),
    (31, "Teen dies in East Ham; man arrested", "Courier", "OFFICIAL"),
    (32, "Ukraine orders EUR450M radars", "Independent", "OFFICIAL"),
    (33, "Odesa flat hit overnight; people hurt", "Wires", "REPORTED"),
    (34, "Ukraine 50-day strikes hit 40 targets", "Wires", "REPORTED"),
    (35, "Nine children return from Russia", "AP", "OFFICIAL"),
    (36, "Kim Shin-young ends 14-yr radio run", "Chosun", "OFFICIAL"),
    (37, "RSNA meeting opens in Chicago", "Wires", "OFFICIAL"),
    (38, "UN marks Palestine solidarity day", "UN", "OFFICIAL"),
    (39, "Seoul Design Festival closes at COEX", "Wires", "OFFICIAL"),
    (40, "Thailand keeps small boats ashore", "Thai Met", "OFFICIAL"),
]

KPIS = [
    ("38.7M", "Spain voters", "AP"),
    ("1,246", "drones 'downed'", "Russia claims"),
    ("M6.7", "Kamchatka quake", "Wires"),
    ("$22B", "Korea AI hub", "SBS"),
    ("EUR450M", "Saab radars", "Independent"),
    ("64", "Jeju flights off", "Quick K"),
]

TIMELINE = ("UTC 00:20 Mine hits tanker, Hormuz · 02:00 WHO: lift Cuba sanctions · "
            "03:27 China: reunification · 04:12 Unity talks · 08:00 Spain polls open · "
            "17:30 SEBIT retry")

REGION_LEGEND = ("REGIONS - EUROPE 14 · MIDDLE EAST 5 · EAST ASIA 7 · SE ASIA 1 · "
                 "SOUTH ASIA 2 · AFRICA 1 · N. AMERICA 3 · LATIN AMERICA 3 · "
                 "OCEANIA 1 · GLOBAL 3")

DATE_OUT = [
    "x LA quake M5.0 - 28 Nov",
    "x Myanmar wedding strike - 28 Nov",
    "x Kunar school blast - 28 Nov",
    "x Houthi missile at Riyadh - 28 Nov",
    "x Taiwan elections - 28 Nov",
    "x Victoria election - 28 Nov",
    "x Venezuela $237bn debt - 25 Nov",
    "x WHO measles warning - 28 Nov",
]

DATE_NOTE = ("Kamchatka's quake struck 01:15 local Sunday, so it counts in "
             "Kamchatka's day. Spain votes today; results come tonight. Every "
             "story here happened, or was first reported, on Sunday 29 November "
             "2026, in at least one time zone.")

HOW_SURE = ("HOW SURE: OFFICIAL - on the record · REPORTED - wires/outlets · "
            "CLAIM - one side's account, unverified")

# ---------------------------------------------------------------- motifs
def motif_ballot(cv, x, y, w, h):
    # Ballot box with a slip and red-yellow-red stripes.
    cv.rect(x + w // 2 - 34, y + h - 34, 68, 34, INK)
    cv.rect(x + w // 2 - 34, y + h - 34, 68, 8, RED)
    cv.rect(x + w // 2 - 34, y + h - 18, 68, 6, (255, 196, 0))
    cv.rect(x + w // 2 - 34, y + h - 12, 68, 6, RED)
    cv.rect(x + w // 2 - 12, y + h - 40, 24, 3, INK)
    cv.rect(x + w // 2 - 16, y + 6, 32, 34, WHITE)
    cv.rect(x + w // 2 - 16, y + 6, 32, 3, RED)
    cv.rect(x + w // 2 - 10, y + 16, 20, 3, INK)
    cv.rect(x + w // 2 - 10, y + 23, 20, 3, INK)
    cv.rect(x + w // 2 - 10, y + 30, 12, 3, INK)

def motif_parliament(cv, x, y, w, h):
    # Parliament building: pediment, columns, dome.
    base_y = y + h - 12
    cv.rect(x + w // 2 - 52, base_y, 104, 8, INK)
    cv.rect(x + w // 2 - 46, base_y - 26, 92, 26, CREAM2)
    for k in range(5):
        cx = x + w // 2 - 40 + k * 20
        cv.rect(cx, base_y - 24, 6, 24, INK)
    cv.poly([(x + w // 2 - 52, base_y - 26), (x + w // 2 + 52, base_y - 26),
             (x + w // 2, base_y - 44)], INK)
    cv.circle(x + w // 2, base_y - 44, 12, RED)
    cv.rect(x + w // 2 - 1, base_y - 56, 2, 4, RED)

def motif_rocket(cv, x, y, w, h):
    # Rocket on an orbit ring with stars.
    cx = x + w // 2
    cv.circle(cx, y + h // 2 + 4, 52, RULE, filled=False)
    cv.rect(cx - 9, y + 8, 18, 42, WHITE)
    cv.poly([(cx - 9, y + 8), (cx + 9, y + 8), (cx, y - 4)], RED)
    cv.poly([(cx - 9, y + 50), (cx - 20, y + 62), (cx - 9, y + 56)], RED)
    cv.poly([(cx + 9, y + 50), (cx + 20, y + 62), (cx + 9, y + 56)], RED)
    cv.circle(cx, y + 22, 4, INK)
    cv.poly([(cx - 6, y + 50), (cx + 6, y + 50), (cx, y + h - 2)], (255, 140, 0))
    cv.circle(cx + 34, y + 16, 3, INK)
    cv.circle(cx - 38, y + 30, 2, INK)
    cv.rect(cx - 44, y + 12, 3, 3, RED)
    cv.rect(cx + 40, y + 44, 3, 3, RED)

MOTIFS = {"ballot": motif_ballot, "parliament": motif_parliament,
          "rocket": motif_rocket}

# ---------------------------------------------------------------- map
MAP_X, MAP_Y = 18, 672
MAP_W, MAP_H = 330, 128
CONTINENTS = [
    [(8, 18), (60, 8), (95, 14), (110, 30), (100, 48), (70, 55), (45, 60),
     (20, 48), (6, 32)],
    [(70, 62), (95, 62), (105, 80), (95, 105), (80, 118), (68, 95)],
    [(150, 15), (185, 10), (200, 22), (190, 38), (165, 40), (150, 30)],
    [(155, 48), (195, 45), (210, 60), (200, 95), (180, 110), (160, 85),
     (150, 65)],
    [(205, 12), (300, 8), (322, 25), (315, 55), (280, 70), (250, 60),
     (230, 45), (210, 30)],
    [(285, 95), (315, 92), (322, 105), (300, 118), (282, 110)],
]
# story number -> (map-box x, map-box y)
MAP_DOTS = {
    1: (158, 36), 2: (206, 40), 3: (62, 48), 4: (190, 26), 5: (315, 18),
    6: (208, 12), 7: (232, 48), 8: (312, 112), 9: (268, 26), 10: (288, 36),
    11: (78, 78), 12: (152, 14), 13: (218, 62),
}

def draw_map(cv):
    for poly in CONTINENTS:
        pts = [(MAP_X + px, MAP_Y + py) for px, py in poly]
        cv.poly(pts, TAN)
    for num in range(1, 14):
        dx, dy = MAP_DOTS[num]
        cx, cy = MAP_X + dx, MAP_Y + dy
        cv.circle(cx, cy, 7, INK)
        s = str(num)
        draw_text(cv, cx - text_width(s, 1) // 2, cy - 3, s, 1, WHITE)

# ---------------------------------------------------------------- layout
def draw(cv):
    cv.fill(PAPER)
    # Outer borders.
    cv.rect(6, 6, 1012, 3, INK)
    cv.rect(6, 1015, 1012, 3, INK)
    cv.rect(6, 6, 3, 1012, INK)
    cv.rect(1015, 6, 3, 1012, INK)
    cv.rect(12, 12, 1000, 1, INK)
    cv.rect(12, 1011, 1000, 1, INK)
    cv.rect(12, 12, 1, 1000, INK)
    cv.rect(1011, 12, 1, 1000, INK)

    # Masthead.
    draw_text_centered(cv, 512, 20, "SUNDAY 29 NOVEMBER 2026", 7, INK)
    draw_text_centered(cv, 512, 76, "THE WORLD IN ONE DAY", 2, INK)
    draw_text_centered(cv, 512, 96,
                       "40 STORIES · 10 REGIONS · AS REPORTED ON SUNDAY 29 NOVEMBER 2026",
                       2, RED)
    draw_text_centered(cv, 512, 116,
                       "Spain votes · Unity talks in Israel · SpaceX wins 1M-satellite nod",
                       2, RED)
    cv.hline(18, 140, 988, INK, 2)

    # UTC timeline strip.
    cv.rect(18, 146, 988, 24, INK)
    draw_text_centered(cv, 512, 153, TIMELINE, 1, WHITE)

    # KPI strip.
    cell_w = (988 - 5 * 6) // 6
    for k, (num, label, src) in enumerate(KPIS):
        x = 18 + k * (cell_w + 6)
        draw_text_centered(cv, x + cell_w // 2, 178, num, 3, INK)
        draw_text_centered(cv, x + cell_w // 2, 202, label, 1, INK_SOFT)
        draw_text_centered(cv, x + cell_w // 2, 211, src, 1, GREY)
        if k < 5:
            cv.vline(x + cell_w + 3, 178, 40, RULE, 1)
    cv.hline(18, 220, 988, INK, 2)

    # Heroes.
    hero_w = 322
    for i, h in enumerate(HEROES):
        x = 18 + i * (hero_w + 11)
        y = 226
        col = REGION_COLORS[h["region"]]
        cv.rect(x, y, hero_w, 18, col)
        draw_text(cv, x + 6, y + 5, h["kicker"], 1, WHITE)
        draw_text(cv, x + hero_w - 14, y + 5, str(h["num"]), 1, WHITE)
        cv.rect(x, y + 18, hero_w, 88, CREAM2)
        MOTIFS[h["motif"]](cv, x, y + 18, hero_w, 68)
        cv.rect(x, y + 86, hero_w, 20, INK)
        draw_text_centered(cv, x + hero_w // 2, y + 90, h["banner"], 2, WHITE)
        hl = wrap_text(h["headline"], 3, hero_w - 8)
        yy = draw_lines(cv, x + 4, y + 112, hl, 3, INK, 23)
        sl = wrap_text(h["summary"], 1, hero_w - 8)
        yy = draw_lines(cv, x + 4, y + 160, sl, 1, INK_SOFT, 10)
        draw_text(cv, x + 4, y + 194, h["source"], 1, GREY)
        draw_pill(cv, x + hero_w - text_width(h["pill"], 1) - 12, y + 192,
                  h["pill"])
        cv.rect(x, y, hero_w, 1, INK)
        cv.rect(x, y + 213, hero_w, 1, INK)
        cv.rect(x, y, 1, 214, INK)
        cv.rect(x + hero_w - 1, y, 1, 214, INK)

    # Cards, 2 rows of 5.
    card_w = 191
    for i, c in enumerate(CARDS):
        row, col_i = divmod(i, 5)
        x = 18 + col_i * (card_w + 8)
        y = 446 + row * 100
        col = REGION_COLORS[c["region"]]
        cv.rect(x, y, card_w, 14, col)
        draw_text(cv, x + 5, y + 3, c["kicker"], 1, WHITE)
        draw_text(cv, x + card_w - 12, y + 3, str(c["num"]), 1, WHITE)
        hl = wrap_text(c["headline"], 2, card_w - 8)
        draw_lines(cv, x + 4, y + 18, hl, 2, INK, 16)
        sl = wrap_text(c["summary"], 1, card_w - 8)
        draw_lines(cv, x + 4, y + 54, sl, 1, INK_SOFT, 10)
        draw_text(cv, x + 4, y + 80, c["source"], 1, GREY)
        draw_pill(cv, x + card_w - text_width(c["pill"], 1) - 12, y + 78,
                  c["pill"])
        cv.rect(x, y, card_w, 1, INK)
        cv.rect(x, y + 93, card_w, 1, INK)
        cv.rect(x, y, 1, 94, INK)
        cv.rect(x + card_w - 1, y, 1, 94, INK)
    cv.hline(18, 646, 988, INK, 2)

    # Map + ALSO.
    draw_text(cv, 18, 652, "WHERE IT HAPPENED", 2, INK)
    draw_map(cv)
    draw_text(cv, 18, 806, "Dots mark the 13 featured stories.", 1, GREY)
    draw_text(cv, 360, 652, "ALSO ON SUNDAY 29 NOVEMBER - 27 MORE STORIES", 2,
              INK)
    for idx, (num, text, src, pill) in enumerate(ALSO):
        col_i, row = divmod(idx, 14)
        x = 360 + col_i * 326
        y = 676 + row * 14
        draw_pill_dot(cv, x, y - 1, pill)
        line = "%d. %s - %s" % (num, text, src)
        draw_text(cv, x + 16, y, line, 1, INK_SOFT)

    # Region legend.
    draw_text_centered(cv, 512, 876, REGION_LEGEND, 1, INK)
    cv.hline(18, 900, 988, INK, 2)

    # DATE CHECK box.
    cv.rect(18, 906, 988, 1, INK)
    cv.rect(18, 999, 988, 1, INK)
    cv.rect(18, 906, 1, 94, INK)
    cv.rect(1005, 906, 1, 94, INK)
    draw_text(cv, 28, 912, "THROWN OUT AS OLD NEWS", 2, RED)
    for k, item in enumerate(DATE_OUT):
        col_i, row = divmod(k, 4)
        draw_text(cv, 28 + col_i * 242, 932 + row * 10, item, 1, INK_SOFT)
    draw_text(cv, 520, 912, "DATE NOTE - WHY TWO STORIES COUNT", 2, RED)
    note_lines = wrap_text(DATE_NOTE, 1, 476)
    draw_lines(cv, 520, 932, note_lines, 1, INK_SOFT, 10)
    draw_text_centered(cv, 512, 978, HOW_SURE, 1, INK)

def out_path():
    if len(sys.argv) > 1:
        return sys.argv[1]
    d = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if d:
        return os.path.join(d, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return "entry.png"

def main():
    cv = Canvas()
    draw(cv)
    write_png(out_path(), cv.px)

if __name__ == "__main__":
    main()
