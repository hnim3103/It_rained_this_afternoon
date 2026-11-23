"""Render the instrument cluster's face texture (Assets/Art/Textures/SpeedoDial.png, 512 x 366), or with `-- --cub`
the Cub's (SpeedoDialCub.png, 512 x 512), `-- --wave` the Wave's (SpeedoDialWave.png, 512 x 290) or
`-- --vision` the Vision's (SpeedoDialVision.png, 512 x 382).

Run headless:
  blender --background --factory-startup --python RawAssets/Player/build_speedo_dial.py [-- --cub|--wave|--vision]

The face is the shield-shaped window of a Honda underbone's cluster (the designer's photo from the seat): the
speedometer in the middle with the odometer under its pivot, the gear positions on the left, the fuel gauge on the
right and the indicator lamps along the top. It is drawn on the XY plane in a 4 x 2.86 rectangle (x -2..2,
y -1.43..1.43, +Y = image top), which build_player_bike.py maps onto the face mesh's bounding rectangle
(FACE_W x FACE_H there).
Scale: 0..120 km/h over 200 deg clockwise about PIVOT; angle from up = -100 + v * 200 / 120. Keep PIVOT and the
sweep equal to DIAL_PIVOT_UV in build_player_bike.py and CockpitDream's Cockpit._speedoSweep.
The Cub's face is the designer's reference dial (Docs/references/reference_hud.jpg): round and cream, black ticks
round the pivot in its middle, a small black odometer under it, over a 4 x 4 square. 0..120 km/h over 120 deg about
the middle (CUB_SWEEP in build_player_bike.py, CockpitCub's Cockpit._speedoSweep).
The Wave's is the designer's reference panel (Docs/references/reference_wave.png) over a 4 x 2.27 rectangle, the
bow-tie panel's bounding box: a grey bezel, a silver chevron round a dark field on each wing, a round gauge in a blue
ring reading 0..140 km/h at 1.59 deg per km/h (70 at the top, its 0 and 140 ticks 3 and 1 deg in as the reference
draws them; the needle's sweep WAVE_SWEEP covers 0..120), its band red
from 90, the logo in a dark strip under it; positions mapped like the Vision's (wave_panel()).
The Vision's is the designer's reference panel (Docs/references/reference_vision.png) over a 4 x 2.99 rectangle, the shield-shaped face's bounding box:
a dark panel, the turn arrows over a light line along the top, the engine and fuel lamps at the sides, a round gauge
in a silver ring reading 0..140 km/h over 210 deg (70 at the top, the needle's sweep VISION_SWEEP covers 0..120), a
lighter disc with the logo in its middle and the LCD over the ring's bottom. Every position is a reference pixel
mapped onto the panel (vision_panel() in build_player_bike.py, the gauge's centre at PIVOT).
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
PIVOT = {"": (0.0, -0.409), "cub": (0.0, 0.0), "wave": (0.0, -0.1763), "vision": (0.0, -0.4765)}[BIKE]   # the needle's pivot
SWEEP = {"": 180.0, "cub": 120.0, "wave": 181.2, "vision": 180.0}[BIKE]   # degrees from 0 to 120 km/h
SIZE = {"": (512, 463), "cub": (512, 512), "wave": (512, 290), "vision": (512, 382)}[BIKE]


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

def poly(name, pts, z, color):
    return mesh(name, [(x, y, z) for x, y in pts], [tuple(range(len(pts)))], color)


def dream():
    """The reference's cluster (Docs/references/reference_dream.png, zoomed, 2026-11-23), colours sampled on it, every
    position a reference pixel mapped onto the dial's plane (dream_face() in build_player_bike.py): the black hood; a
    grey window in a chrome rim, 0..120 km/h over its top half round PIVOT (the reference's ten numerals are muddled:
    here 0..120 every 20), the odometer over the pivot; under it a strip with the turn arrows, the logo, the neutral and
    high-beam lamps and the fuel gauge."""
    HOOD, CHROME, FACE, STRIP, INK = "15191A", "AEB3B6", "4A5053", "404548", "1C2021"
    TICK_RED = "D2584E"
    rect("bg", 0, 0, 4.2, 3.8, 0.0, HOOD)
    window = [(0.0, 1.215), (1.722, 0.985), (1.924, 0.885), (1.634, -0.693), (1.583, -0.753)]
    window = window + [(-x, y) for x, y in reversed(window)]
    rim = [(x * 1.04, y + (0.06 if y > 0 else -0.05)) for x, y in window]
    poly("rim", rim, 0.005, CHROME)
    poly("window", window, 0.01, FACE)
    # the speed scale: white ticks inside the numerals, red from 100 up
    for v in range(0, 121, 10):
        major = v % 20 == 0
        tick(angle(v), 0.92 if major else 0.98, 1.12, 0.045 if major else 0.03, TICK_RED if v >= 100 else WHITE)
    for v in range(0, 121, 20):
        x, y, _ = polar(1.29, angle(v), 0)
        text(str(v), x, y, 0.40, WHITE)
    text("km/h", 0.886, -0.653, 0.13, WHITE)
    # the odometer over the pivot: five white digits on black, a light last cell
    rect("odo", 0.096, -0.035, 0.80, 0.24, 0.02, "0B0D0C")
    for i, d in enumerate("00412"):
        text(d, -0.24 + i * 0.13, -0.035, 0.18, WHITE)
    rect("odo_last", 0.45, -0.035, 0.11, 0.22, 0.025, "C8B8A0")
    arc_band("hub", 0.0, 0.17, 0, 2 * math.pi, 0.02, "34393B", seg=24)
    # the lamp strip under the window
    rect("strip_line", 0, -0.80, 3.2, 0.05, 0.012, INK)
    poly("strip", [(-1.572, -0.851), (1.572, -0.851), (1.482, -1.30), (1.38, -1.41), (-1.38, -1.41), (-1.482, -1.30)],
         0.013, STRIP)
    for sx, cx in ((-1, -1.185), (1, -0.857)):   # the green turn arrows, left then right
        mesh(f"arrow_{sx}", [(cx + sx * 0.12, -1.099, 0.03), (cx - sx * 0.01, -1.0, 0.03), (cx - sx * 0.01, -1.198, 0.03)],
             [(0, 1, 2)], "35A853")
        rect(f"arrow_tail_{sx}", cx - sx * 0.07, -1.099, 0.12, 0.08, 0.03, "35A853")
    logo = text("DREAM", -0.029, -0.966, 0.20, WHITE)
    logo.data.shear = 0.3
    logo.scale.x = 2.5
    arc_band("neutral", 0.0, 0.10, 0, 2 * math.pi, 0.03, "C9413A", seg=20, centre=(0.857, -1.099))
    arc_band("beam", 0.0, 0.10, 0, 2 * math.pi, 0.03, "3D63B8", seg=20, centre=(1.212, -1.118))
    # the fuel gauge: a flat arc of white ticks through its three measured points, red ends, its white needle up
    FUEL = (-0.028, -1.94)   # the arc's centre: chord 0.675 wide, 0.088 deep
    for i in range(11):
        a = math.radians(-29 + 58 * i / 10)
        end = i in (0, 10)
        tick(a, 0.60 if end else 0.63, 0.69, 0.06 if end else 0.025, TICK_RED if end else WHITE, FUEL)
    rect("fuel_needle", -0.028, -1.36, 0.045, 0.19, 0.03, WHITE)


def cub():
    """The reference's dial (zoomed, 2026-11-22): a plain cream face, no ticks or numbers. The odometer window is a
    quad in the model (the cockpit brief)."""
    CREAM = "E9DFC4"   # the reference's dial (palette 49)
    arc_band("bg", 0.0, 2.1, 0, 2 * math.pi, 0.0, CREAM, seg=64)


def stroke(name, pts, width, z, color):
    """A polyline drawn width wide, its corners mitred."""
    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        return -dy / n, dx / n
    verts = []
    for i, p in enumerate(pts):
        ns = [normal(pts[i - 1], p)] if i else []
        ns += [normal(p, pts[i + 1])] if i + 1 < len(pts) else []
        nx, ny = sum(n[0] for n in ns), sum(n[1] for n in ns)
        k = width / 2 / max(0.5, (nx * ns[0][0] + ny * ns[0][1]) / math.hypot(nx, ny)) / math.hypot(nx, ny)
        verts += [(p[0] + nx * k, p[1] + ny * k, z), (p[0] - nx * k, p[1] - ny * k, z)]
    return mesh(name, verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], color)


def wave():
    """The reference's panel (Docs/references/reference_wave.png, zoomed, 2026-11-23); colours sampled on it, every
    position a reference pixel mapped onto the panel (wave_panel() in build_player_bike.py, the gauge's centre at PIVOT):
    a lighter grey bezel; on each wing a dark field inside a silver chevron (the turn arrows, the high-beam lamp); the
    gauge: a light blue ring, the scale band blue to 90 and red on to 140 with white ticks every 10, the numerals every
    20 inside, a thin inner ring, km/h, the odometer and the fuel lamp; under it a dark strip with the logo."""
    BEZEL, PANEL, SILVER, GREEN, LAMP = "3F4648", "2E383A", "9AA0A3", "2DB870", "2F4E87"
    HUB = (PIVOT[0], PIVOT[1] - 0.044)   # the reference draws the hub, the numerals and the inner ring round this
    va = lambda v: math.radians({0: -108.3, 140: 110.0}.get(v, 1.59 * (v - 70)))   # v km/h's tick, clockwise from the top
    rect("bg", 0, 0, 4.2, 2.4, 0.0, BEZEL)
    rect("logo_strip", 0, -0.85, 1.222, 0.294, 0.004, PANEL)
    upper = [(0.97, 0.889), (1.181, 0.817), (1.383, 0.698), (1.581, 0.578), (1.772, 0.439), (1.914, 0.245)]
    lower = [(1.789, 0.114), (1.626, -0.07), (1.47, -0.234), (1.32, -0.38), (1.151, -0.535)]
    chevron = upper + lower
    arc = [polar(1.02, math.radians(107.3 - 65.0 * i / 8), 0)[:2] for i in range(9)]   # under the ring, back up
    for sx in (-1, 1):
        field = [(sx * x, y) for x, y in chevron + arc]
        poly(f"wing_{sx}", field if sx > 0 else list(reversed(field)), 0.005, PANEL)
        stroke(f"chevron_{sx}", [(sx * x, y) for x, y in chevron], 0.062, 0.006, SILVER)
    # the turn arrows (two on the left) in a dark green line, the high-beam lamp on the right: a blue block, then a D
    # in a grey-blue line round a dark middle
    for sx, (cx, cy) in ((1, (1.165, 0.547)), (-1, (-1.152, 0.531)), (-1, (-1.359, 0.114))):
        for g, z, colour in ((0.025, 0.025, "0B3F24"), (0.0, 0.03, GREEN)):
            mesh(f"arrow_{cx}_{g}", [(cx + sx * (0.095 + 2 * g), cy, z), (cx - sx * (0.005 + g), cy + 0.108 + 2 * g, z),
                                     (cx - sx * (0.005 + g), cy - 0.108 - 2 * g, z)], [(0, 1, 2)], colour)
            rect(f"arrow_tail_{cx}_{g}", cx - sx * 0.05, cy, 0.09 + 2 * g, 0.10 + 2 * g, z, colour)
    rect("lamp", 1.297, 0.114, 0.091, 0.172, 0.03, LAMP)
    for r, z, colour in ((0.086, 0.03, "5E7384"), (0.061, 0.035, "102B49")):
        rect(f"lamp_d_{r}", 1.3705 + (0.086 - r) / 2, 0.114, 0.057 - (0.086 - r), 2 * r, z, colour)
        arc_band(f"lamp_round_{r}", 0.0, r, 0, math.pi, z, colour, seg=12, centre=(1.399, 0.114))
    # the gauge
    arc_band("face", 0.0, 0.9584, 0, 2 * math.pi, 0.008, PANEL, seg=96)
    arc_band("ring", 0.9994, 1.057, 0, 2 * math.pi, 0.01, "6291AD", seg=96)
    arc_band("ring_gap", 0.9584, 0.9994, 0, 2 * math.pi, 0.01, "0F3F62", seg=96)
    end = math.radians(1.6)   # the band reaches half a tick past the end ticks
    arc_band("band_blue", 0.8557, 0.9584, va(0) - end, va(90), 0.01, "3C6AAA", seg=64)
    arc_band("band_red", 0.8557, 0.9584, va(90), va(140) + end, 0.01, "AD3D40", seg=40)
    arc_band("band_edge", 0.8393, 0.8557, va(0) - end, va(140) + end, 0.011, "1B2E47", seg=96)
    for v in range(0, 141, 10):
        tick(va(v), 0.8557, 0.9584, 0.03, "F4D0D3" if v >= 90 else "DDEFFF")
    for v in range(0, 141, 20):
        x, y, _ = polar(0.7297, math.radians(1.59 * (v - 70)), 0, HUB)
        text(str(v), x, y, 0.2, "EDEDED").scale.x = 1.2
    arc_band("inner_blue", 0.572, 0.596, math.radians(-146), math.radians(18), 0.012, "4B6481", seg=48, centre=HUB)
    arc_band("inner_red", 0.572, 0.596, math.radians(18), math.radians(146), 0.012, "714D56", seg=40, centre=HUB)
    rect("strip_line", 0, -0.783, 1.33, 0.03, 0.013, "4A4046")   # the faint line over the logo strip
    text("km/h", 0.023, 0.245, 0.105, "C9CDD0").scale.x = 1.7
    for i, d in enumerate("00081"):
        text(d, -0.279 + i * 0.108, 0.029, 0.18, "A8ABAE")
    rect("odo_last", 0.274, 0.029, 0.086, 0.141, 0.03, "B9C2BE")
    rect("fuel", 0.274, -0.648, 0.08, 0.10, 0.03, "86666C")
    logo = text("WAVE", -0.041, -0.929, 0.15, "F2F2F2")
    logo.data.shear = 0.3
    logo.scale.x = 3.1
    rect("bezel_bottom", 0, -1.2, 4.2, 0.406, 0.015, BEZEL)   # under the logo strip the gauge is cut off


def vision():
    """The reference's panel (zoomed, 2026-11-23); colours sampled on it."""
    PANEL, DISC, SILVER, LIGHT, ICON = "3F484D", "555E64", "B4BCC0", "9AA3A7", "9DA8AC"
    va = lambda v: math.radians(1.5 * (v - 70))   # the gauge's angle of v km/h, clockwise from the top
    rect("bg", 0, 0, 4.2, 3.2, 0.0, PANEL)
    rect("strip_edge", 0, 0.443, 3.9, 0.10, 0.005, "232E31")   # the light line along the top, dark either side
    rect("strip", 0, 0.443, 3.9, 0.035, 0.006, LIGHT)
    for sx in (-1, 1):   # the turn arrows on the top strip, the engine and fuel lamps at the sides
        cx, cy = sx * 1.1715, 0.7144
        mesh(f"arrow_{sx}", [(cx + sx * 0.125, cy, 0.03), (cx, cy + 0.11, 0.03), (cx, cy - 0.11, 0.03)], [(0, 1, 2)], ICON)
        rect(f"arrow_tail_{sx}", cx - sx * 0.06, cy, 0.13, 0.09, 0.03, ICON)
    arc_band("engine", 0.075, 0.115, 0, 2 * math.pi, 0.03, ICON, seg=24, centre=(-1.4966, 0.162))
    rect("fuel", 1.4966, 0.162, 0.13, 0.20, 0.03, ICON)
    rect("fuel_glass", 1.4966, 0.21, 0.07, 0.06, 0.035, PANEL)
    # the gauge: its silver ring over the line, the dark face, the lighter middle disc, the ticks and the numerals
    arc_band("face", 0.0, 1.2432, 0, 2 * math.pi, 0.01, PANEL, seg=96)
    arc_band("ring", 1.2432, 1.4143, 0, 2 * math.pi, 0.01, SILVER, seg=96)
    arc_band("disc", 0.0, 0.6666, 0, 2 * math.pi, 0.02, DISC, seg=64)
    for v in range(0, 141, 10):
        tick(va(v), 0.70, 0.79 if v % 20 == 0 else 0.76, 0.045 if v % 20 == 0 else 0.03, WHITE if v % 20 == 0 else GREY)
    for v in range(0, 141, 20):
        x, y, _ = polar(0.982, va(v), 0)
        text(str(v), x, y, 0.2, WHITE)
    text("VISION", 0.015, -0.06, 0.12, "D9DDE0").scale.x = 1.6
    # the LCD over the ring's bottom: a dark frame, the light window (a lone 0 at its right), a strip of marks under it
    rect("lcd_frame", 0.0028, -1.104, 1.48, 0.462, 0.04, "353D40")
    rect("lcd", 0.0133, -1.062, 1.168, 0.258, 0.045, "9CB5AE")
    rect("lcd_strip", 0.0133, -1.255, 1.168, 0.075, 0.045, "92ABA3")
    text("0", 0.50, -1.065, 0.2, "4A5552", z=0.05)
    for i, (x, wid) in enumerate(((-0.49, 0.08), (-0.36, 0.12), (-0.20, 0.10))):
        rect(f"lcd_mark_{i}", x, -1.255, wid, 0.035, 0.05, "3A4542")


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
