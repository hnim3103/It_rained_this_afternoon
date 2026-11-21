"""Builds the player's own bikes (Dream, Cub, Wave, Vision) as seen in first person, plus the hands, and exports one
FBX per piece.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Player/build_player_bike.py

Writes RawAssets/Player/PlayerBike.blend and Assets/Art/Models/Player/<Piece>.fbx. Same conventions as
RawAssets/Street/build_street_kit.py: geometry is authored in Unity bike-local coordinates (metres, Y up, the bike
rides toward +Z), to_blender() converts them for the exporter, and every face's UVs point at one swatch of
Assets/Art/Textures/Palette.png (no materials in the FBX). The mirror glass quads are the exception: UVs 0..1, for a
render-texture material in Unity.
Pivots: everything at the bike origin except PlayerThrottle and HandRight*, whose origin is THROTTLE_PIVOT (on the
bar axis, centre of the right grip); they rotate about the bike's local X axis.
Optional preview renders: pass `-- --preview <dir>` after the script path (add `--quick` for the bare Dream only,
`--cub`, `--wave` or `--vision` for that bike only). The printout gives each cockpit's needle pivot (copy it into
Assets/Scripts/Editor/BikeCockpitBuilder.cs) and the share of the fast view it hides (CockpitViewTests'
EveryBike_HidesAsMuchOfTheRoadAsTheDream: within 0.03 of the Dream's).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Player")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Player", "PlayerBike.blend")
PALETTE_PATH = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")
DIAL_PATH = os.path.join(ROOT, "Assets", "Art", "Textures", "SpeedoDial.png")
CUB_DIAL_PATH = os.path.join(ROOT, "Assets", "Art", "Textures", "SpeedoDialCub.png")
WAVE_DIAL_PATH = os.path.join(ROOT, "Assets", "Art", "Textures", "SpeedoDialWave.png")
VISION_DIAL_PATH = os.path.join(ROOT, "Assets", "Art", "Textures", "SpeedoDialVision.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, BLUE_GREY, GLASS, METAL, RED, YELLOW, BLUE, TEAL, ORANGE = 0, 4, 6, 7, 8, 9, 10, 12, 13
DARK, OFF_WHITE, BLACK, NAVY, COAT_BLUE, COAT_YELLOW, SKIN = 16, 18, 23, 28, 29, 30, 31
BODY = RED
CUB_BODY = TEAL                                  # the designer's photo from the seat: a glossy dark teal Cub
MINT, PLASTIC_RED = 2, 14
WAVE_BODY = PLASTIC_RED                          # a red Wave Alpha; sign red stays for the starter tab and lamps
VISION_BODY = MINT                               # a pastel Vision, white below

EYE_HEIGHT = 1.30                                # the eye above the cockpit's origin (CockpitMount under the camera)
BAR_Y, BAR_Z = 1.00, 0.55
GRIP_IN, GRIP_OUT = 0.235, 0.345                 # grip span along |x|
THROTTLE_PIVOT = Vector(((GRIP_IN + GRIP_OUT) / 2, BAR_Y, BAR_Z))
MIRROR_CENTRE = Vector((0.45, 1.15, 0.60))       # right mirror; the left one is mirrored in x
MIRROR_SIZE = (0.22, 0.12)
GLASS_SIZE = (0.19, 0.09)
GLASS_Z = 0.602
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
Z = Vector((0, 0, 1))


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- modelling helpers (Unity coordinates)

class Builder:
    """A bmesh plus a per-face colour layer (swatch index + 1; 0 = not painted yet)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("col")
        self.soft = self.bm.faces.layers.int.new("soft")

    def smooth(self, faces):
        """Marks faces for smooth shading (a rounded cover), kept through triangulation."""
        for f in faces:
            f[self.soft] = 1

    def paint(self, faces, colour):
        for f in faces:
            f[self.col] = colour + 1

    def fill(self, colour):
        """Paints every face created since the last fill."""
        for f in self.bm.faces:
            if f[self.col] == 0:
                f[self.col] = colour + 1

    def loft(self, rings, colour, caps=(True, True)):
        """Joins rings of equal length with quads and caps the ends. Returns (side faces, caps, ring verts)."""
        bm = self.bm
        vs = [[bm.verts.new(p) for p in ring] for ring in rings]
        n = len(rings[0])
        sides = []
        for a, b in zip(vs, vs[1:]):
            for i in range(n):
                j = (i + 1) % n
                sides.append(bm.faces.new((a[i], a[j], b[j], b[i])))
        cap_faces = []
        if caps[0]:
            cap_faces.append(bm.faces.new(list(reversed(vs[0]))))
        if caps[1]:
            cap_faces.append(bm.faces.new(vs[-1]))
        self.paint(sides + cap_faces, colour)
        return sides, cap_faces, vs

    def tube(self, stations, colour, profile, hint=X, caps=(True, True)):
        """stations: (centre, half-width, half-thickness); the width runs along `hint`."""
        rings = []
        pts = [Vector(s[0]) for s in stations]
        for i, (c, w, t) in enumerate(stations):
            tangent = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            u, v = frame(tangent, hint)
            rings.append([pts[i] + u * a + v * b for a, b in profile(w, t)])
        return self.loft(rings, colour, caps)

    def box(self, centre, size, colour, axes=(X, Y, Z), bevel=0.0):
        m = basis(centre, axes, size)
        verts = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        self.paint(faces, colour)
        if bevel > 0:
            self.bevel(faces, bevel, colour)
        return faces

    def cylinder(self, centre, axis, r1, r2, depth, sides, colour, bevel=0.0):
        rot = Z.rotation_difference(Vector(axis).normalized()).to_matrix().to_4x4()
        m = Matrix.Translation(Vector(centre)) @ rot
        verts = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r1,
                                      radius2=r2, depth=depth, matrix=m)["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        self.paint(faces, colour)
        if bevel > 0:
            self.bevel([f for f in faces if len(f.verts) > 4], bevel, colour)
        return faces

    def bevel(self, faces, offset, colour):
        edges = list({e for f in faces for e in f.edges})
        res = bmesh.ops.bevel(self.bm, geom=edges, offset=offset, offset_type="OFFSET", segments=1,
                              profile=0.5, affect="EDGES", clamp_overlap=True)
        self.paint(res["faces"], colour)

    def inset(self, face, thickness, depth, ring_colour, face_colour):
        res = bmesh.ops.inset_region(self.bm, faces=[face], thickness=thickness, depth=depth,
                                     use_even_offset=True)
        self.paint(res["faces"], ring_colour)
        self.paint([face], face_colour)

    def transform(self, matrix):
        bmesh.ops.transform(self.bm, matrix=matrix, verts=self.bm.verts)

    def to_object(self, name, fix_normals=True):
        bm = self.bm
        self.fill(DARK)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        for v in bm.verts:
            v.co = to_blender(v.co)
        if fix_normals:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = bool(f[self.soft])
            uv = swatch_uv(f[self.col] - 1)
            for loop in f.loops:
                loop[uv_layer].uv = uv
        return make_object(name, bm)


def make_object(name, bm):
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.meshes.remove(old.data)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def frame(tangent, hint):
    t = tangent.normalized()
    v = t.cross(hint)
    if v.length < 1e-6:
        v = t.cross(Y)
    v.normalize()
    return v.cross(t).normalized(), v


def basis(centre, axes, size):
    m = Matrix.Identity(4)
    for i in range(3):
        a = Vector(axes[i]).normalized() * size[i]
        for r in range(3):
            m[r][i] = a[r]
    for r in range(3):
        m[r][3] = centre[r]
    return m


def octagon(k=0.55):
    """A chamfered rectangle: k is how much of each side stays straight."""
    def profile(w, t):
        return [(w, -t * k), (w, t * k), (w * k, t), (-w * k, t), (-w, t * k), (-w, -t * k), (-w * k, -t),
                (w * k, -t)]
    return profile


def ngon(n, phase=0.0):
    def profile(w, t):
        return [(w * math.cos(phase + 2 * math.pi * i / n), t * math.sin(phase + 2 * math.pi * i / n))
                for i in range(n)]
    return profile


def polar(x, deg, r):
    """A point around the bar axis (through the origin along X): 0 deg = up, 90 deg = forward."""
    a = math.radians(deg)
    return Vector((x, r * math.cos(a), r * math.sin(a)))


def rounded_rect(cx, cy, z, w, h, r, steps=3):
    pts = []
    for qx, qy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = cx + qx * (w / 2 - r), cy + qy * (h / 2 - r)
        for i in range(steps):
            a = math.radians(start + 90 * i / (steps - 1))
            pts.append(Vector((ox + r * math.cos(a), oy + r * math.sin(a), z)))
    return pts


# ---------------------------------------------------------------- speedometer (the Dream's; every dial lies at its angle)

# The cluster as the rider sees it on a Honda underbone (the designer's photo from the seat, 2026-11-12): a large
# shield-shaped window lying in the handlebar cover, widest near its far edge and narrowing toward the rider.
DIAL_TILT = 75.0                                   # degrees the face leans back from vertical
DIAL_N = Vector((0, math.sin(math.radians(DIAL_TILT)), -math.cos(math.radians(DIAL_TILT))))   # out of the glass
DIAL_UP = X.cross(DIAL_N).normalized()             # "up" in the face's plane: away from the rider
DIAL_RIM = Vector((0.0, 1.045, 0.625))             # centre of the window, on the rim's plane
FACE_W, FACE_H = 0.21, 0.15                        # the face's bounding rectangle, the shape of SpeedoDial.png
FACE_TOP, FACE_BOTTOM = 0.075, 0.042               # half widths of the far edge and of the edge near the rider
FACE_SHOULDER = 0.3                                # where the window is widest, as a share of FACE_H / 2 above centre
FACE_CENTRE = DIAL_RIM - DIAL_N * 0.004            # the face's plane, sunk behind the rim
DIAL_PIVOT_UV = (0.0, -0.55)                       # the needle's pivot on the texture (x -2..2, same scale in y)
DIAL_CENTRE = (FACE_CENTRE + X * (DIAL_PIVOT_UV[0] * FACE_W / 4)
               + DIAL_UP * (DIAL_PIVOT_UV[1] * FACE_W / 4))            # the needle's pivot


def face_outline(grow=0.0, radius=0.014):
    """The window: a rounded six-sided shield in the face's plane, as (along X, along DIAL_UP) points,
    counter-clockwise."""
    wide, top, bottom, h = FACE_W / 2 + grow, FACE_TOP + grow, FACE_BOTTOM + grow, FACE_H / 2 + grow
    mid = FACE_SHOULDER * FACE_H / 2
    return round_corners([Vector((-bottom, -h)), Vector((bottom, -h)), Vector((wide, mid)), Vector((top, h)),
                          Vector((-top, h)), Vector((-wide, mid))], radius)


def round_corners(corners, radius):
    """Each corner of a polygon cut by `radius` along both its edges, with a point between."""
    pts = []
    for i, c in enumerate(corners):
        before, after = corners[i - 1], corners[(i + 1) % len(corners)]
        p1 = c + (before - c).normalized() * radius
        p2 = c + (after - c).normalized() * radius
        pts += [p1, c + ((p1 - c) + (p2 - c)) * 0.3, p2]
    return pts


def top_plane_y(z, rim=DIAL_RIM):
    """Height of a cover's top at depth z in the middle, where a dial lies flush in it (designer, 2026-11-15: every
    dial lies like the Cub's, in the top of the cover, never on a raised pod): the plane through rim - 9 mm, leaning
    back with the face. The face floats 5 mm over it inside its bezel."""
    p = rim - DIAL_N * 0.009
    return p.y + (z - p.z) * DIAL_UP.y / DIAL_UP.z


def flush_dial(b, outline, rim, plate=None, bezel=(METAL, 0.0045, 0.006, 4), plate_grow=0.012):
    """A dial window flush in the cover's top (see top_plane_y): an optional plate (the surround) just over the top
    and a bezel tube round the window. outline(grow) gives the window's (along X, along DIAL_UP) points."""
    top = rim - DIAL_N * 0.009
    if plate is not None:
        ring = [top - DIAL_N * 0.002 + X * u + DIAL_UP * v for u, v in outline(plate_grow)]
        b.loft([ring, [p + DIAL_N * 0.006 for p in ring]], plate)
    colour, w_n, w_plane, sides = bezel
    path = [top + DIAL_N * w_n + X * u + DIAL_UP * v for u, v in outline(w_plane * 0.5)]
    b.tube([(p, w_n, w_plane) for p in path + path[:2]], colour, ngon(sides, math.pi / sides), hint=DIAL_N,
           caps=(False, False))


def speedo_face(name="PlayerSpeedoFace", pts=None, centre=FACE_CENTRE, size=(FACE_W, FACE_H)):
    """The cluster's face alone: the window's outline with UVs 0..1 across its bounding rectangle, for the texture."""
    bm = bmesh.new()
    pts = pts or face_outline()
    w, h = size
    verts = [bm.verts.new(to_blender(centre + X * u + DIAL_UP * v)) for u, v in pts]
    face = bm.faces.new(verts)
    face.normal_update()
    if face.normal.dot(Vector(to_blender(DIAL_N))) < 0:
        face.normal_flip()
    face.smooth = False
    uv_layer = bm.loops.layers.uv.new("UVMap")
    lookup = {v: p for v, p in zip(verts, pts)}
    for loop in face.loops:
        u, v = lookup[loop.vert]
        loop[uv_layer].uv = (u / w + 0.5, v / h + 0.5)
    return make_object(name, bm)


def speedo_needle(name="PlayerSpeedoNeedle", length=0.052, colour=RED, cap_colour=BLACK):
    """Needle and hub cap built around the dial centre (the FBX origin), pointing along DIAL_UP at rest."""
    b = Builder()
    side = X
    n = DIAL_N
    base, tip = -DIAL_UP * 0.008, DIAL_UP * length
    z0, z1 = n * 0.0012, n * 0.0028
    ring = [base - side * 0.0032, tip - side * 0.0009, tip + side * 0.0009, base + side * 0.0032]
    b.loft([[p + z0 for p in ring], [p + z1 for p in ring]], colour)
    b.cylinder(n * 0.003, n, 0.006, 0.0045, 0.003, 8, cap_colour)
    return b.to_object(name)


# ---------------------------------------------------------------- the bike fronts

def cowl(b, rings_fn, xs, top_colour, low_colour, lens_test=None):
    sides, caps, _ = b.loft([rings_fn(x) for x in xs], low_colour)
    b.bm.normal_update()
    for f in sides + caps:
        c = f.calc_center_median()
        n = f.normal if f.normal.y > 0 else -f.normal   # winding is fixed later; judge by the up-facing side
        if (n.y > 0.5 and c.y > 0.95) or c.z < 0.49:        # the top, and the side the rider sees at a wide FOV
            b.paint([f], top_colour)
        if lens_test and lens_test(f, c):
            b.paint([f], METAL if c.y > 0.965 else OFF_WHITE)   # chrome rim over the headlight lens


def dream_ring(x):
    """Dream handlebar cowl: squarish, its top the plane the dial lies flush in, headlight in the front face. Full
    height across the dial, falling away over the last 8.5 cm to the switch housings."""
    s = max(0.0, (abs(x) - 0.12) / 0.085)
    pts = [(0.47, 0.915), (0.445, 0.965), (0.46, 0.995), (0.50, top_plane_y(0.50)), (0.715, top_plane_y(0.715)),
           (0.765, 1.045), (0.805, 1.005), (0.818, 0.955), (0.80, 0.90), (0.62, 0.885)]
    ring = []
    for z, y in pts:
        if z > BAR_Z:
            z = BAR_Z + (z - BAR_Z) * (1 - 0.42 * s ** 3)
        else:
            z -= 0.03 * s * s
        y = 0.90 + (y - 0.90) * (1 - 0.22 * s ** 3)
        ring.append(Vector((x, y, z)))
    return ring


def mirror_frame(s, style=""):
    """Rotation and centre of a mirror head: turned 20 deg in toward the rider and tilted 8 deg up."""
    rot = Matrix.Rotation(math.radians(20 * s), 3, "Y") @ Matrix.Rotation(math.radians(8), 3, "X")
    c = MIRROR_STYLES[style]["centre"]
    return rot, Vector((s * c.x, c.y, c.z))


def mirror_mount(s, style=""):
    rot, centre = mirror_frame(s, style)
    return centre + rot @ Vector((0, -MIRROR_STYLES[style]["drop"], 0.05))


def bar_controls(b, s, stalk_colour, style="", housing=BLACK, tab=None, button=None, housing_size=(0.036, 0.056, 0.058)):
    """Switch housing, lever perch, brake lever, bar end and mirror stalk on side s (+1 right, -1 left). `tab`
    colours the switch tabs (default: a red starter, a chrome indicator switch); `button` the left one alone."""
    def m(v):
        return Vector((s * v[0], v[1], v[2]))

    b.box(m((0.218, BAR_Y + 0.003, BAR_Z + 0.002)), housing_size, housing, bevel=0.008)
    if s > 0:
        b.box(m((0.226, 1.008, 0.519)), (0.014, 0.012, 0.008), tab or RED, bevel=0.002)          # starter
    else:
        b.box(m((0.226, 1.012, 0.52)), (0.016, 0.008, 0.010), button or tab or METAL, bevel=0.002)   # indicator
        b.box(m((0.226, 0.99, 0.522)), (0.014, 0.01, 0.007), DARK, bevel=0.002)                 # horn
    # perch clamp and brake lever (in front of the fingers)
    b.box(m((0.222, 1.0, 0.592)), (0.03, 0.03, 0.03), METAL, bevel=0.005)
    b.tube([(m((0.226, 1.0, 0.598)), 0.009, 0.006), (m((0.255, 1.0, 0.612)), 0.008, 0.005),
            (m((0.30, 0.997, 0.616)), 0.007, 0.004), (m((0.352, 0.994, 0.61)), 0.008, 0.005)],
           METAL, octagon(), hint=Y)
    # bar end weight
    b.cylinder(m((GRIP_OUT + 0.012, BAR_Y, BAR_Z)), X, 0.017, 0.014, 0.022, 8, METAL, bevel=0.003)
    top = mirror_mount(s, style)
    if style == "Vision":   # the Vision's mirrors stand on the bar ends: a short stalk up and out from the weight
        b.tube([(m((GRIP_OUT + 0.016, BAR_Y + 0.012, BAR_Z + 0.004)), 0.008, 0.008),
                (m((GRIP_OUT + 0.04, BAR_Y + 0.07, BAR_Z + 0.02)), 0.007, 0.007),
                (top + Vector((-s * 0.015, -0.01, 0)), 0.0065, 0.0065), (top, 0.0065, 0.0065)], stalk_colour, ngon(6),
               hint=Z)
        return
    if style == "Cub":      # the reference: a thin straight grey stalk from the housing up to the mirror
        b.tube([(m((0.226, BAR_Y + 0.03, BAR_Z + 0.03)), 0.0085, 0.0085), (top, 0.0075, 0.0075)], stalk_colour,
               ngon(6), hint=Z)
        return
    # chrome mirror stalk from the clamp: up, then out to the back of the mirror head
    b.box(m((0.222, 1.022, 0.59)), (0.022, 0.016, 0.022), METAL, bevel=0.004)
    b.tube([(m((0.222, 1.02, 0.59)), 0.0075, 0.0075), (m((0.228, 1.08, 0.595)), 0.007, 0.007),
            (m((0.27, 1.12, 0.61)), 0.0065, 0.0065), (top + Vector((-s * 0.02, 0, 0)), 0.006, 0.006),
            (top + Vector((s * 0.005, 0, 0)), 0.006, 0.006)], stalk_colour, ngon(6), hint=Z)


def front_body(b, shield_colour, fender_colour, shield_width, fork_colour=METAL):
    """Leg shield as wide as the handlebar cover (it closes the bottom of the rider's view at a wide FOV), floorboard
    and the front mudguard."""
    def ring(x):
        s = abs(x) / shield_width
        pts = [(0.40, 0.88), (0.56, 0.89), (0.70, 0.80), (0.70, 0.55), (0.55, 0.30), (0.30, 0.27),
               (0.30, 0.55), (0.36, 0.78)]
        return [Vector((x, y, z if z < 0.45 else 0.45 + (z - 0.45) * (1 - 0.5 * s * s))) for z, y in pts]
    xs = (-shield_width, -shield_width * 0.6, 0.0, shield_width * 0.6, shield_width)
    sides, caps, _ = b.loft([ring(x) for x in xs], shield_colour)
    b.bm.normal_update()
    for f in sides + caps:
        if f.calc_center_median().z < 0.33:
            b.paint([f], DARK)
    b.box((0, 0.285, 0.0), (0.32, 0.04, 0.56), DARK, bevel=0.01)           # step-through floor
    b.box((0, 0.307, 0.0), (0.28, 0.01, 0.5), BLACK)                       # rubber mat
    hub = Vector((0, 0.28, 0.86))
    b.tube([(hub + Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a)))) * 0.31, 0.055, 0.008)
            for a in (-25, 5, 35, 65, 95)], fender_colour, octagon(0.8))
    # fork legs from the cowl down to the hub
    for s in (1, -1):
        b.tube([((s * 0.08, 0.90, 0.70), 0.016, 0.016), ((s * 0.08, 0.28, 0.86), 0.014, 0.014)], fork_colour,
               ngon(6), hint=Z)


def bike_front_dream():
    b = Builder()
    # the handlebar cover is dark plastic all round the cluster, as from the seat of a real one; the body colour
    # shows on the leg shield below it
    cowl(b, dream_ring, [-0.205, -0.18, -0.15, -0.12, 0.0, 0.12, 0.15, 0.18, 0.205], DARK, DARK,
         lens_test=lambda f, c: abs(c.x) < 0.12 and c.z > 0.79 and 0.91 < c.y < 1.0)
    # the cluster lies flush in the top, like the Cub's (designer, 2026-11-15): a black surround and a thin chrome rim
    flush_dial(b, lambda g: face_outline(grow=g), DIAL_RIM, plate=BLACK, bezel=(METAL, 0.0045, 0.006, 4))
    # Honda-style wing badge on the nose
    b.box((0, 1.027, 0.787), (0.05, 0.006, 0.022), METAL,
          axes=(X, Vector((0, 0.74, 0.67)), Vector((0, -0.67, 0.74))), bevel=0.002)
    for s in (1, -1):
        bar_controls(b, s, METAL)
    front_body(b, BODY, BODY, 0.19)
    return b.to_object("PlayerBikeFront")


# The Cub from the seat, shaped as the designer's reference image (Docs/references/reference_hud.jpg, 2026-11-22): a
# big smooth rounded dome in the body colour (the paint layer the player can change, BodyPaint), wide, with a round
# cream dial in the top centre under a thick bezel of the body colour, a small round orange lamp on each upper corner,
# the grey bar coming out of its sides to chunky grey switch housings, and a neck of the body colour falling to the
# floor between the hands. No basket in the rider's view. The dial lies like every other dial (DIAL_TILT).
CUB_HALF = 0.18                                   # the dome's ends, where the bar comes out
CUB_CZ, CUB_CY, CUB_HZ, CUB_HY = 0.665, 1.02, 0.14, 0.08   # the middle section: centre (z, y) and half sizes
CUB_BELLY = 0.8                                   # the underside is flatter than the top
CUB_PLATEAU = 0.85                                # share of the half width that keeps the full section
CUB_SLEEVE = 0.016                                # the dome closes round the bar at its ends
CUB_TILT = math.radians(90.0 - DIAL_TILT)         # the dome leans back with the dial, which lies in its top
CUB_TOP = Vector((0, CUB_CY + CUB_HY * math.cos(CUB_TILT), CUB_CZ - CUB_HY * math.sin(CUB_TILT)))
CUB_RIM = CUB_TOP + DIAL_N * 0.009                # the bezel's top plane: the window sits just under it
CUB_DIAL_R = 0.066                                # the cream face's radius
CUB_FACE_W = CUB_FACE_H = 2 * CUB_DIAL_R          # the face's bounding square, the shape of SpeedoDialCub.png
CUB_FACE_CENTRE = CUB_RIM - DIAL_N * 0.004
CUB_SWEEP = 120.0                                 # degrees from 0 to 120 km/h: CockpitCub's Cockpit._speedoSweep
CUB_DIAL_CENTRE = CUB_FACE_CENTRE                 # the needle's pivot: the dial's middle (build_speedo_dial.py)


def cub_outline(grow=0.0, n=32):
    """The Cub's round window, as (along X, along DIAL_UP) points, counter-clockwise."""
    r = CUB_DIAL_R + grow
    return [Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)]


def cub_section(x, n=16, half=CUB_HALF, middle=(CUB_CZ, CUB_CY, CUB_HZ, CUB_HY), plateau=CUB_PLATEAU, power=0.8,
                belly=CUB_BELLY, nose=0.0, sleeve=0.042):
    """The cover's cross-section at x: a rounded box, its middle leaning back with the dial, shrinking toward the
    ends into a sleeve round the bar (`sleeve`: its half size). The Vision's shell uses it too: rounder (power 1) and pointed in plan (nose)."""
    s = max(0.0, min(1.0, (abs(x) / half - plateau) / (1 - plateau)))
    e = s * s * (3 - 2 * s)

    def lerp(a, b):
        return a + (b - a) * e
    cz, cy, hz, hy = lerp(middle[0], BAR_Z), lerp(middle[1], BAR_Y), lerp(middle[2], sleeve), lerp(middle[3], sleeve)
    t = CUB_TILT * (1 - e)
    point = 1 - nose * (abs(x) / half) ** 1.5
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, sn = math.cos(a), math.sin(a)
        dz = hz * math.copysign(abs(c) ** power, c) * (point if c > 0 else 1)
        dy = hy * math.copysign(abs(sn) ** power, sn) * (1 if sn > 0 else belly)
        ring.append(Vector((x, cy + dz * math.sin(t) + dy * math.cos(t), cz + dz * math.cos(t) - dy * math.sin(t))))
    return ring


def cub_dome(x, n=32):
    """The Cub's section with its top lowered toward the ends, so the dome's top is an arch over the dial seen from
    the seat (the reference) while its lower body stays wide."""
    ring = cub_section(x, n, sleeve=CUB_SLEEVE, power=0.9)
    centre = (ring[0] + ring[n // 2]) / 2               # the points at angle 0 and 180 deg lie on the centre line
    t = CUB_TILT * (1 - min(1.0, abs(x) / CUB_HALF))
    up = Vector((0, math.cos(t), -math.sin(t)))
    keep = 1 - 0.55 * min(1.0, abs(x) / CUB_HALF) ** 2.5
    for i in range(1, n // 2):                          # the upper half
        ring[i] = ring[i] - up * ((ring[i] - centre).dot(up) * (1 - keep))
    return ring


def cub_lamp(b, s):
    """A small round orange lamp on the dome's upper corner, a low dome facing up and forward."""
    x = s * 0.15
    top = max(cub_dome(x), key=lambda p: p.y)                      # the upper corner
    axis = Vector((s * 0.3, 0.8, 0.5)).normalized()
    b.smooth(b.cylinder(top + axis * 0.004, axis, 0.022, 0.012, 0.018, 16, ORANGE))


def neck_ring(y, hw, z, hz):
    return [Vector((hw * math.cos(a), y, z + hz * math.sin(a))) for a in (2 * math.pi * k / 16 for k in range(16))]


def bike_front_cub():
    b = Builder()
    xs = [0.0, 0.03, 0.06, 0.08, 0.1, 0.115, 0.13, 0.142, 0.152, 0.16, 0.166, 0.171, CUB_HALF]
    sides, _, _ = b.loft([cub_dome(x) for x in [-x for x in reversed(xs[1:])] + xs], CUB_BODY)
    b.smooth(sides)
    # the neck: the steering cover falling from under the dome to the floor between the hands
    sides, _, _ = b.loft([neck_ring(0.97, 0.15, 0.64, 0.1), neck_ring(0.9, 0.14, 0.63, 0.09),
                          neck_ring(0.75, 0.11, 0.66, 0.07)], CUB_BODY)
    b.smooth(sides)
    # the round headlight in the front of the dome, with a chrome rim and lens
    front = CUB_CZ + CUB_HZ * math.cos(CUB_TILT)
    faces = b.cylinder((0, CUB_CY + 0.005, front - 0.012), Z, 0.062, 0.058, 0.05, 16, CUB_BODY)
    b.bm.normal_update()
    lens = max((f for f in faces if len(f.verts) > 4), key=lambda f: f.calc_center_median().z)
    b.inset(lens, 0.01, 0.0, METAL, METAL)
    b.inset(lens, 0.003, -0.004, OFF_WHITE, OFF_WHITE)
    # the dial's thick bezel of the body colour, a thin black ring inside it
    path = [CUB_RIM - DIAL_N * 0.006 + X * u + DIAL_UP * v for u, v in cub_outline(grow=0.016)]
    b.smooth(b.tube([(p, 0.016, 0.017) for p in path + path[:2]], CUB_BODY, ngon(8, math.pi / 8), hint=DIAL_N,
                    caps=(False, False))[0])
    path = [CUB_RIM - DIAL_N * 0.003 + X * u + DIAL_UP * v for u, v in cub_outline(grow=0.002)]
    b.tube([(p, 0.004, 0.003) for p in path + path[:2]], BLACK, ngon(4, math.pi / 4), hint=DIAL_N,
           caps=(False, False))
    for s in (1, -1):
        cub_lamp(b, s)
        # the grey bar out of the dome's side to the switch housing
        b.tube([((s * 0.14, BAR_Y, BAR_Z), 0.012, 0.012), ((s * 0.205, BAR_Y, BAR_Z), 0.012, 0.012)], METAL,
               ngon(8), hint=Y)
        bar_controls(b, s, METAL, style="Cub", housing=METAL, tab=RED, button=YELLOW,
                     housing_size=(0.05, 0.066, 0.07))
    front_body(b, CREAM, CUB_BODY, 0.25, fork_colour=CUB_BODY)
    return b.to_object("PlayerBikeFrontCub")


def dial_pivot(centre, size, pivot_uv):
    """The needle's pivot: pivot_uv on the texture (x -2..2, the same scale in y) mapped onto the face."""
    return centre + X * (pivot_uv[0] * size[0] / 4) + DIAL_UP * (pivot_uv[1] * size[0] / 4)


# The Wave (Wave Alpha / RSX) from the seat: an angular plastic handlebar cover in the body colour, its nose a V in
# plan with the turn signals in the front corners and the headlight in the front face; a fan-shaped speedometer with
# a sweeping 180 deg scale in a smoked surround, lying flush in the top like the Cub's; sticker stripes along the
# top; black stalks and switch gear; the black inner leg shield.
WAVE_HALF = 0.21
WAVE_FACE_W, WAVE_FACE_H = 0.19, 0.11             # the shape of SpeedoDialWave.png (512 x 296)
WAVE_FACE_NEAR = 0.068                            # half width of the edge near the rider
WAVE_FACE_CENTRE = DIAL_RIM - DIAL_N * 0.004
WAVE_PIVOT_UV = (0.0, -0.45)                      # keep equal to build_speedo_dial.py's Wave pivot
WAVE_SWEEP = 180.0
WAVE_DIAL_CENTRE = dial_pivot(WAVE_FACE_CENTRE, (WAVE_FACE_W, WAVE_FACE_H), WAVE_PIVOT_UV)


def wave_outline(grow=0.0, radius=0.012):
    """A fan: narrow at the rider's edge, widest across the middle, the far edge an arc."""
    w, near, h = WAVE_FACE_W / 2 + grow, WAVE_FACE_NEAR + grow, WAVE_FACE_H / 2 + grow
    return round_corners([Vector((-near, -h)), Vector((near, -h)), Vector((w, 0.0)), Vector((w * 0.82, h * 0.72)),
                          Vector((w * 0.42, h)), Vector((-w * 0.42, h)), Vector((-w * 0.82, h * 0.72)),
                          Vector((-w, 0.0))], radius)


def wave_ring(x):
    """The Wave's cover at x: flat top round the dial, a sharp nose that sweeps back toward the ends (a V in plan)."""
    s = max(0.0, (abs(x) - 0.12) / (WAVE_HALF - 0.12))
    pts = [(0.475, 0.918), (0.45, 0.972), (0.50, top_plane_y(0.50)), (0.735, top_plane_y(0.735)), (0.80, 1.035),
           (0.84, 0.965), (0.815, 0.90), (0.64, 0.882)]
    ring = []
    for z, y in pts:
        if z > 0.6:
            z -= 0.13 * s * (z - 0.6) / 0.24
        elif z < BAR_Z:
            z -= 0.03 * s * s
        y = 0.90 + (y - 0.90) * (1 - 0.3 * s * s)
        ring.append(Vector((x, y, z)))
    return ring


def bike_front_wave():
    b = Builder()
    xs = [-WAVE_HALF, -0.165, -0.12, 0.0, 0.12, 0.165, WAVE_HALF]
    sides, caps, _ = b.loft([wave_ring(x) for x in xs], WAVE_BODY)
    b.bm.normal_update()
    for f in sides + caps:
        c, n = f.calc_center_median(), f.normal if f.normal.y > 0 else -f.normal
        if c.z < 0.49 or c.y < 0.905:                         # the rider's side and the underside: black plastic
            b.paint([f], BLACK)
        elif abs(c.x) < 0.1 and c.z > 0.79 and 0.91 < c.y < 1.0:
            b.paint([f], OFF_WHITE)                           # the headlight across the nose
        elif 0.12 < abs(c.x) < 0.165 and f.normal.y ** 2 > 0.5:
            b.paint([f], OFF_WHITE)                           # sticker stripes along the top
    flush_dial(b, lambda g: wave_outline(grow=g), DIAL_RIM, plate=GLASS, plate_grow=0.02,
               bezel=(BLACK, 0.004, 0.006, 4))
    for s in (1, -1):                                         # turn signals set into the front corners
        corner = wave_ring(s * 0.19)
        tip = max(corner, key=lambda p: p.z)
        b.box(tip + Vector((-s * 0.004, 0.01, -0.012)), (0.045, 0.026, 0.03), ORANGE,
              axes=(Vector((1, 0, -s * 1.3)), Y, Vector((s * 1.3, 0, 1))), bevel=0.004)
        bar_controls(b, s, BLACK)
    front_body(b, BLACK, WAVE_BODY, 0.19, fork_colour=DARK)
    return b.to_object("PlayerBikeFrontWave")


# The Vision from the seat: a smooth rounded shell, two-tone (the body colour on top, dark grey below and on the
# rider's side), its nose pointed in plan with the headlight in it; a round speedometer with a small LCD window lying
# in the top like the Cub's; mirrors on the bar ends; the white inner leg shield.
VISION_MIDDLE = (0.64, 0.975, 0.18, 0.068)       # centre (z, y) and half sizes of the middle section
VISION_HALF = 0.225
VISION_TOP = Vector((0, VISION_MIDDLE[1] + VISION_MIDDLE[3] * math.cos(CUB_TILT),
                     VISION_MIDDLE[0] - VISION_MIDDLE[3] * math.sin(CUB_TILT)))
VISION_RIM = VISION_TOP + DIAL_N * 0.009
VISION_FACE_W, VISION_FACE_H = 0.16, 0.128        # the shape of SpeedoDialVision.png (512 x 410)
VISION_FACE_CENTRE = VISION_RIM - DIAL_N * 0.004
VISION_PIVOT_UV = (0.0, 0.15)                     # keep equal to build_speedo_dial.py's Vision pivot
VISION_SWEEP = 240.0
VISION_DIAL_CENTRE = dial_pivot(VISION_FACE_CENTRE, (VISION_FACE_W, VISION_FACE_H), VISION_PIVOT_UV)


def vision_outline(grow=0.0, n=24):
    """A rounded oval (a superellipse), as (along X, along DIAL_UP) points."""
    a, b = VISION_FACE_W / 2 + grow, VISION_FACE_H / 2 + grow
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        pts.append(Vector((a * math.copysign(abs(c) ** 0.8, c), b * math.copysign(abs(s) ** 0.8, s))))
    return pts


def vision_section(x):
    return cub_section(x, 20, VISION_HALF, VISION_MIDDLE, 0.45, 1.0, 0.75, nose=0.45)


def bike_front_vision():
    b = Builder()
    n = 20
    xs = [0.0, 0.05, 0.1, 0.13, 0.16, 0.185, 0.205, VISION_HALF]
    xs = [-x for x in reversed(xs[1:])] + xs
    sides, _, _ = b.loft([vision_section(x) for x in xs], VISION_BODY)
    for k, f in enumerate(sides):                             # by where each face lies round the section
        a = 2 * math.pi * (k % n + 0.5) / n
        c, sn = math.cos(a), math.sin(a)
        x = abs(f.calc_center_median().x)
        if sn < -0.15 or c < -0.6:
            b.paint([f], DARK)                                # the lower half and the rider's side
        elif c > 0.75 and x < 0.11:
            b.paint([f], OFF_WHITE if sn < 0.3 else METAL)    # the headlight, a chrome strip over it
    flush_dial(b, lambda g: vision_outline(grow=g), VISION_RIM, plate=BLACK, plate_grow=0.008,
               bezel=(METAL, 0.005, 0.007, 6))
    for s in (1, -1):
        bar_controls(b, s, BLACK, style="Vision", housing=DARK)
    front_body(b, OFF_WHITE, VISION_BODY, 0.25, fork_colour=DARK)
    return b.to_object("PlayerBikeFrontVision")


# ---------------------------------------------------------------- mirrors

# The frame every cockpit shares, so no bike sees more or less (designer, 2026-11-13): the mirrors' centre
# (MIRROR_CENTRE) and glass area (the Dream's GLASS_SIZE). The Cub's 20-sided disc of that area:
CUB_GLASS_D = 2 * math.sqrt(GLASS_SIZE[0] * GLASS_SIZE[1] / (10 * math.sin(math.pi / 10)))
# The Vision's oval (a 20-sided ellipse twice as wide as high) of that area:
VISION_GLASS = (2 * math.sqrt(2 * GLASS_SIZE[0] * GLASS_SIZE[1] / (10 * math.sin(math.pi / 10))),
                math.sqrt(2 * GLASS_SIZE[0] * GLASS_SIZE[1] / (10 * math.sin(math.pi / 10))))
# Dream/Wave: a rounded oblong head; Cub: a big round one; Vision: an oval. drop: the stalk's joint under the centre.
MIRROR_STYLES = {
    "": {"centre": MIRROR_CENTRE, "size": (0.23, 0.13), "radius": 0.045, "glass": GLASS_SIZE, "opening": 0.03,
         "drop": 0.035},
    "Cub": {"centre": MIRROR_CENTRE, "size": (CUB_GLASS_D + 0.02,) * 2, "radius": (CUB_GLASS_D + 0.02) / 2,
            "glass": (CUB_GLASS_D, CUB_GLASS_D), "opening": CUB_GLASS_D / 2, "drop": 0.05},
    "Vision": {"centre": MIRROR_CENTRE, "size": (VISION_GLASS[0] + 0.022, VISION_GLASS[1] + 0.022),
               "radius": (VISION_GLASS[1] + 0.022) / 2, "glass": VISION_GLASS, "opening": VISION_GLASS[1] / 2,
               "drop": 0.04},
}


def mirror_head(s, style):
    """Housing with an open front for the glass, built facing -Z then turned toward the rider."""
    b = Builder()
    st = MIRROR_STYLES[style]
    gw, gh = st["glass"]
    w, h = st["size"]
    steps = 4 if style == "" else 6
    opening = rounded_rect(0, 0, 0.0, gw, gh, st["opening"], steps=steps)
    recess = [p + Vector((0, 0, 0.004)) for p in opening]
    lip = rounded_rect(0, 0, -0.004, w, h, st["radius"], steps=steps)

    def scaled(k, dz, drop=0.0):
        return [Vector((p.x * k, p.y * k - drop, dz)) for p in lip]
    rings = [recess, [p + Vector((0, 0, -0.004)) for p in opening], lip, scaled(1.03, 0.02),
             scaled(0.85, 0.048, 0.006), scaled(0.45, 0.064, 0.012)]
    n = len(lip)
    sides, caps, _ = b.loft(rings, BLACK)
    b.paint(sides[:n] + caps[:1], GLASS)       # recess wall and back, hidden behind the glass
    b.paint(sides[n:2 * n], BLACK if style == "Cub" else DARK)   # the front lip (the Cub's: a black rim)
    rot, centre = mirror_frame(s, style)
    b.transform(Matrix.Translation(centre) @ rot.to_4x4())
    return b.to_object(f"PlayerMirror{style}{'R' if s > 0 else 'L'}")


def mirror_glass(s, style=""):
    """The glass, UVs 0..1 across its bounding rectangle (the render texture). The Cub's is a disc."""
    gw, gh = MIRROR_STYLES[style]["glass"]
    rot, centre = mirror_frame(s, style)
    if style == "":
        local = [(-gw / 2, -gh / 2), (gw / 2, -gh / 2), (gw / 2, gh / 2), (-gw / 2, gh / 2)]
    else:
        local = [(gw / 2 * math.cos(2 * math.pi * i / 20), gh / 2 * math.sin(2 * math.pi * i / 20))
                 for i in range(20)]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    corners = [centre + rot @ Vector((x, y, 0)) for x, y in local]
    verts = [bm.verts.new(to_blender(c)) for c in corners]
    face = bm.faces.new(verts)
    face.normal_update()
    if face.normal.dot(Vector(to_blender(rot @ -Z))) < 0:
        face.normal_flip()
    face.smooth = False
    uvs = {v: (x / gw + 0.5, y / gh + 0.5) for v, (x, y) in zip(verts, local)}
    for loop in face.loops:
        loop[uv_layer].uv = uvs[loop.vert]
    return make_object("PlayerMirrorGlass" + style + ("R" if s > 0 else "L"), bm), corners, rot @ -Z


# ---------------------------------------------------------------- grips (built around the throttle pivot)

def grip(b):
    half = (GRIP_OUT - GRIP_IN) / 2
    rings = []
    n = 12
    for x, r, ridge in ((-half - 0.002, 0.025, 0), (-half + 0.006, 0.025, 0), (-half + 0.008, 0.019, 0),
                        (-half + 0.02, 0.0205, 1), (0.0, 0.0215, 1), (half - 0.02, 0.0205, 1),
                        (half - 0.004, 0.019, 0), (half, 0.016, 0)):
        ring = []
        for i in range(n):
            rr = r + (0.0025 if ridge and i % 2 == 0 else 0.0)
            ring.append(polar(x, 360 * i / n, rr))
        rings.append(ring)
    sides, caps, _ = b.loft(rings, BLACK)
    b.paint(sides[:2 * n] + caps[:1], DARK)      # flange


def throttle():
    b = Builder()
    grip(b)
    return b.to_object("PlayerThrottle")


def grip_left():
    b = Builder()
    grip(b)
    b.transform(Matrix.Translation(Vector((-THROTTLE_PIVOT.x, BAR_Y, BAR_Z))) @ Matrix.Diagonal((-1, 1, 1, 1)))
    return b.to_object("PlayerGripLeft")


# ---------------------------------------------------------------- hands (right hand, relative to the pivot)

def hand(b):
    oct_ = octagon(0.5)
    # back of the hand / palm: wraps the back and top of the grip, from the wrist to the knuckles
    b.tube([((0.004, 0.032, -0.105), 0.032, 0.025), ((0.0, 0.026, -0.066), 0.041, 0.024),
            (polar(0.0, -60, 0.042), 0.048, 0.022), (polar(0.0, -20, 0.043), 0.049, 0.02),
            (polar(0.002, 18, 0.037), 0.047, 0.016)], SKIN, oct_)
    # four fingers curled over the top and down the front of the grip; index finger inboard (-x)
    fingers = [(-0.036, 0.0105, 1.0, 0), (-0.012, 0.011, 1.04, 0), (0.012, 0.0105, 1.0, 0),
               (0.035, 0.0092, 0.86, 1)]
    for x, w, length, shorter in fingers:
        angles = [12, 45, 80, 118, 152, 172][:6 - shorter]
        thick = [0.025, 0.026, 0.023, 0.023, 0.02, 0.016]
        stations = []
        for i, a in enumerate(angles):
            a = 12 + (a - 12) * length
            t = thick[i] / 2
            knuckle = 1.12 if i in (1, 3) else 1.0
            stations.append((polar(x, a, 0.0205 + t), w * (1.0 - 0.05 * i) * knuckle, t * knuckle))
        b.tube(stations, SKIN, oct_)
    # thumb: from the inner side of the palm, resting on top of the grip toward the switches
    b.tube([(polar(-0.034, -55, 0.044), 0.014, 0.017), (polar(-0.05, -25, 0.04), 0.0125, 0.0135),
            (polar(-0.057, 5, 0.036), 0.0115, 0.012), (polar(-0.058, 28, 0.034), 0.0095, 0.01)],
           SKIN, oct_, hint=Y)


ELBOW = Vector((-0.03, -0.11, -0.52))


def bare_arm(b):
    path = [((0.004, 0.032, -0.10), 0.031, 0.026), ((0.0, 0.02, -0.2), 0.036, 0.031),
            ((-0.012, -0.03, -0.34), 0.041, 0.037), (ELBOW + Vector((0, 0.02, 0.06)), 0.045, 0.041)]
    b.tube(path, SKIN, octagon(0.5), hint=X)
    # short shirt sleeve at the elbow
    sleeve = [(ELBOW + Vector((0, 0.025, 0.07)), 0.058, 0.055), (ELBOW + Vector((0, 0.0, -0.04)), 0.064, 0.062),
              (ELBOW + Vector((0, -0.03, -0.14)), 0.066, 0.064)]
    b.tube(sleeve, NAVY, octagon(0.6), hint=X)


def poncho_sleeve(b, colour, inner_colour, seed):
    """A loose bat-wing raincoat sleeve: wide, drooping, crumpled, ending at the wrist."""
    rnd = random.Random(seed)
    n = 11
    path = [((0.006, 0.034, -0.062), 0.047, 0.047), ((0.0, 0.022, -0.15), 0.066, 0.068),
            ((-0.008, 0.0, -0.25), 0.082, 0.09), ((-0.018, -0.035, -0.36), 0.096, 0.115),
            ((-0.028, -0.075, -0.47), 0.108, 0.14), ((-0.032, -0.11, -0.58), 0.115, 0.155),
            ((-0.032, -0.14, -0.70), 0.118, 0.16)]
    rings = []
    for k, (c, w, h) in enumerate(path):
        c = Vector(c)
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n + 0.15 * k
            ca, sa = math.cos(a), math.sin(a)
            hw = w * (1.25 if ca > 0 and sa < 0.3 else 1.0)        # the wing drapes to the outside
            hh = h * (1.45 if sa < 0 else 1.0)                      # and droops under the arm
            j = 1.0 + (rnd.uniform(-0.13, 0.13) if k > 0 else rnd.uniform(-0.06, 0.06))
            p = c + Vector((hw * ca * j, hh * sa * j, 0))
            if k == 0:
                p.z += 0.03 * sa                                    # cuff top hangs forward over the hand
            else:
                p.z += rnd.uniform(-0.012, 0.012)
            ring.append(p)
        rings.append(ring)
    cuff = rings[0]
    c0 = Vector(path[0][0])
    inner = [c0 + (p - c0) * 0.72 for p in cuff]
    deep = [p + Vector((0, -0.004, -0.045)) for p in inner]
    sides, caps, _ = b.loft([deep, inner] + rings, colour, caps=(True, True))
    b.paint(sides[:n] + caps[:1], inner_colour)


def hand_piece(name, side, coat):
    b = Builder()
    hand(b)
    if coat is None:
        bare_arm(b)
    else:
        colour, inner, seed = coat
        poncho_sleeve(b, colour, inner, seed + (0 if side > 0 else 7))
    if side < 0:
        b.transform(Matrix.Translation(Vector((-THROTTLE_PIVOT.x, BAR_Y, BAR_Z))) @ Matrix.Diagonal((-1, 1, 1, 1)))
    return b.to_object(name)


COATS = {"Bare": None, "RaincoatBlue": (COAT_BLUE, BLUE, 11), "RaincoatYellow": (COAT_YELLOW, YELLOW, 23)}


# ---------------------------------------------------------------- export and preview

def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


# Each cockpit's own pieces, by the suffix of their names: the dial's pivot, sweep and texture, and its mirror style.
BIKES = {
    "": {"pivot": DIAL_CENTRE, "sweep": 200.0, "dial": DIAL_PATH, "mirror": ""},
    "Cub": {"pivot": CUB_DIAL_CENTRE, "sweep": CUB_SWEEP, "dial": CUB_DIAL_PATH, "mirror": "Cub"},
    "Wave": {"pivot": WAVE_DIAL_CENTRE, "sweep": WAVE_SWEEP, "dial": WAVE_DIAL_PATH, "mirror": ""},
    "Vision": {"pivot": VISION_DIAL_CENTRE, "sweep": VISION_SWEEP, "dial": VISION_DIAL_PATH, "mirror": "Vision"},
}


def place_pivots(objects):
    """Preview and frame check only (after export): the pieces exported with their own pivots, put where the prefab
    holds them."""
    for obj in objects.values():
        if obj.name == "PlayerThrottle" or obj.name.startswith("HandRight"):
            obj.location = to_blender(THROTTLE_PIVOT)
        elif obj.name.startswith("PlayerSpeedoNeedle"):
            obj.location = to_blender(BIKES[obj.name[len("PlayerSpeedoNeedle"):]]["pivot"])


def shown(name, bike, coat="Bare"):
    """Whether a piece belongs to this cockpit (and this coat's arms)."""
    for prefix in ("HandLeft", "HandRight"):
        if name.startswith(prefix):
            return name[len(prefix):] == coat
    for prefix in ("PlayerBikeFront", "PlayerSpeedoFace", "PlayerSpeedoNeedle"):
        if name.startswith(prefix):
            return name == prefix + bike
    if name.startswith("PlayerMirror"):
        return name.replace("Glass", "")[len("PlayerMirror"):-1] == BIKES[bike]["mirror"]
    return True


def hidden_share(objects, bike, fov=82.0, columns=48, rows=27):
    """CockpitViewTests.HiddenShare: the share of a 16:9 view at the fast FOV that the bike, mirrors and dial cover."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    verts, polys = [], []
    for obj in objects.values():
        if obj.name.startswith("Hand") or not shown(obj.name, bike):
            continue
        base = len(verts)
        verts += [obj.matrix_world @ v.co for v in obj.data.vertices]
        polys += [[base + i for i in p.vertices] for p in obj.data.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    up = math.tan(math.radians(fov / 2))
    side = up * 16 / 9
    eye = Vector(to_blender((0, EYE_HEIGHT, 0)))
    hits = 0
    for c in range(columns):
        for r in range(rows):
            d = (((c + 0.5) / columns * 2 - 1) * side, ((r + 0.5) / rows * 2 - 1) * up, 1.0)
            if tree.ray_cast(eye, Vector(to_blender(d)))[0] is not None:
                hits += 1
    return hits / (columns * rows)


def preview(objects, out_dir, bikes):
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    palette = bpy.data.materials.new("PreviewPalette")
    palette.use_backface_culling = True
    nodes = palette.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE_PATH)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.7
    palette.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    glass = bpy.data.materials.new("PreviewGlass")
    glass.diffuse_color = (0.8, 0.8, 0.82, 1)
    glass.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.77, 0.8, 1)
    for obj in objects.values():
        obj.data.materials.clear()
        obj.data.materials.append(glass if "Glass" in obj.name else palette)

    # a road to judge the framing against
    road = Builder()
    road.box((0, -0.05, 25), (9.2, 0.1, 60), DARK)
    for zz in range(2, 60, 10):
        for xx in (-1.5, 1.5):
            road.box((xx, 0.001, zz), (0.12, 0.01, 3), OFF_WHITE)
    for xx in (-6, 6):
        road.box((xx, 1.5, 30), (3, 3, 60), CREAM)
    road_obj = road.to_object("PreviewRoad")
    road_obj.data.materials.append(palette)

    world = bpy.data.worlds.new("PreviewWorld")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.7, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.world = world
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(30))
    scene.collection.objects.link(sun)

    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 0.02
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "Standard"

    def look(eye, target, fov):
        eye_b, target_b = Vector(to_blender(eye)), Vector(to_blender(target))
        cam.location = eye_b
        cam.rotation_euler = (target_b - eye_b).to_track_quat("-Z", "Y").to_euler()
        cam.data.angle = math.radians(fov)

    place_pivots(objects)
    for obj in objects.values():
        if obj.name.startswith("PlayerSpeedoNeedle"):
            bike = BIKES[obj.name[len("PlayerSpeedoNeedle"):]]
            obj.rotation_mode = "AXIS_ANGLE"   # show a reading of about 40 km/h
            sweep = bike["sweep"]
            obj.rotation_axis_angle = (math.radians(sweep * 40 / 120 - sweep / 2), *to_blender(DIAL_N))
        elif obj.name.startswith("PlayerSpeedoFace"):
            obj.data.materials.clear()
            dial = bpy.data.materials.new("PreviewDial")
            dial_tex = dial.node_tree.nodes.new("ShaderNodeTexImage")
            dial_tex.image = bpy.data.images.load(BIKES[obj.name[len("PlayerSpeedoFace"):]]["dial"])
            dial.node_tree.links.new(dial_tex.outputs["Color"],
                                     dial.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
            obj.data.materials.append(dial)

    # The game's eye, looking straight ahead, at the rest, fast and safety-margin FOVs. The cockpit is a child of the
    # camera, so lean and crash shake do not change this view.
    eye = (0, EYE_HEIGHT, 0)
    ahead = (0, EYE_HEIGHT, 1)
    views = {"fp70": (eye, ahead, 70, 16 / 9), "fp82": (eye, ahead, 82, 16 / 9), "fp90": (eye, ahead, 90, 16 / 9),
             "fp90wide": (eye, ahead, 90, 21 / 9), "ext": ((-1.0, 1.55, 1.45), (0, 1.0, 0.5), 40, 16 / 9),
             "ext2": ((0.9, 1.5, -0.4), (0.1, 1.0, 0.55), 45, 16 / 9)}
    configs = [("Bare", bike) for bike in bikes]
    if bikes == list(BIKES):
        configs[1:1] = [("RaincoatBlue", ""), ("RaincoatYellow", "")]
    for coat, style in configs:
        for obj in objects.values():
            obj.hide_render = not shown(obj.name, style, coat)
        for view, (eye, target, fov, aspect) in views.items():
            road_obj.hide_render = not view.startswith("fp")
            scene.render.resolution_x = round(720 * aspect)
            look(eye, target, fov)
            scene.render.filepath = os.path.join(out_dir, f"{view}_{coat}{style}.png")
            bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    preview_dir = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    built = [bike_front_dream(), bike_front_cub(), speedo_face(), speedo_needle(), throttle(), grip_left(),
             speedo_face("PlayerSpeedoFaceCub", cub_outline(), CUB_FACE_CENTRE, (CUB_FACE_W, CUB_FACE_H)),
             speedo_needle("PlayerSpeedoNeedleCub", 0.06, ORANGE, ORANGE),
             bike_front_wave(),
             speedo_face("PlayerSpeedoFaceWave", wave_outline(), WAVE_FACE_CENTRE, (WAVE_FACE_W, WAVE_FACE_H)),
             speedo_needle("PlayerSpeedoNeedleWave", 0.058, RED, BLACK),
             bike_front_vision(),
             speedo_face("PlayerSpeedoFaceVision", vision_outline(), VISION_FACE_CENTRE,
                         (VISION_FACE_W, VISION_FACE_H)),
             speedo_needle("PlayerSpeedoNeedleVision", 0.05, RED, METAL)]
    built += [mirror_head(s, style) for style in MIRROR_STYLES for s in (1, -1)]
    lines = []
    for s in (1, -1):
        obj, corners, normal = mirror_glass(s)
        built.append(obj)
        lines.append(f"{obj.name} corners (BL, BR, TR, TL as the rider sees them): "
                     f"{[tuple(round(c, 4) for c in p) for p in corners]} normal {tuple(round(c, 4) for c in normal)}")
        built.append(mirror_glass(s, "Cub")[0])
        built.append(mirror_glass(s, "Vision")[0])
    for coat_name, coat in COATS.items():
        for side, side_name in ((1, "Right"), (-1, "Left")):
            built.append(hand_piece(f"Hand{side_name}{coat_name}", side, coat))
    objects = {obj.name: obj for obj in built}
    report = []
    for obj in built:
        export(obj)
        report.append(f"{obj.name}: {tri_count(obj)} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("PLAYER " + " | ".join(report))
    print(f"PLAYER throttle pivot: {tuple(round(c, 4) for c in THROTTLE_PIVOT)}")
    print(f"PLAYER dial axis toward rider: {tuple(round(c, 4) for c in DIAL_N)} up: "
          f"{tuple(round(c, 4) for c in DIAL_UP)}")
    place_pivots(objects)
    for bike, spec in BIKES.items():
        print(f"PLAYER {bike or 'Dream'} needle pivot: {tuple(round(c, 4) for c in spec['pivot'])} sweep: "
              f"{spec['sweep']} hides {hidden_share(objects, bike):.3f} of the fast view")
    for line in lines:
        print("PLAYER " + line)
    if preview_dir:
        bikes = ["Cub"] if "--cub" in argv else [""] if "--quick" in argv else list(BIKES)
        for flag in ("--wave", "--vision"):
            if flag in argv:
                bikes = [flag[2:].capitalize()]
        preview(objects, preview_dir, bikes)


main()
