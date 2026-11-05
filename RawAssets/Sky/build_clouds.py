"""Builds the six stylised low-poly sky clouds and exports one FBX per cloud.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Sky/build_clouds.py [-- --preview <dir>]

Writes RawAssets/Sky/Clouds.blend and Assets/Art/Models/Sky/Cloud01..06.fbx. Each cloud is one mesh of overlapping
faceted icosphere lumps (seeded jitter) with a flat underside; pivot at the centre of that flat base. No materials or
UVs: the game's cloud shader colours them. Coordinates below are Unity's (metres, Y up); to_blender() matches the
street kit's exporter settings (RawAssets/Street/build_street_kit.py).
With --preview <dir>, also renders a white (fair) and a dark grey (storm) preview of all six into <dir>.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Sky")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Sky", "Clouds.blend")
MAX_TRIS = 600


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# A lump: (centre x, centre y, centre z, radius x, radius y, radius z), Unity metres; each is an 80-triangle
# icosphere. The flat base is y = 0; anything below is clamped onto it.
def puff(rng, width, top_lump):
    r = width / 3.1
    lumps = [(0, r * 0.3, 0, r, r * 0.95, r * 0.9)]
    for side in (-1, 1):
        rr = r * rng.uniform(0.6, 0.7)
        lumps.append((side * r * rng.uniform(0.8, 0.95), rr * 0.2, rng.uniform(-0.25, 0.25) * r, rr, rr * 0.85, rr * 0.85))
    if top_lump:
        rr = r * 0.55
        lumps.append((r * rng.uniform(-0.45, 0.45), r * 0.75, r * 0.3, rr, rr * 0.85, rr * 0.8))
    return lumps


def bank(rng, width, count, tops):
    rx = width / count * 0.75
    lumps = []
    for i in range(count):
        t = i / (count - 1) * 2 - 1                      # -1..1 along the bank
        k = rng.uniform(0.9, 1.1) * (1.1 - 0.3 * abs(t))
        lumps.append((t * (width / 2 - rx * 0.9), rx * 0.1, rng.uniform(-0.3, 0.3) * rx, rx * k, rx * 0.55 * k, rx * 0.85))
    for _ in range(tops):                                # a few soft bumps on top of the bank
        x = rng.uniform(-0.3, 0.3) * width
        lumps.append((x, rx * 0.4, rng.uniform(-0.2, 0.2) * rx, rx * 0.75, rx * 0.5, rx * 0.6))
    return lumps


def storm(rng, width, height, anvil):
    """A billowing column of uneven, heavily overlapping lumps; a cumulonimbus adds a wide anvil leaning one way."""
    j = lambda: rng.uniform(-1, 1) * width * 0.03
    w, h = width, height
    lumps = [  # (x, y, z) as fractions of width/height/width, then radii likewise
        (-0.26, 0.08, 0.10, 0.24, 0.20, 0.22),   # base
        (0.00, 0.08, -0.02, 0.30, 0.24, 0.26),
        (0.27, 0.08, -0.08, 0.22, 0.19, 0.20),
        (-0.11, 0.30, -0.06, 0.25, 0.27, 0.21),  # middle, overlapping the base and each other
        (0.13, 0.36, 0.08, 0.22, 0.26, 0.20),
        (0.01, 0.55, 0.00, 0.24, 0.25, 0.21),    # crown
    ]
    if anvil:   # the crown flares out into a wide top leaning one way
        lumps[-1] = (0.04, 0.58, 0.00, 0.30, 0.22, 0.23)
        lumps.append((0.10, 0.77, 0.02, 0.36, 0.21, 0.27))
    return [(x * w + j(), y * h, z * w + j(), rx * w, ry * h, rz * w) for x, y, z, rx, ry, rz in lumps]


CLOUDS = {   # name: (seed, builder)
    "Cloud01": (11, lambda rng: puff(rng, 16.0, True)),
    "Cloud02": (23, lambda rng: puff(rng, 13.0, False)),
    "Cloud03": (37, lambda rng: bank(rng, 38.0, 5, 2)),
    "Cloud04": (41, lambda rng: bank(rng, 32.0, 5, 1)),
    "Cloud05": (53, lambda rng: storm(rng, 30.0, 26.0, False)),
    "Cloud06": (67, lambda rng: storm(rng, 30.0, 25.0, True)),
}


def build_cloud(name):
    seed, builder = CLOUDS[name]
    rng = random.Random(seed)
    bm = bmesh.new()
    for cx, cy, cz, rx, ry, rz in builder(rng):
        lump = bmesh.new()
        bmesh.ops.create_icosphere(lump, subdivisions=2, radius=1.0)   # bmesh 2 = 80 triangles
        # Random orientation of the unit sphere (before the squash) so lumps don't share one facet pattern.
        spin = Euler((rng.uniform(0, math.tau), rng.uniform(0, math.tau), rng.uniform(0, math.tau))).to_matrix()
        for v in lump.verts:
            x, y, z = spin @ v.co   # unit sphere, treated as Unity axes here
            k = 1.0 + rng.uniform(-0.08, 0.08)
            p = (cx + x * rx * k, max(0.0, cy + y * ry * k), cz + z * rz * k)
            v.co = to_blender(p)
        mesh = bpy.data.meshes.new("_lump")
        lump.to_mesh(mesh)
        lump.free()
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    # Clamping can collapse a few base faces to zero area; drop those so normals stay clean.
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    # Pivot: centre of the flat base (base already at Unity y = 0, which is Blender z = 0).
    lo = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), 0))
    hi = Vector((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), 0))
    bmesh.ops.translate(bm, verts=bm.verts, vec=-(lo + hi) / 2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = False
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def size_unity(obj):
    """Width (x) x height (y) x depth (z) in Unity metres."""
    d = obj.dimensions
    return d.x, d.z, d.y


def render_previews(objs, out_dir):
    """Lays the clouds out in a row and renders a fair (white) and a storm (dark grey) look. Not saved."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    x = 0.0
    for obj in objs:
        w = obj.dimensions.x
        obj.location = (x + w / 2, 0, 0)
        x += w + 6
    mid = x / 2
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    scene.collection.objects.link(cam)
    cam.location = (mid, -150, -4)
    cam.rotation_euler = (math.radians(95), 0, 0)
    cam.data.lens = 26
    scene.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    scene.collection.objects.link(sun)
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(35), math.radians(20), math.radians(-30))
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes["Background"]                      # what the camera sees
    fill = nodes.new("ShaderNodeBackground")      # what lights the clouds (neutral, so undersides read as grey)
    path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(fill.outputs[0], mix.inputs[1])
    links.new(bg.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["World Output"].inputs["Surface"])
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 1800, 640
    scene.view_settings.view_transform = "Standard"
    mat = bpy.data.materials.new("Preview")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    for obj in objs:
        obj.data.materials.append(mat)
    looks = {"clouds_fair.png": ((0.95, 0.95, 0.95, 1), (0.35, 0.6, 0.9, 1), 0.5),
             "clouds_storm.png": ((0.28, 0.29, 0.31, 1), (0.55, 0.58, 0.62, 1), 0.35)}
    for filename, (albedo, sky, ambient) in looks.items():
        bsdf.inputs["Base Color"].default_value = albedo
        bg.inputs["Color"].default_value = sky
        fill.inputs["Color"].default_value = (0.8, 0.82, 0.86, 1)
        fill.inputs["Strength"].default_value = ambient
        scene.render.filepath = os.path.join(out_dir, filename)
        bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, report = [], []
    for name in CLOUDS:
        obj = build_cloud(name)
        tris = len(obj.data.polygons)
        assert tris <= MAX_TRIS, f"{name}: {tris} tris over budget"
        assert min(v.co.z for v in obj.data.vertices) > -1e-4, f"{name}: below its base"
        export(obj)
        objs.append(obj)
        w, h, d = size_unity(obj)
        report.append(f"{name}: {tris} tris, {w:.1f} x {h:.1f} x {d:.1f} m")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("CLOUDS " + " | ".join(report))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--preview" in argv:
        render_previews(objs, argv[argv.index("--preview") + 1])


main()
