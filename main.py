"""One Day in the News -- Thursday 26 November 2026.

Draws a 1024x1024 newspaper front page summing up the world's news of
Thursday 26 November 2026, using only the Python standard library, and
writes it to $MAKEFUN_OUTPUT_DIR/entry.png (default: out/entry.png).

Everything is drawn in code: a small framebuffer, a hand-written 5x7
bitmap font, and layout code. No network, no files read, no time or
randomness -- both runs write byte-identical PNGs.
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (179, 38, 30)
NAVY = (31, 58, 95)
TEAL = (14, 107, 107)
GOLD = (176, 124, 0)
GREEN = (46, 125, 50)
ORANGE = (216, 67, 21)
PURPLE = (106, 27, 154)
CYAN = (0, 131, 143)
GREY = (85, 85, 85)
LIGHT = (232, 226, 214)
DARKPANEL = (24, 32, 48)


def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(rgb, w, h):
    """Encode a raw RGB buffer as a PNG (filter 0 on every row)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


class Canvas:
    def __init__(self, w=W, h=H, bg=PAPER):
        self.w = w
        self.h = h
        self.px = bytearray(bg[0] for _ in range(w * h * 3))
        # bytearray(bg[0] ...) only sets red; fill properly below.
        r, g, b = bg
        for i in range(0, w * h * 3, 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.fill_rect(x, y, t, h, color)

    def rect(self, x, y, w, h, color, t=1):
        self.hline(x, y, w, color, t)
        self.hline(x, y + h - t, w, color, t)
        self.vline(x, y, h, color, t)
        self.vline(x + w - t, y, h, color, t)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else 0
            self.hline(cx - dx, yy, 2 * dx + 1, color)


# ---------------------------------------------------------------------------
# 5x7 bitmap font, uppercase only. Each glyph is 7 rows of 5 pixels;
# "#" is ink, "." is empty. Hand-drawn for this page.
# ---------------------------------------------------------------------------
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
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "€": ("01110", "10001", "10000", "11110", "10000", "10001", "01110"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "·": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "•": ("00000", "01100", "11110", "11110", "01100", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "→": ("00000", "00100", "00010", "11111", "00010", "00100", "00000"),
    "£": ("00110", "01000", "10000", "11110", "10000", "10000", "11111"),
}

ADV = 6  # glyph advance in font units (5 px glyph + 1 px gap)


def text_w(s, scale):
    return len(s) * ADV * scale - scale


def draw_text(cv, x, y, s, scale, color):
    """Draw uppercase text; unknown glyphs become blank. Returns width."""
    s = s.upper()
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            cx += ADV * scale
            continue
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.fill_rect(cx + col * scale, y + row * scale,
                                 scale, scale, color)
        cx += ADV * scale
    return cx - x


def wrap(s, scale, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# The day's news. Every story below was reported on Thursday 26 November
# 2026 (checked against wire round-ups and outlet reports of that day).
# Tags: OFFICIAL = the authority's own word; CONFIRMED = two or more major
# outlets; REPORTED = one outlet so far.
# ---------------------------------------------------------------------------
REGIONS = [
    ("EUROPE", 9, NAVY),
    ("N. AMERICA", 6, RED),
    ("MIDDLE EAST", 5, GOLD),
    ("AFRICA", 4, GREEN),
    ("S & SE ASIA", 3, TEAL),
    ("EAST ASIA", 3, PURPLE),
    ("LATIN AMERICA", 3, ORANGE),
    ("OCEANIA", 2, CYAN),
    ("WORLD & SPACE", 1, GREY),
]
REGION_COLOR = {name: c for name, _, c in REGIONS}

STATS = [
    ("14", "US TARIFF", "PARTNERS"),
    ("€45BN", "EU LOAN", "STALLED"),
    ("12,000+", "EBOLA CASES", "DR CONGO"),
    ("3.25%", "KOREA", "NEW RATE"),
    ("16", "BOGOR DEAD", "MINE FLOOD"),
    ("$237.5BN", "VENEZUELA", "ADMITS DEBT"),
]

TIMELINE = [
    ("OVERNIGHT", "KYIV HIT"),
    ("MORNING", "KOREA HIKES"),
    ("MIDDAY", "EU SUMMIT DEADLOCK"),
    ("AFTERNOON", "EBOLA 12,000"),
    ("EVENING", "THANKSGIVING"),
    ("NIGHT", "EUROSTAR HALT"),
]

# Pictured stories: (num, place, field, tag, tagcolor, headline, deck,
#                    source, region, scene)
TOP3 = [
    (1, "WASHINGTON", "TRADE", "OFFICIAL", GREEN,
     "US TARIFFS HIT 14 PARTNERS",
     "USTR plan: 15-25% duties; not yet in force.",
     "REUTERS - USTR - AP", "N. AMERICA", "bars"),
    (2, "KYIV", "WAR", "CONFIRMED", NAVY,
     "RUSSIAN MISSILES HIT KYIV",
     "Seven wounded; a mall hit; grain ships struck.",
     "MAYOR'S OFFICE - REUTERS", "EUROPE", "skyline"),
    (3, "GAZA", "WAR", "REPORTED", GOLD,
     "ISRAELI STRIKES KILL NINE",
     "Medics say dead include a Hamas official.",
     "MEDICS - AL JAZEERA", "MIDDLE EAST", "smoke"),
]

MEDIUM = [
    (4, "KUWAIT", "CONFLICT", "CONFIRMED", NAVY,
     "IRAN DRONE STRIKE KILLS TWO ITALIANS",
     "Debris killed two Italians in Kuwait.",
     "BBC - AL JAZEERA", "MIDDLE EAST"),
    (5, "HORMUZ", "MARITIME", "REPORTED", GOLD,
     "TANKERS 'HIT BY MINES' OFF OMAN",
     "Iran claims two tankers hit mines off Oman.",
     "US OFFICIALS - UKMTO", "MIDDLE EAST"),
    (6, "DR CONGO", "HEALTH", "OFFICIAL", GREEN,
     "EBOLA CASES PASS 12,000",
     "Second-largest Ebola outbreak ever recorded.",
     "REUTERS - GOVERNMENT", "AFRICA"),
    (7, "BRUSSELS", "SUMMIT", "CONFIRMED", NAVY,
     "EU SUMMIT ENDS WITH NO BUDGET DEAL",
     "Leaders leave early; €45bn loan undecided.",
     "EURONEWS - COUNCIL", "EUROPE"),
    (8, "SEOUL", "ECONOMY", "OFFICIAL", GREEN,
     "BANK OF KOREA LIFTS RATE TO 3.25%",
     "A 25-point hike as AI chip exports boom.",
     "BOK - REUTERS - YONHAP", "EAST ASIA"),
    (9, "PYONGYANG", "NUCLEAR", "REPORTED", GOLD,
     "KIM VOWS BIGGER NUCLEAR ARSENAL",
     "Tours enrichment sites; vows never to disarm.",
     "KCNA - YONHAP", "EAST ASIA"),
    (10, "BANGKOK", "DISASTER", "CONFIRMED", NAVY,
     "REFINERY BLAST INJURES NINE",
     "Blast at Bangchak plant; three critical.",
     "BANGKOK POST - AP", "S & SE ASIA"),
    (11, "ARGENTINA", "POLITICS", "CONFIRMED", NAVY,
     "MILEI WINS SENATE VOTE ON PRIMARIES",
     "Senate votes 43-29 to suspend primaries.",
     "REUTERS", "LATIN AMERICA"),
    (12, "NEW YORK", "WEATHER", "CONFIRMED", NAVY,
     "MACY'S 100TH PARADE PUT OFF TO SATURDAY",
     "Nor'easter forces first-ever postponement.",
     "CNN - WSJ", "N. AMERICA"),
]

# Listed stories: (num, headline, region)
LISTED = [
    (13, "EUROSTAR STRIKE HITS THURSDAY", "EUROPE"),
    (14, "KENYA COURT HALTS US EBOLA SITE", "AFRICA"),
    (15, "HOUTHIS HIT SAUDI REFINERY", "MIDDLE EAST"),
    (16, "EARTH TOPS 2C FOR 6 DAYS RUNNING", "WORLD & SPACE"),
    (17, "JUDGES URGE DROP OF NETANYAHU CASE", "MIDDLE EAST"),
    (18, "2ND JUDGE BLOCKS BIRTHRIGHT ORDER", "N. AMERICA"),
    (19, "RUSSIA HITS TWO GRAIN SHIPS", "EUROPE"),
    (20, "UKRAINE HITS AIR BASE, 5 JETS HIT", "EUROPE"),
    (21, "US EYES 10% DUTY ON BRAZIL JETS", "LATIN AMERICA"),
    (22, "34 NATIONS PRESS RUSSIA ON GAS USE", "EUROPE"),
    (23, "DANGOTE SHARES TO LIST ON 1 DEC", "AFRICA"),
    (24, "FLINDERS BUSHFIRE BURNS ISLAND", "OCEANIA"),
    (25, "ASEAN+3 AGREE PAYMENTS TALKS", "S & SE ASIA"),
    (26, "MEXICO PROTESTS EXTRADITION NO", "LATIN AMERICA"),
    (27, "FEDEX JET OVERRUNS MIAMI RUNWAY", "N. AMERICA"),
    (28, "SINNER TO SKIP AUSTRALIAN OPEN", "OCEANIA"),
    (29, "TRUMP: ASKED PUTIN TO PULL BACK", "N. AMERICA"),
    (30, "KREMLIN: KYIV WIDENING THE WAR", "EUROPE"),
    (31, "NVIDIA HALTS SERVERS TO 4 NATIONS", "S & SE ASIA"),
    (32, "UN EVACUATES EBOLA WORKERS", "AFRICA"),
    (33, "BEIJING HITS BACK AT TARIFF CLAIMS", "EAST ASIA"),
    (34, "MELONI WARNS UKRAINE ON MED STRIKE", "EUROPE"),
    (35, "TRUMP, RUTTE WARN RUSSIA OFF", "N. AMERICA"),
    (36, "TUBE STRIKE SHUTS TWO LINES", "EUROPE"),
]


# ---------------------------------------------------------------------------
# Layout and drawing
# ---------------------------------------------------------------------------
MARGIN = 24
CW = W - 2 * MARGIN  # 976


def chip_label(name):
    return {
        "EUROPE": "EUROPE",
        "N. AMERICA": "N AMER",
        "MIDDLE EAST": "M EAST",
        "AFRICA": "AFRICA",
        "S & SE ASIA": "SE ASIA",
        "EAST ASIA": "E ASIA",
        "LATIN AMERICA": "LATAM",
        "OCEANIA": "OCEANIA",
        "WORLD & SPACE": "WORLD",
    }[name]


def draw_scene(cv, x, y, w, h, kind):
    if kind == "bars":
        cv.fill_rect(x, y, w, h, LIGHT)
        cv.hline(x, y + h - 14, w, INK, 2)
        data = [("CHINA", 20, RED), ("INDIA", 25, ORANGE),
                ("EU", 15, NAVY), ("JAPAN", 15, TEAL)]
        bw = 52
        gap = (w - 4 * bw) // 5
        for i, (name, val, col) in enumerate(data):
            bx = x + gap + i * (bw + gap)
            bh = int(val / 25 * (h - 30))
            cv.fill_rect(bx, y + h - 14 - bh, bw, bh, col)
            draw_text(cv, bx + (bw - text_w(name, 1)) // 2,
                      y + h - 11, name, 1, INK)
            draw_text(cv, bx + (bw - text_w(str(val) + "%", 1)) // 2,
                      y + h - 14 - bh - 9, str(val) + "%", 1, INK)
    elif kind == "skyline":
        cv.fill_rect(x, y, w, h, DARKPANEL)
        for bx, bw, bh in [(0, 46, 26), (52, 34, 38), (92, 52, 22),
                           (150, 38, 34), (194, 44, 26), (244, 52, 40),
                           (300, 14, 18)]:
            cv.fill_rect(x + bx, y + h - bh, bw, bh, (52, 62, 88))
        for t in (0.25, 0.6):
            px = x + int(t * w)
            py = y + 8
            for s in range(0, 26, 2):
                cv.disc(px + int(s * 1.6), py + int(s * s * 0.02), 2,
                        (255, 176, 32))
        cv.disc(x + int(0.25 * w) + 40, y + 16, 4, (255, 214, 64))
        cv.disc(x + int(0.6 * w) + 40, y + 12, 4, (255, 214, 64))
    else:  # smoke
        cv.fill_rect(x, y, w, h, (58, 48, 40))
        for bx, bw, bh in [(0, 60, 24), (66, 40, 34), (112, 56, 20),
                           (174, 44, 30), (224, 50, 22), (280, 34, 28)]:
            cv.fill_rect(x + bx, y + h - bh, bw, bh, (88, 74, 60))
        for i, (dx, dy, r) in enumerate([(150, 44, 9), (158, 32, 12),
                                        (166, 20, 14), (176, 10, 10)]):
            cv.disc(x + dx, y + dy, r, (150, 140, 128))
        cv.disc(x + 150, y + h - 8, 5, (255, 120, 40))


def draw_kicker(cv, x, y, w, num, place, tag, tagcolor):
    cv.fill_rect(x, y, w, 20, REGION_COLOR[place_region(num)])
    draw_text(cv, x + 8, y + 3, "%d · %s" % (num, place), 2, PAPER)
    tw = text_w(tag, 2)
    cv.fill_rect(x + w - tw - 14, y + 3, tw + 8, 14, tagcolor)
    draw_text(cv, x + w - tw - 10, y + 3, tag, 2, PAPER)


def place_region(num):
    for row in TOP3 + MEDIUM:
        if row[0] == num:
            return row[8]
    return "EUROPE"


def draw_top3(cv, y):
    colw, gap = 314, 17
    for i, s in enumerate(TOP3):
        num, place, _f, tag, tcol, head, deck, src, _r, scene = s
        x = MARGIN + i * (colw + gap)
        draw_kicker(cv, x, y, colw, num, place, tag, tcol)
        draw_scene(cv, x, y + 22, colw, 62, scene)
        lines = wrap(head, 3, colw - 16)
        ly = y + 92
        for ln in lines[:2]:
            draw_text(cv, x + 8, ly, ln, 3, INK)
            ly += 22
        ly = y + 140
        for ln in wrap(deck, 2, colw - 16)[:2]:
            draw_text(cv, x + 8, ly, ln, 2, INK)
            ly += 15
        draw_text(cv, x + 8, y + 172, src, 1, GREY)
    return y + 182


def draw_medium(cv, y):
    colw, gap, rowh = 314, 17, 98
    for r in range(3):
        for c in range(3):
            s = MEDIUM[r * 3 + c]
            num, place, _f, tag, tcol, head, deck, src, _reg = s
            x = MARGIN + c * (colw + gap)
            yy = y + r * (rowh + 10)
            cv.fill_rect(x, yy, 6, rowh, REGION_COLOR[_reg])
            draw_kicker(cv, x + 6, yy, colw - 6, num, place, tag, tcol)
            ly = yy + 26
            for ln in wrap(head, 2, colw - 22)[:2]:
                draw_text(cv, x + 14, ly, ln, 2, INK)
                ly += 15
            for ln in wrap(deck, 2, colw - 22)[:2]:
                draw_text(cv, x + 14, ly, ln, 2, GREY)
                ly += 15
    return y + 3 * rowh + 2 * 10


def draw_list(cv, y):
    draw_text(cv, MARGIN, y, "ALSO ON THURSDAY — 24 MORE STORIES", 2, INK)
    note = "NUMBERED 13-36 · DOTS MATCH REGIONS"
    draw_text(cv, W - MARGIN - text_w(note, 1), y + 4, note, 1, GREY)
    cv.hline(MARGIN, y + 20, CW, INK, 2)
    colw = (CW - 24) // 2
    for i, (num, head, region) in enumerate(LISTED):
        col = i // 12
        row = i % 12
        x = MARGIN + col * (colw + 24)
        yy = y + 28 + row * 15
        cv.fill_rect(x, yy + 3, 8, 8, REGION_COLOR[region])
        draw_text(cv, x + 13, yy, "%d · %s" % (num, head), 2, INK)
    return y + 28 + 12 * 15


def draw_page():
    cv = Canvas()
    # Masthead
    draw_text(cv, MARGIN, 10, "THE WORLD IN ONE DAY", 2, RED)
    right = "36 STORIES · 9 REGIONS · THU 26 NOV 2026"
    draw_text(cv, W - MARGIN - text_w(right, 2), 10, right, 2, GREY)
    cv.hline(MARGIN, 30, CW, INK, 2)
    # Title + subhead
    title = "THURSDAY 26 NOVEMBER 2026"
    draw_text(cv, (W - text_w(title, 5)) // 2, 38, title, 5, INK)
    sub = "TRUMP TARIFFS HIT 14 PARTNERS · KYIV STRUCK OVERNIGHT · EBOLA PASSES 12,000"
    draw_text(cv, (W - text_w(sub, 2)) // 2, 80, sub, 2, INK)
    cv.hline(MARGIN, 98, CW, INK, 1)
    # Big-number strip
    colw = CW // 6
    for i, (num, c1, c2) in enumerate(STATS):
        x = MARGIN + i * colw
        nw = text_w(num, 3)
        draw_text(cv, x + (colw - nw) // 2, 104, num, 3,
                  RED if i in (0, 2, 5) else INK)
        for j, cap in enumerate((c1, c2)):
            cw = text_w(cap, 2)
            draw_text(cv, x + (colw - cw) // 2, 130 + j * 15, cap, 2, INK)
    cv.hline(MARGIN, 164, CW, INK, 1)
    # Region chips
    cx = MARGIN
    for name, count, color in REGIONS:
        label = "%s %d" % (chip_label(name), count)
        wch = text_w(label, 2) + 8
        cv.fill_rect(cx, 170, wch, 20, color)
        draw_text(cv, cx + 4, 173, label, 2, PAPER)
        cx += wch + 4
    # UTC timeline bar
    cv.fill_rect(MARGIN, 198, CW, 38, NAVY)
    tl1 = "THE DAY IN UTC · OVERNIGHT KYIV HIT · MORNING KOREA HIKES · MIDDAY EU DEADLOCK"
    tl2 = "AFTERNOON EBOLA 12,000 · EVENING THANKSGIVING · NIGHT EUROSTAR HALT"
    draw_text(cv, (W - text_w(tl1, 2)) // 2, 204, tl1, 2, PAPER)
    draw_text(cv, (W - text_w(tl2, 2)) // 2, 220, tl2, 2, PAPER)
    # Stories
    y = draw_top3(cv, 244)
    y = draw_medium(cv, y + 10)
    y = draw_list(cv, y + 10)
    # Footer
    fy = y + 6
    leg = ("HOW SURE — OFFICIAL: THE AUTHORITY ITSELF · CONFIRMED: TWO OR MORE "
           "MAJOR OUTLETS · REPORTED: ONE OUTLET SO FAR")
    draw_text(cv, MARGIN, fy, leg, 1, GREY)
    foot = ("DATE CHECK: CAIRO FUEL FIRE WAS WED 25 NOV — LEFT OUT · SOURCES: REUTERS, "
            "AP, AFP, BBC, AL JAZEERA, EURONEWS, YONHAP, USTR, KCNA")
    draw_text(cv, MARGIN, fy + 10, foot, 1, GREY)
    return cv, fy + 19


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    cv, end_y = draw_page()
    assert end_y <= H, "page overflow: %d" % end_y
    data = encode_png(cv.px, W, H)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
