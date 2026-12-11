"""Builds the Saigon sidewalk props (awnings, plastic stools, low table, food cart, parked scooter, plant pots, the
ride reference's wooden café chair, round pedestal table and potted shrub) and
exports one FBX per piece.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Props/build_street_props.py [-- --preview <png folder>]

Writes RawAssets/Props/StreetProps.blend and Assets/Art/Models/Props/<Piece>.fbx. Same conventions as
RawAssets/Street/build_street_kit.py: coordinates are Unity's (metres, Y up) and to_blender() converts them; faces carry
no material, their UVs point at one swatch of Assets/Art/Textures/Palette.png. Each part is modelled in its own bmesh
(bevels, insets, lathes, sagging sheets), every face tagged with a palette index in the int layer COL, then merged.
--preview renders each piece and a sidewalk café group with a palette material (preview only, never exported).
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
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Props")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Props", "StreetProps.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, PINK, BLUE_GREY, STAIN, GLASS, METAL = 0, 3, 4, 5, 6, 7
RED, YELLOW, BLUE, TARP_BLUE, TARP_ORANGE, STOOL_RED, WOOD, DARK = 8, 9, 10, 12, 13, 14, 15, 16
OFF_WHITE, GREY, LEAF, LEAF_DARK, BLACK = 18, 19, 21, 22, 23
GREEN = 11   # sign green: the third tarp colour
WOOD_DARK, IRON = 37, 38   # the houses' awning brown and frame dark (build_tube_houses.py): the café furniture's wood and iron
COL = "col"   # face int layer: palette index + 1 (0 = not painted yet)


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


TO_BLENDER = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # to_blender() as a matrix


# ---------------------------------------------------------------- part helpers (each returns its own bmesh)

def new_bm():
    bm = bmesh.new()
    bm.faces.layers.int.new(COL)
    return bm


def paint(bm, colour, faces=None, only_unpainted=False):
    lay = bm.faces.layers.int[COL]
    for f in (bm.faces if faces is None else faces):
        if not only_unpainted or f[lay] == 0:
            f[lay] = colour + 1
    return bm


def colour_of(bm, face):
    return face[bm.faces.layers.int[COL]] - 1


def bevel(bm, edges, offset):
    edges = list(edges)
    verts = list({v for e in edges for v in e.verts})
    bmesh.ops.bevel(bm, geom=verts + edges, offset=offset, segments=1, affect="EDGES", profile=0.5,
                    clamp_overlap=True)


def edges_along(bm, axis, min_dot=0.9):
    """Edges running mainly along a unit axis vector."""
    axis = Vector(axis)
    return [e for e in bm.edges
            if abs((e.verts[1].co - e.verts[0].co).normalized().dot(axis)) > min_dot]


def face_facing(bm, normal):
    """The face whose normal is closest to `normal`, furthest along it (e.g. the top face)."""
    n = Vector(normal)
    cands = [f for f in bm.faces if f.normal.dot(n) > 0.95]
    return max(cands, key=lambda f: f.calc_center_median().dot(n))


def inset(bm, face, thickness, depth, ring_colour, centre_colour=None):
    """Inset one face: the new ring faces take ring_colour, the centre face centre_colour (default unchanged)."""
    res = bmesh.ops.inset_individual(bm, faces=[face], thickness=thickness, depth=depth)
    paint(bm, ring_colour, res["faces"])
    if centre_colour is not None:
        paint(bm, centre_colour, [face])
    return face


def box(lo, hi, colour, bevel_all=0.0, bevel_axis=None, bevel_off=0.0):
    bm = new_bm()
    vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    lo, hi = Vector(lo), Vector(hi)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((lo + hi) / 2) @ Matrix.Diagonal((*(hi - lo), 1)), verts=vs)
    paint(bm, colour)
    if bevel_all:
        bevel(bm, bm.edges, bevel_all)
    if bevel_axis is not None:
        bevel(bm, edges_along(bm, bevel_axis), bevel_off)
    return paint(bm, colour, only_unpainted=True)


def orient(a, b, spin=0.0):
    """Matrix taking local +Z (0..length) onto the segment a→b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    return Matrix.Translation(a) @ rot @ Matrix.Rotation(spin, 4, "Z"), d.length


def cyl(a, b, r1, r2, sides, colour, spin=0.0):
    """A (tapered) prism from a to b, r1 at a."""
    bm = new_bm()
    m, length = orient(a, b, spin)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r1, radius2=r2,
                               depth=length)["verts"]
    bmesh.ops.transform(bm, matrix=m @ Matrix.Translation((0, 0, length / 2)), verts=vs)
    return paint(bm, colour)


def bar(a, b, thickness, colour):
    """Square-section bar."""
    r = thickness / math.sqrt(2)
    return cyl(a, b, r, r, 4, colour, spin=math.pi / 4)


def tube(points, r, sides, colour):
    """A ring swept along a polyline, capped at both ends."""
    bm = new_bm()
    pts = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, 1, 0)))
        if side.length < 1e-4:
            side = d.cross(Vector((1, 0, 0)))
        side.normalize()
        up = side.cross(d).normalized()
        rings.append([bm.verts.new(p + r * (math.cos(t) * side + math.sin(t) * up))
                      for t in (2 * math.pi * k / sides for k in range(sides))])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((ra[k], ra[(k + 1) % sides], rb[(k + 1) % sides], rb[k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return paint(bm, colour)


def lathe(profile, sides, colours, closed=False, phase=0.0):
    """Revolves (radius, height) points around +Y. colours: one per profile segment (or one int).
    Points with radius 0 become a single pole vertex."""
    bm = new_bm()
    if isinstance(colours, int):
        colours = [colours] * len(profile)
    rings = []
    for r, y in profile:
        if r == 0:
            rings.append([bm.verts.new((0, y, 0))] * sides)
        else:
            rings.append([bm.verts.new((r * math.cos(a), y, r * math.sin(a)))
                          for a in (phase + 2 * math.pi * k / sides for k in range(sides))])
    pairs = list(zip(range(len(rings)), range(1, len(rings))))
    if closed:
        pairs.append((len(rings) - 1, 0))
    for (i, j) in pairs:
        ra, rb = rings[i], rings[j]
        faces = []
        for k in range(sides):
            quad = [ra[k], ra[(k + 1) % sides], rb[(k + 1) % sides], rb[k]]
            uniq = []
            for v in quad:
                if v not in uniq:
                    uniq.append(v)
            if len(uniq) >= 3:
                faces.append(bm.faces.new(uniq))
        paint(bm, colours[i], faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def sheet(outer, inner, nu, nv, colour, inner_colour=None, side_colour=None):
    """A closed solid between two parametric surfaces outer(u, v) and inner(u, v), u, v in 0..1 —
    cloth, fairings, fenders. Grid nu × nv."""
    bm = new_bm()
    grid = lambda fn: [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    a, b = grid(outer), grid(inner)
    fa, fb, fs = [], [], []
    for i in range(nu):
        for j in range(nv):
            fa.append(bm.faces.new((a[i][j], a[i + 1][j], a[i + 1][j + 1], a[i][j + 1])))
            fb.append(bm.faces.new((b[i][j], b[i][j + 1], b[i + 1][j + 1], b[i + 1][j])))
    border = ([(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] +
              [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)])
    for (i0, j0), (i1, j1) in zip(border, border[1:] + border[:1]):
        fs.append(bm.faces.new((a[i0][j0], b[i0][j0], b[i1][j1], a[i1][j1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    paint(bm, colour, fa)
    paint(bm, colour if inner_colour is None else inner_colour, fb)
    paint(bm, colour if side_colour is None else side_colour, fs)
    return bm


def loft(sections, colour, bevel_off=0.0):
    """Box-like body through cross-sections (x, y_lo, y_hi, half_width) along X; long edges bevelled."""
    bm = new_bm()
    rings = [[bm.verts.new(p) for p in ((x, lo, -w), (x, lo, w), (x, hi, w), (x, hi, -w))]
             for x, lo, hi, w in sections]
    for ra, rb in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((ra[k], ra[(k + 1) % 4], rb[(k + 1) % 4], rb[k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    paint(bm, colour)
    if bevel_off:
        long_edges = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1e-4]
        bevel(bm, long_edges, bevel_off)
        paint(bm, colour, only_unpainted=True)
    return bm


def blob(centre, radius, squash, colours, seed, jitter=0.18, subdivisions=2):
    """Faceted foliage clump: a displaced icosphere, faces randomly in the given colours."""
    rnd = random.Random(seed)
    bm = new_bm()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-jitter, jitter)
        v.co.y *= squash
        v.co += Vector(centre)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        paint(bm, rnd.choice(colours), [f])
    return bm


def frond(base, direction, length, width, droop, colour_top, colour_under):
    """A folded leaf blade arching outward and down; both sides modelled (no back-face culling issues)."""
    bm = new_bm()
    d = Vector(direction).normalized()
    side = d.cross(Vector((0, 1, 0))).normalized()
    b = Vector(base)
    mid = b + d * (length * 0.5) + Vector((0, length * 0.25, 0))
    tip = b + d * length + Vector((0, length * 0.25 - droop, 0))
    l, r = mid + side * width - Vector((0, width * 0.5, 0)), mid - side * width - Vector((0, width * 0.5, 0))
    vs = [bm.verts.new(p) for p in (b, mid, tip, l, r)]
    top = [bm.faces.new((vs[0], vs[3], vs[1])), bm.faces.new((vs[0], vs[1], vs[4])),
           bm.faces.new((vs[1], vs[3], vs[2])), bm.faces.new((vs[1], vs[2], vs[4]))]
    for f in top:
        if f.normal.y < 0:
            f.normal_flip()
    # Backs: duplicate verts so the two sides do not share edges (would make non-manifold fans).
    back = [bm.verts.new(v.co) for v in vs]
    under = [bm.faces.new([back[vs.index(v)] for v in reversed(f.verts)]) for f in top]
    paint(bm, colour_top, top)
    paint(bm, colour_under, under)
    return bm


def wheel(centre, r_out, r_in, width, sides, tyre_c, rim_c, hub_c, spokes=0, spoke_c=METAL):
    """Wheel in the XY plane (axle along Z): diamond-section tyre ring, rim disc or spokes, hub."""
    parts = []
    w = width / 2
    section = [(r_in, -w * 0.8), (r_out - (r_out - r_in) * 0.35, -w), (r_out, 0), (r_out - (r_out - r_in) * 0.35, w),
               (r_in, w * 0.8)]
    tyre = lathe(section, sides, tyre_c, closed=True, phase=math.pi / sides)
    parts.append(tyre)
    if spokes:
        for k in range(spokes):
            a = math.pi * k / spokes
            d = Vector((math.cos(a), math.sin(a), 0)) * r_in
            parts.append(_moved(bar((-d.x, -d.y, 0), (d.x, d.y, 0), 0.012, spoke_c), Matrix()))
        parts.append(_moved(cyl((0, 0, -w * 1.6), (0, 0, w * 1.6), r_in * 0.18, r_in * 0.18, 6, hub_c), Matrix()))
    else:
        parts.append(cyl((0, 0, -w * 0.75), (0, 0, w * 0.75), r_in * 1.01, r_in * 1.01, sides, rim_c))
        parts.append(cyl((0, 0, -w * 1.15), (0, 0, w * 1.15), r_in * 0.35, r_in * 0.3, 8, hub_c))
    # Lathe revolves around Y: turn the tyre so its axle is Z.
    bmesh.ops.transform(tyre, matrix=Matrix.Rotation(math.pi / 2, 4, "X"), verts=tyre.verts)
    out = new_bm()
    for p in parts:
        merge(out, p)
    bmesh.ops.transform(out, matrix=Matrix.Translation(Vector(centre)), verts=out.verts)
    return out


def _moved(bm, m):
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def merge(dst, src, m=None):
    """Copies src (freed afterwards) into dst, optionally through a rigid matrix m."""
    ls, ld = src.faces.layers.int[COL], dst.faces.layers.int[COL]
    vmap = {v: dst.verts.new(m @ v.co if m is not None else v.co) for v in src.verts}
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        nf[ld] = f[ls]
    src.free()


# ---------------------------------------------------------------- pieces

class Piece:
    def __init__(self, name, view=(1.0, 0.7, 1.4)):
        self.name = name
        self.view = view          # preview camera direction (Unity coordinates)
        self.bm = new_bm()

    def add(self, *parts):
        for p in parts:
            merge(self.bm, p)
        return self

    def transform(self, m):
        bmesh.ops.transform(self.bm, matrix=m, verts=self.bm.verts)

    def build(self):
        bm = self.bm
        lay = bm.faces.layers.int[COL]
        unpainted = [f for f in bm.faces if f[lay] == 0]
        assert not unpainted, f"{self.name}: {len(unpainted)} faces without a colour"
        coplanar.resolve(bm, lay, 1, coplanar.eye(0.15))   # every piece stands on the sidewalk
        bmesh.ops.transform(bm, matrix=TO_BLENDER, verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)   # to_blender() mirrors: keep normals outward
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = False
            uv = swatch_uv(f[lay] - 1)
            for loop in f.loops:
                loop[uv_layer].uv = uv
        bm.faces.layers.int.remove(lay)
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def awning(name, tarp):
    """Tarp 4 m wide on a wall batten at 3.5 m, sloping steeply out 1.9 m (+Z) down to ~2.3 m with a sharp fold where
    the brace arms push it up, a little sag between them; hemmed valance at the front, three brace arms to the wall
    and no poles, as in the menu reference."""
    p = Piece(name, view=(1.1, 0.35, 1.6))
    # 14 mm in from a 4 m house's sides: 24-bit depth needs 13.3 mm between its ends and the side planes at the
    # farthest a camera sees them (art_direction.md, Faces)
    width, depth, back_y, front_y = 4.0 - 2 * 0.014, 1.9, 3.5, 2.3

    def surface(u, v, below=0.0):
        x = -width / 2 + width * u
        fold = 0.12 * max(0.0, 1 - abs(v - 0.5) / 0.5)                                   # the crease over the arms
        sag = 0.16 * math.sin(math.pi * v) * abs(math.sin(2 * math.pi * u)) ** 0.7       # bellies between arms
        wrinkle = 0.025 * math.sin(9 * u + 5 * v) * math.sin(math.pi * v)                 # loose cloth
        tilt = lean * (u - 0.5) * v                                                       # hung a little crooked
        return Vector((x, back_y + (front_y - back_y) * v + fold - sag + wrinkle + tilt - below, depth * v))

    lean = (sum(map(ord, name)) % 7 - 3) * 0.03
    p.add(sheet(lambda u, v: surface(u, v), lambda u, v: surface(u, v, 0.025), 16, 8, tarp))
    # Valance: a flap hanging from the front edge, scalloped hem.
    drop = 0.24

    def flap(u, v, back=0.0):
        top = surface(u, 1.0)
        return Vector((top.x, top.y - 0.01 - drop * v, depth + 0.012 - back))

    p.add(sheet(lambda u, v: flap(u, v), lambda u, v: flap(u, v, 0.02), 16, 1, tarp))
    # Rolled hem, its caps 1.5 mm in from the flap's ends: depth needs 0.7 mm there, and the cap tilts with the lean
    # (at most 0.09 over the width) by up to 0.5 mm across its 22 mm radius.
    hem_in = 0.0015 / width
    p.add(tube([flap(min(max(i / 16, hem_in), 1 - hem_in), 1.0) - Vector((0, 0, 0.01)) for i in range(17)], 0.022, 5,
               OFF_WHITE))
    # Frame: wall batten, brace arms.
    p.add(box((-width / 2 - 0.05, back_y - 0.06, 0), (width / 2 + 0.05, back_y + 0.04, 0.06), DARK,
              bevel_axis=(1, 0, 0), bevel_off=0.015))
    for x in (-width / 2 + 0.05, 0.0, width / 2 - 0.05):
        u = (x + width / 2) / width
        p.add(bar((x, back_y - 0.75, 0.02), surface(u, 0.62, 0.035), 0.03, METAL))
    return p


def stool(name, colour):
    """Low Vietnamese plastic stool: rounded-square seat with a lip and a cross cut-out, apron, four tapered legs
    splaying outward, joined by rungs."""
    p = Piece(name, view=(1.0, 0.9, 1.3))
    s, h = 0.14, 0.27
    seat = box((-s, h - 0.045, -s), (s, h, s), colour, bevel_axis=(0, 1, 0), bevel_off=0.035)
    top = face_facing(seat, (0, 1, 0))
    inset(seat, top, 0.018, -0.008, colour)                    # raised lip around a dished seat
    p.add(seat, box((-0.115, h - 0.08, -0.115), (0.115, h - 0.04, 0.115), colour, bevel_axis=(0, 1, 0),
                    bevel_off=0.03))                           # apron under the seat
    for dx, dz in ((1, 0), (0, 1)):                            # the cross-shaped hand-hold slot
        a, b = 0.045 * dx + 0.009 * dz, 0.045 * dz + 0.009 * dx
        p.add(box((-a, h - 0.0085, -b), (a, h - 0.0065, b), BLACK))
    for sx in (-1, 1):
        for sz in (-1, 1):
            topc = (sx * 0.095, h - 0.05, sz * 0.095)
            foot = (sx * 0.135, 0.0, sz * 0.135)
            p.add(cyl(topc, foot, 0.03, 0.02, 4, colour, spin=math.pi / 4))
    y, k = 0.075, 0.123
    for a, b in (((-k, y, -k), (k, y, -k)), ((-k, y, k), (k, y, k)), ((-k, y, -k), (-k, y, k)), ((k, y, -k), (k, y, k))):
        p.add(bar(a, b, 0.016, colour))
    return p


def table():
    """Low folding sidewalk-café table: metal top with a raised rim, apron, round splayed legs, stretchers."""
    p = Piece("TableLowMetal", view=(1.0, 0.9, 1.3))
    s, h = 0.3, 0.45
    top = box((-s, h - 0.022, -s), (s, h, s), METAL, bevel_axis=(0, 1, 0), bevel_off=0.05)
    inset(top, face_facing(top, (0, 1, 0)), 0.022, -0.008, METAL)
    p.add(top)
    a = s - 0.05
    for lo, hi in (((-a, h - 0.07, -a - 0.012), (a, h - 0.022, -a + 0.012)), ((-a, h - 0.07, a - 0.012), (a, h - 0.022, a + 0.012)),
                   ((-a - 0.012, h - 0.07, -a), (-a + 0.012, h - 0.022, a)), ((a - 0.012, h - 0.07, -a), (a + 0.012, h - 0.022, a))):
        p.add(box(lo, hi, DARK))
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.add(cyl((sx * (a - 0.01), h - 0.06, sz * (a - 0.01)), (sx * (a + 0.03), 0, sz * (a + 0.03)),
                      0.015, 0.013, 6, DARK))
    for sx in (-1, 1):
        p.add(bar((sx * (a + 0.02), 0.1, -(a + 0.02)), (sx * (a + 0.02), 0.1, a + 0.02), 0.016, DARK))
    return p


def food_cart():
    """Bánh mì / hủ tiếu cart, length along X: cabinet with door panels, steel counter, framed glass case, a
    pitched roof with a red trim on four posts, two bicycle wheels, prop legs and a push handle at -X."""
    p = Piece("FoodCart", view=(0.9, 0.6, 1.4))
    L, D = 0.6, 0.3
    cab = box((-L, 0.35, -D), (L, 0.95, D), OFF_WHITE, bevel_axis=(0, 1, 0), bevel_off=0.025)
    for n in ((0, 0, 1), (0, 0, -1)):
        inset(cab, face_facing(cab, n), 0.05, -0.01, OFF_WHITE, BLUE_GREY)
    p.add(cab)
    p.add(box((-L - 0.01, 0.86, -D - 0.01), (L + 0.01, 0.93, D + 0.01), RED))                       # trim band
    p.add(box((-L - 0.05, 0.95, -D - 0.04), (L + 0.05, 0.985, D + 0.04), METAL, bevel_axis=(0, 1, 0),
              bevel_off=0.03))
    case = box((-0.55, 0.985, -0.25), (0.55, 1.42, 0.25), METAL)
    for n in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0)):
        inset(case, face_facing(case, n), 0.03, -0.012, METAL, GLASS)
    p.add(case)
    for x in (-0.53, 0.53):
        for z in (-0.23, 0.23):
            p.add(bar((x, 1.42, z), (x, 1.66, z), 0.025, METAL))
    rx, rz, ry = 0.72, 0.42, 1.66

    def roof(u, v, below=0.0):
        z = -rz + 2 * rz * v
        return Vector((-rx + 2 * rx * u, ry + 0.1 * (1 - abs(2 * v - 1)) - below, z))

    p.add(sheet(lambda u, v: roof(u, v), lambda u, v: roof(u, v, 0.03), 1, 2, YELLOW))
    for lo, hi in (((-rx, ry - 0.11, -rz - 0.012), (rx, ry - 0.025, -rz + 0.012)),
                   ((-rx, ry - 0.11, rz - 0.012), (rx, ry - 0.025, rz + 0.012)),
                   ((-rx - 0.012, ry - 0.11, -rz), (-rx + 0.012, ry - 0.025, rz)),
                   ((rx - 0.012, ry - 0.11, -rz), (rx + 0.012, ry - 0.025, rz))):
        p.add(box(lo, hi, RED))
    wx, wr = 0.22, 0.31
    for z in (-0.37, 0.37):
        p.add(wheel((wx, wr, z), wr, wr - 0.035, 0.04, 14, BLACK, METAL, DARK, spokes=4))
    p.add(cyl((wx, wr, -0.4), (wx, wr, 0.4), 0.015, 0.015, 6, DARK))                                   # axle
    for z in (-0.32, 0.32):
        p.add(bar((wx, wr, z), (wx - 0.08, 0.36, z * 0.95), 0.025, DARK))                              # axle hangers
        p.add(bar((-0.5, 0.36, z * 0.85), (-0.52, 0.0, z * 0.9), 0.03, DARK),                          # prop legs
              box((-0.56, 0, z * 0.9 - 0.035), (-0.48, 0.02, z * 0.9 + 0.035), BLACK))
    for z in (-0.22, 0.22):
        p.add(tube([(-L, 0.8, z), (-L - 0.12, 0.84, z), (-L - 0.2, 0.92, z)], 0.014, 6, DARK))
    p.add(cyl((-L - 0.2, 0.92, -0.26), (-L - 0.2, 0.92, 0.26), 0.016, 0.016, 6, DARK))
    for z0, z1 in ((-0.26, -0.13), (0.13, 0.26)):
        p.add(cyl((-L - 0.2, 0.92, z0), (-L - 0.2, 0.92, z1), 0.022, 0.022, 6, BLACK))
    return p


def motorbike():
    """Parked Honda Dream / Wave style underbone moped (the classic Saigon bike), length along X, front toward -X,
    leaning ~6 degrees onto its side stand (-Z): body-coloured leg shield, fender and covered backbone, horizontal
    Cub engine, chrome exhaust, long seat, chrome rear carrier, twin rear shocks."""
    p = Piece("ParkedMotorbike", view=(-0.5, 0.45, 1.4))
    body, trim, seat = WOOD, DARK, BLACK          # the brown of the classic Dream
    r, fx, rx = 0.28, -0.62, 0.6
    for x in (fx, rx):
        p.add(wheel((x, r, 0), r, 0.2, 0.09, 12, BLACK, METAL, DARK))
    head = Vector((-0.47, 0.84, 0))
    for z in (-0.06, 0.06):
        p.add(cyl((fx, r, z), (head.x, head.y, z), 0.02, 0.028, 5, METAL))

    def arc(cx, cy, rad, a0, a1, front, half):
        def f(u, v, off=0.0):
            a = math.radians(a0 + (a1 - a0) * u)
            rr = rad + off
            return Vector((cx + front * rr * math.cos(a), cy + rr * math.sin(a), -half + 2 * half * v))
        return f

    ff = arc(fx, r, 0.31, 10, 120, -1, 0.065)
    p.add(sheet(lambda u, v: ff(u, v), lambda u, v: ff(u, v, -0.015), 5, 1, body))

    def shield(u, v, back=0.0):
        y = 0.88 - 0.5 * u                                            # top (u 0) down to the engine (u 1)
        half = 0.17 + 0.09 * math.sin(math.pi * min(1.0, u * 1.4))    # widest at the knees
        z = -half + 2 * half * v
        x = -0.47 + 0.06 * u + 0.08 * (2 * v - 1) ** 2 + back       # wraps back around the knees
        return Vector((x, y, z))

    p.add(sheet(lambda u, v: shield(u, v), lambda u, v: shield(u, v, 0.025), 3, 4, body, inner_colour=trim))
    p.add(loft([(-0.46, 0.52, 0.8, 0.065), (-0.2, 0.36, 0.5, 0.08), (0.06, 0.38, 0.6, 0.1)], body,
               bevel_off=0.025))                                                          # covered backbone
    # Handlebar cowl with the square headlight, indicators, bar, grips, round mirrors.
    cowl = box((-0.6, 0.93, -0.12), (-0.42, 1.04, 0.12), body, bevel_all=0.025)
    inset(cowl, face_facing(cowl, (-1, 0, 0)), 0.02, -0.01, body, CREAM)
    p.add(cowl)
    p.add(box((-0.47, 1.04, -0.06), (-0.41, 1.065, 0.06), BLACK))                            # speedometer
    for z in (-0.17, 0.17):
        p.add(box((-0.6, 0.95, z - 0.025), (-0.55, 0.99, z + 0.025), TARP_ORANGE))
    p.add(cyl((-0.48, 1.0, -0.36), (-0.48, 1.0, 0.36), 0.013, 0.013, 6, METAL))
    for z0, z1 in ((-0.36, -0.26), (0.26, 0.36)):
        p.add(cyl((-0.48, 1.0, z0), (-0.48, 1.0, z1), 0.02, 0.02, 5, BLACK))
    for sz in (-1, 1):
        stem_top = Vector((-0.44, 1.14, sz * 0.27))
        p.add(bar((-0.48, 1.02, sz * 0.2), stem_top, 0.012, METAL))
        mirror = cyl((-0.006, 0, 0), (0.006, 0, 0), 0.05, 0.05, 6, BLACK)
        bmesh.ops.transform(mirror, matrix=Matrix.Translation(stem_top + Vector((0, 0.03, 0))) @
                            Matrix.Diagonal((1, 0.9, 1.1, 1)), verts=mirror.verts)
        p.add(mirror)
    # Horizontal engine with an aluminium crankcase, footpegs, exhaust with a chrome muffler.
    p.add(box((-0.12, 0.13, -0.1), (0.22, 0.4, 0.12), METAL, bevel_axis=(0, 0, 1), bevel_off=0.05))
    p.add(cyl((-0.08, 0.28, 0), (-0.3, 0.26, 0), 0.075, 0.065, 6, DARK))
    p.add(bar((0.08, 0.22, -0.24), (0.08, 0.22, 0.24), 0.025, BLACK))
    p.add(tube([(-0.3, 0.22, 0.04), (-0.18, 0.13, 0.13), (0.25, 0.17, 0.16)], 0.03, 5, DARK))
    p.add(cyl((0.25, 0.17, 0.16), (0.8, 0.3, 0.16), 0.05, 0.04, 6, METAL))
    # Rear body, seat, carrier, tail light, rear fender, swing arm with the chain case, shocks, side stand.
    p.add(loft([(0.04, 0.42, 0.74, 0.1), (0.3, 0.46, 0.76, 0.125), (0.62, 0.55, 0.76, 0.11), (0.84, 0.66, 0.74, 0.06)],
               body, bevel_off=0.035))
    p.add(loft([(0.0, 0.74, 0.8, 0.095), (0.12, 0.74, 0.86, 0.135), (0.55, 0.75, 0.86, 0.135),
                (0.68, 0.74, 0.8, 0.095)], seat, bevel_off=0.03))
    p.add(tube([(0.6, 0.79, -0.11), (0.9, 0.8, -0.1), (0.94, 0.8, 0), (0.9, 0.8, 0.1), (0.6, 0.79, 0.11)],
               0.012, 4, METAL))
    for x in (0.7, 0.8):
        p.add(bar((x, 0.8, -0.1), (x, 0.8, 0.1), 0.014, METAL))
    p.add(box((0.84, 0.66, -0.06), (0.88, 0.73, 0.06), RED, bevel_axis=(0, 0, 1), bevel_off=0.012))
    rf = arc(rx, r, 0.31, 35, 115, 1, 0.06)
    p.add(sheet(lambda u, v: rf(u, v), lambda u, v: rf(u, v, -0.012), 3, 1, trim))
    p.add(box((0.15, 0.22, -0.13), (rx, 0.3, -0.09), DARK))                                   # chain case
    p.add(bar((0.15, 0.26, 0.1), (rx, r, 0.1), 0.035, DARK))
    for z in (-0.1, 0.1):
        p.add(cyl((rx + 0.01, r + 0.02, z), (0.7, 0.64, z), 0.028, 0.022, 5, METAL))
    p.add(bar((0.05, 0.2, -0.12), (0.2, 0.032, -0.31), 0.022, DARK))
    p.transform(Matrix.Rotation(math.radians(-6), 4, "X"))   # lean onto the stand (-Z)
    return p


def plant_pot(name, size, glaze, band, sides, seed):
    """Tapered glazed pot with a rolled lip, soil, a faceted bush and (large pot) arching leaf blades."""
    p = Piece(name, view=(1.0, 0.8, 1.4))
    k = size
    prof = [(0, 0), (0.17 * k, 0), (0.25 * k, 0.3 * k), (0.24 * k, 0.42 * k), (0.275 * k, 0.45 * k),
            (0.23 * k, 0.475 * k), (0.215 * k, 0.43 * k), (0, 0.43 * k)]
    p.add(lathe(prof, sides, [DARK, glaze, band, glaze, glaze, glaze, WOOD], phase=math.pi / sides))
    if k > 0.9:
        p.add(blob((0, 0.55 * k, 0), 0.2 * k, 0.8, [LEAF, LEAF_DARK, LEAF], seed))
        rnd = random.Random(seed)
        for i in range(8):
            a = 2 * math.pi * i / 8 + rnd.uniform(-0.2, 0.2)
            d = Vector((math.cos(a), rnd.uniform(0.9, 1.6), math.sin(a)))
            p.add(frond((0, 0.5 * k, 0), d, rnd.uniform(0.45, 0.6) * k, 0.06 * k, 0.25 * k, LEAF, LEAF_DARK))
    else:
        p.add(blob((0, 0.56 * k, 0), 0.17 * k, 0.8, [LEAF, LEAF_DARK, LEAF], seed),
              blob((0.07 * k, 0.7 * k, -0.05 * k), 0.11 * k, 0.9, [LEAF, LEAF, LEAF_DARK], seed + 1))
    return p


def street_lamp():
    """Grey street lamp, 7.5 m: a plinth, a tapered pole and an arm curving out 1.6 m along -Z (the builder turns it
    90° so the arm reaches over the road) to a flat head with a pale lens underneath. Pivot: base of the pole."""
    p = Piece("StreetLamp", view=(1.4, 0.5, 1.4))
    p.add(box((-0.16, 0, -0.16), (0.16, 0.5, 0.16), GREY, bevel_axis=(0, 1, 0), bevel_off=0.03))
    p.add(cyl((0, 0.5, 0), (0, 7.0, 0), 0.09, 0.06, 8, METAL))
    arc = [(0, 7.0 + 0.5 * math.sin(t * math.pi / 2), -1.6 * (1 - math.cos(t * math.pi / 2)) ** 0.7)
           for t in (k / 6 for k in range(7))]
    p.add(tube([(0, 6.9, 0)] + arc, 0.05, 6, METAL))
    tip = arc[-1]
    p.add(box((-0.16, tip[1] - 0.12, tip[2] - 0.5), (0.16, tip[1] + 0.02, tip[2] + 0.1), METAL,
              bevel_axis=(0, 0, 1), bevel_off=0.03))
    p.add(box((-0.12, tip[1] - 0.14, tip[2] - 0.45), (0.12, tip[1] - 0.12, tip[2] + 0.05), OFF_WHITE))
    return p


def cafe_chair():
    """The ride reference's sidewalk-café chair (measured on reference_hud.jpg, 2026-11-22: 0.88 m tall, seat at 0.46 m,
    about 0.42 m square): dark-brown wood, four square legs, the back legs running on up as the uprights of a back with
    a deep top rail and a mid rail, side stretchers. Faces +Z (the sitter looks +Z). Pivot: floor centre."""
    p = Piece("CafeChairWood", view=(1.0, 0.8, 1.3))
    w, d, h, t = 0.21, 0.2, 0.46, 0.035
    p.add(box((-w, h - 0.04, -d), (w, h, d + 0.01), WOOD_DARK, bevel_axis=(0, 1, 0), bevel_off=0.015))   # seat
    for sx in (-1, 1):
        x = sx * (w - 0.03)
        p.add(bar((x, 0.0, d - 0.03), (x, h - 0.04, d - 0.03), t, WOOD_DARK))            # front leg
        p.add(bar((x, 0.0, -d + 0.03), (x, h - 0.04, -d + 0.02), t, WOOD_DARK))          # back leg...
        p.add(bar((x, h - 0.04, -d + 0.02), (x, 0.88, -d - 0.03), t, WOOD_DARK))          # ...on up, leaning back
        p.add(bar((x, 0.15, -d + 0.03), (x, 0.15, d - 0.03), 0.022, WOOD_DARK))          # side stretcher
    p.add(box((-w + 0.01, 0.74, -d - 0.04), (w - 0.01, 0.86, -d - 0.01), WOOD_DARK, bevel_axis=(1, 0, 0), bevel_off=0.01))
    p.add(box((-w + 0.01, 0.58, -d - 0.025), (w - 0.01, 0.63, 0.005 - d), WOOD_DARK))   # mid rail
    return p


def cafe_table():
    """The ride reference's round café table: a 0.7 m dark-wood top at 0.74 m on one iron post, a cross foot.
    Pivot: floor centre."""
    p = Piece("CafeTableRound", view=(1.0, 0.9, 1.3))
    p.add(lathe([(0, 0.705), (0.35, 0.705), (0.35, 0.74), (0, 0.74)], 12, [WOOD_DARK, WOOD_DARK, WOOD_DARK]))
    p.add(cyl((0, 0.03, 0), (0, 0.705, 0), 0.035, 0.03, 6, IRON))
    p.add(cyl((0, 0.66, 0), (0, 0.705, 0), 0.09, 0.09, 6, IRON))                             # the plate under the top
    for a in (0.0, math.pi / 2):
        dx, dz = 0.26 * math.cos(a), 0.26 * math.sin(a)
        p.add(bar((-dx, 0.025, -dz), (dx, 0.025, dz), 0.05, IRON))                           # the cross foot
    return p


def pot_shrub():
    """The ride reference's potted shrub by a shop front: a plain pale pot 0.4 m tall under a round faceted shrub,
    about 1.05 m in all. Pivot: base centre."""
    p = Piece("PotShrub", view=(1.0, 0.8, 1.4))
    p.add(lathe([(0, 0), (0.14, 0), (0.18, 0.37), (0.195, 0.4), (0.175, 0.41), (0, 0.39)], 10,
                [OFF_WHITE, OFF_WHITE, OFF_WHITE, OFF_WHITE, DARK], phase=math.pi / 10))
    p.add(blob((0, 0.7, 0), 0.27, 1.2, [LEAF, LEAF_DARK, LEAF], 31, jitter=0.2, subdivisions=1),
          blob((0.06, 0.9, 0.03), 0.17, 1.0, [LEAF, LEAF, LEAF_DARK], 32, jitter=0.2, subdivisions=1))
    return p


def pieces():
    return [awning("AwningTarpBlue", TARP_BLUE), awning("AwningTarpOrange", TARP_ORANGE),
            awning("AwningTarpGreen", GREEN), street_lamp(),
            stool("StoolPlasticRed", STOOL_RED), stool("StoolPlasticBlue", BLUE), table(), food_cart(), motorbike(),
            plant_pot("PlantPotLarge", 1.0, TARP_BLUE, OFF_WHITE, 10, 7),
            plant_pot("PlantPotSmall", 0.62, TARP_ORANGE, CREAM, 8, 11), cafe_chair(), cafe_table(), pot_shrub()]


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


def tris(obj):
    return sum(len(f.vertices) - 2 for f in obj.data.polygons)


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
    for o in objs:
        o.data.materials.append(mat)
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.7, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(35))
    scene.collection.objects.link(sun)
    ground = Piece("PreviewGround")
    ground.add(box((-30, -0.05, -30), (30, 0, 30), GREY))
    ground = ground.build()
    ground.data.materials.append(mat)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    scene.camera = cam

    def shoot(targets, view, path):
        pts = [t.matrix_world @ Vector(c) for t in targets for c in t.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        centre, radius = (lo + hi) / 2, (hi - lo).length / 2
        d = Vector(to_blender(view)).normalized()
        cam.location = centre + d * (radius / math.sin(math.radians(17)))
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        for o in bpy.data.objects:
            if o.type == "MESH" and o is not ground:
                o.hide_render = o not in targets
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)

    for o in objs:
        shoot([o], views[o.name], os.path.join(out_dir, o.name + ".png"))
    # Sidewalk café as in the ride reference: wall, awning, a round table, three wooden chairs, a potted shrub.
    by = {o.name: o for o in objs}
    wall = Piece("PreviewWall")
    wall.add(box((-3, 0, -0.3), (3, 4.2, 0), PINK))
    wall = wall.build()
    wall.data.materials.append(mat)
    group = [wall]

    def place(name, pos, yaw=0.0):
        o = bpy.data.objects.new(name + "_cafe", by[name].data)
        o.location = to_blender(pos)
        o.rotation_euler = (0, 0, math.radians(yaw))
        scene.collection.objects.link(o)
        group.append(o)

    place("AwningTarpBlue", (0, 0, 0))
    place("CafeTableRound", (0.2, 0, 1.1))
    for (x, z, yaw) in ((-0.4, 1.1, -90), (0.8, 1.15, 95), (0.2, 1.7, 180)):   # yaw: the chair faces the table
        place("CafeChairWood", (x, 0, z), yaw)
    place("PotShrub", (-1.5, 0, 0.35))
    shoot(group, (1.0, 0.45, 1.5), os.path.join(out_dir, "SidewalkCafe.png"))


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    report, objs, views = [], [], {}
    for piece in pieces():
        views[piece.name] = piece.view
        obj = piece.build()
        export(obj)
        objs.append(obj)
        report.append(f"{obj.name}: {tris(obj)} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("PROPS " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(objs, views, argv[argv.index("--preview") + 1])


main()
