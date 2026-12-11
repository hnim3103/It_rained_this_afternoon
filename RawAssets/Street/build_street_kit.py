"""Builds the street pieces SimplePoly City lacks (Docs/art_direction.md) and exports one FBX per piece.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Street/build_street_kit.py

Writes RawAssets/Street/StreetKit.blend and Assets/Art/Models/Street/<Piece>.fbx: the three-lane road, the power pole
and the Saigon wire bundle. Faces take flat palette colours: each face's UVs point at one swatch of
Assets/Art/Textures/Palette.png. Coordinates below are Unity's (metres, Y up); to_blender() converts them to match
the exporter settings in export() (measured: Unity = (-x, z, -y)). Buildings, props and trees come from the
SimplePoly City pack instead (Assets/Scripts/Editor/StreetSegmentBuilder.cs).
Pieces listed in HAND_EDITED are not rebuilt, so a piece tweaked by hand in StreetKit.blend survives a re-run.
"""
import math
import os

import bmesh
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Street")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Street", "StreetKit.blend")
HAND_EDITED = set()   # piece names to leave alone

# Palette swatch indices (Docs/art_direction.md §4).
STAIN, METAL, WOOD = 5, 7, 15
ASPHALT, LINE_WHITE, CURB, TREE, WIRE = 16, 18, 19, 21, 23
SIDEWALK, KERB, POLE = 39, 40, 35


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


class Piece:
    """Collects prisms (8 corners in box order, Unity coordinates) of one colour each."""

    def __init__(self, name):
        self.name = name
        self.prisms = []

    def box(self, lo, hi, colour, soft=0.0):
        """soft: chamfer on every edge, in metres (capped at a fifth of the thinnest side)."""
        corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        self.prisms.append((corners, colour, soft))

    def beam(self, start, end, thickness, colour):
        """A thin square-section bar from start to end; runs mainly along Z."""
        t = thickness / 2.0
        corners = [(p[0] + dx, p[1] + dy, p[2]) for dx in (-t, t) for dy in (-t, t) for p in (start, end)]
        self.prisms.append((corners, colour, 0.0))

    def build(self):
        mesh = bpy.data.meshes.new(self.name)
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        for corners, colour, soft in self.prisms:
            verts = [bm.verts.new(to_blender(c)) for c in corners]
            uv = swatch_uv(colour)
            new_faces = []
            for f in faces:
                face = bm.faces.new([verts[i] for i in f])
                face.smooth = False
                for loop in face.loops:
                    loop[uv_layer].uv = uv
                new_faces.append(face)
            bmesh.ops.recalc_face_normals(bm, faces=new_faces)
            edges = list({e for face in new_faces for e in face.edges})
            offset = min(soft, 0.2 * min(e.calc_length() for e in edges))
            if offset > 0.004:   # bevel faces interpolate the prism's one swatch UV, so they keep its colour
                bmesh.ops.bevel(bm, geom=edges + verts, offset=offset, segments=1, affect="EDGES", profile=0.5)
        for face in bm.faces:
            face.smooth = False
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def road_segment():
    """50 m of street from z 0 to 50: road 9.2 m wide centred on x 0, a dark kerb, and on both sides a 3.1 m sidewalk
    of light warm grey slabs up to the house fronts (x 8)."""
    p = Piece("RoadSegment")
    p.box((-10, -0.12, 0), (30, -0.1, 50), STAIN)   # ground under everything, up to the canal bank
    p.box((-4.6, -0.1, 0), (4.6, 0, 50), ASPHALT)
    for x in (-1.5, 1.5):                                         # dashed lane lines, 2.5 m every 5 m
        for z in range(0, 50, 5):
            p.box((x - 0.07, 0, z + 1.25), (x + 0.07, 0.01, z + 3.75), LINE_WHITE)
    for side in (1, -1):
        x0, x1 = sorted((side * 4.6, side * 4.9))
        p.box((x0, -0.1, 0), (x1, 0.15, 50), KERB, 0.03)
        x0, x1 = sorted((side * 4.9, side * 8.0))
        p.box((x0, -0.1, 0), (x1, 0.148, 50), SIDEWALK, 0.02)
        for z in range(2, 50, 2):                                  # slab joints, a shade darker
            p.box((x0, 0.15, z - 0.015), (x1, 0.152, z + 0.015), CURB)
    return p


def power_pole():
    """A weathered grey concrete pole, 9 m: two wooden cross-arms with insulators, a transformer can and a meter box."""
    p = Piece("PowerPole")
    p.box((-0.15, 0, -0.15), (0.15, 9, 0.15), POLE, 0.03)
    for y, half in ((8.2, 0.9), (7.6, 0.7)):
        p.box((-half, y, -0.07), (half, y + 0.14, 0.07), WOOD, 0.015)
        for x in (-half + 0.1, -0.3, 0.3, half - 0.1):
            p.box((x - 0.04, y + 0.14, -0.04), (x + 0.04, y + 0.28, 0.04), METAL, 0.01)   # insulators
    p.box((0.14, 5.8, -0.28), (0.7, 6.9, 0.28), METAL, 0.04)    # transformer
    p.box((0.7, 6.0, -0.05), (0.78, 6.6, 0.05), STAIN)          # its bracket strap
    p.box((-0.12, 2.6, 0.14), (0.12, 3.0, 0.3), METAL, 0.015)   # meter box
    p.box((-0.02, 3.0, 0.2), (0.02, 7.6, 0.24), WIRE)           # the cable down to it
    return p


def wire_bundle():
    """A slack tangle from a pole at z 0 to the next at z 25, along +Z: eleven sagging wires at different heights
    and sags, and three service drops sloping off to the house fronts on +X."""
    p = Piece("WireBundle")
    wires = [(-0.8, 8.3, 0.7), (-0.4, 8.3, 0.85), (0.0, 8.3, 0.9), (0.4, 8.3, 0.8), (0.8, 8.3, 0.75),
             (-0.6, 7.7, 1.2), (-0.2, 7.7, 1.5), (0.2, 7.7, 1.35), (0.6, 7.7, 1.7),
             (-0.1, 7.3, 2.1), (0.3, 7.2, 2.4)]
    segments = 12
    for n, (x, top, sag) in enumerate(wires):
        sway = (0.12, -0.08, 0.18, -0.15, 0.06, -0.2, 0.1, -0.05, 0.22, -0.12, 0.15)[n]   # wind and slack, sideways
        points = [(x + sway * 4 * t * (1 - t), top - sag * (1 - (math.cosh(2.4 * (t - 0.5)) - 1) / (math.cosh(1.2) - 1)),
                   25.0 * t)
                  for t in (i / segments for i in range(segments + 1))]
        for a, b in zip(points, points[1:]):
            p.beam(a, b, 0.055, WIRE)
    for z_end, y_end in ((4.0, 5.6), (9.5, 6.2), (17.0, 5.8)):   # service drops to the facades (x 8 - pole x 5.2)
        points = [(2.8 * t, 7.7 - (7.7 - y_end) * t - 0.6 * t * (1 - t), z_end * t) for t in (i / 5 for i in range(6))]
        for a, b in zip(points, points[1:]):
            p.beam(a, b, 0.045, WIRE)
    return p


def pieces():
    return [road_segment(), power_pole(), wire_bundle()]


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
    if os.path.exists(BLEND_PATH):
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
        keep = {p.name for p in pieces()}
        for obj in list(bpy.data.objects):
            if obj.name not in keep:   # pieces dropped from the kit
                bpy.data.objects.remove(obj)
    report = []
    for piece in pieces():
        if piece.name in HAND_EDITED and piece.name in bpy.data.objects:
            obj = bpy.data.objects[piece.name]
        else:
            old = bpy.data.objects.get(piece.name)
            if old is not None:
                bpy.data.meshes.remove(old.data)
            obj = piece.build()
        export(obj)
        report.append(f"{obj.name}: {len(obj.data.polygons) * 2} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("KIT " + " | ".join(report))


main()
