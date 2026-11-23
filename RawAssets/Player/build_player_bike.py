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
CUB_BODY = CUB_NAVY                               # the reference's navy (the player can repaint it)
MINT, PLASTIC_RED = 2, 14
WAVE_BODY = PLASTIC_RED                          # a red Wave Alpha; sign red stays for the starter tab and lamps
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
                  base_w=0.0032, hub=0.006, diamond=False, turn=0.0):
    """Needle and hub cap built around the dial centre (the FBX origin), pointing along `up` turned `turn` deg to the
    left (as the rider sees it) at rest."""
    b = Builder()
    n, up = n or DIAL_N, up or DIAL_UP
    t = math.radians(turn)
    up, side = up * math.cos(t) - X * math.sin(t), X * math.cos(t) + up * math.sin(t)
    base, tip = -up * 0.008, up * length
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
    if style == "Cub":
        rot = (-Z).rotation_difference((Vector((0, EYE_HEIGHT, 0)) - centre).normalized()).to_matrix()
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

    if style == "Cub":   # the reference's left housing leans back (its switch face looks up at the rider), the right
        left = s < 0     # one, the smaller throttle housing, leans forward (its top face shows)
        tilt = math.radians(CUB_HOUSING_TILT[0 if left else 1])
        ay, az = Vector((0, math.cos(tilt), math.sin(tilt))), Vector((0, -math.sin(tilt), math.cos(tilt)))
        size = housing_size if left else CUB_THROTTLE_HOUSING
        c = m((housing_x, BAR_Y + 0.003 - (housing_drop if left else 0.0), BAR_Z + 0.002))
        at = lambda dx, dy, dz: c + X * (s * dx) + ay * dy + az * dz   # dx outward, dz toward the front
        face = -size[2] / 2
        b.box(c, size, housing, axes=(X, ay, az), bevel=0.008)
        if left:         # an upright black switch, a wide black knob under it, a yellow horn button at the bottom
            b.box(at(0.006, 0.012, face - 0.002), (0.015, 0.026, 0.008), CUB_BLACK, axes=(X, ay, az), bevel=0.002)
            b.box(at(0.002, -0.015, face - 0.003), (0.030, 0.010, 0.010), CUB_BLACK, axes=(X, ay, az), bevel=0.002)
            b.box(at(0.004, -size[1] / 2 + 0.002, face + 0.006), (0.014, 0.012, 0.012), button or YELLOW,
                  axes=(X, ay, az), bevel=0.002)
        else:            # the red starter
            b.box(at(0.0, 0.008, face - 0.002), (0.014, 0.012, 0.008), tab or RED, axes=(X, ay, az), bevel=0.002)
    else:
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


def front_body(b, shield_colour, fender_colour, shield_width, fork_colour=METAL, drop=0.0):
    """Leg shield as wide as the handlebar cover (it closes the bottom of the rider's view at a wide FOV), floorboard
    and the front mudguard."""
    def ring(x):
        s = abs(x) / shield_width
        pts = [(0.40, 0.88), (0.56, 0.89), (0.70, 0.80), (0.70, 0.55), (0.55, 0.30), (0.30, 0.27),
               (0.30, 0.55), (0.36, 0.78)]
        return [Vector((x, y - drop * (y > 0.6), z if z < 0.45 else 0.45 + (z - 0.45) * (1 - 0.5 * s * s)))
                for z, y in pts]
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
CUB_DIAL_R = 0.0595                               # the cream face's radius
CUB_FACE_W = CUB_FACE_H = 2 * CUB_DIAL_R          # the face's bounding square, the shape of SpeedoDialCub.png
CUB_FACE_TILT = 60.0                              # degrees the dial looks up: its bezel is 0.90 as tall as wide in the reference
CUB_N = Vector((0, math.sin(math.radians(CUB_FACE_TILT)), -math.cos(math.radians(CUB_FACE_TILT))))
CUB_UP = X.cross(CUB_N).normalized()              # "up" in the face: away from the rider
CUB_C = Vector((0, 1.03, 0.60)) - CUB_UP * 0.005  # the dial's centre: on row 418 of the reference
CUB_FACE_CENTRE = CUB_C + CUB_N * 0.003
CUB_SWEEP = 120.0                                 # degrees from 0 to 120 km/h: CockpitCub's Cockpit._speedoSweep
CUB_DIAL_CENTRE = CUB_FACE_CENTRE                 # the needle's pivot: the dial's middle (build_speedo_dial.py)


def cub_outline(grow=0.0, n=32):
    """The Cub's round window, as (along X, along DIAL_UP) points, counter-clockwise."""
    r = CUB_DIAL_R + grow
    return [Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)]


def cub_section(x, n=16, half=CUB_HALF, middle=(CUB_CZ, CUB_CY, CUB_HZ, CUB_HY), plateau=CUB_PLATEAU, power=0.8,
                belly=CUB_BELLY, nose=0.0, sleeve=0.042):
    """The cover's cross-section at x: a rounded box, its middle leaning back with the dial, shrinking toward the
    ends into a sleeve round the bar (`sleeve`: its half size)."""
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


# The Cub cover as the reference draws it (Docs/references/reference_hud.jpg, zoomed, 2026-11-22): ONE handlebar cover
# in the body colour, flat-shaded, with sharp creases. The round head and the two arms are the same piece: the arms'
# top sweeps up into the head's shoulders. The head holds the dial, set in its rider-facing face under a raised silver
# bezel, a dome cap above it; under the dial the face comes down to a V. The neck under the cover is a separate,
# smaller block tucked in under it. Its tones come from the light alone. Positions measured on the reference.
CUB_HEAD_R = 0.082                                # the dome round the bezel (the fit's dome outline is CUB_ROWS)


# The cover's section at each x is solved from the reference's tone bands (Docs/references/reference_hud.jpg, zoomed
# and measured column by column, 2026-11-22). Lit from above, its navy shows flat tones: the top (lit) - flat on the
# arms, tilted with the dial (CUB_FACE_TILT) round the bezel -, a rear band sloping 55 deg down toward the rider
# (darker), then a vertical lower rear band (darkest) that runs down into the neck under the dial. Each band's edges lie
# on the rays through the rows where the reference shows them; the top's plane passes through the dial's centre.
# CUB_ROWS: px from the centre line -> reference rows of the top edge, top/rear crease, rear/lower crease, bottom.
CUB_ROWS = [(0, 366, 463, 478, 506), (12, 369, 462, 477, 506), (22, 372, 462, 474.5, 506), (32, 379, 455, 471, 502),
            (42, 387, 447, 466, 495), (52, 401, 436, 460, 481), (62, 409, 432, 456.5, 472), (72, 412.5, 433, 455, 470.5),
            (92, 415, 435, 454.5, 469), (112, 415, 437, 454.5, 467.5), (132, 415, 438.5, 455, 464)]
# the dome's navy outline, measured every 4 px on the reference's left side (its right side is lost in the traffic)
CUB_TOP_ROWS = [(0, 371), (4, 372), (8, 372), (12, 373), (16, 373), (20, 375), (24, 376), (28, 378), (32, 381),
                (36, 384), (40, 388), (44, 393), (48, 399), (52, 404), (56, 407), (60, 409), (72, 412.5), (92, 415),
                (132, 415)]
# above it, the small headlight's silver rim peeks over the dome: a 4-5 px band, out to 44 px from the centre line
CUB_RIM_ROWS = [(0, 367.5), (4, 368), (8, 368.5), (12, 369.5), (16, 370.5), (20, 372), (24, 373.5), (28, 375.5),
                (32, 378.5), (36, 382), (40, 386), (44, 390.5), (52, 404)]
CUB_RIM_END = 0.068                               # |x| where the rim sinks behind the dome (44 px out)
CUB_TOP_FLAT = (0.07, 0.09)                       # |x| over which the top turns from the dial's tilt to flat
CUB_REAR_SLOPE = (55.0, 77.0, (0.015, 0.03, 0.08, 0.09))   # deg: the rear band, steeper where it sweeps into the V
CUB_HEAD_FRONT, CUB_HEAD_UNDER = (0.760, 0.960), (0.640, 0.900)
CUB_ARM_END = 0.195
CUB_LAMP_X = 0.181
CUB_HOUSING, CUB_HOUSING_X, CUB_HOUSING_DROP = (0.052, 0.064, 0.055), 0.226, 0.007   # left: 41 x 56 px in the reference
CUB_HOUSING_TILT = (35.0, -25.0)                  # deg the housings lean back: the left's top hardly shows, the right's does
CUB_THROTTLE_HOUSING = (0.052, 0.05, 0.055)       # right: 40 x 46 px
CUB_COLLAR, CUB_COLLAR_H = Vector((0.215, BAR_Y + 0.058, BAR_Z + 0.005)), 0.05   # the black collar under the stalk


def _ray(row):
    """(dz, dy) of the reference camera's ray through `row` (it depends on the row alone)."""
    e = math.radians(REF_PITCH) + math.atan((row - REF_H / 2) * math.tan(math.radians(REF_FOV / 2)) / (REF_H / 2))
    return math.cos(e), -math.sin(e)


def _meet(row, p, d):
    """Where the ray through `row` meets the line p + s d, as (z, y)."""
    rz, ry = _ray(row)
    det = -rz * d[1] + d[0] * ry
    t = (-p[0] * d[1] + d[0] * (p[1] - EYE_HEIGHT)) / det
    return t * rz, EYE_HEIGHT + t * ry


def _rows_at(dx, rows=CUB_ROWS):
    for (d0, *a), (d1, *b) in zip(rows, rows[1:]):
        if dx <= d1 or d1 == rows[-1][0]:
            k = (dx - d0) / (d1 - d0)
            return [u + (v - u) * k for u, v in zip(a, b)]


def cub_cover_section(x, top_rows=CUB_TOP_ROWS):
    """Seven points: 0 bottom, 1 rear/lower crease, 2 top/rear crease, 3 top's middle, 4 top edge, 5 front, 6 under."""
    ax = abs(x)
    flat = max(0.0, min(1.0, (ax - CUB_TOP_FLAT[0]) / (CUB_TOP_FLAT[1] - CUB_TOP_FLAT[0])))
    tilt = math.radians(90.0 - CUB_FACE_TILT) * (1 - flat * flat * (3 - 2 * flat))
    plane = ((CUB_C.z, CUB_C.y), (math.cos(tilt), math.sin(tilt)))   # the top: through the dial's centre
    def column(p):   # px from the centre line where (ax, p) shows
        return (REF_H / 2) / math.tan(math.radians(REF_FOV / 2)) * ax / (
            p[0] * math.cos(math.radians(REF_PITCH)) - (p[1] - EYE_HEIGHT) * math.sin(math.radians(REF_PITCH)))
    dx = dx4 = 0.0
    for _ in range(4):   # a point's column depends on its depth, which depends on the column's rows
        top, ab, bc, bot = _rows_at(dx)
        p2 = _meet(ab, *plane)
        p4 = _meet(_rows_at(dx4, top_rows)[0], *plane)
        dx, dx4 = column(p2), column(p4)
    a, b, c, d = CUB_REAR_SLOPE[2]
    ramp = lambda u: u * u * (3 - 2 * u)
    steep = ramp(max(0.0, min(1.0, (ax - a) / (b - a)))) * (1 - ramp(max(0.0, min(1.0, (ax - c) / (d - c)))))
    slope = math.radians(CUB_REAR_SLOPE[0] + (CUB_REAR_SLOPE[1] - CUB_REAR_SLOPE[0]) * steep)
    p1 = _meet(bc, p2, (-math.cos(slope), -math.sin(slope)))
    p0 = _meet(bot, p1, (0.0, -1.0))
    p3 = ((p2[0] + p4[0]) / 2, (p2[1] + p4[1]) / 2)
    # front and underside: hidden under the ray past the bottom on the arms, the head's own shape round the dial
    rz, ry = _ray(bot)
    reach = p4[0] - p0[0]
    arm5 = (p4[0], p0[1] + ry / rz * reach - 0.004)
    arm6 = (p0[0] + 0.6 * reach, p0[1] + ry / rz * 0.6 * reach - 0.002)
    t = min(1.0, ax / 0.092)
    w = t * t * (3 - 2 * t)
    p5 = tuple(h + (a - h) * w for h, a in zip(CUB_HEAD_FRONT, arm5))
    p6 = tuple(h + (a - h) * w for h, a in zip(CUB_HEAD_UNDER, arm6))
    return [Vector((x, y, z)) for z, y in (p0, p1, p2, p3, p4, p5, p6)]


def cub_lamp(s):
    """The orange lamp: a flat half disc standing on the arm's front top edge, facing the rider, its lower half sunk in
    (the reference shows only the part above the arm)."""
    front = cub_cover_section(CUB_LAMP_X)[4]
    return Vector((s * CUB_LAMP_X, front.y - 0.011, front.z + 0.002))


def bike_front_cub():
    b = Builder()
    xs = [0.0, 0.007, 0.014, 0.021, 0.028, 0.035, 0.042, 0.049, 0.056, 0.062, 0.068, 0.073, 0.078, 0.084, 0.09, 0.098,
          0.108, 0.12, 0.15, CUB_ARM_END]
    b.loft([cub_cover_section(x) for x in [-x for x in reversed(xs[1:])] + xs], CUB_BODY)
    # the headlight's silver rim over the dome's top edge (cub_cover_section's top edge, on the rim's rows)
    rim = [(cub_cover_section(x, CUB_RIM_ROWS)[4], 0.0028 * min(1.0, (CUB_RIM_END - abs(x)) / 0.012 + 0.15))
           for x in [CUB_RIM_END * k / 12 for k in range(-12, 13)]]
    b.tube([(p, r, r) for p, r in rim], CUB_RING, octagon(), hint=Z)
    # the neck: a smaller block tucked in under the cover, down to the leg shield
    b.loft([neck_ring(0.93, 0.07, 0.65, 0.05), neck_ring(0.84, 0.075, 0.65, 0.05),
            neck_ring(0.70, 0.08, 0.66, 0.05)], CUB_BODY)
    # the dial sits in a round recess in the face, under a raised 16-sided silver bezel (the cockpit brief)
    ring = lambda grow, out: [CUB_C + CUB_N * out + X * u + CUB_UP * v for u, v in cub_outline(grow=grow, n=16)]
    b.loft([ring(0.0, -0.004), ring(0.0035, 0.002), ring(0.0035, 0.007), ring(0.0105, 0.007), ring(0.0105, 0.002),
            ring(0.0125, -0.003)], CUB_RING, caps=(True, False))
    # the odometer window: a dark quad just above the face, under the needle's hub
    odo = [CUB_FACE_CENTRE + CUB_N * 0.0008 + X * u - CUB_UP * (0.029 + v) for u, v in
           ((-0.024, -0.0065), (0.024, -0.0065), (0.024, 0.0065), (-0.024, 0.0065))]
    b.loft([odo, [p + CUB_N * 0.0006 for p in odo]], CUB_INK)
    for s in (1, -1):
        # the lamp: an orange lens facing forward in a navy shell, so from the saddle only its rim shows, an arc
        toward = Vector((0, 0.25, -1)).normalized()
        b.cylinder(cub_lamp(s) - toward * 0.003, toward, 0.025, 0.025, 0.006, 16, CUB_LAMP_ORANGE)
        b.cylinder(cub_lamp(s) + toward * 0.003, toward, 0.0215, 0.0215, 0.008, 16, CUB_BODY)
        bar_controls(b, s, CUB_STALK, style="Cub", housing=CUB_GREY, tab=RED, button=CUB_YELLOW,
                     housing_size=CUB_HOUSING, housing_x=CUB_HOUSING_X, housing_drop=CUB_HOUSING_DROP)
    # the handlebar tube, 12 sides, out of the arms to the grips (under the head it is hidden in the cover)
    for s in (1, -1):
        b.cylinder((s * (0.18 + GRIP_IN + GRIP_SHIFT) / 2, BAR_Y, BAR_Z), X, 0.011, 0.011, GRIP_IN + GRIP_SHIFT - 0.18, 12,
                   CUB_BLACK)
    # the right housing's black cable loops down and in under the cover, a thicker sleeve on it
    cable = [Vector(p) for p in ((0.235, 0.975, 0.545), (0.215, 0.950, 0.560), (0.180, 0.940, 0.585),
                                 (0.120, 0.938, 0.610), (0.060, 0.945, 0.640))]
    b.tube([(p, 0.0045, 0.0045) for p in cable], CUB_BLACK, octagon(), hint=Y)
    b.tube([(cable[1].lerp(cable[2], 0.6), 0.0075, 0.0075), (cable[2].lerp(cable[3], 0.3), 0.0075, 0.0075)], CUB_BLACK,
           octagon(), hint=Y)
    return b.to_object("PlayerBikeFrontCub")


def bike_apron_cub():
    """The leg shield, floor and mudguard: they stay put while the bars turn (Apron in the cockpit prefab)."""
    b = Builder()
    # its top comes up under the cover: the reference shows its edge 490 px down beside the neck, rising toward it
    front_body(b, CUB_SHIELD, CUB_BODY, 0.2, fork_colour=CUB_BODY, drop=-0.041)
    return b.to_object("PlayerBikeApronCub")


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
    the ambient alone turns away from the light). across: one plane over the centre line (its normal has no x)."""

    def __init__(self, corners, colour, ny=None, at_most=False, across=False):
        self.corners, self.colour, self.ny, self.at_most, self.across = corners, colour, ny, at_most, across


def solve_cover(corners, faces, held, prior=0.6, spread=0.3, iters=300):
    """Depth (z) of every corner on its reference ray: each face flat (to 0.3 mm) and turned as its n.y says, the held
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
            r.extend(((q - c) @ n) / 0.0003)
            if f.ny is not None:
                r.append((max(0.0, n[1] - f.ny) if f.at_most else n[1] - f.ny) / 0.01)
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


def cover_faces(b, points, faces):
    """The solved faces, both halves (centre corners, dx 0, are shared), each wound toward the rider."""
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
        for s in (1, -1):
            ring = [vert(n, s) for n in f.corners]
            face = b.bm.faces.new(ring if s > 0 else list(reversed(ring)))
            b.paint([face], f.colour)
            centre = face.calc_center_median()
            b.face_out([face], face, centre + (centre - eye).normalized() * 0.01)   # away from the rider's side
            made.append(face)
    return made


def tone_face(corners, colour, tone, swatch, across=False):
    """A Face whose n.y comes from the tone it shows; one darker than the ambient alone turns away from the light."""
    ny = light_ny(tone, swatch)
    return Face(corners, colour, max(ny, 0.0), at_most=ny <= 0.0, across=across)


def plane_xy(p, c, n, up):
    """(along X, along up) of the point where the reference ray through pixel p meets the plane (c, n)."""
    q = on_plane(REF_W / 2 + p[0], p[1], c, n) - c
    return Vector((q.dot(X), q.dot(up)))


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


def dream_plate(b, s, quad, at, n, colour, back):
    """A plate over the reference outline (|px|, row corners, clockwise as seen) on the plane through `at` with normal n
    (toward the rider), reaching `back` m behind it (0: the front face alone, a flat mark), on side s (worked on the
    right, mirrored for the left). Returns its front corners."""
    m = lambda p: Vector((s * p.x, p.y, p.z))
    front = [on_plane(REF_W / 2 + px, py, at, n) for px, py in quad]
    k = len(front)
    vf = [b.bm.verts.new(m(p)) for p in front]
    faces = [b.bm.faces.new(vf)]
    if back > 0:
        rear = [p - n * back for p in front]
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
    front_body(b, DREAM_BODY, DREAM_BODY, 0.19, fork_colour=DARK)
    return b.to_object("PlayerBikeFront")


# The Vision from the seat, shaped as the designer's reference image (Docs/references/reference_vision.png, 2026-11-23,
# the Cub's camera): ONE wide handlebar cover in the body blue that runs out to the grips, flat-shaded with sharp
# creases. A hood arches over a shield-shaped instrument panel (a silver rim round a dark face with a round 0-140 km/h
# gauge and an LCD, SpeedoDialVision.png); under the panel a chin with a grey key square, edged by dark creases that sweep
# down from the switches to the bottom centre; black switches set into the cover's ends; the Cub's round black mirrors on
# thin black stalks from black mounts on the arms. Positions measured on the reference.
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
VISION_KEY = ((503, 459), (522, 472))             # the grey key square under the panel
# The cover's columns, measured on the reference's tone profiles (both sides): px from the centre line -> the rows
# where its bands meet, top down: the silhouette; the ends of the lit top band, of the dark crease under it, of the
# hood's back and of its inner wall (down to the panel's rim, or to the arm's face); the panel's bottom (N: no panel);
# the ends of the upper face, of the bright facet on the arm, of the chin, of the band over the black crease, of the
# dark band above that crease, of the crease itself (it sweeps from the switches down to the bottom centre), of the
# light band under it, of the dark lower band; and the bottom (the darkest band, undercut, above it). Below row 501 the
# HUD's message hides the middle. Then each band's slope, deg below the horizontal toward the rider, solved from its
# tone under the preview's light (linear tone = swatch x (0.19 + 0.70 cos slope)); hidden bands take their neighbours'.
N = None
VISION_ROWS = [
    (0, (338, 341, 343.5, 346.5, 361, 458, 478.5, 478.6, 478.7, 478.8, 499.5, 505, 505.1, 505.2, 505.3),
     (0, 78, 61, 87, 49, 17, 54, 60, 80, 94, 67, 88, 90)),
    (10, (338, 342, 343.5, 347.5, 362.4, 457.8, 477.5, 477.6, 477.7, 477.8, 498.5, 505, 505.1, 505.2, 505.3),
     (0, 85, 61, 87, 47, 17, 54, 60, 80, 93, 67, 88, 90)),
    (20, (339, 343, 344.5, 349.5, 363.7, 457.5, 476, 476.1, 476.2, 476.3, 495.5, 505, 505.1, 505.2, 505.3),
     (7, 84, 60, 88, 47, 17, 54, 60, 81, 92, 67, 88, 90)),
    (30, (341, 345, 346.5, 351.5, 365.9, 455.6, 472.5, 472.6, 472.7, 472.8, 492.5, 505, 505.1, 505.2, 505.3),
     (0, 83, 61, 87, 46, 17, 54, 60, 81, 92, 67, 88, 90)),
    (40, (343, 348, 349.5, 355.5, 368.9, 447.5, 459.5, 459.6, 459.7, 465.5, 486.5, 488.5, 488.6, 499.5, 505),
     (0, 82, 60, 87, 41, 17, 54, 60, 81, 89, 67, 88, 90)),
    (50, (348, 352, 353.5, 359.5, 372.6, 435.2, 444.5, 444.6, 444.7, 459.5, 471.5, 477.5, 477.6, 499.5, 505),
     (17, 83, 60, 88, 43, 17, 54, 60, 80, 89, 67, 89, 90)),
    (60, (352, 357, 358.5, 364.5, 377.7, 415, 436.5, 436.6, 436.7, 452.5, 458.5, 461.5, 461.6, 488.5, 490.5),
     (23, 83, 60, 84, 50, 17, 54, 58, 80, 89, 67, 89, 89)),
    (64, (354, 359, 360.5, 367.5, 380.8, 406, 430.5, 430.6, 430.7, 450.5, 453.5, 458.5, 458.6, 480.5, 487),
     (25, 83, 58, 84, 44, 17, 54, 57, 80, 89, 67, 89, 95)),
    (68, (356, 361, 362.5, 370.5, 386, 396.7, 414.5, 420.5, 435.5, 447.5, 449.5, 459.5, 459.6, 467.5, 485.5),
     (20, 83, 58, 80, 44, 17, 54, 58, 83, 89, 67, 89, 95)),
    (72, (358, 363, 364.5, 375.5, 387.5, N, 408, 420.5, 430.5, 446, 446.5, 455.5, 455.6, 468.5, 483.5),
     (11, 82, 58, 75, 43, 24, 54, 57, 83, 89, 67, 84, 95)),
    (76, (362, 365.5, 367.5, 374.5, 387.5, N, 400.5, 419.5, 434.5, 441.5, 441.6, 452.5, 452.6, 466.5, 481.5),
     (31, 75, 55, 59, 44, 26, 54, 58, 83, 89, 67, 80, 95)),
    (80, (366.5, 368, 371.5, 371.6, 371.7, N, 393.5, 418.5, 428.5, 437.5, 438.5, 450.5, 450.6, 466.5, 480.5),
     (24, 73, 55, 59, 51, 27, 53, 56, 83, 89, 67, 79, 96)),
    (90, (375.5, 379, 380.5, 380.6, 380.7, N, 393.5, 417.5, 429.5, 430.5, 431.5, 440.5, 440.6, 466.5, 480.5),
     (39, 77, 55, 59, 50, 26, 52, 56, 83, 89, 67, 80, 94)),
    (100, (383, 386.5, 388.5, 388.6, 388.7, N, 389.5, 415.5, 425.5, 425.6, 425.7, 434.5, 440.5, 465.5, 479.5),
     (40, 76, 55, 59, 50, 27, 51, 56, 83, 88, 67, 80, 95)),
    (110, (384, 391.5, 393.5, 393.6, 393.7, N, 393.8, 414.5, 419.5, 419.6, 419.7, 427.5, 440.5, 466.5, 479.5),
     (25, 81, 55, 59, 50, 29, 50, 56, 83, 89, 65, 80, 94)),
    (120, (387, 394.5, 396.5, 396.6, 396.7, N, 396.8, 414.5, 415.5, 415.6, 415.7, 418.5, 449.5, 471.5, 483.5),
     (22, 79, 55, 59, 50, 29, 50, 56, 83, 86, 55, 79, 92)),
    (130, (389.5, 397.5, 399.5, 399.6, 399.7, N, 399.8, 413.5, 413.6, 413.7, 413.8, 415.5, 437.5, 470.5, 488.5),
     (15, 78, 55, 59, 50, 28, 50, 56, 83, 67, 54, 80, 81)),
    (140, (392.5, 400.5, 402.5, 402.6, 402.7, N, 402.8, 425.5, 425.6, 425.7, 425.8, 425.9, 441.5, 470.5, 489.5),
     (20, 81, 55, 59, 50, 30, 50, 56, 83, 67, 54, 80, 87)),
    (150, (396.7, 403.5, 405.5, 405.6, 405.7, N, 405.8, 427, 427.1, 427.2, 427.3, 427.4, 445.5, 470.5, 489),
     (20, 81, 55, 59, 50, 23, 50, 56, 83, 67, 54, 79, 94)),
    (160, (400.8, 406.5, 408.5, 408.6, 408.7, N, 408.8, 428.7, 428.8, 428.9, 429, 429.1, 448.5, 470.5, 490.5),
     (32, 80, 55, 59, 50, 29, 50, 56, 83, 67, 59, 79, 90)),
    (170, (405, 409.5, 412.5, 412.6, 412.7, N, 412.8, 430.2, 430.3, 430.4, 430.5, 430.6, 452.5, 467.5, 479.5),
     (36, 72, 55, 59, 50, 35, 50, 56, 83, 67, 58, 80, 83)),
    (178, (410, 412.5, 415.5, 415.6, 415.7, N, 415.8, 431.5, 431.6, 431.7, 431.8, 431.9, 452, 467, 479),
     (51, 82, 55, 59, 50, 35, 50, 56, 83, 67, 67, 80, 83)),
]
VISION_ARM_Z = 0.57                               # the arms' silhouette at the ends, where they meet the grips
VISION_END = 178                                  # px: the cover ends at the grips
VISION_MOUNT = (155, 381, 401, 0.012)             # the black mirror mount: px from the centre line, top and bottom rows;
                                                  # radius (m)
# The mirror stalk's centre line on the reference (px from the centre line, row): up from the mount, bending out to the
# mirror's rim low on its inner side
VISION_STALK = [(158, 378), (159.5, 372), (163.5, 366), (173, 360), (184.5, 354), (195, 348), (207, 342), (218.5, 336),
                (229, 330), (236, 326)]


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


def vision_rows(dx):
    """The column's band rows and slopes at dx px, interpolated between the measured columns (no panel: p is None)."""
    ax = min(abs(dx), VISION_END)
    for (d0, r0, s0), (d1, r1, s1) in zip(VISION_ROWS, VISION_ROWS[1:]):
        if ax <= d1:
            k = (ax - d0) / (d1 - d0)
            mix = lambda a, b: None if a is None or b is None else a + (b - a) * k
            return [mix(a, b) for a, b in zip(r0, r1)], [mix(a, b) for a, b in zip(s0, s1)]


def _slope(deg):
    return -math.cos(math.radians(deg)), -math.sin(math.radians(deg))   # (dz, dy) down the band, toward the rider


def vision_column(dx):
    """The cover's visible points along column dx, top down, as (z, y): the silhouette, the band ends and the bottom
    (the panel's top and bottom rows twice over on an arm, which has no panel). A column over the panel is anchored on
    it (VISION_RECESS under it) at the panel's top and bottom rows; an arm's at its silhouette, its depth eased from the
    last panel column's (so the bands run on round the panel's side) to VISION_ARM_Z at the ends."""
    rows, slopes = vision_rows(dx)
    sil, a, b, c, e, p, *low = rows
    if p is not None:
        plane_c = VISION_C - VISION_N * VISION_RECESS
        top, bottom = (on_plane(REF_W / 2 + dx, r, plane_c, VISION_N) for r in (e, p))
        up = [(top.z, top.y)]
        for row, deg in zip((c, b, a, sil), slopes[3::-1]):
            up.append(_meet(row, up[-1], _slope(deg)))
        pts = list(reversed(up)) + [(bottom.z, bottom.y)]
    else:
        side = VISION_ROWS[8][0]   # the last column over the panel
        z_edge = vision_column(side)[0][0]
        t = max(0.0, min(1.0, (abs(dx) - side) / (VISION_END - side)))
        z = z_edge + (VISION_ARM_Z - z_edge) * t * t * (3 - 2 * t)
        rz, ry = _ray(sil)
        pts = [(z, EYE_HEIGHT + ry / rz * z)]
        for row, deg in zip((a, b, c, e), slopes[:4]):
            pts.append(_meet(row, pts[-1], _slope(deg)))
        pts.append(pts[-1])
    for row, deg in zip(low, slopes[4:]):
        pts.append(_meet(row, pts[-1], _slope(deg)))
    return pts


def vision_x(dx, p):
    """x of the point (z, y) that the reference shows dx px from the centre line."""
    f = (REF_H / 2) / math.tan(math.radians(REF_FOV / 2))
    pitch = math.radians(REF_PITCH)
    return dx * (p[0] * math.cos(pitch) - (p[1] - EYE_HEIGHT) * math.sin(pitch)) / f


def vision_section(dx):
    """The cover's section along column dx as 3D points: the visible ones, then two hidden ones closing it from the
    front (under the bottom, and down from the silhouette so nothing rises over the outline)."""
    pts = vision_column(dx)
    bottom, sil = pts[-1], pts[0]
    pts += [(bottom[0] + 0.09, bottom[1] + 0.005), (sil[0] + 0.05, sil[1] - 0.04)]
    return [Vector((vision_x(dx, p), p[1], p[0])) for p in pts]


def vision_surface(dx, row):
    """The point on the cover that the reference shows at (dx, row), and the cover's normal there (toward the rider)."""
    pts = vision_column(dx)
    rz, ry = _ray(row)
    for p, q in zip(pts, pts[1:]):
        # where the ray crosses the segment p-q (in z, y): the side of each end against the ray
        sp, sq = p[1] - EYE_HEIGHT - ry / rz * p[0], q[1] - EYE_HEIGHT - ry / rz * q[0]
        if sp >= 0 >= sq and sp != sq:
            t = sp / (sp - sq)
            z, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            d = Vector((0, q[1] - p[1], q[0] - p[0])).normalized()   # down the band, as (x, y, z)
            return Vector((vision_x(dx, (z, y)), y, z)), Vector((0, -d.z, d.y)) * (1 if d.z < 0 else -1)
    raise ValueError(f"row {row} is not on the cover at {dx} px")


def vision_patch(b, rect, colour, depth=0.003):
    """A box set into the cover over the reference's rectangle ((x0, y0), (x1, y1)) px, its face square on to the eye
    as the reference draws the switches. Returns its face's centre and normal."""
    (x0, y0), (x1, y1) = rect
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    p, _ = vision_surface(mx - REF_W / 2, my)
    n = (Vector((0, EYE_HEIGHT, 0)) - p).normalized()
    # the face stands `depth` in front of the cover wherever the rectangle shows it (its bottom may hang under the edge)
    covered = [vision_surface(px - REF_W / 2, py)[0] for px in (x0, mx, x1) for py in (y0, my, y1)
               if vision_rows(px - REF_W / 2)[0][-1] > py]
    front = p + n * (max((q - p).dot(n) for q in covered) + depth)
    w = on_plane(x1, my, front, n) - on_plane(x0, my, front, n)
    h = on_plane(mx, y0, front, n) - on_plane(mx, y1, front, n)
    side = w.normalized()
    back = p - n * 0.004
    # wound by hand, unbevelled: the normals' recalculation turns some of these boxes inside out
    centre = (front + back) / 2
    faces = b.box(centre, (w.length, h.length, (front - back).length), colour, axes=(side, n.cross(side), n))
    b.face_out(faces, faces[0], centre)
    return front, n


def vision_mark(b, face, px, py, size):
    """A light symbol on a switch's face (vision_patch's), at the reference's pixel (px, py)."""
    centre, n = face
    side = Y.cross(n).normalized() * -1
    at = on_plane(px, py, centre, n) + n * 0.0006
    faces = b.box(at, (*size, 0.0012), CUB_GREY, axes=(side, n.cross(side), n))
    b.face_out(faces, faces[0], at)


def vision_mount(s):
    """The black mirror mount on the arm's top: (base, top) of its axis, the base sunk into the cover."""
    dx, top_row, base_row, _ = VISION_MOUNT
    base, _ = vision_surface(dx, base_row)
    lo, hi = base.y, base.y + 0.2   # the top: straight above the base, on the ray through its row
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if project(Vector((base.x, mid, base.z)))[1] > top_row else (lo, mid)
    return Vector((s * base.x, base.y - 0.006, base.z)), Vector((s * base.x, lo, base.z))


def bike_front_vision():
    b = Builder()
    xs = [dx for dx, *_ in VISION_ROWS]
    b.loft([vision_section(-dx) for dx in reversed(xs[1:])] + [vision_section(dx) for dx in xs], VISION_BODY)
    # the panel's silver rim: a flat raised band round the dark face
    ring = lambda grow, out: [VISION_C + VISION_N * out + X * p.x + VISION_UP * p.y for p in vision_shield(grow)]
    b.loft([ring(-VISION_RIM_W, -0.002), ring(-VISION_RIM_W, 0.0025), ring(0.0, 0.0025), ring(0.0, -VISION_RECESS - 0.002)],
           CUB_RING, caps=(False, False))
    # the grey key square on the chin
    vision_patch(b, VISION_KEY, VISION_KEY_GREY)
    for s in (1, -1):
        # black switches set into the ends: left the lamp switch (two light symbols), the horn button and the turn
        # signal tab; right the starter and the idling-stop button
        if s < 0:
            lamp = vision_patch(b, ((341, 413), (366, 444)), CUB_BLACK)
            vision_mark(b, lamp, 354, 421, (0.009, 0.005))
            vision_mark(b, lamp, 354, 434, (0.009, 0.005))
            vision_mark(b, vision_patch(b, ((347, 444), (384, 468)), CUB_BLACK), 364, 456, (0.016, 0.006))   # the horn
            vision_patch(b, ((351, 474), (369, 489)), CUB_BLACK)
        else:
            vision_patch(b, ((659, 414), (684, 444)), CUB_BLACK)
            vision_mark(b, vision_patch(b, ((647, 474), (674, 490)), CUB_BLACK), 662, 482, (0.008, 0.007))   # the P
        # the mirror mount, and the thin stalk up from it, bending out to the Cub's mirror (its depth eased from the
        # mount's to the mirror's)
        base, top = vision_mount(s)
        b.cylinder((base + top) / 2, Y, VISION_MOUNT[3], VISION_MOUNT[3] * 0.92, (top - base).length, 12, CUB_BLACK)
        head_z = mirror_frame(s, "Cub")[1].z + 0.02
        stalk = [top - Y * 0.004] + [at_depth(REF_W / 2 + s * px, py, top.z + (head_z - top.z) * k / (len(VISION_STALK) - 1))
                                     for k, (px, py) in enumerate(VISION_STALK)]
        b.tube([(p, 0.0062, 0.0062) for p in stalk], CUB_BLACK, ngon(8), hint=Z)
    # the right switch's black cable, looping down and in under the cover
    cable = [at_depth(px, py, 0.6) for px, py in ((700, 487), (655, 493), (600, 490), (560, 492))]
    b.tube([(p, 0.0045, 0.0045) for p in cable], CUB_BLACK, octagon(), hint=Y)
    front_body(b, VISION_BODY, VISION_BODY, 0.25, fork_colour=DARK)
    return b.to_object("PlayerBikeFrontVision")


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
}


def mirror_head(s, style):
    """Housing with an open front for the glass, built facing -Z then turned toward the rider."""
    b = Builder()
    st = MIRROR_STYLES[style]
    gw, gh = st["glass"]
    w, h = st["size"]
    steps = 6 if style == "Cub" else 4
    opening = rounded_rect(0, 0, 0.0, gw, gh, st["opening"], steps=steps)
    recess = [p + Vector((0, 0, 0.004)) for p in opening]
    lip = rounded_rect(0, 0, -0.004, w, h, st["radius"], steps=steps)
    if style == "Cub":      # a shallow 16-sided cylinder with an inset glass (the cockpit brief)
        circle = lambda r, z: [Vector((r * math.cos(2 * math.pi * i / 16), r * math.sin(2 * math.pi * i / 16), z))
                               for i in range(16)]
        opening, lip = circle(gw / 2, 0.0), circle(w / 2, -0.004)
        recess = [p + Vector((0, 0, 0.004)) for p in opening]

    def scaled(k, dz, drop=0.0):
        return [Vector((p.x * k, p.y * k - drop, dz)) for p in lip]
    rings = [recess, [p + Vector((0, 0, -0.004)) for p in opening], lip, scaled(1.03, 0.02),
             scaled(0.85, 0.048, 0.006), scaled(0.45, 0.064, 0.012)]
    n = len(lip)
    black = CUB_BLACK if style in ("Cub", "Dream") else BLACK
    sides, caps, _ = b.loft(rings, black)
    b.paint(sides[:n] + caps[:1], GLASS)       # recess wall and back, hidden behind the glass
    b.paint(sides[n:2 * n], DARK if style == "" else black)   # the front lip (the Cub's and the Dream's: a black rim)
    rot, centre = mirror_frame(s, style)
    b.transform(Matrix.Translation(centre) @ rot.to_4x4())
    return b.to_object(f"PlayerMirror{style}{'R' if s > 0 else 'L'}")


def mirror_glass(s, style=""):
    """The glass, UVs 0..1 across its bounding rectangle (the render texture). The Cub's is a disc."""
    gw, gh = MIRROR_STYLES[style]["glass"]
    rot, centre = mirror_frame(s, style)
    if style in ("", "Dream"):
        local = [(-gw / 2, -gh / 2), (gw / 2, -gh / 2), (gw / 2, gh / 2), (-gw / 2, gh / 2)]
    else:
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
    "Wave": {"pivot": WAVE_DIAL_CENTRE, "sweep": WAVE_SWEEP, "dial": WAVE_DIAL_PATH, "mirror": ""},
    "Vision": {"pivot": VISION_C + VISION_N * 0.0015, "sweep": VISION_SWEEP, "dial": VISION_DIAL_PATH, "mirror": "Cub",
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
            obj.rotation_mode = "AXIS_ANGLE"   # show a reading of about 40 km/h
            sweep = bike["sweep"]
            obj.rotation_axis_angle = (math.radians(sweep * 40 / 120 - sweep / 2), *to_blender(bike.get("axis", DIAL_N)))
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
    if bikes in ([""], ["Cub"], ["Vision"]):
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
    "cowl top y": 365, "head half width at y 395": 50,
    "arm top y at housing": 418, "arm bottom y at housing": 463, "arm top y by head": 405, "arm bottom y by head": 476,
    "housing centre dx": 153, "housing centre y": 451, "housing w": 50, "housing h": 51,
    "collar dx": 144, "collar top y": 398, "collar bottom y": 428,
    "lamp dx": 115, "lamp y": 416, "lamp w": 35,
    "mirror dx": 279, "mirror y": 312, "mirror r": 52,
    "hand dx": 225, "hand y": 453, "needle length": 26,
}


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


def fit_report():
    m = {}
    m["horizon y"] = project((0, EYE_HEIGHT, 1e5))[1]
    c = project(CUB_FACE_CENTRE)
    m["dial centre x"], m["dial centre y"] = c
    m["dial face r"] = (project(CUB_FACE_CENTRE + X * CUB_DIAL_R)[0] - project(CUB_FACE_CENTRE - X * CUB_DIAL_R)[0]) / 2
    ring = CUB_DIAL_R + 0.0035 + 0.00375
    m["ring outer r"] = (project(CUB_FACE_CENTRE + X * ring)[0] - project(CUB_FACE_CENTRE - X * ring)[0]) / 2
    pts = [(q, project(q)) for x in [i * 0.005 for i in range(int(CUB_ARM_END / 0.005) + 1)]
           for q in cub_cover_section(x)]
    m["cowl top y"] = min(sy for q, (sx, sy) in pts if abs(q.x) < 0.02)
    band = [abs(sx - REF_W / 2) for q, (sx, sy) in pts if abs(sy - 395) < 4]
    m["head half width at y 395"] = max(band) if band else float("nan")
    for name, x in (("at housing", 0.19), ("by head", 0.10)):
        ys = [project(q)[1] for q in cub_cover_section(x)]
        m[f"arm top y {name}"], m[f"arm bottom y {name}"] = min(ys), max(ys)
    hs, hc = CUB_HOUSING, Vector((CUB_HOUSING_X, BAR_Y + 0.003 - CUB_HOUSING_DROP, BAR_Z + 0.002))
    corners = [project(hc + Vector((a * hs[0], b * hs[1], e * hs[2])) / 2) for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]
    xs, ys = [p[0] for p in corners], [p[1] for p in corners]
    m["housing centre dx"], m["housing centre y"] = (min(xs) + max(xs)) / 2 - REF_W / 2, (min(ys) + max(ys)) / 2
    m["housing w"], m["housing h"] = max(xs) - min(xs), max(ys) - min(ys)
    col = CUB_COLLAR
    m["collar dx"] = project(col)[0] - REF_W / 2
    m["collar top y"], m["collar bottom y"] = project(col + Y * CUB_COLLAR_H / 2)[1], project(col - Y * CUB_COLLAR_H / 2)[1]
    lamp = cub_lamp(1)
    m["lamp dx"], m["lamp y"] = project(lamp)[0] - REF_W / 2, project(lamp)[1]
    m["lamp w"] = project(lamp + X * 0.027)[0] - project(lamp - X * 0.027)[0]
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
    "panel top y": 361, "panel half width at y 392": 69, "panel bottom y": 458, "cowl top y": 338,
    "arm top y at dx 140": 392.5, "arm bottom y at dx 100": 479.5,
    "mount dx": 155, "mount top y": 381, "mount bottom y": 401, "mirror dx": 280, "mirror y": 309, "mirror r": 52,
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
    m["cowl top y"] = project(vision_section(0)[0])[1]
    m["arm top y at dx 140"] = project(vision_section(140)[0])[1]
    m["arm bottom y at dx 100"] = project(vision_section(100)[14])[1]
    base, top = vision_mount(1)
    m["mount dx"] = project(top)[0] - REF_W / 2
    m["mount top y"], m["mount bottom y"] = project(top)[1], project(base + Y * 0.006)[1]
    rot, mc = mirror_frame(1, "Cub")
    half = MIRROR_STYLES["Cub"]["size"][1] / 2
    m["mirror dx"], m["mirror y"] = project(mc)[0] - REF_W / 2, project(mc)[1]
    m["mirror r"] = (project(mc - rot @ Vector((0, half, 0)))[1] - project(mc + rot @ Vector((0, half, 0)))[1]) / 2
    zero = math.radians(-105.0)   # the reference's needle rests on 0
    tip = VISION_C + (VISION_UP * math.cos(zero) + X * math.sin(zero)) * vision_panel(*VISION_NEEDLE_TIP).length
    m["needle length"] = math.dist(project(VISION_C), project(tip))
    print_fit(m, REF_VISION)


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
        fit_report_vision() if "vision" in argv else fit_report()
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
             speedo_face("PlayerSpeedoFaceWave", wave_outline(), WAVE_FACE_CENTRE, (WAVE_FACE_W, WAVE_FACE_H)),
             speedo_needle("PlayerSpeedoNeedleWave", 0.058, RED, BLACK),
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
        built += [mirror_glass(s, "Cub")[0], mirror_glass(s, "Dream")[0]]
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
