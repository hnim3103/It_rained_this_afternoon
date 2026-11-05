"""Builds the level destination sets TechLobby (level 2) and GardenCafe (level 3) and exports one FBX per mesh.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Destinations/build_destinations.py [-- --preview <png dir>]

Writes RawAssets/Destinations/Destinations.blend and Assets/Art/Models/Destinations/<Name>.fbx. Same conventions as
RawAssets/Houses/build_tube_houses.py and RawAssets/Characters/build_boss_office.py: coordinates below are Unity's
(metres, Y up) converted by to_blender(), no materials, every face's UVs point at one swatch of
Assets/Art/Textures/Palette.png. Each set replaces a house slot: pivot at the bottom centre of its street line, facing
Unity +Z, body back to z = -10. <Set>Sign is a separate blank quad (UVs 0..1, u left to right as seen from the street,
origin at its centre) for the game's TextMeshPro text.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Destinations")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Destinations", "Destinations.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")
ATLAS = os.path.join(ROOT, "Assets", "Art", "Textures", "SignAtlas.png")   # preview only: text on the sign quads
PED = os.path.join(ROOT, "Assets", "Art", "Models", "People", "Ped03.fbx")
HOUSES = os.path.join(ROOT, "Assets", "Art", "Models", "Houses")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, YELLOW, MINT, PINK, BLUEGREY, STAIN, GLASS, METAL = range(8)
RED, SIGN_YELLOW, SIGN_BLUE, SIGN_GREEN, TARP_BLUE, TARP_ORANGE, STOOL, WOOD = range(8, 16)
DARK, WHITE, CURB, TILE, LEAF, LEAF_DARK, BLACK, SKY = 16, 18, 19, 20, 21, 22, 23, 24
ROOF_TILE, BULB = 27, 30
AXES = {"x": (2, 1), "y": (0, 2), "z": (0, 1)}   # profile (u, v) axes for each extrusion axis


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- free-form parts in Unity space (build_boss_office.py)

def bbox(lo, hi):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    size, centre = Vector(hi) - Vector(lo), (Vector(hi) + Vector(lo)) / 2
    for v in bm.verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + centre
    return bm


def loft(rings, sides, ref=(1, 0, 0), phase=0.0, caps=True):
    """A tube through rings of (centre, radius_u, radius_w); u follows `ref`, w completes the frame."""
    bm = bmesh.new()
    centres = [Vector(c) for c, _, _ in rings]
    loops = []
    for i, (c, ru, rw) in enumerate(rings):
        a, b = centres[max(i - 1, 0)], centres[min(i + 1, len(rings) - 1)]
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
    return bm


def ellipsoid(centre, radii, segments=5, rings=3):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0], v.co.z * radii[1], v.co.y * radii[2])) + Vector(centre)
    return bm


def bulb(centre, r):
    """Octahedron (8 tris): a faceted fairy-light bulb, a little taller than wide."""
    bm = bmesh.new()
    c = Vector(centre)
    vs = [bm.verts.new(c + Vector(d)) for d in ((r, 0, 0), (0, 0, r), (-r, 0, 0), (0, 0, -r))]
    top, bot = bm.verts.new(c + Vector((0, r * 1.3, 0))), bm.verts.new(c + Vector((0, -r * 1.3, 0)))
    for i in range(4):
        bm.faces.new((vs[i], vs[(i + 1) % 4], top))
        bm.faces.new((vs[(i + 1) % 4], vs[i], bot))
    return bm


def flat(poly, base, d, w, droop=0.0):
    """A leaf or blade: the outline poly (u across, v along) laid out from base along d, u along w, as two
    back-to-back faces (no sides); the tip sags by droop * (v / length)^2."""
    d = Vector(d).normalized()
    w = Vector(w)
    w = (w - d * w.dot(d)).normalized()
    n = d.cross(w)
    length = max(v for _, v in poly) or 1.0
    bm = bmesh.new()
    pts = [Vector(base) + d * v + w * u + Vector((0, -droop * (v / length) ** 2, 0)) for u, v in poly]
    top = [bm.verts.new(p + n * 0.002) for p in pts]
    bot = [bm.verts.new(p - n * 0.002) for p in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    return bm


def arc_shell(r_in, r_out, y0, top, a0, a1, segs):
    """A curved wall around the origin from angle a0 to a1 (radians from -Z toward +X); top(a) gives its height."""
    bm = bmesh.new()
    rows = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * k / segs
        s, c = math.sin(a), -math.cos(a)
        rows.append([bm.verts.new((s * r, y, c * r)) for r, y in ((r_out, y0), (r_out, top(a)), (r_in, top(a)),
                                                                     (r_in, y0))])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(4):
            bm.faces.new((r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return bm


def torus(centre, radius, tube, segs, sides):
    """A wheel ring in the XY plane (axis along Z)."""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        rad = Vector((math.cos(a), math.sin(a), 0))
        rings.append([bm.verts.new(Vector(centre) + rad * (radius + tube * math.cos(2 * math.pi * k / sides))
                                   + Vector((0, 0, tube * math.sin(2 * math.pi * k / sides)))) for k in range(sides)])
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    return bm


def rotate(bm, pivot, axis, degrees):
    bmesh.ops.rotate(bm, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, axis), verts=bm.verts)
    return bm


def move(bm, offset):
    bmesh.ops.translate(bm, vec=Vector(offset), verts=bm.verts)
    return bm


# ---------------------------------------------------------------- mesh assembly (build_tube_houses.py)

class Mesh:
    """One set: closed shells in a single bmesh (Blender space), each face tagged with a palette index."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("col")

    def _tag(self, faces, colour):
        for f in faces:
            f[self.col] = colour

    def _orient(self, faces, closed=True):
        if closed:
            bmesh.ops.recalc_face_normals(self.bm, faces=faces)
            return
        verts = {v for f in faces for v in f.verts}
        centre = sum((v.co for v in verts), Vector()) / len(verts)
        for f in faces:
            f.normal_update()
        bmesh.ops.reverse_faces(self.bm, faces=[f for f in faces if f.normal.dot(f.calc_center_median() - centre) < 0])

    def add(self, part, colour, two_sided=False):
        """Copies a free-form part authored in Unity space (closed shells, or back-to-back pairs if two_sided)."""
        vmap = {v: self.bm.verts.new(to_blender(v.co)) for v in part.verts}
        faces = [self.bm.faces.new([vmap[v] for v in f.verts]) for f in part.faces]
        part.free()
        if two_sided:   # faces were authored as front/back pairs: the mirror flipped both, flip them back
            bmesh.ops.reverse_faces(self.bm, faces=faces)
        else:
            self._orient(faces)
        self._tag(faces, colour)

    def strip(self, axis, a0, a1, u, v, width, colour, facing="z"):
        """A flat bar (two back-to-back faces, 4 tris) along axis whose faces point along world axis facing."""
        s, t = width / 2.0, 0.006
        i, j = AXES[axis]
        if "xyz".index(facing) == j:
            prof = ([(u - s, v - t), (u + s, v - t)], [(u - s, v + t), (u + s, v + t)])
        else:
            prof = ([(u - t, v - s), (u - t, v + s)], [(u + t, v - s), (u + t, v + s)])
        k = "xyz".index(axis)
        faces = []
        for side in prof:
            quad = []
            for a, (pu, pv) in ((a0, side[0]), (a0, side[1]), (a1, side[1]), (a1, side[0])):
                p = [0.0, 0.0, 0.0]
                p[i], p[j], p[k] = pu, pv, a
                quad.append(self.bm.verts.new(to_blender(p)))
            faces.append(self.bm.faces.new(quad))
        self._orient(faces, closed=False)
        self._tag(faces, colour)

    def _bevel(self, faces, colour, offset):
        edges = list({e for f in faces for e in f.edges})
        res = bmesh.ops.bevel(self.bm, geom=edges, offset=offset, offset_type="OFFSET", segments=1, profile=0.5,
                              affect="EDGES", clamp_overlap=True)
        self._tag(res["faces"], colour)

    def extrude(self, profile, axis, a0, a1, colour, bevel=0.0, caps=True):
        i, j = AXES[axis]
        k = "xyz".index(axis)
        rings = []
        for a in (a0, a1):
            ring = []
            for u, v in profile:
                p = [0.0, 0.0, 0.0]
                p[i], p[j], p[k] = u, v, a
                ring.append(self.bm.verts.new(to_blender(p)))
            rings.append(ring)
        n = len(profile)
        faces = [self.bm.faces.new((rings[0][t], rings[0][(t + 1) % n], rings[1][(t + 1) % n], rings[1][t]))
                 for t in range(n)]
        if caps:
            faces += [self.bm.faces.new(rings[0]), self.bm.faces.new(rings[1])]
        self._orient(faces, closed=caps)
        self._tag(faces, colour)
        if bevel:
            self._bevel(faces, colour, bevel)
        return faces

    def box(self, lo, hi, colour, bevel=0.0):
        """Axis-aligned box; bevel chamfers only the edges of its street-facing (+Z) face, the ones that show."""
        faces = self.extrude([(lo[2], lo[1]), (hi[2], lo[1]), (hi[2], hi[1]), (lo[2], hi[1])], "x", lo[0], hi[0],
                             colour)
        if bevel:
            self._bevel(faces[1:2], colour, bevel)

    def cylinder(self, axis, a0, a1, u, v, radius, sides, colour, bevel=0.0):
        profile = [(u + radius * math.cos(2 * math.pi * t / sides + math.pi / sides),
                    v + radius * math.sin(2 * math.pi * t / sides + math.pi / sides)) for t in range(sides)]
        self.extrude(profile, axis, a0, a1, colour, bevel)

    def quad(self, pts, colour, normal):
        face = self.bm.faces.new([self.bm.verts.new(to_blender(p)) for p in pts])
        face.normal_update()
        if face.normal.dot(Vector(to_blender(normal))) < 0:
            face.normal_flip()
        face[self.col] = colour

    def infill(self, x0, x1, y0, y1, z, openings, wall, back, depth=0.14):
        """Wall panel (x0..x1, y0..y1) facing +Z at z with each opening (ox0, ox1, oy0, oy1) inset into it: a front
        ring, four reveals and a recessed pane of colour back (or back[i] per opening)."""
        cuts = [x0] + [(a[1] + b[0]) / 2 for a, b in zip(openings, openings[1:])] + [x1]
        zb = z - depth
        for n, ((px0, px1), (ox0, ox1, oy0, oy1)) in enumerate(zip(zip(cuts, cuts[1:]), openings)):
            outer = [(px0, y0, z), (px1, y0, z), (px1, y1, z), (px0, y1, z)]
            inner = [(ox0, oy0, z), (ox1, oy0, z), (ox1, oy1, z), (ox0, oy1, z)]
            rear = [(x, y, zb) for x, y, _ in inner]
            for t in range(4):
                u = (t + 1) % 4
                if outer[t][1] == outer[u][1] == inner[t][1]:
                    continue
                self.quad((outer[t], outer[u], inner[u], inner[t]), wall, (0, 0, 1))
            for t, nrm in enumerate(((0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0))):
                u = (t + 1) % 4
                self.quad((inner[t], inner[u], rear[u], rear[t]), wall, nrm)
            self.quad(rear, back[n] if isinstance(back, (list, tuple)) else back, (0, 0, 1))

    def frame(self, x0, x1, y0, y1, z, colour, mullions=1, transom=None, t=0.06):
        """Window frame: four bars and mullions, front face at z."""
        for a0, b0, a1, b1 in ((x0, y0, x0 + t, y1), (x1 - t, y0, x1, y1), (x0 + t, y1 - t, x1 - t, y1),
                               (x0 + t, y0, x1 - t, y0 + t)):   # flat bars: the frame only shows from the front
            self.quad([(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)], colour, (0, 0, 1))
        for m in range(1, mullions + 1):
            self.strip("y", y0 + t, y1 - t, x0 + (x1 - x0) * m / (mullions + 1), z - 0.03, 0.05, colour)
        if transom:
            self.strip("x", x0 + t, x1 - t, z - 0.03, transom, 0.05, colour)

    def louvres(self, x0, x1, y0, y1, z, colour, slat=WOOD, leaves=2, pitch=0.34):
        """Louvred shutter panel (back at z, front at z + 0.04) with slat shadow lines and leaf splits."""
        self.box((x0, y0, z), (x1, y1, z + 0.04), colour)
        n = max(2, int((y1 - y0 - 0.2) / pitch))
        for s in range(n):
            self.strip("x", x0 + 0.05, x1 - 0.05, z + 0.044, y0 + 0.1 + (s + 0.5) * (y1 - y0 - 0.2) / n, 0.04, slat)
        for k in range(1, leaves):
            self.strip("y", y0, y1, x0 + (x1 - x0) * k / leaves, z + 0.044, 0.03, slat)

    def tile_slope(self, x0, x1, hi, lo, courses, colour, thick=0.08):
        """Stepped tile courses from the high point hi (z, y) down to the eave lo (z, y), extruded along x."""
        prof = []
        for c in range(courses):
            za, ya = hi[0] + (lo[0] - hi[0]) * c / courses, hi[1] + (lo[1] - hi[1]) * c / courses
            zb, yb = hi[0] + (lo[0] - hi[0]) * (c + 1) / courses, hi[1] + (lo[1] - hi[1]) * (c + 1) / courses
            prof += [(za, ya + 0.05), (zb, yb + 0.1)]
        prof += [(lo[0], lo[1] - thick), (hi[0], hi[1] - thick)]
        self.extrude(prof, "x", x0, x1, colour)

    def build(self):
        bm = self.bm
        bm.normal_update()
        # cull faces nobody sees: bottoms on the ground
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.99 and abs(f.calc_center_median().z) < 0.001],
                         context="FACES_ONLY")
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for face in bm.faces:
            face.smooth = False
            uv = swatch_uv(face[self.col])
            for loop in face.loops:
                loop[uv_layer].uv = uv
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def sign_quad(name, centre, size):
    """Blank sign face facing +Z, origin at its centre, UVs 0..1 with u increasing to the viewer's right (Unity -X)."""
    w, h = size
    bm = bmesh.new()
    corners = [(w / 2, -h / 2, 0.0), (-w / 2, -h / 2, 0.0), (-w / 2, h / 2, 0.0), (w / 2, h / 2, 0.0)]
    face = bm.faces.new([bm.verts.new(to_blender(c)) for c in corners])
    face.normal_update()
    if face.normal.y > 0:                      # must face Unity +Z = Blender -Y
        face.normal_flip()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop in face.loops:
        bx, _, bz = loop.vert.co               # Blender x = Unity -x (the viewer's right), Blender z = Unity y
        loop[uv_layer].uv = ((bx + w / 2) / w, (bz + h / 2) / h)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj["unity_position"] = centre
    assert obj.data.polygons[0].normal.y < -0.99, "sign must face Unity +Z (Blender -Y)"
    return obj


# ---------------------------------------------------------------- shared props

def pot(m, x, y, z, r, h, colour, sides=8):
    m.add(loft([((x, y, z), r * 0.75, r * 0.75), ((x, y + h * 0.9, z), r, r), ((x, y + h, z), r * 1.08, r * 1.08)],
               sides, phase=math.pi / sides), colour)
    m.add(loft([((x, y + h - 0.06, z), r * 0.95, r * 0.95), ((x, y + h - 0.03, z), r * 0.95, r * 0.95)], sides,
               phase=math.pi / sides), WOOD)                                                   # soil


MONSTERA_LEAF = [(0.0, 0.07), (0.1, -0.02), (0.22, 0.02), (0.31, 0.13), (0.15, 0.2), (0.33, 0.27), (0.31, 0.4),
                 (0.14, 0.42), (0.26, 0.52), (0.15, 0.63), (0.0, 0.7), (-0.15, 0.63), (-0.26, 0.52), (-0.14, 0.42),
                 (-0.31, 0.4), (-0.33, 0.27), (-0.15, 0.2), (-0.31, 0.13), (-0.22, 0.02), (-0.1, -0.02)]


def monstera(m, x, y, z, seed):
    rnd = random.Random(seed)
    pot(m, x, y, z, 0.26, 0.55, DARK, 10)
    m.add(loft([((x, y, z), 0.3, 0.3), ((x, y + 0.04, z), 0.3, 0.3)], 10, phase=math.pi / 10), BLACK)  # foot ring
    base = Vector((x, y + 0.52, z))
    for k in range(7):
        a = 2 * math.pi * k / 7 + rnd.uniform(-0.3, 0.3)
        out = Vector((math.sin(a), 0, math.cos(a)))
        h = rnd.uniform(0.55, 1.05)
        tip = base + out * rnd.uniform(0.3, 0.5) + Vector((0, h, 0))
        mid = base + out * 0.1 + Vector((0, h * 0.7, 0))
        m.add(loft([(base + out * 0.03, 0.014, 0.014), (mid, 0.012, 0.012), (tip, 0.01, 0.01)], 4), LEAF_DARK)
        s = rnd.uniform(1.1, 1.45)
        d = out + Vector((0, rnd.uniform(0.45, 1.0), 0))
        side = out.cross(Vector((0, 1, 0)))
        m.add(flat([(u * s, v * s) for u, v in MONSTERA_LEAF], tip, d, side, droop=0.1), LEAF if k % 2 else LEAF_DARK,
              two_sided=True)


FERN_FROND = [(0.0, 0.0), (0.075, 0.1), (0.04, 0.17), (0.08, 0.26), (0.04, 0.34), (0.0, 0.52), (-0.04, 0.34),
              (-0.08, 0.26), (-0.04, 0.17), (-0.075, 0.1)]


def fern(m, x, y, z, seed, pot_colour=ROOF_TILE, size=1.0):
    rnd = random.Random(seed)
    pot(m, x, y, z, 0.2 * size, 0.38 * size, pot_colour, 6)
    base = Vector((x, y + 0.36 * size, z))
    for k in range(7):
        a = 2 * math.pi * k / 7 + rnd.uniform(-0.2, 0.2)
        out = Vector((math.sin(a), 0, math.cos(a)))
        d = out + Vector((0, rnd.uniform(0.5, 1.1), 0))
        sc = size * rnd.uniform(1.0, 1.4)
        m.add(flat([(u * sc, v * sc) for u, v in FERN_FROND], base, d, out.cross(Vector((0, 1, 0))), droop=0.22 * sc),
              LEAF if k % 2 else LEAF_DARK, two_sided=True)


# ---------------------------------------------------------------- TechLobby (level 2)

TECH_W = 10.0
TECH_SIGN = ((0.0, 2.55, -5.885), (3.6, 0.55))     # centre, size: on the logo wall inside the lobby


def tech_lobby():
    m = Mesh("TechLobby")
    hw = TECH_W / 2
    gh, fh, nf = 5.0, 3.7, 4                  # lobby height, tower floor height, tower floors
    top = gh + nf * fh
    zg, fl = -1.8, 0.3                        # lobby glass line, arcade floor level
    rnd = random.Random(2)

    # --- tower: dark core (spandrels), vision-glass panes per bay, thin dark mullion grid, front and both sides
    m.box((-hw + 0.1, gh, -10.0), (hw - 0.1, top, -0.12), GLASS)
    for f in range(nf):
        y0 = gh + f * fh
        p0, p1 = y0 + 0.55, y0 + fh - 0.35
        for b in range(8):
            x0 = -hw + b * 1.25
            refl = 0 <= (b * 1.0 + f * 1.4) % 7.0 - 3.6 < 1.4          # a diagonal band of sky reflection
            c = SKY if refl else (GLASS if rnd.random() < 0.12 else BLUEGREY)
            m.box((x0 + 0.04, p0, -0.12), (x0 + 1.21, p1, -0.07), c)
        for s in (-1, 1):
            for b in range(4):
                z1 = -0.12 - b * 2.47
                c = SKY if (b + f) % 5 == 2 else BLUEGREY
                xa, xb = (hw - 0.1, hw - 0.05) if s > 0 else (-hw + 0.05, -hw + 0.1)
                m.box((xa, p0, z1 - 2.43), (xb, p1, z1 - 0.04), c)
        for y in (p0, p1):                                                   # transoms, front and sides
            m.box((-hw, y - 0.035, -0.12), (hw, y + 0.035, 0.03), BLACK)
            for s in (-1, 1):
                m.box((s * hw - 0.08 if s > 0 else -hw - 0.03, y - 0.035, -10.0),
                      (hw + 0.03 if s > 0 else -hw + 0.08, y + 0.035, -0.12), BLACK)
        m.box((-hw - 0.04, y0 - 0.08, -0.16), (hw + 0.04, y0 + 0.08, 0.06), DARK, 0.02)  # slab edge band
    for b in range(1, 8):
        x = -hw + b * 1.25
        m.box((x - 0.035, gh, -0.12), (x + 0.035, top, 0.07), BLACK)
    for s in (-1, 1):
        m.box((s * hw - 0.1 if s > 0 else -hw - 0.04, gh, -0.2), (hw + 0.04 if s > 0 else -hw + 0.1, top, 0.08),
              BLACK, 0.02)                                                    # corner posts
        for b in range(1, 4):
            z = -0.12 - b * 2.47
            m.box((s * hw - 0.08 if s > 0 else -hw - 0.04, gh, z - 0.035),
                  (hw + 0.04 if s > 0 else -hw + 0.08, top, z + 0.035), BLACK)
    # blue brand fin up the left corner, through the crown
    m.box((-hw - 0.05, gh - 0.6, -0.1), (-hw + 0.3, top + 2.6, 0.55), SIGN_BLUE, 0.04)
    # crown: thin roof slab, a louvred plant screen set back, coping
    m.box((-hw - 0.15, top, -10.15), (hw + 0.15, top + 0.32, 0.18), METAL, 0.04)
    m.box((-hw + 0.6, top + 0.32, -9.0), (hw - 0.6, top + 1.9, -0.9), DARK)
    for k in range(25):
        x = -hw + 0.75 + k * (2 * hw - 1.5) / 24
        m.strip("y", top + 0.32, top + 1.9, x, -0.86, 0.12, METAL, facing="x")
    m.box((-hw + 0.5, top + 1.9, -9.1), (hw - 0.5, top + 2.0, -0.8), METAL)

    # --- podium: soffit and fascia over the arcade, granite end piers, two round columns
    m.box((-hw, gh - 0.6, zg - 0.2), (hw, gh, -0.12), CREAM)
    m.box((-hw - 0.05, gh - 0.7, -0.16), (hw + 0.05, gh + 0.02, 0.14), METAL, 0.03)
    for x in (-3.6, -1.2, 1.2, 3.6):                                          # downlights
        m.cylinder("y", gh - 0.63, gh - 0.6, x, -0.9, 0.12, 6, WHITE)
    for s in (-1, 1):
        x0, x1 = (-hw, -hw + 0.4) if s < 0 else (hw - 0.4, hw)
        m.box((x0, 0, zg - 0.3), (x1, gh - 0.6, 0.0), CURB, 0.02)
        for y in (1.1, 2.2, 3.3):                                             # cladding joints
            m.strip("x", x0 + 0.02, x1 - 0.02, 0.006, y, 0.025, STAIN)
        m.cylinder("y", fl, gh - 0.6, s * 2.9, -0.45, 0.24, 12, CURB)
        m.cylinder("y", fl, fl + 0.12, s * 2.9, -0.45, 0.3, 12, METAL)
        m.cylinder("y", gh - 0.75, gh - 0.6, s * 2.9, -0.45, 0.3, 12, METAL)
    # arcade floor of dark polished granite and the single step up from the sidewalk, with a steel nosing
    m.box((-hw + 0.4, 0, zg), (hw - 0.4, fl, 0.0), DARK)
    m.box((-hw + 0.4, fl - 0.02, -0.06), (hw - 0.4, fl + 0.005, 0.01), METAL)
    m.box((-3.4, 0, 0.0), (3.4, 0.15, 0.48), DARK, 0.02)
    m.box((-3.4, 0.13, 0.42), (3.4, 0.155, 0.49), METAL)

    # --- lobby glass wall: clear below the transom (so the logo wall shows), tinted above, frosted safety band
    bays = (-4.6, -3.3, -2.0, 2.0, 3.3, 4.6)
    m.box((-4.6, fl, zg - 0.08), (4.6, fl + 0.1, zg + 0.06), BLACK)                       # sill channel
    m.box((-4.6, 2.95, zg - 0.08), (4.6, 3.1, zg + 0.08), BLACK)                          # transom / door head
    m.box((-4.6, gh - 0.68, zg - 0.08), (4.6, gh - 0.6, zg + 0.06), BLACK)
    m.box((-4.6, 3.1, zg - 0.03), (4.6, gh - 0.68, zg), BLUEGREY)
    for x in bays:
        m.box((x - 0.04, fl, zg - 0.06), (x + 0.04, gh - 0.6, zg + 0.06), BLACK)
    for x0, x1 in zip(bays, bays[1:]):
        if x0 != -2.0:
            m.box((x0 + 0.04, 1.25, zg - 0.006), (x1 - 0.04, 1.33, zg + 0.006), WHITE)  # frosted band
    # sliding doors, frameless, slid half a metre open: rails, frosted band, long pull handles
    m.box((-2.6, 2.7, zg + 0.08), (2.6, 2.95, zg + 0.3), METAL, 0.03)                     # operator housing
    m.box((-0.2, 2.62, zg + 0.24), (0.2, 2.7, zg + 0.3), BLACK)                           # motion sensor
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.5, s * 2.5))
        z = zg + 0.18
        m.box((x0, fl, z - 0.03), (x1, fl + 0.1, z + 0.03), METAL)
        m.box((x0, 2.6, z - 0.03), (x1, 2.7, z + 0.03), METAL)
        m.box((x0, 1.25, z - 0.006), (x1, 1.33, z + 0.006), WHITE)
        hx = s * 0.62
        m.box((hx - 0.02, 0.85, z + 0.05), (hx + 0.02, 1.95, z + 0.09), METAL)
        for y in (0.95, 1.85):
            m.box((hx - 0.012, y - 0.012, z), (hx + 0.012, y + 0.012, z + 0.05), METAL)
    # steel entrance canopy: glass deck in a steel frame, hung from the fascia on tie rods
    cy = 3.3
    m.box((-2.6, cy, zg + 0.3), (-2.5, cy + 0.18, 1.4), METAL)
    m.box((2.5, cy, zg + 0.3), (2.6, cy + 0.18, 1.4), METAL)
    m.box((-2.62, cy - 0.04, 1.32), (2.62, cy + 0.22, 1.5), METAL, 0.03)
    m.box((-2.5, cy + 0.12, zg + 0.3), (2.5, cy + 0.16, 1.32), BLUEGREY)
    for x in (-2.3, 2.3):
        m.add(loft([((x, cy + 0.2, 1.38), 0.018, 0.018), ((x, gh - 0.35, 0.12), 0.018, 0.018)], 4), BLACK)

    # --- lobby interior: light floor, white walls and ceiling, the logo wall with wood slats and the cloud logo
    m.box((-4.6, 0, -6.1), (4.6, fl, zg), CURB)
    m.box((-4.6, fl, -6.2), (4.6, gh - 0.6, -6.0), CREAM)
    for s in (-1, 1):
        m.box((s * 4.45 if s > 0 else -4.6, fl, -6.1), (4.6 if s > 0 else -4.45, gh - 0.6, zg - 0.1), CREAM)
    m.box((-4.6, gh - 0.85, -6.1), (4.6, gh - 0.6, zg - 0.05), CREAM)
    m.box((-2.5, fl, -6.0), (2.5, gh - 0.85, -5.9), WHITE, 0.02)
    m.box((-2.5, fl, -5.9), (2.5, fl + 0.14, -5.86), SIGN_BLUE)
    for s in (-1, 1):
        for k in range(10):
            x = s * (2.68 + k * 0.17)
            m.strip("y", fl, gh - 0.85, x, -5.98, 0.08, WOOD)
    for cx, cyy, rx, ry in ((-0.28, 3.42, 0.2, 0.14), (0.0, 3.52, 0.25, 0.22), (0.27, 3.43, 0.19, 0.13)):
        m.add(ellipsoid((cx, cyy, -5.9), (rx, ry, 0.05), 8, 4), SIGN_BLUE)
    m.box((-0.5, 3.29, -5.9), (0.5, 3.31, -5.88), SIGN_BLUE)
    # curved white reception desk with a wood top and a blue kick strip
    xs = [-1.7 + 3.4 * t / 8 for t in range(9)]
    front = [(x, -4.75 + 0.4 * math.cos(math.pi * (x / 1.7) / 2)) for x in xs]
    back = [(x, -5.15) for x in reversed(xs)]
    m.extrude(front + back, "y", fl + 0.1, fl + 1.05, WHITE)
    m.extrude([(x, z + 0.04) for x, z in front] + [(x, z - 0.02) for x, z in back], "y", fl + 1.05, fl + 1.11, WOOD)
    m.extrude([(x, z - 0.05) for x, z in front] + back, "y", fl, fl + 0.1, SIGN_BLUE)
    m.box((-0.5, fl + 1.11, -5.0), (-0.1, fl + 1.38, -4.98), BLACK)                      # monitor
    # waiting sofa on the left
    m.box((-4.3, fl, -3.9), (-3.6, fl + 0.42, -2.3), DARK, 0.03)
    m.box((-4.45, fl, -3.9), (-4.25, fl + 0.85, -2.3), DARK, 0.03)

    # --- guard booth on the left of the arcade: white walls round a recessed window, steel roof, side window
    bx0, bx1, bz0, bz1, by = -4.55, -3.35, -1.7, -0.62, fl
    m.box((bx0 - 0.04, by, bz0 - 0.04), (bx1 + 0.04, by + 0.14, bz1 + 0.04), BLACK)
    m.box((bx0, by + 0.14, bz0), (bx1, by + 2.25, bz1 - 0.12), WHITE)
    m.infill(bx0, bx1, by + 0.14, by + 2.25, bz1, [(bx0 + 0.15, bx1 - 0.15, by + 1.05, by + 1.95)], WHITE, GLASS,
             depth=0.1)
    for x in (bx0, bx1):                                                     # close the panel's sides
        m.box((x, by + 0.14, bz1 - 0.12), (x + 0.001, by + 2.25, bz1), WHITE)
    m.frame(bx0 + 0.15, bx1 - 0.15, by + 1.05, by + 1.95, bz1 - 0.04, BLACK)
    m.box((bx0 + 0.08, by + 0.98, bz1 - 0.02), (bx1 - 0.08, by + 1.04, bz1 + 0.16), METAL)   # counter ledge
    m.box((bx0 + 0.3, by + 2.0, bz1), (bx1 - 0.3, by + 2.15, bz1 + 0.02), SIGN_BLUE)
    m.box((bx1, by + 1.05, bz0 + 0.2), (bx1 + 0.03, by + 1.95, bz1 - 0.3), GLASS)
    m.box((bx1 + 0.02, by + 1.0, bz0 + 0.15), (bx1 + 0.05, by + 2.0, bz1 - 0.25), BLACK)
    m.box((bx1 + 0.02, by + 1.0, bz0 + 0.15), (bx1 + 0.03, by + 2.0, bz1 - 0.25), BLACK)
    m.box((bx0 - 0.12, by + 2.25, bz0 - 0.12), (bx1 + 0.12, by + 2.42, bz1 + 0.14), METAL, 0.03)
    m.cylinder("y", by + 2.42, by + 2.5, (bx0 + bx1) / 2, (bz0 + bz1) / 2, 0.08, 6, SIGN_YELLOW)  # beacon

    # --- steel umbrella stand with four folded umbrellas, two potted monsteras
    ux, uz = 3.9, -1.3
    m.cylinder("y", fl, fl + 0.6, ux, uz, 0.17, 10, METAL)
    m.cylinder("y", fl + 0.56, fl + 0.62, ux, uz, 0.19, 10, METAL)
    for k, (c, dx, dz, lean) in enumerate(((SIGN_BLUE, -0.06, -0.05, 6), (BLACK, 0.07, -0.04, -5),
                                           (RED, -0.03, 0.07, 4), (TARP_BLUE, 0.06, 0.06, -7))):
        b = Vector((ux + dx, fl + 0.15, uz + dz))
        d = Vector((math.sin(math.radians(lean)), 1, 0.08 * (k - 1.5))).normalized()
        m.add(loft([(b, 0.02, 0.02), (b + d * 0.45, 0.05, 0.05), (b + d * 0.62, 0.035, 0.035),
                    (b + d * 0.72, 0.012, 0.012)], 6), c)
        p = b + d * 0.92
        m.add(loft([(b + d * 0.7, 0.01, 0.01), (p, 0.01, 0.01)], 4), METAL)
        hook = Vector((math.cos(k * 1.6), 0, math.sin(k * 1.6)))
        m.add(loft([(p, 0.016, 0.016), (p + d * 0.08, 0.016, 0.016), (p + d * 0.11 + hook * 0.05, 0.016, 0.016),
                    (p + d * 0.06 + hook * 0.1, 0.016, 0.016)], 4), WOOD)
    monstera(m, -2.5, fl, -1.25, 1)
    monstera(m, 2.5, fl, -1.25, 2)
    return m, ("TechLobbySign",) + TECH_SIGN


# ---------------------------------------------------------------- GardenCafe (level 3)

CAFE_W = 9.0
CAFE_SIGN = ((0.0, 2.27, 0.092), (1.5, 0.34))      # on the board hanging under the gate pergola


def rattan_chair(m, x, z, yaw):
    parts = [loft([((0, 0.06, 0), 0.19, 0.19), ((0, 0.37, 0), 0.23, 0.23)], 7, phase=math.pi / 7, caps=False),
             loft([((0, 0.36, 0), 0.25, 0.25), ((0, 0.45, 0), 0.25, 0.25)], 7, phase=math.pi / 7),          # cushion
             arc_shell(0.21, 0.27, 0.4, lambda a: 0.86 - 0.22 * (a / 1.9) ** 2, -1.9, 1.9, 4)]               # back
    for p, c in zip(parts, (YELLOW, CREAM, YELLOW)):
        m.add(move(rotate(p, (0, 0, 0), "Y", yaw), (x, 0, z)), c)


def cafe_table(m, x, z):
    m.cylinder("y", 0.06, 0.1, x, z, 0.24, 6, BLACK)
    m.cylinder("y", 0.1, 0.71, x, z, 0.035, 5, BLACK)
    m.cylinder("y", 0.71, 0.75, x, z, 0.38, 10, CREAM)


def gate_leaf(m, hinge_x, s, angle):
    """Wooden gate leaf hinged at x = hinge_x, closing toward the centre (s = +1 for the left leaf), swung open
    inward by angle degrees; boards rise toward the centre."""
    parts = []
    for k in range(7):
        u0, u1 = 0.06 + k * 0.205, 0.06 + k * 0.205 + 0.175
        top = 1.2 + 0.28 * math.sin(math.pi / 2 * (u1 / 1.5))
        parts.append((bbox((u0, 0.12, -0.03), (u1, top, 0.0)), WOOD))
    for y in (0.25, 0.75, 1.12):
        parts.append((bbox((0.0, y, 0.0), (1.48, y + 0.1, 0.035)), WOOD))
    parts.append((bbox((0.0, 0.12, -0.035), (0.06, 1.25, 0.04)), WOOD))
    parts.append((bbox((0.0, 1.14, 0.035), (0.4, 1.2, 0.045)), BLACK))                         # strap hinge
    for p, c in parts:
        if s < 0:
            bmesh.ops.scale(p, vec=(-1, 1, 1), verts=p.verts)
        rotate(p, (0, 0, 0), "Y", s * angle)
        m.add(move(p, (hinge_x, 0, -0.2)), c)


def frangipani(m, x, z):
    """Hoa sứ: a smooth grey trunk forking into blunt branches, leaf rosettes and white flowers at the tips."""
    base = Vector((x, 0.06, z))
    fork = base + Vector((-0.05, 1.5, 0.05))
    m.add(loft([(base, 0.15, 0.15), (base + Vector((0.02, 0.6, 0.0)), 0.12, 0.12), (fork, 0.11, 0.11)], 6), STAIN)
    tips = []
    for k, (dx, dy, dz) in enumerate(((-0.8, 1.0, 0.4), (0.6, 1.1, 0.35), (0.05, 1.2, -0.6))):
        mid = fork + Vector((dx, dy, dz))
        m.add(loft([(fork, 0.09, 0.09), (fork + Vector((dx, dy, dz)) * 0.55 + Vector((0, 0.08, 0)), 0.075, 0.075),
                    (mid, 0.065, 0.065)], 5), STAIN)
        for j, (ex, ey, ez) in enumerate(((0.5, 0.65, 0.1), (-0.35, 0.75, -0.25))):
            e = Vector((ex, ey, ez))
            e.rotate(Matrix.Rotation(k * 2.1, 3, "Y"))
            tip = mid + e
            m.add(loft([(mid, 0.055, 0.055), (mid + e * 0.6 + Vector((0, 0.06, 0)), 0.05, 0.05), (tip, 0.045, 0.045)],
                       5), STAIN)
            tips.append(tip)
    leaf = [(0.0, 0.0), (0.08, 0.12), (0.07, 0.36), (0.0, 0.5), (-0.07, 0.36), (-0.08, 0.12)]
    for t, tip in enumerate(tips):
        for k in range(5):
            a = 2 * math.pi * k / 5 + t
            out = Vector((math.sin(a), 0, math.cos(a)))
            m.add(flat([(u * 1.35, v * 1.35) for u, v in leaf], tip, out + Vector((0, 0.75, 0)),
                       out.cross(Vector((0, 1, 0))), droop=0.14),
                  LEAF if (k + t) % 2 else LEAF_DARK, two_sided=True)
        for k in range(2):
            a = math.pi * k + t * 0.7
            c = tip + Vector((math.sin(a) * 0.1, 0.1 + 0.03 * k, math.cos(a) * 0.1))
            m.add(ellipsoid(c, (0.09, 0.045, 0.09), 5, 3), WHITE if k else CREAM)


def bicycle(m, x, z, lean):
    """Vintage step-through bicycle along X (front wheel at +X), leaning lean degrees toward -Z onto the wall."""
    parts = []
    r = 0.33
    rear, front = Vector((-0.52, r, 0)), Vector((0.52, r, 0))
    for c in (rear, front):
        parts.append((torus(c, r - 0.02, 0.024, 12, 3), BLACK))
        for k in range(2):
            a = math.pi * k / 2 + 0.4
            dv = Vector((math.cos(a), math.sin(a), 0)) * (r - 0.05)
            parts.append((loft([(c - dv, 0.005, 0.005), (c + dv, 0.005, 0.005)], 3), METAL))
        parts.append((loft([(c + Vector((0, 0, -0.05)), 0.03, 0.03), (c + Vector((0, 0, 0.05)), 0.03, 0.03)], 6),
                      METAL))
        fender = [(c + Vector((math.cos(a), math.sin(a), 0)) * (r + 0.03), 0.004, 0.04)
                  for a in (math.radians(d) for d in range(20, 181, 32))]
        parts.append((loft(fender, 4, ref=(0, 0, 1), phase=math.pi / 4), CREAM))
    bb = Vector((-0.06, 0.3, 0))
    seat = Vector((-0.24, 0.84, 0))
    head_top, head_bot = Vector((0.36, 0.9, 0)), Vector((0.41, 0.7, 0))
    tube = 0.022
    for path in ([head_bot, Vector((0.2, 0.45, 0)), bb], [head_top, Vector((0.18, 0.62, 0)), Vector((-0.1, 0.42, 0)),
                                                           Vector((-0.19, 0.62, 0))],
                 [bb, seat], [bb, rear], [Vector((-0.2, 0.7, 0)), rear], [head_bot, front], [head_top, head_bot]):
        parts.append((loft([(p, tube, tube) for p in path], 4, phase=math.pi / 4), MINT))
    stem = head_top + Vector((-0.02, 0.12, 0))
    parts.append((loft([(head_top, 0.015, 0.015), (stem, 0.015, 0.015)], 4), METAL))
    for s in (-1, 1):
        bar = [(stem, 0.013, 0.013), (stem + Vector((-0.05, 0.02, s * 0.15)), 0.013, 0.013),
               (stem + Vector((-0.17, 0.03, s * 0.27)), 0.013, 0.013)]
        parts.append((loft(bar, 4), METAL))
        g = stem + Vector((-0.17, 0.03, s * 0.27))
        parts.append((loft([(g, 0.02, 0.02), (g + Vector((-0.1, 0, s * 0.03)), 0.02, 0.02)], 5), BLACK))
    parts.append((loft([(seat, 0.012, 0.012), (seat + Vector((-0.02, 0.08, 0)), 0.012, 0.012)], 4), METAL))
    saddle = ellipsoid(seat + Vector((-0.03, 0.11, 0)), (0.14, 0.035, 0.08), 6, 3)
    parts.append((saddle, WOOD))
    parts.append((bbox((-0.75, 0.66, -0.07), (-0.36, 0.68, 0.07)), METAL))                         # rear rack
    parts.append((bbox((0.5, 0.8, -0.15), (0.8, 1.04, 0.15)), YELLOW))                             # wicker basket
    parts.append((bbox((0.52, 1.02, -0.13), (0.78, 1.05, 0.13)), WOOD))
    for k, c in enumerate((PINK, RED)):
        parts.append((ellipsoid((0.56 + 0.07 * k, 1.1 + 0.02 * (k % 2), -0.07 + 0.05 * k), (0.06, 0.05, 0.06), 5, 3),
                      c))
    parts.append((bbox((-0.4, 0.27, 0.03), (-0.05, 0.4, 0.04)), MINT))                             # chain guard
    for p, c in parts:
        rotate(p, (0, 0, 0), "X", -lean)
        m.add(move(p, (x, 0, z)), c)


def fairy_lights(m, a, b, sag, spacing=0.5):
    """A sagging wire from a to b with bulbs hanging under it, alternating the two yellows."""
    a, b = Vector(a), Vector(b)
    n = 6
    pts = [a.lerp(b, t / n) - Vector((0, sag * 4 * (t / n) * (1 - t / n), 0)) for t in range(n + 1)]
    m.add(loft([(p, 0.008, 0.008) for p in pts], 3), BLACK)
    count = max(2, int((b - a).length / spacing))
    for k in range(1, count):
        t = k / count
        p = a.lerp(b, t) - Vector((0, sag * 4 * t * (1 - t) + 0.05, 0))
        m.add(bulb(p, 0.045), SIGN_YELLOW if k % 2 else BULB)


def garden_cafe():
    m = Mesh("GardenCafe")
    hw = CAFE_W / 2
    zh = -4.5                                  # front of the old house
    # --- garden floor: brick paving, a stone path from the gate to the door
    m.box((-hw, 0, zh), (hw, 0.06, -0.3), TILE)
    for k, (px, pz) in enumerate(((0.05, -0.75), (-0.15, -1.45), (0.12, -2.15), (-0.1, -2.85), (0.0, -3.9))):
        m.cylinder("y", 0.06, 0.09, px, pz, 0.3 if k < 4 else 0.42, 6, CURB)
    # --- front wall: plinth, plaster, a band of breeze blocks (gạch bông gió) open to the garden, coping
    for xa, xb in ((-hw, -1.5), (1.5, hw)):
        m.box((xa, 0, -0.33), (xb, 0.18, 0.03), STAIN, 0.02)
        m.box((xa, 0.18, -0.3), (xb, 0.48, 0.0), YELLOW)
        m.box((xa, 0.48, -0.3), (xb, 0.53, 0.0), CREAM)
        m.box((xa, 0.83, -0.3), (xb, 0.88, 0.0), CREAM)
        n = 6
        pitch = (xb - xa) / n
        for k in range(n + 1):
            px = xa + k * pitch
            m.box((max(xa, px - 0.04), 0.53, -0.27), (min(xb, px + 0.04), 0.83, -0.03), CREAM)
        for k in range(n):
            cx = xa + (k + 0.5) * pitch
            for zz, nz in ((-0.14, 1), (-0.16, -1)):
                m.quad([(cx, 0.56, zz), (cx + 0.13, 0.68, zz), (cx, 0.8, zz), (cx - 0.13, 0.68, zz)], CREAM, (0, 0, nz))
        m.box((xa - 0.03, 0.88, -0.36), (xb + 0.03, 0.98, 0.06), CREAM, 0.03)
    # side walls back to the house, higher, with coping
    for s in (-1, 1):
        x0, x1 = (-hw, -hw + 0.2) if s < 0 else (hw - 0.2, hw)
        m.box((x0, 0, zh), (x1, 2.2, -0.3), YELLOW)
        m.box((x0 - 0.03, 2.2, zh), (x1 + 0.03, 2.3, -0.27), CREAM)
        m.box((x0 - 0.03, 0.98, -0.36), (x1 + 0.03, 2.3, 0.06), CREAM)                     # corner pier
        m.box((s * (hw - 0.1) - 0.025, 2.3, -0.2), (s * (hw - 0.1) + 0.025, 2.75, -0.15), BLACK)   # light post
    # --- gate: pillars, pergola beams and slats, climbing bougainvillea, open wooden leaves, hanging sign
    for s in (-1, 1):
        c = s * 1.69
        m.box((c - 0.19, 0, -0.42), (c + 0.19, 0.25, 0.08), STAIN, 0.02)
        m.box((c - 0.17, 0.25, -0.4), (c + 0.17, 2.55, 0.06), YELLOW, 0.03)
        m.box((c - 0.22, 2.0, -0.44), (c + 0.22, 2.1, 0.1), CREAM)                     # band
        m.box((c - 0.08, 1.55, 0.06), (c + 0.08, 1.85, 0.18), SIGN_YELLOW)              # wall lamp
        m.box((c - 0.1, 1.85, 0.04), (c + 0.1, 1.9, 0.2), BLACK)
    for z0, z1 in ((0.0, 0.11), (-0.43, -0.32)):
        m.box((-2.15, 2.55, z0), (2.15, 2.72, z1), WOOD, 0.02)
    for k in range(9):
        x = -1.8 + k * 0.45
        m.box((x - 0.03, 2.72, -0.6), (x + 0.03, 2.8, 0.25), WOOD)
    rnd = random.Random(5)
    for k in range(8):                                                         # bougainvillea over the pergola
        x = -2.1 + 4.2 * k / 7 + rnd.uniform(-0.1, 0.1)
        y = 2.8 + rnd.uniform(-0.05, 0.12)
        m.add(ellipsoid((x, y, rnd.uniform(-0.45, 0.15)), (0.28, 0.14, 0.24)), LEAF_DARK if k % 3 else LEAF)
        if k % 2:
            m.add(ellipsoid((x + 0.1, y + 0.08, rnd.uniform(-0.2, 0.2)), (0.16, 0.09, 0.14)), PINK if k % 4 == 1 else RED)
    for k, (dx, y, sx, sy) in enumerate(((-0.1, 2.35, 0.22, 0.2), (0.08, 2.0, 0.16, 0.18), (-0.06, 1.6, 0.12, 0.2))):
        m.add(ellipsoid((-1.69 + dx, y, 0.1), (sx, sy, 0.1)), LEAF if k % 2 else LEAF_DARK)  # trailing down the pillar
    m.add(ellipsoid((-1.82, 2.2, 0.17), (0.08, 0.06, 0.06)), PINK)
    for x0, x1 in ((-hw + 0.3, -2.5), (2.7, hw - 0.4)):                         # ivy over the front wall
        for k in range(2):
            x = x0 + (x1 - x0) * (k + 0.5) / 2
            m.add(ellipsoid((x, 0.97, -0.12), (0.45, 0.14, 0.22), 5, 3), LEAF_DARK if k % 2 else LEAF)
            m.add(ellipsoid((x + 0.2, 0.86, 0.05), (0.18, 0.12, 0.05), 5, 3), LEAF)
    gate_leaf(m, -1.5, 1, 72)
    gate_leaf(m, 1.5, -1, 68)
    for x in (-0.65, 0.65):                                                    # chains
        m.strip("y", 2.47, 2.55, x, 0.06, 0.02, BLACK, facing="x")
    m.box((-0.85, 2.04, 0.03), (0.85, 2.5, 0.08), WOOD, 0.02)
    m.box((-0.78, 2.1, 0.08), (0.78, 2.44, 0.09), STAIN)                       # darker panel under the text
    # --- three marble-top tables with rattan tub chairs
    for tx, tz, yaws in ((-0.85, -2.5, (0, 180)), (2.2, -1.9, (90, -90)), (-2.6, -3.5, (90, -90))):
        cafe_table(m, tx, tz)
        for yaw in yaws:
            a = math.radians(yaw)
            rattan_chair(m, tx - math.sin(a) * 0.62, tz - math.cos(a) * 0.62, yaw)
    # --- potted ferns, the frangipani tree
    fern(m, -1.25, 0.06, -4.05, 11)
    fern(m, 1.25, 0.06, -4.05, 12)
    fern(m, -3.9, 0.06, -0.75, 13, size=1.15)
    frangipani(m, 3.1, -2.9)

    # --- the old two-storey house behind: cream plaster, wooden shutters, warm lit rooms, tiled roof
    gh, fh = 3.4, 3.1
    top = gh + fh
    m.box((-hw, 0, -10.0), (hw, top, zh - 0.1), CREAM)
    for s in (-1, 1):                                                          # corner pilasters
        x0, x1 = (-hw, -hw + 0.3) if s < 0 else (hw - 0.3, hw)
        m.box((x0, 0, zh - 0.1), (x1, top, zh + 0.12), CREAM, 0.03)
        m.box((x0 - 0.03, 0, zh - 0.1), (x1 + 0.03, 0.45, zh + 0.15), STAIN, 0.02)
    xi0, xi1 = -hw + 0.3, hw - 0.3
    m.infill(xi0, xi1, 0.0, gh - 0.2, zh, [(-3.4, -2.0, 0.85, 2.6), (-0.95, 0.95, 0.06, 2.75), (2.0, 3.4, 0.85, 2.6)],
             CREAM, [SIGN_YELLOW, SIGN_YELLOW, SIGN_YELLOW], depth=0.08)
    for x0, x1 in ((-3.4, -2.0), (2.0, 3.4)):
        m.frame(x0, x1, 0.85, 2.6, zh - 0.02, WOOD, mullions=1, transom=2.15)
        m.box((x0 - 0.1, 0.78, zh - 0.05), (x1 + 0.1, 0.85, zh + 0.18), TILE, 0.02)          # sill
        m.louvres(x0 - 0.72, x0 - 0.02, 0.85, 2.6, zh, WOOD, BLACK, leaves=1)                 # shutters folded open
        m.louvres(x1 + 0.02, x1 + 0.72, 0.85, 2.6, zh, WOOD, BLACK, leaves=1)
        m.box((x0 - 0.1, 2.6, zh), (x1 + 0.1, 2.72, zh + 0.12), TILE)
    m.frame(-0.95, 0.95, 0.06, 2.75, zh - 0.02, WOOD, mullions=0, transom=2.2)
    for k in range(1, 4):                                                       # fanlight bars
        m.strip("y", 2.2, 2.7, -0.95 + 1.9 * k / 4, zh - 0.05, 0.03, WOOD)
    for s in (-1, 1):                                                           # folding door leaves, open flat
        for j in range(2):
            x0 = s * (0.97 + j * 0.47)
            m.louvres(min(x0, x0 + s * 0.45), max(x0, x0 + s * 0.45), 0.08, 2.15, zh, WOOD, BLACK, leaves=1,
                      pitch=0.35)
    for x in (-1.25, 1.25):                                                     # wall lamps by the door
        m.box((x - 0.07, 2.25, zh + 0.04), (x + 0.07, 2.55, zh + 0.18), SIGN_YELLOW, 0.02)
        m.box((x - 0.09, 2.55, zh), (x + 0.09, 2.6, zh + 0.2), BLACK)
    # first-floor slab and a small balcony with a wrought-iron rail and pots
    m.box((-hw - 0.05, gh - 0.2, zh - 0.1), (hw + 0.05, gh + 0.05, zh + 0.28), TILE, 0.03)
    m.box((-1.7, gh - 0.15, zh), (1.7, gh + 0.06, zh + 0.85), TILE, 0.03)
    for x in (-1.62, 1.62):
        m.box((x - 0.03, gh + 0.06, zh + 0.1), (x + 0.03, gh + 1.0, zh + 0.82), BLACK)
    m.box((-1.65, gh + 0.95, zh + 0.76), (1.65, gh + 1.02, zh + 0.84), BLACK)
    m.strip("x", -1.62, 1.62, zh + 0.8, gh + 0.2, 0.04, BLACK)
    for k in range(1, 10):
        m.strip("y", gh + 0.06, gh + 0.95, -1.62 + 3.24 * k / 10, zh + 0.8, 0.02, BLACK)
    for px, c in ((-1.2, ROOF_TILE), (1.15, ROOF_TILE)):
        pot(m, px, gh + 0.06, zh + 0.45, 0.13, 0.25, c, 6)
        m.add(ellipsoid((px, gh + 0.48, zh + 0.45), (0.24, 0.2, 0.22)), LEAF)
    # first floor: two shuttered windows and a French door open to the balcony
    f = gh
    m.infill(xi0, xi1, f + 0.05, top - 0.25, zh, [(-3.3, -2.1, f + 0.6, f + 2.5), (-0.75, 0.75, f + 0.06, f + 2.55),
                                                  (2.1, 3.3, f + 0.6, f + 2.5)], CREAM, [GLASS, SIGN_YELLOW, GLASS],
             depth=0.08)
    m.louvres(-3.3, -2.1, f + 0.6, f + 2.5, zh - 0.06, WOOD, BLACK)              # closed shutters
    m.louvres(2.1, 2.7, f + 0.6, f + 2.5, zh - 0.06, WOOD, BLACK, leaves=1)      # one leaf open
    m.louvres(3.32, 3.92, f + 0.6, f + 2.5, zh, WOOD, BLACK, leaves=1)
    m.frame(-0.75, 0.75, f + 0.06, f + 2.55, zh - 0.02, WOOD, mullions=1, transom=f + 2.0)
    for s in (-1, 1):
        m.louvres(min(s * 0.77, s * 1.37), max(s * 0.77, s * 1.37), f + 0.06, f + 2.55, zh, WOOD, BLACK, leaves=1)
    for x0, x1 in ((-3.3, -2.1), (-0.75, 0.75), (2.1, 3.3)):
        m.box((x0 - 0.12, f + 2.55, zh), (x1 + 0.12, f + 2.68, zh + 0.14), TILE)                # lintels
    for x, y0, n in ((-3.6, top - 0.4, 0.9), (-1.6, top - 0.4, 1.3), (1.7, top - 0.4, 0.7), (3.7, gh - 0.3, 1.1)):
        m.quad([(x - 0.03, y0 - n, zh + 0.002), (x + 0.03, y0 - n, zh + 0.002), (x + 0.09, y0, zh + 0.002),
                (x - 0.09, y0, zh + 0.002)], STAIN, (0, 0, 1))                                  # rain streaks
    # eave cornice and a tiled roof, ridge parallel to the street, gable ends
    m.box((-hw - 0.08, top - 0.25, zh - 0.1), (hw + 0.08, top + 0.02, zh + 0.3), TILE, 0.03)
    ridge = (-7.25, top + 2.1)
    m.tile_slope(-hw - 0.2, hw + 0.2, ridge, (zh + 0.55, top + 0.05), 6, ROOF_TILE)
    m.tile_slope(-hw - 0.2, hw + 0.2, ridge, (-10.3, top + 0.05), 4, ROOF_TILE)
    m.box((-hw - 0.22, ridge[1] - 0.02, ridge[0] - 0.14), (hw + 0.22, ridge[1] + 0.14, ridge[0] + 0.14), ROOF_TILE)
    for s in (-1, 1):
        x0, x1 = (-hw, -hw + 0.2) if s < 0 else (hw - 0.2, hw)
        m.extrude([(zh, top), (ridge[0], ridge[1] - 0.08), (-10.0, top)], "x", x0, x1, CREAM)

    # --- fairy lights zig-zagging from the street wall to the house, and along both side walls
    front = [(-hw + 0.1, 2.75, -0.18), (-1.69, 2.72, -0.15), (1.69, 2.72, -0.15), (hw - 0.1, 2.75, -0.18)]
    back = [(-3.0, gh + 0.0, zh + 0.25), (0.0, gh - 0.17, zh + 0.86), (3.0, gh + 0.0, zh + 0.25)]
    chain = [front[0], back[0], front[1], back[1], front[2], back[2], front[3]]
    for a, b in zip(chain, chain[1:]):
        fairy_lights(m, a, b, 0.35)

    # --- the vintage bicycle on the sidewalk, leaning on the wall right of the gate
    bicycle(m, 3.0, 0.32, 11)
    return m, ("GardenCafeSign",) + CAFE_SIGN


# ---------------------------------------------------------------- export, preview

def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def import_fbx(path, pos, yaw=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = set(bpy.data.objects) - before
    root = bpy.data.objects.new("Import", None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.location = to_blender(pos)
    root.rotation_euler.z = -math.radians(yaw)       # a Unity yaw is the opposite turn in the mirrored space
    return root


def preview(sets, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    smat = bpy.data.materials.new("SignPreview")
    smat.use_nodes = True
    stex = smat.node_tree.nodes.new("ShaderNodeTexImage")
    stex.image = bpy.data.images.load(ATLAS)
    smat.node_tree.links.new(stex.outputs["Color"], smat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])

    def ground(name, lo, hi, colour):
        obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(to_blender(p)) for p in ((lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]),
                                                             (hi[0], lo[1], hi[2]), (lo[0], lo[1], hi[2]))])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bm.faces[0].normal.z < 0:
            bm.faces[0].normal_flip()
        bm.to_mesh(obj.data)
        bm.free()
        gm = bpy.data.materials.new(name)
        gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = colour
        obj.data.materials.append(gm)
        scene.collection.objects.link(obj)

    ground("Sidewalk", (-40, -0.002, -30), (40, 0, 3.5), (0.42, 0.37, 0.3, 1))
    ground("Road", (-40, -0.15, 3.5), (40, -0.15, 40), (0.08, 0.08, 0.09, 1))
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = bpy.data.objects.new("Target", None)
    scene.collection.objects.link(target)
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"

    def light(colour, energy, elev, azim, sky, strength):
        sun.data.color, sun.data.energy = colour, energy
        sun.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))
        world.node_tree.nodes["Background"].inputs["Color"].default_value = sky
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = strength

    def shot(name, eye, look, lens=28, res=(1280, 800)):
        path = os.path.join(out_dir, name)
        scene.render.resolution_x, scene.render.resolution_y = res
        cam.data.lens = lens
        cam.location, target.location = to_blender(eye), to_blender(look)
        scene.render.filepath = path
        # no image flip: facing the facade, Unity -X is the viewer's right and to_blender() puts it at Blender +X,
        # the camera's right, so the Blender render already shows what Unity shows (incl. the sign text direction)
        bpy.ops.render.render(write_still=True)

    roots = {}
    for name, (obj, sign, people) in sets.items():
        obj.data.materials.append(mat)
        sign.data.materials.append(smat)
        sign.location = to_blender(sign["unity_position"])
        sign.parent = obj
        group = [obj]
        for pos, yaw in people:
            r = import_fbx(PED, pos, yaw)
            group.append(r)
        for side, house in ((-1, "TubeHouseB"), (1, "TubeHouseC")):
            half = 2.0 if house == "TubeHouseB" else 2.5
            width = TECH_W if name == "TechLobby" else CAFE_W
            group.append(import_fbx(os.path.join(HOUSES, house + ".fbx"), (side * (width / 2 + half), 0, 0)))
        roots[name] = group
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.materials:
            o.data.materials.append(mat)

    def show(name):
        for n, group in roots.items():
            for r in group:
                for o in [r] + list(r.children_recursive):
                    o.hide_render = n != name

    morning = ((1.0, 0.91, 0.78), 3.5, 35, 150, (0.55, 0.68, 0.82, 1), 1.0)
    show("TechLobby")
    light(*morning)
    shot("TechLobby_street.png", (-5.5, 1.6, 9.0), (0.5, 3.2, -2.0), 24)
    shot("TechLobby_front.png", (0.0, 1.6, 7.0), (0.0, 2.4, -3.0), 28)
    shot("TechLobby_threequarter.png", (16.0, 8.0, 24.0), (0.0, 9.0, -3.0), 30, (1280, 1000))
    show("GardenCafe")
    light(*morning)
    shot("GardenCafe_street.png", (-5.0, 1.6, 7.5), (0.5, 1.8, -2.0), 24)
    shot("GardenCafe_threequarter.png", (9.0, 6.5, 11.0), (0.0, 1.8, -2.5), 30)
    light((0.95, 0.62, 0.36), 3.0, 9, 110, (0.55, 0.42, 0.45, 1), 0.7)
    shot("GardenCafe_sunset.png", (-5.0, 1.6, 7.5), (0.5, 1.8, -2.0), 24)
    shot("GardenCafe_sunset_threequarter.png", (9.0, 6.5, 11.0), (0.0, 1.8, -2.5), 30)
    shot("GardenCafe_front.png", (0.0, 1.6, 6.0), (0.0, 1.8, -2.0), 28)


# where the characters stand in the previews (Unity, relative to the pivot) and their yaw
PEOPLE = {
    "TechLobby": [((-0.7, 0.3, -0.6), 0), ((-3.95, 0.3, -0.2), 20), ((0.0, 0.3, -5.45), 0)],
    "GardenCafe": [((-0.85, 0.06, -3.12), 0), ((0.55, 0.06, -1.9), -40)],
}


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sets, report = {}, []
    for make in (tech_lobby, garden_cafe):
        mesh, (sign_name, centre, size) = make()
        obj = mesh.build()
        sign = sign_quad(sign_name, centre, size)
        for o in (obj, sign):
            export(o)
        tris = len(obj.data.polygons)
        assert all(len(p.vertices) == 3 for p in obj.data.polygons)
        assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
        xs = [v.co.x for v in obj.data.vertices]
        report.append(f"{obj.name}: {tris} tris, width {max(xs) - min(xs):.2f} m | {sign_name} centre {centre} "
                      f"size {size}")
        sets[obj.name] = (obj, sign, PEOPLE[obj.name])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("DESTINATIONS " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(sets, argv[argv.index("--preview") + 1])


main()
