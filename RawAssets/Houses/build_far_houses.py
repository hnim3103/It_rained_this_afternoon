"""Builds far-view versions of the tube houses, FarHouseA..H, for the far side of the street (<= 500 tris each).

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Houses/build_far_houses.py [-- --preview <png dir>]

Each FarHouseX keeps TubeHouseX's width, storeys, colours, balconies, roofline and shop front (build_tube_houses.py),
but is only seen from across a 10-15 m road: faces that look up or back (slab tops above eye height, backs) are left
out, railings are a few one-sided bars, interiors are a couple of flat panels, and the body is 2 m deep with no back.
Same conventions as build_tube_houses.py: Unity coordinates converted by to_blender(), pivot at the bottom centre of
the facade, facade facing Unity +Z, no materials, every face's UVs on one swatch of Assets/Art/Textures/Palette.png.
Writes RawAssets/Houses/FarHouses.blend and Assets/Art/Models/Houses/FarHouse<X>.fbx. With --preview, renders the row
(farhouses_row.png) and each TubeHouse beside its FarHouse (compare.png).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Houses")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Houses", "FarHouses.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4), as in build_tube_houses.py.
CREAM, YELLOW, MINT, PINK, BLUEGREY, STAIN, GLASS, METAL = range(8)
RED, SIGN_YELLOW, SIGN_BLUE, SIGN_GREEN, TARP_BLUE, TARP_ORANGE, STOOL, WOOD = range(8, 16)
WHITE, CURB, TILE, LEAF, LEAF_DARK, BLACK, ROOF_TILE = 18, 19, 20, 21, 22, 23, 27
BODY = 2.0                       # body depth: the back is never seen
MAX_TRIS = 500
AXES = {"x": (2, 1), "y": (0, 2), "z": (0, 1)}   # profile (u, v) axes for each extrusion axis
UP, DOWN, BACK = (0, 1, 0), (0, -1, 0), (0, 0, -1)


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


class Far:
    """One far house: loose faces in a single bmesh, each tagged with a palette index in the "col" layer."""

    def __init__(self, name, width, wall, trim, frame, iron, side=None):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("col")
        self.side = wall if side is None else side
        self.hw = width / 2.0
        self.xl, self.xr = -self.hw + 0.28, self.hw - 0.28      # inner edges of the side pilasters
        self.wall, self.trim, self.frame_c, self.iron = wall, trim, frame, iron

    # --------------------------------------------------------------------------------------------- primitives
    def poly(self, pts, colour, normal):
        """One face from Unity-space points, wound so it faces the Unity direction normal."""
        face = self.bm.faces.new([self.bm.verts.new(to_blender(p)) for p in pts])
        face.normal_update()
        if face.normal.dot(Vector(to_blender(normal))) < 0:
            face.normal_flip()
        face[self.col] = colour
        return face

    def box(self, lo, hi, colour, sides="flrtu"):
        """Axis-aligned box with only the listed sides: f +z, k -z, l -x, r +x, t +y, u -y."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        faces = {
            "f": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
            "k": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
            "l": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
            "r": ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (1, 0, 0)),
            "t": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
            "u": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        }
        for s in sides:
            self.poly(faces[s][0], colour, faces[s][1])

    def quad_z(self, x0, x1, y0, y1, z, colour, normal=(0, 0, 1)):
        self.poly([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], colour, normal)

    def prism(self, profile, axis, a0, a1, colour, caps=(True, True), drop=(), out=None):
        """Extrudes a 2D profile (AXES[axis] plane, Unity coordinates) from a0 to a1. Closed profile unless out is
        given (then an open polyline whose faces all point toward out). Side faces facing a direction in drop and
        the back (-Z) are left out; caps = (cap at a0, cap at a1)."""
        i, j = AXES[axis]
        k = "xyz".index(axis)

        def at(u, v, a):
            p = [0.0, 0.0, 0.0]
            p[i], p[j], p[k] = u, v, a
            return tuple(p)

        n = len(profile)
        area = sum(u0 * v1 - u1 * v0 for (u0, v0), (u1, v1) in zip(profile, profile[1:] + profile[:1]))
        sgn = 1.0 if area > 0 else -1.0
        for t in range(n if out is None else n - 1):
            (u0, v0), (u1, v1) = profile[t], profile[(t + 1) % n]
            nn = [0.0, 0.0, 0.0]
            nn[i], nn[j] = sgn * (v1 - v0), -sgn * (u1 - u0)
            length = math.sqrt(sum(c * c for c in nn))
            if length < 1e-9:
                continue
            if any(sum(a * b for a, b in zip(nn, d)) / length > 0.99 for d in tuple(drop) + (BACK,)):
                continue
            self.poly([at(u0, v0, a0), at(u1, v1, a0), at(u1, v1, a1), at(u0, v0, a1)], colour,
                      nn if out is None else out)
        for a, cap, s in ((a0, caps[0], -1.0), (a1, caps[1], 1.0)):
            if cap:
                nn = [0.0, 0.0, 0.0]
                nn[k] = s if a1 > a0 else -s
                self.poly([at(u, v, a) for u, v in profile], colour, nn)

    def cslab(self, x0, x1, y0, y1, z0, z1, colour, c=0.05, top=False):
        """Slab, coping or board along x with its two front edges chamfered; no top face unless top."""
        prof = [(z0, y0), (z1 - c, y0), (z1, y0 + c), (z1, y1 - c), (z1 - c, y1), (z0, y1)]
        self.prism(prof, "x", x0, x1, colour, drop=() if top else (UP,))

    def cyl(self, axis, a0, a1, u, v, r, sides, colour, caps=(False, True)):
        prof = [(u + r * math.cos(2 * math.pi * t / sides + math.pi / sides),
                 v + r * math.sin(2 * math.pi * t / sides + math.pi / sides)) for t in range(sides)]
        self.prism(prof, axis, a0, a1, colour, caps=caps)

    def leaf(self, centre, r, scale, colour, turn=0.4):
        """Faceted foliage: an octahedron turned about the vertical (8 tris)."""
        cx, cy, cz = centre
        sx, sy, sz = scale
        c, s = math.cos(turn), math.sin(turn)
        ring = [(cx + r * sx * c, cy, cz + r * sz * s), (cx - r * sx * s, cy, cz + r * sz * c),
                (cx - r * sx * c, cy, cz - r * sz * s), (cx + r * sx * s, cy, cz - r * sz * c)]
        for apex in ((cx, cy + r * sy, cz), (cx, cy - r * sy * 0.7, cz)):
            for t in range(4):
                a, b = ring[t], ring[(t + 1) % 4]
                mid = [(a[q] + b[q] + apex[q]) / 3 - centre[q] for q in range(3)]
                self.poly([a, b, apex], colour, mid)

    # ------------------------------------------------------------------------------------------- facade parts
    def body(self, top, profile=None):
        """Side walls (a (z, y) outline, default a 2 m deep box to top) and nothing at the back."""
        prof = profile or [(-BODY, 0.0), (0.16, 0.0), (0.16, top), (-BODY, top)]
        for x, n in ((-self.hw, -1), (self.hw, 1)):
            self.poly([(x, y, z) for z, y in prof], self.side, (n, 0, 0))

    def deck(self, y, z1=-0.05):
        self.quad_y(-self.hw, self.hw, -BODY, z1, y, STAIN)

    def quad_y(self, x0, x1, z0, z1, y, colour, normal=UP):
        self.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], colour, normal)

    def quad_x(self, x, z0, z1, y0, y1, colour, normal):
        self.poly([(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)], colour, normal)

    def pilasters(self, top, y_from):
        for x0, x1, xi, n in ((-self.hw, self.xl, self.xl, 1), (self.xr, self.hw, self.xr, -1)):
            self.quad_z(x0, x1, 0.0, top, 0.16, self.wall)
            self.quad_x(xi, 0.12, 0.16, y_from, top, self.wall, (n, 0, 0))

    def slab(self, f, depth=0.32):
        self.cslab(-self.hw - 0.06, self.hw + 0.06, f - 0.2, f + 0.04, -0.05, depth, self.trim)

    def inset(self, y0, y1, openings, z=0.12, depth=0.14):
        """Wall between the pilasters with each opening (x0, x1, y0, y1) recessed into it: ring, top and side
        reveals (the sill reveal looks up and is never seen), dark pane."""
        cuts = [self.xl] + [(a[1] + b[0]) / 2 for a, b in zip(openings, openings[1:])] + [self.xr]
        zb = z - depth
        for (px0, px1), (ox0, ox1, oy0, oy1) in zip(zip(cuts, cuts[1:]), openings):
            if ox0 - px0 > 0.01:
                self.quad_z(px0, ox0, y0, y1, z, self.wall)
            if px1 - ox1 > 0.01:
                self.quad_z(ox1, px1, y0, y1, z, self.wall)
            if oy0 - y0 > 0.01:
                self.quad_z(ox0, ox1, y0, oy0, z, self.wall)
            self.quad_z(ox0, ox1, oy1, y1, z, self.wall)
            self.quad_y(ox0, ox1, zb, z, oy1, self.wall, DOWN)
            self.quad_x(ox0, zb, z, oy0, oy1, self.wall, (1, 0, 0))
            self.quad_x(ox1, zb, z, oy0, oy1, self.wall, (-1, 0, 0))
            self.quad_z(ox0, ox1, oy0, oy1, zb, GLASS)

    def arch_wall(self, y0, y1, arches, z=0.12, depth=0.14, seg=2, keystone=True):
        """Like inset() for round-headed openings (x0, x1, sill, springing): the crown is at springing + half width."""
        cuts = [self.xl] + [(a[1] + b[0]) / 2 for a, b in zip(arches, arches[1:])] + [self.xr]
        zb = z - depth
        for (px0, px1), (ox0, ox1, oy0, ys) in zip(zip(cuts, cuts[1:]), arches):
            r, xm = (ox1 - ox0) / 2, (ox0 + ox1) / 2
            arc = [(xm - r * math.cos(math.pi * t / (2 * seg)), ys + r * math.sin(math.pi * t / (2 * seg)))
                   for t in range(2 * seg + 1)]
            self.quad_z(px0, ox0, y0, ys, z, self.wall)
            self.quad_z(ox1, px1, y0, ys, z, self.wall)
            self.poly([(px0, ys, z)] + [(x, y, z) for x, y in arc] + [(px1, ys, z), (px1, y1, z), (px0, y1, z)],
                      self.wall, (0, 0, 1))
            if oy0 - y0 > 0.01:
                self.quad_z(ox0, ox1, y0, oy0, z, self.wall)
            self.quad_x(ox0, zb, z, oy0, ys, self.wall, (1, 0, 0))
            self.quad_x(ox1, zb, z, oy0, ys, self.wall, (-1, 0, 0))
            for (xa, ya), (xb, yb) in zip(arc, arc[1:]):
                self.poly([(xa, ya, z), (xb, yb, z), (xb, yb, zb), (xa, ya, zb)], self.wall,
                          (xm - (xa + xb) / 2, ys - (ya + yb) / 2, 0))
            self.poly([(ox0, oy0, zb), (ox1, oy0, zb)] + [(x, y, zb) for x, y in arc[::-1]], GLASS, (0, 0, 1))
            if keystone:
                self.box((xm - 0.09, ys + r - 0.12, z), (xm + 0.09, ys + r + 0.08, z + 0.06), self.trim, "f")

    def frame(self, x0, x1, y0, y1, mullions=1, transom=None, bottom=True, t=0.07, z=0.0):
        c = self.frame_c
        self.quad_z(x0, x0 + t, y0, y1, z, c)
        self.quad_z(x1 - t, x1, y0, y1, z, c)
        self.quad_z(x0 + t, x1 - t, y1 - t, y1, z, c)
        if bottom:
            self.quad_z(x0 + t, x1 - t, y0, y0 + t, z, c)
        for m in range(1, mullions + 1):
            x = x0 + (x1 - x0) * m / (mullions + 1)
            self.quad_z(x - 0.03, x + 0.03, y0, y1 - t, z + 0.005, c)
        if transom:
            self.quad_z(x0 + t, x1 - t, transom - 0.03, transom + 0.03, z + 0.008, c)

    def window(self, f, fh, x0, x1, sill, top, grille=False, awning=None, mullions=1):
        self.inset(f, f + fh, [(x0, x1, f + sill, f + top)])
        self.window_parts(f, x0, x1, sill, top, grille, awning, mullions)

    def window_parts(self, f, x0, x1, sill, top, grille, awning, mullions):
        y0, y1 = f + sill, f + top
        self.frame(x0, x1, y0, y1, mullions)
        self.box((x0 - 0.1, y0 - 0.1, -0.05), (x1 + 0.1, y0, 0.24), self.trim, "fulr")   # sill
        self.box((x0 - 0.1, y1, 0.12), (x1 + 0.1, y1 + 0.1, 0.18), self.trim, "fu")       # lintel band
        if grille:
            n = max(3, int((x1 - x0) / 0.32))
            for b in range(1, n):
                x = x0 + (x1 - x0) * b / n
                self.quad_z(x - 0.015, x + 0.015, y0, y1, 0.2, self.iron)
            for y in (y0 + 0.05, (y0 + y1) / 2, y1 - 0.05):
                self.quad_z(x0, x1, y - 0.022, y + 0.022, 0.21, self.iron)
        if awning is not None:
            self.awning(x0 - 0.2, x1 + 0.2, y1 + 0.55, awning)

    def awning(self, x0, x1, y, colour, out=0.7, drop=0.35, courses=2):
        """Tiled awning: two stepped tile courses, a trim fascia under the edge, one iron bracket each end."""
        prof = []
        for c in range(courses):
            z, yy = 0.1 + out * c / courses, y - drop * c / courses
            prof += [(z, yy), (z + out / courses, yy - drop / courses + 0.05)]
        z_end, y_end = 0.1 + out, y - drop
        prof += [(z_end, y_end - 0.04), (0.1, y - 0.07)]
        self.prism(prof[::-1], "x", x0, x1, colour)
        self.quad_z(x0, x1, y_end - 0.1, y_end - 0.04, z_end + 0.001, self.trim)
        for x in (x0 + 0.15, x1 - 0.15):
            self.poly([(x, y - 0.6, 0.1), (x, y - 0.1, 0.1), (x, y_end - 0.05, 0.1 + out - 0.1)], self.iron,
                      (1, 0, 0) if x > 0 else (-1, 0, 0))

    def door(self, f, fh, top=2.45):
        """Full-width balcony door: recess, frame with three mullions and a transom, lintel band."""
        x0, x1 = self.xl + 0.18, self.xr - 0.18
        self.inset(f, f + fh, [(x0, x1, f, f + top)])
        self.frame(x0, x1, f, f + top, mullions=3, transom=f + top - 0.5, bottom=False)
        self.box((x0 - 0.1, f + top, 0.12), (x1 + 0.1, f + top + 0.1, 0.18), self.trim, "fu")

    def bslab(self, f, depth, colour=None):
        """Balcony slab, which also stands in for the floor band (full width plus the overhang)."""
        self.cslab(-self.hw - 0.06, self.hw + 0.06, f - 0.2, f + 0.06, -0.05, depth,
                   self.trim if colour is None else colour)

    def iron_balcony(self, f, depth, plants=(), bars=7):
        hw = self.hw
        self.bslab(f, depth)
        x0, x1, zf, top = -hw + 0.1, hw - 0.1, depth - 0.07, f + 1.05
        for x, n in ((x0 + 0.025, -1), (x1 - 0.025, 1)):
            self.box((x - 0.05, f + 0.06, zf - 0.05), (x + 0.05, top + 0.06, zf + 0.05), self.iron, "flr")
            xs = x + n * 0.05
            self.quad_x(xs, 0.0, zf - 0.05, top - 0.03, top + 0.03, self.iron, (n, 0, 0))     # side top rail
            self.quad_x(xs, 0.0, zf - 0.05, f + 0.14, f + 0.2, self.iron, (n, 0, 0))          # side bottom rail
            self.quad_x(xs, zf * 0.5 - 0.015, zf * 0.5 + 0.015, f + 0.14, top, self.iron, (n, 0, 0))
        self.box((x0, top - 0.03, zf - 0.04), (x1, top + 0.04, zf + 0.04), self.iron, "fu")   # handrail
        self.quad_z(x0, x1, f + 0.14, f + 0.2, zf, self.iron)
        self.quad_z(x0, x1, f + 0.72, f + 0.76, zf, self.iron)                               # pattern band
        for b in range(1, bars + 1):
            x = x0 + (x1 - x0) * b / (bars + 1)
            self.quad_z(x - 0.017, x + 0.017, f + 0.14, top, zf, self.iron)
        for x in (x0 + (x1 - x0) * 0.25, x0 + (x1 - x0) * 0.75):                             # band diamonds
            self.poly([(x, f + 0.6, zf + 0.01), (x + 0.1, f + 0.74, zf + 0.01), (x, f + 0.88, zf + 0.01),
                       (x - 0.1, f + 0.74, zf + 0.01)], self.iron, (0, 0, 1))
        for x, z, c, big in plants:
            self.plant(x, f + 0.06, z, c, big)

    def solid_balcony(self, f, depth, posts=True):
        hw = self.hw
        self.bslab(f, depth)
        x0, x1, zf, top = -hw + 0.1, hw - 0.1, depth - 0.07, f + 1.05
        self.box((x0, f + 0.06, zf - 0.05), (x1, top - 0.05, zf + 0.05), self.wall, "f")
        self.box((x0, f + 0.06, 0.0), (x0 + 0.1, top - 0.05, zf), self.wall, "l")
        self.box((x1 - 0.1, f + 0.06, 0.0), (x1, top - 0.05, zf), self.wall, "r")
        self.box((x0 - 0.03, top - 0.05, zf - 0.09), (x1 + 0.03, top + 0.03, zf + 0.09), self.trim, "fulr")
        if posts:
            for x in (x0 + 0.1, 0.0, x1 - 0.1):
                self.quad_z(x - 0.02, x + 0.02, top + 0.03, top + 0.35, zf, self.iron)
            self.box((x0 + 0.05, top + 0.35, zf - 0.03), (x1 - 0.05, top + 0.4, zf + 0.03), self.iron, "fu")

    def rail_balcony(self, f, depth, plants=(), bars=5, colour=None):
        """Light steel rail: two posts, a top rail, a mid rail and a few bars, so the pots behind it show."""
        hw = self.hw
        self.bslab(f, depth, colour)
        zf = depth - 0.07
        for x, n in ((-hw + 0.1, -1), (hw - 0.1, 1)):
            self.box((x - 0.03, f + 0.06, zf - 0.03), (x + 0.03, f + 1.05, zf + 0.03), self.iron, "flr")
            self.quad_x(x + n * 0.03, 0.0, zf - 0.03, f + 1.0, f + 1.05, self.iron, (n, 0, 0))
        self.box((-hw + 0.1, f + 1.0, zf - 0.035), (hw - 0.1, f + 1.07, zf + 0.035), self.iron, "fu")
        self.quad_z(-hw + 0.1, hw - 0.1, f + 0.53, f + 0.57, zf, self.iron)
        for k in range(1, bars + 1):
            x = -hw + 0.1 + (2 * hw - 0.2) * k / (bars + 1)
            self.quad_z(x - 0.013, x + 0.013, f + 0.06, f + 1.0, zf, self.iron)
        for x, z, c, big in plants:
            self.plant(x, f + 0.06, z, c, big)

    def plant(self, x, y, z, pot, big):
        h, r, s = (0.4, 0.34, 0.15) if big else (0.28, 0.24, 0.11)
        self.box((x - s, y, z - s), (x + s, y + h, z + s), pot, "flr")
        self.leaf((x, y + h + r * 0.55, z), r, (1.15, 0.95 if big else 0.8, 1.15), LEAF if big else LEAF_DARK,
                  turn=0.4 + x)

    def ac_unit(self, x, y, z=0.12):
        self.box((x - 0.4, y, z + 0.02), (x + 0.4, y + 0.55, z + 0.32), CREAM, "flrtu")
        fx, fy, fr = x - 0.1, y + 0.275, 0.2
        self.poly([(fx + fr * math.cos(math.pi * t / 3), fy + fr * math.sin(math.pi * t / 3), z + 0.325)
                   for t in range(6)], STAIN, (0, 0, 1))
        self.quad_z(x + 0.18, x + 0.34, y + 0.08, y + 0.47, z + 0.325, STAIN)

    def parapet(self, top, height, pediment=0.0):
        hw = self.hw
        prof = [(-hw, top), (hw, top), (hw, top + height)]
        if pediment:
            prof += [(hw * 0.45, top + height), (hw * 0.45, top + height + pediment * 0.5),
                     (hw * 0.25, top + height + pediment * 0.5), (hw * 0.25, top + height + pediment),
                     (-hw * 0.25, top + height + pediment), (-hw * 0.25, top + height + pediment * 0.5),
                     (-hw * 0.45, top + height + pediment * 0.5), (-hw * 0.45, top + height)]
        prof += [(-hw, top + height)]
        # no pediment: ends left out, the side walls (raised to top + height by every caller) cover them in one plane;
        # a pediment's steps face sideways too, so it keeps them (its house's sides are the wall colour: no fight)
        ends = () if pediment else ((1, 0, 0), (-1, 0, 0))
        self.prism(prof, "z", -0.05, 0.16, self.wall, caps=(False, True), drop=(UP, DOWN) + ends)
        self.cslab(-hw - 0.06, hw + 0.06, top + height, top + height + 0.1, -0.1, 0.24, self.trim, c=0.04)
        if pediment:
            self.box((-hw * 0.25 - 0.05, top + height + pediment, -0.1),
                     (hw * 0.25 + 0.05, top + height + pediment + 0.1, 0.22), self.trim, "fulr")
            self.quad_z(-hw * 0.18, hw * 0.18, top + height + 0.1, top + height + pediment - 0.1, 0.19, self.trim)
        self.deck(top + 0.06)

    # ----------------------------------------------------------------------------------------- shop fronts
    def shop_shell(self, gh, ot, back):
        """Open ground floor: party-wall reveals, shop ceiling, lintel face, tiled floor and its edge, front step."""
        xl, xr = self.xl, self.xr
        self.quad_x(xl, back, 0.16, 0.0, ot, self.side, (1, 0, 0))
        self.quad_x(xr, back, 0.16, 0.0, ot, self.side, (-1, 0, 0))
        self.quad_y(xl, xr, back, 0.0, ot, self.wall, DOWN)
        self.quad_z(xl, xr, ot, gh, 0.0, self.wall)
        self.quad_y(xl, xr, back, 0.05, 0.12, TILE)
        self.quad_z(xl, xr, 0.0, 0.12, 0.05, TILE)
        self.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.35), CURB, "ft")

    def shutter(self, x0, x1, y, h=0.32, closed=0.0, front=0.17):
        """Roll-up shutter box over an opening, with the ribbed curtain let down by closed metres."""
        # front 1 cm proud of the 0.16 pilaster faces: flush with them, the two would fight for the pixels
        self.cslab(x0 - 0.05, x1 + 0.05, y, y + h, -0.12, front, METAL, c=0.05)
        if closed:
            prof, yy, step = [], y, 0.28
            while yy > y - closed + 0.01:
                prof += [(-0.02, yy), (0.04, yy - step * 0.5)]
                yy -= step
            prof += [(-0.02, yy)]
            self.prism(prof, "x", x0, x1, METAL, caps=(False, False), out=(0, 0, 1))
            self.box((x0, yy - 0.06, -0.06), (x1, yy + 0.02, 0.06), STAIN, "fu")
        return y

    def ground_floor(self, gh, sign):
        """Houses A-D: a dark glass shop window in a slim frame, sign board with a cream text stripe."""
        hw, xl, xr = self.hw, self.xl, self.xr
        back, ot = -1.6, gh - 1.15
        self.shop_shell(gh, ot, back)
        self.quad_z(xl, xr, 0.0, ot, -0.04, GLASS)                                  # the glass
        for x in (xl + (xr - xl) / 3, xl + 2 * (xr - xl) / 3):
            self.quad_z(x - 0.035, x + 0.035, 0.12, ot, -0.03, self.frame_c)         # mullions
        sy0, sy1 = ot + 0.45, gh + 0.05
        self.cslab(-hw + 0.05, hw - 0.05, sy0, sy1, 0.1, 0.3, BLACK, c=0.04)
        self.quad_z(-hw + 0.15, hw - 0.15, sy0 + 0.08, sy1 - 0.08, 0.305, sign)
        self.quad_z(-hw + 0.3, hw - 0.3, sy0 + 0.22, sy0 + 0.3, 0.31, CREAM)

    def sign_mount(self, name, y, scale=1.0):
        """Two brackets for the game's 4 x 1 m sign board (scaled by scale) whose back sits at z = 0.18."""
        for x in (-1.5 * scale, 1.5 * scale):
            self.box((x - 0.05, y + 0.1 * scale, -0.05), (x + 0.05, y + 0.9 * scale, 0.18), STAIN, "flr")
        self.sign = (name, (0.0, y, 0.18), scale)

    def louvres(self, x0, x1, y0, y1, z, colour, leaves=2, slats=3):
        """Louvred shutter: a panel, a few dark slat shadows, a split between the leaves."""
        self.quad_z(x0, x1, y0, y1, z, colour)
        for s in range(slats):
            y = y0 + (y1 - y0) * (s + 0.5) / slats
            self.quad_z(x0 + 0.05, x1 - 0.05, y - 0.03, y + 0.03, z + 0.004, WOOD)
        for k in range(1, leaves):
            x = x0 + (x1 - x0) * k / leaves
            self.quad_z(x - 0.015, x + 0.015, y0, y1, z + 0.004, WOOD)

    # ----------------------------------------------------------------------------------------------- build
    def build(self):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005)
        bm.normal_update()
        # far houses stand only in the menu (MenuSceneBuilder): scaled 2.9 on y 0, fronts to its fixed camera 1.28 m up
        # and 149 m off (z 108.97 to -40), so in their own frame the camera is 0.44 m up and 51 m in front
        coplanar.resolve(bm, self.col, 2, (1.28 / 2.9, 1.28 / 2.9), coplanar.backs(gap=149.0 / 2.9))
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


# ------------------------------------------------------------------------------------------------------------ houses

def house_a():
    """4 m, ground + 3, yellow: iron balcony, tiled-awning window with AC, solid balcony, pediment parapet + tank."""
    h = Far("FarHouseA", 4.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.6, 3.2
    top = gh + 3 * fh
    h.body(top + 1.0)
    h.ground_floor(gh, RED)
    h.pilasters(top, gh)
    f = gh
    h.door(f, fh)
    h.iron_balcony(f, 1.0, [(-1.35, 0.55, STOOL, True), (1.3, 0.5, WOOD, False)])
    f += fh
    h.slab(f)
    h.window(f, fh, -0.95, 0.95, 0.9, 2.35, grille=True, awning=ROOF_TILE)
    f += fh
    h.door(f, fh)
    h.solid_balcony(f, 0.85)
    h.plant(-1.2, f + 0.06, 0.4, STOOL, False)
    h.ac_unit(1.1, f + 2.55, 0.14)
    h.parapet(top, 1.0, pediment=0.7)
    h.cyl("y", top + 1.5, top + 2.6, -0.9, -1.3, 0.5, 6, METAL)                    # roof tank on a stand
    h.box((-1.4, top + 1.06, -1.8), (-0.4, top + 1.5, -0.8), METAL, "flr")
    return h


def house_b():
    """4 m, ground + 4, cream: tall and slim, alternating windows and balconies, blue tin lean-to on the roof."""
    h = Far("FarHouseB", 4.0, CREAM, TILE, METAL, METAL, side=CURB)
    gh, fh = 3.8, 3.1
    top = gh + 4 * fh
    hw = h.hw
    h.body(top + 0.9)
    h.ground_floor(gh, SIGN_BLUE)
    h.pilasters(top + 0.9, gh)
    f = gh
    h.slab(f)
    h.window(f, fh, -1.2, 1.2, 0.8, 2.4, grille=True, mullions=2)
    f += fh
    h.door(f, fh)
    h.solid_balcony(f, 0.8)
    h.ac_unit(-1.05, f + 1.3, 0.85)
    f += fh
    h.door(f, fh)
    h.iron_balcony(f, 0.9, [(-1.3, 0.5, STOOL, True)], bars=5)
    f += fh
    h.slab(f)
    h.window(f, fh, -0.8, 0.8, 0.9, 2.3, awning=TARP_BLUE)
    # roof terrace: low parapet and a blue tin lean-to on two front posts (cut short at 4 m deep)
    h.box((-hw - 0.06, top - 0.2, -0.05), (hw + 0.06, top + 0.04, 0.32), CREAM, "fulr")
    h.quad_z(h.xl, h.xr, top, top + 0.9, 0.1, h.wall)
    h.box((-hw - 0.04, top + 0.9, -0.1), (hw + 0.04, top + 1.0, 0.22), CREAM, "fulr")
    h.deck(top + 0.06)
    zf, zb, yf, yb = -1.6, -4.0, top + 2.4, top + 2.4 + 0.9 * 2.4 / 8.4
    for x in (-hw + 0.12, hw - 0.12):
        h.box((x - 0.06, top, zf - 0.06), (x + 0.06, yf, zf + 0.06), METAL, "flr")
    h.box((-hw - 0.05, yf - 0.1, zf - 0.06), (hw + 0.05, yf, zf + 0.06), METAL, "fu")
    h.prism([(zf - 0.2, yf - 0.02), (zb, yb - 0.02), (zb, yb + 0.04), (zf - 0.2, yf + 0.04)], "x", -hw - 0.15,
            hw + 0.15, TARP_BLUE)
    return h


def house_c():
    """5 m, ground + 2, yellow: deep full-width iron balcony, twin awning windows, front tiled gable."""
    h = Far("FarHouseC", 5.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.4, 3.4
    top = gh + 2 * fh
    hw, ridge = h.hw, 2.0
    h.body(top, [(-BODY, 0.0), (0.16, 0.0), (0.16, top), (-BODY, top)])
    h.ground_floor(gh, SIGN_GREEN)
    h.pilasters(top, gh)
    f = gh
    h.door(f, fh, top=2.6)
    h.iron_balcony(f, 1.25, [(-1.9, 0.6, STOOL, True), (1.9, 0.6, STOOL, True)], bars=7)
    f += fh
    h.slab(f)
    wins = [(-1.75, -0.45), (0.45, 1.75)]
    h.inset(f, f + fh, [(a, b, f + 0.9, f + 2.4) for a, b in wins])
    for a, b in wins:
        h.window_parts(f, a, b, 0.9, 2.4, grille=(a > 0), awning=RED, mullions=1)
    h.ac_unit(0.0, f + 1.0, 0.14)
    # front-facing gable, two tiled slopes (3 stepped courses each), ridge cap, bargeboard, round vent
    h.slab(top)
    h.prism([(-hw, top), (hw, top), (0, top + ridge)], "z", -BODY, 0.0, h.wall, caps=(False, True),
            drop=(DOWN,))
    h.poly([(0.32 * math.cos(math.pi * t / 3), top + 0.75 + 0.32 * math.sin(math.pi * t / 3),
             0.01) for t in range(6)], CREAM, (0, 0, 1))
    h.poly([(0.22 * math.cos(math.pi * t / 3), top + 0.75 + 0.22 * math.sin(math.pi * t / 3),
             0.02) for t in range(6)], GLASS, (0, 0, 1))
    ov, courses = 0.45, 2
    y_eave = top - ov * ridge / hw
    for side in (-1, 1):
        prof = []
        x_eave = side * (hw + ov)
        for c in range(courses):
            t0, t1 = c / courses, (c + 1) / courses
            xa, ya = x_eave * (1 - t0), y_eave + (top + ridge - y_eave) * t0
            xb, yb = x_eave * (1 - t1), y_eave + (top + ridge - y_eave) * t1
            prof += [(xa, ya + 0.06), (xb, yb + 0.14)]
        prof += [(0, top + ridge + 0.14), (0, top + ridge + 0.02), (x_eave, y_eave - 0.04)]
        h.prism(prof, "z", -BODY - 0.2, 0.45, ROOF_TILE, caps=(False, True))
        h.prism([(x_eave, y_eave - 0.04), (x_eave, y_eave - 0.18), (x_eave - side * 0.08, y_eave - 0.18),
                 (x_eave - side * 0.08, y_eave - 0.04)], "z", -BODY - 0.2, 0.45, CREAM, caps=(False, True))
    h.box((-0.12, top + ridge + 0.05, -BODY - 0.2), (0.12, top + ridge + 0.25, 0.5), RED, "flrt")
    h.prism([(-hw - ov, y_eave - 0.04), (0, top + ridge + 0.02), (hw + ov, y_eave - 0.04),
             (hw + ov - 0.15, y_eave - 0.04), (0, top + ridge - 0.15), (-hw - ov + 0.15, y_eave - 0.04)], "z",
            0.45, 0.55, CREAM, caps=(False, True), drop=(UP,))
    return h


def house_d():
    """3.5 m, ground + 3, cream: narrowest; grilled windows, AC, small balcony, horizontal tank."""
    h = Far("FarHouseD", 3.5, CREAM, TILE, METAL, BLACK, side=CURB)
    gh, fh = 3.5, 3.0
    top = gh + 3 * fh
    h.body(top + 0.9)
    h.ground_floor(gh, SIGN_YELLOW)
    h.pilasters(top, gh)
    f = gh
    h.slab(f)
    h.window(f, fh, -0.75, 0.75, 0.8, 2.3, grille=True)
    f += fh
    h.door(f, fh, top=2.3)
    h.iron_balcony(f, 0.7, [(-1.15, 0.4, STOOL, True), (1.15, 0.4, WOOD, False)], bars=6)
    f += fh
    h.slab(f)
    h.window(f, fh, -0.65, 0.65, 0.9, 2.2, grille=True, awning=TARP_ORANGE)
    h.ac_unit(1.06, f + 1.0, 0.14)
    h.parapet(top, 0.9)
    h.cyl("x", -0.85, 0.85, -1.2, top + 0.81, 0.48, 6, METAL, caps=(True, True))      # horizontal tank
    h.cyl("y", top + 1.26, top + 1.38, 0.0, -1.2, 0.14, 4, METAL)
    return h


def house_e():
    """4 m, ground + 2, beige: open pho shop, striped awning, iron balcony with lanterns, shuttered window,
    mono-pitch tiled roof sloping to the street."""
    h = Far("FarHouseE", 4.0, TILE, CREAM, WOOD, BLACK)
    gh, fh = 4.4, 3.1
    top = gh + 2 * fh
    hw, xl, xr = h.hw, h.xl, h.xr
    ot, back = 2.8, -1.95
    rise = top + 0.25 + (BODY - 0.05) * 0.4                    # roof line at the back of the 2 m body
    h.body(top, [(-BODY, 0.0), (0.16, 0.0), (0.16, top), (-0.05, top + 0.25), (-BODY, rise)])
    h.shop_shell(gh, ot, back)
    h.pilasters(top, gh)
    h.quad_z(xl, xr, 0.12, ot, back, CREAM)                                   # back wall
    h.quad_z(xl, xr, 0.12, 1.1, back + 0.01, TILE)                            # tiled dado
    h.quad_z(-0.3, 0.6, 0.12, 2.2, back + 0.02, GLASS)                        # kitchen doorway
    h.box((xr - 0.85, 2.0, back), (xr - 0.15, 2.1, back + 0.35), RED, "fu")    # altar shelf
    h.quad_z(xr - 0.7, xr - 0.3, 2.1, 2.4, back + 0.3, SIGN_YELLOW)
    h.box((xl + 0.1, 0.12, back + 0.05), (xl + 0.8, 1.9, back + 0.7), WHITE, "fr")   # drinks fridge
    h.quad_z(xl + 0.18, xl + 0.72, 0.3, 1.75, back + 0.71, GLASS)
    h.shutter(xl, xr, ot)
    # pho counter: steel stand with a red band, a big pot (its steam left out), a glass cabinet
    h.box((-1.65, 0, -0.35), (-0.15, 0.95, 0.45), METAL, "flrt")
    h.quad_z(-1.6, -0.2, 0.15, 0.75, 0.46, RED)
    h.cyl("y", 0.95, 1.45, -1.3, 0.05, 0.27, 6, METAL)
    h.box((-0.75, 0.95, -0.25), (-0.2, 1.5, 0.35), GLASS, "flrt")
    h.quad_z(-0.75, -0.2, 1.15, 1.27, 0.36, RED)
    h.quad_y(0.43, 1.27, -1.4, -0.8, 0.63, METAL)                             # low table
    for x, z, c in ((0.85, -0.45, STOOL), (1.45, -1.1, STOOL), (0.25, -1.6, SIGN_BLUE)):
        h.box((x - 0.15, 0.12, z - 0.15), (x + 0.15, 0.42, z + 0.15), c, "flrt")
    # striped awning under the sign (6 stripes: sloped top, fascia, underside), on two iron arms
    y, out, drop, n = ot - 0.05, 1.7, 0.45, 6
    for k in range(n):
        x0 = -hw - 0.05 + (2 * hw + 0.1) * k / n
        x1 = x0 + (2 * hw + 0.1) / n
        c = RED if k % 2 == 0 else CREAM
        h.poly([(x0, y, 0.1), (x1, y, 0.1), (x1, y - drop, 0.1 + out), (x0, y - drop, 0.1 + out)], c, (0, 1, 0.3))
        h.quad_z(x0, x1, y - drop - 0.22, y - drop, 0.1 + out, c)
        h.poly([(x0, y - 0.05, 0.1), (x1, y - 0.05, 0.1), (x1, y - drop - 0.05, 0.06 + out),
                (x0, y - drop - 0.05, 0.06 + out)], c, (0, -1, -0.3))
    for x0, n_ in ((-hw - 0.05, -1), (hw + 0.05, 1)):
        h.poly([(x0, y, 0.1), (x0, y - drop, 0.1 + out), (x0, y - drop - 0.22, 0.1 + out),
                (x0, y - 0.05, 0.1)], RED, (n_, 0, 0))
    for x in (-hw + 0.2, hw - 0.2):
        h.poly([(x, y - 0.9, 0.1), (x, y - 0.75, 0.1), (x, y - drop + 0.02, out - 0.1)], h.iron,
               (1, 0, 0) if x > 0 else (-1, 0, 0))
    h.sign_mount("SignPhoHaNoi", ot + 0.3)
    f = gh
    h.door(f, fh)
    h.iron_balcony(f, 0.9, [(-1.35, 0.5, STOOL, True)], bars=6)
    for x in (-0.9, 0.9):                                                    # red lanterns under the slab above
        h.quad_z(x - 0.006, x + 0.006, f + fh - 0.75, f + fh - 0.2, 0.6, BLACK)
        h.cyl("y", f + fh - 1.15, f + fh - 0.75, x, 0.6, 0.18, 5, RED, caps=(True, False))
    f += fh
    h.slab(f)
    h.window(f, fh, -0.7, 0.7, 0.75, 2.2, mullions=1)
    for x0 in (-1.42, 0.72):                                                 # open shutters on the wall
        h.box((x0, f + 0.78, 0.12), (x0 + 0.7, f + 2.18, 0.16), WOOD, "flr")
        for t in range(3):
            h.quad_z(x0 + 0.06, x0 + 0.64, f + 1.0 + t * 0.42 - 0.025, f + 1.0 + t * 0.42 + 0.025, 0.164, STAIN)
    # mono-pitch tiled roof sloping down to the street (same pitch, cut at the 2 m body)
    h.slab(top)
    hi = (-BODY - 0.1, top + 0.2 + (BODY + 0.85) * 0.2165)
    prof, courses, lo = [], 3, (0.75, top + 0.2)
    for c in range(courses):
        za, ya = hi[0] + (lo[0] - hi[0]) * c / courses, hi[1] + (lo[1] - hi[1]) * c / courses
        zb, yb = hi[0] + (lo[0] - hi[0]) * (c + 1) / courses, hi[1] + (lo[1] - hi[1]) * (c + 1) / courses
        prof += [(za, ya + 0.05), (zb, yb + 0.1)]
    prof += [(lo[0], lo[1] - 0.08), (hi[0], hi[1] - 0.08)]
    h.prism(prof, "x", -hw - 0.25, hw + 0.25, ROOF_TILE)
    h.quad_z(-hw - 0.25, hw + 0.25, top + 0.02, top + 0.14, 0.78, CREAM)     # fascia
    h.quad_z(-hw, hw, top, top + 0.25, -0.05, h.side)                       # gable wall face under the tiles
    return h


def house_f():
    """4.5 m, ground + 3, yellow: pharmacy with a glass shopfront and a green cross light box, projecting
    window frame, rail balcony, timber fins, solar water heater."""
    h = Far("FarHouseF", 4.5, YELLOW, CREAM, METAL, METAL, side=CURB)
    gh, fh = 4.4, 3.2
    top = gh + 3 * fh
    hw, xl, xr = h.hw, h.xl, h.xr
    ot = 2.85
    h.body(top + 0.6)
    h.quad_x(xl, -0.04, 0.16, 0.0, ot, h.side, (1, 0, 0))
    h.quad_x(xr, -0.04, 0.16, 0.0, ot, h.side, (-1, 0, 0))
    h.quad_z(xl, xr, ot, gh, 0.0, h.wall)
    h.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.35), CURB, "ft")
    h.pilasters(top + 0.6, gh)
    # glass shopfront: aluminium frame, kick plate, cross decal; the shutter rolled up
    h.quad_z(xl, xr, 0.0, ot, -0.03, GLASS)
    h.box((xl, 0.0, -0.03), (xr, 0.45, 0.03), METAL, "ft")
    h.frame(xl, xr, 0.45, ot - 0.5, mullions=3)
    for lo, hi in (((-1.3, 1.55), (-0.9, 1.67)), ((-1.16, 1.41), (-1.04, 1.81))):
        h.quad_z(lo[0], hi[0], lo[1], hi[1], 0.01, SIGN_GREEN)
    h.shutter(xl, xr, ot)
    h.sign_mount("SignNhaThuoc", ot + 0.34)
    # green cross light box on a steel arm: two crossed bars, green faces, white rims
    cx, cy, cz, a, t = hw - 0.2, gh + 1.6, 1.35, 0.57, 0.24
    for lo, hi in (((cx - 0.12, cy - a, cz - t), (cx + 0.12, cy + a, cz + t)),
                   ((cx - 0.12, cy - t, cz - a), (cx + 0.12, cy + t, cz + a))):
        h.box(lo, hi, SIGN_GREEN, "lr")
        h.box(lo, hi, WHITE, "fktu")
    h.box((cx - 0.04, cy - 0.05, -0.05), (cx + 0.04, cy + 0.05, cz - a), METAL, "flru")
    f = gh
    h.slab(f)
    h.window(f, fh, xl + 0.15, xr - 0.15, 0.5, 2.7, mullions=2)
    for x0, x1 in ((-hw + 0.08, -hw + 0.3), (hw - 0.3, hw - 0.08)):          # projecting box frame
        h.box((x0, f + 0.05, 0.1), (x1, f + 2.85, 0.75), CREAM, "flr")
    h.cslab(-hw + 0.08, hw - 0.08, f + 2.85, f + 3.0, 0.1, 0.75, CREAM, c=0.03)
    h.box((-hw + 0.3, f + 0.05, 0.1), (hw - 0.3, f + 0.45, 0.7), CREAM, "fu")
    f += fh
    h.door(f, fh)
    h.bslab(f, 1.0, CREAM)
    for x in (-hw + 0.15, 0.0, hw - 0.15):
        h.box((x - 0.03, f + 0.06, 0.88), (x + 0.03, f + 1.05, 0.94), METAL, "f" + ("l" if x < 0 else "r"))
    for y in (f + 0.35, f + 0.65, f + 1.0):
        h.box((-hw + 0.12, y, 0.89), (hw - 0.12, y + 0.05, 0.93), METAL, "fu")
    h.plant(-1.6, f + 0.06, 0.5, STOOL, True)
    h.ac_unit(1.3, f + 2.55, 0.14)
    f += fh
    h.slab(f)
    h.window(f, fh, -1.2, 1.2, 0.7, 2.5, mullions=2)
    for k in range(6):                                                      # timber sun fins
        x = -1.25 + 2.5 * k / 5
        h.box((x - 0.04, f + 0.55, 0.25), (x + 0.04, f + 2.75, 0.55), WOOD, "flru")
    # roof: low parapet, solar water heater on a frame
    h.slab(top)
    h.quad_z(xl, xr, top, top + 0.6, 0.1, h.wall)
    h.cslab(-hw - 0.04, hw + 0.04, top + 0.6, top + 0.7, -0.1, 0.22, CREAM, c=0.03)
    h.deck(top + 0.06)
    h.cyl("x", -1.2, 1.2, -1.0, top + 1.55, 0.3, 6, METAL, caps=(True, True))
    h.prism([(-0.9, top + 1.2), (-0.9, top + 1.3), (-2.0, top + 0.78), (-2.0, top + 0.68)], "x", -1.15, 1.15, GLASS)
    for x in (-1.0, 1.0):
        h.prism([(-0.8, top + 0.06), (-0.8, top + 1.3), (-1.95, top + 0.75), (-1.95, top + 0.06)], "x", x - 0.03,
                x + 0.03, METAL, caps=(x < 0, x > 0))
    return h


def house_g():
    """3.5 m, ground + 4, cream: narrow home over a small grocery; a balcony on every floor with pots, washing on a
    line, a bird cage, folding gate, roof tank."""
    h = Far("FarHouseG", 3.5, CREAM, TILE, WOOD, BLACK, side=CURB)
    gh, fh = 4.15, 2.95
    top = gh + 4 * fh
    hw, xl, xr = h.hw, h.xl, h.xr
    h.body(top + 0.8)
    ot, back = 2.7, -1.5
    h.shop_shell(gh, ot, back)
    h.quad_z(xl, xr, 0.0, ot, back, GLASS)
    h.pilasters(top, gh)
    h.quad_z(xl + 0.1, xr - 0.1, 0.12, 1.9, back + 0.45, WOOD)               # shelves
    for x, y, c in ((0.75, 0.12, TARP_BLUE), (0.75, 0.47, SIGN_YELLOW)):
        h.box((x - 0.2, y, -0.55), (x + 0.2, y + 0.35, -0.15), c, "flrt")    # stacked crates of drinks
    for k in range(5):                                                      # folding gate, half drawn across
        h.quad_z(xl + 0.05 + k * 0.3 - 0.018, xl + 0.05 + k * 0.3 + 0.018, 0.12, ot - 0.05, 0.03,
                 METAL if k % 2 else STAIN)
    for y in (0.15, ot - 0.1):                                              # rails 1 cm in front of the slats
        h.box((xl, y - 0.03, -0.03), (xl + 1.3, y + 0.03, 0.04), METAL, "f")
    h.shutter(xl, xr, ot, h=0.26)
    h.sign_mount("SignTapHoa", ot + 0.3, 0.85)
    f = gh                                                                  # 1: light rail, pots behind it
    h.door(f, fh, top=2.3)
    h.rail_balcony(f, 0.85, [(-1.3, 0.45, STOOL, True)], bars=4)
    f += fh                                                                 # 2: solid parapet, pots on its coping
    h.door(f, fh, top=2.3)
    h.solid_balcony(f, 0.8, posts=False)
    h.plant(-1.25, f + 1.08, 0.73, STOOL, True)
    y, z = f + 2.05, 0.5                                                    # washing on a line
    h.quad_z(-hw + 0.15, hw - 0.15, y - 0.006, y + 0.006, z, BLACK)
    for k, c in enumerate((TARP_BLUE, CREAM, SIGN_YELLOW, RED, WHITE)):
        x = -hw + 0.15 + (2 * hw - 0.3) * (k + 1) / 6
        w = 0.28 if k % 2 else 0.4
        h.quad_z(x - w / 2, x + w / 2, y - (0.6 if k % 2 else 0.4), y, z + 0.01, c)
    f += fh                                                                 # 3: rail again, bird cage
    h.door(f, fh, top=2.3)
    h.rail_balcony(f, 0.8, [(-1.3, 0.45, WOOD, True)], bars=4)
    h.quad_z(0.594, 0.606, f + 2.28, f + 2.8, 0.5, BLACK)
    h.cyl("y", f + 1.9, f + 2.28, 0.6, 0.5, 0.165, 5, STAIN, caps=(True, False))
    f += fh                                                                 # 4: window with a planter box
    h.slab(f)
    h.window(f, fh, -0.8, 0.8, 0.9, 2.3)
    h.box((-0.95, f + 0.62, 0.12), (0.95, f + 0.8, 0.45), WOOD, "flru")
    for x in (-0.45, 0.45):
        h.leaf((x, f + 0.95, 0.3), 0.24, (1.4, 0.9, 0.9), LEAF if x < 0 else LEAF_DARK)
    h.parapet(top, 0.8)
    h.cyl("y", top + 0.06, top + 1.3, 0.6, -1.2, 0.45, 6, SIGN_BLUE)        # stainless-look roof tank
    return h


def house_h():
    """5 m, ground + 1 + roof terrace, faded cream: French-colonial shophouse with round arches, yellow louvred
    shutters, layered cornice with dentils, tiled roof edge and a balustrade."""
    h = Far("FarHouseH", 5.0, CREAM, TILE, WOOD, BLACK, side=CURB)
    gh, fh = 4.6, 3.9
    top = gh + fh
    hw, xl, xr = h.hw, h.xl, h.xr
    h.body(top, [(-BODY, 0.0), (0.16, 0.0), (0.16, top), (-0.95, top), (-0.95, top + 1.0), (-BODY, top + 1.0)])
    h.pilasters(top, 0.0)
    for x0, x1 in ((-hw, xl), (xr, hw)):                                     # pilaster plinths and capital
        h.box((x0 - 0.05, 0, -0.05), (x1 + 0.05, 0.6, 0.22), TILE, "flrt")
        h.box((x0 - 0.05, top - 0.6, -0.05), (x1 + 0.05, top - 0.4, 0.24), TILE, "fu")
    # ground: three round arches, the middle one open to the shop, the outer two shuttered
    ys = 2.3
    arches = [(-2.0, -1.0), (-0.65, 0.65), (1.0, 2.0)]
    h.arch_wall(0.0, gh, [(a, b, 0.0, ys) for a, b in arches], depth=0.16)
    for a, b in arches:
        h.quad_z(a, b, ys - 0.03, ys + 0.03, 0.0, h.frame_c)                    # transom under the fanlight
        if a != -0.65:
            h.louvres(a + 0.04, b - 0.04, 0.05, ys - 0.03, -0.01, YELLOW, slats=3)
    h.box((-0.55, 0.0, -0.04), (0.55, 0.9, 0.06), WOOD, "ft")                  # low wooden counter
    h.sign_mount("SignTiemVang", 3.05)
    # first-floor cornice: two bands
    f = gh
    h.box((-hw - 0.1, f - 0.42, -0.05), (hw + 0.1, f - 0.25, 0.26), TILE, "fulr")
    h.cslab(-hw - 0.14, hw + 0.14, f - 0.25, f + 0.05, -0.05, 0.38, CREAM, c=0.04)
    # first floor: three tall arched French windows with Juliet rails; left shuttered, middle open, right half
    ys = f + 2.3
    wins = [(-2.0, -1.2), (-0.4, 0.4), (1.2, 2.0)]
    h.arch_wall(f + 0.05, top - 0.45, [(a, b, f + 0.15, ys) for a, b in wins], keystone=False)
    for a, b in wins:
        h.quad_z(a, b, ys - 0.03, ys + 0.03, -0.01, h.frame_c)
        h.box((a - 0.12, f + 0.08, -0.05), (b + 0.12, f + 0.15, 0.3), TILE, "fu")         # sill
        h.box((a - 0.06, f + 0.15, 0.06), (b + 0.06, f + 0.22, 0.34), h.iron, "fu")       # rail bottom bar
        for k in range(1, 3):
            x = a - 0.03 + (b - a + 0.06) * k / 3
            h.quad_z(x - 0.0125, x + 0.0125, f + 0.22, f + 0.98, 0.32, h.iron)
        h.box((a - 0.08, f + 0.98, 0.26), (b + 0.08, f + 1.05, 0.38), h.iron, "f")
    h.louvres(-1.96, -1.24, f + 1.0, ys - 0.03, 0.0, YELLOW)
    h.louvres(1.6, 1.96, f + 1.0, ys - 0.03, 0.0, YELLOW, leaves=1)
    for x0 in (-0.8, 0.4, 0.8):                                             # open leaves folded flat on the wall
        h.louvres(x0, x0 + 0.4, f + 0.2, ys - 0.03, 0.16, YELLOW, leaves=1, slats=1)
    for x, n in ((-1.75, 0.8), (-0.8, 1.1), (1.75, 0.9)):                   # faded paint: rain streaks
        y0 = top - 0.45
        h.poly([(x - 0.03, y0 - n, 0.125), (x + 0.03, y0 - n, 0.125), (x + 0.09, y0, 0.125), (x - 0.09, y0, 0.125)],
               STAIN, (0, 0, 1))
    # main cornice: band, dentils, two stepped bands, tiled roof edge
    h.box((-hw - 0.05, top - 0.45, -0.05), (hw + 0.05, top - 0.3, 0.22), TILE, "fulr")
    for k in range(9):
        x = -hw + 0.2 + (2 * hw - 0.4) * k / 8
        h.box((x - 0.07, top - 0.3, 0.1), (x + 0.07, top - 0.18, 0.3), CREAM, "f")
    h.cslab(-hw - 0.1, hw + 0.1, top - 0.18, top - 0.02, -0.05, 0.38, CREAM, c=0.03)
    h.cslab(-hw - 0.16, hw + 0.16, top - 0.02, top + 0.12, -0.05, 0.5, TILE, c=0.03)
    prof, courses, hi, lo = [], 2, (-0.75, top + 0.75), (0.62, top + 0.14)
    for c in range(courses):
        za, ya = hi[0] + (lo[0] - hi[0]) * c / courses, hi[1] + (lo[1] - hi[1]) * c / courses
        zb, yb = hi[0] + (lo[0] - hi[0]) * (c + 1) / courses, hi[1] + (lo[1] - hi[1]) * (c + 1) / courses
        prof += [(za, ya + 0.05), (zb, yb + 0.1)]
    prof += [(lo[0], lo[1] - 0.08), (hi[0], hi[1] - 0.08)]
    h.prism(prof, "x", -hw - 0.16, hw + 0.16, ROOF_TILE)
    h.box((-hw - 0.16, top + 0.72, -0.85), (hw + 0.16, top + 0.85, -0.65), ROOF_TILE, "flr")    # ridge
    # roof terrace: balustrade behind the tiles (pillars, balusters, rail) and the deck
    yb = top + 0.85
    for x in (-hw + 0.15, 0.0, hw - 0.15):
        h.box((x - 0.13, yb, -0.98), (x + 0.13, yb + 0.62, -0.72), h.wall, "f" if x == 0 else "flr")
    for k in range(10):
        x = -hw + 0.4 + (2 * hw - 0.8) * k / 9
        if abs(x) > 0.25:
            h.quad_z(x - 0.04, x + 0.04, yb, yb + 0.62, -0.81, h.wall)
    h.box((-hw - 0.03, yb + 0.62, -1.0), (hw + 0.03, yb + 0.72, -0.7), TILE, "fulr")
    h.deck(top + 0.06, -0.95)
    return h


HOUSES = [house_a, house_b, house_c, house_d, house_e, house_f, house_g, house_h]


# ---------------------------------------------------------------------------------------------------- export, preview

def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def width(obj):
    xs = [v.co.x for v in obj.data.vertices]
    return max(xs) - min(xs)


def preview(objs, out_dir, mounts):
    """Preview only (after export and save): palette material, sun, ground, the game's sign boards; the far row from
    across the road, and each TubeHouse (imported from its FBX) beside its FarHouse."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    tubes = []
    for o in objs:
        bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_DIR, o.name.replace("Far", "Tube") + ".fbx"))
        tube = bpy.context.selected_objects[0]
        bpy.context.view_layer.objects.active = tube
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        tube.data.materials.clear()
        tubes.append(tube)
    for o in objs + tubes:
        o.data.materials.append(mat)
    sys.path.insert(0, os.path.join(ROOT, "RawAssets", "Street"))
    import build_signs
    atlas = bpy.data.materials.new("SignAtlasPreview")
    atlas.use_nodes = True
    atex = atlas.node_tree.nodes.new("ShaderNodeTexImage")
    atex.image = bpy.data.images.load(build_signs.ATLAS)
    atlas.node_tree.links.new(atex.outputs["Color"], atlas.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    cells = {s[0]: (s[5], s[6]) for s in build_signs.SIGNS}
    for o, tube in zip(objs, tubes):
        if o.name in mounts:
            name, pos, scale = mounts[o.name]
            for parent in (o, tube):
                sign = build_signs.board(name, *cells[name], mat, atlas)
                # the board is built for Blender's handedness: mirror it so the flipped shot reads like Unity
                sign.location, sign.scale, sign.parent = to_blender(pos), (-scale, scale, scale), parent
    ground = bpy.data.objects.new("Ground", bpy.data.meshes.new("Ground"))
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=80)
    bm.to_mesh(ground.data)
    bm.free()
    scene.collection.objects.link(ground)
    gmat = bpy.data.materials.new("GroundPreview")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.35, 0.37, 1)
    ground.data.materials.append(gmat)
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
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = bpy.data.objects.new("Target", None)
    scene.collection.objects.link(target)
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"

    def shot(path, eye, look):
        cam.location = to_blender(eye)
        target.location = to_blender(look)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        # to_blender() mirrors (Unity's FBX import mirrors back), so flip the shot to show what Unity shows
        img = bpy.data.images.load(path)
        w, hgt = img.size
        px = numpy.empty(w * hgt * 4, dtype=numpy.float32)
        img.pixels.foreach_get(px)
        img.pixels.foreach_set(px.reshape(hgt, w, 4)[:, ::-1].ravel())
        img.save()
        bpy.data.images.remove(img)

    def show(shown):
        for o in objs + tubes:
            o.hide_render = o not in shown
            for child in o.children:
                child.hide_render = o.hide_render

    def place(o, x):                        # x in Unity metres
        o.location.x = -x

    # the far row from across the road: eye 1.6 m, 12 m out, looking up the row at an angle
    show(objs)
    x = 0.0
    for o in objs:
        w = width(o)
        place(o, x + w / 2)
        x += w
    cam.data.lens = 16
    scene.render.resolution_x, scene.render.resolution_y = 2000, 1000
    shot(os.path.join(out_dir, "farhouses_row.png"), (x * 0.3, 1.6, 12.0), (x * 0.68, 6.5, 0.0))
    shot(os.path.join(out_dir, "farhouses_row_front.png"), (x * 0.5, 1.6, 15.0), (x * 0.5, 7.0, 0.0))
    # each tube house (left) beside its far house (right), same camera; stitched into compare.png
    cam.data.lens = 22
    scene.render.resolution_x, scene.render.resolution_y = 900, 900
    tiles = []
    for o, tube in zip(objs, tubes):
        show((o, tube))
        w = width(o)
        place(tube, -w / 2 - 0.5)
        place(o, w / 2 + 0.5)
        path = os.path.join(out_dir, "cmp_" + o.name[-1] + ".png")
        shot(path, (2.5, 1.6, 13.0), (0.0, 7.0, 0.0))
        img = bpy.data.images.load(path)
        px = numpy.empty(900 * 900 * 4, dtype=numpy.float32)
        img.pixels.foreach_get(px)
        tiles.append(px.reshape(900, 900, 4))
        bpy.data.images.remove(img)
    rows = [numpy.concatenate(tiles[r * 4:r * 4 + 4], axis=1) for r in (1, 0)]   # pixel rows run bottom-up
    sheet = numpy.concatenate(rows, axis=0)
    out = bpy.data.images.new("compare", sheet.shape[1], sheet.shape[0], alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(out_dir, "compare.png")
    out.file_format = "PNG"
    out.save()


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report, mounts = [], [], {}
    for make in HOUSES:
        house = make()
        obj = house.build()
        tris = len(obj.data.polygons)
        report.append(f"{obj.name}: {tris} tris, {2 * house.hw:.2f} m wide ({width(obj):.2f} m with overhangs)")
        if hasattr(house, "sign"):
            mounts[obj.name] = house.sign
        assert all(len(p.vertices) == 3 for p in obj.data.polygons)
        uvs = obj.data.uv_layers["UVMap"].data
        assert all(uv.uv.x > 0.001 for uv in uvs), "face left at UV 0,0"
        export(obj)
        objs.append(obj)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("FARHOUSES\n" + "\n".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1], mounts)
    over = [o.name for o in objs if len(o.data.polygons) > MAX_TRIS]
    assert not over, f"over {MAX_TRIS} tris: {over}"


main()
