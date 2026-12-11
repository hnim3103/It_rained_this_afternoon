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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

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
        # the sets stand on the sidewalk (DestinationStage), and every camera stays in front of their facade
        coplanar.resolve(bm, self.col, 2, coplanar.eye(0.15), coplanar.backs())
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
    m.box((-hw + 0.2, 0, zh), (hw - 0.2, 0.06, -0.3), TILE)   # between the side walls, not flush with their faces
    for k, (px, pz) in enumerate(((0.05, -0.75), (-0.15, -1.45), (0.12, -2.15), (-0.1, -2.85), (0.0, -3.9))):
        m.cylinder("y", 0.06, 0.09, px, pz, 0.3 if k < 4 else 0.42, 6, CURB)
    # --- front wall: plinth, plaster, a band of breeze blocks (gạch bông gió) open to the garden, coping
    for xa, xb in ((-hw, -1.52), (1.52, hw)):   # inner ends in the gate pillars' sides (1.69 - 0.17): one plane, cut in
        m.box((max(xa, -hw + 0.005), 0, -0.33), (min(xb, hw - 0.005), 0.18, 0.03), STAIN, 0.02)   # ends off the side walls' plane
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
        # coping: 1 cm behind the gate pillar fronts, 5 cm out of their sides (3 cm needs 30.5 mm of depth from 164 m)
        m.box((min(xa - 0.03, 1.47), 0.88, -0.36), (max(xb + 0.03, -1.47), 0.98, 0.05), CREAM, 0.03)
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
        m.box((c - 0.2, 0, -0.42), (c + 0.2, 0.25, 0.08), STAIN, 0.02)   # the plinth's ends inside it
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
        m.box((x0 - 0.1, 0.78, zh - 0.05), (x1 + 0.1, 0.84, zh + 0.18), TILE, 0.02)          # sill, 1 cm under the opening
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


# ---------------------------------------------------------------- props shared by the levels 4-7 sets

def merge_fbx(m, name, pos, yaw=0.0):
    """Copies a palette-UV model exported by another build script (e.g. a traffic bike) into the set, its pivot at
    the Unity position pos, turned by yaw degrees; each face keeps the swatch its UVs point at. Faces turned away
    from the street (normal toward -Z) and undersides are dropped: a set is only ever seen from the street."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "Assets", "Art", "Models", name + ".fbx"))
    bpy.context.view_layer.update()
    rot = Matrix.Rotation(math.radians(yaw), 3, "Y")
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            uv = o.data.uv_layers[0].data
            verts = []
            for v in o.data.vertices:
                b = o.matrix_world @ v.co
                verts.append(m.bm.verts.new(to_blender(rot @ Vector((-b.x, b.z, -b.y)) + Vector(pos))))
            for p in o.data.polygons:
                nb = o.matrix_world.to_3x3() @ p.normal
                n = rot @ Vector((-nb.x, nb.z, -nb.y))
                if n.z < -0.3 * n.length or n.y < -0.7 * n.length:
                    continue
                f = m.bm.faces.new([verts[i] for i in p.vertices])
                su, sv = uv[p.loop_start].uv
                f[m.col] = round(su * 32 - 0.5) + 8 * round((1 - sv) * 32 - 0.5)
            bpy.data.meshes.remove(o.data)
        else:
            bpy.data.objects.remove(o)


def sheet(m, point, nu, nv, colour):
    """A thin two-sided cloth (tarp): point(u, v) gives the Unity position of grid coordinate u, v in 0..1."""
    for i in range(nu):
        for j in range(nv):
            c = [point(a / nu, b / nv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            m.quad(c, colour, (0, 1, 0))
            m.quad([(x, y - 0.012, z) for x, y, z in c], colour, (0, -1, 0))


def plastic_stool(m, x, z, colour, y=0.0, h=0.3):
    """Low Vietnamese plastic stool: a splayed square skirt with a hand hole on each side and a lipped seat."""
    m.add(loft([((x, y, z), 0.25, 0.25), ((x, y + h - 0.03, z), 0.2, 0.2)], 4, phase=math.pi / 4, caps=False), colour)
    m.add(loft([((x, y + h - 0.03, z), 0.215, 0.215), ((x, y + h, z), 0.215, 0.215)], 4, phase=math.pi / 4), colour)
    half = lambda yy: (0.25 - 0.05 * (yy - y) / (h - 0.03)) * math.cos(math.pi / 4)   # in the skirt's plane: cut in
    y0, y1 = y + 0.06, y + h - 0.1
    for k in range(4):
        r = Matrix.Rotation(k * math.pi / 2, 3, "Y")
        pts = [r @ Vector((half(yy), yy - y, s * 0.06)) + Vector((x, y, z)) for yy, s in ((y0, -1), (y0, 1), (y1, 1),
                                                                                         (y1, -1))]
        m.quad([tuple(p) for p in pts], DARK, tuple(r @ Vector((1, 0, 0))))


def flat_cap_grid(m, x0, x1, z0, z1, y, nx, nz, colour, size=0.05):
    """Little squares facing up (bottle caps in a crate, bowls seen from above)."""
    for i in range(nx):
        for j in range(nz):
            cx, cz = x0 + (x1 - x0) * (i + 0.5) / nx, z0 + (z1 - z0) * (j + 0.5) / nz
            m.quad([(cx - size / 2, y, cz - size / 2), (cx + size / 2, y, cz - size / 2),
                    (cx + size / 2, y, cz + size / 2), (cx - size / 2, y, cz + size / 2)], colour, (0, 1, 0))


def beer_crate(m, x, y, z, colour, caps=False):
    """Plastic beer crate (24 bottles), long side along X, hand holes on the short ends."""
    m.box((x - 0.21, y, z - 0.15), (x + 0.21, y + 0.28, z + 0.15), colour, 0.015)
    m.box((x - 0.215, y + 0.24, z - 0.155), (x + 0.215, y + 0.28, z + 0.155), colour)            # rim
    m.quad([(x - 0.08, y + 0.17, z + 0.152), (x + 0.08, y + 0.17, z + 0.152), (x + 0.08, y + 0.22, z + 0.152),
            (x - 0.08, y + 0.22, z + 0.152)], DARK, (0, 0, 1))                                   # hand hole
    if caps:   # bottle shoulders inside the rim: in the rim's top plane (a box under it only z-fought through it)
        m.quad([(x - 0.2, y + 0.28, z - 0.14), (x + 0.2, y + 0.28, z - 0.14), (x + 0.2, y + 0.28, z + 0.14),
                (x - 0.2, y + 0.28, z + 0.14)], SIGN_GREEN, (0, 1, 0))
        flat_cap_grid(m, x - 0.2, x + 0.2, z - 0.14, z + 0.14, y + 0.33, 6, 4, SIGN_YELLOW, 0.035)


def bottle(m, x, y, z, colour=SIGN_GREEN):
    m.cylinder("y", y, y + 0.17, x, z, 0.035, 6, colour)
    m.add(loft([((x, y + 0.17, z), 0.035, 0.035), ((x, y + 0.22, z), 0.014, 0.014), ((x, y + 0.27, z), 0.014, 0.014)],
               5), colour)


def bowl(m, x, y, z, r=0.07, colour=WHITE, fill=None):
    m.add(loft([((x, y, z), r * 0.5, r * 0.5), ((x, y + r * 0.7, z), r, r)], 6), colour)
    if fill is not None:
        m.add(ellipsoid((x, y + r * 0.7, z), (r * 0.85, r * 0.35, r * 0.85), 6, 2), fill)


def shirt(m, base, poly, colour):
    m.add(flat(poly, base, (0, -1, 0), (1, 0, 0)), colour, two_sided=True)


SHIRT = [(-0.1, 0.0), (0.1, 0.0), (0.28, 0.07), (0.25, 0.19), (0.16, 0.15), (0.16, 0.55), (-0.16, 0.55), (-0.16, 0.15),
         (-0.25, 0.19), (-0.28, 0.07)]
TROUSERS = [(-0.15, 0.0), (0.15, 0.0), (0.17, 0.62), (0.04, 0.62), (0.0, 0.16), (-0.04, 0.62), (-0.17, 0.62)]
TOWEL = [(-0.2, 0.0), (0.2, 0.0), (0.2, 0.42), (-0.2, 0.42)]


def awning(m, x0, x1, y, z, colour, out=0.7, drop=0.35, courses=4):
    """Small tiled awning sloping down from a wall at z (build_tube_houses.py), with two iron brackets."""
    prof = []
    for c in range(courses):
        zz, yy = z + out * c / courses, y - drop * c / courses
        prof += [(zz, yy), (zz + out / courses, yy - drop / courses + 0.05)]
    z_end, y_end = z + out, y - drop
    prof += [(z_end, y_end - 0.04), (z, y - 0.07)]
    m.extrude(prof[::-1], "x", x0, x1, colour)
    m.extrude([(z, y_end - 0.06), (z_end, y_end - 0.06), (z_end, y_end - 0.1), (z, y_end - 0.1)], "x", x0, x1, CREAM)
    for x in (x0 + 0.15, x1 - 0.15):
        m.extrude([(z, y - 0.6), (z, y - 0.1), (z + out - 0.1, y_end - 0.05)], "x", x - 0.02, x + 0.02, BLACK)


def ac_unit(m, x, y, z):
    """Split AC outdoor unit on two brackets, fan grille facing the street (build_tube_houses.py)."""
    m.box((x - 0.4, y, z + 0.02), (x + 0.4, y + 0.55, z + 0.32), CREAM, 0.025)
    m.cylinder("z", z + 0.32, z + 0.335, x - 0.1, y + 0.275, 0.21, 8, STAIN)
    m.box((x + 0.18, y + 0.08, z + 0.32), (x + 0.34, y + 0.47, z + 0.33), STAIN)
    for xx in (x - 0.3, x + 0.3):
        m.strip("z", z, z + 0.38, xx, y - 0.02, 0.04, METAL, facing="x")


def railing(m, x0, x1, y, z, colour=BLACK, h=1.0, bars=10):
    """Iron balcony rail along X at z: end posts, top rail, a mid bar and thin uprights."""
    for x in (x0 + 0.03, x1 - 0.03):
        m.box((x - 0.03, y, z - 0.03), (x + 0.03, y + h, z + 0.03), colour)
    m.box((x0, y + h - 0.05, z - 0.04), (x1, y + h + 0.02, z + 0.04), colour)
    m.strip("x", x0, x1, z, y + 0.2, 0.04, colour)
    for k in range(1, bars):
        m.strip("y", y, y + h - 0.05, x0 + (x1 - x0) * k / bars, z, 0.02, colour)


def tumble(bm, centre, rnd, degrees=30):
    """Turns a blob a little about X and Z so a cluster of them doesn't line up into a row of hexagons."""
    rotate(bm, centre, "X", rnd.uniform(-degrees, degrees))
    return rotate(bm, centre, "Z", rnd.uniform(-degrees, degrees))


def leafy_clump(m, centre, size, rnd, n=7, colours=(LEAF, LEAF_DARK)):
    """A faceted canopy: n overlapping low-poly blobs scattered round centre."""
    c = Vector(centre)
    for k in range(n):
        off = Vector((rnd.uniform(-1, 1) * size[0], rnd.uniform(-0.6, 0.8) * size[1], rnd.uniform(-1, 1) * size[2]))
        s = rnd.uniform(0.45, 0.7)
        p = c + off * 0.7
        m.add(tumble(ellipsoid(p, (size[0] * s, size[1] * s * 0.75, size[2] * s), 5, 3), p, rnd),
              colours[k % len(colours)])


# ---------------------------------------------------------------- FamilyHouse (levels 4 and 7)

FAMILY_W = 8.0
HEM_SIGN = ((2.175, 3.33, 0.172), (1.45, 0.36))   # on the arch over the alley mouth
XH0, XH1 = -4.0, 0.6                               # Minh's tube house; the hẻm runs from x = 0.6 to the neighbour wall


def hem_gate_leaf(m, hinge_x, s):
    """Green sheet-metal gate leaf, hinged at hinge_x, folded flat back against the alley wall (s = +1: the leaf
    closes toward +X)."""
    parts = []
    w, h = 1.38, 2.15
    parts.append((bbox((0.0, 0.05, -0.02), (w, 0.95, 0.0)), SIGN_GREEN))                   # lower sheet panel
    for y0, y1 in ((0.05, 0.11), (0.92, 0.99), (h - 0.07, h)):
        parts.append((bbox((0.0, y0, -0.03), (w, y1, 0.02)), SIGN_GREEN))                   # rails
    for u0 in (0.0, w - 0.06):
        parts.append((bbox((u0, 0.05, -0.03), (u0 + 0.06, h, 0.02)), SIGN_GREEN))           # stiles
    for k in range(1, 7):
        u = w * k / 7
        parts.append((bbox((u - 0.014, 0.99, -0.014), (u + 0.014, h - 0.07, 0.014)), SIGN_GREEN))
        parts.append((loft([((u, h, 0), 0.03, 0.03), ((u, h + 0.12, 0), 0.002, 0.002)], 3), SIGN_GREEN))  # spear tips
    for y in (0.35, 0.65):                                                                  # pressed ribs
        parts.append((bbox((0.1, y, 0.0), (w - 0.1, y + 0.05, 0.012)), LEAF_DARK))
    parts.append((bbox((w - 0.16, 1.0, 0.02), (w - 0.1, 1.2, 0.05)), METAL))                # latch
    for p, c in parts:
        if s < 0:
            bmesh.ops.scale(p, vec=(-1, 1, 1), verts=p.verts)
        rotate(p, (0, 0, 0), "Y", 90 * s)
        m.add(move(p, (hinge_x, 0.0, 0.08)), c)


def mango_tree(m, x, z):
    rnd = random.Random(42)
    pot(m, x, 0, z, 0.34, 0.55, ROOF_TILE, 8)
    m.box((x - 0.36, 0.0, z - 0.36), (x + 0.36, 0.06, z + 0.36), STAIN)                     # tile it stands on
    base = Vector((x, 0.5, z))
    fork = base + Vector((0.05, 0.9, 0.0))
    m.add(loft([(base, 0.08, 0.08), (base + Vector((0.0, 0.5, 0.02)), 0.07, 0.07), (fork, 0.06, 0.06)], 5), WOOD)
    tips = []
    for dx, dy, dz in ((-0.55, 0.75, 0.25), (0.5, 0.8, 0.15), (0.0, 1.0, -0.1)):
        tip = fork + Vector((dx, dy, dz))
        m.add(loft([(fork, 0.05, 0.05), (fork.lerp(tip, 0.5) + Vector((0, 0.08, 0)), 0.04, 0.04), (tip, 0.03, 0.03)],
                   4), WOOD)
        tips.append(tip)
    for t in tips:
        leafy_clump(m, t + Vector((0, 0.15, 0)), (0.6, 0.42, 0.55), rnd, 4)
    for k, (dx, dy, dz) in enumerate(((-0.45, 0.25, 0.4), (0.4, 0.3, 0.45), (0.1, 0.2, 0.62), (-0.2, 0.35, 0.55))):
        c = fork + Vector((dx, dy + 0.35, dz))
        m.add(ellipsoid(c, (0.055, 0.08, 0.05), 5, 3), SIGN_YELLOW if k % 2 else SIGN_GREEN)  # mangoes


def altar(m, x, z):
    """Family altar shelf on the back wall (z = back face): red lacquered shelf and canopy, photo, lamps, fruit."""
    m.box((x - 0.75, 1.75, z), (x + 0.75, 2.85, z + 0.02), RED)                             # red backing panel
    m.box((x - 0.7, 1.9, z), (x + 0.7, 2.0, z + 0.42), RED, 0.02)                          # shelf
    m.box((x - 0.72, 1.98, z + 0.38), (x + 0.72, 2.03, z + 0.45), SIGN_YELLOW)             # gilt edge
    for s in (-1, 1):
        m.add(loft([((x + s * 0.55, 1.9, z + 0.02), 0.02, 0.02), ((x + s * 0.55, 1.62, z + 0.02), 0.02, 0.02),
                    ((x + s * 0.55, 1.9, z + 0.32), 0.02, 0.02)], 4), WOOD)                 # brackets
        m.cylinder("y", 2.03, 2.25, x + s * 0.5, z + 0.25, 0.04, 6, RED)                    # lamps
        m.add(bulb((x + s * 0.5, 2.31, z + 0.25), 0.05), BULB)
        m.box((x + s * 0.72 - 0.05, 2.0, z), (x + s * 0.72 + 0.05, 2.85, z + 0.12), RED)   # side posts
    m.box((x - 0.78, 2.85, z), (x + 0.78, 2.97, z + 0.5), RED, 0.03)                        # canopy
    m.box((x - 0.8, 2.82, z + 0.44), (x + 0.8, 2.87, z + 0.52), SIGN_YELLOW)
    m.box((x - 0.22, 2.06, z + 0.04), (x + 0.22, 2.62, z + 0.08), BLACK)                    # framed photo
    m.box((x - 0.17, 2.12, z + 0.08), (x + 0.17, 2.56, z + 0.085), CREAM)
    m.cylinder("y", 2.03, 2.15, x, z + 0.3, 0.07, 8, SIGN_YELLOW)                           # incense pot
    for k in range(3):
        m.strip("y", 2.15, 2.4, x - 0.03 + 0.03 * k, z + 0.3, 0.008, WOOD)                 # incense sticks
    m.add(loft([((x - 0.3, 2.03, z + 0.3), 0.04, 0.04), ((x - 0.3, 2.07, z + 0.3), 0.12, 0.12)], 6), SIGN_YELLOW)
    for k, (dx, dz, c) in enumerate(((-0.05, 0.0, TARP_ORANGE), (0.05, 0.03, SIGN_YELLOW), (0.0, -0.05, LEAF),
                                     (0.0, 0.03, TARP_ORANGE))):
        m.add(ellipsoid((x - 0.3 + dx, 2.11 + 0.05 * (k == 3), z + 0.3 + dz), (0.055, 0.05, 0.055), 4, 2), c)
    m.add(loft([((x + 0.3, 2.03, z + 0.3), 0.03, 0.03), ((x + 0.3, 2.2, z + 0.3), 0.04, 0.04)], 6), WHITE)  # vase
    for k in range(3):
        m.add(ellipsoid((x + 0.28 + 0.03 * k, 2.25 + 0.03 * (k % 2), z + 0.3), (0.04, 0.04, 0.04), 4, 2),
              SIGN_YELLOW)


def dining_table(m, x, z, y):
    """Level 7: the family dinner laid on a wooden table with stools round it."""
    m.box((x - 0.85, y + 0.7, z - 0.4), (x + 0.85, y + 0.75, z + 0.4), WOOD, 0.015)
    for dx in (-0.78, 0.78):
        for dz in (-0.33, 0.33):
            m.box((x + dx - 0.025, y, z + dz - 0.025), (x + dx + 0.025, y + 0.7, z + dz + 0.025), WOOD)
    ty = y + 0.75
    for dx in (-0.6, 0.0, 0.6):
        for dz in (-0.25, 0.25):
            bowl(m, x + dx, ty, z + dz, 0.055)                                              # rice bowls (capped)
            m.strip("x", x + dx + 0.07, x + dx + 0.28, z + dz, ty + 0.01, 0.012, WOOD, facing="y")  # chopsticks
    m.cylinder("y", ty, ty + 0.16, x - 0.3, z, 0.13, 8, METAL)                              # soup pot (canh chua)
    m.cylinder("y", ty + 0.16, ty + 0.18, x - 0.3, z, 0.14, 8, METAL)
    m.add(ellipsoid((x + 0.05, ty + 0.01, z), (0.2, 0.02, 0.1), 6, 2), WHITE)               # fish plate
    m.add(ellipsoid((x + 0.05, ty + 0.04, z), (0.14, 0.035, 0.05), 6, 3), TARP_ORANGE)
    bowl(m, x + 0.45, ty, z, 0.1, WHITE, LEAF)                                              # morning glory
    for dx in (-0.45, 0.45):
        for dz, c in ((-0.62, STOOL), (0.62, SIGN_BLUE)):
            plastic_stool(m, x + dx, z + dz, c, y, 0.42)
    m.cylinder("y", y, y + 0.32, x + 1.1, z - 0.2, 0.15, 8, WHITE)                          # rice cooker on the floor
    m.add(ellipsoid((x + 1.1, y + 0.32, z - 0.2), (0.15, 0.06, 0.15), 8, 2), METAL)


def family_house(night=False):
    m = Mesh("FamilyHouseNight" if night else "FamilyHouse")
    hw = FAMILY_W / 2
    gh, fh, nf = 3.4, 3.2, 2
    top = gh + nf * fh
    fl = 0.15                                   # ground-floor level, a ramp up from the sidewalk
    glass = SIGN_YELLOW if night else GLASS
    lamp = BULB if night else WHITE
    rx0, rx1, rz = -3.7, 0.3, -6.0              # the front room

    # --- tube house shell: upper floors, the room's back wall and ceiling, side piers
    m.box((XH0, gh, -10.0), (XH1, top, -0.2), YELLOW)
    m.box((XH0, 0, -10.0), (XH1, gh, rz - 0.2), YELLOW)
    m.box((-2.9, fl, rz - 0.2), (rx1, gh, rz), MINT)                                        # back wall
    m.box((rx0, 2.3, rz - 0.2), (-2.9, gh, rz), MINT)                                       # over the stairwell
    m.quad([(rx0, fl, rz - 0.19), (-2.9, fl, rz - 0.19), (-2.9, 2.3, rz - 0.19), (rx0, 2.3, rz - 0.19)], BLACK,
           (0, 0, 1))
    m.box((rx0, gh - 0.12, rz), (rx1, gh, -0.2), CREAM)                                     # ceiling
    m.box((rx0, 0, rz), (rx1, fl, 0.0), TILE)                                               # floor
    for k in range(1, 6):                                                                   # tile joints
        m.strip("x", rx0, rx1, -k, fl + 0.002, 0.02, CURB, facing="y")
    m.quad([(rx1 - 0.002, fl, rz), (rx1 - 0.002, fl, -0.25), (rx1 - 0.002, gh - 0.12, -0.25),
            (rx1 - 0.002, gh - 0.12, rz)], MINT, (-1, 0, 0))
    m.quad([(rx0 + 0.002, fl, rz), (rx0 + 0.002, fl, -0.25), (rx0 + 0.002, gh - 0.12, -0.25),
            (rx0 + 0.002, gh - 0.12, rz)], MINT, (1, 0, 0))
    for x0, x1 in ((XH0, rx0), (rx1, XH1)):
        m.box((x0, 0, rz), (x1, gh, 0.06), YELLOW, 0.03)
        m.box((x0 - 0.02, 0, -0.3), (x1 + 0.02, 0.4, 0.09), STAIN, 0.02)                    # plinth
        m.box((x0 + 0.04, 0.4, 0.06), (x0 + 0.08, 3.0, 0.1), METAL)                          # shutter guide
    m.box((XH0, 3.0, -0.25), (XH1, gh, 0.0), YELLOW)                                        # band over the door
    m.box((rx0 - 0.05, 3.0, -0.12), (rx1 + 0.05, 3.32, 0.16), METAL, 0.04)                  # roll-up shutter box
    m.strip("x", rx0, rx1, 0.165, 3.12, 0.03, STAIN)
    m.extrude([(0.0, 0.0), (0.5, 0.0), (0.0, fl)], "x", rx0 + 0.05, rx1 - 0.05, CURB)       # ramp
    # first-floor slab, cornices, pilasters
    m.box((XH0 - 0.05, gh - 0.06, -0.2), (XH1 + 0.05, gh + 0.12, 0.26), CREAM, 0.03)
    m.box((XH0 - 0.05, gh + fh - 0.06, -0.2), (XH1 + 0.05, gh + fh + 0.08, 0.2), CREAM, 0.03)
    for x0, x1 in ((XH0, XH0 + 0.25), (XH1 - 0.25, XH1)):
        m.box((x0, gh, -0.2), (x1, top, 0.06), CREAM, 0.02)

    # --- floor 1: balcony with an aluminium sliding door, a grilled window, and the laundry
    f = gh
    m.infill(XH0 + 0.25, XH1 - 0.25, f + 0.12, f + fh - 0.06, 0.0,
             [(-3.4, -1.1, f + 0.15, f + 2.55), (-0.75, 0.1, f + 0.95, f + 2.3)], YELLOW, glass)
    m.frame(-3.4, -1.1, f + 0.15, f + 2.55, -0.02, METAL, mullions=1, transom=f + 2.15)
    m.frame(-0.75, 0.1, f + 0.95, f + 2.3, -0.02, METAL, mullions=0)
    for k in range(1, 6):
        m.strip("y", f + 0.95, f + 2.3, -0.75 + 0.85 * k / 6, 0.03, 0.02, BLACK)             # window grille
    m.box((-0.85, f + 0.88, -0.02), (0.2, f + 0.95, 0.1), CREAM)
    m.box((XH0 + 0.2, f + 0.05, 0.0), (XH1 - 0.2, f + 0.2, 0.95), TILE, 0.03)                # balcony slab
    m.box((XH0 + 0.2, f + 0.2, 0.84), (XH1 - 0.2, f + 0.45, 0.95), YELLOW)                  # low kerb wall
    railing(m, XH0 + 0.2, XH1 - 0.2, f + 0.45, 0.9, BLACK, 0.6, 14)
    for s, x in ((-1, XH0 + 0.23), (1, XH1 - 0.23)):
        m.box((x - 0.03, f + 0.2, 0.84), (x + 0.03, f + 2.25, 0.9), BLACK)                  # laundry poles
    m.add(loft([((XH0 + 0.23, f + 2.2, 0.87), 0.006, 0.006), ((-1.7, f + 2.1, 0.87), 0.006, 0.006),
                ((XH1 - 0.23, f + 2.2, 0.87), 0.006, 0.006)], 3), BLACK)
    for k, (x, poly, c) in enumerate(((-3.35, SHIRT, TARP_BLUE), (-2.75, TROUSERS, DARK), (-2.15, SHIRT, WHITE),
                                      (-1.55, TOWEL, PINK), (-0.95, SHIRT, RED), (-0.35, TROUSERS, SIGN_BLUE),
                                      (0.15, TOWEL, SIGN_YELLOW))):
        sag = 0.1 * (1 - abs(x + 1.7) / 2.1)
        shirt(m, (x, f + 2.2 - sag, 0.87 + 0.012 * (k % 2)), poly, c)
    for px, c in ((-3.6, ROOF_TILE), (0.1, ROOF_TILE)):
        pot(m, px, f + 0.45, 0.88, 0.1, 0.18, c, 6)
        m.add(ellipsoid((px, f + 0.73, 0.88), (0.17, 0.16, 0.12)), LEAF)

    # --- floor 2: wide window under a tiled awning, AC unit, flower box
    f = gh + fh
    m.infill(XH0 + 0.25, XH1 - 0.25, f + 0.08, top - 0.05, 0.0, [(-3.2, -1.0, f + 0.9, f + 2.35)], YELLOW, glass)
    m.frame(-3.2, -1.0, f + 0.9, f + 2.35, -0.02, WOOD, mullions=2)
    m.louvres(-0.95, -0.3, f + 0.9, f + 2.35, 0.0, WOOD, BLACK, leaves=1)                   # a shutter folded open
    awning(m, -3.45, -0.75, f + 2.9, 0.0, ROOF_TILE, 0.65, 0.35)
    m.box((-3.3, f + 0.62, 0.0), (-0.9, f + 0.9, 0.3), CREAM, 0.02)                         # flower box
    for k in range(5):
        m.add(ellipsoid((-3.1 + 0.48 * k, f + 0.98, 0.17), (0.2, 0.14, 0.15)), LEAF if k % 2 else LEAF_DARK)
        if k % 2 == 0:
            m.add(ellipsoid((-3.0 + 0.48 * k, f + 1.08, 0.24), (0.07, 0.06, 0.06), 4, 2), RED)
    ac_unit(m, -0.05, f + 0.35, 0.0)
    m.add(loft([((0.25, f + 0.55, 0.12), 0.015, 0.015), ((0.42, f + 0.4, 0.05), 0.015, 0.015),
                ((0.42, gh + 0.4, 0.05), 0.015, 0.015)], 4), WHITE)                         # AC pipe
    # parapet, roof terrace, stainless water tank
    m.box((XH0, top, -10.0), (XH1, top + 0.9, -0.2), YELLOW)
    m.box((XH0 + 0.2, top + 0.9 - 0.95, -9.8), (XH1 - 0.2, top + 0.9, -0.4), YELLOW)         # roof floor (hidden)
    m.box((XH0 - 0.05, top + 0.9, -0.25), (XH1 + 0.05, top + 1.0, 0.1), CREAM, 0.03)
    m.infill(XH0 + 0.25, XH1 - 0.25, top + 0.05, top + 0.85, 0.0,
             [(-3.55 + 0.9 * k, -2.85 + 0.9 * k, top + 0.25, top + 0.7) for k in range(4)], YELLOW, BLACK, 0.06)
    for k in range(4):
        x = -3.2 + 0.9 * k
        m.quad([(x - 0.3, top + 0.475, -0.055), (x, top + 0.69, -0.055), (x + 0.3, top + 0.475, -0.055),
                (x, top + 0.26, -0.055)], YELLOW, (0, 0, 1))                                # breeze-block diamonds
    y = top + 0.9
    for dx in (-0.55, 0.55):
        m.extrude([(-2.45, y), (-1.55, y), (-1.55, y + 0.45), (-1.75, y + 0.3), (-2.25, y + 0.3), (-2.45, y + 0.45)],
                  "x", -1.7 + dx - 0.05, -1.7 + dx + 0.05, METAL)
    m.cylinder("x", -2.55, -0.85, -2.0, y + 0.75, 0.48, 10, METAL)
    m.cylinder("y", y + 1.2, y + 1.32, -1.7, -2.0, 0.14, 8, METAL)
    for x, y0, n in ((-3.85, top - 0.1, 1.6), (0.45, top - 0.1, 2.2), (-2.4, gh - 0.05, 0.6)):
        m.quad([(x - 0.03, y0 - n, 0.065), (x + 0.03, y0 - n, 0.065), (x + 0.08, y0, 0.065), (x - 0.08, y0, 0.065)],
               STAIN, (0, 0, 1))                                                             # rain streaks
    # alley side of the house: a window per floor, electricity meters, a cable bundle
    for yy in (gh + 1.0, gh + fh + 1.0):
        m.quad([(XH1 + 0.003, yy, -3.0), (XH1 + 0.003, yy, -3.9), (XH1 + 0.003, yy + 1.1, -3.9),
                (XH1 + 0.003, yy + 1.1, -3.0)], glass, (1, 0, 0))
        for zz in (-2.97, -3.93):
            m.box((XH1, yy - 0.03, zz - 0.03), (XH1 + 0.05, yy + 1.13, zz + 0.03), CREAM)
        m.box((XH1, yy - 0.08, -4.0), (XH1 + 0.1, yy - 0.02, -2.9), CREAM)
        for k in range(4):
            m.strip("y", yy, yy + 1.1, -3.1 - 0.23 * k, XH1 + 0.04, 0.02, BLACK, facing="x")
    for k in range(3):
        z0 = -0.45 - 0.32 * k
        m.box((XH1, 1.45, z0 - 0.13), (XH1 + 0.12, 1.85, z0 + 0.13), METAL, 0.01)
        m.quad([(XH1 + 0.121, 1.62, z0 - 0.07), (XH1 + 0.121, 1.62, z0 + 0.07), (XH1 + 0.121, 1.76, z0 + 0.07),
                (XH1 + 0.121, 1.76, z0 - 0.07)], GLASS, (1, 0, 0))
        m.add(loft([((XH1 + 0.06, 1.85, z0), 0.012, 0.012), ((XH1 + 0.06, 3.6, z0 - 0.1), 0.012, 0.012)], 3), BLACK)
    m.add(loft([((XH1 + 0.06, 3.6, -0.5), 0.03, 0.03), ((2.2, 3.25, -1.6), 0.03, 0.03),
                ((hw - 0.25, 3.15, -2.2), 0.03, 0.03)], 4), BLACK)                          # wires across the alley
    m.add(loft([((XH1 + 0.06, 4.1, -5.0), 0.015, 0.015), ((2.2, 3.55, -4.6), 0.015, 0.015),
                ((hw - 0.25, 3.25, -4.4), 0.015, 0.015)], 3), BLACK)

    # --- the hẻm: concrete lane, gutter, neighbour wall, a house at the far end, a lamp
    ax0, ax1 = XH1, hw - 0.25
    m.box((ax0, 0, -10.0), (ax1, 0.04, 0.0), CURB)
    m.box((ax0, 0.04, -10.0), (ax0 + 0.2, 0.045, 0.0), DARK)                                 # gutter
    for k in range(1, 5):
        m.strip("x", ax0, ax1, -2.0 * k, 0.042, 0.03, STAIN, facing="y")
    m.box((ax1, 0, -10.0), (hw, 3.2, 0.0), BLUEGREY)
    m.box((ax1 - 0.03, 3.2, -10.0), (hw + 0.02, 3.3, 0.04), CREAM)
    m.box((ax1 - 0.02, 0, -10.0), (hw + 0.02, 0.35, 0.04), STAIN)
    for z0, n in ((-1.4, 1.2), (-4.2, 1.8), (-7.5, 1.0)):
        m.quad([(ax1 - 0.003, 3.2, z0 - 0.1), (ax1 - 0.003, 3.2, z0 + 0.1), (ax1 - 0.003, 3.2 - n, z0 + 0.03),
                (ax1 - 0.003, 3.2 - n, z0 - 0.03)], STAIN, (-1, 0, 0))
    m.box((ax0, 0, -10.2), (ax1, 4.8, -10.0), PINK)                                         # house at the far end
    m.infill(ax0, ax1, 0.04, 4.8, -9.9, [(1.4, 2.6, 0.04, 2.3)], PINK, WOOD, 0.1)
    m.box((ax0, 0.04, -10.0), (ax1, 4.8, -9.9), PINK)
    for x in (1.7, 2.3):
        m.strip("y", 0.04, 2.3, x, -9.98, 0.03, BLACK)
    m.box((1.25, 2.3, -9.9), (2.75, 2.45, -9.6), CREAM)
    m.box((ax1 - 0.3, 2.6, -3.05), (ax1, 2.64, -2.95), BLACK)                              # alley lamp bracket
    m.add(loft([((ax1 - 0.28, 2.64, -3.0), 0.01, 0.01), ((ax1 - 0.28, 2.5, -3.0), 0.01, 0.01)], 3), BLACK)
    m.add(loft([((ax1 - 0.28, 2.5, -3.0), 0.02, 0.02), ((ax1 - 0.28, 2.44, -3.0), 0.1, 0.1)], 6), SIGN_GREEN)
    m.add(bulb((ax1 - 0.28, 2.4, -3.0), 0.05), BULB)

    # --- alley gate: green posts, an arch with the HẺM sign, two leaves folded back against the walls
    gx0, gx1, gz = 0.82, 3.53, 0.12
    for x in (gx0, gx1):
        m.box((x - 0.07, 0.0, gz - 0.07), (x + 0.07, 3.0, gz + 0.07), SIGN_GREEN, 0.02)
        m.box((x - 0.1, 0.0, gz - 0.1), (x + 0.1, 0.12, gz + 0.1), STAIN)
        m.add(ellipsoid((x, 3.06, gz), (0.07, 0.07, 0.07), 6, 3), SIGN_GREEN)
    cx, ra = (gx0 + gx1) / 2, (gx1 - gx0) / 2
    m.box((gx0, 2.95, gz - 0.04), (gx1, 3.03, gz + 0.04), SIGN_GREEN)                       # lintel
    arch = [((cx - ra * math.cos(a), 3.0 + 0.78 * math.sin(a), gz), 0.045, 0.045)
            for a in (math.pi * k / 10 for k in range(11))]
    m.add(loft(arch, 4, ref=(0, 0, 1), phase=math.pi / 4), SIGN_GREEN)
    for x in (gx0 + 0.25, gx0 + 0.45, gx1 - 0.45, gx1 - 0.25):
        yt = 3.0 + 0.78 * math.sqrt(max(0.0, 1 - ((x - cx) / ra) ** 2))
        m.strip("y", 3.02, yt, x, gz, 0.025, SIGN_GREEN)
    (sx, sy, sz), (sw, sh) = HEM_SIGN
    m.box((sx - sw / 2 - 0.06, sy - sh / 2 - 0.06, gz - 0.03), (sx + sw / 2 + 0.06, sy + sh / 2 + 0.06, gz + 0.04),
          SIGN_GREEN, 0.015)
    m.box((sx - sw / 2, sy - sh / 2, gz + 0.04), (sx + sw / 2, sy + sh / 2, sz - 0.002), CREAM)
    hem_gate_leaf(m, gx0 + 0.1, 1)
    hem_gate_leaf(m, gx1 - 0.1, -1)

    # --- the front room: two motorbikes, altar, TV, low table, stairs, fan, tube light
    merge_fbx(m, "Traffic/TrafficWave", (-3.05, fl, -2.0), 0)
    merge_fbx(m, "Traffic/TrafficCub", (-2.0, fl, -2.55), 7)
    altar(m, -1.1, rz)
    m.box((rx1 - 0.3, fl, -2.95), (rx1, fl + 0.48, -1.45), WOOD, 0.02)                       # TV cabinet
    m.box((rx1 - 0.29, fl + 0.18, -2.9), (rx1 - 0.295, fl + 0.4, -1.5), BLACK)
    m.box((rx1 - 0.14, fl + 0.5, -2.75), (rx1 - 0.08, fl + 1.12, -1.65), BLACK)              # TV
    m.quad([(rx1 - 0.141, fl + 0.54, -2.71), (rx1 - 0.141, fl + 0.54, -1.69), (rx1 - 0.141, fl + 1.08, -1.69),
            (rx1 - 0.141, fl + 1.08, -2.71)], BLUEGREY if night else GLASS, (-1, 0, 0))
    m.box((rx1 - 0.13, fl + 0.48, -2.3), (rx1 - 0.09, fl + 0.5, -2.1), BLACK)
    m.box((-1.25, fl + 0.32, -2.55), (-0.45, fl + 0.36, -1.75), WOOD, 0.01)                 # low table
    for dx in (-0.36, 0.36):
        m.box((-0.85 + dx - 0.02, fl, -2.5), (-0.85 + dx + 0.02, fl + 0.32, -1.8), WOOD)
    m.add(loft([((-1.0, fl + 0.36, -2.15), 0.06, 0.06), ((-1.0, fl + 0.46, -2.15), 0.07, 0.07),
                ((-1.0, fl + 0.5, -2.15), 0.03, 0.03)], 6), WHITE)                          # teapot
    for dx in (-0.75, -0.65):
        m.cylinder("y", fl + 0.36, fl + 0.41, dx, -2.0, 0.025, 5, WHITE)
    plastic_stool(m, -0.85, -1.35, SIGN_BLUE, fl, 0.27)
    plastic_stool(m, -1.55, -2.15, STOOL, fl, 0.27)
    plastic_stool(m, -0.35, -0.55, STOOL, fl, 0.3)                                          # Grandma's, at the door
    steps = [(-3.6, fl)]                                                                    # stairs to the back
    for k in range(10):
        z1 = -3.6 - 0.24 * k
        steps += [(z1, fl + 0.18 * (k + 1)), (z1 - 0.24, fl + 0.18 * (k + 1))]
    m.extrude(steps + [(rz, fl)], "x", rx0, -2.92, TILE)
    m.add(loft([((-2.95, fl + 0.95, -3.55), 0.02, 0.02), ((-2.95, fl + 0.95 + 1.8, -6.0), 0.02, 0.02)], 4), WOOD)
    for k in range(5):
        z = -3.65 - 0.5 * k
        m.strip("y", fl + 0.18 * (1 + 2 * k), fl + 0.95 + 0.37 * (2 * k + 0.1), -2.95, z, 0.02, BLACK)
    m.box((rx1 - 0.06, 2.75, -4.6), (rx1, 2.83, -3.4), METAL)                                # tube light
    m.box((rx1 - 0.09, 2.76, -4.55), (rx1 - 0.06, 2.82, -3.45), lamp)
    m.quad([(-2.2, gh - 0.121, -3.6), (-1.0, gh - 0.121, -3.6), (-1.0, gh - 0.121, -3.4), (-2.2, gh - 0.121, -3.4)],
           lamp, (0, -1, 0))                                                                # ceiling light panel
    fan = (-1.5, gh - 0.12, -1.6)
    m.add(loft([(fan, 0.015, 0.015), ((fan[0], fan[1] - 0.35, fan[2]), 0.015, 0.015)], 4), WHITE)
    m.cylinder("y", fan[1] - 0.45, fan[1] - 0.33, fan[0], fan[2], 0.09, 8, WHITE)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        d = Vector((math.cos(a), 0, math.sin(a)))
        m.add(flat([(-0.05, 0.08), (0.06, 0.08), (0.07, 0.62), (-0.06, 0.62)], (fan[0], fan[1] - 0.4, fan[2]), d,
                   d.cross(Vector((0, 1, 0)))), WOOD, two_sided=True)
    m.cylinder("x", rx1 - 0.03, rx1, -4.6, 2.45, 0.16, 10, WHITE)                            # wall clock
    m.cylinder("x", rx1 - 0.04, rx1 - 0.03, -4.6, 2.45, 0.13, 10, CREAM)
    m.box((0.0, 1.3, rz), (0.25, 1.75, rz + 0.01), RED)                                      # tear-off calendar
    m.box((0.03, 1.33, rz + 0.01), (0.22, 1.55, rz + 0.015), WHITE)
    for k, (dz, c) in enumerate(((-0.4, RED), (-0.6, SIGN_BLUE), (-0.8, DARK))):            # sandals by the door
        m.box((-3.4 + 0.25 * k, fl, -0.45 + 0.08 * k), (-3.3 + 0.25 * k, fl + 0.03, -0.2 + 0.08 * k), c)
    if night:
        dining_table(m, -0.95, -4.75, fl)

    # --- outside: the potted mango by the alley, ferns, a scooter-washing bucket
    mango_tree(m, 0.2, 0.55)
    fern(m, -3.75, 0.0, 0.4, 23, ROOF_TILE, 0.85)
    m.add(loft([((-3.25, 0.0, 0.35), 0.13, 0.13), ((-3.25, 0.3, 0.35), 0.16, 0.16)], 8), SIGN_BLUE)  # bucket
    return m, ("HemSign",) + HEM_SIGN


def family_house_night():
    return family_house(True)


# ---------------------------------------------------------------- QuanNhau (level 5)

NHAU_W = 6.0
NHAU_SIGN = ((2.3, 1.2, 2.73), (0.72, 0.9))       # the hand-painted menu board standing at the curb


def steel_table(m, x, z, stools):
    m.box((x - 0.45, 0.46, z - 0.3), (x + 0.45, 0.5, z + 0.3), METAL, 0.012)
    m.box((x - 0.46, 0.43, z - 0.31), (x + 0.46, 0.46, z + 0.31), METAL)                    # folded lip
    for dx in (-0.4, 0.4):
        for dz in (-0.25, 0.25):
            m.box((x + dx - 0.015, 0, z + dz - 0.015), (x + dx + 0.015, 0.43, z + dz + 0.015), METAL)
    for k, (dx, dz) in enumerate(stools):
        plastic_stool(m, x + dx, z + dz, STOOL if k % 2 else SIGN_BLUE, 0.0, 0.27)


def quan_nhau():
    m = Mesh("QuanNhau")
    hw = NHAU_W / 2
    gh, fh, nf = 3.4, 3.1, 2
    top = gh + nf * fh
    rz = -5.0
    rnd = random.Random(8)
    # --- the plain shophouse: open front room, cream upper floors
    m.box((-hw, gh, -10.0), (hw, top, -0.2), CREAM)
    m.box((-hw, 0, -10.0), (hw, gh, rz - 0.2), CREAM)
    m.box((-hw + 0.3, 0.06, rz - 0.2), (hw - 0.3, gh, rz), BLUEGREY)                        # tiled back wall
    for k in range(1, 6):
        m.strip("x", -hw + 0.3, hw - 0.3, rz + 0.003, 0.06 + 0.3 * k, 0.015, WHITE)
    m.box((-hw + 0.3, gh - 0.12, rz), (hw - 0.3, gh, -0.2), CREAM)
    m.box((-hw + 0.3, 0, rz), (hw - 0.3, 0.06, 0.0), TILE)
    for s in (-1, 1):
        x0, x1 = (-hw, -hw + 0.3) if s < 0 else (hw - 0.3, hw)
        m.box((x0, 0, rz), (x1, gh, 0.06), CREAM, 0.03)
        m.box((x0 - 0.02, 0, -0.3), (x1 + 0.02, 0.35, 0.09), STAIN, 0.02)
        xi = x1 if s < 0 else x0
        m.quad([(xi - s * 0.002, 0.06, rz), (xi - s * 0.002, 0.06, -0.25), (xi - s * 0.002, gh - 0.12, -0.25),
                (xi - s * 0.002, gh - 0.12, rz)], WHITE, (-s, 0, 0))
    m.box((-hw, 2.95, -0.25), (hw, gh, 0.0), CREAM)
    m.box((-hw + 0.25, 2.95, -0.12), (hw - 0.25, 3.25, 0.16), METAL, 0.04)                   # shutter box
    m.box((-hw - 0.05, gh - 0.06, -0.2), (hw + 0.05, gh + 0.12, 0.26), WHITE, 0.03)
    m.box((-hw - 0.05, gh + fh - 0.06, -0.2), (hw + 0.05, gh + fh + 0.08, 0.2), WHITE, 0.03)
    # inside: drinks fridge, steel counter with a stock pot and a gas ring, stacked stools, a shelf of bottles
    m.box((1.6, 0.06, rz), (2.55, 2.0, rz + 0.65), WHITE, 0.03)
    m.box((1.68, 0.2, rz + 0.65), (2.47, 1.72, rz + 0.67), GLASS)
    for y in (0.55, 0.95, 1.35):
        m.strip("x", 1.7, 2.45, rz + 0.672, y, 0.03, METAL)
        for k in range(6):
            m.box((1.75 + 0.12 * k, y + 0.02, rz + 0.55), (1.8 + 0.12 * k, y + 0.28, rz + 0.6),
                  (SIGN_GREEN, RED, SIGN_YELLOW)[(k + int(y * 3)) % 3])
    m.box((1.6, 1.75, rz + 0.65), (2.55, 2.0, rz + 0.69), RED)
    m.box((1.75, 1.82, rz + 0.69), (2.4, 1.93, rz + 0.695), SIGN_YELLOW)
    m.box((-2.65, 0.06, rz), (-0.7, 0.88, rz + 0.6), METAL, 0.02)                            # counter
    m.box((-2.67, 0.88, rz), (-0.68, 0.92, rz + 0.62), METAL)
    m.cylinder("y", 0.92, 1.3, -2.1, rz + 0.3, 0.2, 10, METAL)
    m.cylinder("y", 1.3, 1.33, -2.1, rz + 0.3, 0.21, 10, STAIN)
    m.cylinder("y", 0.92, 0.98, -1.35, rz + 0.3, 0.17, 8, BLACK)
    m.box((-2.6, 1.6, rz), (-0.75, 1.64, rz + 0.25), WOOD)                                   # wall shelf
    for k in range(8):
        bottle(m, -2.45 + 0.23 * k, 1.64, rz + 0.12, (SIGN_GREEN, WOOD, CREAM)[k % 3])
    for k in range(6):
        plastic_stool(m, -0.25, rz + 0.45, RED if k % 2 else STOOL, 0.06 + 0.07 * k, 0.27)  # stacked stools
    m.cylinder("z", rz, rz + 0.06, 0.6, 2.3, 0.22, 10, WHITE)                                # wall fan
    m.cylinder("z", rz + 0.06, rz + 0.12, 0.6, 2.3, 0.2, 10, METAL)
    m.box((0.95, 1.9, rz), (1.3, 2.4, rz + 0.01), RED)                                       # calendar
    m.box((0.99, 1.93, rz + 0.01), (1.26, 2.18, rz + 0.015), WHITE)

    # --- upper floors: grilled windows, an AC, an awning, a parapet
    for f, kind in ((gh, 0), (gh + fh, 1)):
        m.infill(-hw + 0.3, hw - 0.3, f + 0.12, f + fh - 0.06, 0.0,
                 [(-2.3, -0.5, f + 0.85, f + 2.35), (0.5, 2.3, f + 0.85, f + 2.35)], CREAM, GLASS)
        for x0, x1 in ((-2.3, -0.5), (0.5, 2.3)):
            m.frame(x0, x1, f + 0.85, f + 2.35, -0.02, METAL, mullions=1)
            m.box((x0 - 0.08, f + 0.8, -0.02), (x1 + 0.08, f + 0.87, 0.1), WHITE)
            if kind == 0:
                for k in range(1, 8):
                    m.strip("y", f + 0.85, f + 2.35, x0 + (x1 - x0) * k / 8, 0.04, 0.02, BLACK)
                m.strip("x", x0, x1, 0.04, f + 1.6, 0.03, BLACK)
        if kind == 1:
            awning(m, 0.3, 2.5, f + 2.85, 0.0, TARP_BLUE, 0.6, 0.3)
            ac_unit(m, -1.4, f + 0.25, 0.0)
        else:
            ac_unit(m, 1.4, f + 2.4, 0.0)
    for x0, x1 in ((-hw, -hw + 0.3), (hw - 0.3, hw)):
        m.box((x0, gh, -0.2), (x1, top, 0.05), WHITE, 0.02)
    m.box((-hw, top, -10.0), (hw, top + 0.8, -0.2), CREAM)
    m.box((-hw - 0.05, top + 0.8, -0.25), (hw + 0.05, top + 0.9, 0.08), WHITE, 0.03)
    for k in range(3):
        pot(m, -1.6 + 1.6 * k, top + 0.9, -0.1, 0.12, 0.22, ROOF_TILE, 6)
        m.add(ellipsoid((-1.6 + 1.6 * k, top + 1.22, -0.1), (0.2, 0.18, 0.18)), LEAF if k % 2 else LEAF_DARK)
    for x, y0, n in ((-2.75, top, 2.0), (1.0, top + 0.8, 1.2), (2.75, gh + fh, 1.4)):
        m.quad([(x - 0.03, y0 - n, 0.052), (x + 0.03, y0 - n, 0.052), (x + 0.08, y0, 0.052), (x - 0.08, y0, 0.052)],
               STAIN, (0, 0, 1))
    m.box((-0.9, gh + 0.4, 0.0), (0.9, gh + 0.75, 0.06), RED, 0.015)                        # faded old shop band
    m.box((-0.8, gh + 0.47, 0.06), (0.8, gh + 0.68, 0.065), SIGN_YELLOW)

    # --- the tarp roof on steel poles, front beam, a hanging valance
    zf, yb, yf = 3.05, 3.38, 2.62
    poles = (-2.95, -0.98, 0.98, 2.95)

    def tarp(u, v):
        x = -hw - 0.05 + (2 * hw + 0.1) * u
        sag = 0.09 * abs(math.sin(3 * math.pi * u)) * v + 0.1 * math.sin(math.pi * v)
        return (x, yb + (yf - yb) * v - sag, 0.08 + (zf - 0.08) * v)

    sheet(m, tarp, 9, 4, TARP_BLUE)
    for i in range(9):
        a, b = tarp(i / 9, 1.0), tarp((i + 1) / 9, 1.0)
        m.quad([a, b, (b[0], b[1] - 0.2, b[2]), (a[0], a[1] - 0.2, a[2])], TARP_BLUE, (0, 0, 1))
        m.quad([(b[0], b[1], b[2] - 0.01), (a[0], a[1], a[2] - 0.01), (a[0], a[1] - 0.2, a[2] - 0.01),
                (b[0], b[1] - 0.2, b[2] - 0.01)], TARP_BLUE, (0, 0, -1))
    m.box((-hw - 0.05, yb - 0.04, 0.0), (hw + 0.05, yb + 0.04, 0.12), METAL)                # wall batten
    for x in poles:
        m.cylinder("y", 0.0, yf + 0.02, x, zf - 0.02, 0.03, 6, METAL)
        m.box((x - 0.08, 0.0, zf - 0.1), (x + 0.08, 0.02, zf + 0.06), METAL)
        m.cylinder("y", 0.02, 0.06, x, zf - 0.02, 0.04, 6, BLACK)
    m.cylinder("x", -hw - 0.05, hw + 0.05, zf - 0.02, yf - 0.02, 0.025, 6, METAL)
    for x in (-hw + 0.05, hw - 0.05):                                                       # tie ropes to the wall
        m.add(loft([((x, yf, zf), 0.006, 0.006), ((x, 3.0, 0.1), 0.006, 0.006)], 3), CREAM)
    # string bulbs: two runs from the wall to the front, one along the front
    for x in (-1.9, 1.9):
        fairy_lights(m, (x, 3.18, 0.15), (x * 0.55, yf - 0.1, zf - 0.08), 0.12, 0.45)
    fairy_lights(m, (-2.9, yf - 0.06, zf - 0.07), (2.9, yf - 0.06, zf - 0.07), 0.14, 0.5)
    # birthday pennants across the shop front, under the tarp
    a, b = Vector((-2.6, 2.86, 0.32)), Vector((2.6, 2.86, 0.32))
    m.add(loft([(a.lerp(b, t / 6) - Vector((0, 0.18 * 4 * (t / 6) * (1 - t / 6), 0)), 0.005, 0.005) for t in range(7)],
               3), BLACK)
    colours = (RED, SIGN_YELLOW, SIGN_BLUE, SIGN_GREEN, PINK, TARP_ORANGE)
    for k in range(1, 16):
        t = k / 16
        p = a.lerp(b, t) - Vector((0, 0.18 * 4 * t * (1 - t), 0))
        tri = [(p.x - 0.1, p.y, p.z), (p.x + 0.1, p.y, p.z), (p.x, p.y - 0.24, p.z)]
        m.quad(tri, colours[k % 6], (0, 0, 1))
        m.quad([(x, y, z - 0.004) for x, y, z in tri], colours[k % 6], (0, 0, -1))

    # --- three low steel tables with stools; glasses, bottles, plates
    tables = ((1.75, 1.45), (-0.05, 1.75), (-1.85, 1.35))
    side = ((-0.22, -0.48), (0.22, -0.48), (-0.22, 0.48), (0.22, 0.48))
    steel_table(m, *tables[0], side)
    steel_table(m, *tables[1], ((-0.22, -0.5), (0.22, -0.5), (0.68, 0.0), (-0.68, 0.0)))
    steel_table(m, *tables[2], side)
    for k, (tx, tz) in enumerate(tables):
        m.cylinder("y", 0.5, 0.505, tx - 0.15, tz + 0.05, 0.13, 8, WHITE)                    # plate
        m.add(ellipsoid((tx - 0.15, 0.53, tz + 0.05), (0.09, 0.03, 0.07), 5, 3), TARP_ORANGE)
        for g in range(3):
            m.cylinder("y", 0.5, 0.6, tx + 0.1 + 0.11 * g, tz - 0.12 + 0.1 * (g % 2), 0.032, 5, SIGN_YELLOW)
            m.cylinder("y", 0.6, 0.625, tx + 0.1 + 0.11 * g, tz - 0.12 + 0.1 * (g % 2), 0.034, 5, WHITE)
        bottle(m, tx + 0.3, 0.5, tz + 0.15)
        if k == 1:
            m.add(loft([((tx - 0.32, 0.5, tz - 0.15), 0.09, 0.09), ((tx - 0.32, 0.68, tz - 0.15), 0.11, 0.11)], 8,
                       caps=True), METAL)                                                    # ice bucket
            flat_cap_grid(m, tx - 0.39, tx - 0.25, tz - 0.22, tz - 0.08, 0.682, 2, 2, WHITE, 0.05)
    # --- beer crates against the right pier, the cooler box
    for k, (x, n, cols) in enumerate(((-2.45, 3, (RED, RED, SIGN_YELLOW)), (-2.45, 2, (SIGN_GREEN, SIGN_GREEN)))):
        z = 0.3 + 0.35 * k
        for j in range(n):
            beer_crate(m, x, 0.28 * j, z, cols[j], caps=(j == n - 1))
    beer_crate(m, -1.95, 0.0, 0.35, SIGN_YELLOW, caps=True)
    m.box((0.5, 0.0, 0.25), (1.1, 0.38, 0.65), RED, 0.03)                                    # cooler
    m.box((0.48, 0.38, 0.23), (1.12, 0.46, 0.67), WHITE, 0.03)
    m.box((0.7, 0.46, 0.43), (0.9, 0.5, 0.47), WHITE)

    # --- charcoal grill at the curb end, skewers, smoke puffs drifting out to the street
    gx, gz = -2.4, 2.55
    for dx in (-0.38, 0.38):
        for dz in (-0.12, 0.12):
            m.box((gx + dx - 0.015, 0.0, gz + dz - 0.015), (gx + dx + 0.015, 0.62, gz + dz + 0.015), METAL)
    m.extrude([(gz - 0.18, 0.62), (gz + 0.18, 0.62), (gz + 0.2, 0.76), (gz - 0.2, 0.76)], "x", gx - 0.45, gx + 0.45,
              DARK)
    m.box((gx - 0.42, 0.7, gz - 0.16), (gx + 0.42, 0.74, gz + 0.16), BLACK)
    for k in range(7):
        m.add(ellipsoid((gx - 0.33 + 0.11 * k, 0.75, gz + rnd.uniform(-0.08, 0.08)), (0.06, 0.03, 0.05), 4, 2),
              TARP_ORANGE if k % 2 else RED)                                                 # glowing coals
    for k in range(6):
        m.strip("z", gz - 0.2, gz + 0.2, gx - 0.38 + 0.15 * k, 0.78, 0.008, METAL, facing="y")
    for k in range(5):
        x = gx - 0.3 + 0.15 * k
        m.strip("z", gz - 0.3, gz + 0.22, x, 0.8, 0.01, WOOD, facing="y")
        for j in range(3):
            m.box((x - 0.025, 0.79, gz - 0.12 + 0.1 * j), (x + 0.025, 0.84, gz - 0.06 + 0.1 * j),
                  STAIN if (j + k) % 2 else TARP_ORANGE)
    m.box((gx + 0.48, 0.0, gz - 0.2), (gx + 0.85, 0.62, gz + 0.2), STAIN)                   # bag of charcoal
    for k in range(5):
        t = k / 4
        c = (gx - 0.15 * t + 0.06 * math.sin(k * 2.1), 0.98 + 1.2 * t, gz + 0.1 + 0.55 * t)
        r = 0.08 + 0.13 * t
        m.add(tumble(ellipsoid(c, (r * 1.2, r * 0.7, r), 6, 3), c, rnd, 40), (CURB, METAL)[k % 2])
    # --- the hand-painted menu board on a little easel
    (bx, by, bz), (bw, bh) = NHAU_SIGN
    m.box((bx - bw / 2 - 0.05, by - bh / 2 - 0.05, bz - 0.05), (bx + bw / 2 + 0.05, by + bh / 2 + 0.05, bz - 0.002),
          WOOD, 0.015)
    for s in (-1, 1):
        m.add(loft([((bx + s * 0.3, 0.0, bz - 0.06), 0.02, 0.02), ((bx + s * 0.3, by + bh / 2, bz - 0.03), 0.02,
                                                                     0.02)], 4), WOOD)
    m.add(loft([((bx, 0.0, bz - 0.55), 0.02, 0.02), ((bx, by + bh / 2, bz - 0.05), 0.02, 0.02)], 4), WOOD)
    return m, ("QuanNhauSign",) + NHAU_SIGN


# ---------------------------------------------------------------- LanHouse (level 6)

LAN_W = 9.0
LAN_SIGN = ((-1.95, 1.55, 0.302), (0.3, 0.2))     # blue house-number plate on the right gate pillar


def accordion_gate(m, x_fixed, x_open, z):
    """Folding iron gate (cửa xếp) bunched from x_fixed toward x_open: zig-zag uprights joined by scissor links."""
    n = 12
    bars = [(x_fixed + (x_open - x_fixed) * k / (n - 1), z + (0.06 if k % 2 else -0.06)) for k in range(n)]
    for x, zz in bars:
        m.box((x - 0.018, 0.04, zz - 0.018), (x + 0.018, 1.78, zz + 0.018), DARK)
    for (xa, za), (xb, zb) in zip(bars, bars[1:]):
        for y0, y1 in ((0.12, 0.66), (0.66, 1.2), (1.2, 1.74)):
            m.add(loft([((xa, y0, za), 0.01, 0.01), ((xb, y1, zb), 0.01, 0.01)], 4, caps=False), DARK)
            m.add(loft([((xa, y1, za), 0.01, 0.01), ((xb, y0, zb), 0.01, 0.01)], 4, caps=False), DARK)
    xe = x_open
    m.box((xe - 0.04, 0.03, z - 0.05), (xe + 0.04, 1.82, z + 0.05), DARK, 0.01)              # leading post
    m.box((xe - 0.06, 0.95, z + 0.05), (xe + 0.06, 1.05, z + 0.09), METAL)                   # lock box and handle
    return bars


def baluster(m, x, y, z, h=0.62):
    m.add(loft([((x, y, z), 0.045, 0.045), ((x, y + h * 0.3, z), 0.06, 0.06), ((x, y + h * 0.55, z), 0.03, 0.03),
                ((x, y + h, z), 0.04, 0.04)], 4, phase=math.pi / 4), WHITE)


def lan_house():
    m = Mesh("LanHouse")
    hw = LAN_W / 2
    zh = -4.6                                 # house front
    gh, fh = 3.3, 3.1
    top = gh + 0.2 + fh
    rnd = random.Random(16)
    # --- yard paving and a lawn strip
    m.box((-hw, 0, zh), (hw, 0.06, -0.25), TILE)
    for k in range(1, 6):
        m.strip("z", zh, -0.25, -2.1 + 0.7 * k, 0.062, 0.02, CURB, facing="y")
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw - 0.2), s * (hw - 1.0)))
        m.box((x0, 0.06, zh + 0.2), (x1, 0.1, -0.5), LEAF_DARK)
    # --- street wall: plinth, plaster with recessed panels, white coping; gate pillars with globe lamps
    for xa, xb in ((-hw, -2.2), (2.2, hw)):
        m.box((xa, 0, -0.25), (xb, 0.25, 0.04), STAIN, 0.02)
        m.box((xa, 0.25, -0.25), (xb, 1.8, -0.06), CREAM)
        n = 2
        w = (xb - xa) / n
        m.infill(xa, xb, 0.25, 1.8, 0.0, [(xa + k * w + 0.22, xa + (k + 1) * w - 0.22, 0.5, 1.5) for k in range(n)],
                 CREAM, CREAM, 0.04)
        m.box((xa - 0.02, 1.8, -0.3), (xb + 0.02, 1.9, 0.06), WHITE, 0.025)
    for s in (-1, 1):
        x0, x1 = (-hw, -hw + 0.2) if s < 0 else (hw - 0.2, hw)
        m.box((x0, 0, zh), (x1, 1.8, -0.25), CREAM)
        m.box((x0 - 0.02, 1.8, zh), (x1 + 0.02, 1.88, -0.25), WHITE)
        c = s * 1.95
        m.box((c - 0.25, 0, -0.35), (c + 0.25, 0.3, 0.15), STAIN, 0.02)
        m.box((c - 0.23, 0.3, -0.33), (c + 0.23, 2.1, 0.13), WHITE, 0.03)
        m.box((c - 0.27, 1.82, -0.37), (c + 0.27, 1.9, 0.17), CREAM)
        m.box((c - 0.29, 2.1, -0.39), (c + 0.29, 2.22, 0.19), CREAM, 0.03)
        m.cylinder("y", 2.22, 2.3, c, -0.1, 0.08, 6, BLACK)
        m.add(ellipsoid((c, 2.44, -0.1), (0.15, 0.16, 0.15), 8, 4), WHITE)                  # globe lamp
    # number plate (right pillar), doorbell, mailbox (left pillar)
    (px, py, pz), (pw, ph) = LAN_SIGN
    m.box((px - pw / 2 - 0.03, py - ph / 2 - 0.03, 0.13), (px + pw / 2 + 0.03, py + ph / 2 + 0.03, pz - 0.002),
          SIGN_BLUE, 0.008)
    m.box((px - 0.04, 1.2, 0.13), (px + 0.04, 1.3, 0.15), WHITE)
    m.box((1.8, 1.05, 0.13), (2.1, 1.42, 0.27), METAL, 0.015)
    m.box((1.84, 1.33, 0.27), (2.06, 1.35, 0.272), BLACK)                                   # letter slot
    m.box((1.78, 1.42, 0.11), (2.12, 1.46, 0.29), DARK)
    # --- accordion gate, half drawn across the opening, on its floor track
    m.box((-1.7, 0.0, -0.18), (1.7, 0.03, -0.06), METAL)
    m.box((-1.72, 1.82, -0.2), (1.72, 1.9, -0.04), DARK)
    accordion_gate(m, 1.66, 0.05, -0.12)
    # --- bougainvillea tumbling over the wall, a trunk climbing the left corner
    for xa, xb in ((-hw + 0.1, -2.35), (2.35, hw - 0.1)):
        nx = int((xb - xa) / 0.36)
        for k in range(nx + 1):
            x = xa + (xb - xa) * k / nx + rnd.uniform(-0.06, 0.06)
            c = (x, 1.98 + rnd.uniform(0, 0.1), -0.1)
            m.add(tumble(ellipsoid(c, (0.3, 0.2, 0.3), 5, 3), c, rnd), LEAF_DARK if k % 2 else LEAF)
            c = (x + rnd.uniform(-0.1, 0.1), 2.08, 0.0)
            m.add(tumble(ellipsoid(c, (0.2, 0.13, 0.18), 5, 3), c, rnd), PINK)
            for j in range(rnd.choice((1, 2, 2, 3))):                                       # sprays hanging down
                c = (x + rnd.uniform(-0.08, 0.08), 1.86 - 0.24 * j, 0.07)
                r = 0.19 - 0.035 * j
                m.add(tumble(ellipsoid(c, (r, r * 0.9, 0.12), 5, 3), c, rnd, 40),
                      LEAF_DARK if (k + j) % 4 == 3 else (RED if (k + j) % 3 == 0 else PINK))
    for c in ((-2.2, 2.25, -0.05), (-2.05, 2.0, 0.15), (2.2, 2.2, -0.05)):                  # spilling over pillars
        m.add(ellipsoid(c, (0.22, 0.14, 0.2), 5, 3), PINK)
    m.add(loft([((-hw + 0.4, 0.06, -0.5), 0.07, 0.07), ((-hw + 0.5, 1.0, -0.4), 0.06, 0.06),
                ((-hw + 0.35, 1.8, -0.2), 0.05, 0.05)], 5), WOOD)
    # --- tiled porch, steps, columns, balcony with balusters
    m.box((-2.0, 0, zh), (2.0, 0.45, -2.85), TILE, 0.02)
    m.box((-2.02, 0.42, -2.88), (2.02, 0.46, -2.82), WHITE)
    m.box((-1.3, 0, -2.85), (1.3, 0.3, -2.55), TILE, 0.02)
    m.box((-1.3, 0, -2.55), (1.3, 0.15, -2.25), TILE, 0.02)
    for z, y in ((-2.58, 0.3), (-2.28, 0.15)):
        m.box((-1.3, y - 0.02, z - 0.02), (1.3, y + 0.005, z + 0.03), WHITE)
    for k in range(1, 5):                                                                   # porch tile joints
        m.strip("x", -2.0, 2.0, zh + 0.35 * k, 0.452, 0.012, CURB, facing="y")
    for s in (-1, 1):
        c = s * 1.75
        m.box((c - 0.18, 0.45, -3.23), (c + 0.18, 0.62, -2.87), WHITE, 0.02)
        m.cylinder("y", 0.62, gh - 0.15, c, -3.05, 0.13, 10, WHITE)
        m.box((c - 0.17, gh - 0.15, -3.22), (c + 0.17, gh, -2.88), WHITE, 0.02)
    m.box((-2.1, gh, zh), (2.1, gh + 0.2, -2.75), WHITE, 0.03)                               # balcony slab
    by = gh + 0.2
    for k in range(13):
        baluster(m, -1.85 + 3.7 * k / 12, by, -2.88)
    for s in (-1, 1):
        for k in range(1, 3):
            baluster(m, s * 1.95, by, zh + 0.1 + (-2.88 - zh - 0.1) * k / 3)
    m.box((-2.05, by + 0.62, -2.96), (2.05, by + 0.72, -2.8), WHITE, 0.02)
    for s in (-1, 1):
        m.box((s * 2.05 - 0.08 if s > 0 else -2.05, by + 0.62, zh), (2.05 if s > 0 else -1.97, by + 0.72, -2.8), WHITE)
    for px in (-1.6, 1.6):
        pot(m, px, by, -3.25, 0.13, 0.25, ROOF_TILE, 6)
        m.add(ellipsoid((px, by + 0.45, -3.25), (0.22, 0.2, 0.2)), LEAF)
        m.add(ellipsoid((px + 0.08, by + 0.55, -3.15), (0.08, 0.07, 0.07), 4, 2), PINK)
    # --- the house: mint plaster, white trim, green shutters
    m.box((-4.0, 0, -10.0), (4.0, top, zh - 0.1), MINT)
    for s in (-1, 1):                                                                       # quoins
        x0, x1 = (-4.0, -3.75) if s < 0 else (3.75, 4.0)
        m.box((x0 - 0.02, 0.0, zh - 0.1), (x1 + 0.02, top, zh + 0.06), WHITE, 0.02)
        for k in range(9):
            m.box((x0 - 0.04, 0.4 + 0.7 * k, zh - 0.12), (x1 + 0.04, 0.6 + 0.7 * k, zh + 0.09), WHITE)
    m.box((-3.75, 0, zh - 0.1), (3.75, 0.45, zh + 0.08), STAIN, 0.02)                         # plinth
    lit = SIGN_YELLOW
    m.infill(-3.75, 3.75, 0.45, gh, zh, [(-3.3, -2.2, 0.95, 2.6), (-0.75, 0.75, 0.45, 2.75), (2.2, 3.3, 0.95, 2.6)],
             MINT, [lit, WOOD, lit], 0.12)
    for x0, x1 in ((-3.3, -2.2), (2.2, 3.3)):
        m.frame(x0, x1, 0.95, 2.6, zh - 0.02, WHITE, mullions=1, transom=2.15)
        for k in range(1, 5):                                                                # iron grille
            m.strip("y", 0.95, 2.6, x0 + (x1 - x0) * k / 5, zh + 0.03, 0.018, BLACK)
        m.strip("x", x0, x1, zh + 0.03, 1.8, 0.02, BLACK)
        m.box((x0 - 0.1, 0.88, zh - 0.05), (x1 + 0.1, 0.95, zh + 0.14), WHITE, 0.02)          # sill
        m.box((x0 - 0.14, 2.6, zh - 0.05), (x1 + 0.14, 2.75, zh + 0.16), WHITE, 0.03)         # hood
        m.louvres(x0 - 0.58, x0 - 0.02, 0.95, 2.6, zh, SIGN_GREEN, LEAF_DARK, leaves=1)
        m.louvres(x1 + 0.02, x1 + 0.58, 0.95, 2.6, zh, SIGN_GREEN, LEAF_DARK, leaves=1)
    m.frame(-0.75, 0.75, 0.45, 2.75, zh - 0.02, WOOD, mullions=1, transom=2.25)               # double door
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.08, s * 0.66))
        m.box((x0, 0.55, zh - 0.12), (x1, 1.3, zh - 0.09), WOOD, 0.01)                       # raised panels
        m.box((x0, 1.4, zh - 0.12), (x1, 2.15, zh - 0.1), lit)                                # glazed upper halves
        m.box((s * 0.12 - 0.015, 1.0, zh - 0.09), (s * 0.12 + 0.015, 1.25, zh - 0.06), SIGN_YELLOW)  # handles
    m.box((-0.72, 2.27, zh - 0.1), (0.72, 2.72, zh - 0.09), lit)
    m.box((-0.95, 2.75, zh - 0.05), (0.95, 2.9, zh + 0.15), WHITE, 0.03)
    m.box((-1.15, 2.2, zh), (-1.0, 2.45, zh + 0.12), SIGN_YELLOW)                            # porch lamp
    m.box((-4.05, gh - 0.02, zh - 0.1), (4.05, gh + 0.2, zh + 0.14), WHITE, 0.03)            # floor band
    f = gh + 0.2
    m.infill(-3.75, 3.75, f, top - 0.3, zh, [(-3.2, -2.3, f + 0.75, f + 2.4), (-0.7, 0.7, f + 0.05, f + 2.5),
                                             (2.3, 3.2, f + 0.75, f + 2.4)], MINT, [GLASS, GLASS, GLASS], 0.12)
    for x0, x1, y0 in ((-3.2, -2.3, f + 0.75), (-0.7, 0.7, f + 0.05), (2.3, 3.2, f + 0.75)):
        m.frame(x0, x1, y0, f + 2.4 if x0 != -0.7 else f + 2.5, zh - 0.02, WHITE, mullions=1,
                transom=f + 2.0)
        m.box((x0 - 0.14, f + 2.5 if x0 == -0.7 else f + 2.4, zh - 0.05),
              (x1 + 0.14, (f + 2.5 if x0 == -0.7 else f + 2.4) + 0.14, zh + 0.16), WHITE, 0.03)
        if x0 != -0.7:
            m.box((x0 - 0.1, f + 0.68, zh - 0.05), (x1 + 0.1, f + 0.75, zh + 0.14), WHITE)
            m.louvres(x0 - 0.47, x0 - 0.02, f + 0.75, f + 2.4, zh, SIGN_GREEN, LEAF_DARK, leaves=1)
            m.louvres(x1 + 0.02, x1 + 0.47, f + 0.75, f + 2.4, zh, SIGN_GREEN, LEAF_DARK, leaves=1)
    for s in (-1, 1):                                                                        # French door leaves open
        m.louvres(min(s * 0.72, s * 1.32), max(s * 0.72, s * 1.32), f + 0.05, f + 2.5, zh, SIGN_GREEN, LEAF_DARK,
                  leaves=1)
    # eave cornice and a hipped tile roof with course lines and a ridge
    m.box((-4.2, top - 0.3, -10.2), (4.2, top, zh + 0.35), WHITE, 0.03)
    ex, ez0, ez1, ey = 4.45, zh + 0.6, -10.45, top
    rx, ry, rzc = 1.0, top + 2.1, (zh + 0.6 - 10.45) / 2
    E = [(-ex, ey, ez0), (ex, ey, ez0), (ex, ey, ez1), (-ex, ey, ez1)]
    R = [(-rx, ry, rzc), (rx, ry, rzc)]
    m.quad([E[0], E[1], R[1], R[0]], ROOF_TILE, (0, 1, 1))
    m.quad([E[2], E[3], R[0], R[1]], ROOF_TILE, (0, 1, -1))
    m.quad([E[1], E[2], R[1]], ROOF_TILE, (1, 1, 0))
    m.quad([E[3], E[0], R[0]], ROOF_TILE, (-1, 1, 0))
    m.box((-ex, ey - 0.12, ez1), (ex, ey, ez0), WHITE)                                       # eave soffit and fascia
    for k in range(1, 7):                                                                    # tile courses, front slope
        t = k / 7
        y, z, half = ey + (ry - ey) * t, ez0 + (rzc - ez0) * t, ex + (rx - ex) * t
        m.quad([(-half, y + 0.012, z + 0.03), (half, y + 0.012, z + 0.03), (half, y + 0.03, z - 0.03),
                (-half, y + 0.03, z - 0.03)], TARP_ORANGE, (0, 1, 1))
    for s in (-1, 1):                                                                        # side slopes
        for k in range(1, 5):
            t = k / 5
            x, y = s * (ex + (rx - ex) * t), ey + (ry - ey) * t
            zf, zb = ez0 + (rzc - ez0) * t, ez1 + (rzc - ez1) * t
            m.quad([(x + s * 0.03, y + 0.012, zb), (x + s * 0.03, y + 0.012, zf), (x - s * 0.03, y + 0.03, zf),
                    (x - s * 0.03, y + 0.03, zb)], TARP_ORANGE, (s, 1, 0))
    m.add(loft([((-rx - 0.05, ry + 0.02, rzc), 0.08, 0.08), ((rx + 0.05, ry + 0.02, rzc), 0.08, 0.08)], 6,
               ref=(0, 1, 0)), TARP_ORANGE)
    for s in (-1, 1):
        m.add(loft([((s * rx, ry, rzc), 0.05, 0.05), ((s * ex, ey + 0.02, ez0), 0.05, 0.05)], 4, ref=(0, 1, 0)),
              TARP_ORANGE)                                                                   # hip ridges
    # --- the yard: Lan's scooter, pots, a topiary pair inside the gate
    merge_fbx(m, "Traffic/TrafficVision", (-1.0, 0.06, -2.05), 195)
    fern(m, -2.35, 0.06, -3.6, 31, ROOF_TILE, 1.0)
    fern(m, 2.35, 0.06, -3.6, 32, ROOF_TILE, 1.0)
    for x in (-1.35, 1.35):
        pot(m, x, 0.06, -0.75, 0.18, 0.35, WHITE, 8)
        m.add(ellipsoid((x, 0.72, -0.75), (0.28, 0.3, 0.28), 6, 4), LEAF_DARK)
        m.add(ellipsoid((x - 0.05, 0.85, -0.7), (0.17, 0.15, 0.17), 5, 3), LEAF)
    return m, ("LanHouseSign",) + LAN_SIGN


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
    gmat = bpy.data.materials.new("PaletteGlow")       # bright swatches glow in the dusk and night shots
    gmat.use_nodes = True
    gtex = gmat.node_tree.nodes.new("ShaderNodeTexImage")
    gtex.image, gtex.interpolation = tex.image, "Closest"
    gbsdf = gmat.node_tree.nodes["Principled BSDF"]
    gmat.node_tree.links.new(gtex.outputs["Color"], gbsdf.inputs["Base Color"])
    gmat.node_tree.links.new(gtex.outputs["Color"], gbsdf.inputs["Emission Color"])
    gbsdf.inputs["Emission Strength"].default_value = 0.0
    glow_uvs = [swatch_uv(i) for i in (SIGN_YELLOW, BULB)]

    for name, (obj, sign, people) in sets.items():
        obj.data.materials.append(mat)
        if name not in ("TechLobby", "GardenCafe"):
            obj.data.materials.append(gmat)
            uvs = obj.data.uv_layers["UVMap"].data
            for p in obj.data.polygons:
                uv = uvs[p.loop_start].uv
                p.material_index = int(any(abs(uv.x - u) < 1e-4 and abs(uv.y - v) < 1e-4 for u, v in glow_uvs))
        sign.data.materials.append(smat)
        sign.location = to_blender(sign["unity_position"])
        sign.parent = obj
        group = [obj]
        for pos, yaw in people:
            r = import_fbx(PED, pos, yaw)
            group.append(r)
        for side, house in ((-1, "TubeHouseB"), (1, "TubeHouseC")):
            half = 2.0 if house == "TubeHouseB" else 2.5
            width = WIDTHS[name]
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

    # levels 4-7: warm room lights and the glow material only where the scene is lit
    lamps = []
    for name, pos, energy in (("FamilyHouseNight", (-1.6, 2.9, -2.5), 260), ("FamilyHouseNight", (-1.2, 2.6, -5.0), 120),
                              ("FamilyHouseNight", (2.9, 2.3, -3.0), 40), ("FamilyHouseNight", (-1.7, 5.0, -2.0), 60),
                              ("LanHouse", (0.0, 2.2, -4.0), 60)):
        lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
        lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = energy, (1.0, 0.72, 0.42), 0.3
        lamp.location = to_blender(pos)
        scene.collection.objects.link(lamp)
        roots[name].append(lamp)

    def glow(strength):
        gbsdf.inputs["Emission Strength"].default_value = strength

    show("FamilyHouse")
    glow(0.0)
    light((1.0, 0.8, 0.55), 3.2, 28, 235, (0.62, 0.66, 0.74, 1), 0.9)                     # golden afternoon
    shot("FamilyHouse_street.png", (-5.5, 1.6, 8.0), (0.0, 2.6, -2.0), 24)
    shot("FamilyHouse_threequarter.png", (10.0, 7.0, 13.0), (-0.5, 3.5, -2.5), 30)
    shot("FamilyHouse_alley.png", (3.5, 1.6, 5.5), (1.2, 2.0, -3.0), 26)
    show("FamilyHouseNight")
    glow(2.5)
    light((0.45, 0.55, 0.9), 0.25, 40, 200, (0.03, 0.04, 0.08, 1), 1.0)                   # night, sun off
    shot("FamilyHouseNight_street.png", (-5.5, 1.6, 8.0), (0.0, 2.6, -2.0), 24)
    shot("FamilyHouseNight_front.png", (-1.2, 1.6, 6.0), (-1.4, 1.5, -3.0), 30)
    shot("FamilyHouseNight_threequarter.png", (10.0, 7.0, 13.0), (-0.5, 3.5, -2.5), 30)
    show("QuanNhau")
    glow(0.0)
    light((1.0, 1.0, 1.0), 4.0, 70, 200, (0.56, 0.78, 0.93, 1), 1.0)                       # noon
    shot("QuanNhau_street.png", (-5.0, 1.6, 8.5), (0.0, 1.6, 0.0), 24)
    shot("QuanNhau_threequarter.png", (8.0, 6.0, 11.0), (0.0, 2.0, 0.5), 30)
    shot("QuanNhau_front.png", (0.0, 1.6, 7.0), (0.0, 1.5, 0.0), 28)
    show("LanHouse")
    glow(1.2)
    light((0.95, 0.5, 0.35), 1.6, 5, 120, (0.36, 0.3, 0.42, 1), 0.55)                      # dusk
    shot("LanHouse_street.png", (-5.0, 1.6, 7.5), (0.5, 2.0, -2.0), 24)
    shot("LanHouse_threequarter.png", (9.5, 7.0, 12.0), (0.0, 2.5, -3.0), 30)
    shot("LanHouse_front.png", (0.0, 1.6, 6.5), (0.0, 2.2, -2.0), 28)


# where the characters stand in the previews (Unity, relative to the pivot) and their yaw
PEOPLE = {
    "TechLobby": [((-0.7, 0.3, -0.6), 0), ((-3.95, 0.3, -0.2), 20), ((0.0, 0.3, -5.45), 0)],
    "GardenCafe": [((-0.85, 0.06, -3.12), 0), ((0.55, 0.06, -1.9), -40)],
    "FamilyHouse": [((-1.3, 0.0, 0.75), 0), ((-0.35, 0.15, -0.55), 15)],                # Mum on the ramp; Grandma's stool
    "FamilyHouseNight": [((-2.2, 0.0, 0.8), 0), ((-1.2, 0.0, 0.9), 0), ((-0.35, 0.15, -0.55), 15),
                         ((-0.95, 0.15, -5.37), 0)],
    "QuanNhau": [((-0.27, 0.0, 1.25), 0), ((0.63, 0.0, 1.75), -90), ((-0.73, 0.0, 1.75), 90)],  # at the middle table
    "LanHouse": [((-0.75, 0.0, 0.65), 0), ((-0.6, 0.06, -0.55), 0)],                     # Lan outside, father inside
}
WIDTHS = {"TechLobby": TECH_W, "GardenCafe": CAFE_W, "FamilyHouse": FAMILY_W, "FamilyHouseNight": FAMILY_W,
          "QuanNhau": NHAU_W, "LanHouse": LAN_W}


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sets, report = {}, []
    for make in (tech_lobby, garden_cafe, family_house, family_house_night, quan_nhau, lan_house):
        mesh, (sign_name, centre, size) = make()
        obj = mesh.build()
        shared = sign_name in bpy.data.objects          # FamilyHouseNight reuses HemSign: a preview-only copy
        sign = sign_quad(sign_name + "Preview" if shared else sign_name, centre, size)
        for o in (obj,) if shared else (obj, sign):
            export(o)
        tris = len(obj.data.polygons)
        assert all(len(p.vertices) == 3 for p in obj.data.polygons)
        assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
        xs = [v.co.x for v in obj.data.vertices]
        report.append(f"{obj.name}: {tris} tris, width {max(xs) - min(xs):.2f} m | {sign_name} centre {centre} "
                      f"size {size}")
        sets[obj.name] = (obj, sign, PEOPLE[obj.name])   # no triangle cap (art_direction §6): the Web build's frame rate decides
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("DESTINATIONS " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(sets, argv[argv.index("--preview") + 1])


main()
