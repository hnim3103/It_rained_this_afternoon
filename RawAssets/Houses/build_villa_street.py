"""Builds the quiet residential street of level 6, picking Lan up at dusk (Docs/plans/2026-11-12-level-streets.md,
theme 6; theme 7 reuses its houses): VillaA..C for the curb side, FarLowHouseA..B for the far bank, and StreetTree for
the sidewalks. Each villa's bougainvillea is part of it: only the villa knows which stretch of its wall is clear of the
gate.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Houses/build_villa_street.py [-- --preview <png dir>]

Uses the kit of build_tube_houses.py (same conventions: Unity coordinates, pivot at the bottom centre of the facade,
facade facing Unity +Z, every face on one swatch of Palette.png). A villa's "facade" at z = 0 is its front wall and
gate: the house stands behind a small yard, so the builder lines villas up with the tube houses. Writes
Assets/Art/Models/Houses/<Name>.fbx for the houses and Assets/Art/Models/Props/<Name>.fbx for the props (pivot: base
centre).
"""
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import (BLACK, CREAM, CURB, DEPTH, GLASS, LEAF, LEAF_DARK, METAL, MINT, PINK, RED,   # noqa: E402
                               ROOF_TILE, SIGN_BLUE, STAIN, TILE, WHITE, WOOD, YELLOW, House, Mesh)

KERB, TRUNK, SOIL = 40, 41, 42
PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
WALL = 1.7       # the front wall's height


def front_wall(h, gate_x0, gate_x1, colour, gate="folding"):
    """The wall along the sidewalk with its gate, and the tiled yard behind it."""
    hw = h.hw
    h.box((-hw + 0.1, 0.0, -h.yard), (hw - 0.1, 0.06, -0.2), TILE)                          # the yard
    for x0, x1 in ((-hw, gate_x0 - 0.15), (gate_x1 + 0.15, hw)):
        h.box((x0, 0.0, -0.2), (x1, WALL, 0.0), colour)
        h.box((x0 - 0.03, WALL, -0.24), (x1 + 0.03, WALL + 0.08, 0.04), h.trim)              # coping
    for x in (gate_x0 - 0.15, gate_x1):                                                       # gate posts
        h.box((x, 0.0, -0.25), (x + 0.15, WALL + 0.35, 0.05), h.trim, 0.02)
    for x0, x1 in ((-hw, -hw + 0.15), (hw - 0.15, hw)):                                       # the side walls
        h.box((x0, 0.0, -h.yard), (x1, WALL, -0.2), colour)
    if gate == "folding":                                                                     # a folding iron gate
        n = int((gate_x1 - gate_x0) / 0.16)
        for b in range(n + 1):
            h.strip("y", 0.0, WALL - 0.1, gate_x0 + (gate_x1 - gate_x0) * b / n, -0.1, 0.03, BLACK)
        for y in (0.1, WALL - 0.15):
            h.strip("x", gate_x0, gate_x1, -0.1, y, 0.06, BLACK)
    else:                                                                                     # a sliding steel gate
        h.box((gate_x0, 0.05, -0.14), (gate_x1, WALL - 0.1, -0.08), METAL)
        for k in range(1, 5):
            h.strip("x", gate_x0, gate_x1, -0.07, 0.05 + (WALL - 0.15) * k / 5, 0.03, STAIN)


def villa_front(h, z, gh, f1, top, door_x=0.0):
    """The house's front, set back to z behind the yard: wall, a dark doorway, two windows per floor, a balcony."""
    hw = h.hw
    h.box((-hw, 0.0, -DEPTH), (hw, top, z), h.wall)
    h.box((door_x - 0.75, 0.06, z), (door_x + 0.75, 2.4, z + 0.04), WOOD)                    # folding door
    h.strip("y", 0.06, 2.4, door_x, z + 0.05, 0.04, STAIN)
    h.box((door_x - 0.9, 2.4, z), (door_x + 0.9, 2.55, z + 0.1), h.trim)
    for x in (-hw + 0.9, hw - 0.9):
        if abs(x - door_x) < 1.6:
            continue
        h.box((x - 0.55, 0.9, z), (x + 0.55, 2.2, z + 0.04), GLASS)
        h.box((x - 0.62, 0.82, z), (x + 0.62, 0.9, z + 0.15), h.trim)
    h.box((-hw + 0.1, f1 - 0.2, z), (hw - 0.1, f1 + 0.05, z + 1.1), h.trim)                  # balcony slab
    h.box((-hw + 0.2, f1 + 0.05, z + 0.98), (hw - 0.2, f1 + 0.95, z + 1.08), h.wall)        # its low wall
    h.box((-hw + 0.15, f1 + 0.95, z + 0.94), (hw - 0.15, f1 + 1.02, z + 1.12), h.trim)
    h.box((-1.0, f1 + 0.05, z), (1.0, f1 + 2.4, z + 0.04), GLASS)                            # the upstairs door
    h.box((-1.08, f1 + 2.4, z), (1.08, f1 + 2.52, z + 0.1), h.trim)
    for x in (-hw + 0.8, hw - 0.8):
        h.plant(x, f1 + 1.02, z + 1.02, RED, False)


def bougainvillea(h, x):
    """A spill of magenta flowers over the wall top at x, 2 m along it, hanging down its street side."""
    for dx, y, z, r, c in ((-0.7, 0.25, -0.05, 0.4, LEAF_DARK), (0.0, 0.35, 0.0, 0.5, PINK), (0.7, 0.2, -0.05, 0.4, PINK),
                           (-0.35, -0.2, 0.25, 0.35, PINK), (0.4, -0.45, 0.25, 0.3, RED), (0.95, -0.15, 0.2, 0.3, LEAF)):
        h.blob((x + dx, WALL + y, z), r, (1.2, 0.8, 0.7), c)


def villa(name, width, wall, trim, yard, roof, gate, gate_x, colour_wall, flowers_x):
    h = House(name, width, wall, trim, METAL, BLACK)
    h.yard = yard
    gh, fh = 3.4, 3.2
    top = gh + fh
    front_wall(h, gate_x[0], gate_x[1], colour_wall, gate)
    bougainvillea(h, flowers_x)
    villa_front(h, -yard, gh, gh, top, door_x=(gate_x[0] + gate_x[1]) / 2)
    z = -yard
    if roof == "tile":                                                                        # a tiled roof over the front
        h.tile_slope(-h.hw - 0.2, h.hw + 0.2, (z - 2.6, top + 1.8), (z + 0.5, top + 0.1), 3, ROOF_TILE)
        h.box((-h.hw, top, z - 2.8), (h.hw, top + 1.85, z - 2.6), wall)
    else:                                                                                     # a flat roof and parapet
        h.box((-h.hw - 0.05, top, z - 0.1), (h.hw + 0.05, top + 0.8, z + 0.1), wall)
        h.box((-h.hw - 0.1, top + 0.8, z - 0.15), (h.hw + 0.1, top + 0.9, z + 0.15), trim)
        h.cylinder("y", top, top + 1.1, h.hw - 1.0, z - 2.0, 0.45, 8, METAL)                 # water tank
    return h


def villa_a():
    """6 m, yellow, a tiled roof, a folding iron gate, a scooter in the yard: Lan's street."""
    h = villa("VillaA", 6.0, YELLOW, WHITE, 3.4, "tile", "folding", (-1.6, 0.4), CREAM, 1.6)
    x, z = 1.6, -1.6                                                                          # the scooter
    h.box((x - 0.15, 0.25, z - 0.8), (x + 0.15, 0.7, z + 0.6), SIGN_BLUE)
    h.box((x - 0.12, 0.7, z - 0.6), (x + 0.12, 0.8, z + 0.1), BLACK)                         # seat
    h.box((x - 0.04, 0.7, z + 0.5), (x + 0.04, 1.05, z + 0.58), METAL)                        # steering column
    h.box((x - 0.3, 1.0, z + 0.48), (x + 0.3, 1.06, z + 0.56), BLACK)                         # handlebar
    for zz in (z - 0.65, z + 0.6):
        h.box((x - 0.05, 0.0, zz - 0.25), (x + 0.05, 0.5, zz + 0.25), BLACK)                  # wheels
    return h


def villa_b():
    """5 m, yellow, a flat roof with a water tank, a sliding steel gate."""
    return villa("VillaB", 5.0, YELLOW, CREAM, 3.0, "flat", "sliding", (-0.4, 1.6), WHITE, -1.4)


def villa_c():
    """7 m, cream, a tiled roof, a wide folding gate, a hedge along the wall."""
    h = villa("VillaC", 7.0, CREAM, WHITE, 3.6, "tile", "folding", (-2.4, 0.2), CREAM, 2.2)
    h.box((0.5, WALL + 0.08, -0.6), (1.1, WALL + 0.55, -0.25), LEAF_DARK)                    # hedge behind the wall
    return h


def far_low_house(name, width, wall):
    """Across the canal: a two-storey front with a tiled roof line, 1.5 m deep, no back."""
    h = House(name, width, wall, WHITE, METAL, BLACK)
    hw, top = h.hw, 6.2
    h.quad([(-hw, 0, 0), (hw, 0, 0), (hw, top, 0), (-hw, top, 0)], wall, (0, 0, 1))
    for x, n in ((-hw, (-1, 0, 0)), (hw, (1, 0, 0))):
        h.quad([(x, 0, -1.5), (x, 0, 0), (x, top, 0), (x, top, -1.5)], wall, n)
    h.quad([(-hw - 0.2, top, 0.5), (hw + 0.2, top, 0.5), (hw + 0.2, top + 1.6, -1.5), (-hw - 0.2, top + 1.6, -1.5)],
           ROOF_TILE, (0, 1, 1))
    h.quad([(-0.6, 0.0, 0.03), (0.6, 0.0, 0.03), (0.6, 2.3, 0.03), (-0.6, 2.3, 0.03)], WOOD, (0, 0, 1))
    for x in (-hw + 1.0, hw - 1.0):
        h.quad([(x - 0.5, 3.8, 0.03), (x + 0.5, 3.8, 0.03), (x + 0.5, 5.2, 0.03), (x - 0.5, 5.2, 0.03)], GLASS, (0, 0, 1))
    h.strip("x", -hw, hw, 0.05, 3.2, 0.25, WHITE)                                            # the floor band
    h.quad([(-hw, 0.0, 0.6), (hw, 0.0, 0.6), (hw, 1.6, 0.6), (-hw, 1.6, 0.6)], CREAM, (0, 0, 1))  # front wall
    return h


def street_tree():
    """The reference frame's street tree (measured on reference_hud.jpg, 10 m out, 2026-11-22): a dark trunk 0.27 m thick,
    nearly straight up to 3.9 m where one branch forks off, under an irregular crown of big faceted lobes in two greens
    from 4.3 m up, 4.4 m across, in a raised square planter 1.8 m wide with a light concrete rim. Pivot: the base, at the
    sidewalk's level."""
    from build_colonial_street import limb
    m = Mesh("StreetTree")
    m.soft_box((-0.9, 0.0, -0.9), (0.9, 0.2, 0.9), KERB, 0.025)                              # the planter's rim
    m.box((-0.78, 0.0, -0.78), (0.78, 0.21, 0.78), SOIL)
    bend, fork, top = (-0.06, 2.0, 0.02), (0.05, 3.9, 0.0), (0.15, 4.9, -0.05)                 # the trunk bows a little
    limb(m, (0.0, 0.0, 0.0), bend, 0.14, 0.12, 7, TRUNK)
    limb(m, bend, fork, 0.12, 0.1, 7, TRUNK)
    limb(m, fork, top, 0.1, 0.07, 6, TRUNK)
    limb(m, fork, (0.95, 4.75, -0.2), 0.07, 0.045, 6, TRUNK)                                   # the one side branch
    limb(m, (0.08, 4.3, 0.0), (-0.75, 5.0, 0.35), 0.06, 0.04, 6, TRUNK)
    rnd = random.Random(7)
    for x, y, z, r, c in ((0.1, 6.0, 0.0, 1.3, LEAF), (-1.15, 5.4, 0.3, 1.0, LEAF_DARK), (1.25, 5.5, -0.4, 1.1, LEAF),
                          (0.3, 5.2, 1.15, 0.95, LEAF_DARK), (-0.4, 5.3, -1.15, 0.95, LEAF), (1.0, 6.5, 0.7, 0.85, LEAF),
                          (-0.85, 6.7, -0.3, 0.9, LEAF_DARK), (0.2, 7.3, -0.2, 0.85, LEAF)):
        scale = Matrix.Diagonal((rnd.uniform(0.9, 1.15), rnd.uniform(0.9, 1.15), rnd.uniform(0.75, 0.9), 1.0))
        res = bmesh.ops.create_icosphere(m.bm, subdivisions=1, radius=r,
                                         matrix=Matrix.Translation(Vector(kit.to_blender((x, y, z)))) @ scale)
        for v in res["verts"]:                                                                 # lumpy, not a ball
            v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * r * 0.12
        m._tag({f for v in res["verts"] for f in v.link_faces}, c)
    return m


BUILDINGS = [villa_a, villa_b, villa_c,
             lambda: far_low_house("FarLowHouseA", 6.0, CREAM), lambda: far_low_house("FarLowHouseB", 7.0, YELLOW)]
PROPS = [street_tree]


def main():
    os.makedirs(kit.FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report = [], []
    for group, folder in ((BUILDINGS, kit.FBX_DIR), (PROPS, PROPS_DIR)):
        kit.FBX_DIR = folder                                       # kit.export writes there
        for make in group:
            obj = make().build()
            tris = len(obj.data.polygons)
            assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
            kit.export(obj)
            objs.append(obj)
            report.append(f"{obj.name}: {tris} tris")
    print("VILLAS " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        kit.preview(objs, argv[argv.index("--preview") + 1], {})


if __name__ == "__main__":
    main()
