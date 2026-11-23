"""Builds the business street of level 2 (Docs/plans/2026-11-12-level-streets.md, theme 2): OfficeBlockA..C and
GlassShopFront for the curb side, FarOfficeA..B for the far bank, and BusShelter, PlanterBox and Bench for the sidewalk.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Houses/build_office_blocks.py [-- --preview <png dir>]

Uses the kit of build_tube_houses.py (same conventions: Unity coordinates, pivot at the bottom centre of the facade,
facade facing Unity +Z, every face on one swatch of Palette.png). Writes Assets/Art/Models/Houses/<Name>.fbx for the
buildings and Assets/Art/Models/Props/<Name>.fbx for the sidewalk pieces (pivot: base centre).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import (BLACK, BLUEGREY, CREAM, CURB, DEPTH, GLASS, LEAF, LEAF_DARK, METAL, RED,   # noqa: E402
                               SIGN_BLUE, SIGN_GREEN, SIGN_YELLOW, STAIN, TILE, WHITE, WOOD, House, Mesh)

SKY = 24                # "Sky clear": glass that mirrors the sky
PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
HOUSE_TRIS, FAR_TRIS, PROP_TRIS = 600, 120, 200      # Docs/art_direction.md §6: a house <= 600


def glass_wall(h, x0, x1, y0, y1, cols, z=0.04, tint=SKY):
    """A sheet of glass with upright mullions."""
    h.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tint, (0, 0, 1))
    for c in range(1, cols):
        h.strip("y", y0, y1, x0 + (x1 - x0) * c / cols, z + 0.03, 0.07, METAL)


def lobby(h, gh, sign, door=2.4):
    """Ground floor: a glazed lobby set back under a canopy, a dark double door, a sign band over it."""
    hw, xl, xr = h.hw, h.xl, h.xr
    back, ot, z = -2.0, gh - 1.2, -0.4
    h.box((xl, 0, -DEPTH + 0.2), (xr, gh, back), GLASS)             # dark interior
    h.box((-hw, 0, -DEPTH), (xl, gh, 0), h.side)                    # side walls
    h.box((xr, 0, -DEPTH), (hw, gh, 0), h.side)
    h.box((xl, ot, back), (xr, gh, 0), h.wall)                      # lintel
    h.box((xl, 0, back), (xr, 0.12, 0.05), TILE)                    # floor
    h.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.45), CURB)        # step
    glass_wall(h, xl, xr, 0.12, ot, max(2, round((xr - xl) / 1.3)), z)
    h.box((-door / 2, 0.12, z), (door / 2, 2.5, z + 0.07), GLASS)   # the doors
    h.strip("y", 0.12, 2.5, 0.0, z + 0.09, 0.05, METAL)
    h.box((-door / 2 - 0.08, 2.5, z), (door / 2 + 0.08, 2.62, z + 0.1), METAL)
    h.box((-door / 2 - 0.7, ot - 0.16, 0.0), (door / 2 + 0.7, ot, 1.5), h.trim, 0.03)      # canopy
    sy0, sy1 = ot + 0.3, gh + 0.05
    h.box((-hw + 0.05, sy0, 0.1), (hw - 0.05, sy1, 0.3), BLACK, 0.03)                      # sign band
    h.box((-hw + 0.15, sy0 + 0.08, 0.3), (hw - 0.15, sy1 - 0.08, 0.34), sign)
    h.box((-hw + 0.5, sy0 + 0.3, 0.34), (hw - 0.5, sy0 + 0.42, 0.35), CREAM)               # where the name goes


def body(h, top):
    h.box((-h.hw, 0, -DEPTH), (h.hw, top, -0.05), h.side)


def roof_plant(h, top, x, w):
    """Chiller boxes behind the parapet: the roofline of an office, not of a house."""
    h.box((x, top, -4.0), (x + w, top + 1.3, -1.6), METAL, 0.03)
    h.box((x + w + 0.4, top, -3.4), (x + w + 1.5, top + 0.8, -2.2), STAIN)


def office_a():
    """8 m, ground + 5: a curtain wall of sky glass between grey piers, a white band at every floor."""
    h = House("OfficeBlockA", 8.0, BLUEGREY, WHITE, METAL, BLACK)
    gh, fh, floors = 4.4, 3.4, 5
    top = gh + floors * fh
    body(h, top)
    lobby(h, gh, SIGN_BLUE)
    h.pilasters(top)
    for n in range(floors):
        f = gh + n * fh
        h.box((h.xl, f - 0.25, -0.05), (h.xr, f + 0.45, 0.12), h.trim)          # spandrel
        glass_wall(h, h.xl, h.xr, f + 0.45, f + fh - 0.25, 6, tint=GLASS if n == 2 else SKY)
    h.parapet(top, 0.9)
    roof_plant(h, top, -2.8, 2.2)
    return h


def office_b():
    """10 m, ground + 3: a bank, cream bands and ribbon windows, an ATM booth by the door."""
    h = House("OfficeBlockB", 10.0, CREAM, STAIN, METAL, BLACK)
    gh, fh, floors = 4.2, 3.4, 3
    top = gh + floors * fh
    body(h, top)
    lobby(h, gh, RED, door=2.0)
    h.pilasters(top)
    for n in range(floors):
        f = gh + n * fh
        h.slab(f, depth=0.22)
        h.infill(f, fh, [(h.xl + 0.35, h.xr - 0.35, f + 1.0, f + 2.55)])
        for c in range(1, 7):
            x = h.xl + 0.35 + (h.xr - h.xl - 0.7) * c / 7
            h.strip("y", f + 1.0, f + 2.55, x, 0.02, 0.07, METAL)
    h.box((h.xr - 1.7, 0.12, -0.38), (h.xr - 0.2, 2.4, 0.05), WHITE, 0.03)       # ATM booth
    h.box((h.xr - 1.7, 2.4, -0.38), (h.xr - 0.2, 2.75, 0.1), SIGN_BLUE)
    h.box((h.xr - 1.3, 1.0, 0.05), (h.xr - 0.6, 1.6, 0.08), GLASS)
    h.parapet(top, 1.1, pediment=0.6)
    roof_plant(h, top, 1.0, 2.0)
    return h


def office_c():
    """6 m, ground + 7: a slim tower, white fins up the whole front, a green crown where the logo sits."""
    h = House("OfficeBlockC", 6.0, WHITE, BLUEGREY, METAL, BLACK)
    gh, fh, floors = 4.4, 3.3, 7
    top = gh + floors * fh
    body(h, top)
    lobby(h, gh, SIGN_GREEN, door=1.8)
    h.pilasters(top)
    glass_wall(h, h.xl, h.xr, gh, top, 1)
    for n in range(floors):
        f = gh + n * fh
        h.box((h.xl, f - 0.2, -0.05), (h.xr, f + 0.2, 0.1), h.trim)
    for c in range(1, 5):
        x = h.xl + (h.xr - h.xl) * c / 5
        h.box((x - 0.09, gh + 0.2, 0.0), (x + 0.09, top, 0.4), WHITE)             # fin
    h.parapet(top, 0.6)
    h.box((-h.hw, top + 0.7, -3.0), (h.hw, top + 2.5, 0.1), SIGN_GREEN, 0.04)     # crown
    h.box((-1.6, top + 1.2, 0.1), (1.6, top + 2.0, 0.14), WHITE)
    return h


def glass_shop():
    """5 m, ground + 1: a phone shop, all glass below with display plinths, a billboard for a front above."""
    h = House("GlassShopFront", 5.0, WHITE, METAL, METAL, BLACK)
    gh, fh = 4.0, 3.4
    top = gh + fh
    hw, xl, xr = h.hw, h.xl, h.xr
    body(h, top)
    h.box((xl, 0, -DEPTH + 0.2), (xr, gh, -3.0), GLASS)
    h.box((-hw, 0, -DEPTH), (xl, gh, 0), h.side)
    h.box((xr, 0, -DEPTH), (hw, gh, 0), h.side)
    h.box((xl, gh - 0.5, -3.0), (xr, gh, 0), WHITE)                               # bright ceiling
    h.box((xl, 0, -3.0), (xr, 0.12, 0.05), WHITE)
    h.box((xl - 0.1, 0, 0.05), (xr + 0.1, 0.06, 0.4), CURB)
    for t, colour in enumerate((SIGN_YELLOW, SIGN_BLUE, RED)):                    # display plinths
        x = xl + 0.5 + t * 1.3
        h.box((x, 0.12, -1.6), (x + 0.8, 1.0, -0.9), WHITE, 0.03)
        h.box((x + 0.2, 1.0, -1.4), (x + 0.6, 1.5, -1.3), colour)
    h.strip("y", 0.12, gh - 0.5, xl + (xr - xl) * 0.66, -0.05, 0.07, METAL)      # the door's jamb
    h.pilasters(top)
    h.slab(gh)
    h.box((xl, gh + 0.04, -0.05), (xr, top, 0.12), WHITE)
    h.box((xl + 0.2, gh + 0.5, 0.12), (xr - 0.2, top - 0.5, 0.3), BLACK, 0.03)    # billboard
    h.box((xl + 0.3, gh + 0.6, 0.3), (xr - 0.3, top - 0.6, 0.34), SIGN_YELLOW)
    h.box((xl + 0.7, gh + 1.3, 0.34), (xr - 0.7, gh + 1.6, 0.35), BLACK)
    h.parapet(top, 0.7)
    return h


def far_office(name, width, floors, wall, tint):
    """Across the canal: a 2 m deep front with no back, floor bands and one sheet of glass."""
    h = House(name, width, wall, WHITE, METAL, BLACK)
    gh, fh = 4.4, 3.4
    top = gh + floors * fh
    hw = h.hw
    h.quad([(-hw, 0, 0), (hw, 0, 0), (hw, top, 0), (-hw, top, 0)], wall, (0, 0, 1))
    for x, n in ((-hw, (-1, 0, 0)), (hw, (1, 0, 0))):
        h.quad([(x, 0, -2.0), (x, 0, 0), (x, top, 0), (x, top, -2.0)], wall, n)
    h.quad([(-hw + 0.4, gh, 0.03), (hw - 0.4, gh, 0.03), (hw - 0.4, top - 0.5, 0.03), (-hw + 0.4, top - 0.5, 0.03)],
           tint, (0, 0, 1))
    h.quad([(-hw + 0.4, 0.2, 0.03), (hw - 0.4, 0.2, 0.03), (hw - 0.4, gh - 1.2, 0.03), (-hw + 0.4, gh - 1.2, 0.03)],
           GLASS, (0, 0, 1))
    for n in range(floors):
        h.strip("x", -hw + 0.4, hw - 0.4, 0.06, gh + n * fh, 0.5, WHITE)
    for c in range(1, int(width / 2)):
        # 1 cm behind the floor bands: crossing them in one plane, the two would fight for the pixels
        h.strip("y", gh, top - 0.5, -hw + 0.4 + (width - 0.8) * c / int(width / 2), 0.05, 0.1, METAL)
    h.strip("x", -hw, hw, 0.08, top + 0.1, 0.5, WHITE)                           # parapet
    return h


def bus_shelter():
    """Along the curb, open toward the road (-X in the game: the builder turns it)."""
    m = Mesh("BusShelter")
    m.box((-1.8, 2.35, -0.75), (1.8, 2.45, 0.75), METAL, 0.02)                    # roof
    for x in (-1.7, 1.7):
        m.box((x - 0.05, 0, -0.65), (x + 0.05, 2.35, -0.55), METAL)
    m.box((-1.7, 0.5, -0.63), (0.6, 2.1, -0.60), SKY)                             # glass back
    m.box((0.7, 0.3, -0.66), (1.65, 2.2, -0.56), BLACK)                           # poster case
    m.box((0.78, 0.4, -0.56), (1.57, 2.1, -0.55), SIGN_GREEN)
    m.box((-1.5, 0.42, -0.45), (0.4, 0.5, -0.1), WOOD)                            # bench
    for x in (-1.3, 0.2):
        m.box((x - 0.04, 0, -0.4), (x + 0.04, 0.42, -0.15), METAL)
    m.box((1.75, 0, 0.55), (1.85, 2.9, 0.65), METAL)                              # stop sign pole
    m.box((1.55, 2.5, 0.58), (2.05, 3.0, 0.62), SIGN_BLUE)
    return m


def planter_box():
    m = Mesh("PlanterBox")
    m.box((-0.8, 0, -0.35), (0.8, 0.5, 0.35), CURB, 0.03)
    m.box((-0.72, 0.5, -0.27), (0.72, 0.56, 0.27), WOOD)                          # soil
    m.blob((-0.3, 0.75, 0.0), 0.34, (1.2, 0.8, 0.9), LEAF)
    m.blob((0.35, 0.72, 0.02), 0.3, (1.1, 0.75, 0.9), LEAF_DARK)
    return m


def bench():
    m = Mesh("Bench")
    for z in (-0.3, -0.15, 0.1):
        m.box((-0.8, 0.42, z), (0.8, 0.47, z + 0.12), WOOD)                       # seat slats
    for y in (0.6, 0.78):
        m.box((-0.8, y, -0.42), (0.8, y + 0.12, -0.37), WOOD)                     # back slats
    for x in (-0.65, 0.65):
        m.box((x - 0.03, 0, -0.4), (x + 0.03, 0.9, -0.34), METAL)
        m.box((x - 0.03, 0, 0.14), (x + 0.03, 0.42, 0.2), METAL)
    return m


BUILDINGS = [office_a, office_b, office_c, glass_shop,
             lambda: far_office("FarOfficeA", 8.0, 5, BLUEGREY, SKY),
             lambda: far_office("FarOfficeB", 10.0, 7, WHITE, SKY)]
PROPS = [bus_shelter, planter_box, bench]


def main():
    os.makedirs(kit.FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report = [], []
    for group, folder in ((BUILDINGS, kit.FBX_DIR), (PROPS, PROPS_DIR)):
        kit.FBX_DIR = folder                                       # kit.export writes there
        for make in group:
            obj = make().build()
            tris = len(obj.data.polygons)
            limit = PROP_TRIS if group is PROPS else FAR_TRIS if obj.name.startswith("Far") else HOUSE_TRIS
            assert tris <= limit, f"{obj.name}: {tris} tris, over {limit}"
            assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
            kit.export(obj)
            objs.append(obj)
            report.append(f"{obj.name}: {tris} tris")
    print("OFFICES " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        kit.preview(objs, argv[argv.index("--preview") + 1], {})


if __name__ == "__main__":
    main()
