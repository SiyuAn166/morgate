#!/usr/bin/env python3
"""Paint the Morgate FIRST ROOM art set with PIL + numpy.

One fixed hand-placed room, 2:1 isometric (64x32 diamonds, tile edges at
26.6 degrees to the horizontal, camera looking down at 30 degrees so
sin(30) = 1/2 gives exactly the 2:1 ratio). Every texture is a plain PNG
file referenced by room.tscn, so a better texture can be dropped in later
by replacing the file without touching the scene or the scripts.

Style: dark gothic dungeon, cracked worn stone, grime, warm torchlight
against cold darkness. Detailed first; if a texture does not land in the
screenshot, simplify it under the same filename.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art")


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def rng(seed):
    return random.Random(seed)


def add_noise(img, amount=10, seed=0):
    a = np.asarray(img).astype(np.int16)
    r = np.random.RandomState(seed)
    noise = r.randint(-amount, amount + 1, size=a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + noise, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def soft(img, radius=1):
    return img.filter(ImageFilter.GaussianBlur(radius))


def diamond_pts(cx, cy, hw, hh, bleed=1):
    return [(cx, cy - hh - bleed), (cx + hw + bleed, cy),
            (cx, cy + hh + bleed), (cx - hw - bleed, cy)]


def crack(d, r, pts, color=(12, 10, 8, 255), width=1):
    path = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        segs = r.randint(2, 4)
        for i in range(1, segs):
            t = i / segs
            x = a[0] + (b[0] - a[0]) * t + r.randint(-3, 3)
            y = a[1] + (b[1] - a[1]) * t + r.randint(-3, 3)
            path.append((x, y))
        path.append(b)
    d.line(path, fill=color, width=width, joint="curve")


def grime(d, r, cx, cy, rx, ry, color=(16, 14, 11, 90), n=3):
    for _ in range(n):
        x = cx + r.randint(-rx, rx)
        y = cy + r.randint(-ry, ry)
        w = r.randint(3, rx)
        h = r.randint(2, max(2, ry // 2))
        d.ellipse([x - w, y - h, x + w, y + h], fill=color)


# ------------------------------------------------------------------- floor

FLOOR_BASES = [(46, 41, 34), (42, 38, 32), (49, 44, 37), (40, 37, 32)]


def paint_floor(idx, seed):
    r = rng(seed)
    img = canvas(64, 32)
    d = ImageDraw.Draw(img)
    base = FLOOR_BASES[idx]
    d.polygon(diamond_pts(32, 16, 31, 15), fill=base + (255,))
    # bevel: lighter north edges, darker south edges
    d.line([(32, 0), (63, 15)], fill=(88, 80, 66, 255), width=1)
    d.line([(32, 0), (1, 15)], fill=(82, 74, 62, 255), width=1)
    d.line([(63, 15), (32, 31)], fill=(20, 17, 14, 255), width=1)
    d.line([(1, 15), (32, 31)], fill=(24, 21, 17, 255), width=1)
    # slab seams: each diamond is 2-3 worn stones
    if idx % 2 == 0:
        d.line([(32, 5), (52, 15)], fill=(26, 23, 19, 255), width=1)
        d.line([(32, 5), (12, 15)], fill=(26, 23, 19, 255), width=1)
        d.line([(20, 11), (44, 23)], fill=(30, 26, 21, 255), width=1)
    else:
        d.line([(20, 11), (44, 21)], fill=(26, 23, 19, 255), width=1)
        d.line([(44, 11), (20, 21)], fill=(30, 26, 21, 255), width=1)
    # cracks, pebbles, grime, wear per variant
    if idx == 0:
        crack(d, r, [(18, 12), (30, 18), (26, 26)])
        crack(d, r, [(44, 10), (50, 18)])
        grime(d, r, 40, 20, 10, 4)
    elif idx == 1:
        crack(d, r, [(40, 8), (34, 16), (42, 24)])
        for _ in range(5):
            x, y = r.randint(14, 50), r.randint(8, 24)
            d.ellipse([x, y, x + 2, y + 1], fill=(24, 21, 17, 255))
        grime(d, r, 22, 14, 8, 4)
    elif idx == 2:
        crack(d, r, [(14, 14), (28, 12), (40, 18), (48, 14)], width=2)
        crack(d, r, [(30, 20), (36, 26)])
        d.polygon(diamond_pts(32, 16, 12, 6), fill=(58, 52, 44, 255))
        grime(d, r, 44, 12, 8, 3)
    else:
        d.polygon(diamond_pts(14, 20, 7, 3), fill=(34, 40, 26, 255))
        d.polygon(diamond_pts(50, 12, 6, 3), fill=(36, 42, 28, 255))
        crack(d, r, [(46, 12), (54, 18)])
        crack(d, r, [(16, 10), (22, 18)])
    return add_noise(img, 9, seed)


def paint_seal(seed):
    img = paint_floor(1, seed)
    d = ImageDraw.Draw(img)
    # warm glow under the rune ring
    glow = canvas(64, 32)
    dg = ImageDraw.Draw(glow)
    dg.polygon(diamond_pts(32, 16, 20, 10), fill=(255, 170, 60, 110))
    img = Image.alpha_composite(img, soft(glow, 2))
    d = ImageDraw.Draw(img)
    # concentric diamond rune rings, gold outside, pale teal inside
    d.line([(32, 6), (52, 16), (32, 26), (12, 16), (32, 6)],
           fill=(216, 164, 60, 255), width=2, joint="curve")
    d.line([(32, 10), (46, 16), (32, 22), (18, 16), (32, 10)],
           fill=(120, 220, 200, 255), width=1, joint="curve")
    # rune ticks on the outer ring
    for (x, y) in [(32, 6), (52, 16), (32, 26), (12, 16),
                   (42, 11), (42, 21), (22, 21), (22, 11)]:
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(255, 220, 140, 255))
    d.ellipse([30, 14, 34, 18], fill=(255, 232, 160, 255))
    return add_noise(img, 6, seed + 3)


def paint_rock(seed):
    r = rng(seed)
    img = canvas(64, 32)
    d = ImageDraw.Draw(img)
    d.polygon(diamond_pts(32, 16, 31, 15), fill=(22, 19, 16, 255))
    d.line([(32, 0), (63, 15)], fill=(36, 32, 27, 255), width=1)
    d.line([(32, 0), (1, 15)], fill=(32, 28, 24, 255), width=1)
    d.line([(63, 15), (32, 31)], fill=(12, 10, 8, 255), width=1)
    d.line([(1, 15), (32, 31)], fill=(14, 12, 10, 255), width=1)
    crack(d, r, [(16, 12), (28, 16), (24, 24)])
    crack(d, r, [(44, 10), (50, 18)])
    for _ in range(4):
        x, y = r.randint(14, 50), r.randint(8, 24)
        d.ellipse([x, y, x + 2, y + 1], fill=(16, 14, 11, 255))
    return add_noise(img, 7, seed)


# ------------------------------------------------------------------- walls
# Tall wall sprite, 64x112. Layout: top diamond y 0..31, front faces from
# the diamond's lower edges down to the footprint bottom edge y 111.
# The footprint diamond at floor level is y 80..111; the sprite is placed
# with offset (0,-39) so the footprint bottom vertex lands on the tile's
# diamond bottom vertex.

def _wall_base(img, top, left_face, right_face):
    d = ImageDraw.Draw(img)
    d.polygon([(32, 0), (63, 15), (32, 31), (0, 15)], fill=top + (255,))
    d.polygon([(0, 15), (32, 31), (32, 111), (0, 95)], fill=left_face + (255,))
    d.polygon([(32, 31), (63, 15), (63, 95), (32, 111)], fill=right_face + (255,))
    # lit top edges of the faces
    d.line([(1, 15), (32, 31)], fill=(96, 86, 68, 255), width=1)
    d.line([(32, 31), (62, 15)], fill=(104, 94, 74, 255), width=1)
    # center corner shadow
    d.line([(32, 31), (32, 111)], fill=(16, 13, 10, 255), width=2)
    return d


def _brick_courses(d, light):
    # horizontal courses following the face slope, plus staggered joints
    for y in (47, 63, 79, 95):
        d.line([(2, y - 8), (30, y + 8)], fill=(26, 22, 17, 255), width=1)
        d.line([(34, y + 8), (61, y - 8)], fill=(34, 28, 22, 255), width=1)
    for x, y0 in ((10, 39), (22, 47), (16, 71), (42, 39), (54, 47), (48, 71)):
        d.line([(x, y0), (x, y0 + 14)], fill=(26, 22, 17, 255), width=1)
    # pale stone trim band near the top of each face
    d.line([(2, 33), (30, 47)], fill=(110, 100, 80, 255), width=2)
    d.line([(34, 47), (61, 33)], fill=(118, 108, 86, 255), width=2)


def paint_wall(idx, seed):
    r = rng(seed)
    img = canvas(64, 112)
    top = (58, 52, 44) if idx == 0 else (52, 47, 40)
    d = _wall_base(img, top, (38, 32, 26), (50, 43, 34))
    _brick_courses(d, idx)
    # recessed gothic slit panel on each face
    for (x0, x1, flip) in ((8, 24, False), (40, 56, True)):
        pts = [(x0 + 8, 52), (x1, 56), (x1, 88), (x0 + 8, 92), (x0, 88),
               (x0, 56)] if not flip else [(x0 + 8, 56), (x1, 52), (x1, 88),
                                            (x0 + 8, 92), (x0, 88), (x0, 56)]
        d.polygon(pts, fill=(22, 18, 14, 255))
        d.line(pts + [pts[0]], fill=(88, 78, 60, 255), width=1, joint="curve")
    # top-face detail
    if idx == 0:
        crack(d, r, [(20, 8), (30, 14), (28, 22)])
        crack(d, r, [(44, 10), (50, 16)])
    else:
        crack(d, r, [(16, 12), (28, 16), (40, 12)], width=2)
        d.polygon([(48, 12), (56, 15), (50, 20), (44, 16)], fill=(40, 46, 30, 255))
    # grime at the base
    grime(d, r, 16, 100, 12, 6, color=(12, 10, 8, 110), n=4)
    grime(d, r, 48, 100, 12, 6, color=(12, 10, 8, 110), n=4)
    return add_noise(img, 8, seed + 7)


def paint_window(seed):
    """Tall wall with a narrow pointed-arch window, cold blue light inside."""
    r = rng(seed)
    img = canvas(64, 112)
    d = _wall_base(img, (54, 48, 41), (38, 32, 26), (50, 43, 34))
    _brick_courses(d, 0)
    # window on the LEFT face: pointed arch, stone surround, cold glow.
    # (A window on the right face is hidden: the neighboring wall tile to
    # the east draws over this tile's right face. The left face is the one
    # that stays visible, so the window lives there.)
    # The face's sides are vertical on screen, so the window keeps vertical
    # sides and a pointed top; it is wide and bright so it reads as a
    # cold-lit opening against the warm room.
    wx0, wx1, wy0, wy1 = 6, 26, 40, 98
    d.polygon([(wx0 - 3, wy1), (wx0 - 3, wy0 + 14), (16, wy0 - 8),
               (wx1 + 3, wy0 + 14), (wx1 + 3, wy1)],
              fill=(104, 95, 76, 255))
    # cold light inside the arch, brighter toward the middle
    glow = canvas(64, 112)
    dg = ImageDraw.Draw(glow)
    dg.polygon([(wx0, wy1), (wx0, wy0 + 14), (16, wy0),
                (wx1, wy0 + 14), (wx1, wy1)], fill=(185, 215, 250, 255))
    img = Image.alpha_composite(img, soft(glow, 2))
    d = ImageDraw.Draw(img)
    d.polygon([(wx0, wy1), (wx0, wy0 + 14), (16, wy0),
               (wx1, wy0 + 14), (wx1, wy1)], fill=(110, 145, 185, 255))
    d.polygon([(wx0 + 3, wy1), (wx0 + 3, wy0 + 16), (16, wy0 + 4),
               (wx1 - 3, wy0 + 16), (wx1 - 3, wy1)], fill=(205, 228, 248, 255))
    # mullion bar + sill
    d.line([(16, wy0 + 4), (16, wy1)], fill=(60, 54, 44, 255), width=2)
    d.line([(wx0 + 3, wy0 + 40), (wx1 - 3, wy0 + 40)],
           fill=(60, 54, 44, 255), width=2)
    d.line([(wx0 - 4, wy1), (wx1 + 4, wy1)], fill=(118, 108, 86, 255), width=3)
    grime(d, r, 16, 100, 12, 6, color=(12, 10, 8, 110), n=4)
    return add_noise(img, 8, seed + 7)


def paint_arch(seed):
    """Double-wide gothic arch doorway spanning two wall tiles.
    128x160. Footprint bottom vertex at image (64,144); place with node at
    the bottom vertex of the second tile and offset (0,-64)."""
    r = rng(seed)
    img = canvas(128, 160)
    d = ImageDraw.Draw(img)
    # merged top face: two diamonds
    d.polygon([(64, 0), (127, 31), (64, 63), (0, 31)], fill=(70, 64, 54, 255))
    d.line([(64, 0), (127, 31)], fill=(112, 102, 82, 255), width=1)
    d.line([(64, 0), (1, 31)], fill=(106, 96, 78, 255), width=1)
    # faces: left (0,31)-(64,63)-(64,143)-(0,127); right mirrored
    d.polygon([(0, 31), (64, 63), (64, 143), (0, 127)], fill=(40, 34, 28, 255))
    d.polygon([(64, 63), (127, 31), (127, 127), (64, 143)], fill=(52, 45, 36, 255))
    d.line([(1, 31), (64, 63)], fill=(98, 88, 70, 255), width=1)
    d.line([(64, 63), (126, 31)], fill=(106, 96, 76, 255), width=1)
    d.line([(64, 63), (64, 143)], fill=(16, 13, 10, 255), width=2)
    # trim band
    d.line([(3, 49), (62, 78)], fill=(110, 100, 80, 255), width=2)
    d.line([(66, 78), (124, 49)], fill=(118, 108, 86, 255), width=2)
    # pointed-arch doorway, centered, dark inside with faint cold depth
    # arch outline: springing at y 96, apex at y 44, width 56
    arch = [(36, 143), (36, 96), (50, 62), (64, 44), (78, 62),
            (92, 96), (92, 143)]
    d.polygon(arch, fill=(7, 7, 11, 255))
    # cold depth glow deep inside the doorway
    glow = canvas(128, 160)
    dg = ImageDraw.Draw(glow)
    dg.polygon([(48, 143), (48, 100), (64, 78), (80, 100), (80, 143)],
               fill=(70, 95, 130, 120))
    img = Image.alpha_composite(img, soft(glow, 4))
    d = ImageDraw.Draw(img)
    # voussoir blocks around the arch
    for t in [0.0, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 1.0]:
        # walk along the arch curve: left jamb up, over the apex, down right
        if t < 0.5:
            tt = t * 2
            x = 36 + (64 - 36) * tt
            y = 96 + (44 - 96) * tt * tt
        else:
            tt = (t - 0.5) * 2
            x = 64 + (92 - 64) * tt
            y = 44 + (96 - 44) * tt * tt
        d.line([(x - 3, y + 6), (x + 3, y - 2)], fill=(128, 118, 96, 255), width=2)
    d.line(arch + [arch[0]], fill=(140, 130, 105, 255), width=2, joint="curve")
    # threshold step
    d.line([(30, 143), (98, 143)], fill=(120, 110, 88, 255), width=2)
    # cracks on the top face + grime at the base
    crack(d, r, [(20, 12), (34, 22), (30, 40)])
    crack(d, r, [(100, 16), (90, 28)])
    grime(d, r, 16, 132, 12, 6, color=(12, 10, 8, 110), n=4)
    grime(d, r, 112, 132, 12, 6, color=(12, 10, 8, 110), n=4)
    return add_noise(img, 8, seed + 7)


def paint_low_wall(seed):
    """Low front wall, 64x48: top diamond + 16px faces."""
    r = rng(seed)
    img = canvas(64, 48)
    d = ImageDraw.Draw(img)
    d.polygon([(32, 0), (63, 15), (32, 31), (0, 15)], fill=(56, 50, 42, 255))
    d.polygon([(0, 15), (32, 31), (32, 47), (0, 31)], fill=(36, 31, 25, 255))
    d.polygon([(32, 31), (63, 15), (63, 31), (32, 47)], fill=(48, 41, 33, 255))
    d.line([(1, 15), (32, 31)], fill=(94, 84, 66, 255), width=1)
    d.line([(32, 31), (62, 15)], fill=(102, 92, 72, 255), width=1)
    d.line([(32, 31), (32, 47)], fill=(16, 13, 10, 255), width=2)
    d.line([(2, 23), (30, 39)], fill=(26, 22, 17, 255), width=1)
    d.line([(34, 39), (61, 23)], fill=(34, 28, 22, 255), width=1)
    crack(d, r, [(20, 8), (30, 14), (28, 22)])
    crack(d, r, [(44, 10), (50, 16)])
    return add_noise(img, 8, seed + 7)


def paint_column(seed):
    """Stone column, 64x144: capital diamond on top, fluted shaft, base.
    Footprint bottom vertex at image (32,143); offset (0,-55)."""
    r = rng(seed)
    img = canvas(64, 144)
    d = ImageDraw.Draw(img)
    # capital: top diamond + slab
    d.polygon([(32, 0), (63, 15), (32, 31), (0, 15)], fill=(66, 60, 50, 255))
    d.polygon([(0, 15), (32, 31), (32, 39), (0, 23)], fill=(44, 38, 30, 255))
    d.polygon([(32, 31), (63, 15), (63, 23), (32, 39)], fill=(56, 49, 39, 255))
    # shaft faces
    d.polygon([(6, 23), (32, 36), (32, 127), (6, 114)], fill=(46, 40, 32, 255))
    d.polygon([(32, 36), (58, 23), (58, 114), (32, 127)], fill=(58, 51, 41, 255))
    # fluting lines on both faces
    for x in (14, 22):
        d.line([(x, 27 + (x - 6)), (x, 118 + (x - 6) // 2)],
               fill=(34, 29, 23, 255), width=1)
    for x in (42, 50):
        d.line([(x, 27 + (58 - x)), (x, 118 + (58 - x) // 2)],
               fill=(44, 38, 30, 255), width=1)
    d.line([(32, 36), (32, 127)], fill=(18, 15, 12, 255), width=2)
    # base flare
    d.polygon([(2, 114), (32, 129), (32, 143), (2, 128)], fill=(38, 33, 27, 255))
    d.polygon([(32, 129), (62, 114), (62, 128), (32, 143)], fill=(50, 43, 34, 255))
    d.line([(2, 114), (32, 129)], fill=(100, 90, 70, 255), width=1)
    d.line([(32, 129), (62, 114)], fill=(108, 98, 76, 255), width=1)
    crack(d, r, [(40, 60), (46, 80), (42, 100)])
    grime(d, r, 32, 130, 20, 6, color=(12, 10, 8, 110), n=4)
    return add_noise(img, 8, seed + 7)


# ------------------------------------------------------------------- torch

def paint_torch(frame, seed):
    img = canvas(32, 48)
    d = ImageDraw.Draw(img)
    glow = canvas(32, 48)
    dg = ImageDraw.Draw(glow)
    dg.ellipse([6, 2, 26, 26], fill=(255, 122, 26, 70))
    img = Image.alpha_composite(img, soft(glow, 3))
    d = ImageDraw.Draw(img)
    d.line([(6, 30), (16, 30)], fill=(42, 32, 24, 255), width=2)
    d.polygon([(12, 28), (20, 28), (18, 36), (14, 36)], fill=(42, 32, 24, 255))
    if frame == 0:
        d.ellipse([11, 6, 21, 28], fill=(255, 122, 26, 255))
        d.ellipse([13, 11, 19, 26], fill=(255, 184, 42, 255))
        d.ellipse([14, 17, 18, 25], fill=(255, 232, 154, 255))
    elif frame == 1:
        d.polygon([(10, 4), (19, 8), (21, 26), (13, 28)], fill=(255, 122, 26, 255))
        d.ellipse([13, 9, 19, 26], fill=(255, 184, 42, 255))
        d.ellipse([14, 15, 18, 25], fill=(255, 232, 154, 255))
    else:
        d.polygon([(13, 4), (22, 8), (20, 26), (12, 28)], fill=(255, 122, 26, 255))
        d.ellipse([13, 9, 19, 26], fill=(255, 184, 42, 255))
        d.ellipse([14, 15, 18, 25], fill=(255, 232, 154, 255))
    return add_noise(img, 6, seed)


# ------------------------------------------------------------------- props

BONE = (208, 198, 176, 255)
BONE_DARK = (160, 150, 128, 255)


def paint_bones(seed):
    r = rng(seed)
    img = canvas(48, 32)
    d = ImageDraw.Draw(img)
    # long bones
    for (x0, y0, x1, y1) in [(8, 22, 30, 12), (14, 26, 38, 20), (6, 14, 26, 24)]:
        d.line([(x0, y0), (x1, y1)], fill=BONE, width=3)
        for (bx, by) in ((x0, y0), (x1, y1)):
            d.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=BONE)
    # skull
    d.ellipse([30, 4, 42, 16], fill=BONE)
    d.rectangle([33, 13, 39, 18], fill=BONE)
    d.ellipse([33, 8, 35, 10], fill=(20, 16, 12, 255))
    d.ellipse([37, 8, 39, 10], fill=(20, 16, 12, 255))
    d.line([(35, 15), (37, 15)], fill=(20, 16, 12, 255), width=1)
    # ribs
    for i in range(3):
        d.arc([8 + i * 3, 18 + i, 22 + i * 3, 28 + i], 200, 340,
              fill=BONE_DARK, width=1)
    return add_noise(img, 6, seed)


def paint_rubble(seed):
    r = rng(seed)
    img = canvas(48, 32)
    d = ImageDraw.Draw(img)
    for (pts, fill, hi) in [
            ([(6, 26), (14, 12), (24, 16), (22, 28)], (52, 46, 38, 255), (90, 82, 66, 255)),
            ([(22, 28), (30, 14), (40, 20), (38, 28)], (44, 39, 32, 255), (80, 72, 58, 255)),
            ([(14, 28), (20, 20), (28, 24), (26, 30)], (60, 54, 44, 255), (96, 88, 70, 255))]:
        d.polygon(pts, fill=fill)
        d.line(pts[:2], fill=hi, width=1)
    return add_noise(img, 7, seed)


def paint_candles(seed):
    img = canvas(32, 40)
    d = ImageDraw.Draw(img)
    glow = canvas(32, 40)
    dg = ImageDraw.Draw(glow)
    dg.ellipse([4, 0, 28, 20], fill=(255, 180, 80, 60))
    img = Image.alpha_composite(img, soft(glow, 3))
    d = ImageDraw.Draw(img)
    for (x, h, f) in [(6, 20, 1), (14, 26, 0), (22, 18, 1)]:
        d.rectangle([x, 40 - h, x + 5, 40], fill=(228, 214, 186, 255))
        d.ellipse([x, 38 - h, x + 5, 42 - h], fill=(240, 230, 208, 255))
        d.ellipse([x + 1, 40 - h - 6, x + 4, 40 - h - 1],
                  fill=(255, 190, 70, 255))
        d.ellipse([x + 2, 40 - h - 4, x + 3, 40 - h - 1],
                  fill=(255, 240, 180, 255))
    return add_noise(img, 6, seed)


# ------------------------------------------------------------------- monster

def paint_skeleton(seed):
    """Simple hunched skeleton, 3/4 view facing left, ~96x128.
    Feet at the bottom (~y 122); place with offset (0,-50)."""
    img = canvas(96, 128)
    d = ImageDraw.Draw(img)
    # legs: femur + tibia, feet
    d.line([(44, 78), (40, 100)], fill=BONE, width=4)
    d.line([(54, 78), (58, 100)], fill=BONE, width=4)
    d.line([(40, 100), (38, 118)], fill=BONE_DARK, width=3)
    d.line([(58, 100), (60, 118)], fill=BONE_DARK, width=3)
    d.line([(32, 118), (40, 118)], fill=BONE, width=3)
    d.line([(54, 118), (62, 118)], fill=BONE, width=3)
    # pelvis + spine
    d.ellipse([40, 72, 58, 84], fill=BONE)
    d.line([(49, 74), (47, 44)], fill=BONE, width=3)
    # ribs
    for i, y in enumerate((46, 52, 58, 64)):
        d.arc([38 + i, y, 60 - i, y + 12], 180, 360, fill=BONE, width=2)
        d.arc([38 + i, y, 60 - i, y + 12], 0, 180, fill=BONE_DARK, width=1)
    # shoulders + tattered rags
    d.ellipse([36, 36, 62, 48], fill=(52, 46, 40, 255))
    d.polygon([(38, 44), (60, 44), (58, 58), (52, 52), (48, 58), (42, 52),
               (38, 56)], fill=(44, 38, 32, 255))
    # rear arm hanging
    d.line([(58, 42), (64, 62)], fill=BONE, width=3)
    d.line([(64, 62), (66, 78)], fill=BONE_DARK, width=3)
    # front arm reaching forward-down, holding a rusty sword
    d.line([(40, 42), (28, 56)], fill=BONE, width=3)
    d.line([(28, 56), (20, 68)], fill=BONE_DARK, width=3)
    d.line([(20, 68), (8, 92)], fill=(150, 146, 138, 255), width=3)
    d.line([(9, 70), (7, 90)], fill=(200, 196, 188, 255), width=1)
    d.line([(16, 64), (24, 70)], fill=(110, 84, 50, 255), width=3)
    # skull, facing left, red eye glints
    d.ellipse([32, 12, 52, 32], fill=BONE)
    d.rectangle([36, 28, 46, 36], fill=BONE)
    d.ellipse([36, 20, 39, 23], fill=(20, 8, 8, 255))
    d.rectangle([37, 21, 38, 22], fill=(255, 60, 40, 255))
    d.ellipse([34, 30, 36, 32], fill=(20, 16, 12, 255))
    d.ellipse([40, 30, 42, 32], fill=(20, 16, 12, 255))
    # cracks in the skull
    d.line([(44, 14), (48, 20), (46, 26)], fill=BONE_DARK, width=1)
    return add_noise(img, 6, seed)


def paint_shadow(seed):
    img = canvas(48, 24)
    d = ImageDraw.Draw(img)
    d.ellipse([3, 5, 45, 19], fill=(0, 0, 0, 120))
    return soft(img, 2)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i in range(4):
        paint_floor(i, 100 + i).save(os.path.join(OUT, "floor_%d.png" % i))
    paint_seal(110).save(os.path.join(OUT, "floor_seal.png"))
    paint_rock(111).save(os.path.join(OUT, "floor_rock.png"))
    paint_wall(0, 200).save(os.path.join(OUT, "wall_0.png"))
    paint_wall(1, 201).save(os.path.join(OUT, "wall_1.png"))
    paint_window(202).save(os.path.join(OUT, "wall_window.png"))
    paint_arch(203).save(os.path.join(OUT, "wall_arch.png"))
    paint_low_wall(204).save(os.path.join(OUT, "wall_low.png"))
    paint_column(205).save(os.path.join(OUT, "column.png"))
    for f in range(3):
        paint_torch(f, 210 + f).save(os.path.join(OUT, "torch_%d.png" % f))
    paint_bones(220).save(os.path.join(OUT, "bones.png"))
    paint_rubble(221).save(os.path.join(OUT, "rubble.png"))
    paint_candles(222).save(os.path.join(OUT, "candles.png"))
    paint_skeleton(223).save(os.path.join(OUT, "monster_skeleton.png"))
    paint_shadow(224).save(os.path.join(OUT, "shadow.png"))
    print("room art done:", sorted(os.listdir(OUT)))
