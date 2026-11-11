"""Render the instrument cluster's face texture (Assets/Art/Textures/SpeedoDial.png, 512 x 256).

Run headless:
  blender --background --factory-startup --python RawAssets/Player/build_speedo_dial.py

The face is the wide window of a Dream-family cluster (reference: Honda Astrea / Dream, Super Cub): an arc
speedometer, the odometer under it and a fuel gauge on the right. It is drawn on the XY plane in a 4 x 2 rectangle
(x -2..2, y -1..1, +Y = image top), which build_player_bike.py maps onto the face mesh's bounding rectangle.
Scale: 0..120 km/h over 200 deg clockwise about PIVOT; angle from up = -100 + v * 200 / 120. Keep PIVOT and the
sweep equal to DIAL_PIVOT_UV in build_player_bike.py and CameraTuning._speedoSweep.
"""
import math
import os

import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Assets", "Art", "Textures", "SpeedoDial.png")
FONT = "C:/Windows/Fonts/ARIALNB.TTF"  # Arial Narrow Bold; falls back to Blender's default if missing
PIVOT = (-0.25, -0.62)                  # the needle's pivot
SWEEP = 200.0                           # degrees from 0 to 120 km/h


def lin(hex_rgb):
    c = [int(hex_rgb[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


MATS = {}


def mat(hex_rgb):
    if hex_rgb not in MATS:
        m = bpy.data.materials.new(hex_rgb)
        m.diffuse_color = lin(hex_rgb)
        MATS[hex_rgb] = m
    return MATS[hex_rgb]


def mesh(name, verts, faces, color):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat(color))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def angle(v):
    return math.radians(-SWEEP / 2 + v * SWEEP / 120)


def polar(r, a, z, centre=PIVOT):
    return (centre[0] + r * math.sin(a), centre[1] + r * math.cos(a), z)


def arc_band(name, r0, r1, a0, a1, z, color, seg=96, centre=PIVOT):
    verts, faces = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        verts += [polar(r0, a, z, centre), polar(r1, a, z, centre)]
        if i:
            k = 2 * i
            faces.append((k - 2, k - 1, k + 1, k))
    return mesh(name, verts, faces, color)


def rect(name, cx, cy, w, h, z, color):
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], color)


def tick(a, r0, r1, width, color, centre=PIVOT):
    c, s = math.cos(a), math.sin(a)
    ox, oy = c * width / 2, -s * width / 2  # perpendicular to the radial direction
    p0, p1 = polar(r0, a, 0.03, centre), polar(r1, a, 0.03, centre)
    return mesh(f"tick_{a:.3f}_{centre[0]}", [(p0[0] - ox, p0[1] - oy, 0.03), (p0[0] + ox, p0[1] + oy, 0.03),
                              (p1[0] + ox, p1[1] + oy, 0.03), (p1[0] - ox, p1[1] - oy, 0.03)], [(0, 1, 2, 3)], color)


def text(body, x, y, size, color, z=0.04):
    cu = bpy.data.curves.new(f"txt_{body}", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    ob = bpy.data.objects.new(cu.name, cu)
    ob.location = (x, y, z)
    ob.data.materials.append(mat(color))
    bpy.context.scene.collection.objects.link(ob)
    return ob


WHITE, GREY, BG, RED = "F2F2EE", "B4B6B8", "141518", "C8281E"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

GREEN = "3FA45B"

rect("bg", 0, 0, 4.2, 2.2, 0.0, BG)

# speedometer: a thin arc with bar ticks outside it and the numbers inside, as on the Dream's cluster
arc_band("scale", 0.955, 0.975, angle(0), angle(120), 0.02, GREY, seg=128)
for v in range(0, 121, 5):
    if v % 20 == 0:
        tick(angle(v), 0.975, 1.20, 0.045, WHITE)
    elif v % 10 == 0:
        tick(angle(v), 0.975, 1.15, 0.032, WHITE)
    else:
        tick(angle(v), 0.975, 1.11, 0.022, GREY)
for v in range(0, 121, 20):
    x, y, _ = polar(0.76, angle(v), 0)
    text(str(v), x, y, 0.19, WHITE)
text("km/h", PIVOT[0], PIVOT[1] + 0.44, 0.11, GREY)

# odometer: dark window, five cells, white digits
ox, oy = PIVOT[0], PIVOT[1] + 0.22
rect("odo_frame", ox, oy, 0.50, 0.14, 0.02, "5A5C60")
rect("odo_bg", ox, oy, 0.48, 0.12, 0.025, "08090A")
for i, d in enumerate("01234"):
    cx = ox - 0.192 + i * 0.096
    rect(f"odo_cell_{i}", cx, oy, 0.084, 0.11, 0.03, "202226")
    text(d, cx, oy, 0.11, WHITE)

# fuel gauge on the right: E to F, with its own needle painted at three quarters
FUEL = (1.42, -0.60)
fuel_a = [math.radians(-50 + 90 * i / 4) for i in range(5)]
arc_band("fuel_scale", 0.50, 0.515, fuel_a[0], fuel_a[-1], 0.02, GREY, seg=32, centre=FUEL)
for i, a in enumerate(fuel_a):
    tick(a, 0.515, 0.62 if i in (0, 4) else 0.58, 0.035 if i in (0, 4) else 0.024, RED if i == 0 else WHITE, FUEL)
ex, ey, _ = polar(0.36, fuel_a[0], 0, FUEL)
fx, fy, _ = polar(0.36, fuel_a[-1], 0, FUEL)
text("E", ex, ey, 0.13, WHITE)
text("F", fx, fy, 0.13, WHITE)
text("FUEL", FUEL[0] - 0.02, FUEL[1] - 0.14, 0.09, GREY)
tick(math.radians(18), 0.0, 0.47, 0.03, RED, FUEL)
arc_band("fuel_hub", 0.0, 0.05, 0, 2 * math.pi, 0.035, "303236", seg=16, centre=FUEL)

# indicator lamps along the top: turn arrows and neutral
for sx in (-1, 1):
    cx = sx * 1.25
    mesh(f"arrow_{sx}", [(cx + sx * 0.13, 0.74, 0.03), (cx - sx * 0.02, 0.84, 0.03), (cx - sx * 0.02, 0.64, 0.03)],
         [(0, 1, 2)], GREEN)
    rect(f"arrow_tail_{sx}", cx - sx * 0.08, 0.74, 0.12, 0.08, 0.03, GREEN)
arc_band("neutral", 0.0, 0.085, 0, 2 * math.pi, 0.03, GREEN, seg=24, centre=(0.95, 0.74))
text("N", 0.95, 0.735, 0.12, BG, z=0.05)
arc_band("beam", 0.0, 0.06, 0, 2 * math.pi, 0.03, "3A6FB0", seg=24, centre=(0.62, 0.74))

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 4.0
cam = bpy.data.objects.new("cam", cam_data)
cam.location = (0, 0, 5)  # looking down -Z with +Y up = image top
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "FLAT"
scene.display.shading.color_type = "MATERIAL"
scene.display.render_aa = "32"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.render.resolution_x, scene.render.resolution_y = 512, 256
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.normpath(OUT)
bpy.ops.render.render(write_still=True)
print("Saved", os.path.normpath(OUT))
