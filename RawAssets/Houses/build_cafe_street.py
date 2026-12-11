"""Builds the café street of level 3, the Wednesday date at sunset (Docs/plans/2026-11-12-level-streets.md, theme 3):
CafeHouseA..B and BoutiqueFront for the curb side, and StringLights, CafeChairSet, FlowerStand and PromenadeLamp for the
sidewalk and the promenade.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Houses/build_cafe_street.py [-- --preview <png dir>]

Uses the kit of build_tube_houses.py (same conventions: Unity coordinates, pivot at the bottom centre of the facade,
facade facing Unity +Z, every face on one swatch of Palette.png). Writes Assets/Art/Models/Houses/<Name>.fbx for the
houses and Assets/Art/Models/Props/<Name>.fbx for the props (pivot: base centre; StringLights: its left hook).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import (BLACK, CREAM, DEPTH, GLASS, METAL, PINK, RED, ROOF_TILE, SIGN_GREEN, TILE, YELLOW,   # noqa: E402
                               SIGN_YELLOW, STAIN, STOOL, WHITE, WOOD, House, Mesh)

DUSK = 27               # "Dusk orange"
BULB = 30               # "Raincoat yellow": the warmest, brightest yellow, for lit bulbs and lamp glass
PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
HOUSE_TRIS, PROP_TRIS = 600, 320      # Docs/art_direction.md §6: a house <= 600


def cafe_front(h, gh, sign, counter=WOOD):
    """An open café ground floor: folding glass doors pushed to the sides, a counter at the back, a board over it."""
    hw, xl, xr = h.hw, h.xl, h.xr
    ot, back = gh - 0.9, -2.6
    h.box((xl, 0, -DEPTH + 0.2), (xr, gh, back), GLASS)             # dark interior
    h.shop_shell(gh, ot, back)
    for x0, x1 in ((xl, xl + 0.4), (xr - 0.4, xr)):                 # folded doors
        h.box((x0, 0.12, -0.12), (x1, ot, 0.0), GLASS)
    h.box((xl + 0.3, 0.12, back), (xr - 0.3, 1.05, back + 0.6), counter)
    h.box((xl + 0.25, 1.05, back), (xr - 0.25, 1.12, back + 0.68), CREAM)
    h.box((-hw + 0.15, ot + 0.15, 0.1), (hw - 0.15, gh - 0.05, 0.24), sign, 0.02)       # name board
    h.box((-hw + 0.6, ot + 0.38, 0.24), (hw - 0.6, ot + 0.5, 0.25), CREAM)              # where the name goes


def cafe_a():
    """4 m, ground + 2, yellow: a coffee shop, a rail balcony with a pot, a louvred window, a plain parapet."""
    h = House("CafeHouseA", 4.0, YELLOW, CREAM, WOOD, BLACK)
    gh, fh = 3.6, 3.2
    top = gh + 2 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    cafe_front(h, gh, WOOD)
    h.pilasters(top)
    h.slab(gh)
    h.door_opening(gh, fh)
    h.rail_balcony(gh, 0.8, [(-1.4, 0.45, STOOL, True)])
    f = gh + fh
    h.slab(f)
    h.infill(f, fh, [(-0.9, 0.9, f + 0.9, f + 2.35)])
    h.louvres(-0.9, 0.9, f + 0.9, f + 2.35, 0.0, SIGN_GREEN)
    h.parapet(top, 0.8)
    return h


def cafe_b():
    """5 m, ground + 2, cream with beige trim: a tea shop, two arched windows, a balcony, a tiled roof over the front."""
    h = House("CafeHouseB", 5.0, CREAM, TILE, WOOD, BLACK)
    gh, fh = 3.7, 3.2
    top = gh + 2 * fh
    h.box((-h.hw, gh, -DEPTH), (h.hw, top, -0.05), h.side)
    cafe_front(h, gh, SIGN_GREEN, counter=STAIN)
    h.pilasters(top)
    h.slab(gh)
    h.infill(gh, fh, [(-1.9, -0.5, gh + 0.7, gh + 2.6), (0.5, 1.9, gh + 0.7, gh + 2.6)])
    for x0 in (-1.9, 0.5):
        h.arch_head(x0, x0 + 1.4, gh + 1.9)
    f = gh + fh
    h.slab(f)
    h.door_opening(f, fh)
    h.rail_balcony(f, 0.7, [(-1.9, 0.4, WOOD, True)])
    h.tile_slope(-h.hw - 0.1, h.hw + 0.1, (-1.6, top + 1.6), (0.5, top + 0.1), 3, ROOF_TILE)
    h.box((-h.hw, top, -1.75), (h.hw, top + 1.6, -1.6), h.side)                        # closes the roof behind
    return h


def boutique():
    """4 m, ground + 1, white: a clothes shop, a display window with two dresses, a fabric awning, a flower box."""
    h = House("BoutiqueFront", 4.0, WHITE, PINK, METAL, BLACK)
    gh, fh = 3.8, 3.3
    top = gh + fh
    hw, xl, xr = h.hw, h.xl, h.xr
    ot = gh - 0.8
    h.box((-hw, gh, -DEPTH), (hw, top, -0.05), h.side)
    h.shop_shell(gh, ot, -2.0)
    h.box((xl, 0, -DEPTH + 0.2), (xr, gh, -2.0), GLASS)
    h.box((xl, 0.12, -0.12), (0.6, 0.55, 0.0), h.trim)              # the display window's plinth, open above
    h.strip("y", 0.55, ot, 0.6, 0.0, 0.08, METAL)                   # the door's jamb
    for x, dress in ((-1.1, PINK), (-0.1, SIGN_YELLOW)):            # two dresses on stands
        h.box((x - 0.04, 0.55, -1.0), (x + 0.04, 1.0, -0.92), METAL)
        h.extrude([(-1.15, 1.0), (-0.75, 1.0), (-0.88, 1.75), (-1.02, 1.75)], "x", x - 0.28, x + 0.28, dress)
    h.box((-hw + 0.15, ot + 0.15, 0.1), (hw - 0.15, gh - 0.05, 0.22), PINK, 0.02)      # name board
    h.box((-hw + 0.6, ot + 0.35, 0.22), (hw - 0.6, ot + 0.45, 0.23), WHITE)
    h.awning(xl, xr, ot + 0.05, PINK, out=0.9, drop=0.4, courses=2)
    h.pilasters(top)
    h.slab(gh)
    h.window(gh, fh, -1.2, 1.2, 0.9, 2.5, mullions=2)
    h.box((-1.25, gh + 0.55, 0.12), (1.25, gh + 0.8, 0.42), WOOD)  # flower box
    for t, colour in enumerate((PINK, RED, SIGN_YELLOW, PINK)):
        h.blob((-0.9 + t * 0.6, gh + 0.88, 0.27), 0.17, (1.3, 0.8, 1.0), colour)
    h.parapet(top, 0.9, pediment=0.5)
    return h


def string_lights():
    """4 m wire sagging between two wall hooks (pivot at the left hook, spanning +X, 0.35 m out from the wall)."""
    m = Mesh("StringLights")
    L, sag, z, n = 4.0, 0.35, 0.35, 6
    pts = [(L * t / n, -sag * 4 * (t / n) * (1 - t / n)) for t in range(n + 1)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):                   # a ribbon facing the street, one quad per span
        House.quad(m, [(x0, y0 - 0.008, z), (x1, y1 - 0.008, z), (x1, y1 + 0.008, z), (x0, y0 + 0.008, z)], BLACK,
                   (0, 0, 1))
    for x in (0.0, L):
        m.box((x - 0.02, -0.02, 0.0), (x + 0.02, 0.02, z), STAIN)   # wall hooks
    for b in range(9):
        t = (b + 0.5) / 9
        x, y = L * t, -sag * 4 * t * (1 - t)
        m.box((x - 0.035, y - 0.12, z - 0.035), (x + 0.035, y - 0.03, z + 0.035), BULB)
    return m


def cafe_chair_set():
    """A small round table and two wooden chairs facing each other across it, along X."""
    m = Mesh("CafeChairSet")
    m.cylinder("y", 0.7, 0.74, 0.0, 0.0, 0.35, 8, WOOD)             # top (axis y: profile is (x, z))
    m.cylinder("y", 0.0, 0.7, 0.0, 0.0, 0.04, 4, BLACK)
    m.box((-0.22, 0.0, -0.22), (0.22, 0.03, 0.22), BLACK)
    for side in (-1, 1):
        x = side * 0.6
        m.box((x - 0.2, 0.42, -0.2), (x + 0.2, 0.46, 0.2), WOOD)    # seat
        bx = x + side * 0.18
        m.box((bx - 0.02, 0.46, -0.2), (bx + 0.02, 0.9, 0.2), WOOD)  # back
        for dx in (-0.17, 0.17):
            for dz in (-0.17, 0.17):
                m.strip("y", 0.0, 0.42, x + dx, dz, 0.035, BLACK)
    return m


def flower_stand():
    """A flower seller's stand against a wall: three wooden steps of metal buckets, a bunch in each."""
    m = Mesh("FlowerStand")
    m.extrude([(-0.5, 0.0), (0.5, 0.0), (0.5, 0.35), (0.1, 0.35), (0.1, 0.7), (-0.25, 0.7), (-0.25, 1.0),
               (-0.5, 1.0)], "x", -0.8, 0.8, WOOD)                   # stepped stand, front (+Z) lowest
    colours = (PINK, RED, SIGN_YELLOW, CREAM, DUSK, PINK, RED, CREAM)
    k = 0
    for y, z, xs in ((0.35, 0.3, (-0.5, 0.0, 0.5)), (0.7, -0.07, (-0.5, 0.0, 0.5)), (1.0, -0.37, (-0.3, 0.3))):
        for x in xs:
            m.cylinder("y", y, y + 0.22, x, z, 0.12, 4, METAL)
            m.blob((x, y + 0.36, z), 0.17, (1.0, 0.9, 1.0), colours[k % len(colours)])
            k += 1
    return m


def promenade_lamp():
    """A 3.4 m iron lamp post for the promenade, a lantern head with warm glass."""
    m = Mesh("PromenadeLamp")
    m.cylinder("y", 0.0, 0.35, 0.0, 0.0, 0.14, 6, BLACK)
    m.cylinder("y", 0.35, 3.0, 0.0, 0.0, 0.05, 6, BLACK)
    m.box((-0.16, 3.0, -0.16), (0.16, 3.05, 0.16), BLACK)
    m.box((-0.12, 3.05, -0.12), (0.12, 3.4, 0.12), BULB)            # the glass
    for dx in (-0.13, 0.13):
        for dz in (-0.13, 0.13):
            m.box((dx - 0.015, 3.05, dz - 0.015), (dx + 0.015, 3.4, dz + 0.015), BLACK)
    m.extrude([(-0.2, 3.4), (0.2, 3.4), (0.0, 3.6)], "x", -0.2, 0.2, BLACK)   # cap
    return m


BUILDINGS = [cafe_a, cafe_b, boutique]
PROPS = [string_lights, cafe_chair_set, flower_stand, promenade_lamp]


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
    print("CAFES " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        kit.preview(objs, argv[argv.index("--preview") + 1], {})


if __name__ == "__main__":
    main()
