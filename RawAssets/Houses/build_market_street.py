"""Builds the market street of level 4, the Thursday rush hour home (Docs/plans/2026-11-12-level-streets.md, theme 4):
HemGateSmall for the curb side (an alley's gate between the tube houses), and MarketStallA..B, CrateStack and
CaneJuiceCart for the sidewalk.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Houses/build_market_street.py [-- --preview <png dir>]

Uses the kit of build_tube_houses.py (same conventions: Unity coordinates, pivot at the bottom centre of the facade,
facade facing Unity +Z, every face on one swatch of Palette.png). Writes Assets/Art/Models/Houses/HemGateSmall.fbx and
Assets/Art/Models/Props/<Name>.fbx for the props (pivot: base centre, front facing +Z: the builder turns it to the road).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import (BLACK, CREAM, CURB, DEPTH, LEAF, LEAF_DARK, METAL, PINK, RED,   # noqa: E402
                               SIGN_BLUE, SIGN_GREEN, SIGN_YELLOW, STAIN, STOOL, TARP_BLUE, TARP_ORANGE, WOOD, YELLOW,
                               House, Mesh)

PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
HOUSE_TRIS, PROP_TRIS = 600, 360      # Docs/art_direction.md §6: a house <= 600


def hem_gate():
    """2.8 m: the steel arch over a hẻm's mouth, its blue name board, the alley running back past washing to a door."""
    h = House("HemGateSmall", 2.8, STAIN, CREAM, METAL, BLACK)
    hw = h.hw
    h.box((-hw, 0, -DEPTH), (hw, 0.04, 0.3), CURB)                              # the alley's concrete
    for x0, x1 in ((-hw, -hw + 0.15), (hw - 0.15, hw)):                         # the neighbours' side walls
        h.box((x0, 0, -DEPTH), (x1, 4.2, -0.3), h.wall)
    h.box((-hw + 0.15, 0, -DEPTH), (hw - 0.15, 4.8, -DEPTH + 0.2), CREAM)       # the house at the end
    h.box((-0.5, 0.04, -DEPTH + 0.2), (0.5, 2.2, -DEPTH + 0.25), WOOD)          # its door
    for x in (-hw + 0.2, hw - 0.2):                                             # the gate's posts
        h.box((x - 0.1, 0, 0.0), (x + 0.1, 5.3, 0.2), METAL, 0.02)
    h.box((-hw - 0.05, 4.3, -0.02), (hw + 0.05, 5.6, 0.22), BLACK, 0.02)        # the arch's board
    h.box((-hw + 0.1, 4.42, 0.22), (hw - 0.1, 5.48, 0.26), SIGN_BLUE)
    h.box((-0.9, 4.85, 0.26), (0.9, 5.05, 0.27), CREAM)                         # where "HẺM ..." goes
    h.box((-0.3, 5.6, 0.05), (0.3, 5.9, 0.15), RED)                             # a crest on top
    h.clothes_line(-hw + 0.15, hw - 0.15, 3.1, -3.5, [PINK, SIGN_BLUE, CREAM, YELLOW])
    for z in (-1.5, -6.0):                                                      # wires across the alley
        h.strip("x", -hw + 0.15, hw - 0.15, z, 3.9 + (z + 6.0) * 0.05, 0.015, BLACK)
    h.box((0.6, 0.04, -5.5), (1.2, 0.5, -4.9), TARP_BLUE)                       # a water jar, a pot
    h.cylinder("y", 0.04, 0.5, -0.9, -7.5, 0.25, 6, STAIN)
    return h


def stall_table(m, w, d, h, colour):
    """A trestle table of width w (X) and depth d (Z), its top at height h."""
    m.box((-w / 2, h - 0.05, -d / 2), (w / 2, h, d / 2), colour)
    for x in (-w / 2 + 0.08, w / 2 - 0.08):
        m.extrude([(-d / 2 + 0.05, 0.0), (-d / 2 + 0.1, 0.0), (d / 2 - 0.05, h - 0.05), (d / 2 - 0.1, h - 0.05)],
                  "x", x - 0.03, x + 0.03, METAL)
        m.extrude([(d / 2 - 0.1, 0.0), (d / 2 - 0.05, 0.0), (-d / 2 + 0.1, h - 0.05), (-d / 2 + 0.05, h - 0.05)],
                  "x", x - 0.03, x + 0.03, METAL)


def tarp(m, w, d, front, back, colour, poles=METAL):
    """A sloped tarp on four poles, high at the back (-Z), low over the front (+Z)."""
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        m.strip("y", 0.0, back, x, -d / 2 + 0.05, 0.05, poles)
        m.strip("y", 0.0, front, x, d / 2 - 0.05, 0.05, poles)
    m.extrude([(-d / 2 - 0.1, back), (d / 2 + 0.25, front - 0.05), (d / 2 + 0.25, front - 0.1), (-d / 2 - 0.1, back - 0.05)],
              "x", -w / 2 - 0.1, w / 2 + 0.1, colour)
    m.box((-w / 2 - 0.1, front - 0.35, d / 2 + 0.2), (w / 2 + 0.1, front - 0.08, d / 2 + 0.25), colour)   # the valance


def market_stall_a():
    """3 m: a fruit stall under a blue tarp, crates of mango, dragon fruit, oranges and greens on a trestle."""
    m = Mesh("MarketStallA")
    w, d = 3.0, 1.4
    stall_table(m, w, d, 0.8, WOOD)
    tarp(m, w, d, 2.1, 2.5, TARP_BLUE)
    for t, fruit in enumerate((SIGN_YELLOW, PINK, TARP_ORANGE, LEAF)):
        x = -1.1 + t * 0.73
        m.box((x - 0.32, 0.8, -0.45), (x + 0.32, 0.98, 0.45), WOOD if t % 2 else SIGN_BLUE)    # a crate
        m.blob((x - 0.12, 1.03, 0.1), 0.17, (1.2, 0.6, 1.0), fruit)
        m.blob((x + 0.13, 1.03, -0.15), 0.17, (1.2, 0.6, 1.0), fruit)
    m.box((-0.3, 0.0, -0.6), (0.3, 0.45, -0.25), STOOL)                                         # baskets under it
    m.box((0.5, 0.0, -0.55), (1.1, 0.3, -0.05), STAIN)
    m.box((1.0, 1.5, 0.5), (1.3, 1.62, 0.62), METAL)                                            # a hanging scale
    m.strip("y", 1.62, 2.1, 1.15, 0.56, 0.01, BLACK)
    return m


def market_stall_b():
    """2.4 m: a vegetable seller's low baskets on the ground under an orange umbrella, a stool for her."""
    m = Mesh("MarketStallB")
    for x, z, veg in ((-0.75, 0.15, LEAF), (0.0, 0.25, LEAF_DARK), (0.75, 0.1, RED), (-0.35, -0.5, TARP_ORANGE)):
        m.cylinder("y", 0.0, 0.25, x, z, 0.36, 8, WOOD)                                         # a flat basket
        m.blob((x, 0.28, z), 0.3, (1.0, 0.3, 1.0), veg)
    m.box((0.6, 0.0, -0.75), (0.9, 0.3, -0.45), STOOL)
    m.strip("y", 0.0, 2.2, 0.3, -0.85, 0.05, METAL)                                             # the umbrella
    for (ax, az), (bx, bz) in (((-1.3, -1.85), (1.9, -1.85)), ((1.9, -1.85), (1.9, 0.6)), ((1.9, 0.6), (-1.3, 0.6)),
                               ((-1.3, 0.6), (-1.3, -1.85))):
        House.quad(m, [(0.3, 2.45, -0.85), (bx, 1.95, bz), (ax, 1.95, az)], TARP_ORANGE, (0, 1, 0))
        House.quad(m, [(0.3, 2.43, -0.85), (ax, 1.93, az), (bx, 1.93, bz)], TARP_ORANGE, (0, -1, 0))
    return m


def crate_stack():
    """Plastic market crates, two stacks and one on the ground beside them."""
    m = Mesh("CrateStack")
    for x, z, n, colours in ((-0.3, 0.0, 3, (STOOL, SIGN_BLUE, STOOL)), (0.32, 0.05, 2, (SIGN_GREEN, SIGN_YELLOW)),
                             (0.95, -0.1, 1, (SIGN_BLUE,))):
        for k in range(n):
            y = k * 0.3
            m.box((x - 0.28, y, z - 0.2), (x + 0.28, y + 0.29, z + 0.2), colours[k])
            m.box((x - 0.2, y + 0.1, z + 0.2), (x + 0.2, y + 0.2, z + 0.21), BLACK)            # the hand hole
    return m


def cane_juice_cart():
    """A sugar-cane juice cart (nước mía): an open case of cane on a steel body, the red press wheel, two wheels."""
    m = Mesh("CaneJuiceCart")
    m.box((-0.75, 0.35, -0.35), (0.75, 1.0, 0.35), METAL, 0.02)                                 # body
    m.box((-0.72, 0.4, 0.35), (0.72, 0.95, 0.37), SIGN_GREEN)                                   # its front panel
    m.box((-0.55, 0.6, 0.37), (0.55, 0.72, 0.38), CREAM)                                        # where "NƯỚC MÍA" goes
    for x in (-0.72, 0.07):                                                                     # the case's frame
        m.strip("y", 1.0, 1.55, x, 0.33, 0.04, METAL)
    m.box((-0.75, 1.55, -0.35), (0.1, 1.59, 0.35), METAL)
    for k in range(5):                                                                          # cane lying in it
        m.box((-0.72, 1.02 + k * 0.06, -0.3 + k * 0.1), (0.07, 1.07 + k * 0.06, -0.26 + k * 0.1), LEAF)
    m.box((0.2, 1.0, -0.25), (0.7, 1.45, 0.25), METAL)                                          # the press
    m.cylinder("z", 0.25, 0.3, 0.45, 1.5, 0.3, 8, RED)                                          # its wheel
    m.box((0.55, 1.0, 0.25), (0.65, 1.15, 0.35), CREAM)                                         # a cup
    for x in (-0.5, 0.5):
        m.cylinder("z", -0.4, -0.36, x, 0.25, 0.25, 8, BLACK)                                   # wheels
        m.cylinder("z", 0.36, 0.4, x, 0.25, 0.25, 8, BLACK)
    m.box((-0.95, 0.85, -0.03), (-0.75, 0.9, 0.03), METAL)                                      # handle
    return m


BUILDINGS = [hem_gate]
PROPS = [market_stall_a, market_stall_b, crate_stack, cane_juice_cart]


def main():
    os.makedirs(kit.FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report = [], []
    for group, folder in ((BUILDINGS, kit.FBX_DIR), (PROPS, PROPS_DIR)):
        kit.FBX_DIR = folder                                       # kit.export writes there
        for make in group:
            obj = make().build()
            tris = len(obj.data.polygons)
            limit = PROP_TRIS if group is PROPS else HOUSE_TRIS
            assert tris <= limit, f"{obj.name}: {tris} tris, over {limit}"
            assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
            kit.export(obj)
            objs.append(obj)
            report.append(f"{obj.name}: {tris} tris")
    print("MARKET " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        kit.preview(objs, argv[argv.index("--preview") + 1], {})


if __name__ == "__main__":
    main()
