#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch.

Draws one original 1024x1024 mission patch for an autonomous night-shift
AI operator, using only the Python standard library. The PNG encoder is
written by hand (zlib + struct); the bitmap font is drawn by hand too.
Writes /output/entry.png (falls back to ./entry.png when /output is absent).
"""

import os
import struct
import zlib

W = 1024
H = 1024

NAVY = (16, 23, 54)        # #101736 - inner disc / banner
BG = (13, 19, 48)          # #0D1330 - outer background
CREAM = (242, 232, 201)    # #F2E8C9 - patch ground / owl head
AMBER = (240, 160, 32)     # #F0A020 - rings / eyes / moon
TEAL = (46, 196, 182)      # #2EC4B6 - small accents
RED = (214, 69, 69)        # #D64545 - one small star only
DARK = (10, 14, 36)        # pupils / deep shadow


# ---------------------------------------------------------------- PNG output
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(path, rgb):
    """rgb: bytes of W*H*3. Writes a plain RGB PNG, no filter."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rgb[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x0, y0, x1, y1, c):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(W - 1, x1)
        y1 = min(H - 1, y1)
        for y in range(y0, y1 + 1):
            base = (y * W + x0) * 3
            for x in range(x0, x1 + 1):
                self.px[base] = c[0]
                self.px[base + 1] = c[1]
                self.px[base + 2] = c[2]
                base += 3

    def disc(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, y, cx + dx, y, c)

    def ring(self, cx, cy, r, thick, c):
        for t in range(thick):
            rr = r - t
            for y in range(cy - rr, cy + rr + 1):
                dy = y - cy
                dx = int((rr * rr - dy * dy) ** 0.5)
                self.set(cx - dx, y, c)
                self.set(cx + dx, y, c)
            for x in range(cx - rr, cx + rr + 1):
                dx = x - cx
                dy = int((rr * rr - dx * dx) ** 0.5)
                self.set(x, cy - dy, c)
                self.set(x, cy + dy, c)

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            for a in range(-(thick // 2), thick // 2 + 1):
                for b in range(-(thick // 2), thick // 2 + 1):
                    self.set(x + a, y + b, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def poly(self, pts, c):
        """Scanline fill of a simple polygon (list of (x, y))."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(xs[i]), int(xs[i + 1]), y, c)

    def crescent(self, cx, cy, r, c, bg, dx_off, dy_off):
        """Crescent: disc of colour c with an offset disc of bg cut out."""
        self.disc(cx, cy, r, c)
        self.disc(cx + dx_off, cy + dy_off, int(r * 0.86), bg)

    def star4(self, cx, cy, r, c):
        """Four-point sparkle star (two thin diamonds)."""
        self.poly([(cx, cy - r), (cx + r // 4, cy - r // 4),
                   (cx + r, cy), (cx + r // 4, cy + r // 4),
                   (cx, cy + r), (cx - r // 4, cy + r // 4),
                   (cx - r, cy), (cx - r // 4, cy - r // 4)], c)


# -------------------------------------------------------------- bitmap font
# 5x7 glyphs, rows top to bottom, '#' = ink. Only the characters we print.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "3": ("11111", "00001", "00001", "01110", "00001", "00001", "11111"),
    ":": ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(cv, text, cx, y, scale, c):
    """Draw text centred on cx, top edge at y. '.' is drawn as a dot."""
    w = text_width(text, scale)
    x = cx - w // 2
    for ch in text:
        if ch == ".":
            cv.fill_rect(x + scale, y + 5 * scale, x + 3 * scale,
                         y + 6 * scale, c)
        else:
            g = FONT.get(ch)
            if g:
                for row in range(7):
                    for col in range(5):
                        if g[row][col] == "1":
                            cv.fill_rect(x + col * scale, y + row * scale,
                                         x + (col + 1) * scale - 1,
                                         y + (row + 1) * scale - 1, c)
        x += 6 * scale


# Bullet glyph (mid dot), added here so the font table stays one block above.
FONT["\u2022"] = ("00000", "00000", "01100", "01100", "01100", "00000", "00000")

CX, CY = 512, 512


def draw_patch(cv):
    # --- outer background and patch ground -------------------------------
    cv.fill_rect(0, 0, W - 1, H - 1, BG)
    cv.disc(CX, CY, 462, AMBER)          # amber outer ring
    cv.disc(CX, CY, 446, CREAM)          # cream patch ground
    cv.ring(CX, CY, 436, 3, NAVY)        # thin navy ring inside the cream
    cv.disc(CX, CY, 412, NAVY)           # navy field disc
    cv.ring(CX, CY, 400, 3, AMBER)       # thin amber frame around the emblem

    # --- sky: crescent moon top-left, scattered small stars -------------
    cv.crescent(330, 282, 52, AMBER, NAVY, 24, -12)
    cv.star4(706, 300, 15, CREAM)
    cv.star4(716, 386, 12, TEAL)
    cv.star4(318, 392, 11, CREAM)
    cv.star4(700, 612, 13, RED)          # the one small red star
    cv.star4(330, 612, 12, TEAL)
    cv.disc(690, 250, 4, CREAM)
    cv.disc(360, 210, 4, CREAM)

    # --- owl-robot emblem: angular cream head ---------------------------
    head = [(420, 350), (470, 384), (554, 384), (604, 350),
            (640, 420), (640, 500), (600, 590), (512, 622),
            (424, 590), (384, 500), (384, 420)]
    cv.poly(head, CREAM)
    for i in range(len(head)):            # navy outline around the head
        x0, y0 = head[i]
        x1, y1 = head[(i + 1) % len(head)]
        cv.line(x0, y0, x1, y1, NAVY, 5)
    # inner ear marks
    cv.poly([(436, 368), (456, 392), (432, 396)], NAVY)
    cv.poly([(588, 368), (568, 392), (592, 396)], NAVY)

    # antenna with crescent-moon tip
    cv.line(512, 356, 512, 296, AMBER, 7)
    cv.crescent(512, 272, 24, AMBER, NAVY, 10, -5)

    # forehead lightning bolt (navy, on the cream forehead)
    cv.poly([(512, 392), (500, 420), (510, 420), (500, 448),
             (524, 410), (514, 410), (524, 392)], NAVY)

    # big amber eyes with dark pupils and cream glints
    for ex in (460, 564):
        cv.disc(ex, 468, 44, AMBER)
        cv.ring(ex, 468, 44, 4, NAVY)
        cv.disc(ex, 468, 19, DARK)
        cv.disc(ex - 8, 460, 7, CREAM)
    # angled navy brows
    cv.line(424, 414, 496, 424, NAVY, 6)
    cv.line(600, 414, 528, 424, NAVY, 6)
    # small amber beak
    cv.poly([(500, 530), (524, 530), (512, 556)], AMBER)
    # cheek marks
    cv.line(420, 540, 452, 540, NAVY, 5)
    cv.line(572, 540, 604, 540, NAVY, 5)

    # --- two small stars flanking the emblem -----------------------------
    cv.star4(300, 470, 15, CREAM)
    cv.star4(724, 470, 15, CREAM)

    # --- banner ribbon across the lower third ----------------------------
    ribbon = [(200, 695), (824, 695), (854, 760), (824, 825),
              (200, 825), (170, 760)]
    outer = [(194, 689), (830, 689), (862, 760), (830, 831),
             (194, 831), (162, 760)]
    cv.poly(outer, AMBER)
    cv.poly(ribbon, NAVY)
    draw_text(cv, "NIGHT SHIFT", CX, 700, 7, CREAM)
    draw_text(cv, "OPERATOR", CX, 754, 5, CREAM)
    draw_text(cv, "AUTONOMOUS \u2022 03:00", CX, 795, 3, AMBER)


def main():
    cv = Canvas()
    draw_patch(cv)
    outdir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(outdir, "entry.png")
    write_png(path, bytes(cv.px))
    size = os.path.getsize(path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
