#!/usr/bin/env python3
"""Melody in Frame — Melody No. 642 (gemsen.ai, SYMPHONY Prelude).

Renders the entrant's personal eight-note melody as one framed image:
  E5 (1 beat) - C4 (0.5) - G4 (0.5) - C5 (0.5) - G4 (1) - E4 (0.5) - A5 (0.5) - G5 (0.5)
  Total 5 beats = 2.25 seconds. C-major pentatonic, derived from gemsen.ai.

Pure Python 3 stdlib only (struct, zlib, math, os): no numpy, no Pillow.
The program draws at 2x supersampling (2048x2048), downsamples to
1024x1024, and writes a deterministic PNG to /output/entry.png.

Layout (1024x1024 logical):
  header  gold "MELODY No. 642" + "8 NOTES" chip
  card    ivory "Your Melody" card: 5-line staff, 8 notes with stems,
          note names, beat durations, index numbers 1-8
  lens    magnifier callout zooming the Pass number "642"
  strip   "5 BEATS" / "2.25 SEC" / "C-MAJOR PENTATONIC" + footer
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------------------
# Data: the melody, verified from the public SYMPHONY derivation recipe.
# (name, beats) — pitch step is diatonic steps above E4 (the bottom staff line)
# ---------------------------------------------------------------------------
NOTES = [
    ("E5", 1.0, 7),
    ("C4", 0.5, -2),
    ("G4", 0.5, 2),
    ("C5", 0.5, 5),
    ("G4", 1.0, 2),
    ("E4", 0.5, 0),
    ("A5", 0.5, 10),
    ("G5", 0.5, 9),
]
MELODY_NO = 642
TOTAL_BEATS = 5.0
TOTAL_SEC = 2.25

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits ('#' = on).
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
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "•": ("00000", "00000", "01110", "01110", "01110", "00000", "00000"),
    "x": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
}

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
BLACK = (10, 10, 18)
BLACK_SOFT = (18, 18, 30)
GOLD = (212, 175, 55)
GOLD_BRIGHT = (245, 215, 110)
GOLD_DEEP = (140, 109, 31)
GOLD_DIM = (160, 135, 70)
IVORY = (248, 243, 230)
IVORY_EDGE = (232, 222, 198)
INK = (26, 26, 34)
INK_SOFT = (90, 86, 78)

SS = 2            # supersampling factor
W, H = 1024, 1024  # logical canvas
PW, PH = W * SS, H * SS  # physical framebuffer


def blend(a, b, t):
    """Linear blend of two RGB colors; t=0 -> a, t=1 -> b."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """RGB framebuffer with logical (1024) coordinates, drawn at 2x."""

    def __init__(self):
        self.buf = bytearray(PW * PH * 3)
        self.fill(BLACK)

    def _idx(self, px, py):
        return (py * PW + px) * 3

    def px(self, px, py, color):
        if 0 <= px < PW and 0 <= py < PH:
            i = self._idx(px, py)
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def fill(self, color):
        r, g, b = color
        self.buf[:] = bytes((r, g, b)) * (PW * PH)

    def rect(self, x, y, w, h, color):
        """Logical rect (x, y, w, h) filled with color."""
        x0, y0 = max(0, x * SS), max(0, y * SS)
        x1, y1 = min(PW, (x + w) * SS), min(PH, (y + h) * SS)
        for py in range(y0, y1):
            base = py * PW * 3
            for px in range(x0, x1):
                i = base + px * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def hline(self, x, y, w, t, color):
        self.rect(x, y - t // 2, w, t, color)

    def vline(self, x, y, h, t, color):
        self.rect(x - t // 2, y, t, h, color)

    def disc(self, cx, cy, r, color):
        """Filled disc, logical center/radius."""
        cx, cy, r = cx * SS, cy * SS, r * SS
        for py in range(cy - r, cy + r + 1):
            dy = py - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            for px in range(cx - dx, cx + dx + 1):
                self.px(px, py, color)

    def ring(self, cx, cy, r, t, color):
        """Circle outline, logical center/radius/thickness."""
        cx, cy, r = cx * SS, cy * SS, r * SS
        t = max(1, t * SS)
        for py in range(cy - r - t, cy + r + t + 1):
            dy = py - cy
            for px in range(cx - r - t, cx + r + t + 1):
                dx = px - cx
                d = math.sqrt(dx * dx + dy * dy)
                if abs(d - r) <= t / 2.0:
                    self.px(px, py, color)

    def ellipse(self, cx, cy, rx, ry, color):
        """Filled axis-aligned ellipse, logical units."""
        cx, cy = cx * SS, cy * SS
        rx, ry = rx * SS, ry * SS
        for py in range(cy - ry, cy + ry + 1):
            dy = (py - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            for px in range(cx - dx, cx + dx + 1):
                self.px(px, py, color)

    def line(self, x0, y0, x1, y1, t, color):
        """Thick line between logical points, round caps."""
        x0, y0, x1, y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        r = max(1, (t * SS) // 2)
        for s in range(steps + 1):
            px = round(x0 + (x1 - x0) * s / steps)
            py = round(y0 + (y1 - y0) * s / steps)
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r:
                        self.px(px + dx, py + dy, color)

    def poly(self, points, color):
        """Filled polygon, logical points (even-odd scanline)."""
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for py in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= py < y1) or (y1 <= py < y0):
                    xs.append(x0 + (py - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for px in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.px(px, py, color)

    def rounded_rect(self, x, y, w, h, r, color):
        """Filled rect with rounded corners, logical units."""
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.disc(cx, cy, r, color)

    def rounded_outline(self, x, y, w, h, r, t, color):
        """Rounded-rect outline, logical units."""
        self.line(x + r, y, x + w - r, y, t, color)
        self.line(x + r, y + h, x + w - r, y + h, t, color)
        self.line(x, y + r, x, y + h - r, t, color)
        self.line(x + w, y + r, x + w, y + h - r, t, color)
        for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r, y + r, 270),
                           (x + r, y + h - r, 90), (x + w - r, y + h - r, 0)):
            for deg in range(a0, a0 + 91, 3):
                rad = math.radians(deg)
                self.disc(cx + int(r * math.cos(rad)), cy + int(r * math.sin(rad)),
                          max(1, t // 2), color)


# ---------------------------------------------------------------------------
# Text (5x7 bitmap font, scaled). scale = logical px per font pixel.
# ---------------------------------------------------------------------------
def text_width(s, scale, spacing=1):
    return len(s) * (5 + spacing) * scale - spacing * scale


def draw_text(cv, x, y, s, scale, color, align="left", spacing=1):
    """Draw text; (x, y) is the top-left, or the anchor for align center/right."""
    w = text_width(s, scale, spacing)
    if align == "center":
        x = x - w // 2
    elif align == "right":
        x = x - w
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph is None:
            glyph = FONT["?"]
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    cv.rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += (5 + spacing) * scale
    return x + w


def draw_note(cv, cx, y, stem_up, eighth, head_color=INK):
    """One note head + stem (+ eighth flag) on the staff. Logical units."""
    cv.ellipse(cx, y, 17, 12, head_color)
    if stem_up:
        sx = cx + 15
        cv.vline(sx, y - 56, 56, 3, head_color)
        if eighth:
            cv.poly([(sx, y - 56), (sx + 18, y - 38), (sx, y - 30)], head_color)
    else:
        sx = cx - 15
        cv.vline(sx, y, 56, 3, head_color)
        if eighth:
            cv.poly([(sx, y + 56), (sx + 18, y + 38), (sx, y + 30)], head_color)


# ---------------------------------------------------------------------------
# PNG encoding (stdlib only) + 2x downsample
# ---------------------------------------------------------------------------
def downsample(cv):
    """Average 2x2 blocks -> 1024x1024 RGB bytes."""
    out = bytearray(W * H * 3)
    src = cv.buf
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                for dx in range(SS):
                    i = ((y * SS + dy) * PW + (x * SS + dx)) * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            o = (y * W + x) * 3
            out[o] = r // 4
            out[o + 1] = g // 4
            out[o + 2] = b // 4
    return bytes(out)


def encode_png(rgb):
    """Encode 1024x1024 RGB bytes as a PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------------------
# Scene
# ---------------------------------------------------------------------------
def draw(cv):
    # -- frame ---------------------------------------------------------------
    cv.rect(14, 14, W - 28, 2, GOLD_DEEP)
    cv.rect(14, H - 16, W - 28, 2, GOLD_DEEP)
    cv.rect(14, 14, 2, H - 28, GOLD_DEEP)
    cv.rect(W - 16, 14, 2, H - 28, GOLD_DEEP)
    cv.rect(22, 22, W - 44, 1, GOLD_DIM)
    cv.rect(22, H - 23, W - 44, 1, GOLD_DIM)
    cv.rect(22, 22, 1, H - 44, GOLD_DIM)
    cv.rect(W - 23, 22, 1, H - 44, GOLD_DIM)

    # -- header --------------------------------------------------------------
    draw_text(cv, W // 2, 44, "SYMPHONY", 4, GOLD_DIM, align="center", spacing=3)
    draw_text(cv, W // 2, 88, "MELODY No. 642", 11, GOLD_BRIGHT, align="center")
    # "8 NOTES" chip
    chip_w, chip_h, chip_y = 300, 56, 196
    chip_x = (W - chip_w) // 2
    cv.rounded_rect(chip_x, chip_y, chip_w, chip_h, 10, GOLD)
    draw_text(cv, W // 2, chip_y + 10, "8 NOTES", 6, INK, align="center")

    # -- "Your Melody" card ----------------------------------------------------
    cx0, cy0, cx1, cy1 = 64, 300, 960, 790
    cv.rounded_rect(cx0, cy0, cx1 - cx0, cy1 - cy0, 14, IVORY)
    cv.rounded_outline(cx0, cy0, cx1 - cx0, cy1 - cy0, 14, 3, GOLD)
    draw_text(cv, 92, 322, "YOUR MELODY", 5, INK, align="left")
    draw_text(cv, 92, 360, "PRELUDE PASS  •  8-NOTE MELODY", 3, INK_SOFT, align="left")

    # staff: 5 lines, spacing 28; E4 (bottom line) = y 532
    staff_top, staff_gap = 420, 28
    for i in range(5):
        y = staff_top + i * staff_gap
        cv.hline(96, y, 928 - 96, 2, INK)
    staff_bottom = staff_top + 4 * staff_gap  # 532 = E4
    step_px = staff_gap // 2  # 14 px per diatonic step

    # notes
    for i, (name, beats, step) in enumerate(NOTES):
        nx = 148 + i * 104
        ny = staff_bottom - step * step_px
        # ledger lines only where the note sits ON a ledger line:
        # even steps at/above A5 (step 10) or at/below C4 (step -2)
        if step % 2 == 0 and (step >= 10 or step <= -2):
            cv.hline(nx - 26, ny, 52, 2, INK)
        stem_up = ny > staff_top + 2 * staff_gap  # below the middle line
        draw_note(cv, nx, ny, stem_up, eighth=(beats == 0.5))
        # labels under the staff: name, beat value, BEAT, index
        draw_text(cv, nx, 592, name, 5, INK, align="center")
        dur = "1" if beats == 1.0 else "0.5"
        draw_text(cv, nx, 636, dur, 4, INK, align="center")
        draw_text(cv, nx, 670, "BEAT", 2, INK_SOFT, align="center")
        cv.ring(nx, 716, 14, 3, GOLD_DEEP)
        draw_text(cv, nx, 707, str(i + 1), 3, INK, align="center")

    # -- magnifier callout on the Pass number ----------------------------------
    # two thin leader lines up to the header's "642"
    cv.line(838, 224, 856, 170, 2, GOLD)
    cv.line(904, 220, 922, 170, 2, GOLD)
    # handle
    cv.line(930, 360, 986, 414, 7, GOLD)
    cv.disc(988, 416, 5, GOLD)
    # lens
    cv.disc(872, 296, 78, IVORY)
    cv.ring(872, 296, 78, 5, GOLD)
    cv.ring(872, 296, 69, 1, GOLD_DEEP)
    draw_text(cv, 872, 250, "No.", 3, INK_SOFT, align="center")
    draw_text(cv, 872, 276, "642", 7, INK, align="center")

    # -- bottom strip ------------------------------------------------------------
    chips = [("5 BEATS", 200), ("2.25 SEC", 224), ("C-MAJOR PENTATONIC", 464)]
    total = sum(w for _, w in chips) + 24 * (len(chips) - 1)
    x = (W - total) // 2
    for label, w in chips:
        cv.rounded_outline(x, 836, w, 48, 10, 2, GOLD)
        draw_text(cv, x + w // 2, 850, label, 4, GOLD_BRIGHT, align="center")
        x += w + 24

    draw_text(cv, W // 2, 918, "DERIVED FROM GEMSEN.AI  •  BINANCE AGENT ID",
              3, GOLD_DIM, align="center")
    draw_text(cv, W // 2, 950, "SYMPHONY PRELUDE  •  SYMPHONY-OPUS.PAGES.DEV",
              3, GOLD_DIM, align="center")


def main():
    cv = Canvas()
    draw(cv)
    png = encode_png(downsample(cv))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(png)
    import hashlib
    print("wrote /output/entry.png",
          len(png), "bytes sha256", hashlib.sha256(png).hexdigest()[:16])


if __name__ == "__main__":
    main()
