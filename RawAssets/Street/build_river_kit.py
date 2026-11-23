"""Builds the canal side of the street (the Nhieu Loc - Thi Nghe canal look) and exports one FBX per piece.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Street/build_river_kit.py [-- --preview <png dir>]

Writes RawAssets/Street/RiverKit.blend and Assets/Art/Models/Street/<Piece>.fbx:
  RiverBank     near bank wall from x -10 (coping, stepped revetment, drains, stairs) and the far bank at x -40 with
                its quay to x -44; z 0..50 like RoadSegment; no water.
  RiverWater    the water surface x -40..-10, z 0..50, y -1.2; plain 0..1 UVs (its own material).
  RiverRailing  posts every 2.5 m and metal rails on a low plinth along the sidewalk edge at x -7.9.
  BoatSampanA/B a wooden sampan, open with an oar / with a woven bamboo cover; pivot at the waterline centre, +Z long.
  WaterHyacinthA/B  floating clumps; pivot at the water surface centre.
Same conventions as build_street_kit.py and RawAssets/Houses/build_tube_houses.py: Unity coordinates converted by
to_blender(), no materials, every face's UVs point at one palette swatch (per-face "col" layer). Chamfers are part of
the extruded profiles, so no bevel op ever leaves a face untagged. Face normals are set from a hint per face (the
outward direction), so open shells (walls, leaves) face the right way under Unity's backface culling.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Street")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Street", "RiverKit.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, YELLOW, MINT, PINK, BLUEGREY, STAIN, GLASS, METAL = range(8)
WOOD = 15
LINE_WHITE, CURB, TILE, LEAF, LEAF_DARK, BLACK = 18, 19, 20, 21, 22, 23
LILAC = PINK            # no lilac swatch: wall pink is the closest
AXES = {"x": (2, 1), "y": (0, 2), "z": (0, 1)}   # profile (u, v) axes for each extrusion axis
LENGTH = 50.0
WATER_Y = -1.2
FAR = -50.0             # the far bank mirrors the near one about x = -25


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


class Mesh:
    """One piece: faces in a single bmesh, each tagged with a palette index and oriented by an outward hint."""

    def __init__(self, name, budget, plain_uv=False):
        self.name, self.budget, self.plain_uv = name, budget, plain_uv
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("col")
        self.mirror = False   # True: x -> FAR - x (draws the far bank with the near bank's code)

    def _p(self, p):
        return to_blender((FAR - p[0], p[1], p[2]) if self.mirror else p)

    def face(self, pts, colour, hint):
        f = self.bm.faces.new([self.bm.verts.new(self._p(p)) for p in pts])
        f[self.col] = colour
        f.normal_update()
        h = (-hint[0], hint[1], hint[2]) if self.mirror else hint
        if f.normal.dot(Vector(to_blender(h))) < 0:
            f.normal_flip()
        return f

    def extrude(self, profile, axis, a0, a1, colour, closed=True, caps=(None, None)):
        """Extrudes a 2D profile (AXES[axis] plane) from a0 to a1 (a0 < a1). Open profiles must keep the solid on
        their left (u right, v up); closed ones are fixed up. colour: one index or one per edge. caps: colour or
        None for the end at a0 and at a1."""
        i, j = AXES[axis]
        k = "xyz".index(axis)
        n = len(profile)
        edges = n if closed else n - 1
        cols = list(colour) if isinstance(colour, (list, tuple)) else [colour] * edges
        if closed and sum(profile[t][0] * profile[(t + 1) % n][1] - profile[(t + 1) % n][0] * profile[t][1]
                          for t in range(n)) < 0:
            profile = profile[::-1]
            cols = [cols[(n - 2 - m) % n] for m in range(n)]

        def pt(uv, a):
            p = [0.0, 0.0, 0.0]
            p[i], p[j], p[k] = uv[0], uv[1], a
            return p

        for e in range(edges):
            u0, u1 = profile[e], profile[(e + 1) % n]
            hint = [0.0, 0.0, 0.0]
            hint[i], hint[j] = u1[1] - u0[1], -(u1[0] - u0[0])
            self.face([pt(u0, a0), pt(u1, a0), pt(u1, a1), pt(u0, a1)], cols[e], hint)
        for a, c, s in ((a0, caps[0], -1.0), (a1, caps[1], 1.0)):
            if c is not None:
                hint = [0.0, 0.0, 0.0]
                hint[k] = s
                self.face([pt(uv, a) for uv in profile], c, hint)

    def bar(self, start, end, size, colour, caps=False):
        """A square-section bar between two points (any direction), open ends unless caps."""
        a, b = Vector(start), Vector(end)
        d = (b - a).normalized()
        side = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
        up = side.cross(d).normalized()
        s = size / 2.0
        ring = [(side * x + up * y) * s for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for t in range(4):
            r0, r1 = ring[t], ring[(t + 1) % 4]
            self.face([a + r0, a + r1, b + r1, b + r0], colour, tuple(r0 + r1))
        if caps:
            self.face([a + r for r in ring], colour, tuple(-d))
            self.face([b + r for r in ring], colour, tuple(d))

    def build(self):
        bm = self.bm
        coplanar.resolve(bm, self.col, 2)   # shortcut: no scene places the kit yet, so the street's eye (y 0); pass eye() once one does
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for face in bm.faces:
            face.smooth = False
            uv = swatch_uv(face[self.col])
            for loop in face.loops:
                if self.plain_uv:   # u along Unity x (-40 -> 0, -10 -> 1), v along z
                    co = loop.vert.co
                    uv = ((-co.x + 40.0) / 30.0, -co.y / LENGTH)
                loop[uv_layer].uv = uv
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def chamfer_rect(u0, v0, u1, v1, c):
    return [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c),
            (u0, v0 + c)]


# ------------------------------------------------------------------------------------------------------- the bank

# Near bank wall profile (x, y), road side first, solid on the left: kerb face, coping with a chamfer and a drip
# lip, then three stepped courses (each leaning back a little) down past the waterline.
WALL = [(-10.00, 0.02), (-10.00, 0.15), (-10.29, 0.15), (-10.35, 0.09), (-10.35, -0.06), (-10.30, -0.06),
        (-10.33, -0.40), (-10.38, -0.40), (-10.41, -0.74), (-10.46, -0.74), (-10.48, -1.06), (-10.49, -1.22),
        (-10.55, -1.22), (-10.57, -1.70)]
WALL_COLS = [CURB, METAL, METAL, METAL, STAIN, "panel", STAIN, "panel", STAIN, STAIN, LEAF_DARK, GLASS, GLASS]
COURSES = [(-0.06, -0.40, -10.30, -10.33), (-0.40, -0.74, -10.38, -10.41), (-0.74, -1.06, -10.46, -10.48)]


def wall_x(y):
    """x of the revetment face at height y (course faces only)."""
    for top, bot, xt, xb in COURSES:
        if bot <= y <= top:
            return xt + (xb - xt) * (top - y) / (top - bot)
    return -10.5


def wall(m, rng, skip_kerb=False):
    pts, cols = (WALL[1:], WALL_COLS[1:]) if skip_kerb else (WALL, WALL_COLS)
    # the whole profile in one span, except the two upper course faces, cut into concrete panels of slightly
    # different greys (repairs, pours of different years)
    for e, c in enumerate(cols):
        seg = pts[e:e + 2]
        if c != "panel":
            m.extrude(seg, "z", 0.0, LENGTH, c, closed=False)
            continue
        z = 0.0
        while z < LENGTH - 0.01:
            z1 = min(LENGTH, z + rng.choice((3.0, 4.0, 5.0, 6.5)))
            if LENGTH - z1 < 2.0:
                z1 = LENGTH
            m.extrude(seg, "z", z, z1, rng.choice((CURB, CURB, CURB, METAL, TILE)), closed=False)
            z = z1


def streak(m, y_top, z, width):
    """A dark drip streak down the courses below an outlet, slightly proud of the face."""
    for top, bot, xt, xb in COURSES:
        if bot >= y_top:
            continue
        t = min(top, y_top)
        w0 = width * (1.0 - 0.25 * (y_top - t))
        w1 = width * (1.0 - 0.25 * (y_top - bot))
        x0, x1 = wall_x(t) - 0.012, xb - 0.012
        m.face([(x0, t, z - w0), (x0, t, z + w0), (x1, bot, z + w1), (x1, bot, z - w1)], STAIN, (-1, 0, 0))


def pipe_outlet(m, y, z, r=0.16):
    x = wall_x(y)
    ring = [(z + r * math.cos(a), y + r * math.sin(a)) for a in (2 * math.pi * (t + 0.5) / 8 for t in range(8))]
    m.extrude(ring, "x", x - 0.18, x + 0.02, METAL, caps=(BLACK, None))
    streak(m, y - r, z, 0.14)


def culvert(m, y, z, w=0.55, h=0.38):
    x = wall_x(y)
    frame = chamfer_rect(z - w - 0.12, y - h - 0.12, z + w + 0.12, y + h + 0.12, 0.05)
    m.extrude(frame, "x", x - 0.07, x + 0.02, CURB, caps=(STAIN, None))
    m.face([(x - 0.075, y - h, z - w), (x - 0.075, y - h, z + w), (x - 0.075, y + h, z + w),
            (x - 0.075, y + h, z - w)], BLACK, (-1, 0, 0))
    for dz in (-0.3, 0.0, 0.3):                                    # grate bars
        m.bar((x - 0.09, y - h, z + dz), (x - 0.09, y + h, z + dz), 0.035, METAL)
    streak(m, y - h - 0.12, z, 0.3)


def stairs(m, z0):
    """Steps down to a landing just above the water, built against the wall face, with a handrail."""
    x_in, x_out = -10.28, -11.45
    prof, cols, y, z = [(z0, -1.7), (z0, 0.0)], [STAIN], 0.0, z0
    while y > -0.9:
        prof += [(z + 0.3, y), (z + 0.3, y - 0.165)]
        cols += [CURB, STAIN]
        z, y = z + 0.3, y - 0.165
    land_end = z + 1.6
    prof += [(land_end, y), (land_end, -1.7)]
    cols += [CURB, STAIN, GLASS]                                   # landing, end face, bottom (hidden)
    m.extrude(prof, "x", x_out, x_in, cols, caps=(CURB, None))
    # handrail on the water side: posts on the top step, at the landing and at its end; rails between their tops
    xr = x_out + 0.06
    posts = [(z0 + 0.15, 0.0), (z - 0.15, y + 0.165), (land_end - 0.1, y)]
    tops = [(xr, py + 0.9, pz) for pz, py in posts]
    for (pz, py), top in zip(posts, tops):
        m.bar((xr, py, pz), top, 0.045, BLUEGREY, caps=True)
    for a, b in zip(tops, tops[1:]):
        m.bar(a, b, 0.05, BLUEGREY)
    # a cast-iron mooring bollard on the landing
    ring = [(xr + 0.25 + 0.09 * math.cos(a), land_end - 0.6 + 0.09 * math.sin(a))
            for a in (2 * math.pi * (t + 0.5) / 6 for t in range(6))]
    m.extrude(ring, "y", y, y + 0.32, BLACK, caps=(None, BLACK))


def river_bank():
    m = Mesh("RiverBank", 900)
    rng = random.Random(7)
    wall(m, rng)
    pipe_outlet(m, -0.55, 8.0)
    culvert(m, -0.62, 19.0)
    stairs(m, 30.0)
    pipe_outlet(m, -0.5, 44.0)
    # far bank: the same wall mirrored about x -25 (no kerb face: the quay is flush with the coping)
    m.mirror = True
    wall(m, random.Random(19), skip_kerb=True)
    pipe_outlet(m, -0.6, 13.0)
    culvert(m, -0.62, 36.0)
    m.mirror = False
    # quay pavement from the coping to a low kerb at x -44, where the far houses begin
    m.face([(-40.0, 0.15, 0.0), (-43.8, 0.15, 0.0), (-43.8, 0.15, LENGTH), (-40.0, 0.15, LENGTH)], TILE, (0, 1, 0))
    kerb = [(-43.8, 0.15), (-43.8, 0.25), (-43.84, 0.29), (-44.06, 0.29), (-44.1, 0.25), (-44.1, 0.0)]
    m.extrude(kerb, "z", 0.0, LENGTH, CURB, closed=False)
    return m


def river_water():
    m = Mesh("RiverWater", 64, plain_uv=True)
    xs = [-40.0 + 5.0 * t for t in range(7)]
    zs = [10.0 * t for t in range(6)]
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            m.face([(x0, WATER_Y, z0), (x1, WATER_Y, z0), (x1, WATER_Y, z1), (x0, WATER_Y, z1)], 0, (0, 1, 0))
    return m


# ---------------------------------------------------------------------------------------------------- the railing

def river_railing():
    m = Mesh("RiverRailing", 900)
    xc, base = -7.98, 0.05                                        # post centre; the grass verge level
    # low concrete plinth the posts stand on (its road-side face is behind the sidewalk edge)
    m.extrude([(-7.86, base), (-7.86, 0.24), (-7.89, 0.27), (-8.07, 0.27), (-8.10, 0.24), (-8.10, base)],
              "z", 0.0, LENGTH, CURB, closed=False)
    for t in range(int(LENGTH / 2.5)):
        z = t * 2.5
        shaft = chamfer_rect(xc - 0.09, z - 0.09, xc + 0.09, z + 0.09, 0.025)
        m.extrude(shaft, "y", 0.27, 0.98, CURB)
        cap = chamfer_rect(xc - 0.12, z - 0.12, xc + 0.12, z + 0.12, 0.03)
        m.extrude(cap, "y", 0.98, 1.05, CREAM)
        apex = (xc, 1.11, z)
        for a, b in zip(cap, cap[1:] + cap[:1]):                  # shallow pyramid top
            p0, p1 = (a[0], 1.05, a[1]), (b[0], 1.05, b[1])
            mid = ((a[0] + b[0]) / 2 - xc, 0.5, (a[1] + b[1]) / 2 - z)
            m.face([p0, p1, apex], CREAM, mid)
    # painted steel rails run through the posts the whole length (ends meet the next segment)
    for y, h, d in ((0.88, 0.05, 0.06), (0.62, 0.03, 0.03), (0.40, 0.03, 0.03)):
        m.extrude([(xc - d / 2, y - h / 2), (xc + d / 2, y - h / 2), (xc + d / 2, y + h / 2), (xc - d / 2, y + h / 2)],
                  "z", 0.0, LENGTH, BLUEGREY)
    return m


# ---------------------------------------------------------------------------------------------------------- boats

def sampan(name, cover):
    m = Mesh(name, 300)
    half = 2.6
    ts = [-1.0, -0.86, -0.62, -0.3, 0.0, 0.3, 0.62, 0.86, 1.0]

    def dims(t):
        hw = 0.6 * max(0.0, 1.0 - abs(t) ** 2.2) ** 0.7
        gy = 0.36 + 0.26 * abs(t) ** 3                            # sheer: the ends sweep up
        return hw, gy, -0.2 * (1.0 - t * t)

    def outer(t):
        hw, gy, kd = dims(t)
        z = t * half
        if abs(t) == 1.0:
            return [(0.0, gy, z)] * 7
        return [(-hw, gy, z), (-0.97 * hw, 0.1, z), (-0.8 * hw, -0.06, z), (0.0, kd, z), (0.8 * hw, -0.06, z),
                (0.97 * hw, 0.1, z), (hw, gy, z)]

    def inner(t):
        hw, gy, kd = dims(t)
        z = t * half
        # the bilge stays above the waterline, or the water plane would show inside the boat
        return [(-hw + 0.05, gy, z), (-0.8 * hw + 0.05, 0.08, z), (0.0, 0.05, z), (0.8 * hw - 0.05, 0.08, z),
                (hw - 0.05, gy, z)]

    hull_cols = [WOOD, BLACK, BLACK, BLACK, BLACK, WOOD]          # tarred bottom up to 0.1 above the water
    for t0, t1 in zip(ts, ts[1:]):
        a, b = outer(t0), outer(t1)
        for e in range(6):
            quad = [a[e], a[e + 1], b[e + 1], b[e]]
            quad = [p for k, p in enumerate(quad) if p not in quad[:k]]   # the tips collapse to triangles
            c = Vector(quad[0]) + Vector(quad[1]) + Vector(quad[-1])
            m.face(quad, hull_cols[e], (c.x, c.y / 3 - 0.15, 0.5 * c.z / 3))
    mid = [t for t in ts if abs(t) <= 0.62]
    for t0, t1 in zip(mid, mid[1:]):
        a, b = inner(t0), inner(t1)
        for e in range(4):
            c = Vector(a[e]) + Vector(a[e + 1])
            m.face([a[e], a[e + 1], b[e + 1], b[e]], WOOD, (-c.x, 0.4, 0))
        ao, bo = outer(t0), outer(t1)
        m.face([ao[0], bo[0], b[0], a[0]], STAIN, (0, 1, 0))       # gunwale rails
        m.face([ao[6], bo[6], b[4], a[4]], STAIN, (0, 1, 0))
    for s in (-1, 1):                                              # end decks and the bulkheads under their edges
        t_in, t_mid = 0.62 * s, 0.86 * s
        gi, go, gm, tip = inner(t_in), outer(t_in), outer(t_mid), outer(1.0 * s)[0]
        m.face([go[0], go[6], gm[6], gm[0]], WOOD, (0, 1, 0))
        m.face([gm[0], gm[6], tip], WOOD, (0, 1, 0))
        m.face([go[0], gi[0], gi[4], go[6]], WOOD, (0, 1, 0))      # deck lip over the bulkhead
        m.face(gi, WOOD, (0, 0, -s))
    hw, gy, kd = dims(0.0)
    m.face([(-0.42, 0.085, -1.2), (0.42, 0.085, -1.2), (0.42, 0.085, 1.2), (-0.42, 0.085, 1.2)], TILE, (0, 1, 0))
    for t in (-0.4, 0.3):                                          # thwarts (seats)
        w = dims(t)[0] - 0.06
        z = t * half
        m.extrude([(z - 0.12, 0.26), (z + 0.12, 0.26), (z + 0.12, 0.3), (z - 0.12, 0.3)], "x", -w, w, WOOD)
    for side in (-1, 1):                                           # painted eyes (mat ghe) on the bow
        def on_hull(tt, s):
            a, b = outer(0.62), outer(0.86)
            k = (tt - 0.62) / 0.24
            g = Vector(a[6]).lerp(Vector(b[6]), k)
            w_ = Vector(a[5]).lerp(Vector(b[5]), k)
            p = g.lerp(w_, s)
            return (side * (p.x + 0.012), p.y, p.z)
        eye = [on_hull(0.66, 0.5), on_hull(0.72, 0.25), on_hull(0.79, 0.3), on_hull(0.82, 0.55),
               on_hull(0.76, 0.75), on_hull(0.7, 0.72)]                # almond, pointing aft
        m.face(eye, LINE_WHITE, (side, 0, 0))
        pupil = [on_hull(t, s) for t, s in ((0.73, 0.4), (0.77, 0.42), (0.77, 0.62), (0.73, 0.62))]
        m.face([(p[0] + side * 0.006, p[1], p[2]) for p in pupil], BLACK, (side, 0, 0))
    if cover:
        # mui: a woven bamboo half-tube over the middle, with two darker hoops
        z0, z1 = -0.85, 0.55
        r, h = 0.55, 0.62
        arc = [(r * math.cos(math.pi * t / 6), gy - 0.02 + h * math.sin(math.pi * t / 6)) for t in range(7)]
        inner_arc = [(x * 0.94, gy - 0.02 + (y - gy + 0.02) * 0.93) for x, y in arc]
        m.extrude(arc, "z", z0, z1, TILE, closed=False)           # CCW arc: the shell is on its left
        m.extrude(inner_arc[::-1], "z", z0, z1, WOOD, closed=False)
        for z, s in ((z0, -1), (z1, 1)):
            for a0, a1, b0, b1 in zip(arc, arc[1:], inner_arc, inner_arc[1:]):
                m.face([(a0[0], a0[1], z), (a1[0], a1[1], z), (b1[0], b1[1], z), (b0[0], b0[1], z)], WOOD, (0, 0, s))
        hoop = [(x * 1.03, gy - 0.02 + (y - gy + 0.02) * 1.03) for x, y in arc]
        for z in (z0 + 0.35, z1 - 0.35):
            m.extrude(hoop, "z", z - 0.05, z + 0.05, WOOD, closed=False)
    else:
        # a long oar lying along the boat, blade out past the stern
        a, b = (0.22, 0.4, -1.4), (0.3, 0.62, 2.6)
        m.bar(a, b, 0.05, WOOD, caps=True)
        d = Vector(b) - Vector(a)
        tip = Vector(b) + d.normalized() * 0.75
        m.extrude([(b[2] - 0.05, b[1] - 0.01), (tip.z, tip.y - 0.01), (tip.z, tip.y + 0.02), (b[2] - 0.05, b[1] + 0.02)],
                  "x", 0.3 - 0.11, 0.3 + 0.11, WOOD, caps=(WOOD, WOOD))
    return m


# --------------------------------------------------------------------------------------------- water hyacinth

def hyacinth(name, seed, radius, rosettes, flowers):
    m = Mesh(name, 80)
    rng = random.Random(seed)
    mat = [(radius * (0.75 + 0.25 * rng.random()) * math.cos(a), 0.02,
            radius * (0.75 + 0.25 * rng.random()) * math.sin(a) * 0.8) for a in (2 * math.pi * t / 8 for t in range(8))]
    m.face(mat, LEAF_DARK, (0, 1, 0))                             # the tangle of floating stems under the leaves
    centres = []
    for r in range(rosettes):
        ang = 2 * math.pi * r / rosettes + rng.uniform(-0.3, 0.3)
        d = radius * (0.15 if r == 0 else rng.uniform(0.35, 0.6))
        cx, cz = d * math.cos(ang), d * math.sin(ang) * 0.8
        centres.append((cx, cz))
        a0 = rng.uniform(0, 2 * math.pi)
        for leaf in range(4):
            a = a0 + 2 * math.pi * leaf / 4 + rng.uniform(-0.3, 0.3)
            ln = rng.uniform(0.3, 0.42) * (1.2 if radius > 0.8 else 1.0)
            ca, sa = math.cos(a), math.sin(a)
            lift = rng.uniform(0.14, 0.26)

            def at(f, side, y):
                return (cx + ca * f * ln - sa * side, y, cz + sa * f * ln + ca * side)
            w = 0.42 * ln                                          # round, blunt leaf on a short swollen stalk
            pts = [at(0.05, 0.0, 0.07), at(0.5, -w, lift * 0.6), at(0.95, -w * 0.5, lift),
                   at(0.95, w * 0.5, lift), at(0.5, w, lift * 0.6)]
            m.face(pts, LEAF if (leaf + r) % 3 else LEAF_DARK, (-ca * 0.4, 1, -sa * 0.4))
    for cx, cz in centres[:flowers]:                               # a lilac flower spike above the rosette
        top, mid, bot, w = (cx, 0.62, cz), 0.45, 0.28, 0.07
        ring = [(cx + w * math.cos(a), mid, cz + w * math.sin(a)) for a in (2 * math.pi * t / 3 for t in range(3))]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            n = ((a[0] + b[0]) / 2 - cx, 0.5, (a[2] + b[2]) / 2 - cz)
            m.face([a, b, top], LILAC, n)
            m.face([b, a, (cx, bot, cz)], LEAF, (n[0], -0.5, n[2]))
    return m


# ---------------------------------------------------------------------------------------------- export, checks

PIECES = [river_bank, river_water, river_railing, lambda: sampan("BoatSampanA", False),
          lambda: sampan("BoatSampanB", True), lambda: hyacinth("WaterHyacinthA", 3, 1.1, 5, 2),
          lambda: hyacinth("WaterHyacinthB", 8, 0.65, 4, 3)]


def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def check(obj, budget, plain_uv):
    tris = len(obj.data.polygons)
    assert tris <= budget, f"{obj.name}: {tris} tris over the budget of {budget}"
    assert all(len(p.vertices) == 3 for p in obj.data.polygons), f"{obj.name}: a face is not a triangle"
    if not plain_uv:
        uvs = obj.data.uv_layers["UVMap"].data
        assert all(uv.uv.x > 0.001 for uv in uvs), f"{obj.name}: face left at UV 0,0"
    return tris


# ---------------------------------------------------------------------------------------------------------- preview

def preview(objs, out_dir):
    """Preview only (after export and save): RoadSegment and a few far houses for context, palette material with
    backface culling (so a flipped face shows as a hole), murky water, sun; shots flipped to match Unity."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    water = bpy.data.materials.new("WaterPreview")
    water.use_nodes = True
    wb = water.node_tree.nodes["Principled BSDF"]
    wb.inputs["Base Color"].default_value = (0.076, 0.147, 0.107, 1)   # #4E6B5C in linear
    wb.inputs["Roughness"].default_value = 0.3
    by_name = {o.name: o for o in objs}
    for o in objs:
        o.data.materials.append(water if o.name == "RiverWater" else mat)

    def imp(path):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Z", axis_up="Y")
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        for o in new:
            o.data.materials.clear()
            o.data.materials.append(mat)
        return new

    road = imp(os.path.join(FBX_DIR, "RoadSegment.fbx"))[0]
    # the kit's ground sheet runs to x -30 and would cover the canal: cut it back to the verge for the preview
    bm = bmesh.new()
    bm.from_mesh(road.data)
    bm.transform(road.matrix_world)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(v.co.x > 10.05 for v in f.verts)], context="FACES")
    bm.to_mesh(road.data)
    bm.free()
    road.matrix_world.identity()
    ctx = Mesh("PreviewSidewalks", 10 ** 6)
    ctx.face([(-10.0, -0.1, 0), (30, -0.1, 0), (30, -0.1, 100), (-10.0, -0.1, 100)], STAIN, (0, 1, 0))
    for x0, x1 in ((-7.9, -4.9), (4.9, 7.9)):
        ctx.face([(x0, 0.15, 0), (x1, 0.15, 0), (x1, 0.15, 100), (x0, 0.15, 100)], TILE, (0, 1, 0))
    ctx_obj = ctx.build()
    ctx_obj.data.materials.append(mat)
    z = 1.0
    for letter in "ABCDEFGHABCDEFGH":
        house = imp(os.path.join(ROOT, "Assets", "Art", "Models", "Houses", f"FarHouse{letter}.fbx"))[0]
        w = house.dimensions.x
        house.rotation_euler.z = math.radians(-90)                 # Unity +90 on Y: facade faces +X
        house.location = to_blender((-44.0, 0.0, z + w / 2))
        z += w + 0.4
        if z > 95:
            break
    for o in (road, by_name["RiverBank"], by_name["RiverRailing"], by_name["RiverWater"]):   # a second segment
        dup = o.copy()
        dup.location = Vector(to_blender((0, 0, 50))) + o.location
        scene.collection.objects.link(dup)
    placements = {"BoatSampanA": ((-12.4, WATER_Y, 24.0), 8), "BoatSampanB": ((-13.9, WATER_Y, 30.0), -5),
                  "WaterHyacinthA": ((-16.5, WATER_Y, 21.5), 0), "WaterHyacinthB": ((-15.0, WATER_Y, 35.5), 40)}
    for name, (pos, yaw) in placements.items():
        by_name[name].location = to_blender(pos)
        by_name[name].rotation_euler = (0, 0, math.radians(-yaw))
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    scene.world = world
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            pass
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 28
    cam.data.clip_end = 400
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = bpy.data.objects.new("Target", None)
    scene.collection.objects.link(target)
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"

    def shot(path, eye, look, lens=28):
        cam.data.lens = lens
        cam.location = to_blender(eye)
        target.location = to_blender(look)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)   # to_blender() mirrors (Unity's import mirrors back): flip like Unity
        w, hgt = img.size
        px = numpy.empty(w * hgt * 4, dtype=numpy.float32)
        img.pixels.foreach_get(px)
        img.pixels.foreach_set(px.reshape(hgt, w, 4)[:, ::-1].ravel())
        img.save()
        bpy.data.images.remove(img)

    shot(os.path.join(out_dir, "river_street.png"), (2.5, 1.6, 5.0), (-25.0, -1.0, 35.0))
    shot(os.path.join(out_dir, "river_bank.png"), (-25.0, 0.5, 20.0), (-10.4, -0.5, 27.0))
    shot(os.path.join(out_dir, "boats.png"), (-19.5, 1.3, 18.0), (-13.8, WATER_Y, 28.0), 35)
    shot(os.path.join(out_dir, "boats_top.png"), (-9.0, 2.6, 19.0), (-13.5, WATER_Y, 27.0), 35)


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report = [], []
    for make in PIECES:
        piece = make()
        obj = piece.build()
        tris = check(obj, piece.budget, piece.plain_uv)
        export(obj)
        objs.append(obj)
        report.append(f"{obj.name}: {tris} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("RIVER KIT\n" + "\n".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


main()
