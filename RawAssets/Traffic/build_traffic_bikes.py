"""Builds the traffic motorbikes (a step-through scooter and its riders) and exports one FBX per mesh.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Traffic/build_traffic_bikes.py [-- --preview <png dir>]

Writes RawAssets/Traffic/TrafficBikes.blend and Assets/Art/Models/Traffic/<Name>.fbx: the bikes TrafficDream,
TrafficWave, TrafficVision and TrafficCub (Vietnam's everyday Hondas, one seat height), TrafficCubParked (the Cub on
its centre stand, for the menu and the street), and the riders TrafficRider,
TrafficRiderRaincoatBlue, TrafficRiderRaincoatYellow and TrafficRiderRaincoatGreen (a ride-hailing driver's uniform: a generic
green, no company's name or logo) that sit on any of them. All share one pivot: the centre of the bike's footprint at
road level, the bike travelling toward Unity +Z. Same conventions as RawAssets/Street/build_street_kit.py: coordinates
are Unity's (metres, Y up) converted by to_blender(); no materials, each face's UVs point at one swatch of
Assets/Art/Textures/Palette.png. With --preview, also renders previews with a preview-only palette material.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Traffic")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Traffic", "TrafficBikes.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, GLASS, METAL, RED, YELLOW, BLUE, ORANGE, BROWN, DARK, WHITE, TYRE, NAVY = 0, 6, 7, 8, 9, 10, 13, 15, 16, 18, 23, 28
GREEN = 11
COAT_BLUE, COAT_YELLOW, SKIN = 29, 30, 31


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- primitives (temporary bmeshes, Unity coordinates)

def bevel(bm, width, min_angle=35.0, segments=2):
    """Rounds the hard edges (faces meeting at more than min_angle degrees) with two segments (more for the cars'
    rounder bodies): the reference's smooth low-poly look."""
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0)) > min_angle]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET", segments=segments, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return bm


def box(lo, hi, bevel_w=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    size = Vector(hi) - Vector(lo)
    centre = (Vector(hi) + Vector(lo)) / 2
    for v in bm.verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + centre
    return bevel(bm, bevel_w) if bevel_w else bm


def profile(poly_zy, halfw, bevel_w=0.0, inner=None):
    """A side profile (Z, Y points, counter-clockwise seen from +X) extruded across X; halfw(z, y) gives the
    half-width at each point, so shapes can taper. With inner(z, y), it runs from x = inner to halfw instead: a side
    panel."""
    bm = bmesh.new()
    right = [bm.verts.new((halfw(z, y), y, z)) for z, y in poly_zy]
    left = [bm.verts.new((-halfw(z, y) if inner is None else inner(z, y), y, z)) for z, y in poly_zy]
    n = len(poly_zy)
    bm.faces.new(right)
    bm.faces.new(list(reversed(left)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((right[i], left[i], left[j], right[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bevel_w) if bevel_w else bm


def slab_y(poly_xz, y0, y1, bevel_w=0.0):
    """A flat plate: an (X, Z) outline extruded from y0 to y1."""
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y0, z)) for x, z in poly_xz]
    top = [bm.verts.new((x, y1, z)) for x, z in poly_xz]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bottom)))
    n = len(poly_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bevel_w) if bevel_w else bm


def loft(rings, sides, ref=(1, 0, 0), phase=0.0, caps=True):
    """A tube through rings of (centre, radius_u, radius_w): tapered limbs, torsos, tyres and domes. Each ring lies
    across the local direction of the path; u follows `ref` (world X by default), w completes the frame."""
    bm = bmesh.new()
    centres = [Vector(c) for c, _, _ in rings]
    loops = []
    for i, (c, ru, rw) in enumerate(rings):
        a = centres[max(i - 1, 0)]
        b = centres[min(i + 1, len(rings) - 1)]
        t = (b - a).normalized()
        u = Vector(ref) - t * Vector(ref).dot(t)
        if u.length < 1e-4:
            u = Vector((0, 1, 0)) - t * t.y
        u.normalize()
        w = t.cross(u)
        loops.append([bm.verts.new(centres[i] + u * (ru * math.cos(phase + 2 * math.pi * k / sides))
                                   + w * (rw * math.sin(phase + 2 * math.pi * k / sides))) for k in range(sides)])
    for r0, r1 in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    if caps:
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)   # rings of radius 0 collapse into a tip
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cylinder_x(centre, radius, width, sides, chamfer=0.0):
    """A wheel-like cylinder across X; chamfer rounds both rims."""
    x, y, z = centre
    h = width / 2
    if chamfer:
        rings = [((x - h, y, z), radius - chamfer, radius - chamfer), ((x - h + chamfer, y, z), radius, radius),
                 ((x + h - chamfer, y, z), radius, radius), ((x + h, y, z), radius - chamfer, radius - chamfer)]
    else:
        rings = [((x - h, y, z), radius, radius), ((x + h, y, z), radius, radius)]
    return loft(rings, sides, ref=(0, 1, 0), phase=math.pi / sides)


def ellipsoid(centre, radii, segments, rings):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    for v in bm.verts:   # sphere poles along Blender-local Z; map them to Unity Y
        v.co = Vector((v.co.x * radii[0], v.co.z * radii[1], v.co.y * radii[2])) + Vector(centre)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rotate(bm, pivot, axis, degrees):
    bmesh.ops.rotate(bm, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, axis), verts=bm.verts)
    return bm


def translate(bm, offset):
    bmesh.ops.translate(bm, vec=Vector(offset), verts=bm.verts)
    return bm


def revolve(centre, prof, sides, axis="X", phase=0.0):
    """Revolves a closed (d, r) outline round the axis through `centre` (d along the axis, r out from it): hollow
    tyres the street shows through, thin rims, lamp rims."""
    bm = bmesh.new()
    c = Vector(centre)
    along = Vector((1, 0, 0)) if axis == "X" else Vector((0, 0, 1))
    e1 = Vector((0, 0, 1)) if axis == "X" else Vector((1, 0, 0))
    e2 = Vector((0, 1, 0))
    rings = []
    for k in range(sides):
        a = phase + 2 * math.pi * k / sides
        rad = e1 * math.cos(a) + e2 * math.sin(a)
        rings.append([bm.verts.new(c + along * d + rad * r) for d, r in prof])
    n = len(prof)
    for k in range(sides):
        r0, r1 = rings[k], rings[(k + 1) % sides]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def u_section(y, w, zf, zr, n=4.0, steps=10):
    """A leg shield's cross-section at height y: a U opening backward from (-w, zr) round the front (0, zf) to (w, zr);
    n squares it off (2 is an ellipse)."""
    pts = []
    for i in range(steps + 1):
        t = -math.pi / 2 + math.pi * i / steps
        s, c = math.sin(t), math.cos(t)
        pts.append((w * math.copysign(abs(s) ** (2 / n), s), y, zr + (zf - zr) * abs(c) ** (2 / n)))
    return pts


def plate(corners, thickness):
    """A thin plate on a flat outline, raised along its normal: lamps lying on a sloping cover."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new(p) for p in corners])
    face.normal_update()
    n = face.normal.copy()
    if n.y < 0:   # raise it off the surface it lies on, whichever way its corners run
        n = -n
    geom = bmesh.ops.extrude_face_region(bm, geom=[face])["geom"]
    bmesh.ops.translate(bm, vec=n * thickness, verts=[g for g in geom if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def stack(rows):
    """A solid through closed plan outlines [(x, z), ...] at heights y (equal point counts), capped: blocks that
    narrow to a prow at the front."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, z in pts] for y, pts in rows]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def shell(sections, thickness):
    """A curved sheet through cross-sections with equal point counts, thickened by `thickness`: leg shields."""
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in sec] for sec in sections]
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(len(r0) - 1):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=thickness)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------- mesh assembly

class Model:
    """Collects single-colour parts into one mesh; each face remembers its swatch until the UVs are written."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("swatch")

    def add(self, part, colour, mirror_x=False):
        for copy in ((False, True) if mirror_x else (False,)):
            vmap = {}
            for v in part.verts:
                co = v.co.copy()
                if copy:
                    co.x = -co.x
                vmap[v] = self.bm.verts.new(co)
            for f in part.faces:
                verts = [vmap[v] for v in f.verts]
                nf = self.bm.faces.new(list(reversed(verts)) if copy else verts)
                # a callable paints by the part's own face (centre, normal): panels of one shell in several colours
                nf[self.col] = colour(f.calc_center_median(), f.normal) if callable(colour) else colour
        part.free()

    def build(self):
        bm = self.bm
        coplanar.resolve(bm, self.col, 1)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        for v in bm.verts:
            v.co = to_blender(v.co)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)   # to_blender() mirrors, which turns faces inside out
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = False
            uv = swatch_uv(f[self.col])
            for loop in f.loops:
                loop[uv_layer].uv = uv
        bm.faces.layers.int.remove(self.col)
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------- the bikes: Honda Dream, Wave, Vision and Super Cub

SEAT_TOP = 0.785   # every bike seats the shared riders here: the reference Cub's and scooter's seats (the real
                   # Hondas' 0.76-0.78 m)
PLASTIC_RED = 14


BAR_Y = 0.975   # the grips, under the lowered riders' hands (the reference scooter's 0.95 m, its Cub's 1.0 m)


# The Dream as the designer's sheet draws it (side, front, rear and 3/4 views with its cockpit, 2026-11-23), one bike
# with the Dream cockpit: side outlines traced on the sheet's side view at 190 px/m (the real Dream's 17-inch wheels,
# 1.23 m wheelbase), placed so its grips sit in the shared riders' hands; widths read off its front and rear views
# (drawn at 179 px/m). (z, y) in metres, counter-clockwise seen from +X.
DREAM_REAR_Z, DREAM_FRONT_Z, DREAM_R = -0.434, 0.793, 0.263
DREAM_COWL = [(0.335, 0.995), (0.38, 1.01), (0.53, 1.01), (0.535, 0.915), (0.34, 0.915)]
DREAM_COWL_TOP = [(0.36, 1.0), (0.53, 1.0), (0.525, 1.016), (0.43, 1.035), (0.37, 1.03)]
DREAM_NECK = [(0.39, 0.852), (0.50, 0.864), (0.535, 0.884), (0.535, 0.925), (0.34, 0.925), (0.36, 0.88)]
DREAM_SIGNAL_SIDE = [(0.445, 0.975), (0.47, 0.975), (0.49, 0.95), (0.47, 0.925), (0.445, 0.925), (0.465, 0.95)]
# the brown spine between the cream leg-shield halves: narrow above the fender, wider and hanging lower beside the wheel
DREAM_SPINE = [(0.39, 0.86), (0.51, 0.895), (0.545, 0.855), (0.612, 0.66), (0.618, 0.60), (0.45, 0.60), (0.40, 0.70)]
DREAM_SPINE_LOW = [(0.45, 0.62), (0.618, 0.62), (0.555, 0.50), (0.532, 0.40), (0.506, 0.30), (0.465, 0.20),
                   (0.45, 0.175), (0.41, 0.20), (0.46, 0.40), (0.47, 0.55)]
# the cream leg-shield halves, in two flat faces meeting at the sheet's crease: the upper one narrowing to its top
DREAM_SHIELD = [(0.397, 0.829), (0.502, 0.861), (0.579, 0.64), (0.381, 0.64), (0.397, 0.702), (0.401, 0.746)]
DREAM_SHIELD_LOW = [(0.579, 0.64), (0.50, 0.50), (0.488, 0.40), (0.462, 0.30), (0.42, 0.20), (0.405, 0.158),
                    (0.32, 0.155), (0.30, 0.195), (0.27, 0.21), (0.27, 0.33), (0.25, 0.515), (0.30, 0.548),
                    (0.353, 0.583), (0.381, 0.64)]
DREAM_FRAME = [(0.133, 0.443), (0.199, 0.478), (0.26, 0.52), (0.28, 0.33), (0.142, 0.35)]   # cream, under the legs
DREAM_EMBLEM = [(0.335, 0.48), (0.37, 0.475), (0.40, 0.43), (0.395, 0.41), (0.32, 0.405), (0.315, 0.44)]
DREAM_FENDER = [(0.60, 0.645), (0.70, 0.64), (0.80, 0.625), (0.89, 0.603), (0.93, 0.588), (0.955, 0.56), (0.945, 0.548),
                (0.90, 0.55), (0.84, 0.552), (0.78, 0.545), (0.71, 0.532), (0.66, 0.52), (0.62, 0.50), (0.60, 0.52)]
# the body under the seat (its top along the seat's underside), its rear arched over the wheel; the chain case below
DREAM_BODY = [(-0.755, 0.705), (-0.62, 0.70), (-0.53, 0.675), (-0.30, 0.64), (0.06, 0.64), (0.074, 0.61), (0.045, 0.556),
              (0.046, 0.50), (0.10, 0.463), (0.15, 0.465),
              (0.15, 0.40), (-0.19, 0.40), (-0.226, 0.438), (-0.319, 0.51), (-0.434, 0.535), (-0.549, 0.51),
              (-0.642, 0.438), (-0.68, 0.52), (-0.70, 0.60), (-0.725, 0.60)]
DREAM_LOWER = [(0.15, 0.42), (0.15, 0.347), (0.03, 0.332), (0.0, 0.275), (-0.44, 0.245), (-0.44, 0.29), (-0.15, 0.31),
               (-0.19, 0.42)]
DREAM_GUARD = [(-0.60, 0.50), (-0.70, 0.60), (-0.712, 0.47), (-0.75, 0.385), (-0.79, 0.335), (-0.69, 0.37),
               (-0.642, 0.438)]   # the rear mudguard's tail, narrower than the body
DREAM_STRIPES = ([(-0.63, 0.632), (-0.38, 0.632), (-0.38, 0.605), (-0.61, 0.605)],
                 [(-0.30, 0.622), (-0.01, 0.622), (-0.01, 0.598), (-0.30, 0.598)])
DREAM_SIGNAL = [(-0.765, 0.70), (-0.72, 0.68), (-0.675, 0.643), (-0.642, 0.625), (-0.645, 0.603), (-0.737, 0.603)]
DREAM_SEAT = [(-0.633, 0.718), (-0.605, 0.776), (-0.50, 0.772), (-0.27, 0.765), (-0.16, 0.742), (0.07, 0.742),
              (0.095, 0.73), (0.117, 0.674), (0.085, 0.632), (-0.30, 0.632), (-0.53, 0.67), (-0.58, 0.682)]


def rounded_rect(w, h, r, steps=3):
    """(x, y) outline of a w x h rectangle round (0, 0) with corners of radius r."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180),
                       (w / 2 - r, r - h / 2, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def dream_wheel(m, z, hub_r, hub):
    """The sheet's wire wheel: a hollow tyre, a thin chrome rim, sixteen crossing grey spokes to a drum hub."""
    r = DREAM_R
    m.add(revolve((0, r, z), [(-0.045, r - 0.055), (-0.045, r - 0.02), (-0.03, r - 0.005), (0, r), (0.03, r - 0.005),
                              (0.045, r - 0.02), (0.045, r - 0.055)], 20), TYRE)
    m.add(revolve((0, r, z), [(-0.025, r - 0.07), (-0.025, r - 0.05), (0.025, r - 0.05), (0.025, r - 0.07)], 20), METAL)
    for k in range(16):   # laced tangentially, alternate spokes from either side of the hub
        side, a = (1 if k % 2 else -1), math.radians(22.5 * k)
        b = a + side * math.radians(50)
        hub_end = (side * 0.03, r + 0.05 * math.sin(a), z + 0.05 * math.cos(a))
        rim_end = (side * 0.012, r + (r - 0.065) * math.sin(b), z + (r - 0.065) * math.cos(b))
        m.add(loft([(hub_end, 0.003, 0.003), (rim_end, 0.003, 0.003)], 3), 63)
    m.add(cylinder_x((0, r, z), hub_r, 0.11, 12, chamfer=0.01), hub)


def dream():
    """Honda Dream after the designer's sheet: one bike with the Dream cockpit. A body-colour cowl with the square
    headlight and amber signals, the cockpit's black rounded-rect mirrors; cream leg-shield halves round a body-colour
    spine, a silver front rack on a body-colour fender; a dark seat on the body-colour rear body with a red stripe,
    amber-and-red tail lamp, white plate and a silver grab rail; silver engine, muffler on the right, shocks and wire
    wheels."""
    m = Model("TrafficDream")
    body = BROWN
    chamfer = lambda bm, w: bevel(bm, w, segments=1)
    dream_wheel(m, DREAM_REAR_Z, 0.08, 63)
    dream_wheel(m, DREAM_FRONT_Z, 0.06, METAL)
    m.add(loft([((0.075, DREAM_R, DREAM_FRONT_Z), 0.02, 0.02), ((0.075, 0.50, 0.68), 0.022, 0.022)], 6), METAL,
          mirror_x=True)                                                                  # fork
    m.add(loft([((0.075, 0.47, 0.66), 0.03, 0.03), ((0.075, 0.70, 0.60), 0.03, 0.03)], 6), body, mirror_x=True)
    m.add(box((0.095, 0.48, 0.62), (0.107, 0.535, 0.655)), ORANGE, mirror_x=True)          # the fork covers' reflectors
    m.add(chamfer(profile(DREAM_FENDER, lambda z, y: 0.11), 0.01), body)
    for x in (-0.045, -0.015, 0.015, 0.045):   # the front rack: its grille upright, rails out over the fender
        m.add(box((x - 0.005, 0.645, 0.61), (x + 0.005, 0.725, 0.62)), METAL)
    for y in (0.645, 0.72):
        m.add(box((-0.05, y - 0.006, 0.61), (0.05, y + 0.006, 0.62)), METAL)
    for x in (-0.045, 0.045):
        m.add(box((x - 0.006, 0.636, 0.62), (x + 0.006, 0.648, 0.812)), METAL)
    m.add(box((-0.05, 0.636, 0.80), (0.05, 0.648, 0.812)), METAL)
    m.add(loft([((0, 0.562, 0.642), 0.006, 0.006), ((0, 0.634, 0.787), 0.006, 0.006)], 4), METAL)

    shield_w = lambda z, y: 0.22 - 0.19 * max(0.0, y - 0.64) - 0.04 * max(0.0, 0.64 - y)   # flat on each face
    m.add(chamfer(profile(DREAM_SHIELD, shield_w, inner=lambda z, y: 0.05), 0.012), CREAM, mirror_x=True)
    m.add(chamfer(profile(DREAM_SHIELD_LOW, shield_w, inner=lambda z, y: 0.05), 0.012), CREAM, mirror_x=True)
    m.add(profile(DREAM_FRAME, lambda z, y: 0.10), CREAM)
    m.add(profile(DREAM_EMBLEM, lambda z, y: shield_w(z, y) + 0.003, inner=lambda z, y: shield_w(z, y) - 0.01), 63,
          mirror_x=True)
    m.add(profile(DREAM_SPINE, lambda z, y: 0.05), body)
    m.add(profile(DREAM_SPINE_LOW, lambda z, y: 0.105), body)
    m.add(plate([(-0.045, 0.85, 0.551), (0.045, 0.85, 0.551), (0.045, 0.775, 0.579), (-0.045, 0.775, 0.579)], 0.004),
          METAL)                                                                          # the spine's grey cover

    m.add(chamfer(profile(DREAM_COWL, lambda z, y: 0.245), 0.012), body)
    m.add(chamfer(profile(DREAM_COWL_TOP, lambda z, y: 0.11), 0.01), body)
    m.add(profile(DREAM_NECK, lambda z, y: 0.09), body)
    m.add(box((-0.08, 0.90, 0.52), (0.08, 1.005, 0.558), 0.006), WHITE)                  # the square headlight
    m.add(box((0.125, 0.935, 0.53), (0.22, 0.99, 0.54)), ORANGE, mirror_x=True)           # signals, front
    m.add(profile(DREAM_SIGNAL_SIDE, lambda z, y: 0.249, inner=lambda z, y: 0.24), ORANGE, mirror_x=True)
    head = rounded_rect(0.13, 0.09, 0.025)
    for s in (1, -1):   # grips, and the cockpit's black rounded-rect mirrors (white glass toward the rider)
        m.add(loft([((s * 0.245, BAR_Y, 0.33), 0.021, 0.021), ((s * 0.36, BAR_Y, 0.33), 0.021, 0.021)], 6,
                   ref=(0, 1, 0)), TYRE)
        m.add(loft([((s * 0.205, 1.0, 0.385), 0.008, 0.008), ((s * 0.215, 1.045, 0.385), 0.008, 0.008),
                    ((s * 0.30, 1.10, 0.37), 0.008, 0.008)], 4), TYRE)
        for scale, y0, y1, colour in ((1.0, -0.012, 0.012, TYRE), (0.86, 0.012, 0.015, WHITE)):   # back, glass
            plane = rotate(slab_y([(s * 0.35 + x * scale, y * scale) for x, y in head], y0, y1), (0, 0, 0), "X", -90)
            m.add(rotate(translate(plane, (0, 1.135, 0.37)), (0, 1.135, 0.37), "X", -20), colour)   # its top leans back

    body_w = lambda z, y: 0.14 + 0.02 * z   # narrowing to the tail, flat
    m.add(chamfer(profile(DREAM_BODY, body_w), 0.015), body)
    m.add(chamfer(profile(DREAM_LOWER, lambda z, y: 0.09), 0.01), body)
    m.add(chamfer(profile(DREAM_GUARD, lambda z, y: 0.07), 0.008), body)
    m.add(profile([(-0.50, 0.29), (-0.47, 0.345), (-0.40, 0.355), (-0.23, 0.345), (-0.20, 0.29)], lambda z, y: 0.095),
          63)                                                                             # the rear brake and swingarm
    for stripe in DREAM_STRIPES:
        m.add(profile(stripe, lambda z, y: body_w(z, y) + 0.003, inner=lambda z, y: body_w(z, y) - 0.01), 34,
              mirror_x=True)
    m.add(profile([(-0.765, 0.705), (-0.745, 0.705), (-0.715, 0.615), (-0.735, 0.615)], lambda z, y: 0.07), RED)
    m.add(profile(DREAM_SIGNAL, lambda z, y: body_w(z, y) + 0.004, inner=lambda z, y: 0.07), ORANGE, mirror_x=True)
    m.add(profile([(-0.695, 0.59), (-0.708, 0.59), (-0.748, 0.46), (-0.735, 0.46)], lambda z, y: 0.105), TYRE)
    m.add(profile([(-0.708, 0.582), (-0.712, 0.582), (-0.752, 0.468), (-0.748, 0.468)], lambda z, y: 0.10), WHITE)
    seat_w = lambda z, y: 0.145 + 0.04 * z
    m.add(chamfer(profile(DREAM_SEAT, seat_w), 0.025), 17)
    m.add(loft([(p, 0.012, 0.012) for p in ((0.14, 0.64, -0.38), (0.14, 0.68, -0.60), (0.135, 0.75, -0.685),
                                            (0.07, 0.765, -0.70), (-0.07, 0.765, -0.70), (-0.135, 0.75, -0.685),
                                            (-0.14, 0.68, -0.60), (-0.14, 0.64, -0.38))], 6), METAL)   # grab rail
    m.add(loft([((0.115, 0.30, -0.41), 0.022, 0.022), ((0.115, 0.55, -0.385), 0.022, 0.022)], 6), METAL,
          mirror_x=True)                                                                  # shocks, black tops
    m.add(loft([((0.115, 0.55, -0.385), 0.017, 0.017), ((0.115, 0.645, -0.375), 0.017, 0.017)], 6), TYRE,
          mirror_x=True)
    m.add(box((-0.11, 0.14, -0.06), (0.11, 0.35, 0.25), 0.03), METAL)                      # engine
    m.add(loft([((0.06, 0.20, 0.24), 0.018, 0.018), ((0.12, 0.18, 0.12), 0.02, 0.02), ((0.145, 0.20, 0.0), 0.022, 0.022),
                ((0.15, 0.25, -0.34), 0.025, 0.025), ((0.15, 0.272, -0.60), 0.027, 0.027),
                ((0.15, 0.276, -0.65), 0.018, 0.018)], 8), 50)                           # muffler, right
    m.add(loft([((0.10, 0.255, 0.10), 0.016, 0.016), ((0.245, 0.26, 0.10), 0.016, 0.016)], 6, ref=(0, 1, 0)), TYRE,
          mirror_x=True)                                                                  # footpegs
    return m.build()


# The Wave as the designer's sheet draws it (side, front, rear and 3/4 views with its cockpit, 2026-11-23), one bike
# with the Wave cockpit (RawAssets/Player/build_player_bike.py): side outlines traced on the sheet's side view at
# 175 px/m (wheel radius 0.28 m, the real Wave's 1.22 m wheelbase), placed so its grips sit in the shared riders'
# hands; widths read off its front and rear views. (z, y) in metres, counter-clockwise seen from +X.
WAVE_REAR_Z, WAVE_FRONT_Z = -0.422, 0.797
WAVE_COVER = [(0.392, 0.972), (0.408, 1.0), (0.44, 1.03), (0.462, 1.04), (0.485, 1.035), (0.535, 1.003), (0.575, 0.963),
              (0.598, 0.925), (0.601, 0.91), (0.603, 0.896), (0.585, 0.878), (0.415, 0.898), (0.398, 0.93)]
# the headlight: a 12 mm sliver along the cover's nose, half proud of it
WAVE_HEADLIGHT = [(0.547, 0.999), (0.58, 0.967), (0.604, 0.927), (0.607, 0.91), (0.608, 0.905), (0.596, 0.905),
                  (0.595, 0.91), (0.592, 0.923), (0.57, 0.959), (0.539, 0.991)]
WAVE_SIGNAL = [(0.508, 0.957), (0.549, 0.939), (0.556, 0.923), (0.541, 0.914), (0.528, 0.919), (0.506, 0.943)]
WAVE_FRONT = [(0.418, 0.895), (0.56, 0.872), (0.622, 0.805), (0.671, 0.755), (0.702, 0.721), (0.731, 0.656),
              (0.726, 0.651), (0.634, 0.649), (0.634, 0.462), (0.602, 0.501), (0.579, 0.485), (0.515, 0.365),
              (0.48, 0.32), (0.45, 0.25), (0.405, 0.15), (0.391, 0.148), (0.315, 0.194), (0.302, 0.324), (0.292, 0.342),
              (0.204, 0.429), (0.202, 0.454), (0.291, 0.514), (0.302, 0.531), (0.356, 0.566), (0.455, 0.654),
              (0.519, 0.679), (0.534, 0.692), (0.518, 0.742), (0.459, 0.825), (0.446, 0.874)]
WAVE_INNER = [(0.361, 0.899), (0.412, 0.899), (0.445, 0.874), (0.458, 0.825), (0.516, 0.742), (0.532, 0.692),
              (0.455, 0.655), (0.356, 0.568), (0.302, 0.532), (0.291, 0.515), (0.229, 0.479), (0.199, 0.451),
              (0.199, 0.505), (0.236, 0.508), (0.274, 0.532), (0.391, 0.634), (0.442, 0.695), (0.442, 0.712),
              (0.411, 0.795)]
WAVE_FENDER = [(0.635, 0.645), (0.70, 0.635), (0.775, 0.616), (0.865, 0.591), (0.959, 0.541), (0.991, 0.509),
               (0.974, 0.502), (0.908, 0.542), (0.854, 0.558), (0.796, 0.564), (0.689, 0.544), (0.635, 0.515)]
WAVE_BLADE = [(0.525, 0.43), (0.545, 0.40), (0.545, 0.25), (0.535, 0.19), (0.525, 0.185), (0.515, 0.25), (0.505, 0.36)]
WAVE_BAND = [(-0.705, 0.801), (-0.625, 0.799), (-0.528, 0.735), (-0.484, 0.731), (-0.409, 0.709), (-0.379, 0.718),
             (-0.336, 0.712), (-0.168, 0.666), (-0.099, 0.609), (0.011, 0.542), (0.036, 0.534), (0.081, 0.501),
             (0.089, 0.481), (0.072, 0.469), (0.011, 0.465), (-0.068, 0.479), (-0.079, 0.491), (-0.125, 0.496),
             (-0.166, 0.512), (-0.289, 0.519), (-0.444, 0.602), (-0.469, 0.606), (-0.609, 0.671), (-0.608, 0.679),
             (-0.579, 0.694), (-0.579, 0.712), (-0.608, 0.741), (-0.709, 0.792)]
WAVE_SEAT = [(-0.681, 0.852), (-0.634, 0.851), (-0.559, 0.819), (-0.529, 0.822), (-0.261, 0.794), (-0.141, 0.759),
             (0.085, 0.754), (0.139, 0.694), (0.151, 0.659), (-0.011, 0.655), (-0.168, 0.668), (-0.336, 0.712),
             (-0.409, 0.709), (-0.484, 0.731), (-0.528, 0.735), (-0.625, 0.799), (-0.685, 0.838)]
WAVE_UNDER = [(-0.305, 0.701), (-0.224, 0.701), (-0.011, 0.654), (0.145, 0.654), (0.129, 0.631), (0.099, 0.545),
              (0.134, 0.525), (0.199, 0.505), (0.202, 0.429), (0.291, 0.342), (0.305, 0.301), (0.309, 0.205),
              (0.33, 0.17), (0.30, 0.15), (0.10, 0.145), (-0.07, 0.16), (-0.12, 0.20), (-0.125, 0.339),
              (-0.142, 0.402), (-0.171, 0.455), (-0.222, 0.512), (-0.166, 0.511), (-0.079, 0.489), (0.011, 0.464),
              (0.072, 0.468), (0.091, 0.489), (0.036, 0.535), (-0.099, 0.611), (-0.168, 0.668)]
WAVE_HUGGER = [(-0.596, 0.691), (-0.609, 0.669), (-0.541, 0.641), (-0.541, 0.594), (-0.571, 0.584), (-0.725, 0.435),
               (-0.806, 0.389), (-0.811, 0.396), (-0.802, 0.415), (-0.722, 0.489), (-0.739, 0.505), (-0.671, 0.609),
               (-0.639, 0.624), (-0.622, 0.665), (-0.636, 0.685)]
WAVE_LAMP = [(-0.708, 0.775), (-0.615, 0.734), (-0.588, 0.701), (-0.625, 0.684), (-0.642, 0.688), (-0.685, 0.729),
             (-0.706, 0.759)]
WAVE_LAMP_RED = [(-0.712, 0.777), (-0.71, 0.757), (-0.689, 0.726), (-0.646, 0.685), (-0.64, 0.691), (-0.682, 0.731),
                 (-0.703, 0.76), (-0.704, 0.775)]   # its red middle, 4 mm proud of its rear
# the Vision and Wave cockpits' teardrop mirror (VISION_MIRROR in build_player_bike.py: reference px from the centre
# line, row; 219-356 across, 269-351 down), its round end out and its tip in and low where the stalk meets it
TEARDROP_MIRROR = [(260, 269), (290, 270.5), (330, 272), (344, 277), (354, 289), (356, 298), (352, 311), (344, 323),
                   (332, 335), (316, 343), (294, 348), (266, 351), (248, 349), (234, 343), (222, 333), (219, 321),
                   (221, 309), (228, 295), (240, 281), (250, 273)]


def teardrop_mirrors(m, x0, width, y_mid, height, z, stalk):
    """The cockpits' teardrop mirrors on black stalks (points on the right, mirrored): each head spans x0 to
    x0 + width out from the centre line and `height` round y_mid, standing across z, its glass on the rider's side."""
    for s in (1, -1):
        m.add(loft([((s * x, y, sz), 0.008, 0.008) for x, y, sz in stalk], 4), TYRE)
        head = [(s * (x0 + (px - 219) * width / 137), y_mid - (row - 310) * height / 82) for px, row in TEARDROP_MIRROR]
        cx, cy = sum(x for x, _ in head) / len(head), sum(y for _, y in head) / len(head)
        # built as a plate across y, turned to stand across z and moved onto the stalk
        m.add(translate(rotate(slab_y(head, -0.015, 0.015), (0, 0, 0), "X", -90), (0, 0, z)), TYRE)
        glass = [(cx + (x - cx) * 0.85, cy + (y - cy) * 0.8) for x, y in head]
        m.add(translate(rotate(slab_y(glass, 0.015, 0.018), (0, 0, 0), "X", -90), (0, 0, z)), WHITE)


def wave():
    """Honda Wave after the designer's sheet: one bike with the Wave cockpit. A sharp body-colour front: the handlebar
    cover with the white headlight and orange signals in its nose, the cockpit's dark dial on top; the cowl and leg
    shield, black on the inside; a long pointed front fender. A black seat over a body-colour side panel kicked up to
    the tail lamp; the black under-body, engine and rear hugger with the plate; silver five-spoke wheels, fork, shocks
    and muffler; the cockpit's teardrop mirrors on black stalks."""
    m = Model("TrafficWave")
    body = PLASTIC_RED
    zs = (WAVE_REAR_Z, WAVE_FRONT_Z)
    for z in zs:   # open wheels, as the sheet's: a hollow tyre, a thin rim, five spokes and a hub
        m.add(revolve((0, 0.28, z), [(-0.05, 0.205), (-0.05, 0.245), (-0.036, 0.272), (0, 0.28), (0.036, 0.272),
                                     (0.05, 0.245), (0.05, 0.205)], 20), TYRE)
        m.add(revolve((0, 0.28, z), [(-0.03, 0.185), (-0.03, 0.207), (0.03, 0.207), (0.03, 0.185)], 20), METAL)
        for k in range(5):
            m.add(rotate(box((-0.022, 0.28 - 0.016, z + 0.05), (0.022, 0.28 + 0.016, z + 0.19)), (0, 0.28, z), "X",
                         72 * k + 10), METAL)
        m.add(cylinder_x((0, 0.28, z), 0.06, 0.11, 10), METAL)
    for x in (-0.075, 0.075):   # fork legs up under the fender
        m.add(loft([((x, 0.28, WAVE_FRONT_Z), 0.03, 0.03), ((x, 0.57, 0.615), 0.026, 0.026)], 6), METAL)

    chamfer = lambda bm, w: bevel(bm, w, segments=1)   # the traced outlines' edges: one flat chamfer each

    def shield_w(z, y):   # the front view: 0.39 m wide, narrowing to the cowl's top, the neck and the floor
        if y >= 0.87:
            return max(0.085, 0.152 - 2.3 * (y - 0.87))
        if y >= 0.84:
            return 0.17 - 0.6 * (y - 0.84)
        if y >= 0.70:
            return 0.197 - 0.19 * (y - 0.70)
        return max(0.06, 0.197 - 1.2 * max(0.0, 0.32 - y))

    def cover_w(z, y):    # 0.40 m wide over a narrow neck, its top rounding in, its nose narrower (the signals show)
        w = 0.09 + 0.10 * min(1.0, max(0.0, (y - 0.90) / 0.025)) if y < 0.925 else \
            max(0.09, 0.20 - 2.4 * max(0.0, y - 0.995)) - 0.01 * (y < 0.995)
        return w * (1 - 0.3 * min(1.0, max(0.0, (z - 0.53) / 0.07)))

    m.add(chamfer(profile(WAVE_FRONT, shield_w), 0.02), body)
    m.add(chamfer(profile(WAVE_INNER, shield_w), 0.012), TYRE)                 # the shield's black inside
    m.add(profile(WAVE_BLADE, lambda z, y: 0.05), TYRE)
    m.add(chamfer(profile(WAVE_FENDER, lambda z, y: 0.10 - 0.05 * min(1.0, max(0.0, (z - 0.65) / 0.34))), 0.01), body)
    m.add(chamfer(profile(WAVE_COVER, cover_w), 0.015), body)
    m.add(profile(WAVE_HEADLIGHT, lambda z, y: 0.07 + 0.03 * (y - 0.905) / 0.09), WHITE)   # a trapezium from the front
    for s in (1, -1):   # signals on the cover's front corners
        m.add(translate(profile(WAVE_SIGNAL, lambda z, y: 0.035), (s * 0.165, 0, 0)), ORANGE)
    m.add(plate([(-0.11, 1.006, 0.414), (0.11, 1.006, 0.414), (0.075, 1.036, 0.452), (-0.075, 1.036, 0.452)], 0.004),
          TYRE)                                                                                   # the dial's bezel
    m.add(plate([(-0.07, 1.012, 0.424), (0.07, 1.012, 0.424), (0.05, 1.031, 0.446), (-0.05, 1.031, 0.446)], 0.006),
          METAL)                                                                                  # its glass
    for s in (1, -1):   # grips from the cockpit's grey switch housings
        m.add(loft([((s * 0.19, 0.945, 0.335), 0.021, 0.021), ((s * 0.355, 0.945, 0.335), 0.021, 0.021)], 6,
                   ref=(0, 1, 0)), TYRE)
        m.add(box((s * 0.19 - 0.025, 0.922, 0.31), (s * 0.19 + 0.025, 0.972, 0.40), 0.008), 69)
    teardrop_mirrors(m, 0.29, 0.13, 1.11, 0.075, 0.41, [(0.20, 0.99, 0.44), (0.215, 1.035, 0.43), (0.295, 1.088, 0.41)])

    band_w = lambda z, y: 0.185 - 0.065 * min(1.0, max(0.0, (-z - 0.50) / 0.12)) - 0.05 * max(0.0, -z - 0.62)
    m.add(chamfer(profile(WAVE_UNDER, lambda z, y: 0.12), 0.02), TYRE)
    core_w = lambda z, y: band_w(z, y) - 0.035   # the body-colour side panels round a black middle (the rear view)
    m.add(chamfer(profile(WAVE_BAND, band_w, inner=core_w), 0.012), body, mirror_x=True)
    m.add(profile(WAVE_BAND, core_w), TYRE)
    m.add(chamfer(profile(WAVE_SEAT, lambda z, y: 0.14 - 0.05 * min(1.0, max(0.0, (-z - 0.5) / 0.18))), 0.03), 69)
    m.add(profile(WAVE_LAMP, lambda z, y: band_w(z, y) + 0.004), ORANGE)                           # tail lamp
    m.add(profile(WAVE_LAMP_RED, lambda z, y: 0.06), RED)
    m.add(chamfer(profile(WAVE_HUGGER, lambda z, y: 0.07), 0.01), TYRE)
    m.add(plate([(-0.10, 0.60, -0.687), (0.10, 0.60, -0.687), (0.10, 0.485, -0.752), (-0.10, 0.485, -0.752)], 0.006),
          WHITE)                                                                                  # number plate
    for x in (-0.10, 0.10):   # shocks, the spring wider; the swingarm
        m.add(loft([((x, 0.33, -0.43), 0.018, 0.018), ((x, 0.60, -0.375), 0.018, 0.018)], 6), METAL)
        m.add(loft([((x, 0.40, -0.415), 0.028, 0.028), ((x, 0.56, -0.383), 0.028, 0.028)], 6), METAL)
        m.add(loft([((x * 0.85, 0.29, WAVE_REAR_Z), 0.02, 0.02), ((x * 0.85, 0.33, -0.12), 0.025, 0.025)], 5), METAL)
    m.add(loft([((0.19, 0.32, -0.615), 0.03, 0.025), ((0.19, 0.32, -0.60), 0.048, 0.042),
                ((0.19, 0.292, -0.48), 0.052, 0.05), ((0.185, 0.24, -0.25), 0.05, 0.05), ((0.175, 0.225, -0.15), 0.03, 0.025),
                ((0.10, 0.19, 0.0), 0.02, 0.02), ((0.05, 0.24, 0.06), 0.02, 0.02)], 6), METAL)    # muffler, right
    m.add(loft([((0.10, 0.305, 0.14), 0.02, 0.02), ((0.24, 0.305, 0.14), 0.024, 0.024)], 4, ref=(0, 1, 0)), TYRE,
          mirror_x=True)                                                                          # footpegs
    return m.build()


# The Vision as the designer's sheet draws it (side, front, rear and 3/4 views with its cockpit, 2026-11-23), one bike
# with the Vision cockpit: side outlines traced on the sheet's side view at 185 px/m (the real Vision's 14-inch wheels,
# 1.26 m wheelbase), placed so its grips sit in the shared riders' hands; widths read off its front and rear views
# (drawn at 175 px/m). (z, y) in metres, counter-clockwise seen from +X.
VISION_REAR_Z, VISION_FRONT_Z = -0.579, 0.683
VISION_COVER = [(0.216, 0.971), (0.325, 1.071), (0.385, 1.071), (0.42, 1.047), (0.445, 1.03), (0.475, 0.98),
                (0.488, 0.94), (0.485, 0.905), (0.471, 0.898), (0.43, 0.898), (0.226, 0.898), (0.217, 0.907),
                (0.205, 0.937)]
# the headlight round the cover's nose, a little proud of it
VISION_HEADLIGHT = [(0.385, 1.068), (0.42, 1.05), (0.452, 1.022), (0.475, 0.985), (0.49, 0.95), (0.496, 0.925),
                    (0.49, 0.903), (0.45, 0.90), (0.44, 0.915), (0.462, 0.927), (0.46, 0.952), (0.445, 0.985),
                    (0.425, 1.012), (0.40, 1.035), (0.383, 1.05)]
# the apron's sides, from under the neck over the fender and down to the floor
VISION_APRON = [(0.25, 0.86), (0.499, 0.86), (0.54, 0.829), (0.606, 0.766), (0.64, 0.724), (0.66, 0.697),
                (0.667, 0.66), (0.661, 0.614), (0.62, 0.60), (0.575, 0.476), (0.53, 0.45), (0.476, 0.405),
                (0.437, 0.375), (0.43, 0.33), (0.43, 0.228), (0.416, 0.187), (0.395, 0.171), (0.36, 0.16),
                (0.33, 0.16), (0.33, 0.236), (0.366, 0.249), (0.382, 0.278), (0.356, 0.625), (0.378, 0.657),
                (0.42, 0.70), (0.33, 0.72), (0.309, 0.724), (0.263, 0.811)]
# the neck under the cover and the apron's solid front between its sides, over the fender
VISION_APRON_TOP = [(0.226, 0.898), (0.466, 0.898), (0.49, 0.867), (0.54, 0.829), (0.606, 0.766), (0.64, 0.724),
                    (0.66, 0.697), (0.665, 0.65), (0.37, 0.65), (0.33, 0.72), (0.309, 0.724), (0.263, 0.811),
                    (0.248, 0.853)]
VISION_KNEE = [(0.33, 0.72), (0.42, 0.732), (0.474, 0.711), (0.455, 0.694), (0.378, 0.657), (0.36, 0.665)]   # its dark
VISION_INNER = [(0.226, 0.898), (0.248, 0.853), (0.263, 0.811), (0.309, 0.724), (0.328, 0.636), (0.297, 0.525),
                (0.264, 0.41), (0.244, 0.317), (0.228, 0.29), (0.38, 0.27), (0.38, 0.30), (0.36, 0.62), (0.38, 0.66),
                (0.40, 0.70), (0.34, 0.80), (0.30, 0.898)]   # the leg shield's black back
VISION_APRON_LIGHT = [(0.506, 0.787), (0.521, 0.786), (0.529, 0.778), (0.545, 0.772), (0.609, 0.709), (0.614, 0.697),
                      (0.632, 0.68), (0.636, 0.663), (0.633, 0.643), (0.626, 0.643), (0.61, 0.682), (0.548, 0.747),
                      (0.53, 0.759), (0.522, 0.772), (0.503, 0.783)]   # the white streak the side view shows
# the same lights seen from the front: a strip on the apron's front edge
VISION_APRON_LAMP = [(0.574, 0.80), (0.610, 0.766), (0.644, 0.724), (0.664, 0.697), (0.671, 0.66), (0.655, 0.66),
                     (0.648, 0.697), (0.628, 0.724), (0.594, 0.766), (0.558, 0.80)]
VISION_APRON_V = [(0.494, 0.87), (0.544, 0.831), (0.574, 0.80), (0.558, 0.80), (0.528, 0.829), (0.478, 0.867)]
VISION_FENDER = [(0.655, 0.637), (0.663, 0.613), (0.761, 0.575), (0.841, 0.53), (0.87, 0.484), (0.837, 0.479),
                 (0.786, 0.478), (0.748, 0.49), (0.714, 0.509), (0.561, 0.475), (0.62, 0.601)]
VISION_SKIRT = [(-0.125, 0.25), (-0.052, 0.306), (-0.021, 0.29), (0.32, 0.236), (0.345, 0.239), (0.372, 0.256),
                (0.38, 0.27), (0.40, 0.25), (0.414, 0.184), (0.395, 0.171), (0.357, 0.163), (0.097, 0.17),
                (-0.052, 0.18), (-0.098, 0.218)]
# the side panel sweeping from the tail down to the floor
VISION_PANEL = [(-0.813, 0.776), (-0.686, 0.767), (-0.64, 0.757), (-0.606, 0.736), (-0.456, 0.72), (-0.239, 0.663),
                (-0.179, 0.632), (-0.093, 0.53), (-0.095, 0.502), (-0.136, 0.436), (-0.125, 0.395), (-0.052, 0.306),
                (-0.021, 0.29), (0.0, 0.25), (-0.10, 0.23), (-0.236, 0.389), (-0.28, 0.432), (-0.314, 0.443),
                (-0.379, 0.529), (-0.429, 0.559), (-0.536, 0.598), (-0.572, 0.62), (-0.628, 0.675), (-0.703, 0.716),
                (-0.73, 0.69), (-0.766, 0.679), (-0.825, 0.756)]
VISION_TAIL = [(-0.825, 0.776), (-0.70, 0.767), (-0.64, 0.757), (-0.62, 0.70), (-0.70, 0.70), (-0.766, 0.679),
               (-0.825, 0.756)]   # the tail's solid end between the panels
VISION_LAMP_RED = [(-0.829, 0.778), (-0.829, 0.756), (-0.770, 0.677), (-0.760, 0.69), (-0.815, 0.76), (-0.815, 0.778)]
VISION_SIGNAL = [(-0.810, 0.733), (-0.749, 0.726), (-0.737, 0.705), (-0.721, 0.697), (-0.725, 0.68), (-0.769, 0.675)]
VISION_SEAT = [(-0.639, 0.807), (-0.401, 0.787), (-0.232, 0.745), (-0.018, 0.741), (0.011, 0.72), (0.047, 0.672),
               (0.064, 0.634), (0.064, 0.603), (0.059, 0.589), (-0.101, 0.621), (-0.402, 0.737), (-0.547, 0.763),
               (-0.653, 0.797)]
VISION_GRAB = [(-0.82, 0.83), (-0.70, 0.817), (-0.60, 0.812), (-0.525, 0.802), (-0.511, 0.741), (-0.61, 0.741),
               (-0.649, 0.76), (-0.693, 0.782), (-0.817, 0.814)]
VISION_UNDER = [(-0.70, 0.75), (-0.45, 0.735), (-0.17, 0.66), (0.0, 0.66), (0.065, 0.64), (0.068, 0.60), (0.045, 0.565),
                (0.03, 0.50), (0.045, 0.40), (0.06, 0.315), (0.06, 0.24), (-0.05, 0.16), (-0.12, 0.18), (-0.20, 0.16),
                (-0.30, 0.14), (-0.36, 0.15), (-0.42, 0.25), (-0.45, 0.40), (-0.42, 0.53), (-0.50, 0.58),
                (-0.60, 0.62), (-0.68, 0.68)]   # the black body under the seat, the engine and the floor's mat
VISION_HUGGER = [(-0.753, 0.672), (-0.724, 0.664), (-0.68, 0.672), (-0.718, 0.56), (-0.864, 0.366), (-0.925, 0.307),
                 (-0.945, 0.305), (-0.878, 0.407), (-0.806, 0.56), (-0.805, 0.597), (-0.851, 0.607), (-0.852, 0.637),
                 (-0.74, 0.655), (-0.736, 0.661)]


def interp(t, table):
    """Piecewise-linear lookup in [(t, value), ...] sorted by t, held flat past its ends."""
    if t <= table[0][0]:
        return table[0][1]
    for (t0, v0), (t1, v1) in zip(table, table[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return table[-1][1]


def vision_wheel(m, z, r, hub=DARK):
    """The sheet's cast wheel: a hollow tyre, a dark grey rim and five broad spokes to a hub, open between them."""
    m.add(revolve((0, r, z), [(-0.05, r - 0.055), (-0.05, r - 0.025), (-0.036, r - 0.008), (0, r), (0.036, r - 0.008),
                              (0.05, r - 0.025), (0.05, r - 0.055)], 20), TYRE)
    m.add(revolve((0, r, z), [(-0.03, 0.155), (-0.03, r - 0.05), (0.03, r - 0.05), (0.03, 0.155)], 20), 69)
    for k in range(5):   # the sheet's spokes at 20 deg (from forward, up) and every 72 deg on
        m.add(rotate(box((-0.022, r - 0.016, z + 0.05), (0.022, r + 0.016, z + 0.165)), (0, r, z), "X", 72 * k + 52), 69)
    m.add(cylinder_x((0, r, z), 0.07, 0.10, 10), 69)
    m.add(cylinder_x((0, r, z), 0.045, 0.11, 8), hub)


def vision():
    """Honda Vision after the designer's sheet: one bike with the Vision cockpit. A rounded body-colour handlebar
    cover with the headlight round its nose and the dark dash on its back; the neck and the apron with white lights
    on its front corners and a black V between them, open low at the front over the wheel, black behind; a long
    front fender. A black seat on a body-colour side panel sweeping from the tail down into the floor's skirt; the
    red tail lamp and amber signals; a silver grab rail; the black body, engine and rear hugger, the muffler on the
    right and the grey transmission on the left; dark five-spoke cast wheels and silver fork; the cockpit's teardrop
    mirrors on black stalks."""
    m = Model("TrafficVision")
    body = PLASTIC_RED
    chamfer = lambda bm, w: bevel(bm, w, segments=1)   # the traced outlines' edges: one flat chamfer each
    vision_wheel(m, VISION_REAR_Z, 0.26)
    vision_wheel(m, VISION_FRONT_Z, 0.25, METAL)
    m.add(loft([((0.08, 0.25, VISION_FRONT_Z), 0.022, 0.022), ((0.08, 0.50, 0.54), 0.025, 0.025)], 6), METAL,
          mirror_x=True)   # the fork, up into the apron

    def shield_w(z, y):   # the front view: the neck, the apron widest over the fender, narrowing to the floor
        return interp(y, [(0.15, 0.15), (0.18, 0.17), (0.22, 0.19), (0.40, 0.205), (0.50, 0.215), (0.60, 0.22),
                          (0.76, 0.22), (0.80, 0.21), (0.85, 0.195), (0.865, 0.19), (0.875, 0.09)])

    # open at the front low down (the wheel and fork show between the apron's sides), solid over the fender
    m.add(chamfer(profile(VISION_APRON, shield_w, inner=lambda z, y: 0.14), 0.012), body, mirror_x=True)
    m.add(profile(VISION_APRON_TOP, lambda z, y: min(0.145, shield_w(z, y))), body)
    m.add(profile(VISION_KNEE, lambda z, y: shield_w(z, y) + 0.003), TYRE)
    m.add(profile(VISION_INNER, lambda z, y: shield_w(z, y) - 0.015), TYRE)
    m.add(profile(VISION_APRON_LIGHT, lambda z, y: shield_w(z, y) + 0.004, inner=lambda z, y: shield_w(z, y) - 0.02),
          WHITE, mirror_x=True)
    m.add(profile(VISION_APRON_LAMP, lambda z, y: min(0.18, 0.11 + 1.5 * max(0.0, y - 0.66)),
                  inner=lambda z, y: 0.09 + 0.5 * max(0.0, y - 0.67)), WHITE, mirror_x=True)
    m.add(profile(VISION_APRON_V, lambda z, y: 0.03 + 0.04 * min(1.0, max(0.0, (y - 0.80) / 0.06))), TYRE)
    m.add(chamfer(profile(VISION_FENDER, lambda z, y: 0.13 - 0.07 * min(1.0, max(0.0, (y - 0.55) / 0.06))), 0.01),
          body)
    cover_w = lambda z, y: min(0.065 + 3.2 * max(0.0, 0.45 - z),   # its nose no wider than the headlight
                               interp(y, [(0.895, 0.15), (0.91, 0.21), (0.98, 0.225), (1.01, 0.215), (1.03, 0.16),
                                          (1.05, 0.11), (1.07, 0.07), (1.085, 0.02)]))
    m.add(chamfer(profile(VISION_COVER, cover_w), 0.015), body)
    m.add(profile(VISION_HEADLIGHT, lambda z, y: interp(y, [(0.90, 0.07), (1.0, 0.095), (1.03, 0.01)])), WHITE)
    m.add(plate([(-0.08, 1.0, 0.244), (0.08, 1.0, 0.244), (0.06, 1.045, 0.293), (-0.06, 1.045, 0.293)], 0.004),
          TYRE)                                                                          # the dash on the cover's back
    for s in (1, -1):   # grips, the brake levers before them, the black switch housings on the cover's sides
        m.add(loft([((s * 0.20, 0.95, 0.345), 0.021, 0.021), ((s * 0.34, 0.95, 0.345), 0.021, 0.021)], 6,
                   ref=(0, 1, 0)), TYRE)
        m.add(loft([((s * 0.215, 0.945, 0.385), 0.008, 0.008), ((s * 0.29, 0.935, 0.39), 0.008, 0.008)], 4), METAL)
        m.add(box((s * 0.222 - 0.018, 0.925, 0.24), (s * 0.222 + 0.018, 0.995, 0.32), 0.008), TYRE)
    teardrop_mirrors(m, 0.24, 0.18, 1.155, 0.10, 0.31, [(0.20, 1.02, 0.355), (0.215, 1.07, 0.34), (0.255, 1.11, 0.32)])

    band_w = lambda z, y: 0.215 - 0.045 * min(1.0, max(0.0, (-z - 0.55) / 0.28))
    m.add(chamfer(profile(VISION_PANEL, band_w, inner=lambda z, y: band_w(z, y) - 0.045), 0.012), body, mirror_x=True)
    m.add(chamfer(profile(VISION_SKIRT, lambda z, y: 0.19, inner=lambda z, y: 0.15), 0.01), body, mirror_x=True)
    m.add(profile(VISION_TAIL, lambda z, y: band_w(z, y) - 0.01), body)
    m.add(profile(VISION_LAMP_RED, lambda z, y: 0.06 + 0.07 * min(1.0, max(0.0, (y - 0.70) / 0.07))), RED)
    m.add(profile(VISION_SIGNAL, lambda z, y: band_w(z, y) + 0.004, inner=lambda z, y: 0.06), ORANGE, mirror_x=True)
    m.add(chamfer(profile(VISION_UNDER, lambda z, y: 0.16), 0.02), TYRE)
    m.add(box((-0.16, 0.24, -0.05), (0.16, 0.285, 0.36)), TYRE)                           # the floor's mat
    seat_w = lambda z, y: 0.165 - 0.05 * min(1.0, max(0.0, (-z - 0.40) / 0.25))
    m.add(chamfer(profile(VISION_SEAT, seat_w), 0.03), TYRE)
    m.add(profile(VISION_GRAB, lambda z, y: 0.155, inner=lambda z, y: 0.12), METAL, mirror_x=True)
    m.add(loft([(p, 0.015, 0.02) for p in ((-0.16, 0.785, -0.74), (-0.12, 0.825, -0.79), (0.0, 0.845, -0.81),
                                            (0.12, 0.825, -0.79), (0.16, 0.785, -0.74))], 5, ref=(0, 0, 1)), METAL)
    m.add(chamfer(profile(VISION_HUGGER, lambda z, y: 0.06 + 0.10 * min(1.0, max(0.0, (y - 0.40) / 0.26))), 0.01),
          TYRE)
    m.add(box((-0.05, 0.575, -0.815), (0.05, 0.605, -0.807)), RED)                        # the hugger's reflector
    m.add(loft([((0.10, 0.45, -0.53), 0.02, 0.02), ((0.10, 0.62, -0.50), 0.02, 0.02)], 6), TYRE)   # shock
    m.add(loft([((0.12, 0.22, -0.25), 0.04, 0.04), ((0.155, 0.27, -0.35), 0.05, 0.06), ((0.17, 0.33, -0.68), 0.055, 0.07),
                ((0.17, 0.34, -0.72), 0.04, 0.05)], 8), 69)                                 # muffler, right
    m.add(box((-0.20, 0.16, -0.62), (-0.08, 0.34, -0.15), 0.02), 63)                     # transmission, left
    return m.build()


CUB_NAVY, CUB_CREAM, CUB_STALK, CUB_HOUSING = 48, 59, 56, 67   # the player's Cub cockpit swatches: one bike

# The Cub as the designer's sheet draws it (side, front, rear and 3/4 views with its cockpit, 2026-11-23), one bike
# with the Cub cockpit: side outlines read off the sheet's side view at 176 px/m (the real Cub's 17-inch wheels,
# 1.22 m wheelbase), placed so its grips sit in the shared riders' hands; widths off its front and rear views, drawn
# at the same scale. (z, y) in metres, counter-clockwise seen from +X.
CUB_REAR_Z, CUB_FRONT_Z, CUB_R = -0.442, 0.777, 0.269
CUB_COVER = [(0.322, 0.94), (0.30, 0.995), (0.34, 1.02), (0.45, 1.035), (0.46, 1.035), (0.46, 0.94)]   # its wide back
CUB_COVER_FRONT = [(0.44, 0.94), (0.44, 1.035), (0.52, 1.035), (0.53, 0.99), (0.53, 0.94)]
CUB_COVER_TOP = [(0.36, 1.03), (0.52, 1.03), (0.515, 1.045), (0.45, 1.052), (0.38, 1.043)]
CUB_NECK = [(0.355, 0.855), (0.42, 0.872), (0.50, 0.90), (0.515, 0.945), (0.325, 0.945)]
# the cream leg shield in flat faces: its top falling away to the sides, the solid upper part narrowing upward, then
# the two halves round the wheel
CUB_SHIELD_TOP = [(0.359, 0.84), (0.5225, 0.84), (0.495, 0.88), (0.355, 0.85)]
CUB_SHIELD = [(0.359, 0.84), (0.5225, 0.84), (0.55, 0.80), (0.585, 0.72), (0.565, 0.66), (0.35, 0.66), (0.375, 0.70),
              (0.385, 0.725), (0.38, 0.785)]
CUB_SHIELD_MID = [(0.565, 0.66), (0.555, 0.63), (0.54, 0.59), (0.507, 0.497), (0.47, 0.402), (0.427, 0.32),
                  (0.253, 0.32), (0.25, 0.36), (0.17, 0.36), (0.17, 0.515), (0.19, 0.545), (0.28, 0.60), (0.35, 0.66)]
CUB_SHIELD_LOW = [(0.427, 0.32), (0.42, 0.307), (0.37, 0.213), (0.345, 0.17), (0.32, 0.155), (0.30, 0.16), (0.27, 0.20),
                  (0.255, 0.30), (0.253, 0.32)]
CUB_EMBLEM = [(0.29, 0.44), (0.33, 0.47), (0.375, 0.475), (0.378, 0.45), (0.35, 0.415), (0.31, 0.415)]
CUB_SPINE = [(0.45, 0.67), (0.60, 0.67), (0.565, 0.50), (0.515, 0.40), (0.49, 0.307), (0.45, 0.213), (0.44, 0.17),
             (0.42, 0.22), (0.44, 0.40), (0.46, 0.55)]   # body colour between the shield's halves, beside the wheel
CUB_FENDER = [(0.58, 0.66), (0.62, 0.625), (0.70, 0.632), (0.80, 0.632), (0.88, 0.615), (0.95, 0.575), (0.965, 0.553),
              (0.93, 0.56), (0.85, 0.575), (0.76, 0.565), (0.68, 0.55), (0.62, 0.56)]
# the body under the seat and arched over the rear wheel, the frame under the step-through, the mudguard's tail
CUB_BODY = [(-0.68, 0.655), (0.07, 0.655), (0.065, 0.62), (0.06, 0.57), (0.07, 0.53), (0.05, 0.40), (-0.06, 0.36),
            (-0.17, 0.33), (-0.188, 0.387), (-0.262, 0.483), (-0.37, 0.539), (-0.491, 0.545), (-0.603, 0.498),
            (-0.684, 0.409), (-0.70, 0.50), (-0.70, 0.57)]
CUB_FRAME = [(0.0, 0.36), (0.17, 0.36), (0.17, 0.515), (0.12, 0.51), (0.07, 0.53), (0.03, 0.45)]
CUB_GUARD = [(-0.62, 0.50), (-0.70, 0.57), (-0.73, 0.555), (-0.76, 0.48), (-0.78, 0.39), (-0.79, 0.31), (-0.712, 0.341),
             (-0.684, 0.409), (-0.64, 0.47)]
CUB_SIDE_COVER = [(-0.208, 0.527), (-0.10, 0.51), (0.0, 0.48), (0.029, 0.44), (0.019, 0.394), (-0.19, 0.38),
                  (-0.222, 0.44)]
CUB_SEAT = [(-0.265, 0.68), (-0.255, 0.785), (-0.24, 0.792), (0.05, 0.778), (0.095, 0.72), (0.09, 0.69), (0.07, 0.655),
            (-0.25, 0.655)]
CUB_SWINGARM = [(-0.52, 0.30), (-0.48, 0.37), (-0.40, 0.38), (-0.30, 0.36), (-0.10, 0.335), (-0.10, 0.28), (-0.52, 0.27)]


def cub_wheel(m, z, hub_r):
    """The sheet's Cub wheel: a hollow tyre and a thin silver rim round a big silver drum hub, open between them
    (the sheet draws no spokes)."""
    r = CUB_R
    m.add(revolve((0, r, z), [(-0.042, r - 0.06), (-0.042, r - 0.025), (-0.03, r - 0.006), (0, r), (0.03, r - 0.006),
                              (0.042, r - 0.025), (0.042, r - 0.06)], 20), TYRE)
    m.add(revolve((0, r, z), [(-0.022, r - 0.08), (-0.022, r - 0.06), (0.022, r - 0.06), (0.022, r - 0.08)], 20), METAL)
    m.add(cylinder_x((0, r, z), hub_r, 0.10, 12, chamfer=0.012), METAL)


def cub(parked=False):
    """Honda Super Cub after the designer's sheet: one bike with the Cub cockpit. A body-colour handlebar cover with
    the round headlight in a silver ring and round orange signals, grey switch housings, round black mirrors (pale
    glass toward the rider) on silver stalks; the cream leg shield with its grey badges, body colour between its
    halves and over the fork, a long front fender; a dark seat over a silver rack, a cream side cover, the red tail
    lamp between round orange signals, the plate; silver engine, muffler, shocks and drum hubs, open wheels. `parked`
    (the menu's and the street's TrafficCubParked) puts the centre stand down, as the sheet draws it."""
    m = Model("TrafficCubParked" if parked else "TrafficCub")
    body = CUB_NAVY
    chamfer = lambda bm, w: bevel(bm, w, segments=1)
    cub_wheel(m, CUB_REAR_Z, 0.075)
    cub_wheel(m, CUB_FRONT_Z, 0.08)
    m.add(loft([((0.075, CUB_R, CUB_FRONT_Z), 0.02, 0.02), ((0.075, 0.46, 0.67), 0.02, 0.02)], 6), METAL,
          mirror_x=True)                                                                  # fork
    m.add(loft([((0.075, 0.43, 0.675), 0.028, 0.028), ((0.075, 0.68, 0.60), 0.028, 0.028)], 6), body, mirror_x=True)
    m.add(chamfer(profile(CUB_FENDER, lambda z, y: 0.10), 0.01), body)

    m.add(chamfer(profile(CUB_SHIELD_TOP, lambda z, y: 0.156 - 2.6 * (y - 0.84)), 0.01), CUB_CREAM)
    m.add(chamfer(profile(CUB_SHIELD, lambda z, y: 0.215 - 0.33 * (y - 0.66)), 0.012), CUB_CREAM)
    m.add(chamfer(profile(CUB_SHIELD_MID, lambda z, y: 0.217, inner=lambda z, y: 0.115), 0.012), CUB_CREAM,
          mirror_x=True)
    low_w = lambda z, y: 0.217 - 0.4 * (0.32 - y)
    m.add(chamfer(profile(CUB_SHIELD_LOW, low_w, inner=lambda z, y: 0.115), 0.01), CUB_CREAM, mirror_x=True)
    m.add(profile(CUB_EMBLEM, lambda z, y: 0.22, inner=lambda z, y: 0.21), DARK, mirror_x=True)
    m.add(plate([(-0.04, 0.83, 0.532), (0.04, 0.83, 0.532), (0.04, 0.77, 0.568), (-0.04, 0.77, 0.568)], 0.004),
          METAL)                                                                          # the badge on its front
    m.add(profile(CUB_SPINE, lambda z, y: 0.065), body)

    m.add(chamfer(profile(CUB_COVER, lambda z, y: 0.22), 0.015), body)
    m.add(chamfer(profile(CUB_COVER_FRONT, lambda z, y: 0.13), 0.012), body)
    m.add(chamfer(profile(CUB_COVER_TOP, lambda z, y: 0.07), 0.01), body)
    m.add(profile(CUB_NECK, lambda z, y: 0.05), body)
    m.add(loft([((0, 0.986, 0.50), 0.0625, 0.0625), ((0, 0.986, 0.527), 0.0625, 0.0625)], 12), METAL)
    m.add(loft([((0, 0.986, 0.50), 0.05, 0.05), ((0, 0.986, 0.538), 0.05, 0.05)], 12), WHITE)   # headlight
    m.add(ellipsoid((0.16, 0.99, 0.465), (0.026, 0.026, 0.03), 8, 4), ORANGE, mirror_x=True)          # signals
    m.add(box((0.215, 0.955, 0.30), (0.25, 1.005, 0.36), 0.006), CUB_HOUSING, mirror_x=True)          # switches
    for s in (1, -1):   # grips; round mirrors on silver stalks, their tops leaning back
        m.add(loft([((s * 0.25, 0.98, 0.33), 0.02, 0.02), ((s * 0.355, 0.98, 0.33), 0.02, 0.02)], 6,
                   ref=(0, 1, 0)), TYRE)
        m.add(loft([((s * 0.20, 0.99, 0.40), 0.007, 0.007), ((s * 0.21, 1.06, 0.395), 0.007, 0.007),
                    ((s * 0.29, 1.125, 0.37), 0.007, 0.007), ((s * 0.31, 1.135, 0.365), 0.007, 0.007)], 4), CUB_STALK)
        centre = (s * 0.335, 1.165, 0.36)
        for (z0, z1), r, colour in (((0.37, 0.35), 0.057, TYRE), ((0.35, 0.347), 0.05, WHITE)):
            head = loft([((centre[0], centre[1], z0), r, r), ((centre[0], centre[1], z1), r, r)], 12)
            m.add(rotate(head, centre, "X", -12), colour)

    body_w = lambda z, y: 0.15 + 0.03 * z
    m.add(chamfer(profile(CUB_BODY, body_w), 0.015), body)
    m.add(chamfer(profile(CUB_FRAME, lambda z, y: 0.08), 0.01), body)
    m.add(chamfer(profile(CUB_GUARD, lambda z, y: 0.07), 0.008), body)
    m.add(chamfer(profile(CUB_SIDE_COVER, lambda z, y: body_w(z, y) + 0.008, inner=lambda z, y: body_w(z, y) - 0.01),
                  0.008), CUB_CREAM, mirror_x=True)
    m.add(chamfer(profile(CUB_SEAT, lambda z, y: 0.135 + 0.02 * z), 0.025), DARK)
    m.add(profile(CUB_SWINGARM, lambda z, y: 0.09), DARK)
    rack = [(0.13, 0.69, -0.29), (0.13, 0.75, -0.29), (0.09, 0.768, -0.29), (-0.09, 0.768, -0.29), (-0.13, 0.75, -0.29),
            (-0.13, 0.69, -0.29)]
    m.add(loft([(p, 0.009, 0.009) for p in rack], 4), METAL)                              # the rack's front loop
    m.add(profile([(-0.68, 0.65), (-0.30, 0.65), (-0.30, 0.69), (-0.66, 0.69)], lambda z, y: 0.11), DARK)   # under it
    for x in (-0.13, 0.13):
        m.add(loft([((x, 0.705, -0.29), 0.009, 0.009), ((x, 0.705, -0.72), 0.009, 0.009)], 4), METAL)
        m.add(loft([((x * 0.92, 0.655, -0.62), 0.008, 0.008), ((x, 0.705, -0.62), 0.008, 0.008)], 4), METAL)
    for z in (-0.42, -0.57, -0.72):
        m.add(box((-0.13, 0.698, z - 0.008), (0.13, 0.712, z + 0.008)), METAL)
    m.add(box((-0.07, 0.565, -0.75), (0.07, 0.665, -0.68), 0.01), DARK)                   # the tail lamp's housing
    m.add(loft([((0, 0.608, -0.75), 0.065, 0.065), ((0, 0.608, -0.80), 0.06, 0.06)], 8, phase=math.pi / 8), RED)
    m.add(ellipsoid((0.131, 0.585, -0.735), (0.03, 0.03, 0.03), 8, 4), ORANGE, mirror_x=True)          # signals
    m.add(loft([((0.06, 0.585, -0.72), 0.006, 0.006), ((0.105, 0.585, -0.73), 0.006, 0.006)], 4), DARK, mirror_x=True)
    m.add(plate([(-0.105, 0.517, -0.745), (0.105, 0.517, -0.745), (0.105, 0.40, -0.775), (-0.105, 0.40, -0.775)],
                0.006), WHITE)                                                            # the plate
    m.add(loft([((0.10, 0.30, -0.415), 0.016, 0.016), ((0.10, 0.48, -0.375), 0.016, 0.016),
                ((0.10, 0.49, -0.373), 0.024, 0.024), ((0.10, 0.68, -0.335), 0.024, 0.024)], 6), METAL,
          mirror_x=True)                                                                  # shocks
    m.add(box((-0.13, 0.16, -0.12), (0.13, 0.37, 0.25), 0.04), METAL)                     # engine
    m.add(loft([((0.05, 0.25, 0.27), 0.02, 0.02), ((0.08, 0.17, 0.22), 0.02, 0.02), ((0.13, 0.17, 0.10), 0.022, 0.022),
                ((0.16, 0.198, 0.0), 0.024, 0.024), ((0.16, 0.229, -0.284), 0.029, 0.029),
                ((0.16, 0.252, -0.62), 0.033, 0.033), ((0.16, 0.255, -0.66), 0.02, 0.02)], 8), 50)   # muffler, right
    m.add(loft([((0.10, 0.235, 0.08), 0.016, 0.016), ((0.25, 0.24, 0.08), 0.016, 0.016)], 6, ref=(0, 1, 0)), TYRE,
          mirror_x=True)                                                                  # footpegs
    for s in (1, -1):   # the centre stand: down on its feet, or folded up under the swingarm
        foot = (s * 0.15, 0.012, -0.06) if parked else (s * 0.09, 0.17, -0.28)
        m.add(loft([((s * 0.07, 0.19, -0.03), 0.012, 0.012), (foot, 0.012, 0.012)], 4), TYRE)
        if parked:
            m.add(box((s * 0.12, 0.0, -0.13), (s * 0.17, 0.02, -0.05)), TYRE)
    return m.build()


# ---------------------------------------------------------------- the rider

# real size, the reference's proportions (2026-11-22): its riders sit shorter on the bike than a tall man, so the
# helmet top is 1.70 m (0.82 m over the seat, an average adult leaning forward), shoulders 1.37 m
SHOULDER, ELBOW, WRIST = (0.20, 1.30, -0.25), (0.27, 1.14, -0.03), (0.30, 1.08, 0.28)
HIP, KNEE, ANKLE = (0.10, 0.93, -0.36), (0.165, 0.87, 0.09), (0.15, 0.43, 0.14)
HEAD = (0.0, 1.50, -0.12)
RIDER_DROP = 0.10   # the joints above were set on a 0.885 m seat; the riders sit on SEAT_TOP


def add_legs_head_hands(m, helmet):
    m.add(loft([(HIP, 0.09, 0.085), (KNEE, 0.065, 0.065), (ANKLE, 0.048, 0.048)], 6), NAVY, mirror_x=True)   # jeans
    m.add(rotate(box((0.11, 0.35, 0.06), (0.19, 0.42, 0.27), 0.015), (0.15, 0.38, 0.16), "Y", 6), BROWN,
          mirror_x=True)
    m.add(rotate(box((0.27, 1.04, 0.29), (0.34, 1.11, 0.39), 0.015), (0.3, 1.07, 0.34), "Y", -8), SKIN,
          mirror_x=True)
    m.add(loft([((0, 1.35, -0.22), 0.055, 0.05), ((0, 1.44, -0.16), 0.05, 0.045)], 6), SKIN)       # neck
    m.add(ellipsoid(HEAD, (0.105, 0.12, 0.115), 8, 5), SKIN)
    if helmet is not None:
        add_helmet(m, helmet)


def add_helmet(m, colour):
    """Half-face Vietnamese helmet: a dome and a short visor brim at the front."""
    x, y, z = HEAD
    m.add(loft([((x, y + 0.03, z), 0.135, 0.15), ((x, y + 0.10, z), 0.13, 0.145), ((x, y + 0.155, z), 0.10, 0.11),
                ((x, y + 0.19, z), 0.05, 0.055), ((x, y + 0.20, z), 0.0, 0.0)], 10, ref=(1, 0, 0)), colour)
    brim = [(-0.11, z + 0.09), (-0.06, z + 0.17), (0.0, z + 0.19), (0.06, z + 0.17), (0.11, z + 0.09),
            (0.0, z + 0.10)]
    m.add(rotate(slab_y(brim, y + 0.06, y + 0.075, 0.004), (0, y + 0.07, z + 0.1), "X", 12), colour)
    m.add(loft([((0, y + 0.035, z), 0.137, 0.152), ((0, y + 0.055, z), 0.137, 0.152)], 10, ref=(1, 0, 0)), DARK)


def rider(helmet=WHITE, shirt=RED):   # the reference view: white helmet, red jacket
    m = Model("TrafficRider")
    # Torso leaning forward, wider at the chest, flat front to back.
    m.add(loft([((0, 0.87, -0.42), 0.16, 0.12), ((0, 1.01, -0.38), 0.15, 0.115), ((0, 1.20, -0.31), 0.20, 0.13),
                ((0, 1.32, -0.27), 0.20, 0.12), ((0, 1.39, -0.24), 0.11, 0.075)], 8, ref=(1, 0, 0),
               phase=math.pi / 8), shirt)
    m.add(loft([(SHOULDER, 0.07, 0.07), (ELBOW, 0.056, 0.056), (WRIST, 0.045, 0.045)], 6), shirt, mirror_x=True)
    add_legs_head_hands(m, helmet)
    translate(m.bm, (0, -RIDER_DROP, 0))
    return m.build()


# ---------------------------------------------------------------- the raincoat jacket (the reference view, 2026-11-22)

def raincoat_rider(name, colour, helmet):
    """A fitted, hooded raincoat jacket as the reference's riders wear: roomier than the shirt, its hem flared over
    the seat, the hood down at the back of the neck, sleeves to the wrists with a darker cuff."""
    m = Model(name)
    m.add(loft([((0, 0.84, -0.46), 0.20, 0.16), ((0, 0.92, -0.42), 0.185, 0.14), ((0, 1.02, -0.38), 0.17, 0.13),
                ((0, 1.20, -0.31), 0.215, 0.145), ((0, 1.32, -0.27), 0.215, 0.135), ((0, 1.38, -0.245), 0.15, 0.10),
                ((0, 1.41, -0.235), 0.075, 0.06)], 10, ref=(1, 0, 0), phase=math.pi / 10), colour)
    m.add(ellipsoid((0, 1.38, -0.34), (0.13, 0.07, 0.075), 10, 5), colour)                  # the hood, down
    m.add(loft([(SHOULDER, 0.08, 0.08), (ELBOW, 0.064, 0.064), (WRIST, 0.054, 0.054)], 8), colour, mirror_x=True)
    cuff = [Vector(WRIST) + (Vector(WRIST) - Vector(ELBOW)).normalized() * d for d in (-0.035, 0.0)]
    m.add(loft([(tuple(cuff[0]), 0.056, 0.056), (tuple(cuff[1]), 0.056, 0.056)], 8), NAVY, mirror_x=True)
    add_legs_head_hands(m, helmet)
    m.add(ellipsoid((0, HEAD[1] - 0.035, HEAD[2] + 0.05), (0.095, 0.05, 0.07), 8, 4), WHITE)   # a cloth face mask
    translate(m.bm, (0, -RIDER_DROP, 0))
    return m.build()


BIKES = ["TrafficDream", "TrafficWave", "TrafficVision", "TrafficCub"]


def models():
    # the reference's riders: red jacket and white helmet (dry), blue with a blue helmet, yellow with a red one
    return [dream(), wave(), vision(), cub(), cub(parked=True), rider(), raincoat_rider("TrafficRiderRaincoatBlue", COAT_BLUE, BLUE),
            raincoat_rider("TrafficRiderRaincoatYellow", COAT_YELLOW, RED),
            raincoat_rider("TrafficRiderRaincoatGreen", GREEN, GREEN)]   # the uniform's helmet matches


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


def preview(objs, out_dir):
    """Preview only (after export and save): palette material, ground, sun, three views per rider."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    for obj in objs.values():
        obj.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=30)
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("Ground")
    gmat.diffuse_color = (0.08, 0.08, 0.09, 1)
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.08, 0.09, 1)
    ground.data.materials.append(gmat)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 45
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 700
    scene.view_settings.view_transform = "Standard"
    target = Vector(to_blender((0, 0.75, 0)))
    views = {"rear34": (2.2, 1.8, -3.6), "side": (4.3, 1.0, 0.0), "front34": (-2.4, 1.7, 3.3),
             "side34": (3.4, 1.2, 2.0)}
    riders = ["TrafficRider", "TrafficRiderRaincoatBlue", "TrafficRiderRaincoatYellow", "TrafficRiderRaincoatGreen"]
    shots = []
    for i, bike in enumerate(BIKES):
        coat = riders[1 + i % 3]
        shots += [(bike, riders[0], v) for v in ("rear34", "side", "front34")]
        shots += [(bike, coat, v) for v in ("rear34", "front34")]
        shots.append((bike, None, "side34"))   # the bike alone, from the exhaust side
    for bike, rider_name, view in shots:
        for name in objs:
            objs[name].hide_render = name not in (bike, rider_name)
        cam.location = to_blender(views[view])
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{bike}_{rider_name}_{view}.png")
        bpy.ops.render.render(write_still=True)
    # the four side by side, near and from 30 m behind-left (at the game's 70 deg view, as traffic is seen)
    for i, name in enumerate(BIKES):
        objs[name].location = to_blender(((i - 1.5) * 1.3, 0, (i - 1.5) * 0.5))
    for name in objs:
        objs[name].hide_render = name not in BIKES
    for shot, eye, look_at, lens in (("lineup", (5.2, 2.0, 4.4), (0, 0.55, 0), 30),
                                     ("lineup30m", (8.0, 1.3, -29.0), (0, 0.6, 0), 24)):
        cam.data.lens = lens
        cam.location = to_blender(eye)
        aim = Vector(to_blender(look_at))
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{shot}.png")
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = {}
    report = []
    for obj in models():
        export(obj)
        objs[obj.name] = obj
        report.append(f"{obj.name}: {len(obj.data.polygons)} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("TRAFFIC " + " | ".join(report))
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


if __name__ == "__main__":   # build_traffic_cars.py imports the kit above
    main()
