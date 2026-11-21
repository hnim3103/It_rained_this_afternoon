"""Builds the eatery street of level 5, Friday noon and Tuấn's birthday (Docs/plans/2026-11-12-level-streets.md,
theme 5): EateryFrontA..B for the curb side, and TarpRoofLong, PlasticTableSet, Grill and DrinkCart for the sidewalk.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Houses/build_eatery_street.py [-- --preview <png dir>]

Uses the kit of build_tube_houses.py (same conventions: Unity coordinates, pivot at the bottom centre of the facade,
facade facing Unity +Z, every face on one swatch of Palette.png). Writes Assets/Art/Models/Houses/<Name>.fbx for the
houses and Assets/Art/Models/Props/<Name>.fbx for the props (pivot: base centre, front facing +Z; TarpRoofLong: the
bottom centre of the wall it hangs from, like the houses). EateryFrontA carries the sign atlas's SignComTam on brackets
(StreetSegmentBuilder.HouseSigns holds its mount).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import (BLACK, CREAM, DEPTH, GLASS, METAL, RED, ROOF_TILE, SIGN_BLUE, SIGN_GREEN,   # noqa: E402
                               SIGN_YELLOW, STAIN, STOOL, TARP_BLUE, TARP_ORANGE, WHITE, WOOD, YELLOW, House, Mesh)

PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
HOUSE_TRIS, PROP_TRIS = 600, 240      # Docs/art_direction.md §6: a house <= 600


def eatery_shell(h, gh, ot, back):
    """An open ground floor blackened by years of cooking: dark interior, a sooty lintel, a table inside."""
    h.box((h.xl, 0, -DEPTH + 0.2), (h.xr, gh, back), GLASS)
    h.shop_shell(gh, ot, back)
    h.box((h.xl, ot, 0.0), (h.xr, gh, 0.02), STAIN)                 # soot over the opening
    for x in (h.xr - 0.9,):                                         # a table inside
        h.box((x - 0.35, 0.55, back + 0.6), (x + 0.35, 0.6, back + 1.2), STOOL)
        h.box((x - 0.05, 0.12, back + 0.85), (x + 0.05, 0.55, back + 0.95), STOOL)


def eatery_a():
    """4 m, ground + 2, cream gone grey: a cơm tấm shop, the grill counter at the front, the sign on brackets."""
    h = House("EateryFrontA", 4.0, CREAM, STAIN, METAL, BLACK, side=STAIN)
    gh, fh = 3.6, 3.2
    top = gh + 2 * fh
    ot = gh - 1.0
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    eatery_shell(h, gh, ot, -3.0)
    xl = h.xl
    h.box((xl, 0.12, -0.7), (xl + 1.4, 0.95, -0.05), METAL)         # the cooking counter
    h.cylinder("y", 0.95, 1.3, xl + 0.4, -0.4, 0.22, 6, STAIN)      # rice pot
    h.box((xl + 0.8, 0.95, -0.6), (xl + 1.35, 1.05, -0.2), BLACK)   # the grill on it
    h.sign_mount("SignComTam", ot + 0.3)
    h.pilasters(top)
    for n in range(2):
        f = gh + n * fh
        h.slab(f)
        h.window(f, fh, -0.95, 0.95, 0.9, 2.35, awning=ROOF_TILE if n == 0 else None)
    h.parapet(top, 0.9)
    return h


def eatery_b():
    """5 m, ground + 1, yellow: a beer-and-snail shop (quán ốc), crates of beer stacked inside, a green painted board."""
    h = House("EateryFrontB", 5.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.8, 3.3
    top = gh + fh
    ot = gh - 0.9
    hw, xl, xr = h.hw, h.xl, h.xr
    h.box((-hw, gh, -DEPTH), (hw, top, -0.05), h.side)
    eatery_shell(h, gh, ot, -3.2)
    for k, colour in enumerate((SIGN_GREEN, SIGN_GREEN, SIGN_YELLOW, SIGN_GREEN)):    # beer crates by the door
        y = 0.12 + k * 0.3
        h.box((xr - 0.8, y, -0.9), (xr - 0.2, y + 0.29, -0.5), colour)
    h.box((xl + 0.1, 0.12, -3.2), (xl + 0.8, 1.9, -2.6), WHITE)     # the drinks fridge
    h.box((xl + 0.15, 0.3, -2.6), (xl + 0.75, 1.8, -2.58), SIGN_BLUE)
    h.box((-hw + 0.15, ot + 0.15, 0.1), (hw - 0.15, gh - 0.05, 0.24), SIGN_GREEN, 0.02)   # painted board
    h.box((-hw + 0.6, ot + 0.38, 0.24), (hw - 0.6, ot + 0.52, 0.25), CREAM)              # where the name goes
    h.box((hw - 1.2, ot + 0.25, 0.24), (hw - 0.5, ot + 0.62, 0.25), RED)                 # the beer's logo
    h.pilasters(top)
    h.slab(gh)
    h.infill(gh, fh, [(-1.9, 1.9, gh + 0.9, gh + 2.4)])
    h.louvres(-1.9, 1.9, gh + 0.9, gh + 2.4, 0.0, SIGN_GREEN, leaves=4)
    h.parapet(top, 1.0, pediment=0.6)
    return h


def tarp_roof_long():
    """A 4.4 m tarp roof hung from the wall at 2.85 m, sloping out 2.4 m over the sidewalk to two front poles."""
    m = Mesh("TarpRoofLong")
    hw, out, hi, lo = 2.2, 2.4, 2.85, 2.3   # under the shop signs (their bottoms are at 2.9 m and up)
    m.extrude([(0.05, hi), (out, lo), (out, lo - 0.04), (0.05, hi - 0.04)], "x", -hw, hw, TARP_BLUE)
    m.box((-hw, lo - 0.3, out - 0.02), (hw, lo - 0.02, out + 0.02), TARP_ORANGE)        # the valance
    m.box((-hw, hi - 0.06, 0.0), (hw, hi + 0.02, 0.08), METAL)                          # batten on the wall
    for x in (-hw + 0.1, hw - 0.1):
        m.strip("y", 0.0, lo, x, out - 0.1, 0.05, METAL)
    return m


def plastic_table_set():
    """A low red plastic table and four blue stools round it: the quán nhậu kit, cheap enough to line a sidewalk."""
    m = Mesh("PlasticTableSet")
    m.box((-0.35, 0.5, -0.3), (0.35, 0.55, 0.3), STOOL)
    m.box((-0.3, 0.0, -0.25), (0.3, 0.5, -0.21), STOOL)              # two slab legs
    m.box((-0.3, 0.0, 0.21), (0.3, 0.5, 0.25), STOOL)
    for x, z in ((-0.6, 0.0), (0.6, 0.0), (0.0, -0.55), (0.0, 0.55)):
        m.box((x - 0.14, 0.0, z - 0.14), (x + 0.14, 0.32, z + 0.14), SIGN_BLUE)
    m.box((-0.1, 0.55, -0.05), (0.0, 0.7, 0.05), SIGN_GREEN)         # a beer bottle
    m.box((0.12, 0.55, 0.0), (0.2, 0.65, 0.08), WHITE)               # an ice glass
    return m


def grill():
    """A charcoal brazier on a stand, its grate full of skewers."""
    m = Mesh("Grill")
    for x, z in ((-0.25, -0.15), (0.25, -0.15), (0.0, 0.2)):
        m.strip("y", 0.0, 0.45, x, z, 0.04, BLACK)
    m.cylinder("y", 0.45, 0.65, 0.0, 0.0, 0.32, 8, STAIN)
    m.box((-0.3, 0.6, -0.2), (0.3, 0.62, 0.2), TARP_ORANGE)          # coals
    for k in range(5):
        x = -0.24 + k * 0.12
        m.box((x - 0.015, 0.66, -0.3), (x + 0.015, 0.68, 0.3), METAL)
    m.box((-0.2, 0.68, -0.12), (0.2, 0.72, 0.12), WOOD)              # what is on it
    return m


def drink_cart():
    """A drinks cart: a blue box on two wheels, a styrofoam cool box, a crate of bottles, an umbrella pole."""
    m = Mesh("DrinkCart")
    m.box((-0.7, 0.3, -0.35), (0.7, 0.95, 0.35), SIGN_BLUE, 0.02)
    m.box((-0.65, 0.4, 0.35), (0.65, 0.85, 0.37), SIGN_YELLOW)
    m.box((-0.5, 0.55, 0.37), (0.5, 0.67, 0.38), WHITE)              # where "NƯỚC MÁT" goes
    m.box((-0.65, 0.95, -0.3), (0.0, 1.35, 0.3), WHITE)              # cool box
    m.box((0.1, 0.95, -0.25), (0.6, 1.2, 0.25), SIGN_GREEN)          # bottle crate
    for k in range(3):
        m.box((0.18 + k * 0.15, 1.2, -0.05), (0.24 + k * 0.15, 1.42, 0.01), SIGN_GREEN)
    for x in (-0.45, 0.45):
        m.cylinder("z", -0.4, -0.36, x, 0.22, 0.22, 8, BLACK)
        m.cylinder("z", 0.36, 0.4, x, 0.22, 0.22, 8, BLACK)
    m.box((-0.9, 0.8, -0.03), (-0.7, 0.85, 0.03), METAL)             # handle
    return m


BUILDINGS = [eatery_a, eatery_b]
PROPS = [tarp_roof_long, plastic_table_set, grill, drink_cart]


def main():
    os.makedirs(kit.FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report, mounts = [], [], {}
    for group, folder in ((BUILDINGS, kit.FBX_DIR), (PROPS, PROPS_DIR)):
        kit.FBX_DIR = folder                                       # kit.export writes there
        for make in group:
            piece = make()
            obj = piece.build()
            tris = len(obj.data.polygons)
            limit = PROP_TRIS if group is PROPS else HOUSE_TRIS
            assert tris <= limit, f"{obj.name}: {tris} tris, over {limit}"
            assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
            kit.export(obj)
            objs.append(obj)
            report.append(f"{obj.name}: {tris} tris")
            if hasattr(piece, "sign"):
                mounts[obj.name] = piece.sign
                report[-1] += f", {piece.sign[0]} at {piece.sign[1]} x{piece.sign[2]}"
    print("EATERIES " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        kit.preview(objs, argv[argv.index("--preview") + 1], mounts)


if __name__ == "__main__":
    main()
