#!/usr/bin/env python3
"""Cutest Cat Photo Contest — original illustration entry.

Draws one adorable ginger kitten peeking out of a cardboard box, big
amber eyes and paws draped over the box edge, a red ball of yarn beside
it, in warm morning light. Pure Python standard library only
(math, os, struct, zlib; hand-written PNG encoder) — no Pillow, the
grader's pinned image has no Pillow installed. Writes entry.png only
to $MAKEFUN_OUTPUT_DIR. Deterministic: no clock, no randomness, no
network. Two runs produce byte-identical output.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, r, g, b):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def blend(self, x, y, r, g, b, a):
        if a <= 0.0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        if a >= 1.0:
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b
            return
        ia = 1.0 - a
        self.px[i] = clamp(int(self.px[i] * ia + r * a))
        self.px[i + 1] = clamp(int(self.px[i + 1] * ia + g * a))
        self.px[i + 2] = clamp(int(self.px[i + 2] * ia + b * a))

    def fill_row(self, y, x0, x1, color):
        """Fill one horizontal run with a solid colour (fast slice)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        r, g, b = color
        i0 = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i0:i0 + n * 3] = bytes((r, g, b)) * n

    def fill_rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1)):
            self.fill_row(y, x0, x1, color)

    def rounded_rect(self, x0, y0, x1, y1, radius, color, alpha=1.0):
        self.fill_rect(x0 + radius, y0, x1 - radius, y1, color)
        self.fill_rect(x0, y0 + radius, x1, y1 - radius, color)
        for (cx, cy) in [(x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                         (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)]:
            self.disc(cx, cy, radius, radius, color, alpha)

    def disc(self, cx, cy, rx, ry, color, alpha=1.0):
        """Filled ellipse."""
        r, g, b = color
        y0 = max(0, int(cy - ry) - 1)
        y1 = min(self.h - 1, int(cy + ry) + 1)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            dx = math.sqrt(max(0.0, 1.0 - dy * dy))
            xa = int(cx - dx * rx)
            xb = int(cx + dx * rx)
            if alpha >= 1.0:
                self.fill_row(y, xa, xb, color)
            else:
                for x in range(max(0, xa), min(self.w - 1, xb) + 1):
                    self.blend(x, y, r, g, b, alpha)

    def disc_gradient(self, cx, cy, rx, ry, c_inner, c_outer, alpha=1.0):
        """Filled ellipse shaded from c_inner (centre) to c_outer (edge)."""
        y0 = max(0, int(cy - ry) - 1)
        y1 = min(self.h - 1, int(cy + ry) + 1)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            t2 = dy * dy
            dx = math.sqrt(max(0.0, 1.0 - t2))
            xa = int(cx - dx * rx)
            xb = int(cx + dx * rx)
            for x in range(max(0, xa), min(self.w - 1, xb) + 1):
                ddx = (x - cx) / rx
                t = math.sqrt(min(1.0, ddx * ddx + t2))
                tt = t * t * (3.0 - 2.0 * t)
                r = int(c_inner[0] + (c_outer[0] - c_inner[0]) * tt)
                g = int(c_inner[1] + (c_outer[1] - c_inner[1]) * tt)
                b = int(c_inner[2] + (c_outer[2] - c_inner[2]) * tt)
                self.blend(x, y, r, g, b, alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Scanline-filled polygon."""
        r, g, b = color
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                if alpha >= 1.0:
                    self.fill_row(y, int(xs[k]), int(xs[k + 1]), color)
                else:
                    for x in range(max(0, int(xs[k])),
                                   min(self.w - 1, int(xs[k + 1])) + 1):
                        self.blend(x, y, r, g, b, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Line drawn as small discs along the segment."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / 2) + 1)
        rad = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.disc(int(x), int(y), rad, rad, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color, alpha=1.0):
        """Elliptical arc segment, drawn as small discs."""
        steps = max(8, int(abs(end_deg - start_deg) / 4) + 1)
        rad = max(1, width // 2)
        for s in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * s / steps)
            x = cx + rx * math.cos(a)
            y = cy + ry * math.sin(a)
            self.disc(int(x), int(y), rad, rad, color, alpha)


def build():
    cv = Canvas(W, H)
    cx = W // 2

    # ---- warm wall, vertical gradient ----
    top = (250, 226, 190)
    bottom = (238, 200, 158)
    for y in range(H):
        cv.fill_row(y, 0, W - 1, lerp(top, bottom, y / H))

    # ---- soft sun glow behind the cat (edges kept off-canvas so no
    # visible boundary line shows against the wall) ----
    cv.disc_gradient(cx, 300, 920, 760, (255, 244, 214), (247, 222, 186), 0.5)

    # ---- cardboard box ----
    box_top = 710
    box_left, box_right = 150, W - 150
    # soft shadow on the floor
    cv.disc(cx, 1006, 400, 26, (120, 84, 52), 0.35)
    # front face
    cv.fill_rect(box_left, box_top, box_right, H, (196, 141, 84))
    # vertical tape strip
    cv.fill_rect(cx - 13, box_top, cx + 13, H, (178, 124, 70))
    # box top rim (inner darkness where the cat sits)
    cv.fill_rect(box_left, box_top - 13, box_right, box_top + 5, (150, 102, 58))
    # open flaps folded flat along the rim, just peeking out at the edges
    cv.polygon([(box_left, box_top - 13), (box_left + 110, box_top - 13),
                (box_left + 60, box_top - 55), (box_left - 20, box_top - 45)],
               (214, 164, 104))
    cv.polygon([(box_right, box_top - 13), (box_right - 110, box_top - 13),
                (box_right - 60, box_top - 55), (box_right + 20, box_top - 45)],
               (214, 164, 104))

    # ---- cat ears (behind head) ----
    ear_l = [(cx - 165, 450), (cx - 235, 280), (cx - 60, 360)]
    ear_r = [(cx + 165, 450), (cx + 235, 280), (cx + 60, 360)]
    cv.polygon(ear_l, (232, 138, 66))
    cv.polygon(ear_r, (232, 138, 66))
    cv.polygon([(cx - 160, 420), (cx - 200, 320), (cx - 85, 365)], (244, 170, 165))
    cv.polygon([(cx + 160, 420), (cx + 200, 320), (cx + 85, 365)], (244, 170, 165))

    # ---- cat head ----
    cv.disc(cx, 520, 200, 200, (240, 158, 82))
    # cheek fluff
    cv.disc(cx - 95, 610, 95, 62, (240, 158, 82))
    cv.disc(cx + 95, 610, 95, 62, (240, 158, 82))
    # forehead stripes
    for x0, x1 in [(-75, -35), (-20, 20), (35, 75)]:
        cv.polygon([(cx + x0, 350), (cx + x1, 350),
                    (cx + (x0 + x1) // 2 + 5, 415)], (214, 120, 52))
    # ear stripes
    cv.thick_line(cx - 190, 350, cx - 150, 400, 7, (214, 120, 52))
    cv.thick_line(cx + 190, 350, cx + 150, 400, 7, (214, 120, 52))

    # ---- eyes: big, round, amber with highlights ----
    eye_y = 510
    eye_dx = 102
    eye_r = 59
    for sgn in (-1, 1):
        ex = cx + sgn * eye_dx
        cv.disc(ex, eye_y, eye_r, eye_r, (255, 250, 240))
        cv.disc(ex, eye_y, 44, 44, (196, 128, 34))
        cv.disc(ex, eye_y, 26, 26, (30, 22, 16))
        cv.disc(ex - 16, eye_y - 20, 13, 13, (255, 255, 255))
        cv.disc(ex + 16, eye_y + 20, 7, 7, (255, 255, 255), 0.8)

    # ---- nose + mouth ----
    cv.polygon([(cx - 31, 615), (cx + 31, 615), (cx, 655)], (232, 120, 130))
    cv.arc(cx - 22, 655, 23, 22, 0, 180, 6, (120, 70, 50))
    cv.arc(cx + 22, 655, 23, 22, 0, 180, 6, (120, 70, 50))

    # ---- whiskers ----
    for sgn in (-1, 1):
        for dy, tilt in [(590, -20), (620, 0), (650, 20)]:
            x0 = cx + sgn * 125
            x1 = cx + sgn * 240
            cv.thick_line(x0, dy, x1, dy + tilt, 4, (255, 244, 225), 0.85)

    # ---- paws draped over the box edge ----
    for sgn in (-1, 1):
        px = cx + sgn * 150
        cv.rounded_rect(px - 65, box_top - 30, px + 65, box_top + 65,
                        45, (240, 158, 82))
        for toe in (-35, 0, 35):
            cv.thick_line(px + toe, box_top + 30, px + toe, box_top + 52,
                          5, (214, 120, 52))

    # ---- red yarn ball on the box rim, loose strand to the paw ----
    yx, yy, yr = cx + 235, box_top - 48, 42
    cv.disc(yx, yy, yr, yr, (196, 62, 62))
    cv.arc(yx, yy, yr, yr, 200, 340, 5, (150, 38, 38))
    cv.arc(yx, yy, yr, yr, 20, 160, 5, (150, 38, 38))
    cv.arc(yx, yy, yr - 9, yr - 9, 110, 250, 4, (150, 38, 38))
    # loose strand draping down from the ball toward the right paw
    cv.arc(yx + 5, yy + 75, 62, 50, 200, 340, 5, (196, 62, 62))

    # ---- floor line at the very bottom ----
    cv.fill_rect(0, 990, W, H, (214, 172, 128))

    return cv


def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = build()
    size = write_png(cv, path)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
