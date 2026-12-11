"""Builds OfficeInterior, the office room of Level 1's soaked ending (Docs/story_plan.md §7), and exports its FBX.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Destinations/build_office_interior.py

Writes RawAssets/Destinations/OfficeInterior.blend and Assets/Art/Models/Destinations/OfficeInterior.fbx. Same
conventions as build_destinations.py and RawAssets/Characters/build_boss_office.py: Unity coordinates (metres, Y up)
converted by to_blender(), no materials, every face's UVs point at one swatch of Assets/Art/Textures/Palette.png.

The room is 6 m wide (x -3..3), 8 m long (z -4..4) and 3 m high, pivot at the floor centre. Walls, floor and ceiling
face inward only (the palette material culls back faces), so the set is seen from inside. The open door is in the
near wall (z -4) at x 1.9 with a short corridor behind it; windows with rain-grey light run along the left wall
(x -3); four desks in two rows face the door, the whiteboard is on the far wall.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coplanar   # noqa: E402  (RawAssets/coplanar.py: doubled faces cut out before triangulating)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Destinations")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Destinations", "OfficeInterior.blend")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, YELLOW, MINT, BLUEGREY, STAIN, GLASS, METAL = 0, 1, 2, 4, 5, 6, 7
RED, SIGN_YELLOW, SIGN_BLUE, SIGN_GREEN, TARP_BLUE, WOOD = 8, 9, 10, 11, 12, 15
DARK, WHITE, CURB, TILE, LEAF, LEAF_DARK, BLACK, OVERCAST, STORM, NAVY = 16, 18, 19, 20, 21, 22, 23, 25, 26, 28

W, L, H = 3.0, 4.0, 3.0            # half-width (x), half-length (z), ceiling height
DOOR_X, DOOR_W, DOOR_H = 1.9, 0.9, 2.1
# Office chairs (x, z, yaw): three at their desks, one pulled out into the aisle and turned to the door for the
# coworker who laughs sitting down.
CHAIRS = ((-1.85, -0.35, 188), (0.75, -0.75, 150), (-1.85, 2.15, 176), (-0.4, 2.15, 192))


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- primitives in Unity space (build_boss_office.py)

def box(lo, hi):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi))
    size, centre = hi - lo, (hi + lo) / 2
    for v in bm.verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + centre
    return bm


def loft(rings, sides, ref=(1, 0, 0), phase=0.0):
    """A capped tube through rings of (centre, radius_u, radius_w); u follows `ref`."""
    bm = bmesh.new()
    centres = [Vector(c) for c, _, _ in rings]
    loops = []
    for i, (c, ru, rw) in enumerate(rings):
        t = (centres[min(i + 1, len(rings) - 1)] - centres[max(i - 1, 0)]).normalized()
        u = (Vector(ref) - t * Vector(ref).dot(t)).normalized()
        w = t.cross(u)
        loops.append([bm.verts.new(centres[i] + u * (ru * math.cos(phase + 2 * math.pi * k / sides))
                                   + w * (rw * math.sin(phase + 2 * math.pi * k / sides))) for k in range(sides)])
    for r0, r1 in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cyl(x, y0, y1, z, r, sides=8):
    return loft([((x, y0, z), r, r), ((x, y1, z), r, r)], sides, phase=math.pi / sides)


def quad(pts, normal):
    """One flat face turned to face `normal` (walls, floor and ceiling seen from inside)."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(Vector(normal)) < 0:
        f.normal_flip()
    return bm


def rotate_y(bm, pivot, degrees):
    """Turns a part about the vertical through pivot; positive turns +Z toward +X, like Unity's yaw."""
    bmesh.ops.rotate(bm, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, "Y"), verts=bm.verts)
    return bm


class Model:
    """Single-colour parts gathered in Unity space; build() converts to Blender space and sets palette UVs."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("swatch")

    def add(self, part, colour):
        vmap = {v: self.bm.verts.new(v.co.copy()) for v in part.verts}
        for f in part.faces:
            self.bm.faces.new([vmap[v] for v in f.verts])[self.col] = colour
        part.free()

    def build(self):
        bm = self.bm
        coplanar.resolve(bm, self.col, 1, (1.55, 1.55))   # only the room shot's fixed camera sees it (Level01Story _cutCamera y)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for v in bm.verts:
            v.co = to_blender(v.co)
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


# ---------------------------------------------------------------- the room

def shell(m):
    # Floor: big cream and beige tiles; walls cream over a wood skirting; white ceiling with a tile grid.
    nx, nz = 8, 10
    for i in range(nx):
        for k in range(nz):
            x0, x1 = -W + 2 * W * i / nx, -W + 2 * W * (i + 1) / nx
            z0, z1 = -L + 2 * L * k / nz, -L + 2 * L * (k + 1) / nz
            m.add(quad([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], (0, 1, 0)), CREAM if (i + k) % 2 else TILE)
    for s in (-1, 1):
        m.add(quad([(s * W, 0, -L), (s * W, H, -L), (s * W, H, L), (s * W, 0, L)], (-s, 0, 0)), CREAM)
        m.add(box((s * W, 0, -L), (s * (W - 0.02), 0.1, L)), WOOD)
    m.add(quad([(-W, 0, L), (W, 0, L), (W, H, L), (-W, H, L)], (0, 0, -1)), CREAM)
    m.add(box((-W, 0, L), (W, 0.1, L - 0.02)), WOOD)
    # Near wall with the door opening, its frame and a short corridor behind.
    d0, d1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
    for pts in ([(-W, 0, -L), (d0, 0, -L), (d0, H, -L), (-W, H, -L)],
                [(d1, 0, -L), (W, 0, -L), (W, H, -L), (d1, H, -L)],
                [(d0, DOOR_H, -L), (d1, DOOR_H, -L), (d1, H, -L), (d0, H, -L)]):
        m.add(quad(pts, (0, 0, 1)), CREAM)
    m.add(box((-W, 0, -L), (d0, 0.1, -L + 0.02)), WOOD)
    m.add(box((d1, 0, -L), (W, 0.1, -L + 0.02)), WOOD)
    for x0, x1 in ((d0 - 0.07, d0), (d1, d1 + 0.07)):
        m.add(box((x0, 0, -L - 0.12), (x1, DOOR_H + 0.07, -L + 0.03)), WOOD)
    m.add(box((d0 - 0.07, DOOR_H, -L - 0.12), (d1 + 0.07, DOOR_H + 0.07, -L + 0.03)), WOOD)
    cz = -L - 1.6
    for s, x in ((-1, d0), (1, d1)):
        m.add(quad([(x, 0, cz), (x, DOOR_H + 0.3, cz), (x, DOOR_H + 0.3, -L), (x, 0, -L)], (-s, 0, 0)), BLUEGREY)
    m.add(quad([(d0, 0, cz), (d1, 0, cz), (d1, 0, -L), (d0, 0, -L)], (0, 1, 0)), TILE)
    m.add(quad([(d0, DOOR_H + 0.3, cz), (d1, DOOR_H + 0.3, cz), (d1, DOOR_H + 0.3, -L), (d0, DOOR_H + 0.3, -L)],
               (0, -1, 0)), WHITE)
    m.add(quad([(d0, 0, cz), (d1, 0, cz), (d1, DOOR_H + 0.3, cz), (d0, DOOR_H + 0.3, cz)], (0, 0, 1)), BLUEGREY)
    m.add(quad([(d0, DOOR_H, -L), (d1, DOOR_H, -L), (d1, DOOR_H + 0.3, -L), (d0, DOOR_H + 0.3, -L)], (0, 0, -1)),
          CREAM)
    # The door leaf stands open into the corridor, hinged on its right jamb.
    m.add(box((d1 - 0.04, 0, -L - 0.05), (d1, DOOR_H - 0.02, -L - 0.05 - DOOR_W + 0.04)), WOOD)
    m.add(box((d1 - 0.1, 0.98, -L - 0.75), (d1 - 0.04, 1.02, -L - 0.62)), METAL)
    # Ceiling, its grid and four fluorescent panels over the desks.
    m.add(quad([(-W, H, -L), (W, H, -L), (W, H, L), (-W, H, L)], (0, -1, 0)), WHITE)
    for x in (-1.5, 0.0, 1.5):
        m.add(box((x - 0.01, H - 0.012, -L), (x + 0.01, H, L)), METAL)
    for z in (-2.4, -0.8, 0.8, 2.4):
        m.add(box((-W, H - 0.012, z - 0.01), (W, H, z + 0.01)), METAL)
    for x in (-1.6, 0.5):
        for z in (-1.0, 1.6):
            m.add(box((x - 0.32, H - 0.06, z - 0.62), (x + 0.32, H, z + 0.62)), METAL)
            m.add(box((x - 0.28, H - 0.065, z - 0.58), (x + 0.28, H - 0.06, z + 0.58)), WHITE)


def windows(m):
    """Three windows on the left wall: rain-grey panes with darker streaks, aluminium frames, half-lowered blinds."""
    x = -W + 0.003
    for zc in (-2.3, 0.2, 2.7):
        z0, z1, y0, y1 = zc - 0.75, zc + 0.75, 0.95, 2.35
        m.add(quad([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], (1, 0, 0)), OVERCAST)
        for k, dz in enumerate((-0.55, -0.3, 0.05, 0.4, 0.62)):                 # rain running down the glass
            ya = y0 + 0.25 + 0.17 * (k % 3)
            m.add(quad([(x + 0.002, ya, zc + dz), (x + 0.002, ya + 0.55, zc + dz),
                        (x + 0.002, ya + 0.55, zc + dz + 0.012), (x + 0.002, ya, zc + dz + 0.012)], (1, 0, 0)), STORM)
        for a, b in (((x, y0 - 0.05, z0 - 0.05), (x + 0.06, y0, z1 + 0.05)),
                     ((x, y1, z0 - 0.05), (x + 0.06, y1 + 0.05, z1 + 0.05)),
                     ((x, y0, z0 - 0.05), (x + 0.06, y1, z0)), ((x, y0, z1), (x + 0.06, y1, z1 + 0.05)),
                     ((x, y0, zc - 0.025), (x + 0.06, y1, zc + 0.025))):
            m.add(box(a, b), METAL)
        m.add(box((x, y0 - 0.09, z0 - 0.1), (x + 0.16, y0 - 0.05, z1 + 0.1)), WHITE)             # sill
        m.add(box((x + 0.07, y1 - 0.02, z0 - 0.04), (x + 0.12, y1 + 0.06, z1 + 0.04)), WHITE)    # blind head rail
        for k in range(6):                                                                       # slats
            y = y1 - 0.06 - 0.075 * k
            m.add(box((x + 0.08, y - 0.012, z0 - 0.02), (x + 0.11, y, z1 + 0.02)), WHITE)


def desk(m, xc, zc, monitor_col):
    """Desk facing the door: the worker sits on its +Z side and looks toward -Z."""
    x0, x1, z0, z1 = xc - 0.7, xc + 0.7, zc - 0.35, zc + 0.35
    m.add(box((x0, 0.72, z0), (x1, 0.76, z1)), WOOD)
    m.add(box((x0 + 0.02, 0, z0 + 0.03), (x0 + 0.05, 0.72, z1 - 0.03)), WOOD)
    m.add(box((x1 - 0.45, 0, z0 + 0.03), (x1 - 0.02, 0.72, z1 - 0.03)), WOOD)                     # drawer pedestal
    for y in (0.24, 0.48):
        m.add(box((x1 - 0.43, y - 0.005, z1 - 0.03), (x1 - 0.04, y + 0.005, z1 - 0.025)), DARK)
        m.add(box((x1 - 0.28, y + 0.08, z1 - 0.025), (x1 - 0.19, y + 0.1, z1 - 0.005)), METAL)
    m.add(box((x0 + 0.05, 0.25, z0 + 0.03), (x1 - 0.45, 0.7, z0 + 0.05)), WOOD)                  # modesty panel
    # A beige CRT turned toward the worker, its keyboard and mouse.
    mx, mz = xc - 0.1, zc - 0.05
    m.add(box((mx - 0.2, 0.76, mz - 0.18), (mx + 0.2, 0.79, mz + 0.05)), monitor_col)
    m.add(box((mx - 0.21, 0.8, mz - 0.02), (mx + 0.21, 1.17, mz + 0.1)), monitor_col)
    m.add(box((mx - 0.16, 0.85, mz - 0.25), (mx + 0.16, 1.13, mz - 0.02)), monitor_col)            # tube back
    m.add(box((mx - 0.17, 0.84, mz + 0.1), (mx + 0.17, 1.13, mz + 0.105)), GLASS)
    m.add(box((mx - 0.06, 0.76, mz - 0.05), (mx + 0.06, 0.8, mz + 0.05)), monitor_col)
    m.add(box((mx - 0.22, 0.76, zc + 0.16), (mx + 0.22, 0.785, zc + 0.3)), CREAM)
    m.add(box((mx - 0.2, 0.785, zc + 0.18), (mx + 0.2, 0.79, zc + 0.28)), DARK)
    m.add(box((mx + 0.3, 0.76, zc + 0.18), (mx + 0.36, 0.785, zc + 0.27)), CREAM)
    # Paper stacks and a folder tray on the other side, a mug.
    px = x0 + 0.25
    for k, (dz, n) in enumerate(((-0.12, 4), (0.12, 2))):
        for j in range(n):
            off = 0.015 * ((j * 7 + k) % 3 - 1)
            m.add(box((px - 0.15 + off, 0.76 + 0.03 * j, zc + dz - 0.1), (px + 0.15 + off, 0.79 + 0.03 * j,
                                                                            zc + dz + 0.1)), WHITE if j % 2 else CREAM)
    m.add(box((x1 - 0.3, 0.76, z0 + 0.05), (x1 - 0.05, 0.86, z0 + 0.35)), SIGN_BLUE)             # folder box
    m.add(cyl(x1 - 0.2, 0.76, 0.86, zc + 0.2, 0.04, 6), WHITE)


def chair(m, x, z, yaw):
    """Office chair at (x, z); yaw turns its front (the seat's open side) from +Z toward +X."""
    def add(bm, colour):
        m.add(rotate_y(bm, (x, 0, z), yaw), colour)

    add(box((x - 0.24, 0.42, z - 0.22), (x + 0.24, 0.49, z + 0.24)), NAVY)
    add(box((x - 0.22, 0.55, z - 0.3), (x + 0.22, 1.05, z - 0.24)), NAVY)
    add(box((x - 0.03, 0.45, z - 0.28), (x + 0.03, 0.6, z - 0.22)), BLACK)
    add(cyl(x, 0.1, 0.42, z, 0.025, 6), METAL)
    for a in range(5):
        leg = box((x - 0.02, 0.05, z), (x + 0.02, 0.09, z + 0.3))
        add(rotate_y(leg, (x, 0, z), 72 * a + 18), BLACK)


def filing_cabinet(m, x, z):
    m.add(box((x - 0.3, 0, z - 0.23), (x, 1.32, z + 0.23)), METAL)
    for k in range(4):
        y = 0.08 + 0.31 * k
        m.add(box((x - 0.305, y, z - 0.21), (x - 0.3, y + 0.28, z + 0.21)), CURB)
        m.add(box((x - 0.33, y + 0.2, z - 0.07), (x - 0.305, y + 0.22, z + 0.07)), DARK)
        m.add(box((x - 0.31, y + 0.23, z - 0.05), (x - 0.305, y + 0.27, z + 0.05)), WHITE)        # label card


def water_dispenser(m, x, z):
    m.add(box((x - 0.3, 0, z - 0.16), (x, 1.0, z + 0.16)), WHITE)
    m.add(box((x - 0.33, 0.62, z - 0.12), (x - 0.3, 0.8, z + 0.12)), METAL)                       # tap recess
    m.add(box((x - 0.36, 0.72, z - 0.08), (x - 0.31, 0.77, z - 0.03)), RED)
    m.add(box((x - 0.36, 0.72, z + 0.03), (x - 0.31, 0.77, z + 0.08)), SIGN_BLUE)
    m.add(box((x - 0.34, 0.5, z - 0.12), (x - 0.3, 0.52, z + 0.12)), DARK)                        # drip tray
    m.add(loft([((x - 0.15, 1.0, z), 0.04, 0.04), ((x - 0.15, 1.07, z), 0.05, 0.05), ((x - 0.15, 1.12, z), 0.13, 0.13),
                ((x - 0.15, 1.44, z), 0.13, 0.13), ((x - 0.15, 1.5, z), 0.08, 0.08)], 10), TARP_BLUE)
    m.add(cyl(x - 0.45, 0, 0.3, z + 0.05, 0.12, 6), DARK)                                          # waste bin


def far_wall(m):
    z = L - 0.003
    # Whiteboard with scribbles: the week's targets, a bar chart, a red underline.
    m.add(box((-1.1, 1.0, z - 0.03), (1.1, 2.15, z)), METAL)
    m.add(box((-1.05, 1.05, z - 0.035), (1.05, 2.1, z - 0.03)), WHITE)
    for k, (w, y) in enumerate(((0.9, 1.92), (0.6, 1.8), (0.75, 1.68), (0.5, 1.56))):
        m.add(box((-0.95, y, z - 0.04), (-0.95 + w, y + 0.025, z - 0.035)), SIGN_BLUE if k else RED)
    for k, hgt in enumerate((0.2, 0.32, 0.27, 0.45)):
        m.add(box((0.3 + 0.15 * k, 1.2, z - 0.04), (0.38 + 0.15 * k, 1.2 + hgt, z - 0.035)), SIGN_GREEN)
    m.add(box((-0.95, 1.25, z - 0.04), (0.0, 1.27, z - 0.035)), RED)
    m.add(box((-0.9, 1.0, z - 0.1), (0.9, 1.03, z - 0.03)), METAL)                                 # marker ledge
    # Wall clock above it, and a red banner across the top.
    m.add(loft([((0, 2.5, z), 0.2, 0.2), ((0, 2.5, z - 0.05), 0.2, 0.2)], 12, ref=(0, 1, 0)), BLACK)
    m.add(loft([((0, 2.5, z - 0.05), 0.17, 0.17), ((0, 2.5, z - 0.053), 0.17, 0.17)], 12, ref=(0, 1, 0)), WHITE)
    m.add(box((-0.008, 2.5, z - 0.058), (0.008, 2.64, z - 0.053)), BLACK)
    m.add(box((0.0, 2.492, z - 0.058), (0.1, 2.508, z - 0.053)), BLACK)                            # 3 o'clock
    m.add(box((-2.7, 2.62, z - 0.01), (-1.3, 2.88, z)), RED)
    for k in range(7):
        m.add(box((-2.6 + 0.19 * k, 2.71, z - 0.013), (-2.48 + 0.19 * k, 2.79, z - 0.01)), SIGN_YELLOW)
    # Little red altar to the god of wealth on the floor in the right corner.
    ax, az = W - 0.4, L - 0.35
    m.add(box((ax - 0.35, 0, az - 0.3), (ax + 0.35, 0.55, az + 0.3)), RED)
    m.add(box((ax - 0.37, 0.55, az - 0.32), (ax + 0.37, 0.6, az + 0.32)), SIGN_YELLOW)
    m.add(box((ax - 0.3, 0.6, az + 0.05), (ax + 0.3, 0.95, az + 0.3)), RED)
    m.add(box((ax - 0.2, 0.62, az + 0.0), (ax + 0.2, 0.9, az + 0.05)), SIGN_YELLOW)
    m.add(cyl(ax - 0.2, 0.6, 0.7, az - 0.15, 0.05, 6), SIGN_YELLOW)                                # incense pot
    m.add(loft([((ax + 0.2, 0.6, az - 0.15), 0.07, 0.07), ((ax + 0.2, 0.68, az - 0.15), 0.1, 0.1)], 6), WHITE)
    for k in range(3):
        m.add(fruit((ax + 0.2 + 0.05 * (k - 1), 0.71, az - 0.15 + 0.03 * (k % 2))), YELLOW if k % 2 else SIGN_GREEN)


def fruit(centre):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.04)
    bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
    return bm


def right_wall(m):
    x = W - 0.003
    filing_cabinet(m, x, 0.4)
    filing_cabinet(m, x, 0.88)
    water_dispenser(m, x, -0.25)
    # Split air conditioner high on the wall, a notice board with pinned sheets.
    m.add(box((x - 0.24, 2.45, -0.6), (x, 2.75, 0.4)), WHITE)
    m.add(box((x - 0.25, 2.47, -0.55), (x - 0.24, 2.52, 0.35)), METAL)
    m.add(box((x - 0.02, 1.3, 1.7), (x, 2.0, 2.9)), WOOD)
    for dz, dy, col in ((0.15, 0.1, WHITE), (0.55, 0.2, YELLOW), (0.85, 0.05, WHITE), (0.4, -0.25, MINT)):
        m.add(box((x - 0.025, 1.45 + 0.2 + dy, 1.7 + dz), (x - 0.02, 1.45 + 0.45 + dy, 1.7 + dz + 0.22)), col)
    # A tall potted plant by the door.
    m.add(loft([((x - 0.3, 0, -3.3), 0.16, 0.16), ((x - 0.3, 0.45, -3.3), 0.2, 0.2)], 8), STAIN)
    for k in range(5):
        a = math.radians(72 * k)
        c = (x - 0.3 + 0.12 * math.cos(a), 0.9 + 0.18 * k, -3.3 + 0.12 * math.sin(a))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.28, v.co.y * 0.16, v.co.z * 0.28)) + Vector(c)
        m.add(bm, LEAF if k % 2 else LEAF_DARK)
    m.add(cyl(x - 0.3, 0.45, 1.6, -3.3, 0.02, 4), WOOD)


def office_interior():
    m = Model("OfficeInterior")
    shell(m)
    windows(m)
    for (xc, zc), col in (((-1.75, -1.2), CREAM), ((-0.3, -1.2), CREAM), ((-1.75, 1.3), CREAM), ((-0.3, 1.3), CURB)):
        desk(m, xc, zc, col)
    for x, z, yaw in CHAIRS:
        chair(m, x, z, yaw)
    right_wall(m)
    far_wall(m)
    return m.build()


def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = office_interior()
    tris = len(obj.data.polygons)
    assert all(len(p.vertices) == 3 for p in obj.data.polygons)
    assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
    assert tris <= 8000, f"OfficeInterior is over its 8,000-triangle budget: {tris}"
    export(obj)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"OFFICE OfficeInterior: {tris} tris")


main()
