"""Character kit: builds segmented, poseable low-poly people in the office boss's style from a short description.

Imported by RawAssets/Characters/build_cast.py (run that one in Blender). A character is eleven parts with the boss's
joint layout (<Name>Hips, Torso, Head, UpperArmL/R, ForearmL/R, ThighL/R, ShinL/R), each its own mesh with its
origin at the joint it rotates about, exported to Assets/Art/Models/Characters/<Name><Part>.fbx, plus
RawAssets/Characters/<name>_joints.json (same schema as boss_joints.json). At rest it stands on y 0 facing Unity +Z,
arms hanging; its left is Unity -X. Same conventions as build_boss_office.py: Unity coordinates (metres, Y up)
converted by to_blender(), no materials, each face's UVs point at one swatch of Assets/Art/Textures/Palette.png.

Every shape is authored in the boss's frame (a 1.77 m man) and then scaled by height / 1.77; the head is scaled less
(head_scale, default (height / 1.77) ** 0.4) so shorter people get the slightly big, friendly head of the style.

Example:
    Character("Thao", height=1.62, build="slim", sex="female", hair="bun", hair_colour=BLACK,
              top="blouse", top_colour=WHITE, bottom="trousers", bottom_colour=NAVY, feet="shoes",
              accessories={"glasses": BLACK, "tablet": DARK, "watch": METAL})
"""
import json
import math
import os
import sys
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Characters")
CHAR_DIR = os.path.join(ROOT, "RawAssets", "Characters")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, YELLOW, MINT, PINK, BLUE_GREY, CONCRETE, GLASS, METAL = 0, 1, 2, 3, 4, 5, 6, 7
RED, GOLD, BLUE, GREEN, TARP_BLUE, ORANGE, STOOL_RED, BROWN = 8, 9, 10, 11, 12, 13, 14, 15
DARK, ASPHALT_WET, WHITE, CURB, TILE, LEAF, LEAF_DARK, BLACK = 16, 17, 18, 19, 20, 21, 22, 23
SKY, OVERCAST, STORM, DUSK, NAVY, COAT_BLUE, COAT_YELLOW, SKIN = 24, 25, 26, 27, 28, 29, 30, 31

PARTS = ["Hips", "Torso", "Head", "UpperArmL", "ForearmL", "UpperArmR", "ForearmR", "ThighL", "ShinL", "ThighR",
         "ShinR"]
PARENT = {"Hips": None, "Torso": "Hips", "Head": "Torso", "UpperArmL": "Torso", "ForearmL": "UpperArmL",
          "UpperArmR": "Torso", "ForearmR": "UpperArmR", "ThighL": "Hips", "ShinL": "ThighL", "ThighR": "Hips",
          "ShinR": "ThighR"}
MAX_TRIS = 2500


# ---------------------------------------------------------------- helpers (copied from build_boss_office.py)

def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


def bevel(bm, width, min_angle=35.0):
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


class Model:
    """Collects single-colour parts into one mesh (authored in world rest-pose coordinates); build() moves the
    origin to `origin` (the part's joint)."""

    def __init__(self, name, origin=(0, 0, 0)):
        self.name = name
        self.origin = Vector(origin)
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("swatch")

    def add(self, part, colour):
        vmap = {v: self.bm.verts.new(v.co.copy()) for v in part.verts}
        for f in part.faces:
            self.bm.faces.new([vmap[v] for v in f.verts])[self.col] = colour
        part.free()

    def build(self):
        bm = self.bm
        coplanar.resolve(bm, self.col, 1, None)   # parts posed at run time: any face can turn up or down
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for v in bm.verts:
            v.co = to_blender(v.co - self.origin)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)   # to_blender() mirrors, which turns faces inside out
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


M = Matrix(((-1, 0, 0), (0, 0, -1), (0, 1, 0)))   # to_blender() as a matrix


def unity_rotation(euler):
    """Quaternion.Euler(x, y, z) as a matrix in Unity space (Z, then X, then Y), converted to Blender space."""
    x, y, z = (math.radians(a) for a in euler)
    r = Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")
    return M @ r @ M.transposed()


def export(obj, name=None):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, (name or obj.name) + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


# ---------------------------------------------------------------- new helpers

def front_z(rings, sides, phase, x, y):
    """Front surface z of a vertical loft (rings ordered by height) at (x, y), polygon-exact."""
    y = min(max(y, rings[0][0][1]), rings[-1][0][1])
    for (c0, u0, w0), (c1, u1, w1) in zip(rings, rings[1:]):
        if c0[1] <= y <= c1[1]:
            f = 0.0 if c1[1] == c0[1] else (y - c0[1]) / (c1[1] - c0[1])
            cz, ru, rw = c0[2] + (c1[2] - c0[2]) * f, u0 + (u1 - u0) * f, w0 + (w1 - w0) * f
            break
    pts = [(ru * math.cos(phase + 2 * math.pi * k / sides), cz - rw * math.sin(phase + 2 * math.pi * k / sides))
           for k in range(sides)]   # the loft's w axis is -Z for a vertical tube
    best = cz
    for (xa, za), (xb, zb) in zip(pts, pts[1:] + pts[:1]):
        if min(xa, xb) <= x <= max(xa, xb) and xa != xb:
            best = max(best, za + (zb - za) * (x - xa) / (xb - xa))
    return best


def flower(centre, normal, radius, petals=5):
    """A flat star-shaped print (petals points) lying on a surface, facing `normal`."""
    bm = bmesh.new()
    rot = Vector((0, 0, 1)).rotation_difference(Vector(normal)).to_matrix()
    verts = []
    for i in range(petals * 2):
        r = radius if i % 2 == 0 else radius * 0.42
        a = math.pi * i / petals
        verts.append(bm.verts.new(Vector(centre) + rot @ Vector((r * math.cos(a), r * math.sin(a), 0))))
    bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces[0].normal.dot(Vector(normal)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm


def sprinkle(m, part, colours, count, seed, radius=0.03):
    """Adds `count` flower prints in `colours` scattered over `part` (a bmesh about to be added to m)."""
    rng = random.Random(seed)
    faces = [f for f in part.faces if f.calc_area() > 1e-5 and abs(f.normal.y) < 0.8]
    if not faces:
        return
    weights = [f.calc_area() for f in faces]
    for i in range(count):
        f = rng.choices(faces, weights)[0]
        c = f.calc_center_median()
        p = c.lerp(rng.choice(f.verts).co, rng.uniform(0.0, 0.6))
        m.add(flower(p + f.normal * 0.004, f.normal, radius), colours[i % len(colours)])


def scale_part(m, k, origin):
    for v in m.bm.verts:
        v.co *= k
    m.origin = Vector(origin) * k


# ---------------------------------------------------------------- the character

BUILDS = {"slim": 0.9, "average": 1.0, "stout": 1.12}

# Torso rings (y, z, half-width, half-depth) in the boss frame. Male = the boss's shirt.
TORSO_M = [(0.975, 0.022, 0.185, 0.145), (1.005, 0.025, 0.19, 0.152), (1.08, 0.048, 0.206, 0.178),
           (1.19, 0.04, 0.207, 0.168), (1.31, 0.01, 0.212, 0.14), (1.40, -0.01, 0.20, 0.115),
           (1.455, -0.01, 0.10, 0.075), (1.47, -0.01, 0.07, 0.06)]
TORSO_F = [(0.975, 0.008, 0.158, 0.118), (1.005, 0.008, 0.152, 0.112), (1.08, 0.008, 0.138, 0.102),
           (1.17, 0.018, 0.148, 0.11), (1.25, 0.034, 0.165, 0.128), (1.32, 0.014, 0.172, 0.116),
           (1.40, -0.01, 0.175, 0.098), (1.455, -0.01, 0.085, 0.065), (1.47, -0.01, 0.06, 0.052)]
HIPS_M = [(0.79, 0.0, 0.06, 0.05), (0.83, 0.0, 0.17, 0.12), (0.92, 0.012, 0.19, 0.142), (0.985, 0.022, 0.194, 0.155),
          (1.0, 0.022, 0.19, 0.15)]
HIPS_F = [(0.79, 0.0, 0.06, 0.05), (0.83, 0.0, 0.165, 0.12), (0.90, 0.005, 0.182, 0.135),
          (0.96, 0.008, 0.168, 0.124), (1.0, 0.008, 0.158, 0.116)]
HEAD_M = [(1.495, 0.04, 0.045, 0.035), (1.515, 0.025, 0.092, 0.092), (1.58, 0.012, 0.112, 0.112),
          (1.645, 0.005, 0.112, 0.113), (1.70, -0.005, 0.086, 0.094), (1.722, -0.005, 0.0, 0.0)]
HEAD_F = [(1.50, 0.035, 0.04, 0.03), (1.52, 0.022, 0.086, 0.086), (1.58, 0.01, 0.106, 0.107),
          (1.645, 0.004, 0.108, 0.11), (1.70, -0.005, 0.086, 0.093), (1.725, -0.005, 0.0, 0.0)]


def rings_of(table, gx=1.0, gz=1.0):
    return [((0, y, z), ru * gx, rw * gz) for y, z, ru, rw in table]


class Character:
    """A description of one person. Colours are palette swatch indices.

    sex: "male" | "female" (body shape); build: "slim" | "average" | "stout"
    hair: "short_side" | "long" | "bun" | "bob" | "buzz" | "grey_short" | "perm" | None
    top: "shirt" | "blouse" | "aodai" | "singlet" | "tshirt" | "dobo" (matching patterned house top)
    bottom: "trousers" | "skirt" | "shorts" | "dobo" (loose ankle-length house trousers)
    feet: "shoes" | "sandals" | "slippers"
    belly: 0..1, a fuller middle (older or heavier people)
    pattern: optional list of print colours sprinkled over a "dobo" top and bottom
    accessories: {name: colour} with names glasses, watch (on the left wrist), apron, tablet (left hand),
        ladle (right hand), lanyard, bag (shoulder bag), clip (hair clip), helmet (half-face), belt, tie,
        cap (peaked uniform cap), epaulettes, umbrella (folded, right hand, tip on the ground),
        tray (right hand, held upright against the thigh; flat on the palm in the carry pose)
    mouth_shape: "smile" (wide grin with upturned corners) | "small" (small rosy lips); default small for women
    face_width, nose: scale the head's width and the nose size (1 = the default face); brow_tilt: degrees the
        brows slope (positive lifts the outer ends; default 8 for women, 0 for men) — vary these so faces differ;
        chin: 0 = the default narrow chin, whose underside (mouth included) faces down and shades dark;
        1 = a full chin facing forward, so the lower face stays lit (keeps women's faces from reading as stubble)
    """

    def __init__(self, name, height=1.70, build="average", sex="male", skin=SKIN, hair="short_side",
                 hair_colour=BLACK, top="shirt", top_colour=WHITE, bottom="trousers", bottom_colour=DARK,
                 feet="shoes", feet_colour=BLACK, pattern=None, accessories=None, head_scale=None, seed=1,
                 mouth=BROWN, blush=False, belly=0.0, mouth_shape=None, face_width=1.0, nose=1.0, brow_tilt=None,
                 chin=0.0):
        self.name, self.sex, self.skin = name, sex, skin
        self.female = sex == "female"
        self.k = height / 1.77
        self.g = BUILDS[build]
        self.hs = head_scale or self.k ** 0.4
        self.hair, self.hair_colour = hair, hair_colour
        self.top, self.top_colour = top, top_colour
        self.bottom, self.bottom_colour = bottom, bottom_colour
        self.feet, self.feet_colour = feet, feet_colour
        self.pattern = pattern
        self.acc = dict(accessories or {})
        self.seed = seed
        self.mouth, self.blush = mouth, blush
        self.mouth_shape = mouth_shape or ("small" if self.female else "smile")
        self.face_width, self.nose, self.chin = face_width, nose, chin
        self.brow_tilt = (8 if self.female else 0) if brow_tilt is None else brow_tilt
        self.seated_skirt = False   # set by the pillion builder: the skirt drapes over the thighs instead
        g = self.g
        if self.female:
            sh, el, wr = 0.178 + 0.04 * (g - 1), 0.212 + 0.07 * (g - 1), 0.226 + 0.08 * (g - 1)
            hp, kn, an = 0.09 + 0.03 * (g - 1), 0.086, 0.086
        else:
            sh, el, wr = 0.215 + 0.06 * (g - 1), 0.262 + 0.12 * (g - 1), 0.283 + 0.12 * (g - 1)
            hp, kn, an = 0.098 + 0.03 * (g - 1), 0.105, 0.103
        self.pelvis, self.waist, self.neck = (0.0, 0.95, 0.0), (0.0, 1.03, 0.0), (0.0, 1.455, -0.01)
        self.side = {}
        for s in (-1, 1):
            self.side[s] = {"shoulder": Vector((s * sh, 1.405, -0.015)), "elbow": Vector((s * el, 1.14, -0.025)),
                            "wrist": Vector((s * wr, 0.90, 0.005)), "hip": Vector((s * hp, 0.88, 0.0)),
                            "knee": Vector((s * kn, 0.49, 0.012)), "ankle": Vector((s * an, 0.095, 0.0))}
        self.torso_rings = rings_of(TORSO_F if self.female else TORSO_M, g, g)
        if belly:   # a fuller middle: widest and most forward around the navel
            for i, (c, ru, rw) in enumerate(self.torso_rings):
                w = max(0.0, 1.0 - abs(c[1] - 1.08) / 0.17) * belly
                self.torso_rings[i] = ((0, c[1], c[2] + 0.02 * w), ru * (1 + 0.1 * w), rw * (1 + 0.2 * w))
        self.hips_rings = rings_of(HIPS_F if self.female else HIPS_M, g, g)

    # ------------------------------------------------------------ joints (boss frame; scaled by k on output)

    def joints(self):
        j = {"Hips": (self.pelvis, None), "Torso": (self.waist, "Hips"), "Head": (self.neck, "Torso")}
        for side, s in (("L", -1), ("R", 1)):
            d = self.side[s]
            j["UpperArm" + side] = (tuple(d["shoulder"]), "Torso")
            j["Forearm" + side] = (tuple(d["elbow"]), "UpperArm" + side)
            j["Thigh" + side] = (tuple(d["hip"]), "Hips")
            j["Shin" + side] = (tuple(d["knee"]), "Thigh" + side)
        return {self.name + p: (tuple(c * self.k for c in pos), self.name + par if par else None)
                for p, (pos, par) in j.items()}

    def model(self, part, joint):
        return Model(self.name + part, joint)

    def finish(self, m, joint):
        scale_part(m, self.k, joint)
        return m.build()

    def torso_front(self, x, y):
        return front_z(self.torso_rings, 10, math.pi / 10, x, y)

    def prints(self, m, part, count, base):
        if self.pattern:
            sprinkle(m, part, self.pattern, count, self.seed + count + len(m.bm.faces))
        m.add(part, base)

    # ------------------------------------------------------------ parts

    def hips(self):
        m = self.model("Hips", self.pelvis)
        b, bc = self.bottom, self.bottom_colour
        rings = self.hips_rings
        if b == "skirt":
            # Waistband, then a pleated skirt to just above the knee (or draped over the thighs when seated).
            m.add(loft([(c, ru, rw) for c, ru, rw in rings[2:]], 10, phase=math.pi / 10), bc)
            if self.seated_skirt:   # seated: the skirt is draped over the thighs (see thigh())
                m.add(loft(rings, 10, phase=math.pi / 10), bc)
            else:
                top_y = rings[-2][0][1]
                hem_y = 0.55
                skirt = loft([((0, top_y, 0.008), rings[-2][1] * 1.02, rings[-2][2] * 1.04),
                              ((0, 0.86, 0.01), 0.205 * self.g, 0.15 * self.g),
                              ((0, hem_y, 0.012), 0.25 * self.g, 0.185 * self.g)], 16, caps=False)
                for v in skirt.verts:   # pleats: alternate corners in and out below the waist
                    if v.co.y < 0.9:
                        a = math.atan2(v.co.z, v.co.x)
                        f = 1 + 0.07 * math.cos(8 * a) * (0.9 - v.co.y) / 0.35
                        v.co.x *= f
                        v.co.z = 0.012 + (v.co.z - 0.012) * f
                bmesh.ops.recalc_face_normals(skirt, faces=skirt.faces)
                inner = skirt.copy()   # a back face so the open hem shows the inside, not a hole
                bmesh.ops.reverse_faces(inner, faces=inner.faces)
                for v in inner.verts:
                    v.co.x *= 0.985
                    v.co.z *= 0.985
                m.add(skirt, bc)
                m.add(inner, bc)
                m.add(loft([((0, 0.79, 0.0), 0.05, 0.04), ((0, 0.86, 0.0), 0.15, 0.11),
                            ((0, 0.93, 0.0), 0.16, 0.115)], 8), SKIN)   # seat inside the skirt
        else:
            loose = 1.04 if b == "dobo" else 1.0
            part = loft([(c, ru * loose, rw * loose) for c, ru, rw in rings], 10, phase=math.pi / 10)
            self.prints(m, part, 4 if b == "dobo" else 0, bc)
        if self.top in ("tshirt", "dobo", "singlet") and not self.seated_skirt:   # untucked hem over the waist
            c = self.top_colour
            hem = loft([((0, 0.86, rings[2][0][2]), rings[2][1] * 1.08, rings[2][2] * 1.1),
                        ((0, 1.0, rings[-1][0][2]), rings[-1][1] * 1.06, rings[-1][2] * 1.08)], 10,
                       phase=math.pi / 10)
            self.prints(m, hem, 2 if self.top == "dobo" else 0, c)
        elif self.top == "aodai":
            # Tunic flaps, front and back, falling from the waist to the shins; slit up the sides.
            for zs in (1, -1):
                zf = rings[2][0][2] + zs * rings[2][2] * 1.02
                flap = loft([((0, 0.99, zf), 0.15 * self.g, 0.012), ((0, 0.85, zf + zs * 0.02), 0.16 * self.g, 0.012),
                             ((0, 0.25, zf + zs * 0.07), 0.19 * self.g, 0.012)], 6, phase=math.pi / 6)
                m.add(flap, self.top_colour)
        elif self.bottom != "skirt" and ("belt" in self.acc or self.top == "shirt"):
            c = rings[-2][0]
            m.add(loft([((0, 0.962, c[2] + 0.004), rings[-2][1] * 1.05, rings[-2][2] * 1.1),
                        ((0, 1.002, c[2] + 0.004), rings[-2][1] * 1.05, rings[-2][2] * 1.1)], 10,
                       phase=math.pi / 10), self.acc.get("belt", BLACK))
            if not self.female:
                zf = c[2] + rings[-2][2] * 1.1
                m.add(box((-0.033, 0.966, zf - 0.02), (0.033, 0.998, zf + 0.002), 0.006), GOLD)
        if "apron" in self.acc:
            zf = rings[-1][0][2] + rings[-1][2] * 1.12
            m.add(profile([(zf, 1.0), (zf + 0.012, 1.0), (zf + 0.05, 0.52), (zf + 0.038, 0.52)],
                          lambda z, y: 0.15 * self.g + 0.03 * (1.0 - y)), self.acc["apron"])
        return self.finish(m, self.pelvis)

    def torso(self):
        m = self.model("Torso", self.waist)
        t, tc = self.top, self.top_colour
        rings = self.torso_rings
        body = loft(rings, 10, phase=math.pi / 10)
        if t == "singlet":   # bare shoulders and upper chest: skin above the neckline, the singlet below
            self.prints(m, body, 0, tc)
            sh = rings[5]
            m.add(loft([((0, 1.34, rings[4][0][2] - 0.003), rings[4][1] * 0.82, rings[4][2] * 0.6),
                        (sh[0], sh[1] * 0.98, sh[2] * 1.02), ((0, 1.46, -0.01), 0.075, 0.062)], 10,
                       phase=math.pi / 10), self.skin)
        else:
            self.prints(m, body, 7 if t == "dobo" else 0, tc)
        fz = self.torso_front
        if t == "shirt":
            for s in (-1, 1):
                collar = profile([(0.0, 1.475), (fz(0, 1.44) + 0.02, 1.435), (fz(0, 1.42) + 0.012, 1.395),
                                  (-0.01, 1.43)], lambda z, y: 0.022)
                m.add(rotate(move(collar, (s * 0.05, 0, 0)), (s * 0.05, 1.44, 0.05), "Y", s * 25), tc)
            m.add(box((-0.15, 1.24, fz(-0.11, 1.28) - 0.045), (-0.075, 1.32, fz(-0.11, 1.28) + 0.005)), tc)
        elif t in ("blouse", "dobo"):   # a rounded collar lying on the shoulders either side of the front
            for s in (-1, 1):
                z0 = fz(s * 0.04, 1.42)
                collar = profile([(z0 - 0.07, 1.47), (z0 + 0.012, 1.45), (z0 + 0.012, 1.40), (z0 - 0.03, 1.415)],
                                 lambda z, y: 0.032)
                m.add(rotate(move(collar, (s * 0.045, 0, 0)), (s * 0.045, 1.44, 0.04), "Y", s * 30),
                      self.acc.get("collar", WHITE if t == "blouse" else tc))
            if t == "dobo":
                for y in (1.32, 1.22, 1.12):   # buttons
                    z = fz(0, y)
                    m.add(box((-0.01, y - 0.01, z - 0.004), (0.01, y + 0.01, z + 0.006)), WHITE)
        elif t == "aodai":   # mandarin collar
            m.add(loft([((0, 1.44, -0.008), 0.068, 0.058), ((0, 1.50, -0.006), 0.066, 0.056)], 8), tc)
        elif t == "tshirt":
            m.add(loft([((0, 1.445, -0.01), 0.088, 0.07), ((0, 1.47, -0.01), 0.072, 0.06)], 10,
                       phase=math.pi / 10), tc)
        if "tie" in self.acc:
            ys = [1.41, 1.36, 1.28, 1.20, 1.13, 1.10, 1.075]
            widths = [0.022, 0.028, 0.034, 0.040, 0.044, 0.044, 0.0]
            wmap = dict(zip(ys, widths))
            outer = [(fz(0, y) + 0.012, y) for y in ys]
            inner = [(fz(0, y) - 0.004, y) for y in reversed(ys)]
            m.add(profile(outer + inner, lambda z, y: max(wmap[y], 0.004)), self.acc["tie"])
        if "lanyard" in self.acc:
            c = self.acc["lanyard"]
            for s in (-1, 1):
                m.add(loft([((s * 0.06, 1.46, -0.03), 0.007, 0.004), ((s * 0.07, 1.42, fz(s * 0.07, 1.42) + 0.004),
                                                                       0.007, 0.004),
                            ((s * 0.012, 1.25, fz(s * 0.012, 1.25) + 0.006), 0.007, 0.004)], 4), c)
            z = fz(0, 1.2) + 0.008
            m.add(box((-0.035, 1.14, z - 0.004), (0.035, 1.24, z + 0.004)), WHITE)
            m.add(box((-0.025, 1.19, z + 0.003), (0.025, 1.22, z + 0.006)), c)
        if "epaulettes" in self.acc:   # stiff shoulder boards from the collar to the shoulder, button at the neck end
            c = self.acc["epaulettes"]
            for s in (-1, 1):
                a, b = Vector((s * 0.1, 1.452, -0.012)), Vector((s * 0.205 * self.g, 1.418, -0.012))
                m.add(loft([(a, 0.04, 0.011), (b, 0.042, 0.011)], 4, ref=(0, 0, 1), phase=math.pi / 4), c)
                m.add(box((s * 0.12 - 0.008, 1.452, -0.02), (s * 0.12 + 0.008, 1.468, -0.004)), GOLD)
        if "bag" in self.acc:   # cross-body strap from the right shoulder to a small bag at the left hip
            c = self.acc["bag"]
            pts = [(0.13, 1.45, -0.02), (0.10, 1.38, fz(0.10, 1.38) + 0.006), (0.0, 1.27, fz(0.0, 1.27) + 0.008),
                   (-0.1, 1.15, fz(-0.1, 1.15) + 0.008), (-0.165 * self.g, 1.0, 0.07)]
            m.add(loft([(p, 0.009, 0.006) for p in pts], 4), c)
            zb = 0.12 * self.g
            m.add(box((-0.215 * self.g, 0.83, zb - 0.025), (-0.09 * self.g, 0.97, zb + 0.025), 0.012), c)
            m.add(box((-0.215 * self.g, 0.92, zb + 0.02), (-0.09 * self.g, 0.975, zb + 0.032)), c)   # flap
            m.add(box((-0.162 * self.g, 0.905, zb + 0.026), (-0.142 * self.g, 0.925, zb + 0.036)), GOLD)
        if "apron" in self.acc:
            c = self.acc["apron"]
            ys = (1.30, 1.22, 1.14, 1.06, 1.0)   # the bib follows the chest, flaring a little towards the waist
            flare = [0.014 * (1.30 - y) / 0.3 for y in ys]
            m.add(profile([(fz(0, max(y, 1.02)) + 0.016 + d, y) for y, d in zip(ys, flare)]
                          + [(fz(0, max(y, 1.02)) + 0.004 + d, y) for y, d in reversed(list(zip(ys, flare)))],
                          lambda z, y: 0.11 * self.g), c)
            for s in (-1, 1):
                m.add(loft([((s * 0.1, 1.30, fz(s * 0.1, 1.30) + 0.008), 0.006, 0.006), ((s * 0.05, 1.47, -0.02),
                                                                                        0.006, 0.006)], 4), c)
        return self.finish(m, self.waist)

    def head(self):
        m = self.model("Head", self.neck)
        f = self.female
        rings = rings_of(HEAD_F if f else HEAD_M)
        if self.chin:
            (c, ru, rw), (_, ru1, rw1) = rings[0], rings[1]
            rings[0] = ((0, c[1] - 0.022 * self.chin, c[2]), ru + (0.75 * ru1 - ru) * self.chin,
                        rw + (0.8 * rw1 - rw) * self.chin)   # lower too, or the loft tilts it into a shelf
        hz = lambda x, y: front_z(rings, 10, math.pi / 10, x, y)   # noqa: E731
        m.add(loft(rings, 10, phase=math.pi / 10), self.skin)
        for s in (-1, 1):
            m.add(ellipsoid((s * (0.105 if f else 0.112), 1.60, -0.005), (0.016 if f else 0.018, 0.03, 0.022), 6, 4),
                  self.skin)
        nz = hz(0, 1.58)
        nose = profile([(nz - 0.012, 1.605), (nz + 0.012, 1.574), (nz + 0.009, 1.564), (nz - 0.012, 1.562)],
                       lambda z, y: 0.008 + 0.007 * (1.605 - y) / 0.045) if f else \
            profile([(0.11, 1.615), (0.148, 1.575), (0.142, 1.56), (0.11, 1.555)],
                    lambda z, y: 0.012 + 0.012 * (1.61 - y) / 0.055)
        if self.nose != 1.0:   # grow or shrink about where the nose meets the face
            piv = Vector((0, 1.585, nz - 0.012 if f else 0.11))
            for v in nose.verts:
                v.co = piv + (v.co - piv) * self.nose
        m.add(nose, self.skin)
        # Eyes, brows and a smile set onto the face surface.
        ex = 0.045 if f else 0.047
        for s in (-1, 1):
            cx = s * ex
            z = hz(cx, 1.615)
            if f:
                m.add(box((cx - 0.011, 1.598, z - 0.012), (cx + 0.011, 1.632, z + 0.004)), BLACK)
                m.add(box((cx + s * 0.002 - 0.004, 1.620, z + 0.003), (cx + s * 0.002 + 0.004, 1.628, z + 0.006)),
                      WHITE)                                                                     # eye sparkle
                m.add(rotate(box((cx - 0.026, 1.656, hz(cx, 1.66) - 0.012), (cx + 0.022, 1.664, hz(cx, 1.66) + 0.004)),
                             (cx, 1.66, 0.1), "Z", -s * self.brow_tilt), self.hair_colour if self.hair_colour != METAL else DARK)
            else:
                m.add(box((cx - 0.008, 1.604, z - 0.01), (cx + 0.008, 1.626, z + 0.004)), BLACK)
                brow = box((cx - 0.034, 1.652, hz(cx, 1.657) - 0.012), (cx + 0.030, 1.662, hz(cx, 1.657) + 0.005))
                if self.brow_tilt:
                    rotate(brow, (cx, 1.657, 0.1), "Z", -s * self.brow_tilt)
                m.add(brow, self.hair_colour if self.hair_colour != METAL else DARK)
            if self.blush:
                bz = hz(s * 0.068, 1.565)
                m.add(rotate(ellipsoid((s * 0.068, 1.565, bz - 0.004), (0.018, 0.011, 0.008), 6, 3), (s * 0.068, 1.565, bz),
                             "Y", s * 35), PINK)
        mz = hz(0, 1.532)
        if self.mouth_shape == "small":   # small rosy lips standing just proud of the face, no dark gap
            m.add(ellipsoid((0, 1.531, mz - 0.001), (0.0135, 0.0055, 0.006), 6, 3), self.mouth)
        else:
            m.add(box((-0.02, 1.527, mz - 0.012), (0.02, 1.535, mz + 0.004)), self.mouth)
            for s in (-1, 1):   # upturned corners: a smile
                m.add(rotate(box((s * 0.016, 1.529, hz(s * 0.026, 1.533) - 0.012), (s * 0.034, 1.537, hz(s * 0.026, 1.533) + 0.003)),
                             (s * 0.02, 1.531, 0.1), "Z", s * 28), self.mouth)
        self.add_hair(m, f)
        if "glasses" in self.acc:
            c = self.acc["glasses"]
            for s in (-1, 1):
                cx = s * ex
                z = hz(cx, 1.615) + 0.012
                m.add(box((cx - 0.036, 1.592, z - 0.004), (cx + 0.036, 1.640, z + 0.004)), c)
                m.add(box((cx - 0.029, 1.598, z - 0.002), (cx + 0.029, 1.634, z + 0.006)), BLUE_GREY)
                m.add(box((cx - 0.008, 1.606, z - 0.016), (cx + 0.008, 1.626, z - 0.012)), BLACK)
                w = 0.106 if f else 0.112
                m.add(box((s * w - 0.004, 1.626, 0.015), (s * w + 0.004, 1.636, z)), c)
            z = hz(0, 1.62) + 0.01
            m.add(box((-0.01, 1.624, z - 0.004), (0.01, 1.632, z + 0.004)), self.acc["glasses"])
        if "helmet" in self.acc:
            c = self.acc["helmet"]
            m.add(loft([((0, 1.60, -0.02), 0.142, 0.15), ((0, 1.67, -0.015), 0.14, 0.148),
                        ((0, 1.735, -0.015), 0.11, 0.118), ((0, 1.77, -0.015), 0.055, 0.06),
                        ((0, 1.78, -0.015), 0.0, 0.0)], 10, phase=math.pi / 10), c)
            m.add(loft([((0, 1.60, -0.02), 0.144, 0.152), ((0, 1.622, -0.02), 0.144, 0.152)], 10,
                       phase=math.pi / 10), DARK)
            brim = [(0.10, 1.665), (0.185, 1.655), (0.19, 1.645), (0.10, 1.65)]
            m.add(profile(brim, lambda z, y: 0.115 - 0.4 * max(0.0, z - 0.12)), c)
            for s in (-1, 1):   # chin strap
                m.add(loft([((s * 0.112, 1.60, 0.0), 0.005, 0.006), ((s * 0.07, 1.50, 0.04), 0.005, 0.006),
                            ((0, 1.488, 0.045), 0.005, 0.006)], 4), BLACK)
        if "cap" in self.acc:   # a peaked uniform cap with a badge, sitting over short hair
            c = self.acc["cap"]
            m.add(loft([((0, 1.655, -0.012), 0.127, 0.131), ((0, 1.715, -0.014), 0.128, 0.134),
                        ((0, 1.765, -0.016), 0.112, 0.12), ((0, 1.78, -0.016), 0.0, 0.0)], 10, phase=math.pi / 10), c)
            m.add(profile([(0.095, 1.672), (0.205, 1.646), (0.205, 1.636), (0.095, 1.66)],
                          lambda z, y: 0.105 - 0.35 * max(0.0, z - 0.13)), BLACK)
            m.add(box((-0.016, 1.69, 0.112), (0.016, 1.725, 0.125)), GOLD)
        if self.face_width != 1.0:
            for v in m.bm.verts:
                v.co.x *= self.face_width
        # Chunky stylised head: scaled about the neck by 1.08 * head_scale (relative to the body scale k).
        sc = 1.08 * self.hs / self.k
        piv = Vector((0, self.neck[1] + 0.025, 0))
        base = Vector((0, self.neck[1], 0))
        for v in m.bm.verts:
            v.co = base + (v.co - piv) * sc
        top = base + (Vector((0, 1.52, 0)) - piv) * sc
        nr = (0.046 if f else 0.058) * min(1.0, sc / 1.08)
        m.add(loft([((0, 1.42, -0.01), nr, nr * 0.97), (top + Vector((0, 0, -0.005)), nr * 0.93, nr * 0.9)], 7),
              self.skin)
        return self.finish(m, self.neck)

    def add_hair(self, m, f):
        style, c = self.hair, self.hair_colour
        if not style:
            return
        fr = 0.95 if f else 1.0
        if style in ("short_side", "grey_short", "buzz"):
            pad = 0.006 if style == "buzz" else 0.0
            hair = loft([((0, 1.585, -0.02), 0.118 * fr - pad, 0.118 * fr - pad),
                         ((0, 1.665, -0.004), 0.121 * fr - pad, 0.125 * fr - pad),
                         ((0, 1.718, -0.01), 0.095 * fr - pad, 0.108 * fr - pad),
                         ((0, 1.748 - pad * 2, -0.012), 0.045, 0.055), ((0, 1.752 - pad * 2, -0.012), 0.0, 0.0)],
                        10, phase=math.pi / 10)
            for v in hair.verts:
                x, y, z = v.co
                if y < 1.6 and z > -0.03:
                    front = min(1.0, (z + 0.03) / 0.1)
                    sweep = max(0.0, min(1.0, (x + 0.06) / 0.16)) if style == "short_side" else 0.3
                    v.co.y = 1.6 + front * (0.095 - 0.03 * sweep + (0.012 if style != "short_side" else 0))
                    v.co.z -= 0.012
                if y > 1.65 and style == "short_side":
                    lift = max(0.0, min(1.0, (x + 0.07) / 0.12))
                    v.co.y += 0.022 * lift
                    if z > 0.05:
                        v.co.z += 0.008 * lift
            m.add(hair, c)
            return
        # Women's styles share a close cap with a fringe; long/bob/perm hang lower at the sides and back.
        low = {"long": 1.50, "bob": 1.52, "bun": 1.585, "perm": 1.55}[style]
        r = 1.0 if style != "perm" else 1.12
        cap = loft([((0, low, -0.03), 0.118 * r, 0.12 * r), ((0, 1.62, -0.012), 0.122 * r, 0.126 * r),
                    ((0, 1.672, -0.006), 0.118 * r, 0.124 * r), ((0, 1.72, -0.01), 0.094 * r, 0.104 * r),
                    ((0, 1.75, -0.012), 0.048 * r, 0.056 * r), ((0, 1.755, -0.012), 0.0, 0.0)], 10,
                   phase=math.pi / 10)
        fringe = {"bun": 1.672, "perm": 1.69}.get(style, 1.664)
        for v in cap.verts:
            x, y, z = v.co
            if z > 0.04 and abs(x) < 0.09 and y < fringe:   # open the face: the front edge becomes a fringe
                v.co.y = fringe
                v.co.z += 0.008
            if style == "bun" and y < 1.6 and z > -0.03:
                v.co.y = 1.6 + min(1.0, (z + 0.03) / 0.1) * 0.06
        if style == "perm":   # tight curls: a lumpy, puffed outline
            rng = random.Random(self.seed)
            for v in cap.verts:
                if v.co.y > low + 0.01:
                    d = Vector((v.co.x, 0, v.co.z + 0.01))
                    if d.length > 1e-4:
                        v.co += d.normalized() * rng.uniform(-0.006, 0.012)
        m.add(cap, c)
        if style == "long":   # a straight curtain down the back to the shoulder blades
            m.add(loft([((0, 1.62, -0.07), 0.112, 0.06), ((0, 1.5, -0.105), 0.115, 0.05),
                        ((0, 1.38, -0.13), 0.112, 0.035), ((0, 1.26, -0.135), 0.1, 0.026)], 8,
                       phase=math.pi / 8), c)
        elif style == "bun":
            m.add(ellipsoid((0, 1.735, -0.1), (0.058, 0.052, 0.052), 7, 4), c)   # high, so it shows from the front
        elif style == "perm":
            rng = random.Random(self.seed + 1)
            for i in range(9):   # round curls over the crown, the sides and the back
                a = math.pi * (0.92 + 1.16 * i / 8)   # sides and back only, never over the face
                ring = 0 if i % 3 else 1
                p = (0.115 * math.cos(a) * (0.75 if ring else 1.0), 1.63 + 0.075 * ring + 0.02 * (i % 2),
                     -0.015 + 0.12 * math.sin(a) * (0.75 if ring else 1.0))
                m.add(ellipsoid(p, (0.038, 0.034, 0.038), 4, 3), c)
            m.add(ellipsoid((0.0, 1.75, -0.015), (0.105, 0.035, 0.11), 5, 3), c)
        if "clip" in self.acc:
            m.add(rotate(box((-0.135, 1.66, 0.0), (-0.115, 1.69, 0.07), 0.005), (-0.125, 1.675, 0.035), "Z", -20),
                  self.acc["clip"])

    def upper_arm(self, side, s):
        d = self.side[s]
        sh, el = d["shoulder"], d["elbow"]
        m = self.model("UpperArm" + side, sh)
        af = 0.82 if self.female else 1.0
        t, tc = self.top, self.top_colour
        ar = 0.057 * af * self.g ** 0.5
        if t == "singlet":
            m.add(loft([(sh + Vector((0, 0.04, 0)), 0.0, 0.0), (sh + Vector((0, 0.03, 0)), ar * 0.8, ar * 0.9),
                        (sh, ar * 1.05, ar * 1.1), (el, 0.05 * af, 0.05 * af)], 8, phase=math.pi / 8), self.skin)
            return self.finish(m, sh)
        length = {"aodai": 1.05, "dobo": 0.75, "blouse": 0.45}.get(t, 0.56)
        puff = 1.12 if t == "blouse" else 1.0
        sr = 0.066 * af * self.g ** 0.5
        rings = [(sh + Vector((0, 0.05, 0)), 0.0, 0.0), (sh + Vector((0, 0.04, 0)), sr * 0.68, sr * 0.75),
                 (sh + Vector((0, 0.01, 0)), sr * puff, sr * 1.06 * puff),
                 (Vector(lerp(sh, el, 0.3)), sr * puff, sr * puff)]
        rings.append((Vector(lerp(sh, el, min(length, 1.0))), sr * (0.92 if length > 1 else 1.03),
                      sr * (0.92 if length > 1 else 0.97)))
        part = loft(rings, 8, phase=math.pi / 8)
        self.prints(m, part, 3 if t == "dobo" else 0, tc)
        if length <= 1.0:
            m.add(loft([(Vector(lerp(sh, el, 0.35)), ar, ar), (el, 0.05 * af, 0.05 * af)], 7), self.skin)
        return self.finish(m, sh)

    def forearm(self, side, s):
        d = self.side[s]
        el, wr = d["elbow"], d["wrist"]
        m = self.model("Forearm" + side, el)
        af = 0.82 if self.female else 1.0
        hf = 0.85 if self.female else 1.0
        sleeve = self.top == "aodai"
        c = self.top_colour if sleeve else self.skin
        m.add(ellipsoid(el, (0.045 * af, 0.045 * af, 0.045 * af), 7, 5), c)
        m.add(loft([(el, 0.05 * af, 0.05 * af), (lerp(el, wr, 0.5), 0.047 * af, 0.045 * af),
                    (wr, 0.037 * af * (1.1 if sleeve else 1.0), 0.038 * af * (1.1 if sleeve else 1.0))], 7), c)
        h = lambda dx, dy, dz: wr + Vector((dx, dy * hf, dz * hf))   # noqa: E731
        m.add(loft([(h(0, 0.01, 0), 0.026 * hf, 0.036 * hf), (h(0, -0.04, 0.005), 0.032 * hf, 0.05 * hf),
                    (h(0, -0.09, 0.01), 0.028 * hf, 0.046 * hf), (h(0, -0.115, 0.008), 0.014 * hf, 0.024 * hf)], 6),
              self.skin)
        m.add(loft([(h(-s * 0.008, -0.025, 0.035), 0.014 * hf, 0.014 * hf),
                    (h(-s * 0.012, -0.07, 0.052), 0.011 * hf, 0.011 * hf)], 5), self.skin)
        if s < 0 and "watch" in self.acc:
            dd = (el - wr).normalized()
            p = wr + dd * 0.035
            rr = 0.042 * af
            m.add(loft([(p - dd * 0.012, rr, rr), (p + dd * 0.012, rr, rr)], 8), self.acc["watch"])
            m.add(box((p.x - rr - 0.012, p.y - 0.018, p.z - 0.018), (p.x - rr + 0.004, p.y + 0.018, p.z + 0.018)),
                  self.acc["watch"])
        if s < 0 and "tablet" in self.acc:   # held flat against the side, in the hand
            p = h(0, -0.06, 0.03)
            m.add(box((p.x - 0.006 + s * 0.035, p.y - 0.12, p.z - 0.11), (p.x + 0.006 + s * 0.035, p.y + 0.13,
                                                                           p.z + 0.06), 0.004), self.acc["tablet"])
        if s > 0 and "ladle" in self.acc:   # a stainless ladle held in the fist, bowl down by the knee
            c = self.acc["ladle"]
            top = h(0, 0.0, 0.04)
            bot = h(0, -0.33, 0.07)
            m.add(loft([(top, 0.008, 0.008), (bot, 0.008, 0.008)], 5), c)
            bowl = ellipsoid((0, 0, 0), (0.048, 0.03, 0.048), 8, 4)
            for v in bowl.verts:   # a cup: flatten the top half
                if v.co.y > 0:
                    v.co.y *= 0.2
            m.add(move(bowl, bot + Vector((0, -0.01, 0.035))), c)
        if s > 0 and "umbrella" in self.acc:   # folded, crook in the fist, tip on the ground at rest
            c = self.acc["umbrella"]
            top, tip = h(0, -0.04, 0.035), Vector((wr.x, 0.03, wr.z + 0.035 * hf))
            m.add(loft([(top + Vector((0, 0.03, 0)), 0.009, 0.009), (tip, 0.006, 0.006)], 5), BLACK)
            m.add(loft([(lerp(top, tip, 0.16), 0.014, 0.014), (lerp(top, tip, 0.3), 0.034, 0.034),
                        (lerp(top, tip, 0.86), 0.012, 0.012)], 6), c)   # the furled canopy
            m.add(loft([(top + Vector((0, 0.03, 0)), 0.011, 0.011), (top + Vector((0, 0.075, 0.01)), 0.011, 0.011),
                        (top + Vector((0, 0.09, 0.045)), 0.011, 0.011), (top + Vector((0, 0.065, 0.07)), 0.011, 0.011)],
                       5), BROWN)   # crook handle above the fist
        if s > 0 and "tray" in self.acc:   # a round tray against the palm, upright at rest
            c = self.acc["tray"]
            p = h(-s * 0.04, -0.06, 0.02)
            m.add(loft([(p, 0.15, 0.15), (p + Vector((-s * 0.012, 0, 0)), 0.15, 0.15),
                        (p + Vector((-s * 0.016, 0, 0)), 0.128, 0.128)], 12), c)
        return self.finish(m, el)

    def thigh(self, side, s):
        d = self.side[s]
        hp, kn = d["hip"], d["knee"]
        m = self.model("Thigh" + side, hp)
        b = self.bottom
        f = 0.88 if self.female else 1.0
        g = self.g
        if b in ("trousers", "dobo"):
            loose = 1.06 if b == "dobo" else 1.0
            m.add(ellipsoid(hp + Vector((0, 0.01, 0)), (0.086 * f * g, 0.075, 0.09 * f * g), 8, 5), self.bottom_colour)
            part = loft([(hp, 0.096 * f * g * loose, 0.102 * f * g * loose),
                         (Vector(lerp(hp, kn, 0.5)), 0.086 * f * g * loose, 0.09 * f * g * loose),
                         (kn, 0.074 * f * g * loose, 0.076 * f * g * loose)], 8, phase=math.pi / 8)
            self.prints(m, part, 4 if b == "dobo" else 0, self.bottom_colour)
        elif self.seated_skirt:
            m.add(ellipsoid(hp + Vector((0, 0.01, 0)), (0.09 * f * g, 0.08, 0.095 * f * g), 8, 5), self.bottom_colour)
            m.add(loft([(hp, 0.1 * f * g, 0.104 * f * g), (Vector(lerp(hp, kn, 0.6)), 0.09 * f * g, 0.088 * f * g),
                        (kn + Vector((0, -0.02, 0.02)), 0.085 * f * g, 0.07 * f * g)], 8, phase=math.pi / 8),
                  self.bottom_colour)
        else:
            m.add(ellipsoid(hp + Vector((0, 0.01, 0)), (0.08 * f * g, 0.07, 0.085 * f * g), 8, 5),
                  self.bottom_colour if b == "shorts" else self.skin)
            m.add(loft([(hp, 0.088 * f * g, 0.094 * f * g), (Vector(lerp(hp, kn, 0.5)), 0.074 * f * g, 0.078 * f * g),
                        (kn, 0.058 * f, 0.06 * f)], 8, phase=math.pi / 8), self.skin)
            if b == "shorts":
                m.add(loft([(hp, 0.096 * f * g, 0.102 * f * g), (Vector(lerp(hp, kn, 0.55)), 0.086 * f * g,
                                                                  0.09 * f * g)], 8, phase=math.pi / 8),
                      self.bottom_colour)
        return self.finish(m, hp)

    def shin(self, side, s):
        d = self.side[s]
        kn, an = d["knee"], d["ankle"]
        m = self.model("Shin" + side, kn)
        b = self.bottom
        f = 0.88 if self.female else 1.0
        g = self.g ** 0.5
        if b == "trousers":
            m.add(ellipsoid(kn, (0.066 * f * g, 0.066, 0.068 * f * g), 8, 5), self.bottom_colour)
            m.add(loft([(kn, 0.073 * f * g, 0.075 * f * g), (Vector(lerp(kn, an, 0.55)), 0.064 * f * g, 0.066 * f * g),
                        (an + Vector((0, -0.01 if self.feet == "shoes" else 0.02, 0)), 0.067 * f * g, 0.069 * f * g)], 8,
                       phase=math.pi / 8), self.bottom_colour)
        elif b == "dobo":
            m.add(ellipsoid(kn, (0.07 * f * g, 0.066, 0.072 * f * g), 8, 5), self.bottom_colour)
            part = loft([(kn, 0.078 * f * g, 0.08 * f * g), (Vector(lerp(kn, an, 0.6)), 0.075 * f * g, 0.077 * f * g),
                         (an + Vector((0, 0.035, 0)), 0.074 * f * g, 0.076 * f * g)], 8, phase=math.pi / 8)
            self.prints(m, part, 3, self.bottom_colour)
        if b == "dobo":   # only the ankle shows below the loose trousers
            m.add(loft([(an + Vector((0, 0.09, 0)), 0.04 * f, 0.042 * f), (an + Vector((0, 0.03, 0)), 0.033 * f,
                                                                           0.036 * f)], 6), self.skin)
        if b in ("skirt", "shorts"):
            m.add(ellipsoid(kn, (0.052 * f * g, 0.055, 0.056 * f * g), 8, 5), self.skin)
            m.add(loft([(kn, 0.057 * f * g, 0.06 * f * g), (kn + (an - kn) * 0.35 + Vector((0, 0, -0.008)), 0.055 * f * g,
                                                             0.062 * f * g),
                        (an + Vector((0, 0.03, 0)), 0.033 * f, 0.036 * f)], 7), self.skin)
        sx = 0.88 if self.female else 1.0
        if self.feet == "shoes":
            shoe = profile([(-0.075, 0.0), (0.155, 0.0), (0.185, 0.025), (0.165, 0.07), (0.07, 0.092),
                            (-0.05, 0.105), (-0.085, 0.065)],
                           lambda z, y: (0.052 - 0.012 * max(0.0, (z - 0.05) / 0.13)) * sx, 0.012)
            for v in shoe.verts:
                v.co.z *= sx
                v.co.y *= sx
            m.add(move(shoe, (an.x, 0, an.z)), self.feet_colour)
        else:
            foot = profile([(-0.055, 0.016), (0.13, 0.016), (0.15, 0.028), (0.12, 0.05), (0.03, 0.07),
                            (-0.035, 0.1), (-0.06, 0.06)], lambda z, y: 0.038 - 0.006 * max(0.0, (z - 0.05) / 0.1),
                           0.008)
            sole = box((-0.04, 0.0, -0.068), (0.04, 0.018, 0.16), 0.006)
            for part in (foot, sole):
                for v in part.verts:
                    v.co.z *= sx
                    v.co.y *= sx if part is foot else 1.0
                    v.co.x *= sx
            m.add(move(foot, (an.x, 0, an.z)), self.skin)
            m.add(move(sole, (an.x, 0, an.z)), self.feet_colour)
            c = self.feet_colour
            if self.feet == "sandals":   # a toe strap and an ankle strap
                m.add(box((an.x - 0.042 * sx, 0.03, an.z + 0.06 * sx), (an.x + 0.042 * sx, 0.06, an.z + 0.085 * sx)),
                      c)
                m.add(box((an.x - 0.042 * sx, 0.05, an.z - 0.03 * sx), (an.x + 0.042 * sx, 0.08, an.z - 0.005 * sx)),
                      c)
            else:   # plastic flip-flop: a V strap
                for s2 in (-1, 1):
                    m.add(rotate(box((an.x - 0.006, 0.02, an.z + 0.02), (an.x + 0.006, 0.05, an.z + 0.11)),
                                 (an.x, 0.03, an.z + 0.11), "Y", s2 * 25), c)
        return self.finish(m, kn)

    # ------------------------------------------------------------ build and export

    def build(self):
        parts = {"Hips": self.hips(), "Torso": self.torso(), "Head": self.head()}
        for side, s in (("L", -1), ("R", 1)):
            parts["UpperArm" + side] = self.upper_arm(side, s)
            parts["Forearm" + side] = self.forearm(side, s)
            parts["Thigh" + side] = self.thigh(side, s)
            parts["Shin" + side] = self.shin(side, s)
        return {self.name + p: parts[p] for p in PARTS}

    def write_joints(self, path=None):
        joints = self.joints()
        out = []
        for p in PARTS:
            name = self.name + p
            joint, parent = joints[name]
            local = Vector(joint) - (Vector(joints[parent][0]) if parent else Vector())
            out.append({"name": name, "parent": parent, "joint": [round(c, 4) for c in joint],
                        "localPosition": [round(c, 4) for c in local]})
        path = path or os.path.join(CHAR_DIR, self.name.lower() + "_joints.json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"comment": "Unity coordinates (metres, Y up, facing +Z), rest pose. joint = world position of "
                                  "the part's origin; localPosition = joint relative to the parent's joint.",
                       "parts": out}, f, indent=2)
            f.write("\n")


def assemble(objs, joints):
    for name, (_, parent) in joints.items():
        if parent:
            objs[name].parent = objs[parent]
            objs[name].matrix_parent_inverse = Matrix.Identity(4)


def apply_pose(objs, joints, prefix, pose, root=(0, 0, 0)):
    """pose: {part (e.g. "UpperArmR"): Unity Euler degrees, local}; root offsets the whole character (Unity)."""
    for name, (joint, parent) in joints.items():
        offset = Vector(joint) - (Vector(joints[parent][0]) if parent else -Vector(root))
        rot = unity_rotation(pose.get(name[len(prefix):], (0, 0, 0)))
        objs[name].matrix_basis = Matrix.Translation(Vector(to_blender(offset))) @ rot.to_4x4()
    bpy.context.view_layer.update()
