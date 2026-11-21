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

    # --- ground floor: a dark glass shop window in a slim frame, a door in it, and a sign board
    def ground_floor(self, gh, sign):
        hw, xl, xr = self.hw, self.xl, self.xr
        ot = gh - 1.15                                               # top of the shop window
        self.box((-hw, 0, -DEPTH), (xl, gh, 0), self.side)          # party walls
        self.box((xr, 0, -DEPTH), (hw, gh, 0), self.side)
        self.box((xl, ot, -DEPTH), (xr, gh, 0), self.wall)          # lintel
        self.box((xl, 0, -DEPTH), (xr, 0.12, 0.05), TILE)            # floor slab
        self.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.35), CURB)  # front step
        self.box((xl, 0.12, -DEPTH), (xr, ot, -0.04), GLASS)         # the glass, dark as in the rain
        self.box((xl, 0.12, -0.04), (xr, 0.4, 0.03), self.frame)     # kick plate
        self.frame_bars(xl, xr, 0.12, ot, mullions=2, transom=2.3)
        for x in (-0.1, 0.06):                                       # door handles in the middle bay
            self.box((x, 0.95, 0.06), (x + 0.03, 1.45, 0.1), METAL)
        self.box((xr - 0.02, 1.9, 0.16), (xr + 0.22, 2.08, 0.18), SIGN_BLUE)   # house-number plate
        # sign board: dark frame, coloured face
        sy0, sy1 = ot + 0.45, gh + 0.05
        self.box((-hw + 0.05, sy0, 0.1), (hw - 0.05, sy1, 0.3), BLACK, 0.03)
        self.box((-hw + 0.15, sy0 + 0.08, 0.3), (hw - 0.15, sy1 - 0.08, 0.34), sign)
        self.box((-hw + 0.3, sy0 + 0.22, 0.34), (hw - 0.3, sy0 + 0.3, 0.35), CREAM)  # stripe where text would go

    def light_box(self, y, colour, side=1):
        """A sign box sticking out at right angles from the edge of the facade on a steel arm: dark rim, coloured
        faces, a cream stripe where the text would go."""
        x = side * (self.hw - 0.15)
        self.box((x - 0.04, y + 0.36, 0.0), (x + 0.04, y + 0.46, 0.25), METAL)              # arm
        self.box((x - 0.12, y, 0.25), (x + 0.12, y + 0.85, 1.45), BLACK)                    # rim
        self.box((x - 0.14, y + 0.06, 0.31), (x + 0.14, y + 0.79, 1.39), colour)             # faces
        self.box((x - 0.145, y + 0.33, 0.45), (x + 0.145, y + 0.47, 1.25), CREAM)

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

    # --- parts of TubeHouseE..H (the game hangs a separate sign mesh on them, see sign_mount)
    def shop_shell(self, gh, ot, back):
        """Open ground floor without shutter or sign: party walls, lintel/ceiling, tiled floor and front step."""
        hw, xl, xr = self.hw, self.xl, self.xr
        self.box((-hw, 0, -DEPTH), (xl, gh, 0), self.side)
        self.box((xr, 0, -DEPTH), (hw, gh, 0), self.side)
        self.box((xl, ot, back), (xr, gh, 0), self.wall)
        self.box((xl, 0, back), (xr, 0.12, 0.05), TILE)
        self.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.35), CURB)

    def sign_mount(self, name, y, scale=1.0):
        """Two steel brackets for the game's 4 x 1 m sign board (scaled by scale) whose back sits at z = 0.18."""
        for x in (-1.5 * scale, 1.5 * scale):
            self.box((x - 0.05, y + 0.1 * scale, -0.05), (x + 0.05, y + 0.9 * scale, 0.18), STAIN)
        self.sign = (name, (0.0, y, 0.18), scale)

    def shutter_housing(self, x0, x1, y, h=0.32, closed=0.0):
        """Roll-up shutter box over an opening, with the curtain let down by closed metres (0 = fully rolled up)."""
        self.box((x0 - 0.05, y, -0.12), (x1 + 0.05, y + h, 0.16), METAL, 0.04)
        if closed:
            prof, yy, step = [], y, 0.15
            while yy > y - closed + 0.01:
                prof += [(-0.02, yy), (0.04, yy - step * 0.5)]
                yy -= step
            prof += [(-0.02, yy), (-0.08, yy), (-0.08, y)]
            self.extrude(prof[::-1], "x", x0, x1, METAL, caps=False)
            self.box((x0, yy - 0.06, -0.06), (x1, yy + 0.02, 0.06), STAIN)

    def tile_slope(self, x0, x1, hi, lo, courses, colour, thick=0.08):
        """Stepped tile courses from the high point hi (z, y) down to the eave lo (z, y), extruded along x."""
        prof = []
        for c in range(courses):
            za, ya = (hi[0] + (lo[0] - hi[0]) * c / courses, hi[1] + (lo[1] - hi[1]) * c / courses)
            zb, yb = (hi[0] + (lo[0] - hi[0]) * (c + 1) / courses, hi[1] + (lo[1] - hi[1]) * (c + 1) / courses)
            prof += [(za, ya + 0.05), (zb, yb + 0.1)]
        prof += [(lo[0], lo[1] - thick), (hi[0], hi[1] - thick)]
        self.extrude(prof, "x", x0, x1, colour)

    def louvres(self, x0, x1, y0, y1, z, colour, leaves=2, pitch=0.24):
        """Closed louvred shutter: a panel with dark slat shadows across it and a split between the leaves."""
        self.box((x0, y0, z - 0.04), (x1, y1, z), colour)
        n = max(2, int((y1 - y0 - 0.2) / pitch))
        for s in range(n):
            self.strip("x", x0 + 0.06, x1 - 0.06, z + 0.004, y0 + 0.1 + (s + 0.5) * (y1 - y0 - 0.2) / n, 0.045,
                       WOOD)
        for k in range(1, leaves):
            self.strip("y", y0, y1, x0 + (x1 - x0) * k / leaves, z + 0.004, 0.03, WOOD)

    def arch_head(self, x0, x1, ys, z=0.12, depth=0.14, seg=4):
        """Fills the top corners of a rectangular opening (x0..x1, up to ys + r) so it reads as a round arch."""
        r, xm = (x1 - x0) / 2, (x0 + x1) / 2
        for corner, a0 in ((x0, math.pi), (x1, 0.0)):
            arc = [(xm + r * math.cos(a0 + (math.pi / 2 - a0) * t / seg),
                    ys + r * math.sin(a0 + (math.pi / 2 - a0) * t / seg)) for t in range(seg + 1)]
            self.extrude([(corner, ys + r)] + arc, "z", z - depth, z, self.wall)
        self.box((xm - 0.1, ys + r - 0.14, z - 0.02), (xm + 0.1, ys + r + 0.1, z + 0.07), self.trim)   # keystone

    def stool(self, x, z, colour, h=0.42):
        self.box((x - 0.15, 0.12, z - 0.15), (x + 0.15, h, z + 0.15), colour)

    def low_table(self, x, z):
        self.box((x - 0.42, 0.58, z - 0.3), (x + 0.42, 0.63, z + 0.3), METAL)
        for xx in (x - 0.36, x + 0.31):
            self.box((xx, 0.12, z - 0.25), (xx + 0.05, 0.58, z + 0.25), METAL)

    def clothes_line(self, x0, x1, y, z, colours):
        self.strip("x", x0, x1, z, y, 0.012, BLACK)
        step = (x1 - x0) / (len(colours) + 1)
        for k, c in enumerate(colours):
            x = x0 + step * (k + 1)
            self.strip("y", y - (0.6 if k % 2 else 0.4), y, x, z, 0.28 if k % 2 else 0.4, c)

    def bird_cage(self, x, y, z):
        """Hanging bamboo bird cage: hook line, a dark six-sided cage, a wooden top."""
        self.strip("y", y + 0.45, y + 0.9, x, z, 0.012, BLACK)
        self.cylinder("y", y, y + 0.38, x, z, 0.165, 6, STAIN)
        self.cylinder("y", y + 0.38, y + 0.45, x, z, 0.12, 6, WOOD)

    def rail_balcony(self, f, depth, plants):
        """Balcony with a light steel rail (posts, two rails, a few bars), so the pots behind it show."""
        hw = self.hw
        self.box((-hw + 0.04, f - 0.18, 0.0), (hw - 0.04, f + 0.06, depth), self.trim, 0.03)
        zf = depth - 0.07
        for x in (-hw + 0.1, hw - 0.1):
            self.box((x - 0.03, f + 0.06, zf - 0.03), (x + 0.03, f + 1.05, zf + 0.03), self.iron)
            self.box((x - 0.02, f + 1.0, 0.0), (x + 0.02, f + 1.05, zf), self.iron)
        self.box((-hw + 0.1, f + 1.0, zf - 0.035), (hw - 0.1, f + 1.07, zf + 0.035), self.iron)
        self.strip("x", -hw + 0.1, hw - 0.1, zf, f + 0.55, 0.04, self.iron)
        for k in range(1, 6):
            self.strip("y", f + 0.06, f + 1.0, -hw + 0.1 + (2 * hw - 0.2) * k / 6, zf, 0.025, self.iron)
        for x, z, c, big in plants:
            self.plant(x, f + 0.06, z, c, big)


# ------------------------------------------------------------------------------------------------------------ houses

def house_a():
    """4 m, ground + 3, yellow: iron balcony, tiled-awning window with AC, solid balcony, parapet + tank."""
    h = House("TubeHouseA", 4.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.6, 3.2
    top = gh + 3 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, RED)
    h.light_box(gh + 0.9, SIGN_GREEN, -1)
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
    """4 m, ground + 4, cream: tall and slim, alternating windows and balconies, tin lean-to roof."""
    h = House("TubeHouseB", 4.0, CREAM, TILE, METAL, METAL, side=CURB)
    gh, fh = 3.8, 3.1
    top = gh + 4 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, SIGN_BLUE)
    h.light_box(gh + 1.1, RED)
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
    h.box((h.xl, top, -0.05), (h.xr, top + 0.9, 0.1), h.wall)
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
    """5 m, ground + 2, yellow: deep full-width iron balcony, twin awning windows, front tiled gable."""
    h = House("TubeHouseC", 5.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.4, 3.4
    top = gh + 2 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, SIGN_GREEN)
    h.light_box(gh + 0.8, RED, -1)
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
    """3.5 m, ground + 3, cream: narrowest; grilled windows, AC, small balcony, horizontal tank."""
    h = House("TubeHouseD", 3.5, CREAM, TILE, METAL, BLACK, side=CURB)
    gh, fh = 3.5, 3.0
    top = gh + 3 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    h.ground_floor(gh, SIGN_YELLOW)
    h.light_box(gh + 1.0, SIGN_GREEN)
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


WHITE = 18   # lane-line white: steam, the pharmacy cross rim


def house_e():
    """4 m, ground + 2, beige: open pho shop (steaming pots, glass cabinet, low tables), striped awning, iron
    balcony with lanterns, shuttered window, mono-pitch tiled roof sloping to the street."""
    h = House("TubeHouseE", 4.0, TILE, CREAM, WOOD, BLACK)
    gh, fh = 4.4, 3.1
    top = gh + 2 * fh
    hw, xl, xr = h.hw, h.xl, h.xr
    h.box((-hw, gh, -DEPTH), (hw, top, -0.05), h.side)
    ot, back = 2.8, -4.2
    h.shop_shell(gh, ot, back)
    h.pilasters(top)
    h.box((xl, 0, back - 0.2), (xr, ot, back), CREAM)                         # back wall
    h.box((xl, 0.12, back), (xr, 1.1, back + 0.02), TILE)                       # tiled dado
    h.box((-0.3, 0.12, back), (0.6, 2.2, back + 0.03), GLASS)                   # kitchen doorway
    h.box((xr - 0.85, 2.0, back), (xr - 0.15, 2.1, back + 0.35), RED)           # altar shelf
    h.box((xr - 0.7, 2.1, back + 0.05), (xr - 0.3, 2.4, back + 0.3), SIGN_YELLOW)
    h.box((xl + 0.1, 0.12, back + 0.05), (xl + 0.8, 1.9, back + 0.7), WHITE, 0.02)   # drinks fridge
    h.box((xl + 0.18, 0.3, back + 0.7), (xl + 0.72, 1.75, back + 0.72), GLASS)
    h.shutter_housing(xl, xr, ot)
    # pho counter at the front: steel stand, two steaming pots, a glass cabinet with a red band
    h.box((-1.65, 0, -0.35), (-0.15, 0.95, 0.45), METAL, 0.02)
    h.box((-1.6, 0.15, 0.45), (-0.2, 0.75, 0.47), RED)
    h.cylinder("y", 0.95, 1.45, -1.3, 0.05, 0.27, 8, METAL)
    h.cylinder("y", 1.45, 1.5, -1.3, 0.05, 0.22, 8, STAIN)
    h.cylinder("y", 0.95, 1.3, -0.95, 0.15, 0.17, 7, METAL)
    h.blob((-1.28, 1.78, 0.05), 0.2, (1.0, 1.5, 1.0), WHITE)
    h.blob((-1.18, 2.25, 0.15), 0.15, (1.2, 1.3, 1.0), WHITE)
    h.blob((-0.95, 1.55, 0.18), 0.12, (1.0, 1.4, 1.0), WHITE)
    h.box((-0.75, 0.95, -0.25), (-0.2, 1.5, 0.35), GLASS)
    h.box((-0.78, 1.5, -0.28), (-0.17, 1.55, 0.38), METAL)
    h.box((-0.75, 1.15, 0.35), (-0.2, 1.27, 0.37), RED)
    for x, z in ((0.85, -1.1), (0.85, -2.7)):
        h.low_table(x, z)
    for x, z, c in ((0.85, -0.45, STOOL), (0.85, -1.75, SIGN_BLUE), (1.45, -1.1, STOOL), (0.85, -3.3, STOOL),
                    (0.25, -2.7, SIGN_BLUE), (-0.9, -1.85, STOOL)):
        h.stool(x, z, c)
    # striped awning under the sign, on two iron arms
    y, out, drop, n = ot - 0.05, 1.7, 0.45, 6
    prof = [(0.1, y), (0.1 + out, y - drop), (0.1 + out, y - drop - 0.22), (0.06 + out, y - drop - 0.22),
            (0.06 + out, y - drop - 0.05), (0.1, y - 0.05)]
    for k in range(n):
        x0 = -hw - 0.05 + (2 * hw + 0.1) * k / n
        h.extrude(prof, "x", x0, x0 + (2 * hw + 0.1) / n, RED if k % 2 == 0 else CREAM)
    for x in (-hw + 0.2, hw - 0.2):
        h.extrude([(0.1, y - 0.9), (0.1, y - 0.75), (out - 0.1, y - drop + 0.02)], "x", x - 0.02, x + 0.02, h.iron)
    h.sign_mount("SignPhoHaNoi", ot + 0.3)
    f = gh
    h.slab(f)
    h.door_opening(f, fh, top=2.45)
    h.balcony(f, 0.9, "iron", [(-1.35, 0.5, STOOL, True), (1.35, 0.5, WOOD, False)])
    for x in (-0.9, 0.9):                                                    # red lanterns under the slab above
        h.strip("y", f + fh - 0.75, f + fh - 0.2, x, 0.6, 0.012, BLACK)
        h.cylinder("y", f + fh - 1.15, f + fh - 0.75, x, 0.6, 0.18, 6, RED)
        h.cylinder("y", f + fh - 1.22, f + fh - 1.15, x, 0.6, 0.1, 6, SIGN_YELLOW)
    f += fh
    h.slab(f)
    h.window(f, fh, -0.7, 0.7, 0.75, 2.2, mullions=1)
    for x0 in (-1.42, 0.72):                                                 # open shutters on the wall
        h.box((x0, f + 0.78, 0.12), (x0 + 0.7, f + 2.18, 0.16), WOOD)
        for t in range(4):
            h.strip("x", x0 + 0.06, x0 + 0.64, 0.164, f + 0.95 + t * 0.32, 0.05, STAIN)
    # mono-pitch tiled roof sloping down to the street, behind a gable wall on each side
    h.extrude([(-0.05, top), (-DEPTH, top), (-DEPTH, top + 2.4), (-0.05, top + 0.25)], "x", -hw, hw, h.side)
    h.box((-hw - 0.06, top - 0.2, -0.05), (hw + 0.06, top + 0.04, 0.32), CREAM, 0.03)
    h.tile_slope(-hw - 0.25, hw + 0.25, (-DEPTH - 0.1, top + 2.55), (0.75, top + 0.2), 8, ROOF_TILE)
    h.box((-hw - 0.25, top + 0.02, 0.68), (hw + 0.25, top + 0.14, 0.78), CREAM)   # fascia
    return h


def house_f():
    """4.5 m, ground + 3, yellow: pharmacy with a glass shopfront and a green cross light box, projecting
    window frame, modern rail balcony, timber fins, solar water heater."""
    h = House("TubeHouseF", 4.5, YELLOW, CREAM, METAL, METAL, side=CURB)
    gh, fh = 4.4, 3.2
    top = gh + 3 * fh
    hw, xl, xr = h.hw, h.xl, h.xr
    h.box((-hw, gh, -DEPTH), (hw, top, -0.05), h.side)
    ot, back = 2.85, -1.8
    h.shop_shell(gh, ot, back)
    h.box((xl, 0, -DEPTH + 0.2), (xr, gh, back), GLASS)
    h.pilasters(top + 0.6)
    # glass shopfront: aluminium frame, kick plate, door handles, cross decal; the shutter rolled up
    h.box((xl, 0.12, -0.04), (xr, ot, -0.02), GLASS)
    h.box((xl, 0.12, -0.02), (xr, 0.45, 0.03), METAL)
    h.frame_bars(xl, xr, 0.12, ot - 0.5, mullions=3)
    for x in (-0.08, 0.06):
        h.box((x, 0.95, 0.06), (x + 0.03, 1.45, 0.1), METAL)
    for lo, hi in (((-1.3, 1.55), (-0.9, 1.67)), ((-1.16, 1.41), (-1.04, 1.81))):
        h.box((lo[0], lo[1], 0.0), (hi[0], hi[1], 0.02), SIGN_GREEN)
    h.shutter_housing(xl, xr, ot)
    h.sign_mount("SignNhaThuoc", ot + 0.34)
    # green cross light box, sticking out at right angles on a steel arm
    cx, cy, cz, a, t = hw - 0.2, gh + 1.6, 1.35, 0.5, 0.17
    cross = lambda s: [(cz - t - s, cy + a + s), (cz + t + s, cy + a + s), (cz + t + s, cy + t + s), (cz + a + s, cy + t + s),
                       (cz + a + s, cy - t - s), (cz + t + s, cy - t - s), (cz + t + s, cy - a - s), (cz - t - s, cy - a - s),
                       (cz - t - s, cy - t - s), (cz - a - s, cy - t - s), (cz - a - s, cy + t + s), (cz - t - s, cy + t + s)]
    h.extrude(cross(0.07)[::-1], "x", cx - 0.1, cx + 0.1, WHITE)
    h.extrude(cross(0.0)[::-1], "x", cx - 0.12, cx + 0.12, SIGN_GREEN)
    h.box((cx - 0.04, cy - 0.05, -0.05), (cx + 0.04, cy + 0.05, cz - a - 0.05), METAL)
    f = gh
    h.slab(f)
    h.window(f, fh, xl + 0.15, xr - 0.15, 0.5, 2.7, mullions=2)
    for x0, x1 in ((-hw + 0.08, -hw + 0.3), (hw - 0.3, hw - 0.08)):          # projecting box frame
        h.box((x0, f + 0.05, 0.1), (x1, f + 3.0, 0.75), CREAM, 0.03)
    h.box((-hw + 0.08, f + 2.85, 0.1), (hw - 0.08, f + 3.0, 0.75), CREAM, 0.03)
    h.box((-hw + 0.3, f + 0.05, 0.1), (hw - 0.3, f + 0.45, 0.7), CREAM, 0.03)
    f += fh
    h.slab(f)
    h.door_opening(f, fh)
    h.box((-hw + 0.04, f - 0.18, 0.0), (hw - 0.04, f + 0.06, 1.0), CREAM, 0.03)   # balcony slab, steel rail
    for x in (-hw + 0.15, 0.0, hw - 0.15):
        h.box((x - 0.03, f + 0.06, 0.88), (x + 0.03, f + 1.05, 0.94), METAL)
    for y in (f + 0.35, f + 0.65, f + 1.0):
        h.box((-hw + 0.12, y, 0.89), (hw - 0.12, y + 0.05, 0.93), METAL)
    h.plant(-1.6, f + 0.06, 0.5, STOOL, True)
    h.ac_unit(1.3, f + 2.55, 0.14)
    f += fh
    h.slab(f)
    h.window(f, fh, -1.2, 1.2, 0.7, 2.5, mullions=2)
    for k in range(6):                                                      # timber sun fins
        x = -1.25 + 2.5 * k / 5
        h.box((x - 0.04, f + 0.55, 0.25), (x + 0.04, f + 2.75, 0.55), WOOD)
    # roof: low parapet, solar water heater on a frame
    h.box((-hw - 0.06, top - 0.2, -0.05), (hw + 0.06, top + 0.04, 0.32), CREAM, 0.03)
    h.box((xl, top, -0.05), (xr, top + 0.6, 0.1), h.wall)
    h.box((-hw - 0.04, top + 0.6, -0.1), (hw + 0.04, top + 0.7, 0.22), CREAM, 0.02)
    h.box((-hw + 0.15, top, -DEPTH + 0.15), (hw - 0.15, top + 0.06, -0.05), STAIN)
    for x0, x1 in ((-hw, -hw + 0.15), (hw - 0.15, hw)):
        h.box((x0, top, -DEPTH), (x1, top + 0.6, -0.05), h.side)
    h.box((-hw + 0.15, top, -DEPTH), (hw - 0.15, top + 0.6, -DEPTH + 0.15), h.side)
    h.cylinder("x", -1.2, 1.2, -2.0, top + 1.55, 0.3, 8, METAL)
    h.extrude([(-1.9, top + 1.2), (-1.9, top + 1.3), (-3.6, top + 0.5), (-3.6, top + 0.4)], "x", -1.15, 1.15, GLASS)
    for x in (-1.0, 1.0):
        h.extrude([(-1.8, top + 0.06), (-1.8, top + 1.3), (-3.7, top + 0.45), (-3.7, top + 0.06)], "x", x - 0.03,
                  x + 0.03, METAL)
    return h


def house_g():
    """3.5 m, ground + 4, cream: narrow home over a small grocery; a balcony on every floor crowded with pots,
    washing on a line, a bird cage, folding gate, roof tank."""
    h = House("TubeHouseG", 3.5, CREAM, TILE, WOOD, BLACK, side=CURB)
    gh, fh = 4.15, 2.95
    top = gh + 4 * fh
    hw, xl, xr = h.hw, h.xl, h.xr
    h.box((-hw, gh, -DEPTH), (hw, top, -0.05), h.side)
    ot, back = 2.7, -1.5
    h.shop_shell(gh, ot, back)
    h.box((xl, 0, -DEPTH + 0.2), (xr, gh, back), GLASS)
    h.pilasters(top)
    h.box((xl + 0.1, 0.12, back), (xr - 0.1, 1.9, back + 0.45), WOOD)        # shelves
    for x, y, c in ((0.6, 0.12, TARP_BLUE), (0.6, 0.47, TARP_BLUE), (1.05, 0.12, RED), (0.82, 0.82, SIGN_YELLOW)):
        h.box((x - 0.2, y, -0.55), (x + 0.2, y + 0.35, -0.15), c)             # stacked crates of drinks
    for k in range(10):                                                     # folding gate, half drawn across
        h.strip("y", 0.12, ot - 0.05, xl + 0.05 + k * 0.15, 0.03 * (k % 2), 0.035, METAL if k % 2 else STAIN)
    for y in (0.15, ot - 0.1):
        h.box((xl, y - 0.03, -0.03), (xr, y + 0.03, 0.03), METAL)
    h.shutter_housing(xl, xr, ot, h=0.26)
    h.sign_mount("SignTapHoa", ot + 0.3, 0.85)
    f = gh                                                                  # 1: light rail, pots behind it
    h.slab(f)
    h.door_opening(f, fh, top=2.3)
    h.rail_balcony(f, 0.85, [(-1.3, 0.45, STOOL, True), (-0.8, 0.5, WOOD, False), (1.3, 0.45, WOOD, True)])
    f += fh                                                                 # 2: solid parapet, pots on its coping
    h.slab(f)
    h.door_opening(f, fh, top=2.3)
    h.balcony(f, 0.8, "solid")
    for x, c, big in ((-1.25, STOOL, True), (-0.7, WOOD, False), (1.25, STOOL, False)):
        h.plant(x, f + 1.08, 0.73, c, big)
    h.clothes_line(-hw + 0.15, hw - 0.15, f + 2.05, 0.5, [TARP_BLUE, CREAM, SIGN_YELLOW, RED, WHITE])
    f += fh                                                                 # 3: rail again, bird cage
    h.slab(f)
    h.door_opening(f, fh, top=2.3)
    h.rail_balcony(f, 0.8, [(-1.3, 0.45, WOOD, True), (-0.75, 0.5, STOOL, False), (1.3, 0.45, STOOL, True)])
    h.bird_cage(0.6, f + 1.9, 0.5)
    f += fh                                                                 # 4: window with a planter box
    h.slab(f)
    h.window(f, fh, -0.8, 0.8, 0.9, 2.3)
    h.box((-0.95, f + 0.62, 0.12), (0.95, f + 0.8, 0.45), WOOD)
    for x in (-0.45, 0.45):
        h.blob((x, f + 0.95, 0.3), 0.24, (1.4, 0.9, 0.9), LEAF if x < 0 else LEAF_DARK)
    h.parapet(top, 0.8)
    h.cylinder("y", top + 0.06, top + 1.3, 0.6, -2.6, 0.45, 8, SIGN_BLUE)    # stainless-look roof tank
    return h


def house_h():
    """5 m, ground + 1 + roof terrace, faded cream: French-colonial shophouse with round arches, yellow louvred
    shutters, layered cornice with dentils, tiled roof edge and a balustrade."""
    h = House("TubeHouseH", 5.0, CREAM, TILE, WOOD, BLACK, side=CURB)
    gh, fh = 4.6, 3.9
    top = gh + fh
    hw, xl, xr = h.hw, h.xl, h.xr
    h.box((-hw, gh, -DEPTH), (hw, top, -0.05), h.side)
    h.box((-hw, 0, -DEPTH), (xl, gh, 0), h.side)
    h.box((xr, 0, -DEPTH), (hw, gh, 0), h.side)
    h.pilasters(top)
    for x0, x1 in ((-hw, xl), (xr, hw)):                                     # pilaster plinths and capitals
        h.box((x0 - 0.05, 0, -0.05), (x1 + 0.05, 0.6, 0.22), TILE, 0.03)
        for y in (gh - 0.75, top - 0.6):
            h.box((x0 - 0.05, y, -0.05), (x1 + 0.05, y + 0.2, 0.24), TILE, 0.03)
    # ground: three round arches, the middle one open to the shop, the outer two shuttered
    ys = 2.3
    arches = [(-2.0, -1.0), (-0.65, 0.65), (1.0, 2.0)]
    h.infill(0, gh, [(a, b, 0.0, ys + (b - a) / 2) for a, b in arches], depth=0.16)
    h.box((-0.65, 0, -0.05), (0.65, 0.12, 0.12), TILE)                       # threshold
    for a, b in arches:
        h.arch_head(a, b, ys, depth=0.16)
        h.strip("x", a, b, 0.0, ys, 0.06, h.frame)                           # transom under the fanlight
        if a != -0.65:
            h.louvres(a + 0.04, b - 0.04, 0.05, ys - 0.03, 0.0, YELLOW)
    h.box((-0.55, 0.0, -0.04), (0.55, 0.9, 0.06), WOOD)                     # low wooden counter in the doorway
    h.sign_mount("SignTiemVang", 3.05)
    # first-floor cornice: layered bands
    f = gh
    h.box((-hw - 0.1, f - 0.42, -0.05), (hw + 0.1, f - 0.25, 0.26), TILE, 0.02)
    h.box((-hw - 0.14, f - 0.25, -0.05), (hw + 0.14, f + 0.05, 0.38), CREAM, 0.03)
    # first floor: three tall arched French windows with Juliet rails; left shuttered, middle open, right half open
    ys = f + 2.3
    wins = [(-2.0, -1.2), (-0.4, 0.4), (1.2, 2.0)]
    h.infill(f, fh, [(a, b, f + 0.15, ys + (b - a) / 2) for a, b in wins])
    for a, b in wins:
        h.arch_head(a, b, ys)
        h.strip("x", a, b, -0.01, ys, 0.06, h.frame)
        h.box((a - 0.12, f + 0.08, -0.05), (b + 0.12, f + 0.15, 0.3), TILE)          # sill
        h.box((a - 0.06, f + 0.15, 0.06), (b + 0.06, f + 0.22, 0.34), h.iron)      # rail bottom bar
        for k in range(6):
            h.strip("y", f + 0.22, f + 0.98, a - 0.03 + (b - a + 0.06) * k / 5, 0.32, 0.025, h.iron)
        h.strip("x", a - 0.03, b + 0.03, 0.32, f + 0.6, 0.03, h.iron)
        h.box((a - 0.08, f + 0.98, 0.26), (b + 0.08, f + 1.05, 0.38), h.iron)
    h.louvres(-1.96, -1.24, f + 1.0, ys - 0.03, 0.02, YELLOW)
    h.louvres(1.6, 1.96, f + 1.0, ys - 0.03, 0.02, YELLOW, leaves=1)
    for x0 in (-0.8, 0.4, 0.8):                                             # open leaves folded flat on the wall
        h.louvres(x0, x0 + 0.4, f + 0.2, ys - 0.03, 0.16, YELLOW, leaves=1, pitch=0.3)
    for x, y0, n in ((-1.75, top - 0.45, 0.8), (-0.8, top - 0.45, 1.1), (0.85, top - 0.45, 0.6),
                     (1.75, top - 0.45, 0.9)):                               # faded paint: rain streaks
        h.quad([(x - 0.03, y0 - n, 0.125), (x + 0.03, y0 - n, 0.125), (x + 0.09, y0, 0.125), (x - 0.09, y0, 0.125)],
               STAIN, (0, 0, 1))
    # main cornice: three stepped bands over a row of dentils, then a tiled roof edge
    h.box((-hw - 0.05, top - 0.45, -0.05), (hw + 0.05, top - 0.3, 0.22), TILE)
    for k in range(10):
        x = -hw + 0.2 + (2 * hw - 0.4) * k / 9
        h.box((x - 0.07, top - 0.3, 0.1), (x + 0.07, top - 0.18, 0.3), CREAM)
    h.box((-hw - 0.1, top - 0.18, -0.05), (hw + 0.1, top - 0.02, 0.38), CREAM, 0.03)
    h.box((-hw - 0.16, top - 0.02, -0.05), (hw + 0.16, top + 0.12, 0.5), TILE, 0.03)
    h.tile_slope(-hw - 0.16, hw + 0.16, (-0.75, top + 0.75), (0.62, top + 0.14), 4, ROOF_TILE)
    h.box((-hw - 0.16, top + 0.72, -0.85), (hw + 0.16, top + 0.85, -0.65), ROOF_TILE)  # ridge
    # roof terrace: balustrade behind the tiles, party-wall ends, deck, stair hut
    yb = top + 0.85
    h.box((-hw, top, -0.95), (hw, yb, -0.75), h.wall)
    for x in (-hw + 0.15, 0.0, hw - 0.15):
        h.box((x - 0.13, yb, -0.98), (x + 0.13, yb + 0.7, -0.72), h.wall)
    for k in range(12):
        x = -hw + 0.4 + (2 * hw - 0.8) * k / 11
        if abs(x) > 0.2:
            h.bar("y", yb, yb + 0.62, x, -0.85, 0.08, h.wall)
    h.box((-hw - 0.03, yb + 0.62, -1.0), (hw + 0.03, yb + 0.72, -0.7), TILE)
    for x0, x1 in ((-hw, -hw + 0.15), (hw - 0.15, hw)):
        h.box((x0, top, -DEPTH), (x1, top + 1.0, -0.95), h.side)
    h.box((-hw + 0.15, top, -DEPTH + 0.15), (hw - 0.15, top + 0.06, -0.95), STAIN)
    h.stair_hut(top, -6.5, -4.0, -2.2, -0.2)
    h.plant(1.6, top + 0.06, -1.6, STOOL, True)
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


def preview(objs, out_dir, mounts):
    """Preview only (after export and save): palette material, sun, ground, the game's sign board on each house that
    has a mount (RawAssets/Street/build_signs.py), one shot per house and the row."""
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
    sys.path.insert(0, os.path.join(ROOT, "RawAssets", "Street"))
    import build_signs
    atlas = bpy.data.materials.new("SignAtlasPreview")
    atlas.use_nodes = True
    atex = atlas.node_tree.nodes.new("ShaderNodeTexImage")
    atex.image = bpy.data.images.load(build_signs.ATLAS)
    atlas.node_tree.links.new(atex.outputs["Color"], atlas.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    cells = {s[0]: (s[5], s[6]) for s in build_signs.SIGNS}
    for o in objs:
        if o.name in mounts:
            name, pos, scale = mounts[o.name]
            sign = build_signs.board(name, *cells[name], mat, atlas)
            sign.location, sign.scale, sign.parent = to_blender(pos), (scale,) * 3, o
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
            for child in other.children:
                child.hide_render = other.hide_render
        height = max((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        shot(os.path.join(out_dir, o.name + ".png"), (7.0, 4.0, 13.0 + height * 0.35), (0.0, height * 0.48, -1.0))
        shot(os.path.join(out_dir, o.name + "_close.png"), (3.5, 2.5, 6.5), (0.0, 4.5, 0.0))
    x = 0.0
    for o in objs:
        o.hide_render = False
        for child in o.children:
            child.hide_render = False
        w = max(c[0] for c in o.bound_box) - min(c[0] for c in o.bound_box)
        o.location.x = -(x + w / 2)         # Unity +x is Blender -x
        x += w
    scene.render.resolution_x = 1600
    shot(os.path.join(out_dir, "TubeHouseRow.png"), (x + 5.0, 3.0, 24.0 * max(1.0, x / 16.5)), (x * 0.45, 7.5, -2.0))


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report, mounts = [], [], {}
    for make in HOUSES:
        house = make()
        obj = house.build()
        export(obj)
        objs.append(obj)
        report.append(f"{obj.name}: {len(obj.data.polygons)} tris")
        if hasattr(house, "sign"):
            mounts[obj.name] = house.sign
            report[-1] += f", {house.sign[0]} at {house.sign[1]} x{house.sign[2]}"
        assert all(len(p.vertices) == 3 for p in obj.data.polygons)
        uvs = obj.data.uv_layers["UVMap"].data
        assert all(uv.uv.x > 0.001 for uv in uvs), "face left at UV 0,0"
        assert all(abs(v.co.x) < 3.5 and -0.1 < v.co.z < 25 for v in obj.data.vertices), "stray vertex"
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("HOUSES " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1], mounts)


if __name__ == "__main__":   # build_office_blocks.py imports the kit above
    main()
