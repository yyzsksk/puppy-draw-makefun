"""Draw the Cutest Puppy - a puppy drawn entirely with code.

Pure Python standard library. Renders one cute puppy portrait to
/output/entry.png as a PNG. No network, no input files, deterministic:
the same bytes come out on every run.
"""

import math
import os
import struct
import zlib

W = 800
H = 800
OUT = "/output/entry.png"


# ---------------------------------------------------------------- canvas

class Canvas:
    """Float RGB canvas with painter's-order alpha blending."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = [0.0] * (w * h * 3)

    def blend(self, idx, color, a):
        if a <= 0.0:
            return
        if a >= 1.0:
            self.buf[idx] = color[0]
            self.buf[idx + 1] = color[1]
            self.buf[idx + 2] = color[2]
        else:
            ia = 1.0 - a
            self.buf[idx] = self.buf[idx] * ia + color[0] * a
            self.buf[idx + 1] = self.buf[idx + 1] * ia + color[1] * a
            self.buf[idx + 2] = self.buf[idx + 2] * ia + color[2] * a


def _clip_alpha(clip, x, y):
    """Coverage of an optional elliptical clip region at point (x, y)."""
    if clip is None:
        return 1.0
    cx, cy, rx, ry, rot = clip
    dx = x - cx
    dy = y - cy
    if rot:
        c = math.cos(rot)
        s = math.sin(rot)
        dx, dy = dx * c + dy * s, -dx * s + dy * c
    d = math.sqrt((dx / rx) * (dx / rx) + (dy / ry) * (dy / ry))
    if d <= 0.97:
        return 1.0
    if d >= 1.03:
        return 0.0
    return (1.03 - d) / 0.06


def ellipse(cv, cx, cy, rx, ry, color, rot=0.0, alpha=1.0, feather=1.4,
            clip=None, fade=0.0):
    """Filled ellipse. fade>0 makes alpha fall off towards the rim
    (soft glow / blush); otherwise a hard shape with an anti-aliased edge."""
    c = math.cos(rot)
    s = math.sin(rot)
    ex = abs(rx * c) + abs(ry * s)
    ey = abs(rx * s) + abs(ry * c)
    x0 = max(0, int(cx - ex - 2))
    x1 = min(cv.w - 1, int(cx + ex + 2))
    y0 = max(0, int(cy - ey - 2))
    y1 = min(cv.h - 1, int(cy + ey + 2))
    minr = min(rx, ry)
    for py in range(y0, y1 + 1):
        fy = py + 0.5
        row = py * cv.w * 3
        for px in range(x0, x1 + 1):
            fx = px + 0.5
            dx = fx - cx
            dy = fy - cy
            if rot:
                dx, dy = dx * c + dy * s, -dx * s + dy * c
            d = math.sqrt((dx / rx) * (dx / rx) + (dy / ry) * (dy / ry))
            if fade:
                a = alpha * max(0.0, 1.0 - d) ** fade
                if d >= 1.0:
                    continue
            else:
                sd = (d - 1.0) * minr
                if sd <= -feather:
                    a = alpha
                elif sd >= feather:
                    continue
                else:
                    a = alpha * (0.5 - sd / (2.0 * feather))
            ca = _clip_alpha(clip, fx, fy)
            if ca > 0.0:
                cv.blend(row + px * 3, color, a * ca)


def capsule(cv, x1, y1, x2, y2, r, color, alpha=1.0, feather=1.2, clip=None):
    """Thick line segment with round caps (legs, mouth, grass blades)."""
    x0 = max(0, int(min(x1, x2) - r - 2))
    xa = min(cv.w - 1, int(max(x1, x2) + r + 2))
    y0 = max(0, int(min(y1, y2) - r - 2))
    ya = min(cv.h - 1, int(max(y1, y2) + r + 2))
    vx = x2 - x1
    vy = y2 - y1
    vv = vx * vx + vy * vy or 1.0
    for py in range(y0, ya + 1):
        fy = py + 0.5
        row = py * cv.w * 3
        for px in range(x0, xa + 1):
            fx = px + 0.5
            t = ((fx - x1) * vx + (fy - y1) * vy) / vv
            t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
            dx = fx - (x1 + t * vx)
            dy = fy - (y1 + t * vy)
            sd = math.sqrt(dx * dx + dy * dy) - r
            if sd <= -feather:
                a = alpha
            elif sd >= feather:
                continue
            else:
                a = alpha * (0.5 - sd / (2.0 * feather))
            ca = _clip_alpha(clip, fx, fy)
            if ca > 0.0:
                cv.blend(row + px * 3, color, a * ca)


def polygon(cv, pts, color, alpha=1.0, feather=1.2, clip=None):
    """Filled polygon with an anti-aliased edge (nose, tongue)."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = max(0, int(min(xs) - 3))
    x1 = min(cv.w - 1, int(max(xs) + 3))
    y0 = max(0, int(min(ys) - 3))
    y1 = min(cv.h - 1, int(max(ys) + 3))
    edges = []
    for i in range(len(pts)):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % len(pts)]
        edges.append((ax, ay, bx, by))
    for py in range(y0, y1 + 1):
        fy = py + 0.5
        row = py * cv.w * 3
        for px in range(x0, x1 + 1):
            fx = px + 0.5
            inside = False
            best = 1e18
            for ax, ay, bx, by in edges:
                vx = bx - ax
                vy = by - ay
                vv = vx * vx + vy * vy or 1.0
                t = ((fx - ax) * vx + (fy - ay) * vy) / vv
                t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
                dx = fx - (ax + t * vx)
                dy = fy - (ay + t * vy)
                d2 = dx * dx + dy * dy
                if d2 < best:
                    best = d2
                if (ay > fy) != (by > fy):
                    xin = ax + (fy - ay) * vx / vy
                    if fx < xin:
                        inside = not inside
            sd = math.sqrt(best)
            if inside:
                sd = -sd
            if sd <= -feather:
                a = alpha
            elif sd >= feather:
                continue
            else:
                a = alpha * (0.5 - sd / (2.0 * feather))
            ca = _clip_alpha(clip, fx, fy)
            if ca > 0.0:
                cv.blend(row + px * 3, color, a * ca)


def heart(cv, cx, cy, size, color, alpha=1.0, clip=None):
    """A plump heart, from its implicit curve (collar tag, floating hearts)."""
    r = size
    x0 = max(0, int(cx - r * 1.25 - 2))
    x1 = min(cv.w - 1, int(cx + r * 1.25 + 2))
    y0 = max(0, int(cy - r * 1.25 - 2))
    y1 = min(cv.h - 1, int(cy + r * 1.35 + 2))
    for py in range(y0, y1 + 1):
        fy = py + 0.5
        row = py * cv.w * 3
        for px in range(x0, x1 + 1):
            fx = px + 0.5
            # heart in unit space, y up
            hx = (fx - cx) / r
            hy = -(fy - cy) / r + 0.28
            v = (hx * hx + hy * hy - 1.0) ** 3 - hx * hx * hy ** 3
            if v < -0.02:
                a = alpha
            elif v > 0.06:
                continue
            else:
                a = alpha * (0.06 - v) / 0.08
            ca = _clip_alpha(clip, fx, fy)
            if ca > 0.0:
                cv.blend(row + px * 3, color, a * ca)


# ---------------------------------------------------------------- colours

CREAM = (255, 243, 220)
GOLD = (242, 178, 99)
GOLD_DARK = (222, 144, 62)
EAR_BROWN = (166, 95, 46)
EAR_INNER = (216, 150, 105)
MUZZLE = (255, 248, 232)
PINK = (255, 143, 163)
PINK_DEEP = (232, 102, 128)
NOSE = (122, 56, 44)
DARK = (43, 26, 18)
TEAL = (64, 166, 160)
MINT = (178, 230, 184)


# ---------------------------------------------------------------- scene

def background(cv):
    top = (255, 247, 231)
    mid = (255, 233, 205)
    bot = (255, 214, 178)
    for py in range(cv.h):
        t = py / (cv.h - 1)
        if t < 0.55:
            k = t / 0.55
            col = tuple(top[i] + (mid[i] - top[i]) * k for i in range(3))
        else:
            k = (t - 0.55) / 0.45
            col = tuple(mid[i] + (bot[i] - mid[i]) * k for i in range(3))
        base = py * cv.w * 3
        for px in range(cv.w):
            idx = base + px * 3
            cv.buf[idx] = col[0]
            cv.buf[idx + 1] = col[1]
            cv.buf[idx + 2] = col[2]
    # soft glow behind the puppy
    ellipse(cv, 400, 330, 305, 305, (255, 255, 246), alpha=0.55, fade=1.6)
    # polka dots, fixed places
    dots = [(92, 210, 13), (706, 300, 11), (130, 420, 9), (668, 470, 13),
            (70, 90, 8), (730, 70, 9), (210, 84, 7), (596, 96, 8)]
    for x, y, r in dots:
        ellipse(cv, x, y, r, r, (255, 255, 255), alpha=0.5, fade=1.2)
    # meadow the puppy sits on
    ellipse(cv, 400, 880, 470, 190, MINT, alpha=1.0, feather=2.0)
    ellipse(cv, 400, 862, 470, 190, (199, 240, 198), alpha=0.8, feather=2.0)


def flowers(cv):
    spots = [(96, 726, 11), (168, 758, 9), (636, 742, 10), (706, 712, 9),
             (262, 772, 8), (540, 776, 8), (60, 668, 8), (742, 640, 8)]
    petal_cols = [(255, 183, 197), (255, 255, 255), (255, 183, 197),
                  (255, 255, 255), (255, 214, 165), (255, 214, 165),
                  (255, 255, 255), (255, 183, 197)]
    for (x, y, r), pc in zip(spots, petal_cols):
        for k in range(5):
            a = k * 2.0 * math.pi / 5.0 - math.pi / 2.0
            ellipse(cv, x + r * 0.95 * math.cos(a), y + r * 0.95 * math.sin(a),
                    r * 0.62, r * 0.62, pc, alpha=0.95)
        ellipse(cv, x, y, r * 0.45, r * 0.45, (255, 205, 66), alpha=1.0)
    blades = [(120, 742, 112, 716), (210, 756, 204, 728), (588, 758, 596, 730),
              (676, 744, 684, 718), (330, 782, 324, 756), (470, 784, 478, 758)]
    for x1, y1, x2, y2 in blades:
        capsule(cv, x1, y1, x2, y2, 3.2, (96, 178, 108), alpha=0.65)


def tail(cv):
    # wagging tail curling out to the puppy's left, drawn as tapering beads
    p0 = (548, 648)
    p1 = (668, 660)
    p2 = (706, 548)
    steps = 18
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        r = 26 - 9 * t
        if t < 0.62:
            col = EAR_BROWN
        elif t < 0.85:
            col = (196, 128, 66)
        else:
            col = GOLD
        ellipse(cv, x, y, r, r, col)
    ellipse(cv, 706, 548, 11, 11, (250, 214, 160))


def body(cv):
    # ground shadow
    ellipse(cv, 400, 706, 238, 34, (120, 70, 30), alpha=0.20, fade=1.4)
    tail(cv)
    # haunches and body
    ellipse(cv, 252, 636, 82, 100, GOLD_DARK, rot=0.18)
    ellipse(cv, 548, 636, 82, 100, GOLD_DARK, rot=-0.18)
    ellipse(cv, 400, 602, 158, 122, GOLD)
    ellipse(cv, 400, 618, 158, 122, (246, 190, 112), alpha=0.55, fade=1.5)
    # cream belly
    ellipse(cv, 400, 640, 104, 86, CREAM,
            clip=(400, 602, 158, 122, 0.0))
    # hind feet with soles turned to the viewer, pink toe beans on them
    for cx, rot in ((208, 0.22), (592, -0.22)):
        ellipse(cv, cx, 706, 64, 32, (250, 205, 145), rot=rot)
        ellipse(cv, cx, 702, 20, 14, PINK, rot=rot, alpha=0.95)
        for dx, dy, rr in ((-34, -12, 8.5), (0, -20, 9.5), (34, -12, 8.5)):
            c = math.cos(rot)
            s = math.sin(rot)
            ellipse(cv, cx + dx * c - dy * s, 706 + dx * s + dy * c,
                    rr, rr * 0.8, PINK, rot=rot, alpha=0.95)
    # front legs and paws
    capsule(cv, 348, 648, 338, 706, 27, GOLD)
    capsule(cv, 452, 648, 462, 706, 27, GOLD)
    ellipse(cv, 332, 716, 50, 25, (250, 205, 145))
    ellipse(cv, 468, 716, 50, 25, (250, 205, 145))
    for bx in (318, 346):
        capsule(cv, bx, 700, bx, 716, 2.6, EAR_BROWN, alpha=0.4)
    for bx in (454, 482):
        capsule(cv, bx, 700, bx, 716, 2.6, EAR_BROWN, alpha=0.4)
    # collar band peeking under the chin
    ellipse(cv, 400, 512, 118, 34, TEAL)
    ellipse(cv, 400, 504, 118, 30, (88, 190, 184),
            clip=(400, 512, 118, 34, 0.0))


def head(cv):
    # floppy ears behind the head
    ellipse(cv, 218, 306, 64, 138, EAR_BROWN, rot=0.30)
    ellipse(cv, 582, 306, 64, 138, EAR_BROWN, rot=-0.30)
    ellipse(cv, 226, 316, 36, 96, EAR_INNER, rot=0.30, alpha=0.85,
            clip=(218, 306, 64, 138, 0.30))
    ellipse(cv, 574, 316, 36, 96, EAR_INNER, rot=-0.30, alpha=0.85,
            clip=(582, 306, 64, 138, -0.30))
    # the big round head
    ellipse(cv, 400, 318, 190, 182, GOLD)
    ellipse(cv, 368, 268, 150, 140, (247, 196, 120), alpha=0.5, fade=1.6,
            clip=(400, 318, 190, 182, 0.0))
    # forehead tuft: three little humps of fur, tips lifted clear of the head
    ellipse(cv, 352, 140, 32, 28, GOLD, rot=-0.35)
    ellipse(cv, 402, 126, 36, 32, GOLD)
    ellipse(cv, 452, 140, 32, 28, GOLD, rot=0.35)
    capsule(cv, 376, 128, 380, 146, 3.0, GOLD_DARK, alpha=0.35)
    capsule(cv, 428, 128, 424, 146, 3.0, GOLD_DARK, alpha=0.35)
    # cream face patch and blaze
    ellipse(cv, 400, 392, 122, 94, CREAM, clip=(400, 318, 190, 182, 0.0))
    ellipse(cv, 400, 238, 36, 56, CREAM, alpha=0.9,
            clip=(400, 318, 190, 182, 0.0))
    # ear flaps falling forward over the cheeks, slim and a shade lighter
    flap = (186, 116, 62)
    ellipse(cv, 234, 338, 40, 100, flap, rot=0.14, alpha=0.98)
    ellipse(cv, 566, 338, 40, 100, flap, rot=-0.14, alpha=0.98)
    ellipse(cv, 238, 344, 22, 72, EAR_INNER, rot=0.14, alpha=0.32,
            clip=(234, 338, 40, 100, 0.14))
    ellipse(cv, 562, 344, 22, 72, EAR_INNER, rot=-0.14, alpha=0.32,
            clip=(566, 338, 40, 100, -0.14))
    # blush cheeks
    ellipse(cv, 272, 398, 36, 21, PINK, alpha=0.55, fade=1.3,
            clip=(400, 318, 190, 182, 0.0))
    ellipse(cv, 528, 398, 36, 21, PINK, alpha=0.55, fade=1.3,
            clip=(400, 318, 190, 182, 0.0))
    # freckles
    for x, y in ((292, 424), (312, 430), (302, 414),
                 (508, 424), (488, 430), (498, 414)):
        ellipse(cv, x, y, 3.2, 3.2, EAR_BROWN, alpha=0.35)


def face(cv):
    # muzzle
    ellipse(cv, 400, 424, 84, 58, MUZZLE)
    ellipse(cv, 400, 436, 84, 58, (255, 255, 250), alpha=0.5, fade=1.5,
            clip=(400, 424, 84, 58, 0.0))
    # tongue first, so the mouth line sits over its root
    polygon(cv, [(388, 446), (434, 446), (432, 494), (420, 508),
                 (402, 508), (390, 494)], PINK_DEEP)
    polygon(cv, [(394, 450), (428, 450), (426, 490), (417, 501),
                 (405, 501), (396, 490)], PINK)
    capsule(cv, 411, 464, 411, 494, 2.4, PINK_DEEP, alpha=0.7)
    # nose: a rounded triangle with a shine spot
    polygon(cv, [(372, 390), (428, 390), (422, 416), (408, 428),
                 (392, 428), (378, 416)], NOSE)
    ellipse(cv, 400, 392, 29, 13, NOSE)
    ellipse(cv, 388, 394, 8, 5, (255, 210, 190), alpha=0.75, rot=-0.4)
    # smiling mouth: two little arcs down from the nose
    arc_l = [(400, 430), (388, 442), (374, 448), (362, 444)]
    arc_r = [(400, 430), (412, 442), (426, 448), (438, 444)]
    for arc in (arc_l, arc_r):
        for i in range(len(arc) - 1):
            capsule(cv, arc[i][0], arc[i][1], arc[i + 1][0], arc[i + 1][1],
                    3.4, DARK, alpha=0.9)
    # the huge eyes
    for cx in (318, 482):
        ellipse(cv, cx, 312, 47, 52, (74, 44, 23))
        ellipse(cv, cx, 318, 40, 45, DARK)
        ellipse(cv, cx, 330, 40, 30, (20, 10, 6), alpha=0.8, fade=1.4,
                clip=(cx, 312, 47, 52, 0.0))
        # sparkles: one big, one small, one tiny
        ellipse(cv, cx - 13, 296, 13, 13, (255, 255, 255))
        ellipse(cv, cx + 14, 330, 6.5, 6.5, (255, 255, 255), alpha=0.95)
        ellipse(cv, cx + 6, 288, 4, 4, (255, 255, 255), alpha=0.9)
        # a soft upper-lid line
        capsule(cv, cx - 34, 272, cx + 34, 272, 4.5, EAR_BROWN, alpha=0.35)
    # eyebrows, raised in delight: two soft little arcs
    brow_l = [(282, 238), (298, 228), (316, 226), (332, 232)]
    brow_r = [(468, 232), (484, 226), (502, 228), (518, 238)]
    for arc in (brow_l, brow_r):
        for i in range(len(arc) - 1):
            capsule(cv, arc[i][0], arc[i][1], arc[i + 1][0], arc[i + 1][1],
                    5.5, EAR_BROWN, alpha=0.45)


def extras(cv):
    # gold heart tag hanging from the collar
    heart(cv, 400, 558, 28, (255, 196, 64))
    ellipse(cv, 390, 546, 6.5, 4.2, (255, 240, 190), alpha=0.9, rot=-0.5)
    # floating hearts around the head
    heart(cv, 118, 128, 24, PINK, alpha=0.9)
    heart(cv, 684, 116, 19, PINK, alpha=0.85)
    heart(cv, 664, 216, 13, PINK_DEEP, alpha=0.8)
    heart(cv, 140, 238, 12, PINK_DEEP, alpha=0.75)
    ellipse(cv, 110, 118, 5, 3.4, (255, 255, 255), alpha=0.85, rot=-0.5)
    ellipse(cv, 678, 107, 4, 2.8, (255, 255, 255), alpha=0.85, rot=-0.5)


def draw():
    cv = Canvas(W, H)
    background(cv)
    body(cv)
    head(cv)
    face(cv)
    extras(cv)
    flowers(cv)
    return cv


# ---------------------------------------------------------------- png out

def to_png(cv):
    raw = bytearray()
    buf = cv.buf
    for py in range(cv.h):
        raw.append(1)  # filter: Sub
        base = py * cv.w * 3
        prev = (0, 0, 0)
        for px in range(cv.w):
            idx = base + px * 3
            pxv = (int(round(buf[idx])), int(round(buf[idx + 1])),
                   int(round(buf[idx + 2])))
            raw.append((pxv[0] - prev[0]) & 0xFF)
            raw.append((pxv[1] - prev[1]) & 0xFF)
            raw.append((pxv[2] - prev[2]) & 0xFF)
            prev = pxv
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    data = to_png(draw())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
