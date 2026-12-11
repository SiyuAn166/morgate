#!/usr/bin/env python3
"""Generate first-room/room.tscn: the one fixed hand-placed first room.

Static layout lives here in the scene file; room.gd only drives behavior
(facing, torch flicker, movement, screenshot). All positions are computed
offline from the 2:1 isometric projection:

  screen = (OX + (x - y) * 32, OY + (x + y) * 16)   for tile (x, y)
  tile edges at arctan(1/2) = 26.565 degrees to the horizontal (2:1).
  Camera looking down at 30 degrees gives sin(30) = 1/2, exactly 2:1.

Depth: z_index = int(screen_y * 2) + class offset, so nearer things
(higher screen y) draw over farther things. Floor/rock sit at -100.
"""
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
ART = "art"

OX, OY = 560, 210
W, H = 14, 9  # room tiles: x 0..13, y 0..8

DIRS = ["down", "down-right", "right", "up-right",
        "up", "up-left", "left", "down-left"]


def tile(x, y):
    return (OX + (x - y) * 32, OY + (x + y) * 16)


def z(sy, off=0):
    return int(sy * 2) + off


# ------------------------------------------------------------------ textures
# ext id -> res path
TEXTURES = {}
_next = [1]


def tex(path):
    if path not in TEXTURES:
        TEXTURES[path] = "1_t%d" % _next[0]
        _next[0] += 1
    return TEXTURES[path]


GK = "SpriteFrames_gk"
TORCH = "SpriteFrames_torch"


def gk_frame(anim, d, i):
    return "gatekeeper_%s_%s_%d.png" % (anim, d, i)


def emit_spriteframes(f):
    f.write('[sub_resource type="SpriteFrames" id="%s"]\n' % GK)
    f.write("animations = [")
    first = True
    for anim, speed in (("idle", 5.0), ("walk", 8.0)):
        for d in DIRS:
            if not first:
                f.write(", ")
            first = False
            f.write('{\n"frames": [')
            for i in range(1, 5):
                if i > 1:
                    f.write(", ")
                f.write('{\n"duration": 1.0,\n"texture": ExtResource("%s")\n}'
                        % tex(os.path.join(ART, gk_frame(anim, d, i))))
            f.write('],\n"loop": true,\n"name": &"%s_%s",\n"speed": %s\n}'
                    % (anim, d, speed))
    f.write("]\n\n")
    f.write('[sub_resource type="SpriteFrames" id="%s"]\n' % TORCH)
    f.write('animations = [{\n"frames": [')
    for i in range(3):
        if i > 0:
            f.write(", ")
        f.write('{\n"duration": 1.0,\n"texture": ExtResource("%s")\n}'
                % tex(os.path.join(ART, "torch_%d.png" % i)))
    f.write('],\n"loop": true,\n"name": &"flicker",\n"speed": 8.0\n}]\n\n')


def sprite(f, name, parent, pos, texture, off=(0, 0), zz=0, flip=False,
           scale=None, modulate=None):
    f.write('[node name="%s" type="Sprite2D" parent="%s"]\n' % (name, parent))
    if zz:
        f.write("z_index = %d\n" % zz)
    if modulate:
        f.write("modulate = Color%s\n" % (modulate,))
    if scale:
        f.write("scale = Vector2%s\n" % (scale,))
    f.write("position = Vector2(%d, %d)\n" % pos)
    if off != (0, 0):
        f.write("offset = Vector2(%d, %d)\n" % off)
    if flip:
        f.write("flip_h = true\n")
    f.write('texture = ExtResource("%s")\n\n' % tex(texture))


def main():
    # force texture registration in a stable order
    for i in range(4):
        tex(os.path.join(ART, "floor_%d.png" % i))
    tex(os.path.join(ART, "floor_seal.png"))
    tex(os.path.join(ART, "floor_rock.png"))
    tex(os.path.join(ART, "wall_0.png"))
    tex(os.path.join(ART, "wall_1.png"))
    tex(os.path.join(ART, "wall_window.png"))
    tex(os.path.join(ART, "wall_arch.png"))
    tex(os.path.join(ART, "wall_low.png"))
    tex(os.path.join(ART, "column.png"))
    tex(os.path.join(ART, "bones.png"))
    tex(os.path.join(ART, "rubble.png"))
    tex(os.path.join(ART, "candles.png"))
    tex(os.path.join(ART, "monster_skeleton.png"))
    tex(os.path.join(ART, "glow.png"))
    tex(os.path.join(ART, "vignette.png"))
    for a in ("idle", "walk"):
        for d in DIRS:
            for i in range(1, 5):
                tex(os.path.join(ART, gk_frame(a, d, i)))
    for i in range(3):
        tex(os.path.join(ART, "torch_%d.png" % i))

    path = os.path.join(OUT_DIR, "room.tscn")
    with open(path, "w") as f:
        f.write('[gd_scene load_steps=%d format=3]\n\n'
                % (len(TEXTURES) + 3))
        for p, eid in sorted(TEXTURES.items(), key=lambda kv: kv[1]):
            f.write('[ext_resource type="Texture2D" path="res://%s" id="%s"]\n'
                    % (p, eid))
        f.write('[ext_resource type="Script" path="res://room.gd" id="1_roomgd"]\n\n')
        emit_spriteframes(f)

        f.write('[node name="Room" type="Node2D"]\n')
        f.write('script = ExtResource("1_roomgd")\n\n')

        f.write('[node name="Darkness" type="CanvasModulate" parent="."]\n')
        f.write("color = Color(0.22, 0.23, 0.3, 1)\n\n")

        f.write('[node name="Camera" type="Camera2D" parent="."]\n')
        f.write("position = Vector2(640, 340)\n")
        f.write("zoom = Vector2(1.28, 1.28)\n\n")

        # ---- floor + rock ring (drawn first) ----
        f.write('[node name="Floor" type="Node2D" parent="."]\n')
        f.write("z_index = -100\n\n")
        for x in range(-1, W + 1):
            for y in range(-1, H + 1):
                if 0 <= x < W and 0 <= y < H:
                    continue
                sprite(f, "Rock_%d_%d" % (x, y), "Floor", tile(x, y),
                       os.path.join(ART, "floor_rock.png"))
        for x in range(W):
            for y in range(H):
                if (x, y) == (5, 4):
                    t = os.path.join(ART, "floor_seal.png")
                else:
                    t = os.path.join(ART, "floor_%d.png" % ((x * 7 + y * 13) % 4))
                sprite(f, "Floor_%d_%d" % (x, y), "Floor", tile(x, y), t)

        # ---- tall back + west walls ----
        for x in range(W):
            if x in (6, 7):
                continue  # arch spans these
            if x == 12:
                t = os.path.join(ART, "wall_window.png")
            else:
                t = os.path.join(ART, "wall_%d.png" % (x % 2))
            sx, sy = tile(x, 0)
            sprite(f, "WallBack_%d" % x, ".", (sx, sy), t,
                   off=(0, -39), zz=z(sy))
        for y in range(1, H):
            sx, sy = tile(0, y)
            sprite(f, "WallWest_%d" % y, ".", (sx, sy),
                   os.path.join(ART, "wall_%d.png" % (y % 2)),
                   off=(0, -39), zz=z(sy))

        # ---- gothic arch over tiles (6,0)-(7,0) ----
        ax, ay = tile(7, 0)
        sprite(f, "Arch", ".", (ax, ay + 16),
               os.path.join(ART, "wall_arch.png"),
               off=(0, -64), zz=z(ay + 16))

        # ---- columns ----
        for (cx, cy) in ((2, 1), (11, 1)):
            sx, sy = tile(cx, cy)
            sprite(f, "Column_%d_%d" % (cx, cy), ".", (sx, sy),
                   os.path.join(ART, "column.png"),
                   off=(0, -55), zz=z(sy))

        # ---- low front walls (south + east edges) ----
        for x in range(W):
            sx, sy = tile(x, H - 1)
            sprite(f, "LowSouth_%d" % x, ".", (sx, sy),
                   os.path.join(ART, "wall_low.png"),
                   off=(0, -7), zz=z(sy, 10))
        for y in range(1, H - 1):
            sx, sy = tile(W - 1, y)
            sprite(f, "LowEast_%d" % y, ".", (sx, sy),
                   os.path.join(ART, "wall_low.png"),
                   off=(0, -7), zz=z(sy, 10))

        # ---- props ----
        for (name, (px, py), t, off) in [
                ("BonesA", (4, 6), "bones.png", (0, -7)),
                ("Rubble", (9, 3), "rubble.png", (0, -7)),
                ("Candles", (5, 2), "candles.png", (0, -11)),
                ("BonesB", (12, 7), "bones.png", (0, -7))]:
            sx, sy = tile(px, py)
            sprite(f, name, ".", (sx, sy), os.path.join(ART, t),
                   off=off, zz=z(sy, 1))

        # ---- torches (animated) ----
        for (name, (tx, ty)) in [("TorchL", (5, 0)), ("TorchR", (9, 0)),
                                  ("TorchW", (0, 4))]:
            sx, sy = tile(tx, ty)
            f.write('[node name="%s" type="AnimatedSprite2D" parent="."]\n' % name)
            f.write("z_index = %d\n" % z(sy, 2))
            f.write("position = Vector2(%d, %d)\n" % (sx, sy))
            f.write("offset = Vector2(0, -56)\n")
            f.write('sprite_frames = SubResource("%s")\n' % TORCH)
            f.write('animation = &"flicker"\n')
            f.write("playing = true\n\n")

        # ---- skeletons (simple monsters) ----
        for (name, (mx, my), flip) in [("SkeletonA", (10, 6), False),
                                        ("SkeletonB", (3, 6), True)]:
            sx, sy = tile(mx, my)
            sprite(f, name, ".", (sx, sy),
                   os.path.join(ART, "monster_skeleton.png"),
                   off=(0, -50), zz=z(sy, 2), flip=flip)

        # ---- gatekeeper ----
        gx, gy = tile(7, 5)
        f.write('[node name="Gatekeeper" type="AnimatedSprite2D" parent="."]\n')
        f.write("z_index = %d\n" % z(gy, 2))
        f.write("position = Vector2(%d, %d)\n" % (gx, gy))
        f.write("scale = Vector2(0.75, 0.75)\n")
        f.write("offset = Vector2(0, -90)\n")
        f.write("modulate = Color(1.3, 1.3, 1.3, 1)\n")
        f.write('sprite_frames = SubResource("%s")\n' % GK)
        f.write('animation = &"idle_down-right"\n')
        f.write("playing = true\n\n")

        # ---- lights ----
        def light(name, pos, color, energy, tscale):
            f.write('[node name="%s" type="PointLight2D" parent="."]\n' % name)
            f.write("position = Vector2(%d, %d)\n" % pos)
            f.write("color = Color%s\n" % (color,))
            f.write("energy = %s\n" % energy)
            f.write('texture = ExtResource("%s")\n' % tex(os.path.join(ART, "glow.png")))
            f.write("texture_scale = %s\n\n" % tscale)

        for (name, (tx, ty)) in [("TorchLightL", (5, 0)),
                                  ("TorchLightR", (9, 0)),
                                  ("TorchLightW", (0, 4))]:
            sx, sy = tile(tx, ty)
            light(name, (sx, sy - 64), (1, 0.55, 0.2, 1), "1.8", "3.2")
        wx, wy = tile(12, 0)
        light("WindowLight", (wx, wy - 40), (0.55, 0.7, 1, 1), "1.3", "2.0")
        light("LanternLight", (gx + 18, gy - 64), (1, 0.55, 0.2, 1), "1.6", "1.9")
        light("RoomGlow", (640, 380), (1, 0.6, 0.25, 1), "0.5", "3.5")

        # ---- vignette + caption ----
        f.write('[node name="VignetteLayer" type="CanvasLayer" parent="."]\n')
        f.write("layer = 10\n\n")
        f.write('[node name="Vignette" type="TextureRect" parent="VignetteLayer"]\n')
        f.write("anchors_preset = 15\nanchor_right = 1.0\nanchor_bottom = 1.0\n")
        f.write("grow_horizontal = 2\ngrow_vertical = 2\nmouse_filter = 2\n")
        f.write('texture = ExtResource("%s")\n\n' % tex(os.path.join(ART, "vignette.png")))
        f.write('[node name="CaptionLayer" type="CanvasLayer" parent="."]\n')
        f.write("layer = 11\n\n")
        f.write('[node name="Caption" type="Label" parent="CaptionLayer"]\n')
        f.write("anchors_preset = 10\nanchor_left = 0.5\nanchor_top = 1.0\n")
        f.write("anchor_right = 0.5\nanchor_bottom = 1.0\n")
        f.write("offset_left = -320.0\noffset_top = -38.0\n")
        f.write("offset_right = 320.0\noffset_bottom = -12.0\n")
        f.write("grow_horizontal = 2\n")
        f.write("theme_override_colors/font_color = Color(0.78, 0.74, 0.66, 0.75)\n")
        f.write("theme_override_font_sizes/font_size = 15\n")
        f.write('text = "MORGATE first room - WASD to walk, mouse to face"\n')
        f.write("horizontal_alignment = 1\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
