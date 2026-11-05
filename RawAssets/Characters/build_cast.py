"""Builds the story cast with character_kit.py and exports one FBX per part (Assets/Art/Models/Characters/).

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Characters/build_cast.py [-- --preview <png dir>]

Writes RawAssets/Characters/Cast.blend, RawAssets/Characters/<name>_joints.json and
Assets/Art/Models/Characters/<Name><Part>.fbx for Lan and Mum (eleven poseable parts each, like the boss), and
Assets/Art/Models/Characters/LanPillion.fbx: Lan seated as a passenger, one mesh. Its pivot is on y 0 straight
below the centre of her seat contact, which sits at y 0.885 (the traffic bikes' SEAT_TOP); place it at bike-local
(0, 0, -0.75), about 0.35 m behind the rider (RawAssets/Traffic/build_traffic_bikes.py).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character_kit import (BLACK, BLUE, BLUE_GREY, BROWN, CHAR_DIR, FBX_DIR, MAX_TRIS, METAL, MINT, PALETTE,  # noqa: E402
                           PINK, RED, SKIN, STOOL_RED, TARP_BLUE, WHITE, Character, apply_pose, assemble, export,
                           to_blender, unity_rotation)

BLEND_PATH = os.path.join(CHAR_DIR, "Cast.blend")
SEAT_TOP = 0.885
PILLION_Z = -0.75


def lan(name="Lan", **extra):
    """Minh's girlfriend, 24: slim, 1.58 m, long straight hair with a clip, light blue blouse, white pleated skirt,
    a small shoulder bag and sandals."""
    acc = {"clip": BLUE, "bag": BROWN}
    acc.update(extra.pop("accessories", {}))
    return Character(name, height=1.58, build="slim", sex="female", hair="long", hair_colour=BLACK,
                     top="blouse", top_colour=BLUE_GREY, bottom="skirt", bottom_colour=WHITE,
                     feet="sandals", feet_colour=BROWN, accessories=acc, mouth=STOOL_RED, blush=True, seed=3,
                     **extra)


def mum():
    """Minh's mother, ~55: average build, 1.55 m, short permed hair, flowered pink đồ bộ with teal prints, plastic
    slippers and a ladle in her right hand."""
    return Character("Mum", height=1.55, build="average", sex="female", hair="perm", hair_colour=BLACK,
                     top="dobo", top_colour=PINK, bottom="dobo", bottom_colour=PINK, pattern=[TARP_BLUE, MINT],
                     feet="slippers", feet_colour=TARP_BLUE, accessories={"ladle": METAL}, mouth=STOOL_RED, seed=7,
                     belly=1.0)


POSES = {
    "Lan": {
        "wave": {"Torso": (0, 0, -3), "Head": (-4, 0, -8), "UpperArmR": (0, -10, 125), "ForearmR": (0, 0, 35),
                 "UpperArmL": (0, 0, -6)},
        "laugh": {"Torso": (12, 0, 0), "Head": (6, 0, 8), "UpperArmR": (-45, 0, -28), "ForearmR": (-125, -40, 0),
                  "UpperArmL": (-20, 0, -4), "ForearmL": (-70, 90, -40)},
    },
    "Mum": {
        "hips": {"Torso": (2, 0, 0), "Head": (-6, 0, 0), "UpperArmL": (20, 1, -30), "ForearmL": (-60, 8, 55),
                 "UpperArmR": (20, -1, 30), "ForearmR": (-60, -8, -55)},
        "ladle": {"Torso": (-3, 0, 0), "Head": (-8, 0, -5), "UpperArmR": (-20, 0, 70), "ForearmR": (0, 0, 80),
                  "UpperArmL": (0, 0, -8), "ForearmL": (-60, 0, 0)},
    },
}
BEND = {"ThighL": (-90, 0, 0), "ShinL": (90, 0, 0), "UpperArmR": (-90, 0, 0), "ForearmR": (-90, 0, 0),
        "Torso": (30, 0, 0), "Head": (-30, 0, 0)}   # joint gap test
PILLION = {"Torso": (20, 0, 0), "Head": (-20, 0, 0),
           "ThighL": (-60, 0, -32), "ShinL": (62, 0, 25), "ThighR": (-60, 0, 32), "ShinR": (62, 0, -25),
           "UpperArmL": (-12, 0, -10), "ForearmL": (-28, 0, 0), "UpperArmR": (-12, 0, 10), "ForearmR": (-28, 0, 0)}


def build_character(ch):
    objs = ch.build()
    tris = sum(len(o.data.polygons) for o in objs.values())
    assert tris <= MAX_TRIS, f"{ch.name}: {tris} triangles > {MAX_TRIS}"
    return objs, tris


def pillion():
    """Lan seated as a passenger, joined into one mesh with the pivot on the ground under her seat contact."""
    ch = lan("LanPillion", accessories={"helmet": RED})
    ch.seated_skirt = True
    objs = ch.build()
    joints = ch.joints()
    assemble(objs, joints)
    apply_pose(objs, joints, ch.name, PILLION)
    hips = objs[ch.name + "Hips"]
    world = [hips.matrix_world @ v.co for v in hips.data.vertices]
    low = min(p.z for p in world)
    contact = Vector((0, sum(p.y for p in world if p.z < low + 0.02) / len([p for p in world if p.z < low + 0.02]), low))
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs.values():
        o.select_set(True)
    bpy.context.view_layer.objects.active = hips
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.parent = None
    obj.data.transform(obj.matrix_world)
    obj.matrix_world.identity()
    sink = 0.01   # into the seat cushion
    obj.data.transform(Matrix.Translation(-contact + Vector((0, 0, SEAT_TOP - sink))))
    obj.name = obj.data.name = ch.name
    return obj


# ---------------------------------------------------------------- preview

def preview_scene():
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=30)
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("Ground")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.32, 0.28, 1)
    ground.data.materials.append(gmat)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    return mat


def shot(path, eye, target, lens, res=(800, 800)):
    scene = bpy.context.scene
    cam = scene.camera
    scene.render.resolution_x, scene.render.resolution_y = res
    cam.data.lens = lens
    cam.location = to_blender(eye)
    cam.rotation_euler = (Vector(to_blender(target)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def preview(cast, pillion_obj, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    mat = preview_scene()
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.materials:
            o.data.materials.append(mat)
    traffic = os.path.join(os.path.dirname(FBX_DIR), "Traffic")
    imported = []
    for n in ("TrafficDream", "TrafficRider"):
        bpy.ops.import_scene.fbx(filepath=os.path.join(traffic, n + ".fbx"))
        for o in bpy.context.selected_objects:
            o.data.materials.clear()
            o.data.materials.append(mat)
            imported.append(o)
    every = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"]

    def show(objs):
        for o in every:
            o.hide_render = o not in objs

    lineup_x = {"Lan": -0.45, "Mum": 0.45}
    for name, (ch, objs, joints) in cast.items():
        show(objs.values())
        apply_pose(objs, joints, name, {})
        c = (0, 0.8, 0)
        shot(os.path.join(out_dir, f"{name}_rest_front.png"), (0.6, 1.3, 3.0), c, 50)
        shot(os.path.join(out_dir, f"{name}_rest_side.png"), (3.0, 1.2, 0.3), c, 50)
        shot(os.path.join(out_dir, f"{name}_face.png"), (0.35, 1.45, 1.1), (0, 1.38, 0), 70)
        for pose, rot in POSES[name].items():
            apply_pose(objs, joints, name, rot)
            shot(os.path.join(out_dir, f"{name}_{pose}_front.png"), (0.8, 1.3, 2.8), c, 50)
            shot(os.path.join(out_dir, f"{name}_{pose}_34.png"), (2.2, 1.4, 1.9), c, 50)
        apply_pose(objs, joints, name, BEND)
        shot(os.path.join(out_dir, f"{name}_bend.png"), (2.2, 1.0, 1.4), (0, 0.8, 0), 50)
    for name, (ch, objs, joints) in cast.items():
        apply_pose(objs, joints, name, {}, root=(lineup_x[name], 0, 0))
    show([o for _, objs, _ in cast.values() for o in objs.values()])
    shot(os.path.join(out_dir, "cast_lineup.png"), (0.3, 1.2, 3.6), (0, 0.8, 0), 45, (1000, 800))
    pillion_obj.location = to_blender((0, 0, PILLION_Z))
    show(imported + [pillion_obj])
    for view, eye in {"side": (3.0, 1.2, -0.3), "rear34": (-2.2, 1.6, -3.0), "front34": (2.2, 1.6, 2.6),
                      "close": (1.6, 1.4, -0.9)}.items():
        shot(os.path.join(out_dir, f"LanPillion_{view}.png"), eye, (0, 0.95, -0.35), 50)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cast, report = {}, []
    for ch in (lan(), mum()):
        objs, tris = build_character(ch)
        for o in objs.values():
            export(o)   # exported at the world origin, so the FBX origin is the joint
        ch.write_joints()
        joints = ch.joints()
        assemble(objs, joints)
        apply_pose(objs, joints, ch.name, {})
        cast[ch.name] = (ch, objs, joints)
        report.append(f"{ch.name}: {tris} tris")
    pil = pillion()
    assert len(pil.data.polygons) <= MAX_TRIS
    export(pil)
    report.append(f"LanPillion: {len(pil.data.polygons)} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("CAST " + " | ".join(report))
    if "--preview" in argv:
        preview(cast, pil, argv[argv.index("--preview") + 1])


main()
