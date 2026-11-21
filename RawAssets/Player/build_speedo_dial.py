"""Render a speedometer face texture (Assets/Art/Textures/SpeedoDial.png, 512 x 512), or with `-- --cub`,
`-- --wave` or `-- --vision` that bike's (SpeedoDialCub.png and so on).

Run headless:
  blender --background --factory-startup --python RawAssets/Player/build_speedo_dial.py [-- --cub|--wave|--vision]

Every bike has the designer's reference dial: a round cream face, black ticks and numbers round the pivot in its
middle, a small odometer under it. It is drawn on the XY plane over a 4 x 4 square (x and y -2..2, +Y = image top),
which build_player_bike.py maps onto the round face mesh's bounding square (FACE_W x FACE_H there). Only the sweep
differs: 0..120 km/h over SWEEP degrees clockwise about the middle, angle from up = -SWEEP / 2 + v * SWEEP / 120. Keep
it equal to each cockpit's Cockpit._speedoSweep (BikeCockpitBuilder).
"""
import math
import os
import sys

import bpy

TEXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Assets", "Art", "Textures")
BIKE = next((b for b in ("cub", "wave", "vision") if f"--{b}" in sys.argv), "")
OUT = os.path.join(TEXTURES, f"SpeedoDial{BIKE.capitalize()}.png")
FONTS = ["C:/Windows/Fonts/ARIALNB.TTF",                       # Arial Narrow Bold
         "/usr/share/fonts/urw-base35/NimbusSansNarrow-Bold.otf",  # its metric twin on Linux
         "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf"]
FONT = next((f for f in FONTS if os.path.exists(f)), "")         # else Blender's default font
PIVOT = (0.0, 0.0)                                              # the needle's pivot: the dial's middle
SWEEP = {"": 200.0, "cub": 120.0, "wave": 180.0, "vision": 240.0}[BIKE]   # degrees from 0 to 120 km/h
SIZE = (512, 512)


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
    if FONT:
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    ob = bpy.data.objects.new(cu.name, cu)
    ob.location = (x, y, z)
    ob.data.materials.append(mat(color))
    bpy.context.scene.collection.objects.link(ob)
    return ob


WHITE, GREY, BG, RED = "F2F2EE", "B4B6B8", "141518", "C8281E"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def reference():
    """The reference's dial: cream, a black scale with numbers inside it, a red band at the top end, the odometer."""
    INK, CREAM = "1C1C1E", "E8DCC4"
    arc_band("bg", 0.0, 2.1, 0, 2 * math.pi, 0.0, CREAM, seg=64)
    arc_band("scale", 1.50, 1.54, angle(0), angle(120), 0.02, INK, seg=128)
    arc_band("red", 1.54, 1.66, angle(100), angle(120), 0.02, RED, seg=32)
    for v in range(0, 121, 5):
        if v % 20 == 0:
            tick(angle(v), 1.54, 1.80, 0.07, INK)
        else:
            tick(angle(v), 1.54, 1.70 if v % 10 == 0 else 1.64, 0.04, INK)
    for v in range(0, 121, 20):
        x, y, _ = polar(1.16, angle(v), 0)
        text(str(v), x, y, 0.34, INK)
    text("km/h", 0.0, 0.52, 0.2, "5A5C60")
    rect("odo_bg", 0.0, -0.72, 0.92, 0.26, 0.02, INK)
    for i, d in enumerate("03817"):
        text(d, -0.36 + i * 0.18, -0.72, 0.2, CREAM)


reference()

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
scene.render.resolution_x, scene.render.resolution_y = SIZE
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.normpath(OUT)
bpy.ops.render.render(write_still=True)
print("Saved", os.path.normpath(OUT))
