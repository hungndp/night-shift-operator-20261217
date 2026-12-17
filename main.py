#!/usr/bin/env python3
"""Night Shift Operator: a retro-futuristic mission patch.

Pure-stdlib procedural renderer: analytic scanline shapes into an RGB
buffer, PNG-encoded with zlib/struct. Lettering is a hand-defined 5x7
bitmap font stamped along arcs as rotated blocks, so every word is crisp
and correctly spelled. Fixed-seed LCG grain/speckle: byte-identical reruns.
"""
import math
import os
import struct
import zlib

N = 1024
CX = CY = 512


def blend(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


class Patch:
    def __init__(self):
        self.buf = bytearray(N * N * 3)

    def row(self, y, x0, x1, col, alpha=255):
        if not 0 <= y < N:
            return
        x0, x1 = max(0, int(x0)), min(N - 1, int(x1))
        if x1 < x0:
            return
        i = (y * N + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[i:i + n * 3] = bytes(col) * n
        else:
            inv = 255 - alpha
            for j in range(i, i + n * 3, 3):
                self.buf[j] = (col[0] * alpha + self.buf[j] * inv) // 255
                self.buf[j + 1] = (col[1] * alpha + self.buf[j + 1] * inv) // 255
                self.buf[j + 2] = (col[2] * alpha + self.buf[j + 2] * inv) // 255

    def box(self, x0, y0, x1, y1, col, alpha=255):
        for y in range(int(y0), int(y1) + 1):
            self.row(y, x0, x1, col, alpha)

    def vgrad(self, y0, y1, top, bottom):
        for y in range(int(y0), int(y1) + 1):
            self.row(y, 0, N - 1, blend(top, bottom, (y - y0) / max(1, y1 - y0)))

    def ell(self, cx, cy, rx, ry, col, alpha=255):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) <= 1:
                dx = rx * math.sqrt(1 - t * t)
                self.row(y, cx - dx, cx + dx, col, alpha)

    def disc(self, cx, cy, r, col, alpha=255):
        self.ell(cx, cy, r, r, col, alpha)

    def rbox(self, x0, y0, x1, y1, r, col, alpha=255):
        self.box(x0 + r, y0, x1 - r, y1, col, alpha)
        self.box(x0, y0 + r, x1, y1 - r, col, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, col, alpha)

    def poly(self, pts, col, alpha=255):
        for y in range(int(min(p[1] for p in pts)), int(max(p[1] for p in pts)) + 1):
            xs = []
            for i in range(len(pts)):
                ax, ay = pts[i]; bx, by = pts[(i + 1) % len(pts)]
                if ay != by and min(ay, by) <= y < max(ay, by):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.row(y, xs[i], xs[i + 1], col, alpha)

    def stroke(self, x0, y0, x1, y1, r, col, alpha=255):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(2.0, r * 0.45)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, r, col, alpha=255, rot=0.0):
        steps = max(10, int(abs(a1 - a0) * max(rx, ry) / max(2.0, r * 0.5)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x, y = rx * math.cos(a), ry * math.sin(a)
            self.disc(cx + x * math.cos(rot) - y * math.sin(rot),
                      cy + x * math.sin(rot) + y * math.cos(rot), r, col, alpha)

    def ring(self, cx, cy, r, width, col, alpha=255):
        self.arc(cx, cy, r, r, 0, 2 * math.pi, width / 2, col, alpha)

    def star(self, cx, cy, r, col, alpha=255):
        self.poly([(cx, cy - r), (cx + r * 0.26, cy - r * 0.26), (cx + r, cy),
                   (cx + r * 0.26, cy + r * 0.26), (cx, cy + r),
                   (cx - r * 0.26, cy + r * 0.26), (cx - r, cy),
                   (cx - r * 0.26, cy - r * 0.26)], col, alpha)


class Dice:
    def __init__(self, seed):
        self.s = seed & 0x7FFFFFFF

    def f(self):
        self.s = (1103515245 * self.s + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF

    def span(self, lo, hi):
        return lo + (hi - lo) * self.f()


# 5x7 bitmap glyphs (only the characters this patch sets)
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    " ": ("00000",) * 7,
}

NAVY = (18, 28, 54)
NAVY_L = (30, 44, 78)
INK = (10, 16, 34)
CREAM = (246, 234, 206)
ORANGE = (244, 140, 56)
ORANGE_D = (214, 104, 40)
TEAL = (46, 178, 176)
CYAN = (120, 232, 230)
RED = (226, 84, 70)
STEEL = (196, 206, 218)


def glyph_at(im, ch, cx, cy, scale, right, down, col):
    """Stamp one glyph centred at (cx, cy) in the (right, down) basis."""
    for r, line in enumerate(GLYPHS[ch]):
        for c, bit in enumerate(line):
            if bit != "1":
                continue
            lx = (c - 2) * scale
            ly = (r - 3) * scale
            px = cx + lx * right[0] + ly * down[0]
            py = cy + lx * right[1] + ly * down[1]
            s = scale * 0.48
            im.poly([(px + (dx * right[0] + dy * down[0]) * s,
                      py + (dx * right[1] + dy * down[1]) * s)
                     for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], col)


def arc_text(im, text, radius, scale, col, top=True):
    step = (6.4 * scale) / radius
    span = step * (len(text) - 1)
    for i, ch in enumerate(text):
        if top:
            a = -math.pi / 2 - span / 2 + i * step
            u = (math.cos(a), math.sin(a))          # outward
            right, down = (-math.sin(a), math.cos(a)), (-u[0], -u[1])
        else:
            a = math.pi / 2 + span / 2 - i * step
            u = (math.cos(a), math.sin(a))
            right, down = (math.sin(a), -math.cos(a)), u
        glyph_at(im, ch, CX + radius * u[0], CY + radius * u[1],
                 scale, right, down, col)


def flat_text(im, text, cx, cy, scale, col):
    width = len(text) * 6.4 * scale
    for i, ch in enumerate(text):
        glyph_at(im, ch, cx - width / 2 + (i + 0.5) * 6.4 * scale, cy,
                 scale, (1, 0), (0, 1), col)


def scene(im):
    rng = Dice(20261217)
    # --- card ground: deep night with a faint starfield + grid ------------
    im.vgrad(0, N - 1, (22, 32, 62), (10, 16, 38))
    # (no grid: the patch must punch at sleeve size)
    for _ in range(220):
        sx, sy = rng.span(8, N - 8), rng.span(8, N - 8)
        if math.hypot(sx - CX, sy - CY) > 486:
            im.disc(sx, sy, rng.span(1, 2.6), CREAM, int(rng.span(90, 220)))
    im.star(96, 150, 16, CREAM, 200)
    im.star(928, 884, 18, CREAM, 200)
    im.star(150, 920, 12, CYAN, 170)
    im.star(900, 120, 12, CYAN, 170)

    # --- patch body ---------------------------------------------------------
    im.disc(CX + 10, CY + 16, 478, INK, 160)             # drop shadow
    im.disc(CX, CY, 478, CREAM)                          # merrowed edge
    im.disc(CX, CY, 462, ORANGE)
    im.disc(CX, CY, 448, NAVY_L)                         # lettering band
    # stitching: dashed cream circle inside the orange edge
    for i in range(72):
        a0 = 2 * math.pi * i / 72
        im.arc(CX, CY, 455, 455, a0, a0 + 0.045, 3.2, CREAM)
    # inner field: night sky disc
    im.disc(CX, CY, 344, NAVY)
    for r, a in ((300, 20), (230, 26), (165, 32)):       # halo behind emblem
        im.disc(CX, CY - 30, r, (70, 130, 170), a)
    im.ring(CX, CY, 344, 7, ORANGE)
    im.ring(CX, CY, 332, 3, CREAM, 200)
    # stars inside the field
    for _ in range(130):
        a, rr = rng.span(0, 6.283), 330 * math.sqrt(rng.f())
        sx, sy = CX + rr * math.cos(a), CY + rr * math.sin(a)
        if math.hypot(sx - CX, sy - (CY - 30)) > 205:
            im.disc(sx, sy, rng.span(1, 2.8), CREAM, int(rng.span(110, 235)))
    # crescent moon, upper right of the field (true crescent polygon)
    crescent = [(712 + 54 * math.cos(a), 292 + 54 * math.sin(a))
                for a in [math.pi * (0.40 + 1.20 * i / 24) for i in range(25)]]
    crescent += [(742 + 45 * math.cos(a), 280 + 45 * math.sin(a))
                 for a in [math.pi * (1.60 - 1.20 * i / 24) for i in range(25)]]
    im.poly(crescent, (250, 220, 150))
    im.star(668, 252, 15, CREAM)
    im.star(790, 392, 11, CYAN)
    # distant ridge line along the field's foot
    ridge = [(244, 724), (330, 650), (420, 714), (512, 642), (606, 712),
             (696, 656), (780, 726)]
    ridge += [(CX + 338 * math.cos(a), CY + 338 * math.sin(a))
              for a in [0.72 + 0.10 * i for i in range(18)]]  # follow field arc
    im.poly(ridge, (40, 82, 120))
    for px_, py_ in ((330, 650), (512, 642), (696, 656)):  # snow-lit peaks
        im.poly([(px_ - 26, py_ + 30), (px_, py_), (px_ + 26, py_ + 30),
                 (px_ + 8, py_ + 20), (px_, py_ + 30), (px_ - 10, py_ + 18)], CREAM)
    # tiny lit windows on the ridge (the night shift below)
    for _ in range(26):
        wx, wy = rng.span(280, 750), rng.span(712, 782)
        im.box(wx, wy, wx + 6, wy + 8, (250, 206, 110), 220)

    # --- orbit ring behind the operator ------------------------------------
    im.arc(CX, CY - 26, 286, 104, math.pi * 1.02, math.pi * 1.98, 9, TEAL,
           255, rot=-0.32)

    # --- the operator --------------------------------------------------------
    # shoulders / suit
    im.poly([(352, 742), (392, 618), (632, 618), (672, 742)], TEAL)
    im.poly([(352, 742), (392, 618), (448, 618), (428, 742)], (36, 146, 146))
    im.poly([(632, 618), (672, 742), (596, 742), (576, 618)], (36, 146, 146))
    im.rbox(452, 648, 572, 742, 16, NAVY_L)              # chest console
    im.disc(512, 686, 21, ORANGE)                        # chest light
    im.disc(512, 686, 13, (252, 196, 110))
    for bx, bc in ((478, RED), (512, CYAN), (546, (250, 220, 120))):
        im.disc(bx, 724, 8, bc)
    # circuit traces on the shoulders
    for sgn in (-1, 1):
        x0 = CX + sgn * 104
        im.stroke(x0, 652, x0 + sgn * 36, 652, 4, CYAN, 200)
        im.stroke(x0 + sgn * 36, 652, x0 + sgn * 36, 690, 4, CYAN, 200)
        im.disc(x0 + sgn * 36, 698, 7, CYAN)
        im.stroke(x0, 708, x0 + sgn * 24, 708, 4, CYAN, 160)
        im.disc(x0 + sgn * 32, 708, 6, ORANGE)
    # neck ring + helmet
    im.rbox(452, 588, 572, 632, 14, STEEL)
    im.rbox(452, 606, 572, 632, 10, (150, 162, 178))
    im.ell(CX, 448, 172, 168, (150, 162, 178))           # helmet shade rim
    im.ell(CX, 438, 172, 168, CREAM)
    im.ell(452, 356, 74, 52, (255, 252, 240), 170)       # helmet sheen
    # ear pods / comms
    for sgn in (-1, 1):
        ex = CX + sgn * 168
        im.disc(ex, 470, 44, ORANGE_D)
        im.disc(ex, 470, 36, ORANGE)
        im.disc(ex, 470, 17, NAVY)
        im.disc(ex, 470, 8, CYAN)
    # visor: one dark shield, two awake eyes, calm mouth line
    im.rbox(392, 376, 632, 548, 74, INK)
    im.rbox(392, 376, 632, 548, 74, (26, 40, 72), 0)
    im.ell(512, 462, 118, 84, (20, 34, 66))
    im.ell(452, 408, 58, 26, (90, 140, 190), 110)        # visor glare
    for ex in (462, 562):
        im.disc(ex, 452, 30, CYAN, 70)                   # eye glow
        im.ell(ex, 452, 17, 24, CYAN)
        im.disc(ex - 5, 442, 6, (255, 255, 255))
    im.stroke(478, 518, 546, 518, 7, CYAN)               # steady mouth
    im.disc(478, 518, 7, CYAN); im.disc(546, 518, 7, CYAN)
    # brow band + headlamp
    im.arc(CX, 438, 158, 154, math.pi * 1.18, math.pi * 1.82, 15, ORANGE)
    im.disc(CX, 292, 25, ORANGE_D)
    im.disc(CX, 292, 18, (252, 220, 140))
    im.disc(CX - 6, 285, 6, (255, 255, 255))
    # antenna with a blinking beacon (drawn lit)
    im.stroke(612, 330, 652, 262, 8, STEEL)
    im.disc(657, 255, 17, RED, 80)
    im.disc(657, 255, 11, RED)
    im.disc(653, 250, 4, (255, 255, 255))
    for rx, ry in ((392, 336), (632, 336), (368, 470), (656, 470)):
        im.disc(rx, ry, 7, (150, 162, 178))
        im.disc(rx - 2, ry - 2, 3, STEEL)

    # orbit ring in front (lower arc) + satellite riding it
    im.arc(CX, CY - 26, 286, 104, math.pi * 0.04, math.pi * 0.96, 9, TEAL,
           255, rot=-0.32)
    sat_a = 2.35
    sx = CX + 286 * math.cos(sat_a) * math.cos(-0.32) \
        - 104 * math.sin(sat_a) * math.sin(-0.32)
    sy = (CY - 26) + 286 * math.cos(sat_a) * math.sin(-0.32) \
        + 104 * math.sin(sat_a) * math.cos(-0.32)
    im.rbox(sx - 17, sy - 13, sx + 17, sy + 13, 5, CREAM)   # satellite bus
    im.box(sx - 58, sy - 9, sx - 21, sy + 9, (70, 120, 200))  # solar wings
    im.box(sx + 21, sy - 9, sx + 58, sy + 9, (70, 120, 200))
    for k in range(3):
        im.box(sx - 50 + k * 12, sy - 9, sx - 47 + k * 12, sy + 9, NAVY, 160)
        im.box(sx + 28 + k * 12, sy - 9, sx + 31 + k * 12, sy + 9, NAVY, 160)
    im.disc(sx, sy, 6, RED)

    # --- lettering -----------------------------------------------------------
    arc_text(im, "NIGHT SHIFT", 394, 11, CREAM, top=True)
    arc_text(im, "OPERATOR", 388, 11, CREAM, top=False)
    # separator stars at the sides of the band
    im.star(CX - 396, CY, 21, ORANGE)
    im.star(CX + 396, CY, 21, ORANGE)
    im.disc(CX - 396, CY - 52, 6, CREAM)
    im.disc(CX - 396, CY + 52, 6, CREAM)
    im.disc(CX + 396, CY - 52, 6, CREAM)
    im.disc(CX + 396, CY + 52, 6, CREAM)
    # ribbon banner across the foot of the field, clear of OPERATOR below
    im.poly([(330, 748), (694, 748), (724, 776), (694, 804), (330, 804),
             (300, 776)], ORANGE_D)
    im.poly([(342, 756), (682, 756), (706, 776), (682, 796), (342, 796),
             (318, 776)], ORANGE)
    flat_text(im, "AUTONOMOUS", CX, 776, 5.6, NAVY)
    # vignette
    for vx, vy in ((0, 0), (N, 0), (0, N), (N, N)):
        for r in range(330, 60, -45):
            im.disc(vx, vy, r, INK, 12)
    return im


def grain(im):
    rng = Dice(99173)
    buf = im.buf
    for i in range(0, len(buf), 3):
        n = int(rng.f() * 7) - 3
        buf[i] = min(255, max(0, buf[i] + n))
        buf[i + 1] = min(255, max(0, buf[i + 1] + n))
        buf[i + 2] = min(255, max(0, buf[i + 2] + n))


def save_png(im, path):
    raw = bytearray()
    stride = N * 3
    for y in range(N):
        raw.append(0)
        raw += im.buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(data)
    return len(data)


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    im = scene(Patch())
    grain(im)
    size = save_png(im, os.path.join(out, "entry.png"))
    print(f"entry.png {N}x{N} {size} bytes -> {out}")


if __name__ == "__main__":
    main()
