"""Builds the storm dressing of level 7, Sunday night (Docs/plans/2026-11-12-level-streets.md, theme 7): TreeBent,
FallenBranch, PlasticBag, StoolToppled and GutterFlood. The street's houses are theme 6's; at night PaletteNight.mat
lights their windows.

Run headless from the repository root:
    blender --background --factory-startup --python RawAssets/Props/build_storm_dressing.py [-- --preview <png dir>]

Uses the kit of RawAssets/Houses/build_tube_houses.py (Unity coordinates, every face on one swatch of Palette.png).
Writes Assets/Art/Models/Props/<Name>.fbx (pivot: base centre). The wind blows toward +X: the builder turns each piece
so it blows across the street, away from the canal.
"""
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Houses"))
import build_tube_houses as kit                                    # noqa: E402
from build_tube_houses import CURB, LEAF, LEAF_DARK, STOOL, WHITE, WOOD, Mesh, to_blender   # noqa: E402

STORM = 26              # "Sky storm": standing water reflects the storm sky
PROPS_DIR = os.path.join(kit.ROOT, "Assets", "Art", "Models", "Props")
PROP_TRIS = 200


def limb(m, p0, p1, r0, r1, colour, sides=5):
    """A tapered round limb from p0 to p1 (Unity coordinates), at any angle."""
    a, b = Vector(to_blender(p0)), Vector(to_blender(p1))
    d = b - a
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    res = bmesh.ops.create_cone(m.bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r0, radius2=r1,
                                depth=d.length, matrix=Matrix.Translation((a + b) / 2) @ rot)
    m._tag({f for v in res["verts"] for f in v.link_faces}, colour)


def tree_bent():
    """A street tree (StreetTree's size) leaning in the wind, its canopy thrown downwind."""
    m = Mesh("TreeBent")
    m.box((-0.45, 0.0, -0.45), (0.45, 0.12, 0.45), CURB)
    limb(m, (0.0, 0.0, 0.0), (0.35, 1.6, 0.0), 0.16, 0.13, WOOD)
    limb(m, (0.35, 1.6, 0.0), (1.1, 2.9, 0.0), 0.13, 0.09, WOOD)
    for x, y, z, r, c in ((1.6, 3.6, 0.0, 1.3, LEAF), (2.4, 3.2, 0.4, 0.9, LEAF_DARK), (0.8, 3.3, -0.5, 0.9, LEAF),
                          (2.0, 4.2, -0.3, 0.8, LEAF_DARK)):
        m.blob((x, y, z), r, (1.25, 0.7, 0.9), c)
    return m


def fallen_branch():
    """A 2.5 m branch torn off and lying on the ground, leaves still on it."""
    m = Mesh("FallenBranch")
    limb(m, (-1.3, 0.1, 0.0), (0.0, 0.14, 0.2), 0.09, 0.07, WOOD)
    limb(m, (0.0, 0.14, 0.2), (1.2, 0.1, -0.1), 0.07, 0.04, WOOD)
    limb(m, (0.0, 0.14, 0.2), (0.7, 0.12, 0.8), 0.05, 0.03, WOOD)
    for x, z, r, c in ((0.9, -0.2, 0.45, LEAF), (0.6, 0.8, 0.4, LEAF_DARK), (0.2, 0.0, 0.35, LEAF)):
        m.blob((x, r * 0.5, z), r, (1.2, 0.6, 1.0), c)
    return m


def plastic_bag():
    """A white plastic bag blown against something, its handles up."""
    m = Mesh("PlasticBag")
    m.blob((0.0, 0.15, 0.0), 0.18, (1.0, 0.85, 0.7), WHITE)
    limb(m, (-0.06, 0.28, 0.0), (-0.03, 0.4, 0.0), 0.02, 0.015, WHITE, sides=3)
    limb(m, (0.06, 0.28, 0.0), (0.03, 0.4, 0.0), 0.02, 0.015, WHITE, sides=3)
    return m


def stool_toppled():
    """A red plastic stool knocked on its side."""
    m = Mesh("StoolToppled")
    m.box((-0.21, 0.0, -0.15), (0.21, 0.3, 0.15), STOOL)            # the stool lying down: its seat faces +X
    m.box((0.21, 0.02, -0.17), (0.25, 0.32, 0.17), STOOL)           # the seat's lip
    return m


def gutter_flood():
    """Standing water along the curb, 5 m long and 0.9 m wide, ragged on the road side (-X), the kerb side straight."""
    m = Mesh("GutterFlood")
    L, n = 5.0, 8
    edge = [(-0.9 + 0.25 * ((k * 7) % 3) / 2, -L / 2 + L * k / n) for k in range(n + 1)]   # (x, z) on the road side
    edge[0], edge[-1] = (-0.2, -L / 2), (-0.2, L / 2)
    for (x0, z0), (x1, z1) in zip(edge, edge[1:]):
        face = m.bm.faces.new([m.bm.verts.new(to_blender(p)) for p in
                               ((x0, 0.01, z0), (0.0, 0.01, z0), (0.0, 0.01, z1), (x1, 0.01, z1))])
        face.normal_update()
        if face.normal.dot(Vector(to_blender((0, 1, 0)))) < 0:
            face.normal_flip()
        face[m.col] = STORM
    return m


PROPS = [tree_bent, fallen_branch, plastic_bag, stool_toppled, gutter_flood]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.FBX_DIR = PROPS_DIR                                        # kit.export writes there
    objs, report = [], []
    for make in PROPS:
        obj = make().build()
        tris = len(obj.data.polygons)
        assert tris <= PROP_TRIS, f"{obj.name}: {tris} tris, over {PROP_TRIS}"
        assert all(uv.uv.x > 0.001 for uv in obj.data.uv_layers["UVMap"].data), "face left at UV 0,0"
        kit.export(obj)
        objs.append(obj)
        report.append(f"{obj.name}: {tris} tris")
    print("STORM " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        kit.preview(objs, argv[argv.index("--preview") + 1], {})


if __name__ == "__main__":
    main()
