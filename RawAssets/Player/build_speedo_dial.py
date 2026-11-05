"""Render the speedometer face texture (Assets/Art/Textures/SpeedoDial.png).

Run headless:
  blender --background --factory-startup --python RawAssets/Player/build_speedo_dial.py

Dial is built on the XY plane in a 2 x 2 square (radius 1 = image edge), +Y = image top.
Scale: 0..120 km/h over 270 deg clockwise; angle from up = -135 + v * 2.25 (0 at 225 deg cw, 120 at 135 deg cw).
"""
import math
import os

import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Assets", "Art", "Textures", "SpeedoDial.png")
FONT = "C:/Windows/Fonts/ARIALNB.TTF"  # Arial Narrow Bold; falls back to Blender's default if missing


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
    return math.radians(-135 + v * 270 / 120)


def polar(r, a, z):
    return (r * math.sin(a), r * math.cos(a), z)


def arc_band(name, r0, r1, a0, a1, z, color, seg=96):
    verts, faces = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        verts += [polar(r0, a, z), polar(r1, a, z)]
        if i:
            k = 2 * i
            faces.append((k - 2, k - 1, k + 1, k))
    return mesh(name, verts, faces, color)


def rect(name, cx, cy, w, h, z, color):
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], color)


def tick(v, r0, r1, width, color):
    a = angle(v)
    c, s = math.cos(a), math.sin(a)
    ox, oy = c * width / 2, -s * width / 2  # perpendicular to the radial direction
    p0, p1 = polar(r0, a, 0.03), polar(r1, a, 0.03)
    return mesh(f"tick_{v}", [(p0[0] - ox, p0[1] - oy, 0.03), (p0[0] + ox, p0[1] + oy, 0.03),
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

rect("bg", 0, 0, 2.2, 2.2, 0.0, BG)
arc_band("rim", 0.93, 0.955, 0, 2 * math.pi, 0.01, GREY, seg=256)
arc_band("redline", 0.70, 0.875, angle(100), angle(120), 0.02, RED)

for v in range(0, 121, 5):
    if v % 20 == 0:
        tick(v, 0.70, 0.875, 0.028, WHITE)
    elif v % 10 == 0:
        tick(v, 0.76, 0.875, 0.020, WHITE)
    else:
        tick(v, 0.81, 0.875, 0.014, WHITE)

for v in range(0, 121, 20):
    x, y, _ = polar(0.55, angle(v), 0)
    text(str(v), x, y, 0.21, WHITE)

text("km/h", 0, -0.27, 0.11, GREY)

# odometer: dark window, five cells, white digits
rect("odo_frame", 0, -0.50, 0.50, 0.14, 0.02, "5A5C60")
rect("odo_bg", 0, -0.50, 0.48, 0.12, 0.025, "08090A")
for i, d in enumerate("01234"):
    cx = -0.192 + i * 0.096
    rect(f"odo_cell_{i}", cx, -0.50, 0.084, 0.11, 0.03, "202226")
    text(d, cx, -0.50, 0.11, WHITE)

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2.0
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
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.normpath(OUT)
bpy.ops.render.render(write_still=True)
print("Saved", os.path.normpath(OUT))
