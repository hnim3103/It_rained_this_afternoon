"""Builds the sidewalk people (eight static, posed decoration figures) and exports one FBX per figure.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/People/build_people.py [-- --preview <png dir>]

Writes RawAssets/People/People.blend and Assets/Art/Models/People/Ped01..Ped08.fbx. Each figure is one mesh with its
pivot at the centre between the feet on y 0, facing Unity +Z (the street). Same conventions as
RawAssets/Characters/build_boss_office.py: figures are authored at the boss's proportions (about 1.78 m) in Unity
coordinates and scaled per figure; to_blender() converts; no materials, each face's UVs point at one swatch of
Assets/Art/Textures/Palette.png.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "People")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "People", "People.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")
MAX_TRIS = 900

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, YELLOW, MINT, PINK, BLUE_GREY, METAL, RED, GOLD, BLUE, GREEN = 0, 1, 2, 3, 4, 7, 8, 9, 10, 11
ORANGE, STOOL_RED, BROWN, DARK, WHITE, STRAW, LEAF, BLACK, NAVY = 13, 14, 15, 16, 18, 20, 21, 23, 28
COAT_BLUE, COAT_YELLOW, SKIN = 29, 30, 31


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- primitives (as in build_boss_office.py)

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


def revolve(centre, prof, sides, rmod=None, phase=0.0):
    """A surface of revolution about Unity Y: prof is (radius, height) pairs; rmod(i, k) scales ring i's vertex k
    (scallops, pleats). Radius-0 points close the shape; an open end gets a cap."""
    bm = bmesh.new()
    cx, cy, cz = centre
    loops = []
    for i, (r, y) in enumerate(prof):
        loops.append([bm.verts.new((cx + r * (rmod(i, k) if rmod else 1) * math.cos(phase + 2 * math.pi * k / sides),
                                    cy + y,
                                    cz + r * (rmod(i, k) if rmod else 1) * math.sin(phase + 2 * math.pi * k / sides)))
                      for k in range(sides)])
    for r0, r1 in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    for ring, (r, _) in ((loops[0], prof[0]), (loops[-1], prof[-1])):
        if r > 0:
            bm.faces.new(ring)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def plate(points, thickness):
    """A flat polygon (any plane) given thickness along its normal; for paper, fabric panels and the fan."""
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    normal = (pts[1] - pts[0]).cross(pts[-1] - pts[0]).normalized()
    front = [bm.verts.new(p + normal * thickness / 2) for p in pts]
    back = [bm.verts.new(p - normal * thickness / 2) for p in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rotate(bm, pivot, axis, degrees):
    bmesh.ops.rotate(bm, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, axis), verts=bm.verts)
    return bm


def move(bm, offset):
    bmesh.ops.translate(bm, vec=Vector(offset), verts=bm.verts)
    return bm


def lerp(a, b, f):
    return Vector(tuple(x + (y - x) * f for x, y in zip(a, b)))


V = Vector


# ---------------------------------------------------------------- mesh assembly

class Model:
    """Collects single-colour parts into one mesh, authored at the boss's proportions; build() scales the whole
    figure (props included) by `scale` about the pivot between the feet."""

    def __init__(self, name, scale):
        self.name = name
        self.scale = scale
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("swatch")
        self.tally = {}

    def add(self, part, colour):
        caller = sys._getframe(1).f_code.co_name
        self.tally[caller] = self.tally.get(caller, 0) + sum(len(f.verts) - 2 for f in part.faces)
        vmap = {v: self.bm.verts.new(v.co.copy()) for v in part.verts}
        for f in part.faces:
            self.bm.faces.new([vmap[v] for v in f.verts])[self.col] = colour
        part.free()

    def build(self):
        bm = self.bm
        coplanar.resolve(bm, self.col, 1, coplanar.eye(0.15))   # they stand or sit on the sidewalk
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        for v in bm.verts:
            v.co = to_blender(v.co * self.scale)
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


# ---------------------------------------------------------------- body parts (boss proportions, joints given)

def head(m, neck, pitch=0.0, yaw=0.0, roll=0.0, hair="short", hair_col=BLACK, hat=None, female=False,
         moustache=False, mouth=BROWN, ears=False):
    """Neck, head, face and hair (or a nón lá / poncho hood), authored around the neck base and turned by
    pitch (+ looks down), yaw (+ toward Unity +X) and roll."""
    parts = [(loft([((0, -0.04, 0.0), 0.058, 0.056), ((0, 0.065, 0.01), 0.054, 0.052)], 6, caps=False), SKIN)]
    jaw = 0.082 if female else 0.092
    face = 0.104 if female else 0.112
    head_parts = [(loft([((0, 0.04, 0.05), 0.045, 0.035), ((0, 0.06, 0.035), jaw, jaw),
                         ((0, 0.125, 0.022), face, face), ((0, 0.19, 0.015), face, face + 0.001),
                         ((0, 0.245, 0.005), 0.086, 0.094), ((0, 0.267, 0.005), 0.0, 0.0)], 8,
                        phase=math.pi / 8), SKIN)]
    if ears:
        for s in (-1, 1):
            head_parts.append((ellipsoid((s * face, 0.145, 0.005), (0.018, 0.03, 0.024), 4, 3), SKIN))
    head_parts.append((profile([(0.115, 0.16), (0.15, 0.12), (0.144, 0.105), (0.115, 0.10)],
                               lambda z, y: 0.011 + 0.011 * (0.155 - y) / 0.055), SKIN))            # nose
    for s in (-1, 1):
        cx = s * 0.045
        head_parts.append((box((cx - 0.012, 0.142, 0.106), (cx + 0.012, 0.168, 0.128)), BLACK))    # eyes
        head_parts.append((box((cx - 0.03, 0.188, 0.1), (cx + 0.026, 0.199, 0.122)),
                           hair_col if hair_col != BLACK or not female else BLACK))                 # brows
    head_parts.append((box((-0.026, 0.072, 0.094), (0.026, 0.081, 0.11)), mouth))                  # mouth
    if moustache:
        head_parts.append((profile([(0.12, 0.096), (0.112, 0.082), (0.099, 0.08), (0.104, 0.098)],
                                   lambda z, y: 0.045 - 0.25 * (0.098 - y)), hair_col))
    if hair:
        cap = loft([((0, 0.13, -0.01), face + 0.006, face + 0.006), ((0, 0.21, 0.006), face + 0.009, face + 0.013),
                    ((0, 0.263, 0.0), 0.095, 0.108), ((0, 0.293, -0.002), 0.045, 0.055),
                    ((0, 0.297, -0.002), 0.0, 0.0)], 8, phase=math.pi / 8)
        for v in cap.verts:
            x, y, z = v.co
            if y < 0.145 and z > -0.02:   # hairline: sideburns at the ears, a fringe over the forehead
                front = min(1.0, (z + 0.02) / 0.1)
                v.co.y = 0.145 + front * (0.075 if female else 0.088)
                v.co.z -= 0.012
        if hat == "non_la":   # only the bun at the nape shows under the brim
            cap.free()
        else:
            head_parts.append((cap, hair_col))
        if hair == "bun":
            bun_y, bun_z = (0.14, -0.13) if hat == "non_la" else (0.24, -0.125)
            head_parts.append((ellipsoid((0, bun_y, bun_z), (0.062, 0.058, 0.055), 6, 3), hair_col))
        elif hair == "long":   # straight hair falling down the back to the shoulder blades
            head_parts.append((loft([((0, 0.22, -0.05), 0.115, 0.07), ((0, 0.06, -0.085), 0.118, 0.055),
                                     ((0, -0.18, -0.11), 0.10, 0.035)], 6, phase=math.pi / 6), hair_col))
    if hat == "non_la":   # conical palm-leaf hat, a little oversized so it reads from the road
        head_parts.append((revolve((0, 0.2, 0.015), [(0.27, -0.012), (0.3, 0.0), (0.0, 0.215)], 12), CREAM))
    elif hat:   # poncho hood (colour): as the traffic riders' hood, open at the face
        x, y, z = 0, 0.15, 0.02
        bm = loft([((x, y - 0.03, z - 0.02), 0.165, 0.175), ((x, y + 0.08, z - 0.01), 0.15, 0.165),
                   ((x, y + 0.155, z - 0.01), 0.115, 0.125), ((x, y + 0.20, z - 0.01), 0.055, 0.06),
                   ((x, y + 0.21, z - 0.01), 0.0, 0.0)], 10, ref=(1, 0, 0))
        for v in bm.verts:
            if v.co.y < y:
                back = (z - v.co.z) / 0.17
                if back > 0:
                    v.co.y -= 0.2 * back
                    v.co.z -= 0.04 * back
                elif back < -0.3:
                    v.co.y = y + 0.075
                    v.co.z -= 0.03
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        head_parts.append((bm, hat))
    for bm, _ in head_parts:   # chunky stylised head: 8% bigger
        for v in bm.verts:
            v.co = V((0, 0.025, 0)) + (v.co - V((0, 0.025, 0))) * 1.08
    for bm, colour in parts + head_parts:
        rotate(bm, (0, 0, 0), "Z", roll)
        rotate(bm, (0, 0, 0), "X", pitch)
        rotate(bm, (0, 0, 0), "Y", yaw)
        m.add(move(bm, neck), colour)


def torso(m, pelvis, chest, neck, shirt, pants, width=1.0, tunic=False, collar=False):
    """Trouser seat and shirt, lofted along pelvis -> chest (shoulder line) -> neck (boss rings, so a leaning or
    hunched torso bends with them)."""
    pelvis, chest, neck = V(pelvis), V(chest), V(neck)

    def at(h, dz=0.0):
        p = lerp(pelvis, chest, (h - 0.95) / 0.455) if h <= 1.405 else lerp(chest, neck, (h - 1.405) / 0.05)
        return p + V((0, 0, dz))

    w = width
    m.add(loft([(pelvis + V((0, -0.16, 0)), 0.06 * w, 0.05), (pelvis + V((0, -0.11, 0.005)), 0.18 * w, 0.13),
                (at(0.985, 0.022), 0.194 * w, 0.15)], 8,
               phase=math.pi / 8, caps=False), pants)
    rings = [(at(0.975, 0.022), 0.188 * w, 0.148), (at(1.1, 0.04), 0.2 * w, 0.165),
             (at(1.3, 0.012), 0.21 * w, 0.142), (at(1.40, -0.01), 0.2 * w, 0.115),
             (at(1.46, -0.01), 0.08, 0.065)]
    if tunic:   # áo bà ba / áo dài bodice: the shirt hangs loose over the hips
        rings = [(pelvis + V((0, -0.11, 0.012)), 0.215 * w, 0.17)] + rings[1:]
    if collar:
        rings[-1] = (at(1.5, -0.01), 0.066, 0.06)
    m.add(loft(rings, 8, phase=math.pi / 8, caps=False), shirt)


def arm(m, sh, el, wr, sleeve, length="short", hand_dir=None, ball=False, palm=(0, 0, 1)):
    """Shoulder to hand. length: 'none' (bare arm), 'short' sleeve or 'long' sleeve."""
    sh, el, wr = V(sh), V(el), V(wr)
    upper = sleeve if length != "none" else SKIN
    m.add(loft([(sh + V((0, 0.045, 0)), 0.035, 0.04), (sh + (el - sh) * 0.08, 0.062, 0.066),
                (lerp(sh, el, 0.55 if length == "short" else 1.0), 0.058, 0.058)], 6, phase=math.pi / 6,
               caps=length == "short"), upper)
    if length == "short":
        m.add(loft([(lerp(sh, el, 0.45), 0.05, 0.05), (el, 0.046, 0.046)], 6, caps=False), SKIN)
    fore = sleeve if length == "long" else SKIN
    if ball:
        m.add(ellipsoid(el, (0.048, 0.048, 0.048), 6, 3), fore)
    m.add(loft([(el, 0.048, 0.048), (wr, 0.038, 0.038)], 6, caps=False), fore)
    d = V(hand_dir).normalized() if hand_dir else (wr - el).normalized()
    m.add(loft([(wr - d * 0.01, 0.026, 0.034), (wr + d * 0.055, 0.032, 0.048), (wr + d * 0.112, 0.014, 0.022)], 5,
               ref=palm), SKIN)


def foot(m, an, wear, yaw=0.0, pitch=0.0):
    """A shoe or a sandal (sole + bare foot) at the ankle; yaw turns the toe out, pitch + points it down."""
    an = V(an)
    if wear == "shoe":
        parts = [(profile([(-0.075, 0.0), (0.16, 0.0), (0.185, 0.03), (0.16, 0.07), (0.06, 0.095), (-0.06, 0.105),
                           (-0.085, 0.06)], lambda z, y: 0.05 - 0.01 * max(0.0, (z - 0.05) / 0.13)), BLACK)]
    else:
        sole = DARK if wear == "sandal" else WHITE   # 'tổ ong' foam sandals are white
        parts = [(profile([(-0.08, 0.0), (0.17, 0.0), (0.175, 0.022), (-0.085, 0.022)], lambda z, y: 0.05), sole),
                 (profile([(-0.07, 0.02), (0.15, 0.02), (0.16, 0.045), (0.05, 0.075), (-0.05, 0.1), (-0.075, 0.06)],
                          lambda z, y: 0.042), SKIN)]
    for bm, colour in parts:
        rotate(bm, (0, 0.095, 0), "X", pitch)
        rotate(bm, (0, 0.095, 0), "Y", yaw)
        m.add(move(bm, (an.x, an.y - 0.095, an.z)), colour)


def leg(m, hip, kn, an, pants, wear="shoe", shorts=False, yaw=0.0, pitch=0.0, knee_ball=False, hip_ball=False):
    hip, kn, an = V(hip), V(kn), V(an)
    if hip_ball:
        m.add(ellipsoid(hip, (0.088, 0.08, 0.092), 6, 3), pants)
    if shorts:
        m.add(loft([(hip, 0.092, 0.097), (lerp(hip, kn, 0.6), 0.088, 0.09)], 6), pants)
        m.add(loft([(lerp(hip, kn, 0.5), 0.07, 0.07), (kn, 0.058, 0.06), (an, 0.045, 0.046)], 6, caps=False), SKIN)
        if knee_ball:
            m.add(ellipsoid(kn, (0.058, 0.058, 0.06), 6, 3), SKIN)
    else:
        m.add(loft([(hip, 0.09, 0.095), (kn, 0.072, 0.074), (an + V((0, -0.01, 0)), 0.062, 0.064)], 6, caps=False),
              pants)
        if knee_ball:
            m.add(ellipsoid(kn, (0.07, 0.07, 0.072), 6, 3), pants)
    foot(m, an, wear, yaw, pitch)


# ---------------------------------------------------------------- props

def stool(m, colour, top=0.31, half=0.15):
    """The ubiquitous low plastic stool: a rounded square seat, a skirt band, four splayed legs."""
    c = 0.035
    outline = [(half, half - c), (half - c, half), (-half + c, half), (-half, half - c), (-half, -half + c),
               (-half + c, -half), (half - c, -half), (half, -half + c)]
    bm = bmesh.new()
    bot = [bm.verts.new((x, top - 0.03, z)) for x, z in outline]
    tp = [bm.verts.new((x, top, z)) for x, z in outline]
    bm.faces.new(tp)
    bm.faces.new(list(reversed(bot)))
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((bot[i], bot[j], tp[j], tp[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, colour)
    m.add(loft([((0, top - 0.09, 0), half * 1.33, half * 1.33), ((0, top - 0.03, 0), half * 1.33, half * 1.33)], 4,
               phase=math.pi / 4, caps=False), colour)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add(loft([((sx * (half - 0.03), top - 0.03, sz * (half - 0.03)), 0.028, 0.028),
                        ((sx * (half + 0.02), 0.012, sz * (half + 0.02)), 0.022, 0.022)], 4, phase=math.pi / 4),
                  colour)


def ganh(m):
    """A vendor's pair of baskets on their rattan strings with the shoulder pole across them, set down in front."""
    for x, goods in ((-0.5, ORANGE), (0.5, LEAF)):
        z = 0.64
        m.add(revolve((x, 0, z), [(0.0, 0.0), (0.17, 0.0), (0.27, 0.17), (0.255, 0.19), (0.0, 0.19)], 8,
                      phase=math.pi / 8), STRAW)
        m.add(revolve((x, 0.17, z), [(0.25, 0.0), (0.17, 0.09), (0.0, 0.12)], 8,
                      rmod=lambda i, k: 1.0 + (0.15 if (i == 1 and k % 2) else 0.0)), goods)
        for k in range(3):
            a = math.pi / 2 + 2 * math.pi * k / 3
            rim = (x + 0.26 * math.cos(a), 0.18, z + 0.26 * math.sin(a))
            m.add(loft([(rim, 0.009, 0.009), ((x, 0.74, z), 0.009, 0.009)], 3), BROWN)
    m.add(loft([((-0.95, 0.75, 0.64), 0.024, 0.024), ((0.95, 0.75, 0.64), 0.02, 0.02)], 5, ref=(0, 1, 0)), BROWN)


def poncho_shell(top, rings, colour, seed, sides=12):
    """Bat-wing poncho: a wide faceted bell from the neck hole down to the hem, wider across than front to back,
    with alternating pleats and an uneven hem. rings are (drop below top, forward offset, half-width, half-depth)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    loops = []
    for i, (dy, dz, rx, rz) in enumerate(rings):
        last = i == len(rings) - 1
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + math.pi / sides
            pleat = 1.0 + (0.07 if k % 2 else -0.03) * (i / (len(rings) - 1)) + rng.uniform(-0.02, 0.02)
            y = top[1] - dy + (rng.uniform(-0.035, 0.035) if last else 0.0) - (0.04 * abs(math.cos(a)) if last else 0)
            ring.append(bm.verts.new((top[0] + rx * pleat * math.cos(a), y, top[2] + dz + rz * pleat * math.sin(a))))
        loops.append(ring)
    for r0, r1 in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


PONCHO_RINGS = [(0.0, 0.0, 0.1, 0.085), (0.06, 0.0, 0.22, 0.16), (0.3, 0.02, 0.42, 0.21), (0.58, 0.03, 0.6, 0.24),
                (0.82, 0.03, 0.56, 0.27)]


# ---------------------------------------------------------------- the eight figures

def ped01():
    """Street vendor in a nón lá and áo bà ba, squatting behind her baskets."""
    m = Model("Ped01", 0.9)
    pelvis, chest, neck = (0, 0.4, -0.1), (0, 0.79, 0.07), (0, 0.84, 0.09)
    torso(m, pelvis, chest, neck, PINK, BLACK, width=0.92, tunic=True)
    for (side, s) in (("L", -1), ("R", 1)):
        leg(m, (s * 0.1, 0.37, -0.1), (s * 0.2, 0.52, 0.24), (s * 0.16, 0.095, 0.05), BLACK, "sandal",
            yaw=s * 12, knee_ball=True)
        arm(m, (s * 0.19, 0.78, 0.07), (s * 0.23, 0.6, 0.29), (s * 0.15, 0.52, 0.49), PINK, "long",
            hand_dir=(-s * 0.2, -0.6, 1), ball=True)
    head(m, neck, pitch=4, hair="bun", hat="non_la", female=True, mouth=RED)
    ganh(m)
    return m


def ped02():
    """Old man in a white singlet and shorts on a red stool, sipping cà phê sữa đá."""
    m = Model("Ped02", 0.92)
    stool(m, STOOL_RED)
    pelvis, chest, neck = (0, 0.46, -0.03), (0, 0.87, 0.08), (0, 0.92, 0.09)
    torso(m, pelvis, chest, neck, WHITE, BROWN)
    for (side, s) in (("L", -1), ("R", 1)):
        leg(m, (s * 0.1, 0.42, -0.02), (s * 0.27, 0.5, 0.31), (s * 0.29, 0.095, 0.36), BROWN, "sandal", shorts=True,
            yaw=s * 15, knee_ball=True, hip_ball=True)
    arm(m, (-0.2, 0.85, 0.07), (-0.27, 0.61, 0.24), (-0.18, 0.56, 0.46), WHITE, "none", hand_dir=(0.1, -0.6, 1),
        ball=True)
    arm(m, (0.2, 0.85, 0.07), (0.25, 0.66, 0.25), (0.1, 0.89, 0.27), WHITE, "none", hand_dir=(-0.1, 1, 0.15),
        ball=True, palm=(1, 0, 0))
    # The glass in his hand, at his lips: iced milk coffee under a clear rim.
    g = V((0.05, 0.93, 0.31))
    m.add(loft([(g, 0.028, 0.028), (g + V((0, 0.07, -0.01)), 0.034, 0.034)], 6, caps=False), BROWN)
    m.add(loft([(g + V((0, 0.07, -0.01)), 0.034, 0.034), (g + V((0, 0.1, -0.015)), 0.036, 0.036)], 6), CREAM)
    head(m, neck, pitch=-14, hair="short", hair_col=METAL, moustache=True)
    return m


def ped03():
    """Young woman in a white áo dài sheltering under an awning, hugging herself, looking up at the sky."""
    m = Model("Ped03", 0.9)
    pelvis, chest, neck = (0, 0.95, 0.0), (0, 1.40, -0.005), (0, 1.45, 0.0)
    torso(m, pelvis, chest, neck, WHITE, WHITE, width=0.88, collar=True)
    # The áo dài's long front and back panels, from the waist (slit at the hips) to mid-calf, flaring a little.
    m.add(plate([(-0.15, 1.02, 0.14), (0.15, 1.02, 0.14), (0.19, 0.8, 0.135), (0.2, 0.32, 0.115), (-0.2, 0.32, 0.115),
                 (-0.19, 0.8, 0.135)], 0.014), WHITE)
    m.add(plate([(-0.16, 1.02, -0.11), (0.16, 1.02, -0.11), (0.2, 0.8, -0.13), (0.21, 0.32, -0.13),
                 (-0.21, 0.32, -0.13), (-0.2, 0.8, -0.13)], 0.014), WHITE)
    for (side, s) in (("L", -1), ("R", 1)):
        leg(m, (s * 0.09, 0.88, 0.0), (s * 0.095, 0.49, 0.012), (s * 0.09, 0.095, 0.0), WHITE, "sandal", yaw=s * 6)
    # Arms folded tight: forearms cross the chest, hands gripping the other arm.
    arm(m, (-0.19, 1.405, 0.0), (-0.2, 1.17, 0.11), (0.08, 1.24, 0.19), WHITE, "long", hand_dir=(1, 0.3, -0.5),
        ball=True)
    arm(m, (0.19, 1.405, 0.0), (0.2, 1.17, 0.11), (-0.08, 1.3, 0.21), WHITE, "long", hand_dir=(-1, 0.3, -0.5),
        ball=True)
    head(m, neck, pitch=-32, yaw=8, hair="long", female=True, mouth=RED)
    return m


def ped04():
    """Office worker mid-step, holding a folded newspaper over his head."""
    m = Model("Ped04", 0.95)
    pelvis, chest, neck = (0, 0.92, 0.02), (0, 1.37, 0.07), (0, 1.42, 0.08)
    torso(m, pelvis, chest, neck, BLUE_GREY, DARK)
    m.add(profile([(0.2, 1.36), (0.215, 1.2), (0.2, 1.12), (0.18, 1.2)], lambda z, y: 0.022), NAVY)   # tie
    leg(m, (0.098, 0.86, 0.03), (0.11, 0.5, 0.17), (0.105, 0.11, 0.25), DARK, pitch=-12)
    leg(m, (-0.098, 0.86, 0.0), (-0.1, 0.48, -0.08), (-0.1, 0.18, -0.29), DARK, pitch=38, knee_ball=True)
    for s in (-1, 1):
        arm(m, (s * 0.215, 1.37, 0.06), (s * 0.36, 1.53, 0.1), (s * 0.29, 1.74, 0.1), BLUE_GREY, "long",
            hand_dir=(-s * 0.2, 1, 0), ball=True, palm=(1, 0, 0))
    # Newspaper folded in half like a little roof, ridge along his facing direction, print lines on top.
    ridge = V((0, 1.95, 0.07))
    for s in (-1, 1):
        drop = V((s * 0.3, -0.13, 0))
        m.add(plate([ridge + V((0, 0, -0.24)), ridge + V((0, 0, 0.26)), ridge + drop + V((0, 0, 0.26)),
                     ridge + drop + V((0, 0, -0.24))], 0.008), CREAM)
        for z0 in (-0.17, -0.03, 0.11):
            m.add(plate([ridge + drop * 0.2 + V((0, 0.012, z0)), ridge + drop * 0.2 + V((0, 0.012, z0 + 0.09)),
                         ridge + drop * 0.85 + V((0, 0.012, z0 + 0.09)), ridge + drop * 0.85 + V((0, 0.012, z0))],
                        0.004), DARK)
    head(m, neck, pitch=10, hair="short")
    return m


def ped05():
    """Person in a yellow bat-wing poncho, hood up, standing in flip-flops."""
    m = Model("Ped05", 0.93)
    for s in (-1, 1):
        leg(m, (s * 0.098, 0.88, 0.0), (s * 0.105, 0.49, 0.012), (s * 0.11, 0.095, 0.0), NAVY, "foam", shorts=True,
            yaw=s * 8)
    m.add(poncho_shell((0, 1.47, -0.01), PONCHO_RINGS, COAT_YELLOW, 5), COAT_YELLOW)
    head(m, (0, 1.455, -0.01), pitch=3, hair=None, hat=COAT_YELLOW, ears=False)
    return m


def ped06():
    """Person pulling on a blue poncho: right arm already in, the poncho bunched over the head and hanging down the
    back, the left hand dragging its front edge down."""
    m = Model("Ped06", 0.92)
    pelvis, chest, neck = (0, 0.95, 0.0), (0, 1.40, -0.01), (0, 1.45, -0.0)
    torso(m, pelvis, chest, neck, GREEN, DARK)
    for s in (-1, 1):
        leg(m, (s * 0.098, 0.88, 0.0), (s * 0.11, 0.49, 0.02), (s * 0.12, 0.095, 0.0), DARK, "shoe", yaw=s * 8)
    arm(m, (-0.215, 1.4, 0.0), (-0.38, 1.27, 0.1), (-0.36, 1.5, -0.02), GREEN, "short", hand_dir=(0.1, 1, -0.4),
        ball=True, palm=(1, 0, 0))   # left fist grabbing the poncho's edge at the shoulder
    arm(m, (0.215, 1.4, 0.0), (0.42, 1.46, 0.0), (0.6, 1.62, 0.06), COAT_BLUE, "long", hand_dir=(0.6, 0.8, 0),
        ball=True)
    # The poncho sits on the crown: its back hangs to the hips, its front is still hoisted over the brow, and the
    # right wing rides up on the arm that is already through.
    top = V((0.02, 1.79, -0.07))
    shell = poncho_shell(top, PONCHO_RINGS, COAT_BLUE, 9)
    for v in shell.verts:   # fold the front half back: it hangs from the crown like a cape, face and shirt bare
        zl = v.co.z - top.z
        if zl > 0:
            v.co.z = top.z + 0.3 * zl
    rotate(shell, top, "Z", 16)
    m.add(shell, COAT_BLUE)
    head(m, neck, pitch=-8, hair="short")
    return m


def ped07():
    """School student with a backpack and the red scarf, under a small open umbrella."""
    m = Model("Ped07", 0.84)
    pelvis, chest, neck = (0, 0.95, 0.0), (0, 1.40, -0.01), (0, 1.455, -0.01)
    torso(m, pelvis, chest, neck, WHITE, NAVY, width=0.95)
    for s in (-1, 1):
        leg(m, (s * 0.098, 0.88, 0.0), (s * 0.1, 0.49, 0.012), (s * 0.1, 0.095, 0.0), NAVY, "shoe", yaw=s * 5)
    arm(m, (-0.215, 1.4, -0.01), (-0.26, 1.14, -0.03), (-0.27, 0.9, 0.02), WHITE, "short")
    arm(m, (0.215, 1.4, -0.01), (0.27, 1.17, 0.12), (0.13, 1.25, 0.31), WHITE, "short", hand_dir=(-0.05, 1, 0),
        ball=True, palm=(1, 0, 0))
    # Red scarf (khăn quàng đỏ): a band round the collar and the knot's two tails on the chest.
    m.add(loft([((0, 1.41, -0.01), 0.1, 0.085), ((0, 1.45, -0.01), 0.09, 0.075)], 8, phase=math.pi / 8, caps=False),
          RED)
    m.add(profile([(0.12, 1.43), (0.165, 1.28), (0.15, 1.27), (0.11, 1.4)], lambda z, y: 0.03 + 0.1 * (1.43 - y)),
          RED)
    # Backpack with its straps over the shoulders.
    m.add(box((-0.17, 0.98, -0.31), (0.17, 1.4, -0.12), 0.035), BLUE)
    m.add(box((-0.13, 1.0, -0.36), (0.13, 1.18, -0.29)), NAVY)
    for s in (-1, 1):
        m.add(loft([((s * 0.11, 1.38, -0.13), 0.022, 0.012), ((s * 0.12, 1.45, 0.02), 0.022, 0.012),
                    ((s * 0.14, 1.06, 0.14), 0.022, 0.012)], 4,
                   phase=math.pi / 4), NAVY)
    # Umbrella: shaft from the fist, scalloped canopy tilted back over the head.
    hand = V((0.12, 1.31, 0.31))
    parts = [(loft([(hand + V((0, -0.12, 0)), 0.02, 0.02), (hand + V((0, 0.9, 0)), 0.01, 0.01)], 4), DARK),
             (revolve(hand + V((0, 0.7, 0)), [(0.0, 0.2), (0.3, 0.13), (0.56, 0.0), (0.33, 0.07), (0.0, 0.12)], 12,
                      rmod=lambda i, k: 0.9 if (k % 2 and i == 2) else 1.0), ORANGE)]
    for bm, colour in parts:
        rotate(bm, hand, "X", -14)
        m.add(bm, colour)
    head(m, neck, pitch=-4, hair="short")
    return m


def ped08():
    """Grandmother in áo bà ba on a blue stool, fanning herself with a paper fan."""
    m = Model("Ped08", 0.86)
    stool(m, BLUE)
    pelvis, chest, neck = (0, 0.46, -0.03), (0, 0.88, -0.02), (0, 0.93, -0.01)
    torso(m, pelvis, chest, neck, BLUE_GREY, BLACK, width=0.95, tunic=True)
    for s in (-1, 1):
        leg(m, (s * 0.09, 0.42, -0.02), (s * 0.11, 0.48, 0.33), (s * 0.12, 0.095, 0.37), BLACK, "sandal",
            knee_ball=True, hip_ball=True)
    arm(m, (-0.19, 0.87, -0.02), (-0.24, 0.62, 0.08), (-0.14, 0.53, 0.28), BLUE_GREY, "long", hand_dir=(0.1, -0.3, 1),
        ball=True)
    arm(m, (0.19, 0.87, -0.02), (0.34, 0.7, 0.1), (0.33, 0.93, 0.18), BLUE_GREY, "long", hand_dir=(0.05, 1, 0.1),
        ball=True, palm=(1, 0, 0))
    # Folding paper fan opened above her fist, turned toward her face, pleated.
    pivot = V((0.34, 1.02, 0.19))
    normal = V((-0.35, 0.0, 0.94)).normalized()
    side = V((0, 1, 0)).cross(normal).normalized()
    up = normal.cross(side)
    n = 8
    pts = [pivot]
    for i in range(n + 1):
        a = math.radians(-50 + 120 * i / n)
        pts.append(pivot + (up * math.cos(a) + side * math.sin(a)) * 0.24 + normal * (0.015 if i % 2 else -0.015))
    m.add(plate(pts, 0.008), RED)
    m.add(loft([(pivot - up * 0.07, 0.012, 0.012), (pivot + up * 0.02, 0.012, 0.012)], 4), BROWN)
    head(m, neck, pitch=4, yaw=12, hair="bun", hair_col=METAL, female=True)
    return m


FIGURES = [ped01, ped02, ped03, ped04, ped05, ped06, ped07, ped08]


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
    """Preview only (after export and save): palette material, ground, sun; the lineup and each figure alone."""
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
    for obj in objs:
        obj.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=40)
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("Ground")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.33, 0.3, 1)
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

    def shot(path, eye, target, lens, res):
        scene.render.resolution_x, scene.render.resolution_y = res
        cam.data.lens = lens
        cam.location = to_blender(eye)
        cam.rotation_euler = (V(to_blender(target)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, path)
        bpy.ops.render.render(write_still=True)

    for i, obj in enumerate(objs):
        obj.location = to_blender((-(i - 3.5) * 1.6, 0, 0))   # Ped01 on the viewer's left
    shot("people_lineup.png", (0.0, 2.4, 11.5), (0, 0.75, 0), 32, (1800, 700))
    for obj in objs:
        for o in objs:
            o.hide_render = o is not obj
        obj.location = (0, 0, 0)
        shot(f"{obj.name}_front34.png", (1.6, 1.5, 3.1), (0, 0.85, 0), 42, (700, 800))
        shot(f"{obj.name}_side.png", (3.5, 1.3, 0.3), (0, 0.85, 0), 42, (700, 800))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = []
    report = []
    for make in FIGURES:
        model = make()
        print(model.name, "triangles by part:", model.tally)
        obj = model.build()
        tris = len(obj.data.polygons)
        assert tris <= MAX_TRIS, f"{obj.name} has {tris} triangles (budget {MAX_TRIS})"
        export(obj)
        objs.append(obj)
        xs = [v.co.x for v in obj.data.vertices]
        ys = [v.co.y for v in obj.data.vertices]
        zs = [v.co.z for v in obj.data.vertices]
        report.append(f"{obj.name}: {tris} tris, {max(xs) - min(xs):.2f} w x {max(ys) - min(ys):.2f} d "
                      f"x {max(zs):.2f} h, min y {min(zs):.3f}")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("PEOPLE\n" + "\n".join(report))
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


main()
