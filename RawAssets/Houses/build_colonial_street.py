"""Builds the French colonial old quarter of level 3, the first date at sunset (Docs/story_plan.md, level 3's theme
brief "Phố cũ hoàng hôn"; Docs/plans/2026-11-12-level-streets.md, theme 3): ColonialShophouseA..B, ColonialVilla and
ColonialCorner for the curb side, OldStreetTree for the sidewalks and PaintedSignBoard for a facade.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Houses/build_colonial_street.py [-- --preview <png dir>]

Uses the kit of build_tube_houses.py (same conventions: Unity coordinates, pivot at the bottom centre of the facade,
facade facing Unity +Z, every face on one swatch of Palette.png). The villa's "facade" at z = 0 is its front wall and
gate, the house stands behind a yard. ColonialCorner's rounded corner and turret are at its -X end (street -Z once the
builder turns it onto the curb side). Writes Assets/Art/Models/Houses/<Name>.fbx for the houses,
Assets/Art/Models/Props/OldStreetTree.fbx (pivot: base centre of the trunk) and
Assets/Art/Models/Street/Signs/PaintedSignBoard.fbx (build_signs.py's board at 2.4 x 0.6 m with a wood frame, on the
sign atlas's CÀ PHÊ MỘC cell; pivot: bottom centre of its back).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "Street"))
import build_signs                                                 # noqa: E402
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import (BLACK, CREAM, CURB, DEPTH, GLASS, LEAF, LEAF_DARK, METAL, PINK, RED,   # noqa: E402
                               SIGN_GREEN, STAIN, TARP_BLUE, TARP_ORANGE, TILE, WHITE, WOOD, YELLOW, House, Mesh,
                               to_blender)

PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
SIGNS_DIR = build_signs.FBX_DIR
# Docs/story_plan.md, level 3's theme brief: the new models' triangle budgets.
ROOF = TARP_ORANGE        # the brief's terracotta tiles
IRON = BLACK              # wrought iron: the brief's metal grey washed out against the cream walls in the previews
PITCH = 0.3               # louvre slat spacing
GH = 4.0                  # the shophouses' ground floor: high colonial ceilings, the string lights hang under the balcony


# ------------------------------------------------------------------------------------------------------- shapes

def lathe(m, cx, cz, profile, sides, colour, a0=0.0, a1=2 * math.pi):
    """Revolves profile [(radius, y)], listed bottom to top along its outer surface, about the vertical axis at
    (cx, cz), from angle a0 to a1 (Unity xz, from +X toward +Z). Open shell; a radius of 0 closes it to a point."""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = sides if full else sides + 1
    rings = []
    for r, y in profile:
        if r < 1e-6:
            v = m.bm.verts.new(to_blender((cx, y, cz)))
            rings.append([v] * n)
            continue
        rings.append([m.bm.verts.new(to_blender((cx + r * math.cos(a0 + (a1 - a0) * t / sides), y,
                                                 cz + r * math.sin(a0 + (a1 - a0) * t / sides)))) for t in range(n)])
    faces = []
    for (ra, rb), ((r0, y0), (r1, y1)) in zip(zip(rings, rings[1:]), zip(profile, profile[1:])):
        nr, ny = y1 - y0, -(r1 - r0)                     # the profile's outward side (its right, going up)
        for t in range(sides):
            u = (t + 1) % n
            vs = list(dict.fromkeys((ra[t], ra[u], rb[u], rb[t])))
            if len(vs) < 3:
                continue
            f = m.bm.faces.new(vs)
            f.normal_update()
            c = f.calc_center_median()
            radial = Vector((c.x - to_blender((cx, 0, cz))[0], c.y - to_blender((cx, 0, cz))[1], 0.0))
            if radial.length > 1e-6:
                radial.normalize()
            want = radial * nr + Vector((0.0, 0.0, ny))
            if f.normal.dot(want) < 0:
                f.normal_flip()
            faces.append(f)
    m._tag(faces, colour)
    return faces


def limb(m, p0, p1, r0, r1, sides, colour):
    """A tapered open tube from p0 (radius r0) to p1 (radius r1), Unity coordinates: trunks, branches, roots."""
    a, b = Vector(p0), Vector(p1)
    axis = (b - a).normalized()
    side = axis.cross(Vector((0, 1, 0)) if abs(axis.y) < 0.9 else Vector((1, 0, 0))).normalized()
    up = side.cross(axis)
    rings = []
    for c, r in ((a, r0), (b, r1)):
        rings.append([m.bm.verts.new(to_blender(tuple(c + r * (math.cos(2 * math.pi * t / sides) * side +
                                                               math.sin(2 * math.pi * t / sides) * up))))
                      for t in range(sides)])
    faces = [m.bm.faces.new((rings[0][t], rings[0][(t + 1) % sides], rings[1][(t + 1) % sides], rings[1][t]))
             for t in range(sides)]
    m._orient(faces, closed=False)
    m._tag(faces, colour)


def blob(m, centre, radius, scale, colour):
    """The kit's blob one subdivision finer (80 faces): the old tree's canopy lobes."""
    sx, sy, sz = scale
    mat = Matrix.Translation(Vector(to_blender(centre))) @ Matrix.Diagonal((sx, sz, sy, 1.0))
    res = bmesh.ops.create_icosphere(m.bm, subdivisions=2, radius=radius, matrix=mat)
    m._tag({f for v in res["verts"] for f in v.link_faces}, colour)


def place(m, start, x, z, facing):
    """Turns the verts added since index start (a part built facing +Z about x = 0, z = 0) to face the Unity direction
    at angle facing (radians, from +X toward +Z) and moves it to (x, z)."""
    m.bm.verts.ensure_lookup_table()
    dx, dz = math.cos(facing), math.sin(facing)
    ax, az = math.sin(facing), -math.cos(facing)          # where the part's +X goes
    for v in m.bm.verts[start:]:
        ux, uy, uz = -v.co.x, v.co.z, -v.co.y
        v.co = Vector(to_blender((x + ux * ax + uz * dx, uy, z + ux * az + uz * dz)))


def cornice_profile(y, out=0.35, h=0.4):
    """A moulded cornice's section (out from the wall, height), bottom to top along its face: fillet, cyma, corona."""
    return [(0.0, y - h), (0.08, y - h), (0.1, y - h * 0.6), (out * 0.6, y - h * 0.35), (out, y - h * 0.2),
            (out, y), (0.0, y)]


def cornice(h, y, x0, x1, out=0.35, ht=0.4, colour=None):
    """The cornice along the facade (z = 0.12, the infill's face) from x0 to x1."""
    h.extrude([(0.1 + o, yy) for o, yy in cornice_profile(y, out, ht)], "x", x0, x1, colour or h.trim)


def flat(h, x0, x1, y0, y1, z, colour):
    """One quad facing the street (+Z): slats, bars and rails seen only from the road, at half a strip's cost."""
    h.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], colour, (0, 0, 1))


def louvres(h, x0, x1, y0, y1, z, colour, leaves):
    """A louvred shutter panel, its front at z: dark slat shadows across it, a split between its leaves."""
    h.box((x0, y0, z - 0.04), (x1, y1, z), colour)
    n = max(2, int((y1 - y0 - 0.2) / PITCH))
    # h.flush (the corner house's curve and side, which face the oncoming traffic): in the panel's own plane, cut into
    # it by coplanar.resolve, since 4 mm proud they swap with it from 76 m and holding 200 m takes 30 mm (ZDepthScan,
    # 2026-11-25); a front only shows the road a glancing angle, where 4 mm holds and saves the cut's triangles
    lift = 0.0 if getattr(h, "flush", False) else 0.004
    for s in range(n):
        y = y0 + 0.1 + (s + 0.5) * (y1 - y0 - 0.2) / n
        flat(h, x0 + 0.05, x1 - 0.05, y - 0.022, y + 0.022, z + lift, GLASS)
    for k in range(1, leaves):
        x = x0 + (x1 - x0) * k / leaves
        flat(h, x - 0.015, x + 0.015, y0, y1, z + lift * 1.5, GLASS)


def shutters(h, x0, x1, y0, y1, state, colour, zi=0.06, zo=0.16):
    """Louvred shutters for the opening x0..x1, y0..y1: 'closed' in the opening (front at zi), 'open' folded flat on
    the wall beside it (front at zo), 'ajar' one leaf each way, 'folded' doors pushed back inside the reveal."""
    leaf = (x1 - x0) / 2
    if state == "closed":
        louvres(h, x0, x1, y0, y1, zi, colour, 2)
    elif state == "open":
        louvres(h, x0 - 0.02 - leaf, x0 - 0.02, y0, y1, zo, colour, 1)
        louvres(h, x1 + 0.02, x1 + 0.02 + leaf, y0, y1, zo, colour, 1)
    elif state == "ajar":
        louvres(h, x0, x0 + leaf, y0, y1, zi, colour, 1)
        louvres(h, x1 + 0.02, x1 + 0.02 + leaf, y0, y1, zo, colour, 1)
    elif state == "folded":
        louvres(h, x0, x0 + 0.18, y0, y1, zi, colour, 1)
        louvres(h, x1 - 0.18, x1, y0, y1, zi, colour, 1)


def guard(h, x0, x1, y, z):
    """A low wrought-iron guard across a French window: rail, foot bar and a few bars."""
    h.box((x0, y - 0.04, z - 0.025), (x1, y + 0.03, z + 0.025), h.iron)
    flat(h, x0, x1, y - 0.77, y - 0.73, z, h.iron)
    for k in range(1, 5):
        x = x0 + (x1 - x0) * k / 5
        flat(h, x - 0.012, x + 0.012, y - 0.75, y, z, h.iron)


def framed_opening(h, x0, x1, y0, y1, state, colour, arch=False, hood=True):
    """The trim of an opening cut by infill(): sill, a round arch or a moulded hood, and its shutters."""
    ys = y1 - (x1 - x0) / 2 if arch else y1
    if arch:
        h.arch_head(x0, x1, ys)
    elif hood:
        h.extrude([(0.1, y1), (0.3, y1 + 0.08), (0.3, y1 + 0.2), (0.1, y1 + 0.2)], "x", x0 - 0.15, x1 + 0.15, h.trim)
    if y0 > 0.3:
        h.box((x0 - 0.1, y0 - 0.08, 0.05), (x1 + 0.1, y0, 0.24), h.trim)
    shutters(h, x0, x1, y0, ys, state, colour)
    return ys


def applied_window(h, x, w, y0, y1, state, colour, z=0.0, arch=False):
    """A French window on a plain wall face at z (no reveal): dark pane, round arch or hood, sill, shutters."""
    x0, x1 = x - w / 2, x + w / 2
    ys = y1 - w / 2 if arch else y1
    h.box((x0, y0, z), (x1, ys, z + 0.02), GLASS)
    if arch:
        r = w / 2
        h.extrude([(x + r * math.cos(math.pi * t / 4), ys + r * math.sin(math.pi * t / 4)) for t in range(5)], "z",
                  z, z + 0.02, GLASS)
        h.box((x - 0.08, y1 - 0.06, z), (x + 0.08, y1 + 0.14, z + 0.08), h.trim)            # keystone
    else:
        h.box((x0 - 0.12, y1, z), (x1 + 0.12, y1 + 0.14, z + 0.12), h.trim)                 # hood
    if y0 > 0.3:
        h.box((x0 - 0.08, y0 - 0.08, z), (x1 + 0.08, y0, z + 0.12), h.trim)                 # sill
    shutters(h, x0, x1, y0, ys, state, colour, zi=z + 0.06, zo=z + 0.04)


def consoles(h, f, xs, depth):
    for x in xs:   # wedge brackets under a balcony slab
        h.extrude([(0.1, f - 0.16), (0.1 + depth * 0.6, f - 0.16), (0.1, f - 0.7)], "x", x - 0.07, x + 0.07, h.trim)


def iron_balcony(h, f, x0, x1, depth, z=0.12):
    """A wrought-iron balcony on a moulded slab with consoles, from x0 to x1, its back on the wall face at z."""
    h.box((x0, f - 0.16, z - 0.12), (x1, f + 0.06, z + depth), h.trim)
    consoles(h, f, (x0 + 0.25, (x0 + x1) / 2, x1 - 0.25), depth)
    zf, top = z + depth - 0.06, f + 1.0
    h.box((x0, top - 0.03, zf - 0.04), (x1, top + 0.04, zf + 0.04), h.iron)                # handrail
    flat(h, x0, x1, f + 0.135, f + 0.185, zf, h.iron)
    flat(h, x0, x1, f + 0.76, f + 0.8, zf, h.iron)                                         # pattern band
    n = int((x1 - x0) / 0.17)
    for b in range(1, n):
        x = x0 + (x1 - x0) * b / n
        flat(h, x - 0.012, x + 0.012, f + 0.06, top, zf, h.iron)
    for b in range(1, n - 1, 3):                                                           # diamonds in the band
        xd = x0 + (x1 - x0) * (b + 0.5) / n
        h.quad([(xd, f + 0.64, zf + 0.01), (xd + 0.08, f + 0.78, zf + 0.01), (xd, f + 0.92, zf + 0.01),
                (xd - 0.08, f + 0.78, zf + 0.01)], h.iron, (0, 0, 1))
    for x in (x0 + 0.03, x1 - 0.03):                                                       # the side returns
        h.box((x - 0.025, top - 0.03, z), (x + 0.025, top + 0.04, zf), h.iron)
        h.strip("z", z, zf, x, f + 0.16, 0.04, h.iron, facing="x")
        h.strip("y", f + 0.06, top, x, (z + zf) / 2, 0.025, h.iron, facing="x")


def balustrade(h, f, x0, x1, depth):
    """A long balcony with turned balusters between piers, on consoles (ColonialShophouseB's)."""
    z = 0.12
    h.box((x0, f - 0.18, z - 0.12), (x1, f + 0.06, z + depth), h.trim)
    consoles(h, f, [x0 + 0.3 + (x1 - x0 - 0.6) * k / 3 for k in range(4)], depth)
    zf = z + depth - 0.14
    h.box((x0, f + 0.06, zf - 0.08), (x1, f + 0.16, zf + 0.08), h.trim)                    # plinth
    h.box((x0 - 0.03, f + 0.86, zf - 0.1), (x1 + 0.03, f + 0.96, zf + 0.1), h.trim)        # handrail
    piers = [x0 + 0.1 + (x1 - x0 - 0.2) * k / 3 for k in range(4)]
    for x in piers:
        h.box((x - 0.1, f + 0.06, zf - 0.1), (x + 0.1, f + 0.86, zf + 0.1), h.trim)
    for xa, xb in zip(piers, piers[1:]):
        n = int((xb - xa - 0.2) / 0.32)
        for b in range(n):
            bx, y0 = xa + 0.1 + (xb - xa - 0.2) * (b + 0.5) / n, f + 0.16
            vase = [(bx - 0.04, y0), (bx + 0.04, y0), (bx + 0.07, y0 + 0.22), (bx + 0.03, y0 + 0.7),
                    (bx - 0.03, y0 + 0.7), (bx - 0.07, y0 + 0.22)]
            h.extrude(vase, "z", zf - 0.04, zf + 0.04, h.trim, caps=False)                 # its back stays open
            h.quad([(x, y, zf + 0.04) for x, y in vase], h.trim, (0, 0, 1))
    for x in (x0, x1 - 0.12):                                                              # side returns
        h.box((x, f + 0.06, z), (x + 0.12, f + 0.96, zf - 0.08), h.trim)


def hipped_roof(m, x0, x1, z0, z1, y, rise, over, colour, fascia):
    """Four tile facets over x0..x1, z0..z1 (z1 the front) from the eave at y, ridge along x; soffit and fascia."""
    X0, X1, Z0, Z1 = x0 - over, x1 + over, z0 - over, z1 + over
    zm, inset = (Z0 + Z1) / 2, (Z1 - Z0) / 2
    r0, r1, top = X0 + inset, X1 - inset, y + rise
    q = House.quad
    q(m, [(X0, y, Z1), (X1, y, Z1), (r1, top, zm), (r0, top, zm)], colour, (0, 1, 1))
    q(m, [(X1, y, Z0), (X0, y, Z0), (r0, top, zm), (r1, top, zm)], colour, (0, 1, -1))
    q(m, [(X0, y, Z0), (X0, y, Z1), (r0, top, zm)], colour, (-1, 1, 0))
    q(m, [(X1, y, Z1), (X1, y, Z0), (r1, top, zm)], colour, (1, 1, 0))
    q(m, [(X0, y, Z0), (X1, y, Z0), (X1, y, Z1), (X0, y, Z1)], fascia, (0, -1, 0))         # soffit
    m.box((r0 - 0.05, top - 0.05, zm - 0.1), (r1 + 0.05, top + 0.08, zm + 0.1), WOOD)      # ridge tiles
    for (a, b, n) in (((X0, Z1), (X1, Z1), (0, 0, 1)), ((X0, Z0), (X0, Z1), (-1, 0, 0)), ((X1, Z1), (X1, Z0), (1, 0, 0))):
        q(m, [(a[0], y - 0.15, a[1]), (b[0], y - 0.15, b[1]), (b[0], y, b[1]), (a[0], y, a[1])], fascia, n)


def body(h, top, x0=None):
    """The house's mass behind the facade, back to -DEPTH."""
    h.box((-h.hw if x0 is None else x0, 0.0, -DEPTH), (h.hw, top, -0.05), h.side)


def pilasters(h, top, xs):
    for x0, x1 in xs:
        h.box((x0, 0.0, -0.05), (x1, top, 0.2), h.wall)
        h.box((x0 - 0.04, 0.0, -0.05), (x1 + 0.04, 0.45, 0.24), h.trim)                    # base


# ------------------------------------------------------------------------------------------------------- houses

def shophouse_a():
    """6 m, two floors, ochre: three arched ground-floor openings with green shutters, a wrought-iron balcony with
    French doors, a cornice under a tiled roof."""
    h = House("ColonialShophouseA", 6.0, YELLOW, CREAM, WOOD, IRON)
    gh, fh = GH, 3.6
    top = gh + fh
    body(h, top)
    pilasters(h, top, ((-h.hw, h.xl), (h.xr, h.hw)))
    arches = [(-1.75 + c * 1.75 - 0.62, -1.75 + c * 1.75 + 0.62) for c in range(3)]
    h.infill(0.0, gh, [(a, b, 0.0, 3.35) for a, b in arches])
    for (a, b), state in zip(arches, ("closed", "folded", "ajar")):
        framed_opening(h, a, b, 0.0, 3.35, state, SIGN_GREEN, arch=True)
    iron_balcony(h, gh, -h.hw + 0.1, h.hw - 0.1, 0.9)
    doors = [(-1.8 + c * 1.8 - 0.43, -1.8 + c * 1.8 + 0.43) for c in range(3)]
    h.infill(gh, fh, [(a, b, gh, gh + 2.75) for a, b in doors])
    for (a, b), state in zip(doors, ("closed", "open", "ajar")):
        framed_opening(h, a, b, gh, gh + 2.75, state, SIGN_GREEN)
    h.plant(-2.4, gh + 0.06, 0.65, WOOD, True)
    cornice(h, top, -h.hw - 0.05, h.hw + 0.05)
    h.tile_slope(-h.hw - 0.12, h.hw + 0.12, (-2.6, top + 1.7), (0.6, top + 0.1), 4, ROOF)
    h.box((-h.hw, top, -2.8), (h.hw, top + 1.75, -2.6), h.side)                            # closes the roof behind
    return h


def shophouse_b():
    """7 m, three floors, cream: a café on the ground floor under a painted board, a long balcony of turned
    balusters, iron guards on the second floor, a parapet with a pediment over a flat roof."""
    h = House("ColonialShophouseB", 7.0, CREAM, WHITE, WOOD, IRON)
    gh, fh = GH, 3.4
    top = gh + 2 * fh
    body(h, top)
    pilasters(h, top, ((-h.hw, h.xl), (h.xr, h.hw)))
    ground = [(-2.85, -1.65), (-1.1, 1.1), (1.65, 2.85)]
    h.infill(0.0, gh, [(a, b, 0.0, 2.9) for a, b in ground])
    framed_opening(h, -2.85, -1.65, 0.0, 2.9, "ajar", LEAF_DARK, arch=True)
    framed_opening(h, -1.1, 1.1, 0.0, 2.9, "folded", LEAF_DARK, hood=False)                # the café's open front
    framed_opening(h, 1.65, 2.85, 0.0, 2.9, "closed", LEAF_DARK, arch=True)
    h.box((-1.0, 0.0, -1.2), (1.0, 1.05, -0.7), WOOD)                                      # the counter inside
    # the PaintedSignBoard hangs at (0, 3.0, 0.12): StreetSegmentBuilder.HouseSigns
    balustrade(h, gh, -h.hw + 0.05, h.hw - 0.05, 1.0)
    for f, states in ((gh, ("open", "closed", "open")), (gh + fh, ("closed", "ajar", "closed"))):
        wins = [(-2.25 - 0.42, -2.25 + 0.42), (-0.42, 0.42), (2.25 - 0.42, 2.25 + 0.42)]
        y0 = f if f == gh else f + 0.5
        h.infill(f, fh, [(a, b, y0, f + 2.7) for a, b in wins])
        for (a, b), state in zip(wins, states):
            framed_opening(h, a, b, y0, f + 2.7, state, LEAF_DARK)
            if f > gh:
                guard(h, a, b, y0 + 0.95, 0.3)
        if f > gh:
            cornice(h, f + 0.1, -h.hw, h.hw, out=0.18, ht=0.25)                            # string course
    cornice(h, top, -h.hw - 0.05, h.hw + 0.05)
    h.parapet(top, 0.7, pediment=0.8)
    return h


def villa():
    """A 9 m lot: a two-storey ochre villa behind a low wall with iron railings and a pillared gate, a projecting
    centre bay with a pediment, blue shutters, a hipped tile roof, a frangipani in the yard."""
    h = House("ColonialVilla", 9.0, YELLOW, WHITE, WOOD, IRON, side=YELLOW)
    hw, yard = h.hw, 3.8
    wall_c = CREAM
    # the front wall: a low wall, iron railings on it, pillars, the gate
    h.box((-hw + 0.2, 0.0, -yard), (hw - 0.2, 0.05, -0.3), TILE)                           # the yard
    for x0, x1 in ((-hw + 0.2, -1.65), (1.65, hw - 0.2)):
        h.box((x0, 0.0, -0.3), (x1, 0.75, 0.0), wall_c)
        h.box((x0, 0.75, -0.34), (x1, 0.83, 0.04), WHITE)                                  # coping
        h.box((x0, 1.75, -0.17), (x1, 1.8, -0.13), IRON)                                   # railing
        n = int((x1 - x0) / 0.16)
        for b in range(1, n):
            xb = x0 + (x1 - x0) * b / n
            flat(h, xb - 0.012, xb + 0.012, 0.83, 1.75, -0.15, IRON)
    for x in (-hw + 0.2, -1.45, 1.45, hw - 0.2):                                           # pillars with caps
        h.box((x - 0.22, 0.0, -0.38), (x + 0.22, 2.1, 0.06), wall_c)
        h.box((x - 0.28, 2.1, -0.44), (x + 0.28, 2.22, 0.12), WHITE)
        h.extrude([(x - 0.18, 2.22), (x + 0.18, 2.22), (x, 2.5)], "z", -0.34, 0.02, WHITE)
    for side in (-1, 1):                                                                   # the two gate leaves
        g0, g1 = sorted((side * 0.05, side * 1.22))
        h.box((g0, 0.1, -0.18), (g1, 0.16, -0.12), IRON)
        h.box((g0, 1.8, -0.18), (g1, 1.86, -0.12), IRON)
        for b in range(1, 8):
            xb = g0 + (g1 - g0) * b / 8
            flat(h, xb - 0.012, xb + 0.012, 0.1, 1.86 + 0.12 * math.sin(math.pi * b / 8), -0.15, IRON)
    for x in (-hw + 0.2, hw - 0.2):                                                        # the side walls
        h.box((x - 0.12, 0.0, -yard - 1.0), (x + 0.12, 1.6, -0.38), wall_c)
    # the house behind the yard
    z, f1, top, bx = -yard, 3.8, 7.4, 1.3
    h.box((-3.3, 0.0, z - 7.5), (3.3, top, z), h.wall)
    h.box((-3.3 - 0.06, 0.0, z - 7.5), (3.3 + 0.06, 0.5, z + 0.05), WHITE)                 # plinth
    for x in (-2.35, 2.35):
        applied_window(h, x, 0.95, 0.9, 3.1, "open" if x < 0 else "closed", TARP_BLUE, z=z)
        applied_window(h, x, 0.95, f1 + 0.5, f1 + 2.7, "closed" if x < 0 else "ajar", TARP_BLUE, z=z)
    h.box((-3.3 - 0.05, f1 - 0.15, z), (3.3 + 0.05, f1 + 0.05, z + 0.15), WHITE)           # floor band
    zb = z + 0.8                                                                           # the centre bay
    h.box((-bx, 0.0, z), (bx, top, zb), h.wall)
    h.box((-bx - 0.06, 0.0, z), (bx + 0.06, 0.5, zb + 0.05), WHITE)
    for x in (-bx, bx - 0.18):
        h.box((x, 0.0, zb), (x + 0.18, top, zb + 0.08), WHITE)                             # quoin strips
    applied_window(h, 0.0, 1.3, 0.5, 3.3, "folded", TARP_BLUE, z=zb, arch=True)           # the front door
    h.box((-0.9, 0.0, zb), (0.9, 0.25, zb + 0.7), WHITE)                                   # steps
    h.box((-0.75, 0.25, zb), (0.75, 0.5, zb + 0.35), WHITE)
    applied_window(h, 0.0, 1.1, f1 + 0.1, f1 + 2.8, "open", TARP_BLUE, z=zb)
    iron_balcony(h, f1, -0.95, 0.95, 0.55, z=zb)
    h.extrude([(zb + o, yy) for o, yy in cornice_profile(top, 0.3, 0.35)], "x", -bx - 0.05, bx + 0.05, WHITE)
    h.extrude([(-bx - 0.1, top), (bx + 0.1, top), (0.0, top + 1.3)], "z", zb - 0.3, zb + 0.08, h.wall)   # pediment
    h.extrude([(-bx - 0.25, top), (0.0, top + 1.42), (bx + 0.25, top), (bx + 0.1, top), (0.0, top + 1.28),
               (-bx - 0.1, top)], "z", zb - 0.3, zb + 0.18, WHITE)                         # its moulding
    hipped_roof(h, -3.3, 3.3, z - 7.5, z, top, 2.6, 0.55, ROOF, WHITE)
    # the frangipani in the yard, a pot by the door
    limb(h, (-3.0, 0.0, -1.6), (-2.7, 2.2, -1.5), 0.12, 0.08, 5, WOOD)
    limb(h, (-2.7, 2.0, -1.5), (-2.0, 2.9, -1.2), 0.07, 0.05, 4, WOOD)
    h.blob((-2.6, 3.1, -1.5), 1.0, (1.3, 0.6, 1.0), LEAF)
    h.blob((-1.9, 3.3, -1.2), 0.6, (1.2, 0.6, 1.0), CREAM)                                 # its white flowers
    h.plant(1.2, 0.05, z + 1.5, STAIN, True)
    return h


def corner():
    """An 8 m corner building, three floors, yellow: the corner at its -X end rounded and crowned with a domed
    turret, arched ground-floor openings and a corner door, a wrought-iron balcony that wraps the curve."""
    h = House("ColonialCorner", 8.0, YELLOW, WHITE, WOOD, IRON)
    hw, gh, fh, R = h.hw, GH, 3.5, 2.2
    top = gh + 2 * fh
    cx, cz = -hw + R, -R                                       # the rounded corner's axis
    h.xl, h.xr = cx + 0.15, hw - 0.28
    h.box((cx, 0.0, -DEPTH), (hw, top, -0.05), h.wall)
    h.box((-hw, 0.0, -DEPTH), (cx, top, cz), h.wall)
    lathe(h, cx, cz, [(R, 0.0), (R, top)], 6, h.wall, math.pi / 2, math.pi)
    lathe(h, cx, cz, [(R, 0.0), (R + 0.06, 0.0), (R + 0.06, 0.5), (R, 0.5)], 6, WHITE, math.pi / 2, math.pi)   # plinth
    pilasters(h, top, ((cx - 0.1, cx + 0.15), (h.xr, hw)))
    # the flat front
    arches = [(-1.05, 0.45), (1.35, 2.85)]
    h.infill(0.0, gh, [(a, b, 0.0, 3.4) for a, b in arches])
    for (a, b), state in zip(arches, ("folded", "closed")):
        framed_opening(h, a, b, 0.0, 3.4, state, SIGN_GREEN, arch=True)
    wins = [(-0.95, -0.15), (0.75, 1.55), (2.45, 3.25)]
    for f, states in ((gh, ("open", "closed", "ajar")), (gh + fh, ("closed", "open", "closed"))):
        y0 = f if f == gh else f + 0.5
        h.infill(f, fh, [(a, b, y0, f + 2.6) for a, b in wins])
        for (a, b), state in zip(wins, states):
            framed_opening(h, a, b, y0, f + 2.6, state, SIGN_GREEN)
            if f > gh:
                guard(h, a, b, y0 + 0.95, 0.3)
    # the curve: a door below, two windows a floor, the balcony wrapping it on the first floor
    h.flush = True   # from here on the shutters face along the road (louvres())
    for f, thetas in ((0.0, (0.75,)), (gh, (0.6, 0.9)), (gh + fh, (0.6, 0.9))):
        for t in thetas:
            a = math.pi * t
            start = len(h.bm.verts)
            if f == 0.0:
                applied_window(h, 0.0, 1.3, 0.0, 3.3, "folded", SIGN_GREEN, arch=True)
            else:
                applied_window(h, 0.0, 0.8, f + (0.0 if f == gh else 0.5), f + 2.6, "closed" if t < 0.75 else "open",
                               SIGN_GREEN)
            place(h, start, cx + R * math.cos(a), cz + R * math.sin(a), a)
    iron_balcony(h, gh, cx, hw - 0.1, 0.8)
    # The curved balcony stops at 150 degrees, inside the cornice's overhang: the house's bounds stay 8.5 m wide,
    # the width StreetSegmentBuilder.AddColonialFront tells it by.
    d, a1 = 0.8, math.pi * 5 / 6
    lathe(h, cx, cz, [(R, gh - 0.16), (R + d, gh - 0.16), (R + d, gh + 0.06), (R, gh + 0.06)], 5, WHITE,
          math.pi / 2, a1)
    lathe(h, cx, cz, [(R + d - 0.1, gh + 0.97), (R + d - 0.02, gh + 0.97), (R + d - 0.02, gh + 1.04),
                      (R + d - 0.1, gh + 1.04)], 5, IRON, math.pi / 2, a1)                 # its handrail
    for k in range(17):
        a = math.pi / 2 + (a1 - math.pi / 2) * (k + 0.5) / 17
        start = len(h.bm.verts)
        flat(h, -0.012, 0.012, gh + 0.06, gh + 1.0, 0.0, IRON)
        place(h, start, cx + (R + d - 0.06) * math.cos(a), cz + (R + d - 0.06) * math.sin(a), a)
    start = len(h.bm.verts)
    h.box((R, gh - 0.16, -0.02), (R + d, gh + 0.06, 0.0), WHITE)                           # closes the slab's end
    h.box((R + d - 0.08, gh + 0.06, -0.03), (R + d - 0.03, gh + 1.04, 0.0), IRON)         # and the rail's
    place(h, start, cx, cz, a1 + math.pi / 2)
    # the side street's wall
    for f, zs in ((0.0, (-5.0,)), (gh, (-4.4, -7.4)), (gh + fh, (-4.4, -7.4))):
        for zz in zs:
            start = len(h.bm.verts)
            if f == 0.0:
                applied_window(h, 0.0, 1.2, 0.6, 3.2, "closed", SIGN_GREEN, arch=True)
            else:
                applied_window(h, 0.0, 0.8, f + 0.5, f + 2.6, "ajar" if zz < -6 else "closed", SIGN_GREEN)
            place(h, start, -hw, zz, math.pi)
    # cornices: the front, the curve, the side; string course between the upper floors
    for y, out, ht in ((top, 0.4, 0.45), (gh + fh + 0.1, 0.18, 0.25)):
        prof = cornice_profile(y, out, ht)
        h.extrude([(0.1 + o, yy) for o, yy in prof], "x", cx, hw + 0.05, WHITE)
        lathe(h, cx, cz, [(R + o, yy) for o, yy in prof[:-1]], 6, WHITE, math.pi / 2, math.pi)
        h.extrude([(-hw - o, yy) for o, yy in prof], "z", -DEPTH, cz, WHITE)
    # parapet on the front and the side, a roof deck
    h.box((cx, top, -0.05), (hw, top + 0.8, 0.16), h.wall)
    h.box((cx, top + 0.8, -0.1), (hw + 0.06, top + 0.9, 0.24), WHITE)
    h.box((-hw - 0.05, top, -DEPTH), (-hw + 0.16, top + 0.8, cz), h.wall)
    h.box((-hw - 0.1, top + 0.8, -DEPTH), (-hw + 0.24, top + 0.9, cz), WHITE)
    h.box((-hw + 0.16, top, -DEPTH + 0.15), (hw, top + 0.06, -0.05), STAIN)
    # the turret: the curve rises as a drum with windows, a cornice ring, the dome and its finial
    t0 = top
    lathe(h, cx, cz, [(R, t0), (R, t0 + 1.7)], 12, h.wall)
    for k in range(4):
        a = math.pi * (0.2 + 0.2 * k)
        start = len(h.bm.verts)
        h.box((-0.22, t0 + 0.55, 0.0), (0.22, t0 + 1.35, 0.03), GLASS)
        h.box((-0.3, t0 + 1.35, 0.0), (0.3, t0 + 1.45, 0.08), WHITE)
        place(h, start, cx + R * math.cos(a), cz + R * math.sin(a), a)
    lathe(h, cx, cz, [(R, t0 + 1.7), (R + 0.2, t0 + 1.8), (R + 0.2, t0 + 1.95), (R - 0.05, t0 + 1.95)], 12, WHITE)
    lathe(h, cx, cz, [(R - 0.05, t0 + 1.95), (R * 0.88, t0 + 2.75), (R * 0.62, t0 + 3.35), (R * 0.28, t0 + 3.7),
                      (0.0, t0 + 3.78)], 12, METAL)
    h.cylinder("y", t0 + 3.7, t0 + 4.3, cx, cz, 0.1, 6, METAL)
    h.extrude([(cx - 0.07, t0 + 4.3), (cx + 0.07, t0 + 4.3), (cx, t0 + 4.8)], "z", cz - 0.02, cz + 0.02, IRON)
    return h


def old_street_tree():
    """A tall old street tree (dầu, me): a straight trunk on flared roots, a high, broad, faceted canopy that droops
    at its edges, narrower across the sidewalk (X) than along it so it clears the facades 2.3 m behind it."""
    m = Mesh("OldStreetTree")
    m.box((-0.6, 0.0, -0.6), (0.6, 0.1, 0.6), CURB)                                        # its square of earth
    limb(m, (0.0, 0.0, 0.0), (0.05, 7.6, 0.0), 0.42, 0.2, 7, WOOD)
    for k in range(5):                                                                     # roots
        a = 2 * math.pi * (k + 0.3) / 5
        limb(m, (0.0, 0.9, 0.0), (0.85 * math.cos(a), 0.0, 0.85 * math.sin(a)), 0.2, 0.05, 4, WOOD)
    for (x, y, z), (ex, ey, ez) in (((0.0, 5.6, 0.0), (0.7, 7.9, 1.8)), ((0.0, 6.2, 0.0), (-0.6, 8.1, -1.9)),
                                    ((0.0, 6.6, 0.0), (0.4, 8.6, -0.4))):
        limb(m, (x, y, z), (ex, ey, ez), 0.15, 0.07, 5, WOOD)
    for (x, y, z), r, s, c in (((0.1, 9.6, 0.0), 2.8, (0.75, 0.5, 1.25), LEAF),
                               ((0.7, 8.4, 2.2), 1.7, (0.8, 0.55, 1.1), LEAF_DARK),
                               ((-0.6, 8.6, -2.3), 1.7, (0.8, 0.55, 1.1), LEAF),
                               ((-0.4, 8.2, 0.5), 1.5, (0.9, 0.55, 1.2), LEAF_DARK),
                               ((0.3, 10.7, -0.5), 1.5, (0.9, 0.6, 1.1), LEAF)):
        blob(m, (x, y, z), r, s, c)
    return m


def painted_sign_board():
    """build_signs.py's board, smaller (2.4 x 0.6 m), framed in wood: a painted board fixed flat to a facade."""
    build_signs.W, build_signs.H, build_signs.FRAME, build_signs.BLACK = 2.4, 0.6, 0.06, WOOD
    palette, atlas = bpy.data.materials.new("Palette"), bpy.data.materials.new("SignAtlas")
    cell = next((s[5], s[6]) for s in build_signs.SIGNS if s[0] == "SignCaPheMoc")
    return build_signs.board("PaintedSignBoard", *cell, palette, atlas)


BUILDINGS = [shophouse_a, shophouse_b, villa, corner]
PROPS = [old_street_tree]
# The sign each house carries in the game (StreetSegmentBuilder.HouseSigns), for the previews: painted_sign_board() has
# already resized build_signs' board, so the preview's board is the PaintedSignBoard itself.
MOUNTS = {"ColonialShophouseB": ("SignCaPheMoc", (0.0, 3.0, 0.12), 1.0)}


def check(obj):
    tris = len(obj.data.polygons)
    xs = [v.co.x for v in obj.data.vertices]
    print(f"COLONIAL {obj.name}: {tris} tris, {max(xs) - min(xs):.2f} m wide")   # the builder tells houses by width
    # no triangle cap (art_direction §6): the Web build's frame rate decides
    assert all(len(p.vertices) == 3 for p in obj.data.polygons)
    assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
    return f"{obj.name}: {tris} tris"


def street_views(objs, trees, out_dir):
    """After kit.preview(): the row seen from the rider's seat (1.3 m, in the near lane) by day and in the brief's
    sunset light (sun low ahead, F29E5C), with old trees along the curb. Not flipped like kit.preview()'s shots:
    to_blender() and Blender's right-handed axes are two mirrors, so the render already shows what Unity shows (the
    sign text reads right here and backwards in the flipped shots)."""
    scene = bpy.context.scene
    cam, target, sun = scene.camera, bpy.data.objects["Target"], bpy.data.objects["Sun"]
    x = -min(o.location.x for o in objs) + 3.0
    for k, t in enumerate(trees):
        t.hide_render = False
        t.location = to_blender((1.5 + k * 9.0, 0.0, 2.3))

    def shot(name, eye, look):
        cam.location, target.location = to_blender(eye), to_blender(look)
        path = os.path.join(out_dir, name)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)

    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    shot("ColonialStreet_rider.png", (-4.0, 1.3, 7.0), (x * 0.45, 4.5, -1.0))
    shot("ColonialStreet_rider_far.png", (x + 4.0, 1.3, 7.0), (x * 0.4, 4.0, -1.0))
    sun.data.color = (0.89, 0.36, 0.11)                     # F29E5C, linear
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(82), 0.0, math.radians(-90))
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.89, 0.36, 0.11, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    shot("ColonialStreet_sunset.png", (-4.0, 1.3, 7.0), (x * 0.45, 4.5, -1.0))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, trees, report = [], [], []
    houses_dir = kit.FBX_DIR
    for group, folder in ((BUILDINGS, houses_dir), (PROPS, PROPS_DIR)):
        os.makedirs(folder, exist_ok=True)
        kit.FBX_DIR = folder                                       # kit.export writes there
        for make in group:
            obj = make().build()
            report.append(check(obj))
            kit.export(obj)
            (objs if group is BUILDINGS else trees).append(obj)
    sign = painted_sign_board()
    build_signs.export(sign)
    report.append(f"{sign.name}: {len(sign.data.polygons)} tris")
    bpy.data.objects.remove(sign)
    print("COLONIAL " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        out = argv[argv.index("--preview") + 1]
        extra = [trees[0].copy() for _ in range(5)]
        for t in extra:
            bpy.context.collection.objects.link(t)
            t.hide_render = True
        trees[0].hide_render = True
        kit.preview(objs + [trees[0]], out, MOUNTS)
        trees[0].location = to_blender((-40.0, 0.0, 0.0))
        street_views(objs, extra, out)


if __name__ == "__main__":
    main()
