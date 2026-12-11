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
`--cub`, `--wave` or `--vision` for that bike only; `--view ref` renders the reference camera at the reference's
size, to check pixel by pixel with RawAssets/Player/compare_reference.py). The printout gives each cockpit's needle pivot (copy it into
Assets/Scripts/Editor/BikeCockpitBuilder.cs) and the share of the fast view it hides (CockpitViewTests'
EveryBike_HidesAsMuchOfTheRoadAsTheDream: within 0.03 of the Dream's).
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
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
DREAM_BODY, DREAM_SWITCH = 64, 65                # the reference's navy Dream and its grey switch housings
# The Cub cockpit's own colours, sampled from the reference image (Docs/art_direction.md §4, swatches 48-59)
CUB_NAVY, CUB_DIAL, CUB_RING, CUB_INK, CUB_GREY, CUB_BLACK = 48, 49, 50, 51, 52, 53
CUB_YELLOW, CUB_LAMP_ORANGE, CUB_STALK, RIDER_SKIN, RIDER_COAT, CUB_SHIELD = 54, 55, 56, 57, 58, 59
CUB_COCKPIT = 66                                 # the reference's navy, brightened for the light (CUB_BODY_HEX)
CUB_HOUSING_GREY = 67                            # the switch housings: their lit faces as the reference's (8A939B at n.y 0.9)
CUB_BODY = CUB_COCKPIT                           # the player can repaint it (BikeCatalog's CockpitBody)
WAVE_BODY = 68                                   # the reference's blue Wave (the player can repaint it)
VISION_BODY, VISION_KEY_GREY = 62, 63            # the reference's blue Vision (the player can repaint it)

EYE_HEIGHT = 1.37                                # the eye above the cockpit's origin (CockpitMount under the camera);
                                                 # 1.37 and a 12 deg downward look frame the reference image
EYE_PITCH = 15.0                                 # degrees the rider's camera looks down (CameraTuning._pitch)
REF_W, REF_H, REF_FOV, REF_PITCH = 1024, 572, 70.0, 12.0   # the reference images' camera (Docs/references/)
PREVIEW_AMBIENT, PREVIEW_SUN = 0.19, 0.70 * math.pi   # the preview's light, as the references are lit; a Blender
                                                      # sun of strength pi lights a white face at 1
BAR_Y, BAR_Z = 1.00, 0.55
GRIP_IN, GRIP_OUT = 0.235, 0.345                 # grip span along |x|
THROTTLE_PIVOT = Vector(((GRIP_IN + GRIP_OUT) / 2, BAR_Y, BAR_Z))
GRIP_SHIFT = 0.040                                # grips and hands sit this far out of the pivot, along the bar (the
                                                  # reference's fists sit beside the housings); the axis stays put
HAND_ROLL = 10.0                                  # the wrist dropped round the grip: the fist seen from behind
HAND_SCALE = 1.2                                  # the reference's hands are big in the frame
HAND_DROP = 0.018                                 # the fist hangs a little lower on the grip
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
        self.fixed = self.bm.faces.layers.int.new("fixed")   # faces whose winding is set by hand, not recalculated

    def face_out(self, faces, probe, centre):
        """Winds `faces` so that `probe` (one of them) faces away from `centre`, and keeps them so: recalculating the
        normals of a surface that folds back into itself (a sleeve with its lining) can turn it inside out."""
        probe.normal_update()   # in Unity's axes, which to_blender mirrors: an outward face winds inward here
        if probe.normal.dot(probe.calc_center_median() - centre) > 0:
            bmesh.ops.reverse_faces(self.bm, faces=faces)
        for f in faces:
            f[self.fixed] = 1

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
        if matrix.determinant() < 0:   # a mirror turns every face's winding round
            bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces)

    def to_object(self, name, fix_normals=True):
        bm = self.bm
        self.fill(DARK)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        for v in bm.verts:
            v.co = to_blender(v.co)
        if fix_normals:
            bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not f[self.fixed]])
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


def speedo_face(name="PlayerSpeedoFace", pts=None, centre=FACE_CENTRE, size=(FACE_W, FACE_H), n=None, up=None):
    """The cluster's face alone: the window's outline with UVs 0..1 across its bounding rectangle, for the texture."""
    n, up = n or DIAL_N, up or DIAL_UP
    bm = bmesh.new()
    pts = pts or face_outline()
    w, h = size
    verts = [bm.verts.new(to_blender(centre + X * u + up * v)) for u, v in pts]
    face = bm.faces.new(verts)
    face.normal_update()
    if face.normal.dot(Vector(to_blender(n))) < 0:
        face.normal_flip()
    face.smooth = False
    uv_layer = bm.loops.layers.uv.new("UVMap")
    lookup = {v: p for v, p in zip(verts, pts)}
    for loop in face.loops:
        u, v = lookup[loop.vert]
        loop[uv_layer].uv = (u / w + 0.5, v / h + 0.5)
    return make_object(name, bm)


def speedo_needle(name="PlayerSpeedoNeedle", length=0.052, colour=RED, cap_colour=BLACK, n=None, up=None,
                  base_w=0.0032, hub=0.006, diamond=False, turn=0.0, tail=0.008):
    """Needle and hub cap built around the dial centre (the FBX origin), pointing along `up` turned `turn` deg to the
    left (as the rider sees it) at rest; `tail` m of it behind the hub."""
    b = Builder()
    n, up = n or DIAL_N, up or DIAL_UP
    t = math.radians(turn)
    up, side = up * math.cos(t) - X * math.sin(t), X * math.cos(t) + up * math.sin(t)
    base, tip = -up * tail, up * length
    z0, z1 = n * 0.0012, n * 0.0028
    ring = [base - side * base_w, tip - side * 0.0009, tip + side * 0.0009, base + side * base_w]
    if diamond:     # a thin tapered diamond: a short tail, widest by the hub, a sharp tip
        ring = [base, up * 0.006 - side * base_w, tip, up * 0.006 + side * base_w]
    b.loft([[p + z0 for p in ring], [p + z1 for p in ring]], colour)
    b.cylinder(n * 0.003, n, hub, hub * 0.75, 0.003, 12, cap_colour)
    return b.to_object(name)


# ---------------------------------------------------------------- the bike fronts

def mirror_frame(s, style=""):
    """Rotation and centre of a mirror head: turned 20 deg in toward the rider and tilted 8 deg up."""
    rot = Matrix.Rotation(math.radians(20 * s), 3, "Y") @ Matrix.Rotation(math.radians(8), 3, "X")
    c = MIRROR_STYLES[style]["centre"]
    centre = Vector((s * c.x, c.y, c.z))
    if style in ("Cub", "Vision"):
        rot = (-Z).rotation_difference((Vector((0, EYE_HEIGHT, 0)) - centre).normalized()).to_matrix()
    if style == "Cub":
        # out at the frame's edge the wide lens stretches it sideways: narrower and taller, so it reads round
        rot = rot @ Matrix.Diagonal((0.94, 1.15, 1.0))
    return rot, centre


def mirror_mount(s, style=""):
    rot, centre = mirror_frame(s, style)
    if style == "Cub":     # the reference's stalk meets the rim low on its inner side, from behind
        return centre + Vector((-s * 0.036, -0.044, 0.015))
    return centre + rot @ Vector((0, -MIRROR_STYLES[style]["drop"], 0.05))


def bar_controls(b, s, stalk_colour, style="", housing=BLACK, tab=None, button=None, housing_size=(0.036, 0.056, 0.058),
                 housing_x=0.218, housing_drop=0.0):
    """Switch housing, lever perch, brake lever, bar end and mirror stalk on side s (+1 right, -1 left). `tab`
    colours the switch tabs (default: a red starter, a chrome indicator switch); `button` the left one alone."""
    def m(v):
        return Vector((s * v[0], v[1], v[2]))

    if style != "Cub":   # the Cub's housings are measured plates (bike_front_cub)
        b.box(m((housing_x, BAR_Y + 0.003 - housing_drop, BAR_Z + 0.002)), housing_size, housing, bevel=0.008)
        dx = housing_x - 0.218
        face = BAR_Z + 0.002 - housing_size[2] / 2       # the housing's side toward the rider; the switches sit on it
        if s > 0:
            b.box(m((0.226 + dx, 1.008, face - 0.002)), (0.014, 0.012, 0.008), tab or RED, bevel=0.002)      # starter
        else:
            b.box(m((0.226 + dx, 1.012, face - 0.001)), (0.016, 0.008, 0.010), button or tab or METAL, bevel=0.002)
            b.box(m((0.226 + dx, 0.99, face + 0.001)), (0.014, 0.01, 0.007), DARK, bevel=0.002)             # horn
    if style == "Cub":      # the reference shows no lever, perch or bar end: only the housing, the collar and the stalk
        top = mirror_mount(s, style)
        b.cylinder(m(CUB_COLLAR), Y, 0.012, 0.011, CUB_COLLAR_H, 10, CUB_BLACK)
        base = m(CUB_COLLAR + Y * (CUB_COLLAR_H / 2 - 0.003))
        kink = base.lerp(top, 0.82) + Vector((s * -0.012, 0.012, 0))   # straight up and out, a slight bend near the top
        b.tube([(base, 0.0072, 0.0072), (kink, 0.0066, 0.0066), (top, 0.0062, 0.0062)], stalk_colour, ngon(6), hint=Z)
        return
    # perch clamp and brake lever (in front of the fingers)
    b.box(m((0.222, 1.0, 0.592)), (0.03, 0.03, 0.03), METAL, bevel=0.005)
    b.tube([(m((0.226, 1.0, 0.598)), 0.009, 0.006), (m((0.255 + GRIP_SHIFT, 1.0, 0.612)), 0.008, 0.005),
            (m((0.30 + GRIP_SHIFT, 0.997, 0.616)), 0.007, 0.004), (m((0.352 + GRIP_SHIFT, 0.994, 0.61)), 0.008, 0.005)],
           METAL, ngon(4, math.pi / 4), hint=Y)
    # bar end weight
    b.cylinder(m((GRIP_OUT + GRIP_SHIFT + 0.012, BAR_Y, BAR_Z)), X, 0.017, 0.014, 0.022, 8, METAL, bevel=0.003)
    bare = (housing_x + housing_size[0] / 2, GRIP_IN + GRIP_SHIFT)   # the bar between the housing and the grip
    b.cylinder(m(((bare[0] + bare[1]) / 2, BAR_Y, BAR_Z)), X, 0.011, 0.011, bare[1] - bare[0] + 0.01, 8, METAL)
    top = mirror_mount(s, style)
    # chrome mirror stalk from the clamp: up, then out to the back of the mirror head
    b.box(m((0.222, 1.022, 0.59)), (0.022, 0.016, 0.022), METAL, bevel=0.004)
    b.tube([(m((0.222, 1.02, 0.59)), 0.0075, 0.0075), (m((0.228, 1.08, 0.595)), 0.007, 0.007),
            (m((0.27, 1.12, 0.61)), 0.0065, 0.0065), (top + Vector((-s * 0.02, 0, 0)), 0.006, 0.006),
            (top + Vector((s * 0.005, 0, 0)), 0.006, 0.006)], stalk_colour, ngon(6), hint=Z)


def front_body(b, shield_colour, fender_colour, shield_width, fork_colour=METAL, shield=True):
    """Leg shield as wide as the handlebar cover (it closes the bottom of the rider's view at a wide FOV), floorboard
    and the front mudguard. shield=False: the bike builds its own leg shield (the Cub's)."""
    def ring(x):
        s = abs(x) / shield_width
        pts = [(0.40, 0.88), (0.56, 0.89), (0.70, 0.80), (0.70, 0.55), (0.55, 0.30), (0.30, 0.27),
               (0.30, 0.55), (0.36, 0.78)]
        return [Vector((x, y, z if z < 0.45 else 0.45 + (z - 0.45) * (1 - 0.5 * s * s))) for z, y in pts]
    if shield:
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


# The Cub from the seat, shaped as the designer's reference image (Docs/references/reference_hud.jpg, 2026-11-22): a
# navy cover of flat faces (CUB_FACES) round a round cream dial under a silver bezel, a small orange lamp on each arm,
# grey switch housings, a neck falling to the floor between the hands. The dial lies like every other dial.
CUB_DIAL_R = 0.0583                               # the cream face's radius
CUB_FACE_W = CUB_FACE_H = 2 * CUB_DIAL_R          # the face's bounding square, the shape of SpeedoDialCub.png
CUB_FACE_TILT = 63.0                              # degrees the dial looks up: fitted with the bezel (CUB_BEZEL_*)
CUB_N = Vector((0, math.sin(math.radians(CUB_FACE_TILT)), -math.cos(math.radians(CUB_FACE_TILT))))
CUB_UP = X.cross(CUB_N).normalized()              # "up" in the face: away from the rider
CUB_C = Vector((0, 1.03, 0.60)) - CUB_UP * 0.0053  # the dial's centre: on row 418 of the reference
# The bezel round a deep recess, fitted to the reference's eight ring edges within 1 px (2026-11-23): its lit top (m wide),
# its height over the dial's plane (the face lies 0.003 up: the recess's inner wall shows dark on the far side only) and
# how far its outer wall runs out down to the plane (it shows dark on the near side).
CUB_BEZEL_TOP, CUB_BEZEL_H, CUB_BEZEL_SLOPE = 0.0067, 0.0161, 0.0026
CUB_FACE_CENTRE = CUB_C + CUB_N * 0.003
CUB_SWEEP = 120.0                                 # degrees from 0 to 120 km/h: CockpitCub's Cockpit._speedoSweep
CUB_DIAL_CENTRE = CUB_FACE_CENTRE                 # the needle's pivot: the dial's middle (build_speedo_dial.py)


def cub_outline(grow=0.0, n=32):
    """The Cub's round window, as (along X, along DIAL_UP) points, counter-clockwise."""
    r = CUB_DIAL_R + grow
    return [Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)]


def bike_apron_cub():
    """The leg shield, floor and mudguard: they stay put while the bars turn (Apron in the cockpit prefab)."""
    b = Builder()
    front_body(b, CUB_SHIELD, CUB_BODY, 0.2, fork_colour=CUB_BODY, shield=False)
    held = {n: CUB_SHIELD_Z for n in ("c0", "t1")}
    points = solve_cover(CUB_SHIELD_CORNERS, CUB_SHIELD_FACES, held, prior=CUB_SHIELD_Z, spread=0.05)
    for n in ("c0", "t1", "t2"):   # the lip: level, its far edge CUB_SHIELD_LIP rows up
        dx, row = CUB_SHIELD_CORNERS[n]
        points[n + "f"] = on_plane(REF_W / 2 + dx, row - CUB_SHIELD_LIP, points[n], Y)
    cover_faces(b, points, CUB_SHIELD_FACES + [Face(("c0", "t1", "t1f", "c0f"), CUB_SHIELD),
                                              Face(("t1", "t2", "t2f", "t1f"), CUB_SHIELD)])
    return b.to_object("PlayerBikeApronCub")


def ref_ray(px, py):
    """Unit direction of the reference camera's ray through pixel (px, py), from the eye (project() turned round)."""
    p = math.radians(REF_PITCH)
    f = (REF_H / 2) / math.tan(math.radians(REF_FOV / 2))
    fwd, up = Vector((0, -math.sin(p), math.cos(p))), Vector((0, math.cos(p), math.sin(p)))
    return (X * (px - REF_W / 2) + up * (REF_H / 2 - py) + fwd * f).normalized()


def at_depth(px, py, z):
    """The point at depth z on the reference camera's ray through pixel (px, py)."""
    d = ref_ray(px, py)
    return Vector((0, EYE_HEIGHT, 0)) + d * (z / d.z)


def on_plane(px, py, c, n):
    """Where the reference camera's ray through pixel (px, py) meets the plane through c with normal n."""
    eye = Vector((0, EYE_HEIGHT, 0))
    d = ref_ray(px, py)
    return eye + d * ((c - eye).dot(n) / d.dot(n))


def project(p, eye_h=None, pitch=None, fov=REF_FOV):
    """Unity bike-local point -> reference pixel (x, y) through the rider camera looking down `pitch` deg."""
    eye_h = EYE_HEIGHT if eye_h is None else eye_h
    pitch = math.radians(REF_PITCH if pitch is None else pitch)
    r = Vector(p) - Vector((0, eye_h, 0))
    fwd = Vector((0, -math.sin(pitch), math.cos(pitch)))
    up = Vector((0, math.cos(pitch), math.sin(pitch)))
    f = (REF_H / 2) / math.tan(math.radians(fov / 2))
    d = r.dot(fwd)
    return REF_W / 2 + f * r.x / d, REF_H / 2 - f * r.dot(up) / d


def offset(pts, d):
    """A counter-clockwise outline moved out by d (in by -d) along its corners' normals."""
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n1, n2 = Vector(((p - a).y, -(p - a).x)).normalized(), Vector(((b - p).y, -(b - p).x)).normalized()
        n = (n1 + n2).normalized()
        out.append(p + n * (d / max(0.5, n.dot(n1))))
    return out


# ---------------------------------------------------------------- flat faces lifted off a reference image
# The references are flat shaded: every face of a cover shows as ONE flat tone between straight edges. A cover is
# measured as corners (reference px, on the right half: dx from the centre line, row) and faces (their corners, the
# tone they show); each corner then sits on its camera ray at the depth that makes every face flat and turned to the
# light as its tone says, under the preview's light (0.19 ambient + 0.70 straight down: tone = swatch x (0.19 + 0.70
# n.y)), with a few depths held (on the dial, where the cover meets the bar). One flat face per tone: no needless folds,
# few triangles. The left half is the right one mirrored.

def lin_rgb(hex_rgb):
    c = [int(hex_rgb[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


def light_ny(tone, swatch):
    """n.y of a face that shows sRGB `tone` when painted `swatch`, under the preview's light."""
    lum = lambda h: sum(w * v for w, v in zip((0.2126, 0.7152, 0.0722), lin_rgb(h)))
    return (lum(tone) / lum(swatch) - PREVIEW_AMBIENT) / (PREVIEW_SUN / math.pi)


class Face:
    """A flat face of a cover: its corners (names, counter-clockwise as the rider sees them), its swatch and the n.y its
    tone gives (None: any, a black or hidden face; with at_most, any n.y up to it: a face darker than its swatch under
    the ambient alone turns away from the light). across: one plane over the centre line (its normal has no x). weight:
    how much its tone counts against the others' when the outlines leave them at odds (a big face over a thin one)."""

    def __init__(self, corners, colour, ny=None, at_most=False, across=False, weight=1.0):
        self.corners, self.colour, self.ny, self.at_most, self.across = corners, colour, ny, at_most, across
        self.weight = weight


def solve_cover(corners, faces, held, prior=0.6, spread=0.3, iters=300, flat=0.0003):
    """Depth (z) of every corner on its reference ray: each face flat (to `flat` m) and turned as its n.y says, the held
    corners at their depths, the rest pulled toward `prior`, within about `spread` (the depth the faces leave free:
    unpulled, corners can fly metres off and still look right from the eye). Levenberg-Marquardt.
    Returns {name: Vector} in bike space. `prior` may be a {name: depth} for some corners (the rest: DREAM_ARM_Z)."""
    names = list(corners)
    base = np.array([prior.get(n, DREAM_ARM_Z) if isinstance(prior, dict) else prior for n in names])
    k = {n: i for i, n in enumerate(names)}
    rays = np.array([tuple(ref_ray(REF_W / 2 + dx, row)) for dx, row in corners.values()])
    eye = np.array((0.0, EYE_HEIGHT, 0.0))
    index = [np.array([k[n] for n in f.corners]) for f in faces]

    def residuals(z):
        p = eye + rays * (z / rays[:, 2])[:, None]
        r = []
        for f, ix in zip(faces, index):
            q = p[ix]
            c = q.mean(0)
            n = np.linalg.svd(q - c)[2][2]
            n = n if n @ (eye - c) > 0 else -n
            r.extend(((q - c) @ n) / flat)
            if f.ny is not None:
                r.append((max(0.0, n[1] - f.ny) if f.at_most else n[1] - f.ny) / 0.01 * f.weight)
            if f.across:
                r.append(n[0] / 0.01)
        r.extend((z[k[n]] - v) / 0.0005 for n, v in held.items())
        r.extend((z - base) / spread)
        return np.array(r)

    z = np.array([held.get(n, v) for n, v in zip(names, base)])
    lam, r = 1e-3, residuals(z)
    for _ in range(iters):
        jac = np.empty((len(r), len(z)))
        for i in range(len(z)):
            dz = np.zeros(len(z))
            dz[i] = 1e-6
            jac[:, i] = (residuals(z + dz) - r) / 1e-6
        a, g = jac.T @ jac, jac.T @ r
        step = np.linalg.solve(a + lam * np.diag(np.diag(a) + 1e-9), -g)
        r_new = residuals(z + step)
        if r_new @ r_new < r @ r:
            z, r, lam = z + step, r_new, lam / 3
            if np.abs(step).max() < 1e-9:
                break
        else:
            lam *= 4
    p = eye + rays * (z / rays[:, 2])[:, None]
    return {n: Vector(p[k[n]]) for n in names}


def face_plane(points, f):
    """The plane (a point, its normal toward the rider) through a solved face's corners, turned exactly as its tone says."""
    q = np.array([tuple(points[n]) for n in f.corners])
    c = Vector(q.mean(0))
    n = Vector(np.linalg.svd(q - q.mean(0))[2][2])
    n = n if n.dot(Vector((0, EYE_HEIGHT, 0)) - c) > 0 else -n
    if f.ny is not None and not (f.at_most and n.y <= f.ny):
        side = Vector((0.0 if f.across else n.x, 0, n.z)).normalized() * math.sqrt(1 - f.ny * f.ny)
        n = Vector((side.x, f.ny, side.z))
    return c, n


def cover_faces(b, points, faces, corners=None):
    """The solved faces, both halves (centre corners, dx 0, are shared), each wound toward the rider. corners (the
    faces' pixels): each face on its own plane instead, through its solved corners and turned exactly as its tone says,
    its outline lifted onto it from the reference: no fold where a cover's tones leave its faces at odds (a big
    over-constrained cover), at most a step of a few mm between faces, unseen from the eye (their outlines meet)."""
    eye = Vector((0, EYE_HEIGHT, 0))
    verts = {}

    def vert(name, s):
        p = points[name]
        key = (name, 1 if abs(p.x) < 1e-6 else s)
        if key not in verts:
            verts[key] = b.bm.verts.new(Vector((s * p.x, p.y, p.z)))
        return verts[key]

    made = []
    for f in faces:
        if corners:
            c, n = face_plane(points, f)
            lifted = [on_plane(REF_W / 2 + corners[k][0], corners[k][1], c, n) for k in f.corners]
        for s in (1, -1):
            if corners:
                ring = [b.bm.verts.new(Vector((s * p.x, p.y, p.z))) for p in lifted]
            else:
                ring = [vert(k, s) for k in f.corners]
            face = b.bm.faces.new(ring if s > 0 else list(reversed(ring)))
            b.paint([face], f.colour)
            centre = face.calc_center_median()
            b.face_out([face], face, centre + (centre - eye).normalized() * 0.01)   # away from the rider's side
            made.append(face)
    return made


def tone_face(corners, colour, tone, swatch, across=False, weight=1.0):
    """A Face whose n.y comes from the tone it shows; one darker than the ambient alone turns away from the light."""
    ny = light_ny(tone, swatch)
    return Face(corners, colour, max(ny, 0.0), at_most=ny <= 0.0, across=across, weight=weight)


def plane_xy(p, c, n, up):
    """(along X, along up) of the point where the reference ray through pixel p meets the plane (c, n)."""
    q = on_plane(REF_W / 2 + p[0], p[1], c, n) - c
    return Vector((q.dot(X), q.dot(up)))


# The Cub's cover, measured pixel by pixel on the reference (2026-11-23; corners on the right half, (px from the centre
# line, row), mostly read on the left side, which the traffic does not cross). The head's top lies in the dial's plane:
# 9 px of it show over the bezel, the headlight's silver rim peeking over its edge. Under the bezel a lighter band
# hugs it; between the band and a V a darker face comes down; the arms are three bands, a lit top (its far edge falls
# 0.25 row per px out to the lamp), a front (432.1 + 0.0915 (dx - 60)) and a lower one (from 454.5) whose face runs on
# under the head and down the neck to the leg shield (one plane, the neck's front). The arms end under the housings.
# Swatch 66 is the reference's navy brightened so its lit top fits the preview's light (2D4863 at n.y 0.9).
CUB_BODY_HEX = "324F6D"
CUB_ARM_Z = 0.60                                   # m: the depth the free corners are pulled toward
CUB_CORNERS = {
    "d0": (0, 369.8), "d1": (12, 372.1), "d2": (24, 375.6), "d3": (32, 380.3), "d4": (40, 386.1), "d5": (44, 389.5),
    "d6": (48, 396.0), "d7": (52, 403.8), "d8": (56, 406.8),
    "a0": (60, 408.5), "a1": (100, 418.5), "a2": (158, 424.3), "j": (57, 432.0), "c2": (158, 441.1),
    "q0": (0, 428.0), "q1": (38, 433.5), "h4": (32, 440.0), "h7": (20, 449.0), "q2": (0, 452.0),
    "b4": (40, 445.5), "b7": (24, 456.5), "b10": (0, 461.8),
    "v0": (58, 455.3), "v1": (40, 465.0), "v3": (20, 474.0), "v5": (0, 477.6),
    "f2": (158, 454.5), "e2": (158, 464.4), "n1": (64, 471.6), "n2": (56, 473.8), "n3": (52.5, 480.0),
    "n4": (47.5, 486.5), "n5": (44, 494.0), "n6": (41.5, 501.0), "n7": (0, 501.0),
}
CUB_DOME = ("d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "a0", "q1", "q0")   # on the dial's plane
# Two planes meet in a straight line: the band's curved lower edge and the V are three straight runs each (within a
# px of the measured curves), so the band and the V's face are three facets each, of one tone. q*, h*: behind the bezel.
# The outlines leave the tones at odds: the big lit arm (top, front) and the neck count most, the thin V a little less
# (it comes out a shade light, n.y 0.30-0.39 for 0.27). The neck's two halves may fold at the centre line: both show
# one tone. A small free facet (a0, j, q1) lets the arm's top turn off the dial's plane at the head.
CUB_BAND_TONE, CUB_V_TONE = "2A435C", "1A3048"
CUB_FACES = [
    Face(CUB_DOME, CUB_BODY),                                                                   # the head's top
    Face(("a0", "j", "q1"), CUB_BODY),                                                          # its shoulder
    tone_face(("a0", "a1", "a2", "c2", "j"), CUB_BODY, "284662", CUB_BODY_HEX, weight=6),       # the arm's top
    tone_face(("j", "c2", "f2", "v0"), CUB_BODY, "1E3950", CUB_BODY_HEX, weight=6),             # its front
    tone_face(("j", "q1", "h4", "b4"), CUB_BODY, CUB_BAND_TONE, CUB_BODY_HEX),                  # the band
    tone_face(("b4", "h4", "h7", "b7"), CUB_BODY, CUB_BAND_TONE, CUB_BODY_HEX),
    tone_face(("b7", "h7", "q2", "b10"), CUB_BODY, CUB_BAND_TONE, CUB_BODY_HEX),
    tone_face(("j", "b4", "v1", "v0"), CUB_BODY, CUB_V_TONE, CUB_BODY_HEX, weight=3),           # the V's face
    tone_face(("b4", "b7", "v3", "v1"), CUB_BODY, CUB_V_TONE, CUB_BODY_HEX, weight=3),
    tone_face(("b7", "b10", "v5", "v3"), CUB_BODY, CUB_V_TONE, CUB_BODY_HEX, weight=3),
    tone_face(("v0", "f2", "e2", "n1", "n2", "n3", "n4", "n5", "n6", "n7", "v5", "v3", "v1"), CUB_BODY, "132434",
              CUB_BODY_HEX, weight=6),                                                          # the lower band, the neck
    Face(("a2", "c2", "f2", "e2"), CUB_BODY),                                                   # the arm's end, hidden
]
# The leg shield, measured beside the neck and under the hint on the reference (2026-11-23): a centre panel across and
# a side panel each side (two tones: 999481, 98927D), meeting in a crease upright at 52 px; a lit lip,
# 3.4 rows, along their top edge: row 495.6 + 0.43 (dx - 52) on the sides, level across the centre, behind the neck;
# the outer edge leans out 0.137 px a row (118.3 px on row 564).
# Its depth is free in the picture: held where its top stays behind the neck. The panels run on below the frame, so
# the widest FOV still ends on them.
CUB_SHIELD_Z, CUB_SHIELD_LIP = 0.62, 3.4
CUB_SHIELD_CORNERS = {"c0": (0, 495.6), "t1": (52, 495.6), "t2": (112.5, 495.6 + 0.43 * 60.5),
                      "b2": (112.5 + 0.137 * (800 - 521.6), 800), "b1": (52, 800), "b0": (0, 800)}
CUB_SHIELD_FACES = [tone_face(("c0", "t1", "b1", "b0"), CUB_SHIELD, "999481", "D8CDB0", across=True),
                    tone_face(("t1", "t2", "b2", "b1"), CUB_SHIELD, "98927D", "D8CDB0")]
# The headlight's silver rim over the head's top edge: its middle row, out to where it sinks behind the head; ~4.5 px
CUB_RIM_ROWS = [(0, 367.5), (12, 369.8), (20, 372.0), (24, 373.6), (28, 375.8), (32, 378.5), (36, 381.5), (40, 385.0),
                (44, 388.5)]
# The orange lamp's arc (2026-11-23): its rim's ellipse, centre (px, row), half width and half height (px); the arc's
# thickness at its ends and how far the shell is drawn toward the rider (lens px: the top shows the sum, 3.3 rows);
# its far end catches the light pale, not modelled.
CUB_LAMP = (120.0, 419.5, 19.75, 13.0, 2.0, 3.0)
# The switch housings, measured pixel by pixel (|px| from the centre line, row; the left one on the left side). Each
# is two faces, creased: above, lit and turned up (8A939B: n.y 0.9 on CUB_HOUSING_GREY), below, darker (636A6C: n.y
# 0.3). The upper face's corners: top inner, top outer, crease outer, crease inner; the lower face's from the crease
# round. The left one's lower inner corner is cut on a slant. The right one is plain grey.
CUB_HOUSING_Z, CUB_HOUSING_BACK, CUB_HOUSING_NY = 0.56, 0.03, (0.9, 0.3)
# The black collar under each mirror stalk (|px| 137-152, rows 399.5-425.5), standing on the housing's top edge
_collar = [at_depth(REF_W / 2 + 144.5, row, CUB_HOUSING_Z) for row in (425.5, 399.5)]
CUB_COLLAR = Vector((_collar[0].x, (_collar[0].y + _collar[1].y) / 2, CUB_HOUSING_Z + 0.012))
CUB_COLLAR_H = _collar[1].y - _collar[0].y
CUB_HOUSING = {
    -1: (((136.5, 426.5), (174.5, 432.0), (173.0, 460.3), (135.5, 455.5)),
         ((135.5, 455.5), (173.0, 460.3), (171.0, 470.5), (166.0, 486.0), (152.0, 484.5), (138.0, 474.5),
          (133.5, 468.5), (133.5, 460.0))),
    1: (((139.0, 426.3), (175.0, 431.0), (174.6, 459.6), (136.0, 455.3)),
        ((136.0, 455.3), (174.6, 459.6), (172.5, 469.0), (170.5, 474.7), (135.5, 469.6))),
}
# On the left one (outline, colour, the face it sits on, the face it is turned as): the black switch, the black knob,
# the yellow horn button, turned up like the upper face (B6950B: n.y 0.9 on CUB_YELLOW)
CUB_SWITCHES = {
    -1: [(((157.0, 434.5), (168.5, 436.0), (167.0, 455.6), (157.2, 454.6)), CUB_BLACK, 0, 0),
         (((143.0, 461.0), (165.0, 463.8), (165.0, 472.2), (155.0, 474.6), (150.5, 473.5), (142.0, 469.8)), CUB_BLACK,
          1, 1),
         (((153.5, 475.0), (165.0, 475.5), (165.0, 485.0), (153.5, 483.5)), CUB_YELLOW, 1, 0)],
}
# The right housing's cable, its centre line (|px|, row): 4.5 px thick, 7 px through the sleeve (CUB_SLEEVE, |px|)
CUB_CABLE = [(164, 474), (164, 480), (161, 484.5), (157, 487.5), (152, 488.8), (146, 490), (142, 490), (118, 490),
             (108, 490.8), (96, 491), (84, 491.5), (72, 492.3), (60, 493), (50, 494)]
CUB_SLEEVE = (118, 142)


def bike_front_cub():
    b = Builder()
    held = {n: on_plane(REF_W / 2 + CUB_CORNERS[n][0], CUB_CORNERS[n][1], CUB_C, CUB_N).z for n in CUB_DOME}
    points = solve_cover(CUB_CORNERS, CUB_FACES, held, prior=CUB_ARM_Z, spread=0.05, flat=0.00003)
    cover_faces(b, points, CUB_FACES)
    pixel = lambda p: (at_depth(project(p)[0] + 1, project(p)[1], p.z) - p).length   # m per px at p
    rim = []
    for dx, row in [(-dx, row) for dx, row in reversed(CUB_RIM_ROWS[1:])] + CUB_RIM_ROWS:
        p = on_plane(REF_W / 2 + dx, row, CUB_C, CUB_N) - CUB_N * 0.002
        rim.append((p, 2.25 * pixel(p) * min(1.0, (CUB_RIM_ROWS[-1][0] + 2 - abs(dx)) / 6)))
    b.tube([(p, r, r) for p, r in rim], CUB_RING, octagon(), hint=Z)
    # the dial sits in a round recess in the face, under a raised 16-sided silver bezel (the cockpit brief)
    ring = lambda grow, out: [CUB_C + CUB_N * out + X * u + CUB_UP * v for u, v in cub_outline(grow=grow, n=16)]
    top, out = CUB_BEZEL_TOP, CUB_BEZEL_TOP + CUB_BEZEL_SLOPE
    b.loft([ring(0.0, 0.0), ring(0.0, CUB_BEZEL_H), ring(top, CUB_BEZEL_H), ring(out, 0.0), ring(out + 0.001, -0.003)],
           CUB_RING, caps=(True, False))
    # the odometer window: a dark quad just above the face, under the needle's hub
    odo = [CUB_FACE_CENTRE + CUB_N * 0.0008 + X * u - CUB_UP * (0.036 + v) for u, v in   # rows 432.5-440, 29 px wide
           ((-0.0221, -0.0069), (0.0221, -0.0069), (0.0221, 0.0069), (-0.0221, 0.0069))]
    b.loft([odo, [p + CUB_N * 0.0006 for p in odo]], CUB_INK)
    # the lamp: a round orange lens lying nearly level on the arm's far edge (its rim shows as wide as CUB_LAMP and
    # half_h / half_w as tall), a navy shell over it drawn toward the rider, so only the lens's far rim shows, an arc.
    # The lens is its far half alone: a whole one would show a sliver round its near half too.
    dx, row, half_w, half_h, rim, pull = CUB_LAMP
    a1, a2 = points["a1"], points["a2"]
    k = (dx - CUB_CORNERS["a1"][0]) / (CUB_CORNERS["a2"][0] - CUB_CORNERS["a1"][0])
    lamp = at_depth(REF_W / 2 + dx, row, a1.z + (a2.z - a1.z) * k)
    eye = (Vector((0, EYE_HEIGHT, 0)) - lamp).normalized()
    tilt = math.acos(half_h / half_w)
    n = eye * math.cos(tilt) + (Y - eye * eye.dot(Y)).normalized() * math.sin(tilt)
    far = -(eye - n * eye.dot(n)).normalized()
    r, t, o = half_w * pixel(lamp), rim * pixel(lamp), pull * pixel(lamp)
    side = n.cross(far)
    lens = [lamp - n * 0.0004 + (far * math.cos(a) + side * math.sin(a)) * r for a in
            (math.pi * (i / 10 - 0.5) for i in range(11))]
    m = lambda v: Vector((s * v.x, v.y, v.z))
    for s in (1, -1):
        b.loft([[m(p) for p in lens], [m(p + n * 0.0008) for p in lens]], CUB_LAMP_ORANGE)
        b.cylinder(m(lamp + n * 0.0009 - far * o), m(n), r - t, r - t, 0.0008, 20, CUB_BODY)   # thin: no dark edge
        bar_controls(b, s, CUB_STALK, style="Cub")
    # the switch housings: plates over their measured outlines, the upper face's top edge CUB_HOUSING_Z deep, turned
    # up as its tone says, the lower face down from the crease; the left one's switch, knob and horn on them
    lift = lambda c, plane: on_plane(REF_W / 2 + c[0], c[1], *plane)
    for s in (1, -1):
        upper, lower = CUB_HOUSING[s]
        top = (Vector((0, 0, CUB_HOUSING_Z)), Z)
        faces = [plane_through(lift(upper[0], top), lift(upper[1], top), CUB_HOUSING_NY[0])]
        faces.append(plane_through(lift(upper[3], faces[0]), lift(upper[2], faces[0]), CUB_HOUSING_NY[1]))
        for outline, (at, normal) in zip((upper, lower), faces):
            dream_plate(b, s, outline, at, normal, CUB_HOUSING_GREY, CUB_HOUSING_BACK, away=True)
        for outline, colour, i, j in CUB_SWITCHES.get(s, []):
            mid = (sum(c[0] for c in outline) / len(outline), sum(c[1] for c in outline) / len(outline))
            at, normal = lift(mid, faces[i]), faces[j][1]
            dream_plate(b, s, outline, at + normal * DREAM_SWITCH_H, normal, colour, DREAM_SWITCH_H + 0.001)
        if s > 0:   # the right one's black cable: down out of it, round, through a sleeve and in under the neck
            z0, z1 = lift(CUB_CABLE[0], faces[1]).z, points["n4"].z
            cable = [at_depth(REF_W / 2 + px, py, z0 + (z1 - z0) * i / (len(CUB_CABLE) - 1))
                     for i, (px, py) in enumerate(CUB_CABLE)]
            b.tube([(p, 2.25 * pixel(p), 2.25 * pixel(p)) for p in cable], CUB_BLACK, octagon(), hint=Y)
            sleeve = [p for p, (px, _) in zip(cable, CUB_CABLE) if CUB_SLEEVE[0] <= px <= CUB_SLEEVE[1]]
            b.tube([(p, 3.5 * pixel(p), 3.5 * pixel(p)) for p in (sleeve[0], sleeve[-1])], CUB_BLACK, octagon(), hint=Y)
    # the handlebar tube, 12 sides, from inside the housings out to the grips (the reference shows none of it)
    for s in (1, -1):
        b.cylinder((s * (0.215 + GRIP_IN + GRIP_SHIFT) / 2, BAR_Y, BAR_Z), X, 0.011, 0.011, GRIP_IN + GRIP_SHIFT - 0.215,
                   12, CUB_BLACK)
    return b.to_object("PlayerBikeFrontCub")


# The Dream from the seat, as the designer's reference image (Docs/references/reference_dream.png, 2026-11-23, the Cub's
# camera): a dark navy cover of flat faces. A square head holds the cluster in a black hood (the chrome-rimmed window,
# 0..120 km/h over its top half, over a strip of lamps, the logo and the fuel gauge: SpeedoDial.png); its top a
# shallow V with a steep lip over the hood. Arms of four straight bands (the lit top, the front, two faces under) run
# out to grey switch housings; under the head a narrower neck falls to the floor.
DREAM_BODY_HEX = "3D4960"                          # the reference's navy: its faces' tones under the preview's light
DREAM_N, DREAM_UP = DIAL_N, DIAL_UP                # the dial's numerals lie on one circle round the pivot at a 75.6 deg tilt
DREAM_C = on_plane(REF_W / 2, 410, Vector((0, 0, 0.60)), Z)   # the needle's pivot, in the middle of the window
DREAM_NEEDLE_TIP = (-36.5, 409)                    # the reference needle's tip, at 0 km/h (it lies across to the left)
DREAM_ARM_Z = 0.58                                 # the arms' top edge where they meet the grips
# Corners on the right half, (px from the centre line, row): where the measured edges meet. The arm's five edges are
# straight from the head to the grips (rows = a + b dx, measured every 6 px, both sides within 0.2 px): its silhouette
# 378.65 + 0.2361 (dx - 70), top | front 391.4 + 0.2176 (dx - 76), front | under 429.6 + 0.118 (dx - 70), under |
# under 450.5 + 0.0825 (dx - 70), bottom 463.5 + 0.0615 (dx - 82). The head: its top 351 + 0.1 dx (a shallow V), the
# top's near edge 359 + 0.1 dx, the hood's 364 + 0.09 dx, its sides at dx 59.5, its outer side 70.6 - 0.029 (row - 390),
# its top corner cut from (57, 358.2) at 1.69 rows per px. The arms end under the housings, out of sight.
DREAM_CORNERS = {
    "top0": (0, 351.0), "top1": (55, 356.5), "k1_0": (0, 359.0), "cor": (61.09, 365.11),
    "k2_0": (0, 364.0), "k2_1": (55, 368.95), "rec1": (59.5, 375.0), "rec2": (59.5, 438.0), "rec3": (56.0, 445.5),
    "rec0": (0, 447.5),
    "sideA": (68.95, 378.40), "sideB": (70.59, 390.22), "sideC": (69.45, 429.54), "sideD": (68.85, 450.40),
    "sideE": (66.5, 457.5), "chin": (61.5, 471.0), "chin0": (0, 472.5),
    "endA": (180, 404.62), "endB": (180, 414.03), "endC": (180, 442.58), "endD": (180, 459.57), "endE": (180, 469.53),
    "ns1": (80.6, 463.41), "ns2": (77.0, 487.5), "n2": (57.9, 484.0), "neck1": (54.0, 498.0), "nb1": (48.0, 572.0),
    "nb0": (0, 572.0),
}
DREAM_HOOD = ("k2_0", "k2_1", "rec1", "rec2", "rec3", "rec0")   # the black hood's outline: the dial's face fills it
DREAM_FACES = [
    tone_face(("top0", "top1", "cor", "k1_0"), DREAM_BODY, "384555", DREAM_BODY_HEX),                  # the head's top
    tone_face(("k1_0", "cor", "rec1", "k2_1", "k2_0"), DREAM_BODY, "2C343A", DREAM_BODY_HEX),          # the lip
    tone_face(("cor", "sideA", "sideB", "rec1"), DREAM_BODY, "2A303A", DREAM_BODY_HEX),                # its cut corner
    # the head's side, one tone in three flat faces (the light falls straight down: same n.y, same tone)
    tone_face(("rec1", "sideB", "rec2"), DREAM_BODY, "232A36", DREAM_BODY_HEX),
    tone_face(("sideB", "sideC", "rec2"), DREAM_BODY, "232A36", DREAM_BODY_HEX),
    tone_face(("rec2", "sideC", "sideD", "sideE", "chin", "rec3"), DREAM_BODY, "232A36", DREAM_BODY_HEX),
    tone_face(("rec0", "rec3", "chin", "chin0"), DREAM_BODY, "181E2A", DREAM_BODY_HEX, across=True),   # under the hood
    tone_face(("chin0", "chin", "n2", "neck1", "nb1", "nb0"), DREAM_BODY, "151924", DREAM_BODY_HEX, across=True),
    tone_face(("chin", "sideE", "ns1", "ns2", "n2"), DREAM_BODY, "161A25", DREAM_BODY_HEX),            # the neck's side
    tone_face(("sideA", "endA", "endB", "sideB"), DREAM_BODY, "333D4E", DREAM_BODY_HEX),               # the arm's top
    tone_face(("sideB", "endB", "endC", "sideC"), DREAM_BODY, "262D3D", DREAM_BODY_HEX),               # its front
    tone_face(("sideC", "endC", "endD", "sideD"), DREAM_BODY, "19212B", DREAM_BODY_HEX),               # under
    tone_face(("sideD", "endD", "endE", "ns1", "sideE"), DREAM_BODY, "141722", DREAM_BODY_HEX),        # under, lowest
    Face(("endA", "endE", "endD", "endC", "endB"), DREAM_BODY),                                        # its end, hidden
]
DREAM_HELD = {**{n: on_plane(REF_W / 2 + DREAM_CORNERS[n][0], DREAM_CORNERS[n][1], DREAM_C, DREAM_N).z
                 for n in ("k2_0", "k2_1", "rec0")}, "endA": DREAM_ARM_Z}   # the hood's top edge and bottom on the
# dial's plane; its sides free: a face through three corners of that plane would lie in it (the lip, the head's side)


def dream_face():
    """The hood's outline on the dial's plane, for speedo_face: its outline about its bounding rectangle's centre (the
    texture's centre), that centre and its size."""
    right = [plane_xy(DREAM_CORNERS[n], DREAM_C, DREAM_N, DREAM_UP) for n in DREAM_HOOD]
    pts = right + [Vector((-p.x, p.y)) for p in reversed(right[1:-1])]
    if (pts[1] - pts[0]).cross(pts[2] - pts[1]) < 0:
        pts.reverse()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts)))
    mid = (lo + hi) / 2
    return [p - mid for p in pts], DREAM_C + X * mid.x + DREAM_UP * mid.y, hi - lo


# The switch housings, measured on the reference pixel by pixel (|px| from the centre line, row; 2026-11-23). Rolled
# with the bar (the top edge falls 0.13 row per px outward), the top edge on the arm's front face (the arm hides the
# housing's top). The front is two faces, creased from (139, 439.5) to (181, 446): above, light and turned up (414B55:
# n.y 0.36), below, darker and upright (2A323C: n.y 0). On swatch 606E7C the inner side shows 303B44 under the crease.
# Per side (the reference's right housing sits 1-2 px further out): the upper face's corners, top inner, top outer,
# crease outer, crease inner; then the lower face's, crease inner, crease outer, its outer edge, the cut bottom
# corner, bottom inner. The inner side's back edge: px 131.5 on row 466.
DREAM_HOUSING = {
    -1: (((140.8, 417.4), (182.2, 422.6), (181.2, 446.2), (139.2, 439.6)),
         ((139.2, 439.6), (181.2, 446.2), (177.8, 467.0), (172.5, 487.0), (135.5, 481.5))),
    1: (((141.5, 417.5), (182.2, 422.6), (181.5, 446.3), (140.8, 439.6)),
        ((140.8, 439.6), (181.5, 446.3), (177.6, 468.0), (172.5, 487.0), (137.5, 482.3))),
}
DREAM_HOUSING_BACK = (131.5, 466)
DREAM_HOUSING_NY = (0.36, 0.0)
# What sits on the fronts, measured pixel by pixel (|px| from the centre line, row): the black switch blocks (DARK reads
# 1F2425 upright), each on its face (0 upper, 1 lower), standing out a little (thin: the eye looks down on them, so a
# thick one shows its lit top as a stripe). The left lamp block runs over the crease, so it folds with the housing: its
# lower part reads darker (30 against 47), as in the reference. Left: the lamp block, the turn-signal knob with its tab
# down the middle, the horn button. Right: the starter block, the P button.
DREAM_SWITCH_H = 0.0015
DREAM_SWITCHES = {
    -1: [(((157.0, 425.0), (175.5, 428.0), (174.6, 445.2), (156.2, 442.3)), 0),
         (((156.2, 442.3), (174.6, 445.2), (174.5, 447.0), (173.0, 449.0), (156.0, 446.0)), 1),
         (((143.0, 451.2), (171.5, 457.3), (171.0, 465.8), (161.0, 465.6), (160.8, 468.8), (152.4, 468.8),
           (152.4, 463.0), (143.0, 463.0)), 1),
         (((148.0, 469.7), (161.8, 472.0), (161.6, 484.2), (151.5, 483.0), (148.0, 479.8)), 1)],
    1: [(((143.4, 448.0), (173.6, 452.4), (171.8, 470.8), (143.4, 465.3)), 1),
        (((143.1, 471.4), (167.0, 475.7), (167.0, 485.3), (143.1, 481.4)), 1)],
}


def stroke_ring(outer, inner):
    """A ring of four quads between two quads of corners (a symbol's stroke)."""
    return [(outer[i], outer[(i + 1) % 4], inner[(i + 1) % 4], inner[i]) for i in range(4)]


# The flat marks on them, as thin as paint (front faces only, just proud of the blocks): the lamp symbols (a lamp, a
# ring), the knobs and lit top edges, the P. Colours read as the reference's: the symbols 8B-91 grey on the upper face
# (CUB_RING), the lit edges 323739 upright (VISION_KEY_GREY), the knobs 41-4D (CUB_GREY, METAL), the P as light as
# the upright face allows (OFF_WHITE).
DREAM_MARK_H = DREAM_SWITCH_H + 0.0003
DREAM_MARKS = {
    -1: [(q, CUB_RING, 0) for q in [((166.0, 429.5), (169.8, 429.9), (169.8, 434.9), (166.0, 434.2)),
                                    ((164.25, 437.85), (169.6, 438.1), (169.6, 442.9), (164.25, 442.5))]
         + stroke_ring(((161.1, 429.0), (166.0, 429.4), (166.0, 434.0), (161.1, 432.8)),
                 ((162.5, 430.0), (165.0, 430.2), (165.0, 432.8), (162.5, 431.8)))
         + stroke_ring(((160.0, 437.0), (164.6, 437.2), (164.6, 442.0), (160.0, 441.0)),
                 ((161.0, 438.0), (163.4, 438.0), (163.4, 441.0), (161.0, 440.0)))]
        + [(((153.2, 455.7), (162.4, 456.9), (162.4, 460.0), (153.2, 458.4)), CUB_GREY, 1),
           (((150.5, 471.9), (161.8, 474.0), (161.8, 476.2), (150.5, 474.0)), VISION_KEY_GREY, 1)],
    1: [(((143.5, 445.6), (173.5, 450.0), (173.5, 452.5), (143.5, 448.0)), METAL, 1),
        (((155.0, 451.0), (162.5, 452.0), (162.5, 454.6), (155.0, 453.6)), METAL, 1),
        (((143.1, 471.4), (167.0, 475.7), (167.0, 477.7), (143.1, 473.4)), VISION_KEY_GREY, 1)]
       + [(q, OFF_WHITE, 1) for q in [((152.0, 476.0), (153.0, 476.0), (153.0, 481.6), (152.0, 481.6)),
                                      ((153.0, 476.0), (154.6, 476.0), (154.6, 477.0), (153.0, 477.0)),
                                      ((154.0, 477.0), (155.0, 477.0), (155.0, 478.9), (154.0, 478.9)),
                                      ((153.0, 478.9), (155.0, 478.9), (155.0, 479.9), (153.0, 479.9))]
          + stroke_ring(((155.0, 479.0), (158.0, 479.0), (158.0, 482.0), (155.0, 482.0)),
                  ((156.0, 480.0), (157.0, 480.0), (157.0, 481.0), (156.0, 481.0)))],
}
# The right housing's black cable, from under it into the neck (its centre line, |px| and row)
DREAM_CABLE = [(158, 488.5), (152, 491.5), (145, 494.5), (130, 496), (115, 495.2), (100, 495.8), (88, 497),
               (78, 498.5), (68, 500), (55, 501.5)]
DREAM_MOUNT = (155, 381, 406, 0.012)              # the black mirror mounts on the arms' tops: |px|, top and base rows; radius
# The black stalk's centre line, up from the mount, bending out toward the mirror (reference_dream.png's; its round
# mirror is replaced by the second Dream reference's rectangular one, MIRROR_STYLES["Dream"])
DREAM_STALK = [(156, 376), (158, 370), (161, 364), (166, 359), (173, 355), (182, 350), (212, 337)]


def dream_plate(b, s, quad, at, n, colour, back, away=False):
    """A plate over the reference outline (|px|, row corners, clockwise as seen) on the plane through `at` with normal n
    (toward the rider), reaching `back` m behind it (0: the front face alone, a flat mark), on side s (worked on the
    right, mirrored for the left). away: it reaches back straight away from the eye, so its sides never show.
    Returns its front corners."""
    m = lambda p: Vector((s * p.x, p.y, p.z))
    front = [on_plane(REF_W / 2 + px, py, at, n) for px, py in quad]
    k = len(front)
    vf = [b.bm.verts.new(m(p)) for p in front]
    faces = [b.bm.faces.new(vf)]
    if back > 0:
        rear = [p + ((p - Vector((0, EYE_HEIGHT, 0))).normalized() if away else -n) * back for p in front]
        vr = [b.bm.verts.new(m(p)) for p in rear]
        faces.append(b.bm.faces.new(list(reversed(vr))))
        faces += [b.bm.faces.new((vf[i], vr[i], vr[(i + 1) % k], vf[(i + 1) % k])) for i in range(k)]
    b.paint(faces, colour)
    b.face_out(faces, faces[0], m(sum(front, Vector()) / k - n * 0.01))
    return front


def plane_through(p, q, ny):
    """The plane through the line pq turned so that its normal (toward the rider) has the y `ny`: (p, normal)."""
    u = (q - p).normalized()
    up = (Y - u * u.dot(Y)).normalized()
    across = u.cross(up)
    if across.dot(Vector((0, EYE_HEIGHT, 0)) - p) < 0:
        across = -across
    lo, hi = -math.pi / 2, math.pi / 2
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (across * math.cos(mid) + up * math.sin(mid)).y < ny else (lo, mid)
    return p, (across * math.cos(lo) + up * math.sin(lo)).normalized()


def bike_front_dream():
    b = Builder()
    # the head's corners pulled toward the dial's plane, the rest toward the arms' depth: the faces alone leave depth
    # free enough to throw corners metres off (every face still right from the eye, nonsense from anywhere else)
    head = {n: on_plane(REF_W / 2 + DREAM_CORNERS[n][0], DREAM_CORNERS[n][1], DREAM_C, DREAM_N).z
            for n in ("top0", "top1", "k1_0", "cor", "k2_0", "k2_1", "rec1", "rec2", "rec3", "rec0")}
    points = solve_cover(DREAM_CORNERS, DREAM_FACES, DREAM_HELD, prior=head, spread=0.03)
    cover_faces(b, points, DREAM_FACES)
    arm = [points[n] for n in ("sideA", "endA", "endB", "sideB")]      # the arm's top, for the mirror mounts
    arm_n = (arm[2] - arm[0]).cross(arm[1] - arm[3]).normalized()
    arm_c = sum(arm, Vector()) / 4
    face = [points[n] for n in ("sideB", "endB", "endC", "sideC")]     # the arm's front, where the housings come out
    arm_front = (sum(face, Vector()) / 4, (face[2] - face[0]).cross(face[1] - face[3]).normalized())
    for s in (1, -1):
        # the housing: its top edge on the arm's front, the upper face turned up from it, the lower face down from the
        # crease, upright; how deep it goes from where the reference shows its inner side's back edge
        upper, lower = DREAM_HOUSING[s]
        lift = lambda c, plane: on_plane(REF_W / 2 + c[0], c[1], *plane)
        faces = [plane_through(lift(upper[0], arm_front), lift(upper[1], arm_front), DREAM_HOUSING_NY[0])]
        faces.append(plane_through(lift(upper[3], faces[0]), lift(upper[2], faces[0]), DREAM_HOUSING_NY[1]))
        bx, by = DREAM_HOUSING_BACK
        k = (by - lower[0][1]) / (lower[4][1] - lower[0][1])
        edge = lift((lower[0][0] + (lower[4][0] - lower[0][0]) * k, by), faces[1])
        lo, hi = 0.0, 0.1
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if project(edge - faces[1][1] * mid)[0] > REF_W / 2 + bx else (lo, mid)
        for outline, (at, n) in zip((upper, lower), faces):
            dream_plate(b, s, outline, at, n, DREAM_SWITCH, lo)
        for outline, i in DREAM_SWITCHES[s]:
            at, n = faces[i]
            dream_plate(b, s, outline, at + n * DREAM_SWITCH_H, n, DARK, DREAM_SWITCH_H + 0.001)
        for outline, colour, i in DREAM_MARKS[s]:
            at, n = faces[i]
            dream_plate(b, s, outline, at + n * DREAM_MARK_H, n, colour, 0)
        front = [lift(c, faces[1]) for c in lower]
        if s > 0:                   # the cable, from the housing's bottom down into the neck
            z0, z1 = front[4].z, points["chin"].z
            cable = [at_depth(REF_W / 2 + px, py, z0 + (z1 - z0) * i / (len(DREAM_CABLE) - 1))
                     for i, (px, py) in enumerate(DREAM_CABLE)]
            b.tube([(p, 0.0026, 0.0026) for p in cable], CUB_BLACK, octagon(), hint=Y)
        # the mirror mount on the arm's top, and the stalk up from it, its depth eased from the mount's to the joint's
        dx, top_row, base_row, r = DREAM_MOUNT
        base = on_plane(REF_W / 2 + dx, base_row, arm_c, arm_n)
        lo, hi = base.y, base.y + 0.2
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if project(Vector((base.x, mid, base.z)))[1] > top_row else (lo, mid)
        base, top = Vector((s * base.x, base.y - 0.006, base.z)), Vector((s * base.x, lo, base.z))
        b.cylinder((base + top) / 2, Y, r, r * 0.92, (top - base).length, 12, DARK)   # its upright side: 1F2325 lit
        joint = mirror_mount(s, "Dream")
        last = len(DREAM_STALK) - 1      # its last pixel at the joint's depth, behind the mirror's inner edge
        stalk = [top - Y * 0.004] + [at_depth(REF_W / 2 + s * px, py, top.z + (joint.z - top.z) * k / last)
                                     for k, (px, py) in enumerate(DREAM_STALK)] + [joint]
        b.tube([(p, 0.0045, 0.0045) for p in stalk], DARK, ngon(8), hint=Z)
    front_body(b, CREAM, DREAM_BODY, 0.19, fork_colour=DARK)   # the cream leg shield of its traffic model's sheet
    return b.to_object("PlayerBikeFront")


# The Vision from the seat, shaped as the designer's reference image (Docs/references/reference_vision.png, 2026-11-23,
# the Cub's camera): ONE wide handlebar cover in the body blue that runs out to the grips, flat-shaded with sharp
# creases. A hood arches over a shield-shaped instrument panel (a silver rim round a dark face with a round 0-140 km/h
# gauge and an LCD, SpeedoDialVision.png); under the panel a chin with a grey key square, edged by dark creases that sweep
# down from the switches to the bottom centre; black switches set into the cover's ends; the Wave reference's black
# teardrop mirrors (the designer's pick for the Vision) on thin black stalks from black mounts on the arms; the leg
# shield's lit top either side of the neck. Positions measured on the reference.
VISION_TILT = 60.0                                # deg the panel looks up: a circle on it fits the reference's gauge
                                                  # ring within 0.3 px, and its numerals lie on one circle round it
VISION_N = Vector((0, math.sin(math.radians(VISION_TILT)), -math.cos(math.radians(VISION_TILT))))
VISION_UP = X.cross(VISION_N).normalized()        # "up" in the panel: away from the rider
VISION_C = on_plane(REF_W / 2, 419.25, Vector((0, 0, 0.60)), Z)   # the gauge's centre and the needle's pivot (the
                                                                    # ring's fit; the raised hub shows 3 px higher)
VISION_RECESS = 0.003                             # the cover's surface under the panel sits this far below it
VISION_RIM_W = 0.0072                             # the silver rim's width (4.5 px)
# The silver rim's outer edge, measured row by row on the reference: (row, half width in px), from the top of its arc
VISION_SHIELD = [(361, 0), (362, 7), (364, 22), (366, 30.5), (368, 37.5), (370, 43), (372, 48.5), (374, 53.5), (376, 57),
                 (378, 60.5), (380, 63), (382, 65.5), (384, 67), (386, 68), (390, 69), (394, 69), (398, 67.5), (402, 65.5),
                 (406, 64), (410, 62.5), (414, 60.5), (418, 58.5), (422, 56.5), (426, 54.5), (430, 52.5), (434, 50.5),
                 (438, 48), (442, 45.5), (446, 43), (450, 39), (452, 36.5), (454, 33.5), (456, 29), (457.5, 22), (458, 0)]
VISION_NEEDLE_TIP = (484, 426)                    # the reference needle's tip (at 0 km/h)
# The gauge reads 0-140 km/h over 210 deg (its numerals: 1.5 deg per km/h), 70 at the top. Cockpit sweeps SpeedoMaxKmh
# (120) symmetrically about the needle's rest, so the needle is built pointing at 60 (VISION_REST deg left of the top)
# and the sweep covers 0-120. The dial's face (build_speedo_dial.py) is laid out from the same measurements.
VISION_SWEEP = 210.0 * 120 / 140
VISION_REST = 10 * VISION_SWEEP / 120
def vision_panel(px, py):
    """(along X, along VISION_UP) on the panel of the reference pixel (px, py), from the gauge's centre."""
    p = on_plane(px, py, VISION_C, VISION_N) - VISION_C
    return Vector((p.dot(X), p.dot(VISION_UP)))


def vision_shield(grow=0.0):
    """The panel's outline, the silver rim's outer edge moved by grow, counter-clockwise in panel coordinates."""
    right = [vision_panel(REF_W / 2 + h, row) for row, h in reversed(VISION_SHIELD)]   # bottom centre up to the top
    return offset(right + [Vector((-p.x, p.y)) for p in reversed(right[1:-1])], grow)


def vision_face():
    """The dark face inside the rim, for speedo_face: its outline about its bounding rectangle's centre (the texture's
    centre), that centre (just over the panel, under the rim's top) and its size."""
    pts = vision_shield(-VISION_RIM_W)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts)))
    mid = (lo + hi) / 2
    return [p - mid for p in pts], VISION_C + VISION_N * 0.0005 + X * mid.x + VISION_UP * mid.y, hi - lo


# The cover, measured pixel by pixel on the reference (2026-11-23; corners on the right half, (px from the centre line,
# row), both sides read, their tones averaged: the reference is lit from the right, so its faces turned right show
# brighter on the right, up to 22 levels). A hood of three bands arches over the panel: a lit top, a darker back and
# its dark inner wall down to the rim; each band is four facets of one tone. Out on each arm: the lit top band, the big
# lit face T under it, down from T's lower edge the medium face M beside the panel, the dark crease C sweeping from the
# apex under T down to the neck, a light strip V from the apex and the faces F1, F2 either side of it, the darker faces
# Lw1, Lw2 under them, the dark band LD and the face UA round the P button. Under the panel the lit chin, the neck's
# front U under it. Two planes meet in a straight line: a curved crease is two straight runs, two facets of one tone.
VISION_BODY_HEX = "446A99"                        # swatch 62: the reference's blue, brightened so the lit top band fits
VISION_COVER_Z = 0.60                             # m: the depth the free corners are pulled toward
VISION_CORNERS = {
    "s0": (0, 337.5), "s1": (30, 341.9), "s2": (54, 353.2), "s3": (63, 357.9), "s4": (72, 362.6), "s5": (90, 378.4),
    "s6": (120, 386.0), "s7": (150, 396.7), "s8": (178, 410.0),
    "b0": (0, 341.6), "b1": (30, 345.4), "b2": (54, 355.9), "b3": (63, 360.2), "b4": (72, 364.8), "b5": (90, 380.6),
    "b6": (104, 392.3), "b7": (178, 415.5),
    "h0": (0, 346.5), "h1": (30, 351.6), "h2": (54, 361.6), "h3": (63, 367.3), "h4": (72, 374.0), "tip": (77.5, 384.5),
    "r0": (0, 361.0), "r1": (30, 365.9), "r2": (54, 374.2), "r3": (63, 380.0), "r4": (69, 389.0), "rM": (58.5, 418.0),
    "tA": (80.5, 393.8), "tL": (67.5, 419.3), "tD": (178, 435.0), "P1": (120, 416.5), "X": (127, 414.8),
    "P2": (132, 413.5), "kM": (93, 429.5), "k3": (63.5, 450.5), "cA": (45, 443.0), "cM": (38, 465.5),
    "cB": (18, 476.4), "cC": (0, 478.5), "c0": (0, 458.0), "c1": (24, 457.3),
    "v1": (113.5, 440.0), "vR": (127.5, 437.5), "vB": (116, 455.0), "fC": (96, 437.5), "m1": (84, 446.6),
    "m4": (67, 466.5), "lB": (109, 465.3), "lE": (176, 452.0), "lF": (176, 467.0), "lG": (121, 471.5),
    "uG": (123, 485.0), "uF": (176, 489.0), "lH": (110, 480.0), "lI": (88, 480.0), "lJ": (66, 484.5),
    "n1": (36, 489.0), "n3": (0, 499.5), "nS": (55, 503.0), "nb1": (50, 540.0), "nb0": (0, 540.0),
}
VISION_RIM = ("r0", "r1", "r2", "r3", "r4", "rM", "cA", "c0", "c1")   # on the panel's plane, under the silver rim


def _vision_faces():
    tone = lambda corners, hex_rgb, **k: tone_face(corners, VISION_BODY, hex_rgb, VISION_BODY_HEX, **k)
    cols = ("0", "1", "2", "3", "4")
    faces = [tone(("s0", "s1", "b1", "b0"), "466389"), tone(("b0", "b1", "h1", "h0"), "2E4B6C"),
             tone(("h0", "h1", "r1", "r0"), "1C314A")]
    for a, c in zip(cols[1:], cols[2:]):
        faces += [tone(("s" + a, "s" + c, "b" + c, "b" + a), "466389"),
                  tone(("b" + a, "b" + c, "h" + c, "h" + a), "2E4B6C")]
        if c != "4":
            faces.append(tone(("h" + a, "h" + c, "r" + c, "r" + a), "1C314A"))
    return faces + [
        tone(("s4", "s5", "b5", "b4"), "466389"),
        tone(("h3", "h4", "tip", "r4", "r3"), "1C314A"),                                      # the wall's end
        tone(("b5", "s5", "s6", "s7", "s8", "b7", "b6"), "3E5E86"),                           # the arm's lit top band
        tone(("h4", "b4", "b5", "b6", "tA", "tip"), "325279"),                                # the hood's shoulder
        tone(("tip", "tA", "tL", "rM", "r4"), "36567C"),                                      # beside the panel
        tone(("tA", "b6", "b7", "tD", "P2", "X", "P1", "tL"), "3E5B83", weight=6),           # T
        tone(("tL", "P1", "kM", "k3", "cM", "cA", "rM"), "325178", weight=3),                 # M
        tone(("P1", "X", "v1", "fC"), "2E476B"),                                              # F1
        tone(("X", "P2", "vR", "vB", "v1"), "345378"),                                        # V
        tone(("P2", "tD", "lE", "vR"), "335075", weight=3),                                   # F2
        tone(("P1", "fC", "m1", "kM"), "1B2E47"),                                             # the crease C
        tone(("kM", "m1", "m4", "k3"), "1B2E47"),
        tone(("k3", "m4", "lJ", "nS", "nb1", "nb0", "n3", "n1"), "1B2E47"),                   # it falls down the neck
        tone(("fC", "v1", "vB", "lB", "m4", "m1"), "233A56", weight=3),                       # Lw1
        tone(("vR", "lE", "lF", "lG", "lB", "vB"), "243A57", weight=3),                       # Lw2
        tone(("m4", "lB", "lG", "uG", "lH", "lI", "lJ"), "17283F"),                           # LD
        tone(("lG", "lF", "uF", "uG"), "243854"),                                             # UA, round the P button
        tone(("cB", "cM", "k3", "n1"), "223856"),                                             # the neck's front U
        tone(("cC", "cB", "n1", "n3"), "223856", across=True),
        tone(("c0", "c1", "cB", "cC"), "37547B", across=True, weight=3),                      # the chin
        tone(("c1", "cA", "cM", "cB"), "37547B", weight=3),
        Face(("s8", "b7", "tD", "lE", "lF", "uF"), VISION_BODY),                              # the arm's end, hidden
    ]


VISION_FACES = _vision_faces()
# The leg shield under the cover, measured beside the neck on the reference's left (the cable crosses the right one;
# the HUD's message hides the rest): a lit rounded top (its outline an arc, rows 483.5-510, out to 127 px) over a dark
# front that falls past the frame's bottom, its outer edge 127-128.5 px out. Its depth is free in the picture: held
# behind the neck at the centre.
VISION_APRON_Z = 0.66
VISION_APRON_CORNERS = {"p0": (0, 492.0), "p1": (66, 485.5), "p2": (84, 483.5), "p3": (100, 486.0), "p4": (114, 492.5),
                        "p5": (123, 501.0), "p6": (127, 510.0), "q0": (0, 497.0), "q2": (84, 495.5), "q3": (106, 499.5),
                        "e6": (128.5, 800.0), "e0": (0, 800.0)}
VISION_APRON_FACES = [
    tone_face(("p0", "p1", "p2", "p3", "p4", "p5", "p6", "q3", "q2", "q0"), VISION_BODY, "365477", VISION_BODY_HEX, across=True),
    tone_face(("q0", "q2", "q3", "p6", "e6", "e0"), VISION_BODY, "1F3550", VISION_BODY_HEX, across=True),
]
# The black switch pods set into the arms' ends, measured on the reference (|px|, row; the left ones on the left side):
# (outline, colour) each, the first the pod, the rest flat marks on it: its lit top edge or rocker, its light symbols
# (the lamp switch's two lamps, the horn, the P of the idling stop)
VISION_PODS = {
    1: [[(((148.5, 413.5), (169.5, 419.0), (167.5, 444.0), (147.0, 435.5)), DARK),                 # the starter
         (((151.5, 416.5), (166.5, 420.5), (166.0, 431.0), (151.0, 428.0)), CUB_BLACK),
         (((151.0, 428.0), (166.0, 431.0), (165.5, 440.5), (150.5, 433.0)), BLACK)],
        [(((136.5, 474.0), (158.5, 476.5), (161.0, 486.5), (135.0, 485.5)), CUB_BLACK),            # the P button
         (((136.5, 474.0), (158.5, 476.5), (158.8, 478.5), (136.3, 476.5)), DARK)]
        + [(q, CUB_RING) for q in [((145.5, 479.5), (146.7, 479.5), (146.7, 486.0), (145.5, 486.0)),
                                   ((146.7, 479.5), (148.5, 479.5), (148.5, 480.6), (146.7, 480.6)),
                                   ((148.0, 480.6), (149.0, 480.6), (149.0, 482.6), (148.0, 482.6)),
                                   ((146.7, 482.4), (148.5, 482.4), (148.5, 483.4), (146.7, 483.4))]
                                  + stroke_ring(((149.5, 482.5), (152.5, 482.5), (152.5, 486.0), (149.5, 486.0)),
                                                ((150.5, 483.5), (151.5, 483.5), (151.5, 485.0), (150.5, 485.0)))]],
    -1: [[(((147.0, 413.0), (167.0, 418.0), (166.5, 444.0), (146.0, 435.0)), DARK),               # the lamp switch
          (((150.0, 416.0), (165.0, 420.0), (164.5, 440.0), (149.5, 432.5)), CUB_BLACK)]
         + [(q, CUB_RING) for row in (0.0, 8.0) for q in
            stroke_ring(((154.0, 418.5 + row), (158.5, 419.2 + row), (158.5, 424.2 + row), (154.0, 423.5 + row)),
                        ((155.3, 419.8 + row), (157.2, 420.2 + row), (157.2, 422.9 + row), (155.3, 422.5 + row)))
            + [((159.3, 419.5 + row), (162.0, 420.0 + row), (162.0, 424.5 + row), (159.3, 424.0 + row))]],
         [(((130.5, 446.5), (162.0, 451.0), (163.5, 464.0), (130.0, 466.0)), CUB_BLACK),          # the horn
          (((130.5, 446.5), (162.0, 451.0), (162.3, 453.0), (130.4, 449.0)), DARK),
          (((141.0, 457.5), (149.0, 457.5), (149.0, 460.0), (141.0, 460.0)), CUB_RING),
          (((149.0, 456.0), (154.0, 455.5), (154.0, 462.0), (149.0, 461.5)), CUB_RING)],
         [(((144.5, 474.0), (159.0, 478.5), (160.0, 487.5), (145.0, 484.0)), CUB_BLACK),          # the turn signals
          (((144.5, 474.0), (159.0, 478.5), (159.2, 480.5), (144.6, 476.0)), DARK)]],
}
# The mirrors: the Wave reference's (designer, 2026-11-23: the Vision has them too), traced on it (same camera; |px|
# from the centre line, row): a black-rimmed teardrop, its round end out, its tip in and low where the stalk meets it
VISION_MIRROR = [(260, 269), (290, 270.5), (330, 272), (344, 277), (354, 289), (356, 298), (352, 311), (344, 323),
                 (332, 335), (316, 343), (294, 348), (266, 351), (248, 349), (234, 343), (222, 333), (219, 321),
                 (221, 309), (228, 295), (240, 281), (250, 273)]
VISION_MIRROR_RIM = 4.5                           # px: its black rim round the glass
VISION_POD_PROUD, VISION_POD_BACK = 0.003, 0.02   # m a pod stands in front of the cover, and how far back it reaches
VISION_KEY = ((-9.5, 459.0), (9.5, 459.0), (9.5, 472.0), (-9.5, 472.0))   # the grey key square on the chin
VISION_MOUNT = (154.5, 385.0, 400.5, 0.0125)      # the black mirror mount: |px|, its top and base rows; radius (m)
# The mirror stalk's centre line on the reference (px from the centre line, row): up from the mount, bending out to the
# mirror's tip (VISION_MIRROR's, low on its inner side)
VISION_STALK = [(158, 378), (159.5, 372), (163.5, 366), (173, 360), (184.5, 354), (195, 348), (207, 342), (218.5, 336),
                (222, 335)]
# The right switch's black cable (centre line, |px|, row), 6 px thick, from under the arm into the neck
VISION_CABLE = [(172, 488), (160, 490.5), (150, 492), (138, 492.5), (126, 492.5), (114, 491), (102, 490), (90, 489),
                (78, 490), (66, 491.5), (56, 493.5)]


def vision_cover():
    """The cover's corners, solved: those under the rim on the panel's plane, VISION_RECESS under it."""
    plane_c = VISION_C - VISION_N * VISION_RECESS
    held = {n: on_plane(REF_W / 2 + VISION_CORNERS[n][0], VISION_CORNERS[n][1], plane_c, VISION_N).z for n in VISION_RIM}
    return solve_cover(VISION_CORNERS, VISION_FACES, held, prior=VISION_COVER_Z, spread=0.05)


def cover_at(points, corners, faces, dx, row):
    """The point of a solved cover that the reference shows at (|dx|, row), and its face's normal (toward the rider);
    None off the cover."""
    for f in faces:
        poly = [corners[n] for n in f.corners]
        inside = False
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if (y0 > row) != (y1 > row) and dx < x0 + (row - y0) * (x1 - x0) / (y1 - y0):
                inside = not inside
        if inside:
            c, n = face_plane(points, f)
            return on_plane(REF_W / 2 + dx, row, c, n), n
    return None


def cover_pod(b, s, parts, points, corners, faces):
    """A pod (parts[0]) square on to the eye, in front of a solved cover wherever it shows it, reaching back along the
    view rays (its sides never show), and its flat marks. One hanging under the cover is anchored on the cover straight
    above its middle."""
    eye = Vector((0, EYE_HEIGHT, 0))
    outline = parts[0][0]
    mid = [sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)]
    while cover_at(points, corners, faces, *mid) is None:
        mid[1] -= 1.0
    p, _ = cover_at(points, corners, faces, *mid)
    n = (eye - p).normalized()
    under = [cover_at(points, corners, faces, *q) for q in outline]
    at = p + n * (max([(q[0] - p).dot(n) for q in under if q] + [0.0]) + VISION_POD_PROUD)
    dream_plate(b, s, outline, at, n, parts[0][1], VISION_POD_BACK, away=True)
    for quad, colour in parts[1:]:
        dream_plate(b, s, quad, at + n * 0.0004, n, colour, 0)


def cover_mount(points, s, corners, faces, mount):
    """A black mirror mount on an arm's top (mount: |px|, its top and base rows, radius): (base, top) of its axis, the
    base sunk into the cover."""
    dx, top_row, base_row, _ = mount
    base, _ = cover_at(points, corners, faces, dx, base_row)
    lo, hi = base.y, base.y + 0.2   # the top: straight above the base, on the ray through its row
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if project(Vector((base.x, mid, base.z)))[1] > top_row else (lo, mid)
    return Vector((s * base.x, base.y - 0.006, base.z)), Vector((s * base.x, lo, base.z))


def bike_front_vision():
    b = Builder()
    points = vision_cover()
    cover_faces(b, points, VISION_FACES, VISION_CORNERS)
    # the panel's silver rim: a flat raised band round the dark face
    ring = lambda grow, out: [VISION_C + VISION_N * out + X * p.x + VISION_UP * p.y for p in vision_shield(grow)]
    b.loft([ring(-VISION_RIM_W, -0.002), ring(-VISION_RIM_W, 0.0025), ring(0.0, 0.0025), ring(0.0, -VISION_RECESS - 0.002)],
           CUB_RING, caps=(False, False))
    # the grey key square on the chin
    key, _ = cover_at(points, VISION_CORNERS, VISION_FACES, 0.0, 465.5)
    key_n = (Vector((0, EYE_HEIGHT, 0)) - key).normalized()
    dream_plate(b, 1, VISION_KEY, key + key_n * 0.0015, key_n, VISION_KEY_GREY, 0.004, away=True)
    for s in (1, -1):
        for parts in VISION_PODS[s]:
            cover_pod(b, s, parts, points, VISION_CORNERS, VISION_FACES)
        # the mirror mount, and the thin stalk up from it, bending out to the mirror's tip (its depth eased from the
        # mount's to just behind the mirror's rim there)
        base, top = cover_mount(points, s, VISION_CORNERS, VISION_FACES, VISION_MOUNT)
        b.cylinder((base + top) / 2, Y, VISION_MOUNT[3], VISION_MOUNT[3] * 0.92, (top - base).length, 12, CUB_BLACK)
        rot, centre = mirror_frame(s, "Vision")
        head_z = on_plane(REF_W / 2 + s * VISION_STALK[-1][0], VISION_STALK[-1][1], centre, rot @ -Z).z + 0.006
        stalk = [top - Y * 0.004] + [at_depth(REF_W / 2 + s * px, py, top.z + (head_z - top.z) * k / (len(VISION_STALK) - 1))
                                     for k, (px, py) in enumerate(VISION_STALK)]
        b.tube([(p, 0.0062, 0.0062) for p in stalk], CUB_BLACK, ngon(8), hint=Z)
    # the right switch's black cable, from under the arm into the neck, behind the cover's bottom edge
    z0, z1 = points["uF"].z + 0.01, points["nS"].z + 0.01
    cable = [at_depth(REF_W / 2 + px, py, z0 + (z1 - z0) * i / (len(VISION_CABLE) - 1)) for i, (px, py) in enumerate(VISION_CABLE)]
    pixel = lambda p: (at_depth(project(p)[0] + 1, project(p)[1], p.z) - p).length
    b.tube([(p, 3.0 * pixel(p), 3.0 * pixel(p)) for p in cable], CUB_BLACK, octagon(), hint=Y)
    apron = solve_cover(VISION_APRON_CORNERS, VISION_APRON_FACES, {"p0": VISION_APRON_Z, "q0": VISION_APRON_Z},
                        prior=VISION_APRON_Z, spread=0.05)
    cover_faces(b, apron, VISION_APRON_FACES, VISION_APRON_CORNERS)
    front_body(b, VISION_BODY, VISION_BODY, 0.25, fork_colour=DARK, shield=False)
    return b.to_object("PlayerBikeFrontVision")


# The Wave from the seat, rebuilt after the designer's reference (Docs/references/reference_wave.png, 2026-11-23; the
# Vision's camera): ONE handlebar cover in the body blue, flat-shaded with sharp creases. A hood arches over a bow-tie
# instrument panel (a lighter grey bezel; a round 0-140 km/h gauge in a blue ring in the middle, its scale red from 90
# up; a silver chevron on each wing round its lamps: SpeedoDialWave.png), its lit lip turning down into the arms' top
# strips; a chin band under the panel; under the arms the dark front falling down the neck; black switch housings under
# the arms' ends; the teardrop mirrors (the Vision's, traced on this image) on black stalks from black mounts; the leg
# shield's lit top either side of the neck. Positions measured on the reference.
WAVE_TILT = 69.1                                  # deg the panel looks up: a circle on it fits the gauge's blue ring
                                                  # within 0.4 px (rows 382-442; its bottom hides under the chin band)
WAVE_N = Vector((0, math.sin(math.radians(WAVE_TILT)), -math.cos(math.radians(WAVE_TILT))))
WAVE_UP = X.cross(WAVE_N).normalized()            # "up" in the panel: away from the rider
WAVE_C = on_plane(REF_W / 2, 415.9, Vector((0, 0, 0.60)), Z)   # the gauge's centre and the needle's pivot
WAVE_RECESS = 0.003                               # the cover round the panel sits this far below it
WAVE_RIM_INSET = 0.0018                           # and tucks this far under its edge
# The panel's outline, measured on the reference (its non-cover pixels, both sides averaged): (px from the centre line,
# row) on the right half, from the top centre round the wing's apex back to the bottom centre
WAVE_PANEL = [(0, 373), (10, 374), (20, 375), (30, 377), (40, 379), (50, 381.5), (55, 383.5), (60, 385.5), (65, 388),
              (70, 390), (75, 392.5), (80, 395), (85, 399.5), (87.5, 402), (85, 405.5), (80, 410), (70, 420), (60, 430.5),
              (55, 433.5), (50, 438), (45, 442), (35, 444.5), (30, 447.5), (20, 451), (10, 453), (0, 454.5)]
WAVE_NEEDLE_TIP = (475, 427)                      # the reference needle's tip (at 0 km/h)
WAVE_NEEDLE_TAIL = 0.019                          # m: its counterweight behind the hub, out to (525, 415)
# The gauge reads 0-140 km/h at WAVE_SCALE deg per km/h, 70 at the top (its ticks 10-120 and its numerals; the 0 and 140
# ticks the reference draws 3 and 1 deg in); the dial's face (build_speedo_dial.py) is laid out from the same
# measurements. The reference draws the hub 1.4 px under the ring's centre and the needle from it to (475, 427), on the
# 0 tick: the pivot sits under the hub's middle (its cylinder's centre, 3 mm up the axis), 1 mm over the face; the
# needle rests on the reference's tip and sweeps to the 120 tick. Cockpit sweeps SpeedoMaxKmh (120) symmetrically
# about the needle's rest, so it is built pointing half the sweep on from 0 (WAVE_REST deg left of the top).
WAVE_SCALE = 1.59
WAVE_HUB = 0.0084                                 # m: the hub's radius, 10.5 px across
WAVE_PIVOT = on_plane(REF_W / 2, 417.3, WAVE_C + WAVE_N * 0.0045, WAVE_N) - WAVE_N * 0.003


def _wave_angle(p):
    """Degrees clockwise from the gauge's top, seen from the pivot, of a point over the panel."""
    v = p - WAVE_PIVOT
    return math.degrees(math.atan2(v.dot(X), v.dot(WAVE_UP)))


_tip = on_plane(*WAVE_NEEDLE_TIP, WAVE_PIVOT + WAVE_N * 0.002, WAVE_N) - WAVE_PIVOT - WAVE_N * 0.002
WAVE_NEEDLE_LEN = _tip.length
_tick120 = math.radians(WAVE_SCALE * 50)          # the 120 tick, 0.9 dial units (0.0657 m) out from the gauge's centre
WAVE_SWEEP = _wave_angle(WAVE_C + (WAVE_UP * math.cos(_tick120) + X * math.sin(_tick120)) * 0.0657) \
    - _wave_angle(WAVE_PIVOT + _tip)
WAVE_REST = -(_wave_angle(WAVE_PIVOT + _tip) + WAVE_SWEEP / 2)


def wave_panel(px, py):
    """(along X, along WAVE_UP) on the panel of the reference pixel (px, py), from the gauge's centre."""
    p = on_plane(px, py, WAVE_C, WAVE_N) - WAVE_C
    return Vector((p.dot(X), p.dot(WAVE_UP)))


def wave_outline(grow=0.0):
    """The panel's outline moved out by grow (m), counter-clockwise in panel coordinates."""
    right = [wave_panel(REF_W / 2 + dx, row) for dx, row in reversed(WAVE_PANEL)]   # bottom centre up to the top
    return offset(right + [Vector((-p.x, p.y)) for p in reversed(right[1:-1])], grow)


def wave_rim():
    """The cover's edge round the panel (the outline WAVE_RIM_INSET inside it), as reference pixels (dx, row) in
    WAVE_PANEL's order."""
    pts = [project(WAVE_C + X * p.x + WAVE_UP * p.y) for p in reversed(wave_outline(-WAVE_RIM_INSET)[:len(WAVE_PANEL)])]
    return [(x - REF_W / 2, y) for x, y in pts]


def wave_face():
    """The panel, for speedo_face: its outline about its bounding rectangle's centre (the texture's centre), that centre
    (just over the panel's plane) and its size."""
    pts = wave_outline()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts)))
    mid = (lo + hi) / 2
    return [p - mid for p in pts], WAVE_C + WAVE_N * 0.0005 + X * mid.x + WAVE_UP * mid.y, hi - lo


# The cover, measured pixel by pixel on the reference (2026-11-23; corners on the right half, (px from the centre line,
# row); both sides read, their tones within 2 levels: lit evenly). The hood: its lit lip (s down to the dark line d),
# the band under it (down to i) and its dark inner wall down to the panel, each six facets of one tone; the lip turns
# down into the arm's top strip T. Under them on the arm the big face A (it runs down the block at the arm's end), M
# under it beside the panel, the dark strip S and the block's underside K, the small N under its corner; round the
# panel's bottom the chin band C; under the arm and the chin the dark front F, falling down the neck, edged by G.
WAVE_BODY_HEX = "435F89"                          # swatch 68: the reference's blue, brightened so the lit lip fits
WAVE_COVER_Z = 0.60                               # m: the depth the free corners are pulled toward
_WAVE_RIM = wave_rim()
WAVE_WALL = {"w0": 0, "w1": 2, "w2": 4, "w3": 6, "w4": 9, "w5": 11, "wA": 13}   # the wall's foot: WAVE_PANEL's points
WAVE_CHIN = tuple(f"p{i}" for i in range(14, len(WAVE_PANEL)))                   # the chin band's top: the panel's bottom
# The lit bevel under the panel (2026-11-23): from the panel's bottom (WAVE_CHIN) down to these rows, 5 px deep at the
# middle, 9 out at the tip (|px|, row, at WAVE_CHIN's px)
WAVE_CHIN_FACE = ("wA", "cT", "cM", "cK", "cF", "cb1", "cb2", "cb0")              # C, down from the panel's tip
WAVE_LIP = {f"l{i}": (WAVE_PANEL[i][0], row) for i, row in zip(range(14, len(WAVE_PANEL)), (
    414.5, 419.5, 429.0, 438.5, 442.5, 445.8, 449.3, 452.7, 454.2, 456.6, 458.5, 459.7))}
WAVE_CORNERS = {
    "s0": (0, 347.5), "s1": (20, 348.8), "s2": (40, 353.0), "s3": (55, 358.5), "s4": (70, 364.5), "s5": (80, 369.0),
    "s6": (90, 377.0),
    "d0": (0, 352.8), "d1": (20, 356.0), "d2": (40, 360.3), "d3": (55, 366.0), "d4": (70, 372.0), "d5": (80, 377.0),
    "d6": (90, 384.5),
    "i0": (0, 356.8), "i1": (20, 360.8), "i2": (40, 364.8), "i3": (55, 371.0), "i4": (70, 378.0), "i5": (80, 384.0),
    "i6": (87, 389.0),
    "t1": (97, 383.0), "t2": (145, 396.5), "t3": (181, 410.5), "u1": (100, 395.5), "u2": (145, 406.5), "u3": (181, 416.0),
    "aE": (181, 446.0), "kA": (139.5, 436.5), "sA": (138.5, 420.0), "mA": (136, 419.5), "cM": (95, 415.5),
    "cT": (95.5, 410.5), "mS": (126, 443.5), "cK": (86, 430.0), "cF": (77, 449.5), "sB": (120.5, 461.0),
    "kE": (181, 471.5), "kN": (125.5, 466.5), "n1": (142, 468.0), "n2": (141, 478.5), "n3": (137.5, 481.0),
    "n4": (126, 471.0),
    "cb1": (63, 459.0), "cb2": (39, 473.5), "cb0": (0, 481.5), "f0": (0, 800.0), "f1": (45, 800.0), "f2": (51, 501.0),
    "f3": (55, 493.0), "f4": (57, 487.0), "gL": (60, 480.0), "g1": (76, 469.0), "g2": (116, 460.0), "g3": (113, 474.0),
    "g4": (99, 475.5), "g5": (83, 479.5), "g6": (73, 486.0), "gB": (61, 493.0),
    **{n: _WAVE_RIM[i] for n, i in WAVE_WALL.items()}, **{n: _WAVE_RIM[int(n[1:])] for n in WAVE_CHIN}, **WAVE_LIP,
}


def _wave_faces():
    tone = lambda corners, hex_rgb, **k: tone_face(corners, WAVE_BODY, hex_rgb, WAVE_BODY_HEX, **k)
    cols = "0123456"
    faces = []
    for a, c in zip(cols, cols[1:]):
        foot = "wA" if c == "6" else "w" + c
        faces += [tone(("s" + a, "s" + c, "d" + c, "d" + a), "364A64" if c == "6" else "425877"),   # the lit lip
                  tone(("d" + a, "d" + c, "i" + c, "i" + a), "394C6D"),                            # the band
                  tone(("i" + a, "i" + c, foot, "w" + a), "20304A")]                               # the wall
    return faces + [
        tone(("s6", "t1", "u1", "d6"), "354864"),                                                   # the lip's turn
        tone(("t1", "t2", "u2", "u1"), "3D567A"), tone(("t2", "t3", "u3", "u2"), "3D567A"),         # T
        tone(("d6", "u1", "u2", "u3", "aE", "kA", "sA", "mA", "cM", "cT", "wA", "i6"), "354C6F", weight=6),   # A
        tone(("cM", "mA", "mS", "cF", "cK"), "32486B", weight=3),                                   # M
        tone(("mA", "sA", "kA", "sB", "mS"), "2C3F62"),                                             # S
        tone(("sB", "kA", "aE", "kE", "kN"), "233450", weight=3),                                   # K
        tone(("kN", "n1", "n2", "n3", "n4"), "22314E"),                                             # N
        tone(WAVE_CHIN_FACE + tuple(reversed(WAVE_LIP)), "2E4162", weight=3),                       # C
        tone(("wA", "l14", "p14"), "394C6B"),                                                       # the lit bevel
    ] + [
        tone((f"p{i + 1}", f"p{i}", f"l{i}", f"l{i + 1}"), "394C6B") for i in range(14, len(WAVE_PANEL) - 1)
    ] + [
        tone(("cF", "mS", "sB", "g2", "g1", "gL", "f4", "f3", "f2", "f1", "f0", "cb0", "cb2", "cb1"), "1E2E49",
             weight=3),                                                                             # F
        tone(("gL", "g1", "g2", "sB", "kN", "n4", "g3", "g4", "g5", "g6", "gB"), "1B263F"),         # G
    ]


WAVE_FACES = _wave_faces()
# The leg shield under the cover, measured on the reference's left (the cable crosses the right one): a lit top band
# (its outer edge rounding from 480 to 513 out to 128 px) over a dark front, its side 132-134 px out down past the frame.
# Its inner edge runs under the neck (F); its depth is free in the picture: held behind the neck.
WAVE_APRON_Z = 0.66
WAVE_APRON_CORNERS = {"p1": (60, 478.0), "p2": (85, 480.5), "p3": (93, 487.5), "p4": (105, 491.0), "p5": (119, 498.5),
                      "p6": (124, 503.5), "p7": (128, 513.0), "q1": (60, 484.0), "q2": (80, 484.5), "q3": (90, 490.0),
                      "q4": (100, 495.0), "q5": (110, 501.0), "q6": (118, 507.0), "q7": (124, 515.0),
                      "e7": (132.5, 525.0), "e8": (134, 800.0), "e0": (40, 800.0), "f2": (48, 501.0), "f3": (52, 493.0),
                      "f4": (54, 487.0)}
WAVE_APRON_FACES = [
    tone_face(("p1", "p2", "p3", "p4", "p5", "p6", "p7", "q7", "q6", "q5", "q4", "q3", "q2", "q1"), WAVE_BODY, "2D4368",
              WAVE_BODY_HEX),
    tone_face(("q1", "q2", "q3", "q4", "q5", "q6", "q7", "p7", "e7", "e8", "e0", "f2", "f3", "f4"), WAVE_BODY, "171F31",
              WAVE_BODY_HEX),
]
WAVE_LAMP_GREY = 69                                # the lamp switch: lighter than the other housings
WAVE_SWITCH = 17                                  # the housings' black: square to the eye it shows as the reference's
# The black switch housings under the arms' ends, measured on the reference (|px|, row; the left ones on the left
# side): (outline, colour) each, the first the housing, the rest flat marks on it (lit edges and rockers, the lamp
# switch's two lamp icons, the F and o of the right one)
WAVE_PODS = {
    1: [[(((143, 473.0), (150, 470.0), (169, 474.0), (169, 481.0), (166, 487.0), (148, 484.0)), WAVE_SWITCH),
         (((147, 472.5), (150, 470.0), (169, 474.0), (169, 475.5)), DARK),
         (((151.5, 475.0), (153.0, 475.0), (153.0, 481.0), (151.5, 481.0)), DARK),
         (((153.0, 475.0), (155.0, 475.0), (155.0, 476.5), (153.0, 476.5)), DARK),
         (((153.0, 477.5), (154.5, 477.5), (154.5, 478.7), (153.0, 478.7)), DARK)]
        + [(q, DARK) for q in stroke_ring(((155.5, 477.0), (158.5, 477.0), (158.5, 481.0), (155.5, 481.0)),
                                          ((156.5, 478.0), (157.5, 478.0), (157.5, 480.0), (156.5, 480.0)))]],
    -1: [[(((156, 421.5), (174, 424.0), (172.5, 445.0), (155, 444.0)), WAVE_LAMP_GREY)]            # the lamp switch
         + [(q, CUB_GREY) for row in (0.0, 8.0) for q in
            stroke_ring(((160.0, 425.0 + row), (164.5, 425.5 + row), (164.5, 430.0 + row), (160.0, 429.5 + row)),
                        ((161.2, 426.2 + row), (163.3, 426.5 + row), (163.3, 428.9 + row), (161.2, 428.6 + row)))
            + [((165.3, 425.5 + row), (168.0, 426.0 + row), (168.0, 430.0 + row), (165.3, 429.5 + row))]],
         [(((138, 446.5), (146, 444.5), (171, 453.5), (168, 465.0), (138, 464.5)), WAVE_SWITCH),    # the horn
          (((153, 454.0), (162, 454.5), (162, 456.5), (153, 456.0)), DARK)],
         [(((147, 471.0), (168, 472.5), (165, 484.5), (148, 481.5)), WAVE_SWITCH),                 # the turn signals
          (((150, 474.0), (165, 474.5), (165, 476.5), (150, 476.0)), DARK)]],
}
WAVE_SCREW = ((55.0, 375.5), (60.0, 375.5), (61.0, 377.5), (60.0, 380.0), (55.0, 380.0), (54.0, 377.5))   # on the wall
WAVE_MOUNT = (154.5, 383.0, 405.0, 0.0178)        # the black mirror mount: |px| of its base (its top shows at 156.4),
                                                  # its top and base rows; radius (m)
# The mirror stalk's centre line on the reference (|px|, row, its radius in m): up from the mount, bending out to the
# mirror, thickening into the housing's foot at its tip
WAVE_STALK = [(160, 380, 0.0062), (160.5, 376, 0.0062), (162, 372, 0.0062), (164.5, 368, 0.0062), (169, 364, 0.0062),
              (176, 360, 0.0062), (183, 356, 0.0062), (190, 352, 0.0062), (197, 348.5, 0.0065), (206, 344.5, 0.008),
              (214, 341, 0.010), (222, 337.5, 0.012)]
# The right switch's black cable (centre line, |px|, row), 6.5 px thick, from under the housing into the neck
WAVE_CABLE = [(166, 487.5), (158, 489.5), (150, 491.2), (140, 491.8), (130, 492.8), (120, 493.8), (110, 494.7),
              (100, 495.5), (90, 496.8), (80, 498.8), (70, 500.8), (58, 501.5)]


def wave_cover():
    """The cover's corners, solved: those round the panel on its plane, WAVE_RECESS under it. Solved with the chin face
    (C) running up to the panel, then the bevel's foot set on C's plane: left to the solver, the bevel's bright tone
    would pull C and the arms out of place."""
    plane_c = WAVE_C - WAVE_N * WAVE_RECESS
    held = {n: on_plane(REF_W / 2 + WAVE_CORNERS[n][0], WAVE_CORNERS[n][1], plane_c, WAVE_N).z
            for n in tuple(WAVE_WALL) + WAVE_CHIN}
    chin = tone_face(WAVE_CHIN_FACE + tuple(reversed(WAVE_CHIN)), WAVE_BODY, "2E4162", WAVE_BODY_HEX, weight=3)
    faces = [f for f in WAVE_FACES if not set(f.corners) & set(WAVE_LIP)] + [chin]
    points = solve_cover({n: c for n, c in WAVE_CORNERS.items() if n not in WAVE_LIP}, faces, held,
                         prior=WAVE_COVER_Z, spread=0.05)
    c, n = face_plane(points, chin)
    return points | {k: on_plane(REF_W / 2 + dx, row, c, n) for k, (dx, row) in WAVE_LIP.items()}


def bike_front_wave():
    b = Builder()
    points = wave_cover()
    cover_faces(b, points, WAVE_FACES, WAVE_CORNERS)
    screw, screw_n = cover_at(points, WAVE_CORNERS, WAVE_FACES, 57.5, 377.5)
    for s in (1, -1):
        dream_plate(b, s, WAVE_SCREW, screw + screw_n * 0.0005, screw_n, CUB_BLACK, 0)   # the hood's two screws
        for parts in WAVE_PODS[s]:
            cover_pod(b, s, parts, points, WAVE_CORNERS, WAVE_FACES)
        # the mirror mount, and the stalk up from it, out to the mirror's tip (its depth eased from the mount's to just
        # behind the mirror there)
        base, top = cover_mount(points, s, WAVE_CORNERS, WAVE_FACES, WAVE_MOUNT)
        b.cylinder((base + top) / 2, Y, WAVE_MOUNT[3], WAVE_MOUNT[3] * 0.92, (top - base).length, 12, DARK)
        rot, centre = mirror_frame(s, "Vision")
        head_z = on_plane(REF_W / 2 + s * WAVE_STALK[-1][0], WAVE_STALK[-1][1], centre, rot @ -Z).z + 0.006
        k = len(WAVE_STALK) - 1
        stalk = [(top - Y * 0.004, WAVE_STALK[0][2])] + [
            (at_depth(REF_W / 2 + s * px, py, top.z + (head_z - top.z) * i / k), r) for i, (px, py, r) in enumerate(WAVE_STALK)]
        b.tube([(p, r, r) for p, r in stalk], WAVE_SWITCH, ngon(8), hint=Z)
    # the right switch's black cable, from under its housing into the neck, behind the neck's edge
    z0, z1 = points["kE"].z + 0.01, points["f2"].z + 0.005
    cable = [at_depth(REF_W / 2 + px, py, z0 + (z1 - z0) * i / (len(WAVE_CABLE) - 1)) for i, (px, py) in enumerate(WAVE_CABLE)]
    pixel = lambda p: (at_depth(project(p)[0] + 1, project(p)[1], p.z) - p).length
    b.tube([(p, 3.2 * pixel(p), 3.2 * pixel(p)) for p in cable], WAVE_SWITCH, octagon(), hint=Y)
    apron = solve_cover(WAVE_APRON_CORNERS, WAVE_APRON_FACES, {"p1": WAVE_APRON_Z, "q1": WAVE_APRON_Z},
                        prior=WAVE_APRON_Z, spread=0.05)
    cover_faces(b, apron, WAVE_APRON_FACES, WAVE_APRON_CORNERS)
    front_body(b, WAVE_BODY, WAVE_BODY, 0.25, fork_colour=DARK, shield=False)
    return b.to_object("PlayerBikeFrontWave")


# ---------------------------------------------------------------- mirrors

# Each bike's mirrors as its reference draws them (designer, 2026-11-23; no longer one frame for all, 2026-11-13).
CUB_GLASS_D = 0.12                                # the reference's mirror, its rim included, ~10% of the frame wide
# Wave: a rounded oblong head; Cub (and Vision): a big round one; the Dream: the second Dream reference's black rounded
# rectangle, ~127 x 80 px centred at (+-282, 311) on the reference camera. drop: the stalk's joint under the centre.
MIRROR_STYLES = {
    "": {"centre": MIRROR_CENTRE, "size": (0.23, 0.13), "radius": 0.045, "glass": GLASS_SIZE, "opening": 0.03,
         "drop": 0.035},
    "Cub": {"centre": Vector((0.42, 1.205, 0.60)), "size": (CUB_GLASS_D + 0.016,) * 2, "radius": (CUB_GLASS_D + 0.016) / 2,
            "glass": (CUB_GLASS_D, CUB_GLASS_D), "opening": CUB_GLASS_D / 2, "drop": 0.05},
    "Dream": {"centre": at_depth(REF_W / 2 + 282, 311, 0.60), "size": (0.16, 0.11), "radius": 0.03,
              "glass": (0.145, 0.094), "opening": 0.022, "drop": 0.03},
    "Vision": {"centre": at_depth(REF_W / 2 + 287, 310, 0.60), "outline": VISION_MIRROR, "rim": VISION_MIRROR_RIM},
}


def mirror_outline(s, style, grow=0.0):
    """A traced mirror's outline (MIRROR_STYLES[style]["outline"], reference px) on its head's plane, in the head's own
    frame (x, y; it faces -Z), counter-clockwise, moved out by grow px."""
    rot, centre = mirror_frame(s, style)
    n = rot @ -Z
    inv = rot.inverted()
    px = (at_depth(REF_W / 2 + 1, REF_H / 2, centre.z) - at_depth(REF_W / 2, REF_H / 2, centre.z)).length   # m per px
    pts = [inv @ (on_plane(REF_W / 2 + s * dx, row, centre, n) - centre) for dx, row in MIRROR_STYLES[style]["outline"]]
    pts = [Vector((p.x, p.y)) for p in pts]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    return offset(pts, grow * px)


def mirror_head(s, style):
    """Housing with an open front for the glass, built facing -Z then turned toward the rider."""
    b = Builder()
    st = MIRROR_STYLES[style]
    if "outline" in st:     # traced: its black rim st["rim"] px wide
        opening = [Vector((p.x, p.y, 0.0)) for p in mirror_outline(s, style, -st["rim"])]
        lip = [Vector((p.x, p.y, -0.004)) for p in mirror_outline(s, style)]
    else:
        steps = 6 if style == "Cub" else 4
        opening = rounded_rect(0, 0, 0.0, *st["glass"], st["opening"], steps=steps)
        lip = rounded_rect(0, 0, -0.004, *st["size"], st["radius"], steps=steps)
    recess = [p + Vector((0, 0, 0.004)) for p in opening]
    if style == "Cub":      # a shallow 16-sided cylinder with an inset glass (the cockpit brief)
        circle = lambda r, z: [Vector((r * math.cos(2 * math.pi * i / 16), r * math.sin(2 * math.pi * i / 16), z))
                               for i in range(16)]
        opening, lip = circle(st["glass"][0] / 2, 0.0), circle(st["size"][0] / 2, -0.004)
        recess = [p + Vector((0, 0, 0.004)) for p in opening]

    def scaled(k, dz, drop=0.0):
        return [Vector((p.x * k, p.y * k - drop, dz)) for p in lip]
    rings = [recess, [p + Vector((0, 0, -0.004)) for p in opening], lip, scaled(1.03, 0.02),
             scaled(0.85, 0.048, 0.006), scaled(0.45, 0.064, 0.012)]
    n = len(lip)
    black = CUB_BLACK if style in ("Cub", "Dream", "Vision") else BLACK
    sides, caps, _ = b.loft(rings, black)
    b.paint(sides[:n] + caps[:1], GLASS)       # recess wall and back, hidden behind the glass
    b.paint(sides[n:2 * n], DARK if style == "" else black)   # the front lip (the Cub's and the Dream's: a black rim)
    rot, centre = mirror_frame(s, style)
    b.transform(Matrix.Translation(centre) @ rot.to_4x4())
    return b.to_object(f"PlayerMirror{style}{'R' if s > 0 else 'L'}")


def mirror_glass(s, style=""):
    """The glass, UVs 0..1 across its bounding rectangle (the render texture). The Cub's is a disc."""
    rot, centre = mirror_frame(s, style)
    if "outline" in MIRROR_STYLES[style]:
        local = [(p.x, p.y) for p in mirror_outline(s, style, -MIRROR_STYLES[style]["rim"])]
        lo = (min(x for x, _ in local), min(y for _, y in local))
        hi = (max(x for x, _ in local), max(y for _, y in local))
        local = [(x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2) for x, y in local]
        centre = centre + rot @ Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
        gw, gh = hi[0] - lo[0], hi[1] - lo[1]
    elif style in ("", "Dream"):
        gw, gh = MIRROR_STYLES[style]["glass"]
        local = [(-gw / 2, -gh / 2), (gw / 2, -gh / 2), (gw / 2, gh / 2), (-gw / 2, gh / 2)]
    else:
        gw, gh = MIRROR_STYLES[style]["glass"]
        k = 16 if style == "Cub" else 20
        local = [(gw / 2 * math.cos(2 * math.pi * i / k), gh / 2 * math.sin(2 * math.pi * i / k)) for i in range(k)]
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
    b.transform(Matrix.Translation(Vector((GRIP_SHIFT, 0, 0))))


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
    """A blocky low-poly fist round the grip (the cockpit brief): a palm box, four curled fingers of three boxy
    segments with hard-edged knuckles, and an opposable thumb."""
    box = ngon(4, math.pi / 4)
    # the palm: a tapered box over the back and top of the grip, from the wrist to the knuckles
    # the back of the hand covers the grip's top, from the wrist behind to the knuckles at its front (the reference)
    b.tube([((0.006, 0.004, -0.085), 0.034, 0.024), (polar(0.0, -60, 0.044), 0.047, 0.024),
            (polar(0.0, -10, 0.046), 0.051, 0.022), (polar(0.001, 35, 0.040), 0.050, 0.018)], RIDER_SKIN,
           ngon(6, math.pi / 6))
    # four fingers curled over the top and down the front of the grip; index finger inboard (-x)
    for x, w, length in ((-0.036, 0.0125, 1.0), (-0.012, 0.0128, 1.04), (0.012, 0.0125, 1.0), (0.035, 0.0115, 0.86)):
        stations = []
        for i, a in enumerate((40, 82, 126, 172)):     # from the knuckles down the grip's front and under it
            a = 40 + (a - 40) * length
            t = (0.024, 0.024, 0.021, 0.017)[i] / 2
            k = 1.15 if i in (1, 2) else 1.0            # the knuckles stand out
            stations.append((polar(x, a, 0.0205 + t), w * k, t * k))
        b.tube(stations, RIDER_SKIN, box)
    # the thumb: from the inner side of the palm, two segments resting on top of the grip toward the switches
    b.tube([(polar(-0.032, -55, 0.044), 0.015, 0.017), (polar(-0.044, -15, 0.038), 0.013, 0.013),
            (polar(-0.046, 25, 0.033), 0.010, 0.010)], RIDER_SKIN, box, hint=Y)


# The forearm falls steeply from the grip toward the bottom of the frame, as in the reference (2026-11-22).
ELBOW = Vector((0.12, -0.30, -0.36))


def bare_arm(b):
    path = [((0.004, 0.032, -0.10), 0.031, 0.026), ((0.03, -0.02, -0.18), 0.036, 0.031),
            ((0.07, -0.12, -0.27), 0.041, 0.037), (ELBOW + Vector((0, 0.03, 0.03)), 0.045, 0.041)]
    b.tube(path, RIDER_SKIN, octagon(0.5), hint=X)
    # short shirt sleeve at the elbow
    sleeve = [(ELBOW + Vector((0, 0.04, 0.035)), 0.058, 0.055), (ELBOW + Vector((0, -0.06, -0.02)), 0.064, 0.062),
              (ELBOW + Vector((0, -0.16, -0.05)), 0.066, 0.064)]
    b.tube(sleeve, NAVY, octagon(0.6), hint=X)


def poncho_sleeve(b, colour, inner_colour, seed):
    """The raincoat sleeve (the cockpit brief): a tapered 8-sided cylinder from the wrist toward the bottom corner of
    the frame, three loops near the cuff for low-poly fabric folds."""
    rnd = random.Random(seed)
    n = 8
    path = [((0.012, 0.012, -0.052), 0.054, 0.052),                 # cuff, right behind the knuckles' row
            ((0.018, 0.004, -0.070), 0.066, 0.064),                 # fold
            ((0.024, -0.006, -0.087), 0.060, 0.059),                # pinch
            ((0.032, -0.018, -0.106), 0.074, 0.074),                # fold
            ((0.10, -0.10, -0.20), 0.092, 0.097), ((0.18, -0.21, -0.28), 0.108, 0.115),   # out toward the frame's
            ((0.27, -0.33, -0.35), 0.117, 0.125), ((0.34, -0.44, -0.38), 0.121, 0.131)]   # bottom corner
    rings = []
    for k, (c, w, h) in enumerate(path):
        c = Vector(c)
        ring = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n + (0.2 if k in (1, 3) else 0.0)   # the folds twist a little
            ca, sa = math.cos(a), math.sin(a)
            hh = h * (1.25 if sa < 0 else 1.0)                      # the sleeve droops under the arm
            j = 1.0 + (rnd.uniform(-0.05, 0.05) if k > 0 else 0.0)
            ring.append(c + Vector((w * ca * j, hh * sa * j, 0)))
        rings.append(ring)
    c0 = Vector(path[0][0])
    inner = [c0 + (p - c0) * 0.72 for p in rings[0]]
    deep = [p + Vector((0, -0.004, -0.045)) for p in inner]
    sides, caps, _ = b.loft([deep, inner] + rings, colour, caps=(True, True))
    b.paint(sides[:n] + caps[:1], inner_colour)
    b.face_out(sides + caps, sides[-1], sum(rings[-1], Vector()) / n)


def hand_piece(name, side, coat):
    b = Builder()
    hand(b)
    if coat is None:
        bare_arm(b)
    else:
        colour, inner, seed = coat
        poncho_sleeve(b, colour, inner, seed + (0 if side > 0 else 7))
    b.transform(Matrix.Translation(Vector((GRIP_SHIFT, -HAND_DROP, 0))) @ Matrix.Rotation(math.radians(-HAND_ROLL), 4, "X")
                @ Matrix.Scale(HAND_SCALE, 4))   # the reference's fist is about 14 cm across
    if side < 0:
        b.transform(Matrix.Translation(Vector((-THROTTLE_PIVOT.x, BAR_Y, BAR_Z))) @ Matrix.Diagonal((-1, 1, 1, 1)))
    return b.to_object(name)


COATS = {"Bare": None, "RaincoatBlue": (RIDER_COAT, BLUE, 11), "RaincoatYellow": (COAT_YELLOW, YELLOW, 23)}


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
    "": {"pivot": DREAM_C + DREAM_N * 0.0015, "sweep": 180.0, "dial": DIAL_PATH, "mirror": "Dream"},
    "Cub": {"pivot": CUB_DIAL_CENTRE, "sweep": CUB_SWEEP, "dial": CUB_DIAL_PATH, "mirror": "Cub", "axis": CUB_N},
    "Wave": {"pivot": WAVE_PIVOT, "sweep": WAVE_SWEEP, "dial": WAVE_DIAL_PATH, "mirror": "Vision",
             "axis": WAVE_N},
    "Vision": {"pivot": VISION_C + VISION_N * 0.0015, "sweep": VISION_SWEEP, "dial": VISION_DIAL_PATH, "mirror": "Vision",
               "axis": VISION_N},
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
    for prefix in ("PlayerBikeFront", "PlayerBikeApron", "PlayerSpeedoFace", "PlayerSpeedoNeedle"):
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



def preview(objects, out_dir, bikes, only=None):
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
    bsdf.inputs["Specular IOR Level"].default_value = 0.0   # matte, so a face's tone is its swatch times its light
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
    # Lit like the reference image, so its tones can be compared pixel by pixel. Its navy cover shows three flat tones:
    # the tops at 0.95 of the swatch, the rear faces at 0.8 and the faces turned down or away at 0.47 (sRGB), which a
    # white ambient of 0.19 and a sun of 0.70 straight down give (linear 0.89, 0.59, 0.19).
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = PREVIEW_AMBIENT
    scene.world = world
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    sun.data.energy = PREVIEW_SUN
    sun.data.use_shadow = False   # the reference is flat shaded: no cast shadows
    sun.rotation_euler = (0.0, 0.0, 0.0)   # straight down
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
            # 0 km/h, as in the references; Blender's mirrored axes turn the other way from Unity's AngleAxis(-sweep/2)
            obj.rotation_mode = "AXIS_ANGLE"
            obj.rotation_axis_angle = (math.radians(bike["sweep"] / 2), *to_blender(bike.get("axis", DIAL_N)))
        elif obj.name.startswith("PlayerSpeedoFace"):
            obj.data.materials.clear()
            dial = bpy.data.materials.new("PreviewDial")
            dial_tex = dial.node_tree.nodes.new("ShaderNodeTexImage")
            dial_tex.image = bpy.data.images.load(BIKES[obj.name[len("PlayerSpeedoFace"):]]["dial"])
            dial_bsdf = dial.node_tree.nodes["Principled BSDF"]   # Unlit in the game: the texture as authored
            dial_bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
            dial_bsdf.inputs["Specular IOR Level"].default_value = 0.0
            dial_bsdf.inputs["Emission Strength"].default_value = 1.0
            dial.node_tree.links.new(dial_tex.outputs["Color"], dial_bsdf.inputs["Emission Color"])
            obj.data.materials.append(dial)

    # The game's eye, looking straight ahead, at the rest, fast and safety-margin FOVs. The cockpit is a child of the
    # camera, so lean and crash shake do not change this view.
    eye = (0, EYE_HEIGHT, 0)
    ahead = (0, EYE_HEIGHT, 1)
    down = (0, EYE_HEIGHT - math.tan(math.radians(EYE_PITCH)), 1)
    ref_down = (0, EYE_HEIGHT - math.tan(math.radians(REF_PITCH)), 1)
    views = {"game60": (eye, down, 60, 16 / 9), "game70": (eye, down, 70, 16 / 9), "ref70": (eye, ref_down, 70, 16 / 9),
             "ref": (eye, ref_down, REF_FOV, REF_W / REF_H), "fp70": (eye, ahead, 70, 16 / 9), "fp82": (eye, ahead, 82, 16 / 9), "fp90": (eye, ahead, 90, 16 / 9),
             "fp90wide": (eye, ahead, 90, 21 / 9), "ext": ((-1.0, 1.55, 1.45), (0, 1.0, 0.5), 40, 16 / 9),
             "ext2": ((0.9, 1.5, -0.4), (0.1, 1.0, 0.55), 45, 16 / 9)}
    configs = [("Bare", bike) for bike in bikes]
    if bikes in ([""], ["Cub"], ["Wave"], ["Vision"]):
        configs.append(("RaincoatBlue", bikes[0]))
    if bikes == list(BIKES):
        configs[1:1] = [("RaincoatBlue", ""), ("RaincoatYellow", "")]
    for coat, style in configs:
        for obj in objects.values():
            obj.hide_render = not shown(obj.name, style, coat)
        for view, (eye, target, fov, aspect) in views.items():
            if only and view not in only:
                continue
            road_obj.hide_render = not view.startswith("fp")
            scene.render.film_transparent = view.startswith("ref")   # the alpha masks the cockpit for the compare
            h = REF_H if view == "ref" else 720           # "ref": pixel for pixel on the reference images
            scene.render.resolution_x, scene.render.resolution_y = round(h * aspect), h
            look(eye, target, fov)
            scene.render.filepath = os.path.join(out_dir, f"{view}_{coat}{style}.png")
            bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- fit against the reference (`-- --fit`)
# Landmarks measured on Docs/references/reference_hud.jpg (1024 x 572 px, centre 512, 286), zoomed (2026-11-22).
# Symmetric pairs are given for the right side as an offset from the centre line, averaged over both sides.
REF = {
    "horizon y": 200, "dial centre x": 513, "dial centre y": 418, "dial face r": 37, "ring outer r": 43,
    "collar dx": 144.5, "collar top y": 399.5, "collar bottom y": 425.5,
    "mirror dx": 279, "mirror y": 312, "mirror r": 52,
    "hand dx": 225, "hand y": 453, "needle length": 26,
}


def fit_report():
    m = {}
    m["horizon y"] = project((0, EYE_HEIGHT, 1e5))[1]
    c = project(CUB_FACE_CENTRE)
    m["dial centre x"], m["dial centre y"] = c
    m["dial face r"] = (project(CUB_FACE_CENTRE + X * CUB_DIAL_R)[0] - project(CUB_FACE_CENTRE - X * CUB_DIAL_R)[0]) / 2
    ring = CUB_DIAL_R + CUB_BEZEL_TOP + CUB_BEZEL_SLOPE
    m["ring outer r"] = (project(CUB_FACE_CENTRE + X * ring)[0] - project(CUB_FACE_CENTRE - X * ring)[0]) / 2
    col = CUB_COLLAR - Z * 0.012   # its front
    m["collar dx"] = project(col)[0] - REF_W / 2
    m["collar top y"], m["collar bottom y"] = project(col + Y * CUB_COLLAR_H / 2)[1], project(col - Y * CUB_COLLAR_H / 2)[1]
    rot, mc = mirror_frame(1, "Cub")
    half = MIRROR_STYLES["Cub"]["size"][1] / 2
    m["mirror dx"], m["mirror y"] = project(mc)[0] - REF_W / 2, project(mc)[1]
    m["mirror r"] = (project(mc - rot @ Vector((0, half, 0)))[1] - project(mc + rot @ Vector((0, half, 0)))[1]) / 2
    hand = THROTTLE_PIVOT + Vector((GRIP_SHIFT, 0.035 * 1.15 - HAND_DROP, -0.01))
    m["hand dx"], m["hand y"] = project(hand)[0] - REF_W / 2, project(hand)[1]
    tip = CUB_FACE_CENTRE + CUB_UP * 0.041
    m["needle length"] = math.dist(project(CUB_FACE_CENTRE), project(tip))
    print_fit(m, REF)


# Landmarks measured on Docs/references/reference_vision.png (1024 x 572 px, the same camera), zoomed (2026-11-23).
REF_VISION = {
    "horizon y": 200, "dial centre y": 419.25, "ring outer r": 48.5, "ring top y": 378.5,
    "panel top y": 361, "panel half width at y 392": 69, "panel bottom y": 458,
    "mount dx": 154.5, "mount top y": 385, "mount bottom y": 400.5,   # the mirrors: the Wave reference's, traced
    "needle length": 28.7,
}
VISION_RING_R = 0.0785                            # m: the dial's silver ring (build_speedo_dial.py), fitted on the reference


def fit_report_vision():
    m = {"horizon y": project((0, EYE_HEIGHT, 1e5))[1], "dial centre y": project(VISION_C)[1]}
    m["ring outer r"] = (project(VISION_C + X * VISION_RING_R)[0] - project(VISION_C - X * VISION_RING_R)[0]) / 2
    m["ring top y"] = project(VISION_C + VISION_UP * VISION_RING_R)[1]
    rim = [project(VISION_C + X * p.x + VISION_UP * p.y) for p in vision_shield()]
    m["panel top y"], m["panel bottom y"] = min(y for x, y in rim), max(y for x, y in rim)
    m["panel half width at y 392"] = max(abs(x - REF_W / 2) for x, y in rim if abs(y - 392) < 3)
    base, top = cover_mount(vision_cover(), 1, VISION_CORNERS, VISION_FACES, VISION_MOUNT)   # corners: the reference's
    m["mount dx"] = project(top)[0] - REF_W / 2
    m["mount top y"], m["mount bottom y"] = project(top)[1], project(base + Y * 0.006)[1]
    zero = math.radians(-105.0)   # the reference's needle rests on 0
    tip = VISION_C + (VISION_UP * math.cos(zero) + X * math.sin(zero)) * vision_panel(*VISION_NEEDLE_TIP).length
    m["needle length"] = math.dist(project(VISION_C), project(tip))
    print_fit(m, REF_VISION)


# Landmarks measured on Docs/references/reference_wave.png (1024 x 572 px, the same camera), zoomed (2026-11-23).
REF_WAVE = {
    "horizon y": 200, "dial centre y": 415.9, "ring outer r": 48, "ring top y": 381,
    "panel top y": 373, "panel half width at y 402": 87.5, "panel bottom y": 454.5,
    "mount dx": 156.4, "mount top y": 383, "mount bottom y": 405, "mount half width": 9.75,
    "hub y": 417.3, "needle tip x": -37, "needle tip y": 427,
}
WAVE_RING_R = 0.0772                              # m: the dial's blue ring (build_speedo_dial.py), fitted on the reference


def fit_report_wave():
    m = {"horizon y": project((0, EYE_HEIGHT, 1e5))[1], "dial centre y": project(WAVE_C)[1]}
    m["ring outer r"] = (project(WAVE_C + X * WAVE_RING_R)[0] - project(WAVE_C - X * WAVE_RING_R)[0]) / 2
    m["ring top y"] = project(WAVE_C + WAVE_UP * WAVE_RING_R)[1]
    rim = [project(WAVE_C + X * p.x + WAVE_UP * p.y) for p in wave_outline()]
    m["panel top y"], m["panel bottom y"] = min(y for x, y in rim), max(y for x, y in rim)
    m["panel half width at y 402"] = max(x - REF_W / 2 for x, y in rim)
    base, top = cover_mount(wave_cover(), 1, WAVE_CORNERS, WAVE_FACES, WAVE_MOUNT)
    m["mount dx"] = project(top)[0] - REF_W / 2
    m["mount top y"], m["mount bottom y"] = project(top)[1], project(base + Y * 0.006)[1]
    m["mount half width"] = (project(top + X * WAVE_MOUNT[3])[0] - project(top - X * WAVE_MOUNT[3])[0]) / 2
    m["hub y"] = project(WAVE_PIVOT + WAVE_N * 0.003)[1]
    zero = math.radians(WAVE_REST + WAVE_SWEEP / 2)   # left of the top, at 0 km/h
    m["needle tip x"], m["needle tip y"] = project(WAVE_PIVOT + WAVE_N * 0.002
                                                   + (WAVE_UP * math.cos(zero) - X * math.sin(zero)) * WAVE_NEEDLE_LEN)
    m["needle tip x"] -= REF_W / 2
    print_fit(m, REF_WAVE)


def print_fit(m, refs):
    total = 0.0
    print("FIT landmark                      model    ref    error")
    for k, ref in refs.items():
        err = m[k] - ref
        total += err * err
        print(f"FIT {k:30s} {m[k]:7.1f} {ref:6.1f} {err:+7.1f}{'   <<' if abs(err) > 3 else ''}")
    print(f"FIT rms {math.sqrt(total / len(refs)):.1f} px")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--fit" in argv:
        fit_report_vision() if "vision" in argv else fit_report_wave() if "wave" in argv else fit_report()
        return
    preview_dir = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    built = [bike_front_dream(), bike_front_cub(), bike_apron_cub(), throttle(), grip_left(),
             speedo_face("PlayerSpeedoFace", *dream_face(), DREAM_N, DREAM_UP),
             speedo_needle("PlayerSpeedoNeedle", plane_xy(DREAM_NEEDLE_TIP, DREAM_C, DREAM_N, DREAM_UP).length, ORANGE,
                           BLACK, DREAM_N, DREAM_UP, base_w=0.0022, hub=0.0075),
             speedo_face("PlayerSpeedoFaceCub", cub_outline(), CUB_FACE_CENTRE, (CUB_FACE_W, CUB_FACE_H), CUB_N, CUB_UP),
             speedo_needle("PlayerSpeedoNeedleCub", 0.041, CUB_INK, CUB_INK, CUB_N, CUB_UP, base_w=0.006, hub=0.0085, diamond=True),
             bike_front_wave(),
             speedo_face("PlayerSpeedoFaceWave", *wave_face(), WAVE_N, WAVE_UP),
             speedo_needle("PlayerSpeedoNeedleWave", WAVE_NEEDLE_LEN, RED, RED, WAVE_N, WAVE_UP,
                           base_w=0.0045, hub=WAVE_HUB, turn=WAVE_REST, tail=WAVE_NEEDLE_TAIL),
             bike_front_vision(),
             speedo_face("PlayerSpeedoFaceVision", *vision_face(), VISION_N, VISION_UP),
             speedo_needle("PlayerSpeedoNeedleVision", vision_panel(*VISION_NEEDLE_TIP).length, RED, CUB_BLACK, VISION_N,
                           VISION_UP, base_w=0.0028, hub=0.0075, turn=VISION_REST)]
    built += [mirror_head(s, style) for style in MIRROR_STYLES for s in (1, -1)]
    lines = []
    for s in (1, -1):
        obj, corners, normal = mirror_glass(s)
        built.append(obj)
        lines.append(f"{obj.name} corners (BL, BR, TR, TL as the rider sees them): "
                     f"{[tuple(round(c, 4) for c in p) for p in corners]} normal {tuple(round(c, 4) for c in normal)}")
        built += [mirror_glass(s, "Cub")[0], mirror_glass(s, "Dream")[0], mirror_glass(s, "Vision")[0]]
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
        print(f"PLAYER {bike or 'Dream'} needle axis: {tuple(round(c, 4) for c in spec.get('axis', DIAL_N))}")
        print(f"PLAYER {bike or 'Dream'} needle pivot: {tuple(round(c, 4) for c in spec['pivot'])} sweep: "
              f"{spec['sweep']} hides {hidden_share(objects, bike):.3f} of the fast view")
    for line in lines:
        print("PLAYER " + line)
    if preview_dir:
        bikes = ["Cub"] if "--cub" in argv else [""] if "--quick" in argv else list(BIKES)
        for flag in ("--wave", "--vision"):
            if flag in argv:
                bikes = [flag[2:].capitalize()]
        only = argv[argv.index("--view") + 1].split(",") if "--view" in argv else None
        preview(objects, preview_dir, bikes, only)


main()
