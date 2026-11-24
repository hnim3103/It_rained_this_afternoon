"""Builds the office boss (a segmented, poseable man) and the office entrance, and exports one FBX per mesh.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Characters/build_boss_office.py [-- --preview <png dir>]

Writes RawAssets/Characters/BossOffice.blend, RawAssets/Characters/boss_joints.json and
Assets/Art/Models/Characters/<Name>.fbx. The boss is eleven parts (Boss<Part>), each with its origin at the joint it
rotates about, so code can pose him by rotating parts (no rig); boss_joints.json gives every joint and its parent.
At rest he stands on y 0 facing Unity +Z, arms hanging. OfficeEntrance has its pivot at the bottom centre of the
door's outer face, facing +Z, with a small lobby behind the doors (z 0 to -5) for the arrival shot that looks
out from inside; OfficeEntranceSign is the blank board (UVs 0..1, origin at its centre) the game writes
the company name on. Same conventions as RawAssets/Traffic/build_traffic_bikes.py: Unity coordinates (metres, Y up)
converted by to_blender(), no materials, each face's UVs point at one swatch of Assets/Art/Textures/Palette.png.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Characters")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Characters", "BossOffice.blend")
JOINTS_PATH = os.path.join(ROOT, "RawAssets", "Characters", "boss_joints.json")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, BLUE_GREY, CONCRETE, GLASS, METAL, GOLD, BLUE = 0, 4, 5, 6, 7, 9, 10
RED, BROWN, DARK, WHITE, TILE, LEAF, LEAF_DARK, BLACK, NAVY, SKIN = 8, 15, 16, 18, 20, 21, 22, 23, 28, 31


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- primitives (as in build_traffic_bikes.py)

def bevel(bm, width, min_angle=35.0):
    """Chamfers the hard edges (faces meeting at more than min_angle degrees) with one segment."""
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0)) > min_angle]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET", segments=1, profile=0.5,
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


def profile(poly_zy, halfw, bevel_w=0.0):
    """A side profile (Z, Y points) extruded across X; halfw(z, y) gives the half-width at each point."""
    bm = bmesh.new()
    right = [bm.verts.new((halfw(z, y), y, z)) for z, y in poly_zy]
    left = [bm.verts.new((-halfw(z, y), y, z)) for z, y in poly_zy]
    n = len(poly_zy)
    bm.faces.new(right)
    bm.faces.new(list(reversed(left)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((right[i], left[i], left[j], right[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bevel_w) if bevel_w else bm


def loft(rings, sides, ref=(1, 0, 0), phase=0.0, caps=True):
    """A tube through rings of (centre, radius_u, radius_w); u follows `ref`, w completes the frame."""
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
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def ellipsoid(centre, radii, segments, rings):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0], v.co.z * radii[1], v.co.y * radii[2])) + Vector(centre)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rotate(bm, pivot, axis, degrees):
    bmesh.ops.rotate(bm, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, axis), verts=bm.verts)
    return bm


def move(bm, offset):
    bmesh.ops.translate(bm, vec=Vector(offset), verts=bm.verts)
    return bm


def lerp(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def open_to(bm, normal):
    """bm without its faces turned toward normal: a box's back against a zero-thickness wall, 2 mm behind the wall's
    outside face and seen through it from the street (it needed up to 30 mm of depth to stay behind it)."""
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(Vector(normal)) > 0.99], context="FACES_ONLY")
    return bm


def quad(pts, normal):
    """One flat face (Unity points) turned to face `normal`: interior walls, floors and ceilings seen from inside."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(Vector(normal)) < 0:
        f.normal_flip()
    return bm


# ---------------------------------------------------------------- mesh assembly

class Model:
    """Collects single-colour parts into one mesh (authored in world rest-pose coordinates); build() moves the
    origin to `origin` (the part's joint)."""

    def __init__(self, name, origin=(0, 0, 0)):
        self.name = name
        self.origin = Vector(origin)
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("swatch")
        self.plain_uv = False
        self.eye = None   # the boss's parts are posed at run time: any face can turn up or down

    def add(self, part, colour):
        vmap = {v: self.bm.verts.new(v.co.copy()) for v in part.verts}
        for f in part.faces:
            self.bm.faces.new([vmap[v] for v in f.verts])[self.col] = colour
        part.free()

    def build(self):
        bm = self.bm
        coplanar.resolve(bm, self.col, 1, self.eye)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        uv_layer = bm.loops.layers.uv.new("UVMap")
        if self.plain_uv:   # the sign: UVs 0..1 across its face, u increasing to the viewer's right (Unity -X)
            xs = [v.co.x for v in bm.verts]
            ys = [v.co.y for v in bm.verts]
            for f in bm.faces:
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = ((max(xs) - co.x) / (max(xs) - min(xs)), (co.y - min(ys)) / (max(ys) - min(ys)))
        for v in bm.verts:
            v.co = to_blender(v.co - self.origin)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)   # to_blender() mirrors, which turns faces inside out
        for f in bm.faces:
            f.smooth = False
            if not self.plain_uv:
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


# ---------------------------------------------------------------- the boss: joints (Unity, rest pose)

PELVIS = (0.0, 0.95, 0.0)
WAIST = (0.0, 1.03, 0.0)
NECK = (0.0, 1.455, -0.01)


def side_joints(s):
    """Joints of one side; s = -1 for the boss's left (Unity -X), +1 for his right."""
    return {"shoulder": (s * 0.215, 1.405, -0.015), "elbow": (s * 0.262, 1.14, -0.025),
            "wrist": (s * 0.283, 0.90, 0.005), "hip": (s * 0.098, 0.88, 0.0),
            "knee": (s * 0.105, 0.49, 0.012), "ankle": (s * 0.103, 0.095, 0.0)}


JOINTS = {"BossHips": (PELVIS, None), "BossTorso": (WAIST, "BossHips"), "BossHead": (NECK, "BossTorso")}
for _side, _s in (("L", -1), ("R", 1)):
    _j = side_joints(_s)
    JOINTS[f"BossUpperArm{_side}"] = (_j["shoulder"], "BossTorso")
    JOINTS[f"BossForearm{_side}"] = (_j["elbow"], f"BossUpperArm{_side}")
    JOINTS[f"BossThigh{_side}"] = (_j["hip"], "BossHips")
    JOINTS[f"BossShin{_side}"] = (_j["knee"], f"BossThigh{_side}")


def hips():
    m = Model("BossHips", PELVIS)
    # Trouser seat: wide at the belt, a slight belly in front, closing at the crotch.
    m.add(loft([((0, 0.79, 0.0), 0.06, 0.05), ((0, 0.83, 0.0), 0.17, 0.12), ((0, 0.92, 0.012), 0.19, 0.142),
                ((0, 0.985, 0.022), 0.194, 0.155), ((0, 1.0, 0.022), 0.19, 0.15)], 10, phase=math.pi / 10), DARK)
    m.add(loft([((0, 0.962, 0.026), 0.204, 0.17), ((0, 1.002, 0.026), 0.204, 0.17)], 10, phase=math.pi / 10), BLACK)
    m.add(box((-0.033, 0.966, 0.18), (0.033, 0.998, 0.2), 0.006), GOLD)                        # belt buckle
    return m.build()


def torso():
    m = Model("BossTorso", WAIST)
    # Shirt: tucked in at the belt, round belly, broad chest, sloping shoulders, collar at the neck.
    rings = [((0, 0.975, 0.022), 0.185, 0.145), ((0, 1.005, 0.025), 0.19, 0.152), ((0, 1.08, 0.048), 0.206, 0.178),
             ((0, 1.19, 0.04), 0.207, 0.168),
             ((0, 1.31, 0.01), 0.212, 0.14), ((0, 1.40, -0.01), 0.20, 0.115), ((0, 1.455, -0.01), 0.10, 0.075),
             ((0, 1.47, -0.01), 0.07, 0.06)]
    m.add(loft(rings, 10, phase=math.pi / 10), WHITE)
    front = [(y, c[2] + rw * math.cos(math.pi / 10)) for c, _, rw in rings for y in (c[1],)]

    def front_z(y):
        for (y0, z0), (y1, z1) in zip(front, front[1:]):
            if y0 <= y <= y1:
                return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
        return front[-1][1]

    # Tie: a strip lying on the shirt front from the knot down over the belly to a point.
    ys = [1.41, 1.36, 1.28, 1.20, 1.13, 1.10, 1.075]
    widths = [0.022, 0.028, 0.034, 0.040, 0.044, 0.044, 0.0]
    outer = [(front_z(y) + 0.012, y) for y in ys]
    inner = [(front_z(y) - 0.004, y) for y in reversed(ys)]
    wmap = {y: w for y, w in zip(ys, widths)}
    m.add(profile(outer + inner, lambda z, y: max(wmap[y], 0.004)), NAVY)
    m.add(profile([(front_z(1.43) + 0.02, 1.452), (front_z(1.43) + 0.024, 1.405), (front_z(1.43) - 0.02, 1.405),
                   (front_z(1.43) - 0.02, 1.452)], lambda z, y: 0.016 + 0.012 * (y - 1.405) / 0.047), NAVY)  # knot
    # Collar points either side of the knot.
    for s in (-1, 1):
        collar = profile([(0.0, 1.475), (front_z(1.44) + 0.02, 1.435), (front_z(1.42) + 0.012, 1.395),
                          (-0.01, 1.43)], lambda z, y: 0.022)
        m.add(rotate(move(collar, (s * 0.05, 0, 0)), (s * 0.05, 1.44, 0.05), "Y", s * 25), WHITE)
    # Breast pocket with a blue pen on his left chest.
    m.add(box((-0.15, 1.24, front_z(1.28) - 0.06), (-0.075, 1.32, front_z(1.28) - 0.015)), WHITE)
    m.add(box((-0.10, 1.29, front_z(1.30) - 0.045), (-0.088, 1.345, front_z(1.30) - 0.028)), BLUE)
    return m.build()


def head():
    m = Model("BossHead", NECK)
    m.add(loft([((0, 1.42, -0.01), 0.058, 0.056), ((0, 1.52, 0.0), 0.054, 0.052)], 7), SKIN)    # neck
    # Head: a full round face with a soft jaw (stylised, slightly big).
    m.add(loft([((0, 1.495, 0.04), 0.045, 0.035), ((0, 1.515, 0.025), 0.092, 0.092),
                ((0, 1.58, 0.012), 0.112, 0.112), ((0, 1.645, 0.005), 0.112, 0.113),
                ((0, 1.70, -0.005), 0.086, 0.094), ((0, 1.722, -0.005), 0.0, 0.0)], 10, phase=math.pi / 10), SKIN)
    for s in (-1, 1):
        m.add(ellipsoid((s * 0.112, 1.60, -0.005), (0.018, 0.032, 0.024), 6, 4), SKIN)         # ears
    m.add(profile([(0.11, 1.615), (0.148, 1.575), (0.142, 1.56), (0.11, 1.555)],
                  lambda z, y: 0.012 + 0.012 * (1.61 - y) / 0.055), SKIN)                    # nose
    # Hair: a black cap, short at the back and sides, raised on his right of a side part over his left eye.
    hair = loft([((0, 1.585, -0.02), 0.118, 0.118), ((0, 1.665, -0.004), 0.121, 0.125),
                 ((0, 1.718, -0.01), 0.095, 0.108), ((0, 1.748, -0.012), 0.045, 0.055),
                 ((0, 1.752, -0.012), 0.0, 0.0)], 10, phase=math.pi / 10)
    for v in hair.verts:
        x, y, z = v.co
        if y < 1.6 and z > -0.03:              # hairline: sideburns at the ears, a fringe swept down to his right
            front = min(1.0, (z + 0.03) / 0.1)
            sweep = max(0.0, min(1.0, (x + 0.06) / 0.16))
            v.co.y = 1.6 + front * (0.095 - 0.03 * sweep)
            v.co.z -= 0.012
        if y > 1.65:                           # swept up to his right from the part on his left
            lift = max(0.0, min(1.0, (x + 0.07) / 0.12))
            v.co.y += 0.022 * lift
            if z > 0.05:
                v.co.z += 0.008 * lift
    m.add(hair, BLACK)
    # Square glasses: black frames, blue-grey lenses, eyes, a bridge and the temples back to the ears.
    for s in (-1, 1):
        cx = s * 0.047
        m.add(box((cx - 0.039, 1.588, 0.108), (cx + 0.039, 1.642, 0.124)), BLACK)
        m.add(box((cx - 0.031, 1.595, 0.112), (cx + 0.031, 1.635, 0.127)), BLUE_GREY)
        m.add(box((cx - 0.008, 1.606, 0.127), (cx + 0.008, 1.626, 0.130)), BLACK)              # eyes
        m.add(box((cx - 0.034, 1.652, 0.104), (cx + 0.030, 1.662, 0.118)), BLACK)              # brows
        m.add(box((s * 0.084, 1.626, 0.104), (s * 0.113, 1.638, 0.118)), BLACK)               # hinges
        m.add(box((s * 0.106, 1.627, 0.015), (s * 0.114, 1.636, 0.11)), BLACK)               # temples
    m.add(box((-0.009, 1.625, 0.112), (0.009, 1.633, 0.124)), BLACK)                           # bridge
    m.add(box((-0.03, 1.528, 0.095), (0.03, 1.536, 0.112)), BROWN)                              # small smile line
    for v in m.bm.verts:   # chunky stylised head: shorter neck, head 8% bigger
        if v.co.y > NECK[1]:
            v.co = Vector((0, NECK[1], 0)) + (v.co - Vector((0, NECK[1] + 0.025, 0))) * 1.08 + Vector((0, 0.0, 0))
    return m.build()


def upper_arm(side, s):
    j = side_joints(s)
    sh, el = Vector(j["shoulder"]), Vector(j["elbow"])
    m = Model(f"BossUpperArm{side}", sh)
    # Short sleeve: rounded over the shoulder, flared slightly at the cuff about halfway to the elbow.
    m.add(loft([(sh + Vector((0, 0.05, 0)), 0.0, 0.0), (sh + Vector((0, 0.04, 0)), 0.045, 0.05),
                (sh + Vector((0, 0.01, 0)), 0.066, 0.07), (lerp(sh, el, 0.3), 0.066, 0.066),
                (lerp(sh, el, 0.56), 0.068, 0.064)], 8, phase=math.pi / 8), WHITE)
    m.add(loft([(lerp(sh, el, 0.4), 0.057, 0.057), (el, 0.05, 0.05)], 7), SKIN)
    return m.build()


def forearm(side, s):
    j = side_joints(s)
    el, wr = Vector(j["elbow"]), Vector(j["wrist"])
    m = Model(f"BossForearm{side}", el)
    m.add(ellipsoid(el, (0.045, 0.045, 0.045), 7, 5), SKIN)                                     # elbow ball
    m.add(loft([(el, 0.05, 0.05), (lerp(el, wr, 0.5), 0.047, 0.045), (wr, 0.037, 0.038)], 7), SKIN)
    # Mitten hand, palm toward the leg, thumb forward.
    m.add(loft([(wr + Vector((0, 0.01, 0)), 0.026, 0.036), (wr + Vector((0, -0.04, 0.005)), 0.032, 0.05),
                (wr + Vector((0, -0.09, 0.01)), 0.028, 0.046), (wr + Vector((0, -0.115, 0.008)), 0.014, 0.024)],
               6), SKIN)
    m.add(loft([(wr + Vector((-s * 0.008, -0.025, 0.035)), 0.014, 0.014),
                (wr + Vector((-s * 0.012, -0.07, 0.052)), 0.011, 0.011)], 5), SKIN)
    if s < 0:   # gold watch on his left wrist, face on the back of the wrist
        d = (el - wr).normalized()
        p = wr + d * 0.035
        m.add(loft([(p - d * 0.012, 0.045, 0.045), (p + d * 0.012, 0.045, 0.045)], 8), GOLD)
        m.add(box((p.x - 0.056, p.y - 0.02, p.z - 0.02), (p.x - 0.04, p.y + 0.02, p.z + 0.02), 0.004), GOLD)
        m.add(box((p.x - 0.059, p.y - 0.014, p.z - 0.014), (p.x - 0.054, p.y + 0.014, p.z + 0.014)), CREAM)
    return m.build()


def thigh(side, s):
    j = side_joints(s)
    hp, kn = Vector(j["hip"]), Vector(j["knee"])
    m = Model(f"BossThigh{side}", hp)
    m.add(ellipsoid(hp + Vector((0, 0.01, 0)), (0.086, 0.075, 0.09), 8, 5), DARK)                   # hip ball
    m.add(loft([(hp, 0.096, 0.102), (lerp(hp, kn, 0.5), 0.086, 0.09), (kn, 0.074, 0.076)], 8,
               phase=math.pi / 8), DARK)
    return m.build()


def shin(side, s):
    j = side_joints(s)
    kn, an = Vector(j["knee"]), Vector(j["ankle"])
    m = Model(f"BossShin{side}", kn)
    m.add(ellipsoid(kn, (0.066, 0.066, 0.068), 8, 5), DARK)                                       # knee ball
    m.add(loft([(kn, 0.073, 0.075), (lerp(kn, an, 0.55), 0.064, 0.066), (an + Vector((0, -0.01, 0)), 0.067, 0.069)],
               8, phase=math.pi / 8), DARK)
    shoe = profile([(-0.075, 0.0), (0.155, 0.0), (0.185, 0.025), (0.165, 0.07), (0.07, 0.092), (-0.05, 0.105),
                    (-0.085, 0.065)], lambda z, y: 0.052 - 0.012 * max(0.0, (z - 0.05) / 0.13), 0.012)
    m.add(move(shoe, (an.x, 0, an.z)), BLACK)
    return m.build()


BOSS_ORDER = ["BossHips", "BossTorso", "BossHead", "BossUpperArmL", "BossForearmL", "BossUpperArmR", "BossForearmR",
              "BossThighL", "BossShinL", "BossThighR", "BossShinR"]


def boss():
    parts = [hips(), torso(), head()]
    for side, s in (("L", -1), ("R", 1)):
        parts += [upper_arm(side, s), forearm(side, s), thigh(side, s), shin(side, s)]
    return parts


# ---------------------------------------------------------------- the office entrance

def bamboo_pot(m, x, z):
    m.add(loft([((x, 0.0, z), 0.17, 0.17), ((x, 0.06, z), 0.2, 0.2), ((x, 0.52, z), 0.25, 0.25),
                ((x, 0.56, z), 0.27, 0.27)], 8, phase=math.pi / 8), DARK)
    m.add(loft([((x, 0.50, z), 0.235, 0.235), ((x, 0.53, z), 0.235, 0.235)], 8, phase=math.pi / 8), BROWN)  # soil
    stalks = [(-0.08, -0.05, 1.95, 4), (0.07, 0.02, 2.2, -6), (0.0, 0.09, 1.7, 8), (-0.02, -0.12, 1.5, -10)]
    for i, (dx, dz, h, lean) in enumerate(stalks):
        base = Vector((x + dx, 0.5, z + dz))
        top = base + Vector((math.sin(math.radians(lean)) * h * 0.5, h - 0.5, 0.04 * (i - 1.5)))
        m.add(loft([(base, 0.022, 0.022), (top, 0.016, 0.016)], 4, phase=math.pi / 4), LEAF)
        for k in range(4):   # drooping leaf tufts up the stalk, alternating sides
            p = Vector(lerp(base, top, 0.42 + 0.19 * k))
            side = 1 if (i + k) % 2 else -1
            tuft = ellipsoid((0, 0, 0), (0.21 - 0.03 * k, 0.04, 0.1), 5, 3)
            rotate(tuft, (0, 0, 0), "Z", side * 30)
            rotate(tuft, (0, 0, 0), "Y", 40 * i + 70 * k)
            m.add(move(tuft, p + Vector((side * 0.11, -0.03, 0.0))), LEAF_DARK if k % 2 else LEAF)


SIGN_CENTRE = (0.0, 3.62, 0.072)
SIGN_SIZE = (3.2, 0.6)


def entrance():
    m = Model("OfficeEntrance")
    m.eye = coplanar.eye(0.15)   # a destination set: it stands on the sidewalk
    # Stone-clad portal pressed onto the facade (depth behind the origin <= 0.3 m).
    m.add(box((-2.45, 0.0, -0.3), (-2.05, 3.4, 0.06), 0.02), CONCRETE)
    m.add(box((2.05, 0.0, -0.3), (2.45, 3.4, 0.06), 0.02), CONCRETE)
    m.add(box((-2.05, 2.75, -0.3), (2.05, 3.4, 0.04)), CREAM)                                  # lintel wall
    # Aluminium frame: jambs, head, a transom, the door mullions and a sill; glass set back in it.
    for x0, x1 in ((-2.05, -1.97), (1.97, 2.05), (-1.04, -0.98), (0.98, 1.04), (-0.03, 0.03)):
        m.add(box((x0, 0.0, -0.1), (x1, 2.75, 0.0)), DARK)
    m.add(box((-2.05, 2.67, -0.1), (2.05, 2.75, 0.0)), DARK)
    m.add(box((-2.05, 2.22, -0.1), (2.05, 2.29, 0.0)), DARK)
    m.add(box((-2.05, 0.0, -0.1), (2.05, 0.07, 0.0)), DARK)
    # Glass: one face toward the street, so it reads dark from outside and the lobby camera sees out through it.
    m.add(quad([(-1.97, 0.07, -0.05), (1.97, 0.07, -0.05), (1.97, 2.67, -0.05), (-1.97, 2.67, -0.05)], (0, 0, 1)),
          GLASS)
    for x0, x1 in ((-0.98, -0.03), (0.03, 0.98)):                                               # door leaves
        m.add(box((x0, 0.07, -0.05), (x1, 0.15, 0.0)), DARK)
        m.add(box((x0, 2.15, -0.05), (x1, 2.22, 0.0)), DARK)
    for s in (-1, 1):                                                                           # pull handles
        m.add(box((s * 0.09 - 0.017, 0.75, 0.05), (s * 0.09 + 0.017, 1.55, 0.085)), METAL)
        for y in (0.82, 1.48):
            m.add(box((s * 0.09 - 0.01, y - 0.015, 0.0), (s * 0.09 + 0.01, y + 0.015, 0.05)), METAL)
    # Step and doormat.
    m.add(box((-2.3, 0.0, 0.0), (2.3, 0.12, 0.6), 0.02), CONCRETE)
    m.add(box((-0.8, 0.12, 0.08), (0.8, 0.135, 0.5)), BROWN)
    # Flat canopy on two slim posts, with a metal fascia.
    m.add(box((-2.6, 2.86, -0.2), (2.6, 2.98, 1.2)), DARK)
    m.add(box((-2.62, 2.84, 1.18), (2.62, 3.02, 1.24)), METAL)
    for s in (-1, 1):
        m.add(loft([((s * 2.35, 0.0, 1.05), 0.04, 0.04), ((s * 2.35, 2.86, 1.05), 0.035, 0.035)], 6), METAL)
        m.add(box((s * 2.35 - 0.07, 0.0, 0.98), (s * 2.35 + 0.07, 0.03, 1.12)), METAL)
    # Sign board above the canopy: a navy backing, the plain sign face is OfficeEntranceSign.
    cx, cy, cz = SIGN_CENTRE
    w, h = SIGN_SIZE
    m.add(box((cx - w / 2 - 0.1, cy - h / 2 - 0.1, -0.3), (cx + w / 2 + 0.1, cy + h / 2 + 0.1, cz - 0.002), 0.02),
          NAVY)
    for s in (-1, 1):
        bamboo_pot(m, s * 2.75, 0.45)
    lobby(m)
    return m.build()


LOBBY_W, LOBBY_D, LOBBY_H = 2.45, 5.0, 3.3   # half-width, depth behind the door, ceiling height


def lobby(m):
    """The entrance lobby behind the doors (z 0 to -5): seen from the street only as a plain closed box behind the
    portal (side, back and roof faces), everything else faces inward."""
    w, d, h, zf = LOBBY_W, -LOBBY_D, LOBBY_H, -0.302
    # Shell: floor of checker tiles, cream walls on a wood skirting, white ceiling with a tile grid.
    nx, nz = 8, 8
    for i in range(nx):
        for k in range(nz):
            x0, x1 = -w + 2 * w * i / nx, -w + 2 * w * (i + 1) / nx
            z0, z1 = d * k / nz, d * (k + 1) / nz
            m.add(quad([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], (0, 1, 0)), CREAM if (i + k) % 2 else TILE)
    for s in (-1, 1):
        side = [(s * w, 0, zf), (s * w, h, zf), (s * w, h, d), (s * w, 0, d)]
        m.add(quad(side, (-s, 0, 0)), CREAM)
        m.add(quad(side, (s, 0, 0)), CREAM)                                                    # outside
        x0, x1 = sorted((s * (w - 0.005), s * (w - 0.025)))
        m.add(box((x0, 0, d + 0.005), (x1, 0.1, zf)), BROWN)                                   # skirting
        m.add(quad([(s * 2.05, 0, zf), (s * w, 0, zf), (s * w, h, zf), (s * 2.05, h, zf)], (0, 0, -1)), CREAM)
    m.add(quad([(-2.05, 2.75, zf), (2.05, 2.75, zf), (2.05, h, zf), (-2.05, h, zf)], (0, 0, -1)), CREAM)
    back = [(-w, 0, d), (w, 0, d), (w, h, d), (-w, h, d)]
    m.add(quad(back, (0, 0, 1)), CREAM)
    m.add(quad(back, (0, 0, -1)), CREAM)                                                       # outside
    m.add(box((-w + 0.005, 0, d + 0.005), (w - 0.005, 0.1, d + 0.025)), BROWN)
    roof = [(-w, h, zf), (w, h, zf), (w, h, d), (-w, h, d)]
    m.add(quad(roof, (0, -1, 0)), WHITE)
    m.add(quad(roof, (0, 1, 0)), CONCRETE)                                                     # outside
    for x in (-1.25, 0.0, 1.25):
        m.add(box((x - 0.01, h - 0.012, d), (x + 0.01, h, zf)), METAL)
    for z in (-1.4, -2.65, -3.9):
        m.add(box((-w, h - 0.012, z - 0.01), (w, h, z + 0.01)), METAL)
    # Two fluorescent panels.
    for z in (-1.5, -3.5):
        m.add(box((-0.32, h - 0.06, z - 0.62), (0.32, h, z + 0.62)), METAL)
        m.add(box((-0.28, h - 0.065, z - 0.58), (0.28, h - 0.06, z + 0.58)), WHITE)
    # Door frames seen from inside: an inner trim around the opening and pull handles on the door leaves.
    for x0, x1 in ((-2.11, -2.05), (2.05, 2.11)):
        m.add(box((x0, 0, zf - 0.02), (x1, 2.81, zf)), BROWN)
    m.add(box((-2.11, 2.75, zf - 0.02), (2.11, 2.81, zf)), BROWN)
    for s in (-1, 1):
        m.add(box((s * 0.09 - 0.017, 0.75, -0.135), (s * 0.09 + 0.017, 1.55, -0.1)), METAL)
    # Wall clock over the door.
    m.add(loft([((0, 3.02, zf), 0.19, 0.19), ((0, 3.02, zf - 0.05), 0.19, 0.19)], 12), BLACK)
    m.add(loft([((0, 3.02, zf - 0.05), 0.16, 0.16), ((0, 3.02, zf - 0.053), 0.16, 0.16)], 12), WHITE)
    m.add(box((-0.008, 3.02, zf - 0.058), (0.008, 3.14, zf - 0.053)), BLACK)              # minute hand at 12
    m.add(rotate(box((-0.01, 3.02, zf - 0.058), (0.01, 3.1, zf - 0.053)), (0, 3.02, 0), "Z", 60), BLACK)  # ~ 2 pm
    # Framed company certificate on the right wall by the door, a calendar on the left.
    cx, cz = w - 0.002, -0.75
    m.add(open_to(box((cx - 0.04, 1.45, cz - 0.32), (cx, 1.9, cz + 0.32)), (1, 0, 0)), GOLD)
    m.add(open_to(box((cx - 0.045, 1.49, cz - 0.28), (cx - 0.04, 1.86, cz + 0.28)), (1, 0, 0)), CREAM)
    m.add(open_to(box((cx - 0.05, 1.77, cz - 0.18), (cx - 0.045, 1.81, cz + 0.18)), (1, 0, 0)), BLUE)   # title line
    for y in (1.62, 1.67, 1.72):
        m.add(open_to(box((cx - 0.05, y, cz - 0.2), (cx - 0.045, y + 0.015, cz + 0.2)), (1, 0, 0)), BLUE_GREY)
    m.add(loft([((cx - 0.045, 1.56, cz + 0.16), 0.045, 0.045), ((cx - 0.052, 1.56, cz + 0.16), 0.045, 0.045)], 8,
               ref=(0, 1, 0)), RED)                                                            # red seal
    lx = -w + 0.002
    m.add(open_to(box((lx, 1.28, -1.02), (lx + 0.015, 2.05, -0.48)), (-1, 0, 0)), BROWN)  # tear-off calendar board
    m.add(open_to(box((lx + 0.015, 1.35, -0.95), (lx + 0.035, 1.95, -0.55)), (-1, 0, 0)), WHITE)
    m.add(open_to(box((lx + 0.035, 1.8, -0.93), (lx + 0.04, 1.93, -0.57)), (-1, 0, 0)), RED)
    m.add(open_to(box((lx + 0.035, 1.45, -0.85), (lx + 0.04, 1.7, -0.65)), (-1, 0, 0)), RED)   # the big date
    # Umbrella stand by the left jamb with two umbrellas, and a yellow wet-floor sign on the tiles.
    ux, uz = -1.95, -0.65
    m.add(loft([((ux, 0, uz), 0.13, 0.13), ((ux, 0.5, uz), 0.14, 0.14)], 8, phase=math.pi / 8), METAL)
    for dx, dz, col, lean in ((-0.04, 0.03, BLUE, 6), (0.05, -0.03, BLACK, -8)):
        base = Vector((ux + dx, 0.08, uz + dz))
        top = base + Vector((math.sin(math.radians(lean)) * 0.8, 0.8, 0.02))
        m.add(loft([(base, 0.015, 0.015), (lerp(base, top, 0.25), 0.05, 0.05), (lerp(base, top, 0.85), 0.04, 0.04),
                    (top, 0.012, 0.012)], 6), col)
        m.add(loft([(top, 0.012, 0.012), (top + Vector((0.06, 0.06, 0)), 0.012, 0.012)], 4), BROWN)
    sx, sz = -1.45, -0.95
    m.add(move(profile([(sz - 0.2, 0.0), (sz + 0.2, 0.0), (sz + 0.03, 0.62), (sz - 0.03, 0.62)],
                       lambda z, y: 0.15), (sx, 0, 0)), GOLD)
    m.add(box((sx - 0.152, 0.3, sz - 0.112), (sx + 0.152, 0.38, sz + 0.112)), BLACK)      # warning band
    # Reception counter along the right wall: wood front, light top, a phone, a ledger and a little plant.
    c0, c1, cf = -1.7, -3.3, 1.25
    m.add(box((cf, 0, c1), (w - 0.6, 1.05, c0)), BROWN)
    m.add(box((cf, 0, c0), (w, 1.05, c0 + 0.5)), BROWN)
    m.add(box((cf - 0.05, 1.05, c1 - 0.03), (w - 0.55, 1.1, c0 + 0.03)), CREAM)
    m.add(box((cf - 0.05, 1.05, c0 - 0.03), (w, 1.1, c0 + 0.53)), CREAM)
    m.add(box((cf - 0.01, 0.0, c1), (cf, 0.1, c0 + 0.5)), DARK)                              # kick plate
    m.add(box((cf - 0.012, 0.86, c1 + 0.1), (cf - 0.01, 0.9, c0 - 0.1)), GOLD)              # brass name strip
    m.add(box((cf + 0.25, 1.1, c0 - 0.6), (cf + 0.47, 1.17, c0 - 0.35), 0.01), BLACK)        # phone
    m.add(box((cf + 0.27, 1.17, c0 - 0.59), (cf + 0.45, 1.2, c0 - 0.36)), DARK)
    m.add(box((cf + 0.15, 1.1, c0 - 1.2), (cf + 0.45, 1.13, c0 - 0.8)), NAVY)               # ledger
    m.add(loft([((cf + 0.3, 1.1, c1 + 0.2), 0.07, 0.07), ((cf + 0.3, 1.22, c1 + 0.2), 0.09, 0.09)], 6), CREAM)
    m.add(ellipsoid((cf + 0.3, 1.32, c1 + 0.2), (0.14, 0.13, 0.14), 6, 3), LEAF)
    m.add(box((w - 0.55, 0.45, -2.7), (w - 0.1, 0.5, -2.25)), DARK)                          # stool behind it
    m.add(loft([((w - 0.32, 0.0, -2.47), 0.03, 0.03), ((w - 0.32, 0.45, -2.47), 0.03, 0.03)], 5), METAL)
    # Back wall: the wooden door into the office and a framed photo of the founders.
    m.add(box((-0.55, 0, d), (0.55, 2.2, d + 0.04)), BROWN)
    m.add(box((-0.48, 0, d + 0.04), (0.48, 2.12, d + 0.06)), BROWN)
    m.add(box((0.3, 1.0, d + 0.06), (0.36, 1.04, d + 0.12)), GOLD)
    m.add(box((1.2, 1.4, d), (1.9, 1.9, d + 0.03)), BROWN)
    m.add(box((1.25, 1.45, d + 0.03), (1.85, 1.85, d + 0.035)), BLUE_GREY)


def sign():
    m = Model("OfficeEntranceSign", SIGN_CENTRE)
    cx, cy, cz = SIGN_CENTRE
    w, h = SIGN_SIZE
    bm = bmesh.new()
    verts = [bm.verts.new(v) for v in ((cx + w / 2, cy + h / 2, cz), (cx - w / 2, cy + h / 2, cz),
                                       (cx - w / 2, cy - h / 2, cz), (cx + w / 2, cy - h / 2, cz))]
    bm.faces.new(verts)
    m.add(bm, CREAM)
    m.plain_uv = True
    obj = m.build()
    assert obj.data.polygons[0].normal.y < -0.99, "sign must face Unity +Z (Blender -Y)"
    return obj


# ---------------------------------------------------------------- posing (Unity Euler degrees, local per part)

M = Matrix(((-1, 0, 0), (0, 0, -1), (0, 1, 0)))   # to_blender() as a matrix


def unity_rotation(euler):
    """Quaternion.Euler(x, y, z) as a matrix in Unity space (Z, then X, then Y), converted to Blender space."""
    x, y, z = (math.radians(a) for a in euler)
    r = Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")
    return M @ r @ M.transposed()


POSES = {
    "rest": {},
    "watch": {"BossTorso": (4, 0, 0), "BossHead": (24, -4, 0), "BossUpperArmL": (-38, -1, 14),
              "BossForearmL": (1, 129, -83)},
    "hips": {"BossTorso": (6, 0, 0), "BossHead": (22, 0, 0), "BossUpperArmL": (24, 1, -23), "BossForearmL": (-64, 8, 45),
             "BossUpperArmR": (24, -1, 23), "BossForearmR": (-64, -8, -45)},
    "laugh": {"BossTorso": (10, 0, 0), "BossHead": (8, 0, 6), "BossUpperArmR": (-79, -4, 23),
              "BossForearmR": (-21, 41, -122), "BossUpperArmL": (-19, 0, -3), "BossForearmL": (-69, 102, -36)},
    "bend": {"BossThighL": (-90, 0, 0), "BossShinL": (90, 0, 0), "BossUpperArmR": (-90, 0, 0),
             "BossForearmR": (-90, 0, 0), "BossTorso": (30, 0, 0), "BossHead": (-30, 0, 0)},   # joint gap test
}


def apply_pose(objs, pose):
    for name, (joint, parent) in JOINTS.items():
        offset = Vector(joint) - (Vector(JOINTS[parent][0]) if parent else Vector())
        rot = unity_rotation(pose.get(name, (0, 0, 0)))
        objs[name].matrix_basis = Matrix.Translation(Vector(to_blender(offset))) @ rot.to_4x4()
    bpy.context.view_layer.update()


def assemble(objs):
    for name, (_, parent) in JOINTS.items():
        if parent:
            objs[name].parent = objs[parent]
            objs[name].matrix_parent_inverse = Matrix.Identity(4)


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


def write_joints():
    parts = []
    for name in BOSS_ORDER:
        joint, parent = JOINTS[name]
        local = Vector(joint) - (Vector(JOINTS[parent][0]) if parent else Vector())
        parts.append({"name": name, "parent": parent, "joint": [round(c, 4) for c in joint],
                      "localPosition": [round(c, 4) for c in local]})
    with open(JOINTS_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"comment": "Unity coordinates (metres, Y up, facing +Z), rest pose. joint = world position of "
                              "the part's origin; localPosition = joint relative to the parent's joint.",
                   "parts": parts}, f, indent=2)
        f.write("\n")


def preview(objs, out_dir):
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
    smat = bpy.data.materials.new("SignPreview")
    smat.use_nodes = True
    smat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.9, 0.9, 0.85, 1)
    for obj in objs.values():
        obj.data.materials.append(smat if obj.name == "OfficeEntranceSign" else mat)
    bpy.ops.mesh.primitive_plane_add(size=30)
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("Ground")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.32, 0.28, 1)
    ground.data.materials.append(gmat)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"

    def shot(path, eye, target, lens, res=(800, 800)):
        scene.render.resolution_x, scene.render.resolution_y = res
        cam.data.lens = lens
        cam.location = to_blender(eye)
        cam.rotation_euler = (Vector(to_blender(target)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, path)
        bpy.ops.render.render(write_still=True)

    office = [objs["OfficeEntrance"], objs["OfficeEntranceSign"]]
    for o in office:
        o.hide_render = True
    centre = (0, 0.95, 0)
    for pose in POSES:
        apply_pose(objs, POSES[pose])
        views = {"front": (0.9, 1.5, 3.2), "side": (3.2, 1.3, 0.6)}
        if pose == "rest":
            views["back"] = (-1.5, 1.6, -2.8)
        for view, eye in views.items():
            shot(f"boss_{pose}_{view}.png", eye, centre, 50)
        shot(f"boss_{pose}_face.png", (0.5, 1.62, 1.3), (0, 1.5, 0), 70)
    apply_pose(objs, POSES["watch"])
    for o in office:
        o.hide_render = False
        origin = Vector(SIGN_CENTRE) if o.name == "OfficeEntranceSign" else Vector()
        o.location = to_blender(origin + Vector((0, 0, -1.0)))   # the boss stands 1 m in front of the door
    shot("office_entrance.png", (3.8, 2.4, 8.0), (0, 1.7, -1.0), 35, (1100, 800))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = {}
    report = []
    boss_tris = 0
    for obj in boss() + [entrance(), sign()]:
        export(obj)   # exported at the world origin, so the FBX origin is the joint
        objs[obj.name] = obj
        tris = len(obj.data.polygons)
        boss_tris += tris if obj.name.startswith("Boss") else 0
        report.append(f"{obj.name}: {tris} tris")
        assert obj.name != "OfficeEntrance" or tris <= 6000, "OfficeEntrance is over its 6,000-triangle budget"
    write_joints()
    assemble(objs)
    apply_pose(objs, {})
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("BOSS " + " | ".join(report) + f" | boss total {boss_tris}")
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


main()
