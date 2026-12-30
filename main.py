"""The Cat Who Definitely Didn't Touch the Sofa.

Draws one cartoon picture with the Python standard library only (no Pillow:
the grader's pinned image is not promised to have it) and writes it to
/output/entry.png. The scene is rasterised at 2x and box-filtered down to
1024x1024 for smooth edges. Every number below is fixed, so two runs write
the same bytes.
"""

import math
import os
import struct
import zlib

OUT_W = OUT_H = 1024
SS = 2  # supersampling factor
W, H = OUT_W * SS, OUT_H * SS
buf = bytearray(W * H * 3)

# ---------------------------------------------------------------- palette
INK = (52, 34, 30)
WALL = (238, 222, 190)
WALL_STRIPE = (228, 209, 174)
BASEBOARD = (250, 245, 234)
FLOOR = (178, 122, 78)
FLOOR_DARK = (150, 98, 60)
SOFA = (52, 128, 140)
SOFA_LIGHT = (78, 158, 168)
SOFA_DARK = (34, 92, 104)
SOFA_DENT = (30, 82, 94)
STUFFING = (255, 253, 246)
STUFFING_SHADE = (222, 220, 212)
CAT = (236, 142, 58)
CAT_STRIPE = (196, 98, 34)
CAT_CREAM = (252, 230, 196)
EYE = (40, 30, 28)
IRIS = (150, 190, 80)
PINK = (240, 140, 150)
BLUSH = (246, 160, 150)
PILLOW = (236, 186, 60)
PILLOW_DARK = (200, 148, 40)
GOLD = (250, 214, 80)
WOOD = (110, 70, 44)


# ---------------------------------------------------------------- raster
def fill_poly(pts, col, alpha=1.0):
    """Even-odd scanline fill of a polygon given in 1024-space coordinates."""
    P = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in P]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(H - 1, int(math.ceil(max(ys))))
    edges = []
    n = len(P)
    for i in range(n):
        xa, ya = P[i]
        xb, yb = P[i - 1]
        if ya == yb:
            continue
        if ya > yb:
            xa, ya, xb, yb = xb, yb, xa, ya
        edges.append((ya, yb, xa, (xb - xa) / (yb - ya)))
    cb = bytes(col)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = sorted(xa + (yc - ya) * k for ya, yb, xa, k in edges if ya <= yc < yb)
        row = y * W * 3
        for i in range(0, len(xs) - 1, 2):
            a = max(0, int(math.ceil(xs[i] - 0.5)))
            b = min(W - 1, int(math.floor(xs[i + 1] - 0.5)))
            if b < a:
                continue
            s, e = row + a * 3, row + (b + 1) * 3
            if alpha >= 1.0:
                buf[s:e] = cb * (b - a + 1)
            else:
                seg = buf[s:e]
                tgt = cb * (b - a + 1)
                buf[s:e] = bytes(int(v + (t - v) * alpha + 0.5) for v, t in zip(seg, tgt))


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=72, a0=0.0, a1=2 * math.pi):
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        t = a0 + (a1 - a0) * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


def ellipse(cx, cy, rx, ry, col, rot=0.0, outline=0, alpha=1.0):
    if outline:
        fill_poly(ellipse_pts(cx, cy, rx + outline, ry + outline, rot), INK)
    fill_poly(ellipse_pts(cx, cy, rx, ry, rot), col, alpha)


def stroke(pts, width, col, closed=False):
    """Thick polyline with round joins and caps."""
    r = width / 2.0
    seq = list(pts) + ([pts[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * r, dx / ln * r
        fill_poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col)
    k = max(8, int(r * SS))
    for x, y in seq:
        fill_poly(ellipse_pts(x, y, r, r, n=k), col)


def shape(pts, col, outline=6):
    fill_poly(pts, col)
    if outline:
        stroke(pts, outline, INK, closed=True)


def rrect_pts(x0, y0, x1, y1, r, n=10):
    pts = []
    for cx, cy, a in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0.0),
                      (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for i in range(n + 1):
            t = a + (math.pi / 2) * i / n
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


# ---------------------------------------------------------------- props
def claw_marks(x, y, length, angle, count, gap, width=9):
    """Parallel torn slashes: a dark gash with stuffing bulging out of it."""
    dx, dy = math.cos(angle), math.sin(angle)
    px, py = -dy, dx
    for i in range(count):
        ox, oy = x + px * gap * i, y + py * gap * i
        a = (ox, oy)
        b = (ox + dx * length, oy + dy * length)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        gash = [a, (mid[0] + px * width, mid[1] + py * width), b, (mid[0] - px * width * 0.6, mid[1] - py * width * 0.6)]
        fill_poly(gash, INK)
        inner = [((a[0] * 3 + b[0]) / 4, (a[1] * 3 + b[1]) / 4),
                 (mid[0] + px * width * 0.55, mid[1] + py * width * 0.55),
                 ((a[0] + b[0] * 3) / 4, (a[1] + b[1] * 3) / 4),
                 (mid[0] - px * width * 0.25, mid[1] - py * width * 0.25)]
        fill_poly(inner, STUFFING)


def fluff(cx, cy, r, col=STUFFING, shade=STUFFING_SHADE):
    """A cloud of stuffing: overlapping puffs with an ink rim."""
    puffs = [(0, 0, 1.0), (-0.8, 0.2, 0.7), (0.8, 0.15, 0.75), (-0.3, -0.6, 0.65), (0.45, -0.55, 0.6)]
    for dx, dy, s in puffs:
        ellipse(cx + dx * r, cy + dy * r, r * s + 3, r * s * 0.85 + 3, INK)
    for dx, dy, s in puffs:
        ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.85, shade)
    for dx, dy, s in puffs:
        ellipse(cx + dx * r - r * 0.12, cy + dy * r - r * 0.12, r * s * 0.8, r * s * 0.65, col)


def fur_tuft(cx, cy, size, rot=0.0):
    """Orange tuft of cat hair: a fan of tapered wisps, inked so it reads small."""
    size *= 1.6
    wisps = []
    for i in range(7):
        a = rot - 0.9 + i * 0.3
        reach = size * (1.0 if i % 2 else 0.78)
        tip = (cx + math.cos(a) * reach, cy + math.sin(a) * reach)
        side = (math.cos(a + math.pi / 2) * size * 0.16, math.sin(a + math.pi / 2) * size * 0.16)
        wisps.append(([(cx + side[0], cy + side[1]), tip, (cx - side[0], cy - side[1])], i))
    for pts, _ in wisps:
        stroke(pts, 4, INK, closed=True)
    for pts, i in wisps:
        fill_poly(pts, CAT_STRIPE if i % 2 else CAT)
    ellipse(cx, cy, size * 0.2, size * 0.2, CAT_STRIPE)


# ---------------------------------------------------------------- scene
def room():
    fill_poly([(0, 0), (OUT_W, 0), (OUT_W, 700), (0, 700)], WALL)
    for x in range(0, OUT_W, 72):
        fill_poly([(x, 0), (x + 30, 0), (x + 30, 700), (x, 700)], WALL_STRIPE)
    fill_poly([(0, 700), (OUT_W, 700), (OUT_W, OUT_H), (0, OUT_H)], FLOOR)
    for i, y in enumerate(range(760, OUT_H, 66)):
        stroke([(0, y), (OUT_W, y)], 4, FLOOR_DARK)
        for x in range(-200 + (i % 2) * 170, OUT_W, 340):
            stroke([(x, y), (x, y + 66)], 4, FLOOR_DARK)
    fill_poly([(0, 682), (OUT_W, 682), (OUT_W, 712), (0, 712)], BASEBOARD)
    stroke([(0, 712), (OUT_W, 712)], 5, INK)
    stroke([(0, 682), (OUT_W, 682)], 3, WALL_STRIPE)
    # a picture frame knocked crooked during the incident
    cx, cy, rot = 330, 170, 0.16
    def rot_pts(pts):
        c, s = math.cos(rot), math.sin(rot)
        return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]
    shape(rot_pts([(230, 90), (430, 90), (430, 250), (230, 250)]), WOOD)
    fill_poly(rot_pts([(250, 110), (410, 110), (410, 230), (250, 230)]), (196, 226, 236))
    fill_poly(rot_pts([(250, 190), (410, 190), (410, 230), (250, 230)]), (120, 180, 110))
    ellipse(*rot_pts([(375, 140)])[0], 18, 18, (255, 236, 150))
    stroke([(330, 40), rot_pts([(300, 90)])[0]], 3, INK)
    stroke([(330, 40), rot_pts([(360, 90)])[0]], 3, INK)


def sofa():
    ellipse(345, 765, 330, 34, INK, alpha=0.22)
    # legs
    for x in (120, 560):
        shape([(x, 715), (x + 24, 715), (x + 20, 765), (x + 4, 765)], WOOD, 5)
    # back
    shape(rrect_pts(80, 300, 610, 560, 40), SOFA)
    # back cushions
    shape(rrect_pts(112, 330, 345, 540, 34), SOFA_LIGHT)
    shape(rrect_pts(345, 330, 578, 540, 34), SOFA_LIGHT)
    # seat base front panel
    shape([(96, 600), (594, 600), (594, 722), (96, 722)], SOFA_DARK)
    # seat cushions: top face then front lip
    shape([(118, 520), (346, 520), (346, 640), (104, 640)], SOFA_LIGHT)
    shape([(346, 520), (572, 520), (586, 640), (346, 640)], SOFA_LIGHT)
    shape([(104, 640), (346, 640), (346, 682), (104, 682)], SOFA)
    shape([(346, 640), (586, 640), (586, 682), (346, 682)], SOFA)
    # armrests
    for x0, x1 in ((36, 140), (552, 656)):
        shape(rrect_pts(x0, 440, x1, 728, 46), SOFA)
        ellipse((x0 + x1) / 2, 470, (x1 - x0) / 2 - 10, 26, SOFA_LIGHT)


def evidence_on_sofa():
    # cat-shaped dent pressed into the left seat cushion: curled body, head, two ears
    ellipse(240, 600, 92, 30, SOFA_DENT)
    ellipse(168, 578, 34, 28, SOFA_DENT)
    fill_poly([(142, 566), (146, 534), (164, 556)], SOFA_DENT)
    fill_poly([(172, 552), (190, 530), (194, 562)], SOFA_DENT)
    stroke(bezier((330, 604), (352, 590), (346, 560), (320, 560)), 14, SOFA_DENT)
    stroke(ellipse_pts(240, 600, 94, 32, n=40)[22:40], 3, SOFA_LIGHT)
    # shredded right armrest: the side facing the cat
    claw_marks(566, 500, 120, 1.25, 4, 18)
    claw_marks(574, 620, 90, 1.35, 3, 18)
    # scratched back cushion and seat
    claw_marks(470, 360, 110, 1.15, 3, 20)
    claw_marks(420, 548, 70, 0.4, 3, 16, width=7)
    # stuffing escaping from the wounds
    fluff(620, 520, 22)
    fluff(600, 690, 16)
    fluff(520, 420, 14)
    # the throw pillow still on the sofa, torn open
    shape([(150, 430), (290, 410), (300, 530), (160, 540)], PILLOW)
    claw_marks(190, 440, 80, 1.2, 3, 16, width=7)
    # cat hair all over the seat
    for x, y, s, r in ((150, 625, 18, 0.2), (300, 560, 16, 1.8), (395, 600, 20, 3.3), (455, 628, 16, 0.9),
                       (510, 560, 18, 2.5), (240, 512, 14, 4.2), (88, 520, 16, 1.2), (620, 452, 14, 5.0)):
        fur_tuft(x, y, s, r)


def toppled_pillow():
    cx, cy, rot = 560, 860, -0.45
    c, s = math.cos(rot), math.sin(rot)
    def tp(x, y):
        return (cx + x * c - y * s, cy + x * s + y * c)
    ellipse(cx + 10, cy + 70, 120, 20, INK, alpha=0.22)
    shape([tp(-95, -70), tp(0, -60), tp(95, -72), tp(85, 0), tp(98, 70), tp(0, 62), tp(-92, 72), tp(-84, 0)], PILLOW)
    fill_poly([tp(-60, -40), tp(60, -42), tp(56, 40), tp(-58, 42)], PILLOW_DARK)
    fill_poly([tp(-48, -30), tp(48, -32), tp(44, 30), tp(-46, 32)], PILLOW)
    claw_marks(*tp(-30, -50), 90, rot + 1.2, 3, 16, width=8)
    fluff(*tp(70, -60), 24)
    fur_tuft(*tp(-70, 40), 18, 2.0)


def floor_fur():
    for x, y, s, r in ((330, 800, 18, 0.5), (420, 950, 22, 2.2), (240, 900, 16, 4.0), (690, 940, 18, 1.4),
                       (120, 820, 14, 3.1), (470, 780, 15, 5.5), (960, 980, 16, 2.7), (60, 960, 18, 0.1)):
        fur_tuft(x, y, s, r)
    fluff(380, 870, 20)
    fluff(200, 790, 15)
    fluff(660, 990, 18)


def cat():
    cx = 820
    ellipse(cx, 942, 150, 24, INK, alpha=0.25)
    # tail curled around the front
    tail = bezier((930, 900), (1010, 880), (990, 760), (940, 720), 30)
    stroke(tail, 52, INK)
    stroke(tail, 40, CAT)
    for i in (6, 14, 22):
        stroke(tail[i:i + 3], 40, CAT_STRIPE)
    # body
    ellipse(cx, 790, 128, 160, CAT, outline=6)
    ellipse(cx, 800, 74, 118, CAT_CREAM)
    for dy in (-60, -10, 40):
        stroke([(cx - 124, 790 + dy), (cx - 96, 800 + dy)], 14, CAT_STRIPE)
        stroke([(cx + 124, 790 + dy), (cx + 96, 800 + dy)], 14, CAT_STRIPE)
    # front paws together, very proper
    for px in (cx - 40, cx + 40):
        ellipse(px, 930, 38, 24, CAT_CREAM, outline=5)
        for t in (-12, 0, 12):
            stroke([(px + t, 916), (px + t, 928)], 3, INK)
    # one claw still out, holding a teal thread from the sofa
    stroke(bezier((cx - 72, 932), (cx - 110, 920), (cx - 130, 960), (cx - 170, 950), 16), 5, SOFA)
    fill_poly([(cx - 66, 926), (cx - 80, 934), (cx - 66, 938)], STUFFING)
    # head
    hx, hy = cx, 560
    shape([(hx - 120, 540), (hx - 108, 420), (hx - 40, 482)], CAT)
    shape([(hx + 120, 540), (hx + 108, 420), (hx + 40, 482)], CAT)
    fill_poly([(hx - 104, 520), (hx - 100, 448), (hx - 58, 490)], PINK)
    fill_poly([(hx + 104, 520), (hx + 100, 448), (hx + 58, 490)], PINK)
    ellipse(hx, hy, 128, 112, CAT, outline=6)
    for dx in (-26, 0, 26):
        stroke([(hx + dx, 452), (hx + dx * 0.7, 488)], 12, CAT_STRIPE)
    ellipse(hx, hy + 52, 62, 44, CAT_CREAM)
    # huge innocent eyes, glancing up and away from the evidence
    for ex in (hx - 50, hx + 50):
        ellipse(ex, hy - 6, 40, 46, INK)
        ellipse(ex, hy - 6, 35, 41, IRIS)
        ellipse(ex + 9, hy - 18, 27, 31, EYE)
        ellipse(ex + 17, hy - 31, 11, 12, (255, 255, 255))
        ellipse(ex - 1, hy - 2, 5, 5, (255, 255, 255))
    # a wisp of sofa stuffing still caught on the ear nearest the sofa
    fluff(hx - 104, 440, 13)
    # worried, raised brows
    stroke([(hx - 82, hy - 70), (hx - 30, hy - 82)], 6, INK)
    stroke([(hx + 82, hy - 70), (hx + 30, hy - 82)], 6, INK)
    ellipse(hx - 88, hy + 38, 20, 12, BLUSH)
    ellipse(hx + 88, hy + 38, 20, 12, BLUSH)
    # nose and tiny smug-but-sweet mouth
    shape([(hx - 12, hy + 32), (hx + 12, hy + 32), (hx, hy + 46)], PINK, 4)
    stroke(bezier((hx, hy + 46), (hx, hy + 60), (hx - 18, hy + 64), (hx - 24, hy + 54), 12), 4, INK)
    stroke(bezier((hx, hy + 46), (hx, hy + 60), (hx + 18, hy + 64), (hx + 24, hy + 54), 12), 4, INK)
    # whiskers
    for dy, sl in ((44, -0.08), (56, 0.04), (68, 0.16)):
        stroke([(hx - 56, hy + dy), (hx - 170, hy + dy + 170 * sl)], 3, INK)
        stroke([(hx + 56, hy + dy), (hx + 170, hy + dy + 170 * sl)], 3, INK)
    # halo
    ring_o = ellipse_pts(hx, 400, 92, 22, n=80)
    stroke(ring_o, 12, INK, closed=True)
    stroke(ring_o, 7, GOLD, closed=True)


def sparkle_air():
    for x, y, s, r in ((700, 380, 14, 1.0), (640, 300, 12, 3.0), (760, 250, 10, 4.6), (560, 260, 12, 2.0)):
        fur_tuft(x, y, s, r)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(OUT_W * OUT_H * 3)
    rw = W * 3
    for y in range(OUT_H):
        r0 = buf[(2 * y) * rw:(2 * y + 1) * rw]
        r1 = buf[(2 * y + 1) * rw:(2 * y + 2) * rw]
        o = y * OUT_W * 3
        for c in range(3):
            out[o + c:o + OUT_W * 3:3] = bytes(
                (a + b + d + e + 2) >> 2 for a, b, d, e in zip(r0[c::6], r0[c + 3::6], r1[c::6], r1[c + 3::6]))
    return out


def png(pixels, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    room()
    sofa()
    evidence_on_sofa()
    floor_fur()
    toppled_pillow()
    cat()
    sparkle_air()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png(downsample(), OUT_W, OUT_H))


if __name__ == "__main__":
    main()
