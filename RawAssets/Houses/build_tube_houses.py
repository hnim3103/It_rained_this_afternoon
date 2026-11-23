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
import random
import sys

import bmesh
import bpy
import numpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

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

    def soft_box(self, lo, hi, colour, soft=0.03):
        """A box with every edge chamfered (up to soft metres, less on thin parts) so no edge is a razor line."""
        faces = self.extrude([(lo[2], lo[1]), (hi[2], lo[1]), (hi[2], hi[1]), (lo[2], hi[1])], "x", lo[0], hi[0],
                             colour)
        off = min(soft, 0.12 * min(abs(hi[i] - lo[i]) for i in range(3)))
        if off > 0.004:
            self._bevel(faces, colour, off)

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
        # houses stand on y 0 behind the facade line (backs face into them); the kit's props stand on the sidewalk at
        # any yaw, from the gutter (0.002) to the string lights hung 3.7 m up, so none of their sides is a back
        house = os.path.basename(FBX_DIR) == "Houses"   # the builders point FBX_DIR at Props/ before building props
        coplanar.resolve(bm, self.col, 2, coplanar.eye(0.0) if house else coplanar.eye(0.002, 3.7),
                         coplanar.backs() if house else None)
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
# The reference look (Docs/references/reference_hud.jpg, reference_menu.jpg): chunky masses of big flat planes, 2-3
# storeys and now and then a set-back top floor; deep shop fronts of huge navy glass in thick plain frames under a flat
# fascia, or an open shop with its wooden stools and shelves; few, big, dark upper windows in thick frames; balconies
# as one solid slab with a solid parapet; muted sand, cream, ochre, brick, warm grey and sage walls.

WHITE = 18   # lane-line white
SAND, OCHRE, BRICK, WARM_GREY, SAGE, AWNING, FRAME_DARK = 32, 33, 34, 35, 36, 37, 38
INTERIOR = 42   # a shop's deep warm shade
NAVY = 43       # the houses' navy glass (slot 6 stays the vehicles' and the night glow's)
GH = 4.2         # ground floor with its fascia; the first floor's slab is the flags' and lanterns' height
FH = 3.2         # an upper floor
FASCIA = 3.0     # top of the shop opening, bottom of the fascia band


class Block(House):
    """A chunky reference-style tube house: facade +Z at z 0, pivot at the bottom centre of the facade."""

    def __init__(self, name, width, wall, frame, fascia, side=None):
        super().__init__(name, width, wall, CREAM, frame, FRAME_DARK, side=side if side is not None else WARM_GREY)
        self.fascia = fascia
        self.pier = 0.35
        rnd = random.Random(name)
        self.jog = rnd.uniform(0.0, 0.07)          # the upper floors stand a few cm out of line with the neighbours'
        self.lift = rnd.uniform(-0.06, 0.06)       # and the fascia and awning sit a little higher or lower

    def box(self, lo, hi, colour, bevel=0.0):
        """Every box of these houses is soft-edged: 3 cm chamfers on walls and slabs, about 1 cm on frames."""
        self.soft_box(lo, hi, colour)

    # --- ground floor
    def shop_glass(self, door=0.0, awning=True, recess=0.6, t=0.1, bays=None, top=FASCIA):
        """Huge navy glass panes in slim plain frames t thick (the reference frame's are 7-10 cm), set back recess metres
        between the piers, a door bay; a glass top under the fascia leaves a lintel in the wall's colour."""
        hw, p, f = self.hw, self.pier, self.frame
        x0, x1 = -hw + p, hw - p
        self._ground_shell(recess)
        self.box((x0, 0.12, -DEPTH), (x1, top, -recess), NAVY)                           # the glass
        if top < FASCIA:
            self.box((x0, top, -recess), (x1, FASCIA, 0.06), self.wall)                   # the lintel
        for x in (x0, x1 - t):
            self.box((x, 0.12, -recess), (x + t, top, -recess + 0.12), f)
        self.box((x0, top - t, -recess), (x1, top, -recess + 0.12), f)
        self.box((x0, 0.12, -recess), (x1, 0.12 + 3 * t, -recess + 0.12), f)               # kick rail
        bays = bays or (3 if x1 - x0 > 4.0 else 2)
        for k in range(1, bays):
            x = x0 + (x1 - x0) * k / bays
            self.box((x - t / 2, 0.12, -recess), (x + t / 2, top, -recess + 0.12), f)
        dx = door if door else x0 + (x1 - x0) / (2 * bays)
        for x in (dx - 0.08, dx + 0.05):                                                  # door handles
            self.box((x, 1.0, -recess + 0.1), (x + 0.03, 1.5, -recess + 0.14), METAL)
        if awning:
            self.flat_awning(x0 - 0.1, x1 + 0.1)

    def shop_open(self, goods, stools=2, recess=0.3):
        """An open shop: a warm room 3.5 m deep with wooden shelves of goods, a counter and stools, the shutter rolled
        up in its box under the fascia."""
        hw, p = self.hw, self.pier
        x0, x1 = -hw + p, hw - p
        back = -3.8
        self._ground_shell(recess)
        self.box((x0, 0.0, -DEPTH), (x1, FASCIA, back), INTERIOR)                         # back wall, in the shade
        self.box((x0, 0.0, back), (x1, 0.12, -recess), WARM_GREY)                         # floor
        self.box((x0, FASCIA - 0.1, back), (x1, FASCIA, -recess), INTERIOR)              # ceiling
        self.box((x0 + 0.1, 0.12, back), (x1 - 0.1, 2.3, back + 0.45), WOOD)              # shelving
        for row, y in enumerate((0.55, 1.2, 1.85)):
            self.box((x0 + 0.1, y - 0.04, back + 0.45), (x1 - 0.1, y, back + 0.5), AWNING)
            for t, c in enumerate(goods):
                gx = x0 + 0.25 + ((t + row) % len(goods)) * (x1 - x0 - 0.5) / len(goods)
                self.box((gx, y, back + 0.5), (gx + 0.45, y + 0.4, back + 0.85), goods[(t + row) % len(goods)])
        self.box((x0 + 0.2, 0.12, -2.2), (x0 + 1.4, 1.0, -1.6), WOOD)                    # counter
        self.box((x0 + 0.15, 1.0, -2.25), (x0 + 1.45, 1.06, -1.55), AWNING)
        for s in range(stools):                                                            # low wooden stools
            sx, sz = x1 - 0.6 - s * 0.55, -1.2 - (s % 2) * 0.5
            self.box((sx - 0.17, 0.12, sz - 0.17), (sx + 0.17, 0.45, sz + 0.17), WOOD)
        self.box((x0 - 0.05, FASCIA - 0.4, -recess - 0.3), (x1 + 0.05, FASCIA, -recess + 0.05), WARM_GREY)  # shutter box

    def _ground_shell(self, recess):
        hw, p = self.hw, self.pier
        self.box((-hw, 0, -DEPTH), (-hw + p, GH, 0.06), self.wall)                        # piers
        self.box((hw - p, 0, -DEPTH), (hw, GH, 0.06), self.wall)
        self.box((-hw + p, 0, -recess), (hw - p, 0.12, 0.06), TILE)                       # the step into the shop
        self.box((-hw, FASCIA + self.lift, -recess), (hw, GH - 0.15, 0.45), self.fascia)  # the deep plain fascia band
        self.box((-hw, GH - 0.15, -0.05), (hw, GH, 0.5), self.trim)                       # its cap

    def flat_awning(self, x0, x1, out=1.4, y=FASCIA):
        """A flat brown awning: a board sloping out from under the fascia, a deep front edge, chamfered soft."""
        y += self.lift
        faces = self.extrude([(0.12, y + 0.02), (out, y - 0.32), (out, y - 0.42), (0.12, y - 0.08)], "x", x0, x1, AWNING)
        self._bevel(faces, AWNING, 0.02)
        self.box((x0, y - 0.6, out - 0.06), (x1, y - 0.28, out + 0.02), AWNING)

    # --- upper floors
    def body(self, top, front=None, y0=GH):
        self.box((-self.hw, y0, -DEPTH), (self.hw, top, self.jog if front is None else front), self.wall)

    def big_window(self, x0, x1, y0, y1, z=None, frame=None, t=0.16):
        """A big dark window set deep in a plain frame t thick that stands well out, so its reveal holds a soft shadow."""
        f, z = frame if frame is not None else self.frame, self.jog if z is None else z
        self.box((x0, y0, z - 0.1), (x1, y1, z + 0.02), NAVY)
        for lo, hi in (((x0 - t, y0 - t, z), (x0, y1 + t, z + 0.2)), ((x1, y0 - t, z), (x1 + t, y1 + t, z + 0.2)),
                       ((x0, y1, z), (x1, y1 + t, z + 0.2)), ((x0, y0 - t, z), (x1, y0, z + 0.2))):
            self.box(lo, hi, f)
        self.box((x0 - t - 0.04, y0 - t - 0.08, z), (x1 + t + 0.04, y0 - t, z + 0.28), f)   # sill

    def windows(self, y, n, frame=None, h=1.7, sill=0.75, margin=0.55, gap=0.5, t=0.16):
        span = 2 * (self.hw - margin)
        w = (span - gap * (n - 1)) / n
        for k in range(n):
            x0 = -self.hw + margin + k * (w + gap)
            self.big_window(x0, x0 + w, y + sill, y + sill + h, frame=frame, t=t)

    def canopy(self, out, y0, y1):
        """A deep flat concrete canopy over the shop in the wall's colour (the reference frame's nearest house)."""
        self.box((-self.hw - 0.05, y0 + self.lift, -0.05), (self.hw + 0.05, y1 + self.lift, out), self.wall)

    def solid_balcony(self, y, colour=None, depth=1.0, rail=False):
        """One slab with a solid parapet (or a plain bar rail), and the tall glass door behind it."""
        hw, c = self.hw, colour if colour is not None else self.wall
        self.big_window(-hw + 0.7, hw - 0.7, y + 0.05, y + 2.45)
        self.box((-hw, y - 0.22, 0.0), (hw, y + 0.04, depth), c)                           # slab
        if rail:
            for y1 in (y + 0.98, y + 0.5):
                self.box((-hw + 0.05, y1, depth - 0.08), (hw - 0.05, y1 + 0.06, depth - 0.02), FRAME_DARK)
            for x in (-hw + 0.05, 0.0, hw - 0.11):
                self.box((x, y + 0.04, depth - 0.08), (x + 0.06, y + 1.04, depth - 0.02), FRAME_DARK)
        else:
            self.box((-hw, y + 0.04, depth - 0.14), (hw, y + 1.0, depth), c)               # parapet
            for x0 in (-hw, hw - 0.14):
                self.box((x0, y + 0.04, 0.0), (x0 + 0.14, y + 1.0, depth - 0.14), c)
        self.box((-hw - 0.02, y + 1.0, -0.02), (hw + 0.02, y + 1.08, depth + 0.02), self.trim)  # coping

    def roof(self, top, front=0.0, parapet=0.7):
        hw = self.hw
        self.box((-hw, top, -DEPTH), (hw, top + parapet, front), self.wall)                 # parapet mass
        self.box((-hw - 0.06, top + parapet, -DEPTH), (hw + 0.06, top + parapet + 0.14, front + 0.08), self.trim)

    def setback(self, y, top, back=2.4):
        """A top floor set back behind a terrace, its parapet along the front."""
        hw = self.hw
        self.box((-hw, y, -back), (hw, y + 0.9, 0.0), self.wall)                           # terrace parapet front
        self.box((-hw - 0.04, y + 0.9, -0.06), (hw + 0.04, y + 1.0, 0.06), self.trim)
        self.body(top, front=-back, y0=y)
        self.big_window(-hw + 0.8, hw - 0.8, y + 0.9, y + 2.5, z=-back)
        self.roof(top, front=-back, parapet=0.35)

    def sign_box(self, y, colour, side=1):
        """A plain thick sign box out from the edge of the facade on a steel arm, wide and low like the menu reference's
        (about 1.3 m out, 0.7 m tall), a thin light line inset round each face."""
        x = side * (self.hw - 0.2)
        self.box((x - 0.04, y + 0.3, 0.0), (x + 0.04, y + 0.4, 0.3), METAL)
        self.box((x - 0.14, y, 0.3), (x + 0.14, y + 0.7, 1.6), colour)
        self.box((x - 0.15, y + 0.07, 0.37), (x + 0.15, y + 0.63, 1.53), WHITE if colour != WHITE else RED)
        self.box((x - 0.155, y + 0.1, 0.4), (x + 0.155, y + 0.6, 1.5), colour)


def house_a():
    """4 m, ground + 2, the reference frame's nearest house (measured on reference_hud.jpg, 2026-11-22): an ochre ground
    floor, its glass in a slim warm-grey frame with one mullion under a deep ochre concrete canopy; sand upper floors
    with big dark windows in slim dark frames."""
    h = Block("TubeHouseA", 4.0, OCHRE, WARM_GREY, SAND)
    top = GH + 2 * FH
    h.shop_glass(awning=False, recess=0.25, t=0.08, bays=2, top=2.4)   # its glass about 2.3 m tall, by the chairs
    h.canopy(out=1.0, y0=2.72, y1=FASCIA)
    h.wall = SAND
    h.body(top)
    for k in range(2):
        h.windows(GH + k * FH, 2, frame=FRAME_DARK, h=1.9, sill=0.6, margin=0.35, gap=0.25, t=0.06)
    h.roof(top)
    return h


def house_b():
    """4 m, cream, ground + 2 and a set-back top floor: an open shop with stools; a red sign box."""
    h = Block("TubeHouseB", 4.0, CREAM, FRAME_DARK, WARM_GREY)
    y2 = GH + 2 * FH
    h.shop_open([SIGN_GREEN, TARP_ORANGE, RED, SIGN_BLUE], stools=3)
    h.body(y2)
    h.windows(GH, 1, margin=0.6)
    h.solid_balcony(GH + FH, colour=WARM_GREY, depth=0.8, rail=True)
    h.setback(y2, y2 + 2.9)
    h.sign_box(GH + 0.4, RED)
    return h


def house_c():
    """5 m, ground + 2, the reference frame's second house: a dark-brown glass shop front under a brown awning, a solid
    dark balcony, sand above with big windows in slim warm-grey frames."""
    h = Block("TubeHouseC", 5.0, SAND, AWNING, AWNING)
    top = GH + 2 * FH
    h.shop_glass(t=0.08)
    h.body(top)
    h.solid_balcony(GH, colour=FRAME_DARK, depth=0.9)
    h.windows(GH + FH, 3, frame=WARM_GREY, h=1.8, sill=0.65, margin=0.4, gap=0.12, t=0.07)
    h.roof(top, parapet=0.9)
    return h


def house_d():
    """3.5 m, warm grey, ground + 2: an open shop full of goods, a solid balcony, a green sign box."""
    h = Block("TubeHouseD", 3.5, WARM_GREY, CREAM, SAND, side=SAND)
    top = GH + 2 * FH
    h.shop_open([RED, SIGN_YELLOW, TARP_BLUE, SIGN_GREEN, TARP_ORANGE], stools=1)
    h.body(top)
    h.solid_balcony(GH, colour=CREAM)
    h.windows(GH + FH, 1, margin=0.6)
    h.roof(top)
    h.sign_box(GH + 1.0, SIGN_GREEN, -1)
    return h


def house_e():
    """4 m, sand, ground + 2: the phở shop, open, low stools inside; its sign board on brackets over the fascia."""
    h = Block("TubeHouseE", 4.0, SAND, FRAME_DARK, CREAM)
    top = GH + 2 * FH
    h.shop_open([CREAM, WHITE, RED, CREAM], stools=4)
    h.body(top)
    h.windows(GH, 2)
    h.solid_balcony(GH + FH, colour=OCHRE, depth=0.8)
    h.roof(top, parapet=0.5)
    h.sign_mount("SignPhoHaNoi", 3.10)
    return h


def house_f():
    """4.5 m, cream with sage frames, ground + 2 and a set-back top: the pharmacy's glass front, a green cross box."""
    h = Block("TubeHouseF", 4.5, CREAM, SAGE, SAGE)
    y2 = GH + 2 * FH
    h.shop_glass()
    h.body(y2)
    h.windows(GH, 2)
    h.windows(GH + FH, 2)
    h.setback(y2, y2 + 2.9, back=2.0)
    h.sign_mount("SignNhaThuoc", 3.19)
    cx, cy, cz = h.hw - 0.2, GH + 1.2, 1.0                       # the green cross light box on its arm
    h.box((cx - 0.04, cy - 0.05, 0.0), (cx + 0.04, cy + 0.05, cz - 0.45), METAL)
    for lo, hi in (((cx - 0.12, cy - 0.17, cz - 0.5), (cx + 0.12, cy + 0.17, cz + 0.5)),
                   ((cx - 0.12, cy - 0.5, cz - 0.17), (cx + 0.12, cy + 0.5, cz + 0.17))):
        h.box(lo, hi, SIGN_GREEN)
    return h


def house_g():
    """3.5 m, ochre, ground + 3: the grocery, open, crates of goods; a balcony slab every other floor."""
    h = Block("TubeHouseG", 3.5, OCHRE, FRAME_DARK, CREAM, side=SAND)
    top = GH + 3 * FH
    h.shop_open([SIGN_YELLOW, RED, SIGN_GREEN, TARP_BLUE, TARP_ORANGE], stools=1)
    h.body(top)
    h.solid_balcony(GH, colour=CREAM, depth=0.8)
    h.windows(GH + FH, 1, margin=0.6)
    h.solid_balcony(GH + 2 * FH, colour=CREAM, depth=0.8)
    h.roof(top, parapet=0.5)
    h.sign_mount("SignTapHoa", 3.00, 0.85)
    return h


def house_h():
    """5 m, brick, ground + 1 and a set-back top: the gold shop's wide glass front under a brown awning."""
    h = Block("TubeHouseH", 5.0, BRICK, CREAM, CREAM, side=SAND)
    y1 = GH + FH
    h.shop_glass()
    h.body(y1)
    h.solid_balcony(GH, colour=CREAM, depth=0.9)
    h.setback(y1, y1 + 3.0)
    h.sign_mount("SignTiemVang", 3.05)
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
