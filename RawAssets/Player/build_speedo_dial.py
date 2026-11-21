"""Render the instrument cluster's face texture (Assets/Art/Textures/SpeedoDial.png, 512 x 366), or with `-- --cub`
the Super Cub's (SpeedoDialCub.png, 512 x 335), `-- --wave` the Wave's (SpeedoDialWave.png, 512 x 296) or
`-- --vision` the Vision's (SpeedoDialVision.png, 512 x 410).

Run headless:
  blender --background --factory-startup --python RawAssets/Player/build_speedo_dial.py [-- --cub|--wave|--vision]

The face is the shield-shaped window of a Honda underbone's cluster (the designer's photo from the seat): the
speedometer in the middle with the odometer under its pivot, the gear positions on the left, the fuel gauge on the
right and the indicator lamps along the top. It is drawn on the XY plane in a 4 x 2.86 rectangle (x -2..2,
y -1.43..1.43, +Y = image top), which build_player_bike.py maps onto the face mesh's bounding rectangle
(FACE_W x FACE_H there).
Scale: 0..120 km/h over 200 deg clockwise about PIVOT; angle from up = -100 + v * 200 / 120. Keep PIVOT and the
sweep equal to DIAL_PIVOT_UV in build_player_bike.py and CockpitDream's Cockpit._speedoSweep.
The Cub's face is the small TV-shaped window of a Super Cub (the designer's photo from the seat): black, the numbers
in an arc across the top, a white odometer strip under the pivot, over a 4 x 2.6 rectangle. 0..120 km/h over 120 deg
about its pivot (CUB_PIVOT_UV and CUB_SWEEP in build_player_bike.py, CockpitCub's Cockpit._speedoSweep).
The Wave's is a black fan over a 4 x 2.31 rectangle: a sweeping 0..120 km/h scale over 180 deg, the odometer inside
the arc, the fuel gauge and the lamps low in the corners (WAVE_PIVOT_UV, WAVE_SWEEP). The Vision's is a round dial
over a 4 x 3.2 rectangle: 0..120 km/h over 240 deg round a pivot above the middle, a small LCD window (odometer and
fuel bars) between the scale's ends (VISION_PIVOT_UV, VISION_SWEEP).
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
PIVOT = {"": (0.0, -0.55), "cub": (0.0, -0.45), "wave": (0.0, -0.45), "vision": (0.0, 0.15)}[BIKE]   # the needle's pivot
SWEEP = {"": 200.0, "cub": 120.0, "wave": 180.0, "vision": 240.0}[BIKE]   # degrees from 0 to 120 km/h
SIZE = {"": (512, 366), "cub": (512, 335), "wave": (512, 296), "vision": (512, 410)}[BIKE]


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

def dream():
    GREEN = "3FC08A"

    rect("bg", 0, 0, 4.2, 3.1, 0.0, BG)

    # speedometer: a thin arc with bar ticks outside it and the numbers inside
    arc_band("scale", 0.90, 0.92, angle(0), angle(120), 0.02, GREY, seg=128)
    for v in range(0, 121, 5):
        if v % 20 == 0:
            tick(angle(v), 0.92, 1.10, 0.05, WHITE)
        elif v % 10 == 0:
            tick(angle(v), 0.92, 1.06, 0.032, GREEN)
        else:
            tick(angle(v), 0.92, 1.02, 0.022, GREEN)
    for v in range(0, 121, 20):
        x, y, _ = polar(0.69, angle(v), 0)
        text(str(v), x, y, 0.19, WHITE)
    text("km/h", PIVOT[0], PIVOT[1] + 0.36, 0.11, GREEN)

    # odometer under the pivot: dark window, five cells, white digits
    ox, oy = PIVOT[0], PIVOT[1] - 0.42
    rect("odo_frame", ox, oy, 0.50, 0.14, 0.02, "5A5C60")
    rect("odo_bg", ox, oy, 0.48, 0.12, 0.025, "08090A")
    for i, d in enumerate("01234"):
        cx = ox - 0.192 + i * 0.096
        rect(f"odo_cell_{i}", cx, oy, 0.084, 0.11, 0.03, "202226")
        text(d, cx, oy, 0.11, WHITE)

    # gear positions on the left: N beside a small arc, 1 to 4 round it
    GEAR = (-1.55, 0.12)
    arc_band("gear_arc", 0.20, 0.215, math.radians(10), math.radians(170), 0.02, GREY, seg=32, centre=GEAR)
    for i, a in enumerate((20, 65, 115, 160)):
        gx, gy, _ = polar(0.36, math.radians(a), 0, GEAR)
        text(str(i + 1), gx, gy, 0.15, WHITE)
    text("N", GEAR[0] - 0.13, GEAR[1], 0.15, GREEN)

    # fuel gauge on the right: E to F, with its own needle painted at three quarters
    FUEL = (1.38, -0.05)
    fuel_a = [math.radians(-50 + 90 * i / 4) for i in range(5)]
    arc_band("fuel_scale", 0.50, 0.515, fuel_a[0], fuel_a[-1], 0.02, GREY, seg=32, centre=FUEL)
    for i, a in enumerate(fuel_a):
        tick(a, 0.515, 0.62 if i in (0, 4) else 0.58, 0.035 if i in (0, 4) else 0.024, RED if i == 0 else WHITE, FUEL)
    ex, ey, _ = polar(0.36, fuel_a[0], 0, FUEL)
    fx, fy, _ = polar(0.36, fuel_a[-1], 0, FUEL)
    text("E", ex, ey, 0.13, WHITE)
    text("F", fx, fy, 0.13, WHITE)
    text("FUEL", FUEL[0] - 0.02, FUEL[1] - 0.14, 0.09, GREEN)
    tick(math.radians(18), 0.0, 0.47, 0.03, RED, FUEL)
    arc_band("fuel_hub", 0.0, 0.05, 0, 2 * math.pi, 0.035, "303236", seg=16, centre=FUEL)

    # indicator lamps in a strip along the top: turn arrows and the high beam
    rect("lamp_strip", 0, 0.86, 3.0, 0.02, 0.02, "5A5C60")
    for sx in (-1, 1):
        cx = sx * 0.85
        mesh(f"arrow_{sx}", [(cx + sx * 0.13, 1.13, 0.03), (cx - sx * 0.02, 1.23, 0.03), (cx - sx * 0.02, 1.03, 0.03)],
             [(0, 1, 2)], GREEN)
        rect(f"arrow_tail_{sx}", cx - sx * 0.08, 1.13, 0.12, 0.08, 0.03, GREEN)
    arc_band("beam", 0.0, 0.085, 0, 2 * math.pi, 0.03, "3A6FB0", seg=24, centre=(0.0, 1.13))


def cub():
    """The Super Cub's speedometer: black, the scale in an arc across the top, the odometer strip under the pivot."""
    rect("bg", 0, 0, 4.2, 3.0, 0.0, BG)
    arc_band("scale", 1.33, 1.36, angle(0), angle(120), 0.02, WHITE, seg=96)
    for v in range(0, 121, 5):
        if v % 20 == 0:
            tick(angle(v), 1.36, 1.60, 0.06, WHITE)
        else:
            tick(angle(v), 1.36, 1.50 if v % 10 == 0 else 1.44, 0.035, WHITE)
    for v in range(0, 121, 20):
        x, y, _ = polar(1.08, angle(v), 0)
        text(str(v), x, y, 0.28, WHITE)
    text("km/h", PIVOT[0], PIVOT[1] + 0.62, 0.15, GREY)
    # odometer: a white strip of five cells with black digits
    ox, oy = PIVOT[0], PIVOT[1] - 0.48
    rect("odo_bg", ox, oy, 1.02, 0.30, 0.02, WHITE)
    for i, d in enumerate("03817"):
        cx = ox - 0.4 + i * 0.2
        rect(f"odo_line_{i}", cx + 0.1, oy, 0.012, 0.30, 0.025, GREY)
        text(d, cx, oy, 0.24, BG)


def wave():
    """The Wave's fan: the sweeping scale, the odometer inside the arc, the fuel gauge and the lamps low down."""
    ORANGE = "F29E5C"
    rect("bg", 0, 0, 4.2, 2.6, 0.0, BG)
    arc_band("scale", 1.30, 1.33, angle(0), angle(120), 0.02, GREY, seg=128)
    arc_band("red", 1.33, 1.42, angle(100), angle(120), 0.02, RED, seg=32)
    for v in range(0, 121, 5):
        if v % 20 == 0:
            tick(angle(v), 1.33, 1.56, 0.06, WHITE)
        else:
            tick(angle(v), 1.33, 1.47 if v % 10 == 0 else 1.42, 0.03, WHITE)
    for v in range(0, 121, 20):
        x, y, _ = polar(1.08, angle(v), 0)
        text(str(v), x, y, 0.24, WHITE)
    text("km/h", PIVOT[0], PIVOT[1] + 0.78, 0.13, ORANGE)
    ox, oy = PIVOT[0], PIVOT[1] + 0.45
    rect("odo_bg", ox, oy, 0.62, 0.17, 0.02, "08090A")
    for i, d in enumerate("12057"):
        text(d, ox - 0.24 + i * 0.12, oy, 0.14, WHITE)
    # fuel gauge in the lower right, the lamps (N, the turn arrows) in the lower left
    FUEL = (1.0, -1.0)
    fuel_a = [math.radians(-60 + 120 * i / 4) for i in range(5)]
    arc_band("fuel", 0.30, 0.32, fuel_a[0], fuel_a[-1], 0.02, GREY, seg=24, centre=FUEL)
    for i, a in enumerate(fuel_a):
        tick(a, 0.32, 0.40, 0.03, RED if i == 0 else WHITE, FUEL)
    tick(math.radians(25), 0.0, 0.30, 0.03, ORANGE, FUEL)
    text("E", FUEL[0] - 0.33, FUEL[1] + 0.05, 0.11, WHITE)
    text("F", FUEL[0] + 0.33, FUEL[1] + 0.05, 0.11, WHITE)
    arc_band("n_lamp", 0.0, 0.08, 0, 2 * math.pi, 0.03, "3FC08A", seg=16, centre=(-0.9, -0.95))
    for sx in (-1, 1):
        cx = -0.9 + sx * 0.3
        mesh(f"arrow_{sx}", [(cx + sx * 0.12, -0.95, 0.03), (cx - sx * 0.02, -0.86, 0.03),
                             (cx - sx * 0.02, -1.04, 0.03)], [(0, 1, 2)], "3FC08A")


def vision():
    """The Vision's round dial: a white scale over 240 deg, the LCD window low between its ends."""
    rect("bg", 0, 0, 4.2, 3.4, 0.0, BG)
    arc_band("scale", 1.22, 1.25, angle(0), angle(120), 0.02, WHITE, seg=128)
    for v in range(0, 121, 5):
        if v % 20 == 0:
            tick(angle(v), 1.25, 1.43, 0.06, WHITE)
        else:
            tick(angle(v), 1.25, 1.36 if v % 10 == 0 else 1.32, 0.03, GREY)
    for v in range(0, 121, 20):
        x, y, _ = polar(0.98, angle(v), 0)
        text(str(v), x, y, 0.24, WHITE)
    text("km/h", PIVOT[0], PIVOT[1] + 0.55, 0.13, GREY)
    # the LCD: a grey-green window with the odometer digits and the fuel bars
    lx, ly = 0.0, -1.0
    rect("lcd_frame", lx, ly, 1.36, 0.50, 0.02, "5A5C60")
    rect("lcd", lx, ly, 1.30, 0.44, 0.025, "9DAE98")
    for i, d in enumerate("04286"):
        text(d, lx - 0.42 + i * 0.15, ly + 0.06, 0.2, "1C2420")
    for i in range(6):
        rect(f"fuel_{i}", lx + 0.40 + i * 0.075, ly - 0.03 + i * 0.012, 0.05, 0.12 + i * 0.024, 0.03,
             "1C2420" if i < 4 else "7F8E7A")


{"": dream, "cub": cub, "wave": wave, "vision": vision}[BIKE]()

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
