"""Builds the street dressing kit (balcony flag, lantern string, A-frame sign, trash bags, manhole cover, drain grate,
crosswalk, median planter, motorbike parking sign, power box, hanging wire knot) and exports one FBX per piece.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Props/build_street_dressing.py [-- --preview <png folder>]

Writes RawAssets/Props/StreetDressing.blend and Assets/Art/Models/Props/Dressing/<Piece>.fbx. Reuses the helpers,
Piece class and FBX export of build_street_props.py unchanged: Unity coordinates (metres, Y up, +Z toward the road),
faces without materials, UVs on one swatch of Assets/Art/Textures/Palette.png.
--preview renders each piece and a composed street corner with a palette material (preview only, never exported).
"""
import math
import os
import random
import sys

_PROPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_street_props.py")
with open(_PROPS, encoding="utf-8") as _f:
    _src = _f.read()
# shortcut: runs build_street_props.py minus its trailing main() call to share its helpers; move them to a module
# if a third builder needs them.
exec(compile(_src[:_src.rindex("\nmain()")], _PROPS, "exec"))

FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Props", "Dressing")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Props", "StreetDressing.blend")
RED2, GREEN, CURB, NAVY = 14, 11, 19, 28   # swatches not named in the props script (STAIN = 5 is the concrete)


# ---------------------------------------------------------------- pieces

def flag():
    """National flag on a pole sticking out of a balcony wall: wall plate at the pivot, pole toward +Z and 30 degrees
    down, flag flying along +X in four facets, the star on both faces."""
    p = Piece("FlagVietnam", view=(0.5, 0.15, 1.5))
    d = Vector((0, -math.sin(math.radians(30)), math.cos(math.radians(30))))
    p.add(box((-0.06, -0.1, 0), (0.06, 0.1, 0.02), DARK, bevel_axis=(0, 0, 1), bevel_off=0.02))
    p.add(cyl((0, 0, 0.01), d * 0.2, 0.03, 0.024, 6, DARK))
    p.add(cyl(d * 0.15, d * 1.5, 0.015, 0.011, 6, METAL))
    p.add(cyl(d * 1.5, d * 1.6, 0.022, 0.0, 5, YELLOW))
    A, H, F = d * 0.88, d * 0.6, Vector((0.9, -0.06, 0))   # hoist base, hoist edge (outward and down), fly
    N = F.cross(H).normalized()
    nodes = [0.0, 0.045, 0.0, -0.045, 0.0]                 # wave: the middle half stays one plane (holds the star)

    def wave(u):
        i = min(int(u * 4), 3)
        return nodes[i] + (nodes[i + 1] - nodes[i]) * (u * 4 - i)

    def at(u, v, off):
        return A + F * u + H * v + N * (wave(u) + off)

    p.add(sheet(lambda u, v: at(u, v, 0.005), lambda u, v: at(u, v, -0.005), 4, 1, RED))
    star = new_bm()
    for side in (1, -1):
        c = star.verts.new(at(0.5, 0.5, side * 0.009))
        rim = []
        for k in range(10):                                  # point k=0 toward the pole's high end (flag top)
            a = math.radians(-90 + 36 * k)
            r = 0.18 if k % 2 == 0 else 0.18 * 0.382
            rim.append(star.verts.new(at(0.5 + r * math.cos(a) / F.length, 0.5 + r * math.sin(a) / H.length,
                                         side * 0.009)))
        for k in range(10):
            f = star.faces.new((c, rim[k], rim[(k + 1) % 10]))
            if f.normal.dot(N) * side < 0:
                f.normal_flip()
    p.add(paint(star, YELLOW))
    return p


def lantern_string():
    """4 m cord sagging between two wall hooks (pivot at the left hook), five red paper lanterns with gold caps and
    tassels."""
    p = Piece("LanternString", view=(0.35, 0.2, 1.5))
    L, sag = 4.0, 0.35

    def s(t):
        return Vector((L * t, -sag * 4 * t * (1 - t), 0))

    p.add(tube([s(i / 8) for i in range(9)], 0.007, 3, BLACK))
    for x in (0.0, L):
        p.add(cyl((x, 0, -0.25), (x, 0, 0.01), 0.012, 0.012, 4, DARK, spin=math.pi / 4),
              box((x - 0.04, -0.06, -0.27), (x + 0.04, 0.06, -0.25), DARK))
    for i in range(5):
        t = (i + 1) / 6
        k = 1.0 if i % 2 == 0 else 0.88
        top = s(t) - Vector((0, 0.07, 0))
        p.add(cyl(s(t), top, 0.005, 0.005, 3, BLACK))
        h = 0.36 * k
        prof = [(0, 0), (0.05 * k, 0), (0.05 * k, -0.03 * k), (0.15 * k, -h / 2), (0.05 * k, -h + 0.03 * k),
                (0.05 * k, -h), (0, -h)]
        lan = lathe(prof, 6, [YELLOW, YELLOW, RED, RED, YELLOW, YELLOW], phase=0.4 * i)
        bmesh.ops.transform(lan, matrix=Matrix.Translation(top), verts=lan.verts)
        p.add(lan, cyl(top - Vector((0, h, 0)), top - Vector((0, h + 0.15, 0)), 0.03, 0.0, 3, YELLOW))
    return p


def a_frame():
    """Sidewalk A-frame menu board, 0.6 x 0.9 m: two hinged boards, bevelled dark frames around yellow panels with a
    red header strip and two dark 'text' lines, hinge rod and spreader bars."""
    p = Piece("AFrameSign", view=(0.8, 0.45, 1.4))
    W, Ls, th, foot = 0.6, 0.92, 0.028, 0.25
    theta = math.atan((foot - 0.02) / 0.88)
    for side in (1, -1):
        b = box((-W / 2, 0, -th / 2), (W / 2, Ls, th / 2), DARK, bevel_all=0.007)
        inset(b, face_facing(b, (0, 0, side)), 0.045, -0.006, DARK, YELLOW)
        zf = side * (th / 2 - 0.006)
        # Header and text lines painted flat on the panel (one plane: coplanar.resolve cuts them in); raised 3-4 mm they
        # needed 7.7 mm of depth to stay apart from the panel at the farthest a camera sees them.
        for x0, y0, x1, y1, c in ((-0.2, 0.64, 0.2, 0.76, RED2), (-0.18, 0.46, 0.12, 0.49, DARK),
                                  (-0.18, 0.34, 0.16, 0.37, DARK)):
            q = new_bm()
            vs = [q.verts.new((x, y, zf)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            q.faces.new(vs if side > 0 else vs[::-1])   # counter-clockwise seen from the side it faces
            merge(b, paint(q, c))
        m = Matrix.Translation((0, 0, side * foot)) @ Matrix.Rotation(-side * theta, 4, "X")
        p.add(_moved(b, m))
    top_y = Ls * math.cos(theta)
    p.add(cyl((-W / 2 - 0.015, top_y, 0), (W / 2 + 0.015, top_y, 0), 0.014, 0.014, 6, METAL))
    zs = foot - 0.3 * math.tan(theta) - 0.015
    for x in (-W / 2 + 0.03, W / 2 - 0.03):
        p.add(bar((x, 0.3, -zs), (x, 0.3, zs), 0.012, METAL))
    return p


def trash_bags():
    """Two black and one blue tied garbage bag (lumpy lathes) slumped against a small green wheelie bin."""
    p = Piece("TrashBags", view=(1.0, 0.6, 1.3))

    def bag(pos, h, r, colour, seed, tilt=0.0, yaw=0.0):
        rnd = random.Random(seed)
        prof = [(0, 0), (0.7 * r, 0), (r, 0.3 * h), (0.92 * r, 0.62 * h), (0.38 * r, 0.86 * h), (0.1 * r, 0.92 * h),
                (0.3 * r, 1.02 * h), (0, 0.97 * h)]
        b = lathe(prof, 6, colour, phase=rnd.uniform(0, 1))
        for v in b.verts:
            if 0.05 * h < v.co.y < 0.8 * h:
                v.co.x *= 1 + rnd.uniform(-0.18, 0.18)
                v.co.z *= 1 + rnd.uniform(-0.18, 0.18)
                v.co.y += rnd.uniform(-0.04, 0.04) * h
        m = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(tilt, 4, "X")
        return _moved(b, m)

    p.add(bag((-0.22, 0, -0.02), 0.58, 0.25, BLACK, 1),
          bag((0.2, 0, 0.05), 0.46, 0.21, BLUE, 2, tilt=0.15),
          bag((-0.05, 0.17, 0.2), 0.5, 0.18, BLACK, 3, tilt=1.25, yaw=0.5))
    bx, bz = 0.62, -0.12
    body = box((-0.19, 0, -0.19), (0.19, 0.62, 0.19), GREEN, bevel_axis=(0, 1, 0), bevel_off=0.04)
    for v in body.verts:
        if v.co.y > 0.3:
            v.co.x *= 1.1
            v.co.z *= 1.1
    lid = box((-0.235, 0.62, -0.24), (0.235, 0.67, 0.225), LEAF_DARK, bevel_axis=(0, 1, 0), bevel_off=0.04)
    p.add(_moved(body, Matrix.Translation((bx, 0, bz))), _moved(lid, Matrix.Translation((bx, 0, bz))))
    return p


def manhole():
    """Round cast-iron cover, 0.7 m across and 2 cm high: concrete-coloured bevelled rim, recessed black cover with a
    raised grid of ridges."""
    p = Piece("ManholeCover", view=(0.7, 0.9, 1.2))
    prof = [(0, 0), (0.35, 0), (0.35, 0.011), (0.335, 0.02), (0.3, 0.02), (0.29, 0.013), (0, 0.013)]
    p.add(lathe(prof, 12, [DARK, STAIN, STAIN, STAIN, DARK, BLACK], phase=math.pi / 12))
    for i in range(-2, 3):
        c = i * 0.09
        h = math.sqrt(0.272 ** 2 - c ** 2)
        p.add(box((-h, 0.012, c - 0.012), (h, 0.02, c + 0.012), DARK),
              box((c - 0.012, 0.012, -h), (c + 0.012, 0.02, h), DARK))
    return p


def drain_grate():
    """Curb drain grate 0.9 x 0.3 m (long side along X): bevelled iron frame, black recess, nine cross bars."""
    p = Piece("DrainGrate", view=(0.6, 0.9, 1.2))
    f = box((-0.45, 0, -0.15), (0.45, 0.02, 0.15), DARK, bevel_axis=(1, 0, 0), bevel_off=0.008)
    inset(f, face_facing(f, (0, 1, 0)), 0.035, -0.016, DARK, BLACK)
    p.add(f)
    for i in range(9):
        x = -0.36 + i * 0.09
        p.add(box((x - 0.013, 0.0, -0.118), (x + 0.013, 0.017, 0.118), DARK))
    return p


def crosswalk():
    """Zebra crossing for a 9.2 m road: seven 0.5 x 3.0 m bars, 1 cm high, along Z, spread over X -4.6..4.6."""
    p = Piece("Crosswalk", view=(0.3, 1.0, 0.8))
    gap = (9.2 - 7 * 0.5) / 6
    for i in range(7):
        x0 = -4.6 + i * (0.5 + gap)
        p.add(box((x0, 0, -1.5), (x0 + 0.5, 0.01, 1.5), OFF_WHITE, bevel_axis=(0, 0, 1), bevel_off=0.004))
    return p


def median_planter():
    """10 m concrete planter for the road median (0.6 x 0.4 m, along +Z from the pivot): bevelled box with a lip and
    soil, clipped hedge mounds with flat tops and three bougainvillea clumps."""
    p = Piece("MedianPlanter", view=(1.0, 0.6, 0.6))
    body = box((-0.3, 0, 0), (0.3, 0.4, 10), CURB, bevel_axis=(0, 0, 1), bevel_off=0.035)
    inset(body, face_facing(body, (0, 1, 0)), 0.06, -0.05, CURB, WOOD)
    p.add(body)
    for k, z in enumerate((0.75, 2.0, 3.25, 4.5, 5.75, 7.0, 8.25, 9.3)):
        if k in (1, 4, 7):   # bougainvillea: green mound, magenta-pink bracts thicker toward the top, side sprays
            rnd = random.Random(60 + k)
            b = blob((0, 0, 0), 0.34, 0.95, [LEAF], 40 + k, jitter=0.3)
            for f in b.faces:   # bracts in patches (smooth noise), denser toward the top
                c = f.calc_center_median()
                t = (c.y + 0.32) / 0.64 + 0.3 * math.sin(11 * c.x + 3 * k) * math.sin(9 * c.z + k)
                paint(b, rnd.choice([PINK, PINK, PINK, RED2]) if t > 0.45 else rnd.choice([LEAF, LEAF_DARK]), [f])
            p.add(_moved(b, Matrix.Translation((0.03 * (k - 4), 0.78, z)) @ Matrix.Diagonal((0.95, 1.1, 1.35, 1))))
            for sx in (-1, 1):
                sp = blob((sx * 0.3, 0.5, z + sx * 0.25 * rnd.uniform(0.5, 1)), 0.13, 1.5, [PINK, PINK, RED2, PINK, LEAF],
                          70 + k + sx, jitter=0.25, subdivisions=1)
                p.add(sp)
        else:                # clipped hedge: stretched along Z, top sheared flat
            b = blob((0, 0, 0), 0.3, 0.8, [LEAF, LEAF_DARK, LEAF, LEAF], 20 + k, jitter=0.15)
            for v in b.verts:
                v.co.y = min(v.co.y, 0.13)
            p.add(_moved(b, Matrix.Translation((0, 0.52, z)) @ Matrix.Diagonal((0.95, 1, 2.3, 1))))
    return p


def parking_sign():
    """Portable motorbike-parking sign, 1.6 m: round concrete foot, pole, blue board with a white border and a raised
    white P (stem and half-ring) on the +Z face, plain metal back."""
    p = Piece("MotorbikeParkingSign", view=(0.6, 0.3, 1.5))
    p.add(lathe([(0, 0), (0.2, 0), (0.2, 0.04), (0.13, 0.08), (0.05, 0.1), (0, 0.1)], 8, STAIN))
    p.add(cyl((0, 0.08, 0), (0, 1.56, 0), 0.025, 0.022, 6, METAL))
    s, cy, zf = 0.2, 1.38, 0.03
    board = box((-s, cy - s, 0.012), (s, cy + s, zf), METAL, bevel_axis=(0, 0, 1), bevel_off=0.03)
    inset(board, face_facing(board, (0, 0, 1)), 0.02, 0.0, OFF_WHITE, BLUE)
    p.add(board)
    for y in (cy - 0.1, cy + 0.1):
        p.add(box((-0.04, y - 0.02, -0.03), (0.04, y + 0.02, 0.013), DARK))
    xc, top, ro, ri = 0.015, cy + 0.13, 0.075, 0.035   # bowl toward -X: Unity's left seen from +Z
    yc = top - ro
    p.add(box((xc, cy - 0.13, zf), (xc + 0.045, top, zf + 0.006), OFF_WHITE))

    def bowl(u, v, z):
        a = math.radians(90 - 180 * u)
        r = ri + (ro - ri) * v
        return Vector((xc + 0.001 - r * math.cos(a), yc + r * math.sin(a), z))

    p.add(sheet(lambda u, v: bowl(u, v, zf + 0.006), lambda u, v: bowl(u, v, zf), 6, 1, OFF_WHITE))
    return p


def power_box():
    """Grey street electrical cabinet 0.6 x 1.2 x 0.4 m on a concrete plinth: sloped rain cap, two recessed doors
    with handles, vents and a warning triangle, cables snaking up out of the top toward a pole behind (-Z)."""
    p = Piece("PowerBox", view=(0.9, 0.5, 1.4))
    p.add(box((-0.36, 0, -0.25), (0.36, 0.1, 0.25), STAIN, bevel_axis=(0, 1, 0), bevel_off=0.02))
    body = box((-0.3, 0.1, -0.2), (0.3, 1.3, 0.2), METAL, bevel_axis=(0, 1, 0), bevel_off=0.02)
    inset(body, face_facing(body, (0, 0, 1)), 0.03, -0.008, METAL, CURB)
    p.add(body)
    cap = box((-0.33, 1.3, -0.24), (0.33, 1.37, 0.26), STAIN, bevel_axis=(1, 0, 0), bevel_off=0.015)
    for v in cap.verts:
        if v.co.y > 1.33:
            v.co.y -= 0.035 * (v.co.z + 0.24) / 0.5   # slopes down toward the front
    p.add(cap)
    p.add(box((-0.006, 0.14, 0.188), (0.006, 1.27, 0.198), DARK))
    for x in (-0.045, 0.03):
        p.add(box((x, 0.68, 0.19), (x + 0.015, 0.84, 0.215), DARK))
    for y in (0.28, 0.33, 0.38):
        p.add(box((-0.22, y, 0.19), (0.22, y + 0.018, 0.2), DARK))
    p.add(cyl((-0.16, 1.05, 0.19), (-0.16, 1.05, 0.197), 0.065, 0.065, 3, YELLOW),
          cyl((-0.16, 1.04, 0.196), (-0.16, 1.04, 0.2), 0.028, 0.028, 3, BLACK))
    p.add(cyl((0.12, 1.33, -0.1), (0.12, 1.42, -0.1), 0.05, 0.045, 6, DARK))
    for path in (((0.1, 1.4, -0.1), (0.1, 1.75, -0.14), (0.06, 2.15, -0.26), (0.04, 2.55, -0.36)),
                 ((0.13, 1.4, -0.08), (0.2, 1.62, -0.02), (0.18, 1.9, -0.12), (0.1, 2.25, -0.3), (0.09, 2.55, -0.38)),
                 ((0.14, 1.4, -0.12), (0.3, 1.5, -0.1), (0.38, 1.66, -0.2), (0.24, 1.8, -0.3), (0.14, 2.2, -0.36),
                  (0.13, 2.55, -0.4)),
                 ((0.1, 1.4, -0.12), (-0.02, 1.8, -0.22), (0.0, 2.55, -0.34))):
        p.add(tube(path, 0.014, 3, BLACK))
    return p


def wire_knot():
    """Tangle of black wires and junction boxes hanging off a power pole top (pivot = the clamp, knot ~0.8 m across,
    hanging below and slightly toward +Z)."""
    p = Piece("HangingWireKnot", view=(0.9, 0.3, 1.4))
    p.add(box((-0.045, -0.09, -0.02), (0.045, 0.0, 0.06), DARK, bevel_axis=(0, 0, 1), bevel_off=0.012))
    rnd = random.Random(5)
    bottoms = []
    for i in range(5):   # slack loops: both ends at the clamp, sagging out and down
        a0 = 2 * math.pi * i / 5 + rnd.uniform(-0.3, 0.3)
        out = Vector((math.cos(a0), 0, 0.6 * math.sin(a0) + 0.3))
        reach, drop = rnd.uniform(0.25, 0.4), rnd.uniform(0.2, 0.45)
        p0 = Vector((0.04 * math.cos(a0), -0.05, 0.03))
        p3 = Vector((-0.04 * math.sin(a0), -0.08, 0.04))
        b1 = 2 * math.pi * i / 5 + rnd.uniform(0.6, 1.1)
        out2 = Vector((math.cos(b1), 0, 0.6 * math.sin(b1) + 0.3))
        c1 = p0 + out * reach * 1.4 + Vector((0, -0.1 * drop, 0))     # leaves the clamp sideways...
        c2 = p3 + out2 * reach * 1.2 + Vector((0, -1.3 * drop, 0))    # ...and comes back from below: a round lobe
        pts = [(1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * p3
               for t in (k / 6 for k in range(7))]
        bottoms.append(min(pts, key=lambda q: q.y))
        p.add(tube(pts, 0.01, 3, BLACK))
    for q, (w, h, d), c in zip(bottoms, ((0.11, 0.13, 0.06), (0.08, 0.1, 0.05), (0.06, 0.06, 0.05)),
                               (METAL, OFF_WHITE, DARK)):   # junction boxes hang on the loops
        p.add(box((q.x - w / 2, q.y - h * 0.8, q.z - d / 2), (q.x + w / 2, q.y + h * 0.2, q.z + d / 2), c))
    coil = [Vector((0.16 * math.cos(a), -0.2 + 0.07 * math.sin(a), 0.12 + 0.05 * math.sin(a)))
            for a in (2 * math.pi * k / 6 for k in range(7))]
    p.add(tube(coil, 0.009, 3, BLACK))
    return p


def pieces():
    return [flag(), lantern_string(), a_frame(), trash_bags(), manhole(), drain_grate(), crosswalk(),
            median_planter(), parking_sign(), power_box(), wire_knot()]


BUDGET = {"MedianPlanter": 900, "LanternString": 500}


# ---------------------------------------------------------------- preview

def preview(objs, views, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 700
    scene.view_settings.view_transform = "Standard"
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.7, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    scene.camera = cam

    def make(name, parts):
        o = Piece(name).add(*parts).build()
        o.data.materials.append(mat)
        return o

    for o in objs:
        o.data.materials.append(mat)
    ground = make("PreviewGround", [box((-30, -0.05, -30), (30, 0, 30), CURB)])

    def shoot(targets, view, path, backdrop=(ground,), fill=17):
        pts = [t.matrix_world @ Vector(c) for t in targets for c in t.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        centre, radius = (lo + hi) / 2, (hi - lo).length / 2
        d = Vector(to_blender(view)).normalized()
        cam.location = centre + d * (radius / math.sin(math.radians(fill)))
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.hide_render = o not in targets and o not in backdrop
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)

    for o in objs:
        o.location.z = max(0.0, -min(c[2] for c in o.bound_box))   # pieces hanging below their pivot sit on the ground
        bpy.context.view_layer.update()
        shoot([o], views[o.name], os.path.join(out_dir, o.name + ".png"))
        o.location.z = 0.0

    # Street corner: house wall, raised sidewalk, a road along X with its crossing, manhole, grate and median.
    by = {o.name: o for o in objs}
    street = make("PreviewStreet", [box((-7, 0, -0.3), (7, 5, 0), PINK), box((-7, 0, 0), (7, 0.15, 3), CURB),
                                    box((-7, -0.05, 3), (14, 0.002, 13), DARK),
                                    box((-7, 2.9, -0.3), (7, 3.0, 0.7), STAIN)])           # balcony slab
    group = [street]

    def place(name, pos, yaw=0.0):
        o = bpy.data.objects.new(name + "_scene", by[name].data)
        o.location = to_blender(pos)
        o.rotation_euler = (0, 0, math.radians(yaw))
        scene.collection.objects.link(o)
        group.append(o)
        return o

    place("FlagVietnam", (-3.5, 3.6, 0))
    place("LanternString", (-1.5, 2.85, 0.25))
    place("AFrameSign", (-2.0, 0.15, 2.2), 25)
    place("TrashBags", (2.6, 0.15, 2.3), -15)
    place("PowerBox", (4.4, 0.15, 0.3))
    place("MotorbikeParkingSign", (0.6, 0.15, 2.6), -20)
    place("HangingWireKnot", (4.4, 6.9, 2.6))
    place("DrainGrate", (-4.0, 0.0, 3.17))
    place("ManholeCover", (0.5, 0.0, 5.0))
    place("Crosswalk", (-5.5, 0.0, 8.0), 90)
    place("MedianPlanter", (1.0, 0.0, 8.0), -90)
    pole = make("PreviewPole", [cyl((4.4, 0.15, 2.85), (4.4, 7.5, 2.85), 0.16, 0.12, 8, STAIN)])
    group.append(pole)
    shoot(group, (0.55, 0.42, 1.0), os.path.join(out_dir, "StreetCorner.png"), backdrop=())
    shoot(group, (0.15, 0.12, 1.0), os.path.join(out_dir, "StreetCornerRider.png"), backdrop=(), fill=23)
    near = [o for o in group if o.name.split("_")[0] in ("FlagVietnam", "LanternString", "AFrameSign", "TrashBags",
                                                         "PowerBox", "MotorbikeParkingSign", "HangingWireKnot")]
    shoot(near, (0.6, 0.3, 1.0), os.path.join(out_dir, "Sidewalk.png"), backdrop=(street, pole))


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    report, objs, views = [], [], {}
    for piece in pieces():
        views[piece.name] = piece.view
        obj = piece.build()
        n = tris(obj)
        assert n <= BUDGET.get(obj.name, 300), f"{obj.name}: {n} tris over budget"
        export(obj)
        objs.append(obj)
        report.append(f"{obj.name}: {n} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("DRESSING " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(objs, views, argv[argv.index("--preview") + 1])


main()
