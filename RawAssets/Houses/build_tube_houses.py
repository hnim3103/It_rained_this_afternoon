"""Builds four Saigon tube houses (nha ong), TubeHouseA..D, and exports one FBX per house.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Houses/build_tube_houses.py [-- --preview <png dir>]

Writes RawAssets/Houses/TubeHouses.blend and Assets/Art/Models/Houses/<Name>.fbx. Same conventions as
RawAssets/Street/build_street_kit.py: coordinates below are Unity's (metres, Y up) converted by to_blender(); no
materials are exported, every face's UVs point at one swatch of Assets/Art/Textures/Palette.png (tracked per face in
the "col" int layer, so bevels and other ops never leave a face at UV 0,0). Pivot: bottom centre of the facade, the
facade faces Unity +Z and the body runs back to z = -10. With --preview, renders each house and the row to PNGs.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Houses")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Houses", "TubeHouses.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, YELLOW, MINT, PINK, BLUEGREY, STAIN, GLASS, METAL = range(8)
RED, SIGN_YELLOW, SIGN_BLUE, SIGN_GREEN, TARP_BLUE, TARP_ORANGE, STOOL, WOOD = range(8, 16)
CURB, TILE, LEAF, LEAF_DARK, BLACK, ROOF_TILE = 19, 20, 21, 22, 23, 27
DEPTH = 10.0
AXES = {"x": (2, 1), "y": (0, 2), "z": (0, 1)}   # profile (u, v) axes for each extrusion axis


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


class Mesh:
    """One house: closed shells in a single bmesh, each face tagged with a palette index."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("col")

    def _tag(self, faces, colour):
        for f in faces:
            f[self.col] = colour

    def _orient(self, faces, closed=True):
        """Points normals outward per shell: recalc for closed shells, away from the centroid for open ones."""
        if closed:
            bmesh.ops.recalc_face_normals(self.bm, faces=faces)
            return
        verts = {v for f in faces for v in f.verts}
        centre = sum((v.co for v in verts), Vector()) / len(verts)
        for f in faces:
            f.normal_update()
        flip = [f for f in faces if f.normal.dot(f.calc_center_median() - centre) < 0]
        bmesh.ops.reverse_faces(self.bm, faces=flip)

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
        """Extrudes a 2D profile (in the AXES[axis] plane, Unity coordinates) from a0 to a1 along axis."""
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

    def bar(self, axis, a0, a1, u, v, size, colour):
        """A thin open square tube along axis (its ends hide inside rails or slabs)."""
        s = size / 2.0
        self.extrude([(u - s, v - s), (u + s, v - s), (u + s, v + s), (u - s, v + s)], axis, a0, a1, colour,
                     caps=False)

    def cylinder(self, axis, a0, a1, u, v, radius, sides, colour, bevel=0.0):
        profile = [(u + radius * math.cos(2 * math.pi * t / sides + math.pi / sides),
                    v + radius * math.sin(2 * math.pi * t / sides + math.pi / sides)) for t in range(sides)]
        self.extrude(profile, axis, a0, a1, colour, bevel)

    def blob(self, centre, radius, scale, colour):
        sx, sy, sz = scale
        mat = Matrix.Translation(Vector(to_blender(centre))) @ Matrix.Diagonal((sx, sz, sy, 1.0))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=1, radius=radius, matrix=mat)
        self._tag({f for v in res["verts"] for f in v.link_faces}, colour)

    def build(self):
        bm = self.bm
        bm.normal_update()
        # cull faces nobody sees: backs pressed against the facade, bottoms on the ground
        hidden = [f for f in bm.faces if (f.normal.y > 0.99 and -0.05 <= f.calc_center_median().y <= 0.06)
                  or (f.normal.z < -0.99 and abs(f.calc_center_median().z) < 0.001)]
        bmesh.ops.delete(bm, geom=hidden, context="FACES_ONLY")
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


# ---------------------------------------------------------------------------------------------------- facade parts

class House(Mesh):
    def __init__(self, name, width, wall, trim, frame, iron, side=None):
        super().__init__(name)
        self.side = wall if side is None else side                # exposed side walls: paint or raw plaster
        self.hw = width / 2.0
        self.xl, self.xr = -self.hw + 0.28, self.hw - 0.28      # inner edges of the side pilasters
        self.wall, self.trim, self.frame, self.iron = wall, trim, frame, iron

    # --- ground floor: open shop with a half-lowered roll-up shutter and a sign board
    def ground_floor(self, gh, sign, goods):
        hw, xl, xr = self.hw, self.xl, self.xr
        back = -1.6
        ot = gh - 1.15                                               # top of the shop opening
        self.box((xl, 0, -DEPTH + 0.2), (xr, gh, back), GLASS)       # dark interior
        self.box((-hw, 0, -DEPTH), (xl, gh, 0), self.side)          # party walls
        self.box((xr, 0, -DEPTH), (hw, gh, 0), self.side)
        self.box((xl, ot, back), (xr, gh, 0), self.wall)             # lintel / shop ceiling
        self.box((xl, 0, back), (xr, 0.12, 0.05), TILE)              # shop floor
        self.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.35), CURB)  # front step
        # shelves and goods against the back wall
        self.box((xl + 0.1, 0.12, back), (xr - 0.1, 1.9, back + 0.45), WOOD)
        for t, c in enumerate(goods):
            x0 = xl + 0.25 + t * 0.75
            self.box((x0, 0.9 + 0.5 * (t % 2), back + 0.05), (x0 + 0.55, 1.3 + 0.5 * (t % 2), back + 0.5), c)
        # roll-up shutter: housing box and a corrugated half-lowered curtain
        self.box((xl - 0.05, ot, -0.15), (xr + 0.05, ot + 0.42, 0.22), METAL, 0.04)
        prof, y, step = [], ot, 0.15
        while y > ot - 0.85:
            prof += [(-0.02, y), (0.04, y - step * 0.5)]
            y -= step
        prof += [(-0.02, y), (-0.08, y), (-0.08, ot)]
        self.extrude(prof[::-1], "x", xl, xr, METAL, caps=False)
        self.box((xl, y - 0.06, -0.06), (xr, y + 0.02, 0.06), STAIN)  # bottom bar
        self.box((xr - 0.02, 1.9, 0.16), (xr + 0.22, 2.08, 0.18), SIGN_BLUE)   # house-number plate
        # sign board: dark frame, coloured face
        sy0, sy1 = ot + 0.45, gh + 0.05
        self.box((-hw + 0.05, sy0, 0.1), (hw - 0.05, sy1, 0.3), BLACK, 0.03)
        self.box((-hw + 0.15, sy0 + 0.08, 0.3), (hw - 0.15, sy1 - 0.08, 0.34), sign)
        self.box((-hw + 0.3, sy0 + 0.22, 0.34), (hw - 0.3, sy0 + 0.3, 0.35), CREAM)  # stripe where text would go

    def pilasters(self, top):
        for x0, x1 in ((-self.hw, self.xl), (self.xr, self.hw)):
            self.box((x0, 0, -0.05), (x1, top, 0.16), self.wall, 0.03)

    def slab(self, f, depth=0.32):
        self.box((-self.hw - 0.06, f - 0.2, -0.05), (self.hw + 0.06, f + 0.04, depth), self.trim, 0.03)

    def quad(self, pts, colour, normal):
        """One face from Unity-space points, wound so it faces the Unity direction normal."""
        face = self.bm.faces.new([self.bm.verts.new(to_blender(p)) for p in pts])
        face.normal_update()
        if face.normal.dot(Vector(to_blender(normal))) < 0:
            face.normal_flip()
        face[self.col] = colour
        return face

    def infill(self, f, h, openings, z=0.12, depth=0.14):
        """Wall between the pilasters, proud of the body by z, with each opening (x0, x1, y0, y1) inset into it:
        a mitred front ring, four reveals and a recessed dark pane (18 tris per opening)."""
        cuts = [self.xl] + [(a[1] + b[0]) / 2 for a, b in zip(openings, openings[1:])] + [self.xr]
        y0, y1, zb = f, f + h, z - depth
        for (px0, px1), (ox0, ox1, oy0, oy1) in zip(zip(cuts, cuts[1:]), openings):
            outer = [(px0, y0, z), (px1, y0, z), (px1, y1, z), (px0, y1, z)]
            inner = [(ox0, oy0, z), (ox1, oy0, z), (ox1, oy1, z), (ox0, oy1, z)]
            back = [(x, y, zb) for x, y, _ in inner]
            for t in range(4):
                u = (t + 1) % 4
                if outer[t][1] == outer[u][1] == inner[t][1]:   # opening sits on the floor: no sill strip
                    continue
                self.quad((outer[t], outer[u], inner[u], inner[t]), self.wall, (0, 0, 1))
            for t, n in enumerate(((0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0))):
                u = (t + 1) % 4
                self.quad((inner[t], inner[u], back[u], back[t]), self.wall, n)
            self.quad(back, GLASS, (0, 0, 1))

    def frame_bars(self, x0, x1, y0, y1, mullions=1, transom=None):
        t, c = 0.07, self.frame
        self.box((x0, y0, -0.02), (x0 + t, y1, 0.06), c)
        self.box((x1 - t, y0, -0.02), (x1, y1, 0.06), c)
        self.box((x0 + t, y1 - t, -0.02), (x1 - t, y1, 0.06), c)
        self.box((x0 + t, y0, -0.02), (x1 - t, y0 + t, 0.06), c)
        for m in range(1, mullions + 1):
            x = x0 + (x1 - x0) * m / (mullions + 1)
            self.strip("y", y0 + t, y1 - t, x, 0.03, 0.06, c)
        if transom:
            self.strip("x", x0 + t, x1 - t, 0.03, transom, 0.06, c)

    def window(self, f, h, x0, x1, sill, top, grille=False, awning=None, mullions=1):
        self.infill(f, h, [(x0, x1, f + sill, f + top)])
        self.window_parts(f, x0, x1, sill, top, grille, awning, mullions)

    def window_parts(self, f, x0, x1, sill, top, grille, awning, mullions):
        y0, y1 = f + sill, f + top
        self.frame_bars(x0, x1, y0, y1, mullions)
        self.box((x0 - 0.1, y0 - 0.1, -0.05), (x1 + 0.1, y0, 0.24), self.trim, 0.02)   # sill
        self.box((x0 - 0.1, y1, 0.12), (x1 + 0.1, y1 + 0.1, 0.18), self.trim)          # lintel band
        if grille:
            n = max(3, int((x1 - x0) / 0.22))
            for b in range(1, n):
                self.strip("y", y0, y1, x0 + (x1 - x0) * b / n, 0.2, 0.03, self.iron)
            for y in (y0 + 0.05, y0 + (y1 - y0) * 0.5, y1 - 0.05):
                self.strip("x", x0, x1, 0.21, y, 0.045, self.iron)
        if awning is not None:
            self.awning(x0 - 0.2, x1 + 0.2, y1 + 0.55, awning)

    def awning(self, x0, x1, y, colour, out=0.7, drop=0.35, courses=4):
        """Small tiled awning sloping down from the wall: stepped tile courses plus two iron brackets."""
        prof = []
        for c in range(courses):
            z = 0.1 + out * c / courses
            yy = y - drop * c / courses
            prof += [(z, yy), (z + out / courses, yy - drop / courses + 0.05)]
        z_end, y_end = 0.1 + out, y - drop
        prof += [(z_end, y_end - 0.04), (0.1, y - 0.07)]
        self.extrude(prof[::-1], "x", x0, x1, colour)
        self.extrude([(0.1, y_end - 0.04 - 0.02), (0.1 + out, y_end - 0.04 - 0.02), (0.1 + out, y_end - 0.08),
                      (0.1, y_end - 0.08)], "x", x0, x1, self.trim)                  # fascia under the edge
        for x in (x0 + 0.15, x1 - 0.15):
            self.extrude([(0.1, y - 0.6), (0.1, y - 0.1), (0.1 + out - 0.1, y_end - 0.05)], "x", x - 0.02,
                         x + 0.02, self.iron)

    def door_opening(self, f, h, top=2.45):
        """Full-width balcony door, glazed in folding leaves."""
        x0, x1 = self.xl + 0.18, self.xr - 0.18
        self.infill(f, h, [(x0, x1, f, f + top)])
        self.frame_bars(x0, x1, f, f + top, mullions=3, transom=f + top - 0.5)
        self.box((x0 - 0.1, f + top, 0.12), (x1 + 0.1, f + top + 0.1, 0.18), self.trim)

    def balcony(self, f, depth, kind, plants=()):
        hw = self.hw
        self.box((-hw + 0.04, f - 0.18, 0.0), (hw - 0.04, f + 0.06, depth), self.trim, 0.03)   # slab
        self.box((-hw + 0.1, f - 0.26, 0.0), (hw - 0.1, f - 0.18, depth - 0.08), self.wall)   # soffit step
        x0, x1, zf, top = -hw + 0.1, hw - 0.1, depth - 0.07, f + 1.05
        if kind == "solid":
            self.box((x0, f + 0.06, zf - 0.05), (x1, top - 0.05, zf + 0.05), self.wall)
            for x in (x0, x1 - 0.1):
                self.box((x, f + 0.06, 0.0), (x + 0.1, top - 0.05, zf - 0.05), self.wall)
            self.box((x0 - 0.03, top - 0.05, zf - 0.09), (x1 + 0.03, top + 0.03, zf + 0.09), self.trim, 0.02)
            # metal rail on posts above the parapet
            for x in (x0 + 0.1, 0.0, x1 - 0.1):
                self.strip("y", top, top + 0.35, x, zf, 0.04, self.iron)
            self.box((x0 + 0.05, top + 0.35, zf - 0.03), (x1 - 0.05, top + 0.4, zf + 0.03), self.iron)
        else:   # wrought-iron grille
            s = 0.05
            for x in (x0 + s / 2, x1 - s / 2):
                self.box((x - s, f + 0.06, zf - s), (x + s, top + 0.06, zf + s), self.iron)      # corner posts
                self.box((x - 0.025, top - 0.03, 0.0), (x + 0.025, top + 0.03, zf), self.iron)  # side top rail
                self.strip("z", 0.0, zf, x, f + 0.17, 0.05, self.iron, facing="x")               # side bottom rail
                for z in (zf * 0.33, zf * 0.66):
                    self.strip("y", f + 0.17, top, x, z, 0.03, self.iron, facing="x")
            self.box((x0, top - 0.03, zf - 0.04), (x1, top + 0.04, zf + 0.04), self.iron)        # handrail
            self.strip("x", x0, x1, zf, f + 0.17, 0.05, self.iron)
            self.strip("x", x0, x1, zf, f + 0.74, 0.04, self.iron)                               # pattern band
            n = int((x1 - x0) / 0.19)
            for b in range(1, n):
                x = x0 + (x1 - x0) * b / n
                self.strip("y", f + 0.17, top, x, zf, 0.03, self.iron)
            for b in range(2, n - 1, 4):   # diamonds in the band
                x = x0 + (x1 - x0) * (b + 0.5) / n
                for z, nz in ((zf + 0.01, 1), (zf - 0.01, -1)):     # flat diamond plate, front and back
                    self.quad([(x, f + 0.6, z), (x + 0.09, f + 0.74, z), (x, f + 0.88, z), (x - 0.09, f + 0.74, z)],
                              self.iron, (0, 0, nz))
        for x, z, c, big in plants:
            self.plant(x, f + 0.06, z, c, big)

    def plant(self, x, y, z, pot, big):
        h, r = (0.4, 0.34) if big else (0.28, 0.24)
        self.cylinder("y", y, y + h, x, z, 0.17 if big else 0.13, 5, pot)
        self.blob((x, y + h + r * 0.75, z), r, (1.0, 1.25 if big else 1.0, 1.0), LEAF if big else LEAF_DARK)

    def ac_unit(self, x, y, z=0.12):
        """Split AC outdoor unit on two brackets, fan grille facing the street."""
        self.box((x - 0.4, y, z + 0.02), (x + 0.4, y + 0.55, z + 0.32), CREAM, 0.025)
        self.cylinder("z", z + 0.32, z + 0.335, x - 0.1, y + 0.275, 0.21, 8, STAIN)
        self.box((x + 0.18, y + 0.08, z + 0.32), (x + 0.34, y + 0.47, z + 0.33), STAIN)
        for xx in (x - 0.3, x + 0.3):                                     # L brackets
            self.strip("z", z, z + 0.38, xx, y - 0.02, 0.04, METAL, facing="x")
            self.strip("y", y - 0.3, y, xx, z + 0.03, 0.04, METAL, facing="x")

    # --- roofs
    def parapet(self, top, height, pediment=0.0):
        hw = self.hw
        prof = [(-hw, top), (hw, top), (hw, top + height)]
        if pediment:
            prof += [(hw * 0.45, top + height), (hw * 0.45, top + height + pediment * 0.5),
                     (hw * 0.25, top + height + pediment * 0.5), (hw * 0.25, top + height + pediment),
                     (-hw * 0.25, top + height + pediment), (-hw * 0.25, top + height + pediment * 0.5),
                     (-hw * 0.45, top + height + pediment * 0.5), (-hw * 0.45, top + height)]
        prof += [(-hw, top + height)]
        self.extrude(prof, "z", -0.05, 0.16, self.wall)
        self.box((-hw - 0.06, top + height, -0.1), (hw + 0.06, top + height + 0.1, 0.24), self.trim, 0.03)  # coping
        if pediment:
            self.box((-hw * 0.25 - 0.05, top + height + pediment, -0.1),
                     (hw * 0.25 + 0.05, top + height + pediment + 0.1, 0.22), self.trim, 0.02)
            self.box((-hw * 0.18, top + height + 0.1, 0.16), (hw * 0.18, top + height + pediment - 0.1, 0.19),
                     self.trim)                                                             # name plaque
        for x0, x1 in ((-hw, -hw + 0.15), (hw - 0.15, hw)):
            self.box((x0, top, -DEPTH), (x1, top + height, -0.05), self.side)
        self.box((-hw + 0.15, top, -DEPTH), (hw - 0.15, top + height, -DEPTH + 0.15), self.wall)
        self.box((-hw + 0.15, top, -DEPTH + 0.15), (hw - 0.15, top + 0.06, -0.05), STAIN)    # roof deck

    def tank_vertical(self, x, top, z):
        y = top + 0.06
        for dx, dz in ((-0.4, -0.4), (0.4, -0.4), (-0.4, 0.4), (0.4, 0.4)):
            self.bar("y", y, y + 1.3, x + dx, z + dz, 0.08, METAL)
        y += 0.6
        self.box((x - 0.5, y + 0.7, z - 0.5), (x + 0.5, y + 0.78, z + 0.5), METAL)
        self.cylinder("y", y + 0.78, y + 1.95, x, z, 0.5, 10, METAL)
        self.cylinder("y", y + 1.95, y + 2.08, x, z, 0.18, 8, METAL)

    def tank_horizontal(self, x, top, z, colour):
        y = top + 0.06
        for dx in (-0.55, 0.55):
            self.extrude([(z - 0.45, y), (z + 0.45, y), (z + 0.45, y + 0.45), (z + 0.25, y + 0.3),
                          (z - 0.25, y + 0.3), (z - 0.45, y + 0.45)], "x", x + dx - 0.05, x + dx + 0.05, METAL)
        self.cylinder("x", x - 0.85, x + 0.85, z, y + 0.75, 0.48, 10, colour)
        self.cylinder("y", y + 1.2, y + 1.32, x, z, 0.14, 8, colour)

    def stair_hut(self, top, z0, z1, x0, x1, h=2.4):
        self.box((x0, top, z0), (x1, top + h, z1), self.wall)
        self.box((x0 - 0.12, top + h, z0 - 0.12), (x1 + 0.12, top + h + 0.12, z1 + 0.12), self.trim)
        xm = (x0 + x1) / 2
        self.box((xm - 0.4, top + 0.06, z1 - 0.01), (xm + 0.4, top + 2.0, z1 + 0.02), WOOD)


# ------------------------------------------------------------------------------------------------------------ houses

def house_a():
    """4 m, ground + 3, yellow: iron balcony, tiled-awning window with AC, solid balcony, parapet + tank."""
    h = House("TubeHouseA", 4.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.6, 3.2
    top = gh + 3 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, RED, [SIGN_BLUE, TARP_ORANGE, SIGN_GREEN, RED])
    h.pilasters(top)
    f = gh
    h.slab(f)
    h.door_opening(f, fh)
    h.balcony(f, 1.0, "iron", [(-1.35, 0.55, STOOL, True), (1.3, 0.5, WOOD, False)])
    f += fh
    h.slab(f)
    h.window(f, fh, -0.95, 0.95, 0.9, 2.35, grille=True, awning=ROOF_TILE)
    f += fh
    h.slab(f)
    h.door_opening(f, fh)
    h.balcony(f, 0.85, "solid", [(-1.2, 0.4, STOOL, False)])
    h.ac_unit(1.1, f + 2.55, 0.14)
    h.parapet(top, 1.0, pediment=0.7)
    h.tank_vertical(-0.9, top, -2.6)
    h.stair_hut(top, -7.5, -5.0, -0.4, 1.85)
    return h


def house_b():
    """4 m, ground + 4, mint: tall and slim, alternating windows and balconies, tin lean-to roof."""
    h = House("TubeHouseB", 4.0, MINT, CREAM, METAL, METAL, side=CURB)
    gh, fh = 3.8, 3.1
    top = gh + 4 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, SIGN_BLUE, [SIGN_YELLOW, RED, TARP_BLUE, SIGN_GREEN])
    h.pilasters(top + 0.9)
    f = gh
    h.slab(f)
    h.window(f, fh, -1.2, 1.2, 0.8, 2.4, grille=True, mullions=2)
    f += fh
    h.slab(f)
    h.door_opening(f, fh)
    h.balcony(f, 0.8, "solid")
    h.ac_unit(-1.05, f + 1.3, 0.85)
    f += fh
    h.slab(f)
    h.door_opening(f, fh)
    h.balcony(f, 0.9, "iron", [(-1.3, 0.5, STOOL, True), (-0.75, 0.55, WOOD, False), (1.3, 0.5, STOOL, False)])
    f += fh
    h.slab(f)
    h.window(f, fh, -0.8, 0.8, 0.9, 2.3, awning=TARP_BLUE)
    # roof terrace: low parapet and a blue tin lean-to over the back
    hw = h.hw
    h.box((-hw - 0.06, top - 0.2, -0.05), (hw + 0.06, top + 0.04, 0.32), CREAM, 0.03)
    h.box((h.xl, top, -0.05), (h.xr, top + 0.9, 0.1), MINT)
    h.box((-hw - 0.04, top + 0.9, -0.1), (hw + 0.04, top + 1.0, 0.22), CREAM, 0.02)
    h.box((-hw + 0.15, top, -DEPTH + 0.15), (hw - 0.15, top + 0.06, -0.05), STAIN)
    for x0, x1 in ((-hw, -hw + 0.15), (hw - 0.15, hw)):
        h.box((x0, top, -DEPTH), (x1, top + 0.9, -0.05), h.side)
    zf, zb, yf, yb = -1.6, -DEPTH, top + 2.4, top + 3.3
    for x in (-hw + 0.12, hw - 0.12):
        h.box((x - 0.06, top, zf - 0.06), (x + 0.06, yf, zf + 0.06), METAL)
    h.box((-hw - 0.05, yf - 0.1, zf - 0.06), (hw + 0.05, yf, zf + 0.06), METAL)
    h.extrude([(zf - 0.2, yf - 0.02), (zb, yb - 0.02), (zb, yb + 0.04), (zf - 0.2, yf + 0.04)], "x",
              -hw - 0.15, hw + 0.15, TARP_BLUE)
    n = 6
    for r in range(n + 1):
        x = -hw - 0.1 + (2 * hw + 0.2) * r / n
        h.extrude([(zf - 0.2, yf + 0.04), (zb, yb + 0.04), (zb, yb + 0.1), (zf - 0.2, yf + 0.1)], "x",
                  x - 0.03, x + 0.03, TARP_BLUE, caps=False)
    return h


def house_c():
    """5 m, ground + 2, pink: deep full-width iron balcony, twin awning windows, front tiled gable."""
    h = House("TubeHouseC", 5.0, PINK, CREAM, WOOD, BLACK)
    gh, fh = 3.4, 3.4
    top = gh + 2 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, SIGN_GREEN, [RED, SIGN_YELLOW, TARP_BLUE, TARP_ORANGE, RED])
    h.pilasters(top)
    f = gh
    h.slab(f)
    h.door_opening(f, fh, top=2.6)
    h.balcony(f, 1.25, "iron", [(-1.9, 0.6, STOOL, True), (-1.35, 0.7, WOOD, False), (1.9, 0.6, STOOL, True),
                                (0.4, 0.75, WOOD, False)])
    f += fh
    h.slab(f)
    wins = [(-1.75, -0.45), (0.45, 1.75)]
    h.infill(f, fh, [(a, b, f + 0.9, f + 2.4) for a, b in wins])
    for a, b in wins:
        h.window_parts(f, a, b, 0.9, 2.4, grille=(a > 0), awning=RED, mullions=1)
    h.ac_unit(0.0, f + 1.0, 0.14)
    # front-facing tiled gable roof (stepped tile courses on both slopes)
    hw, ridge = h.hw, 2.0
    h.box((-hw - 0.06, top - 0.2, -0.05), (hw + 0.06, top + 0.04, 0.32), CREAM, 0.03)
    h.extrude([(-hw, top), (hw, top), (0, top + ridge)], "z", -DEPTH, 0.0, h.wall)
    h.cylinder("z", 0.0, 0.04, 0.0, top + 0.75, 0.32, 8, CREAM)
    h.cylinder("z", 0.04, 0.06, 0.0, top + 0.75, 0.22, 8, GLASS)
    ov, courses = 0.45, 5
    for side in (-1, 1):
        prof = []
        x_eave, y_eave = side * (hw + ov), top - ov * ridge / hw
        for c in range(courses):
            t0, t1 = c / courses, (c + 1) / courses
            xa, ya = x_eave * (1 - t0), y_eave + (top + ridge - y_eave) * t0
            xb, yb = x_eave * (1 - t1), y_eave + (top + ridge - y_eave) * t1
            prof += [(xa, ya + 0.06), (xb, yb + 0.14)]
        prof += [(0, top + ridge + 0.14), (0, top + ridge + 0.02), (x_eave, y_eave - 0.04)]
        if side > 0:
            prof = prof[::-1]
        h.extrude(prof, "z", -DEPTH - 0.2, 0.45, ROOF_TILE)
        h.extrude([(x_eave, y_eave - 0.04), (x_eave, y_eave - 0.18), (x_eave - side * 0.08, y_eave - 0.18),
                   (x_eave - side * 0.08, y_eave - 0.04)], "z", -DEPTH - 0.2, 0.45, CREAM)  # gutter board
    h.box((-0.12, top + ridge + 0.05, -DEPTH - 0.2), (0.12, top + ridge + 0.25, 0.5), RED)   # ridge cap
    h.extrude([(-hw - ov, top - ov * ridge / hw - 0.04), (0, top + ridge + 0.02), (hw + ov, top - ov * ridge / hw - 0.04),
               (hw + ov - 0.15, top - ov * ridge / hw - 0.04), (0, top + ridge - 0.15),
               (-hw - ov + 0.15, top - ov * ridge / hw - 0.04)], "z", 0.45, 0.55, CREAM)            # bargeboard
    return h


def house_d():
    """3.5 m, ground + 3, blue-grey: narrowest; grilled windows, AC, small balcony, horizontal tank."""
    h = House("TubeHouseD", 3.5, BLUEGREY, CREAM, METAL, BLACK, side=CURB)
    gh, fh = 3.5, 3.0
    top = gh + 3 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, SIGN_YELLOW, [SIGN_BLUE, RED, SIGN_GREEN])
    h.pilasters(top)
    f = gh
    h.slab(f)
    h.window(f, fh, -0.75, 0.75, 0.8, 2.3, grille=True)
    f += fh
    h.slab(f)
    h.door_opening(f, fh, top=2.3)
    h.balcony(f, 0.7, "iron", [(-1.15, 0.4, STOOL, True), (1.15, 0.4, WOOD, False)])
    f += fh
    h.slab(f)
    h.window(f, fh, -0.65, 0.65, 0.9, 2.2, grille=True, awning=TARP_ORANGE)
    h.ac_unit(1.06, f + 1.0, 0.14)
    h.parapet(top, 0.9)
    h.tank_horizontal(0.0, top, -2.4, METAL)
    h.box((-h.hw + 0.15, top + 0.06, -9.5), (h.hw - 0.15, top + 2.3, -6.5), METAL)   # tin shed
    h.extrude([(-6.3, top + 2.3), (-9.7, top + 2.6), (-9.7, top + 2.68), (-6.3, top + 2.38)], "x",
              -h.hw - 0.05, h.hw + 0.05, TARP_BLUE)
    return h


HOUSES = [house_a, house_b, house_c, house_d]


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


def preview(objs, out_dir):
    """Preview only (after export and save): palette material, sun, ground, one shot per house and the row."""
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
    for o in objs:
        o.data.materials.append(mat)
    ground = bpy.data.objects.new("Ground", bpy.data.meshes.new("Ground"))
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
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
    scene.render.resolution_x, scene.render.resolution_y = 1000, 1000
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 35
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

    for o in objs:
        for other in objs:
            other.hide_render = other is not o
        height = max((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        shot(os.path.join(out_dir, o.name + ".png"), (7.0, 4.0, 13.0 + height * 0.35), (0.0, height * 0.48, -1.0))
        shot(os.path.join(out_dir, o.name + "_close.png"), (3.5, 2.5, 6.5), (0.0, 4.5, 0.0))
    x = 0.0
    for o in objs:
        o.hide_render = False
        w = max(c[0] for c in o.bound_box) - min(c[0] for c in o.bound_box)
        o.location.x = -(x + w / 2)         # Unity +x is Blender -x
        x += w
    scene.render.resolution_x = 1600
    shot(os.path.join(out_dir, "TubeHouseRow.png"), (x + 5.0, 3.0, 24.0), (x * 0.45, 7.5, -2.0))


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report = [], []
    for make in HOUSES:
        obj = make().build()
        export(obj)
        objs.append(obj)
        report.append(f"{obj.name}: {len(obj.data.polygons)} tris")
        assert all(len(p.vertices) == 3 for p in obj.data.polygons)
        uvs = obj.data.uv_layers["UVMap"].data
        assert all(uv.uv.x > 0.001 for uv in uvs), "face left at UV 0,0"
        assert all(abs(v.co.x) < 3.5 and -0.1 < v.co.z < 25 for v in obj.data.vertices), "stray vertex"
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("HOUSES " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


main()
