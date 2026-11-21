"""Renders a street from the rider's eye (outer lane, 1.3 m) with the exported FBXs, to compare with the art references.

    blender --background --factory-startup --python RawAssets/Street/preview_street.py -- <out.png> [theme] [menu]

A rough stand-in for the segment StreetSegmentBuilder.cs bakes, for looking only: houses' facades on x 8 turned to
face the road, trees and lamps on the curb side, the pack's sidewalk from PACK_MODELS when it is there.
"""
import math
import os
import sys

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODELS = os.path.join(ROOT, "Assets", "Art", "Models")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")
PACK = os.environ.get("PACK_MODELS", os.path.join(ROOT, "Assets", "ThirdParty", "SimplePolyCity", "Models"))

FAR = [f"Houses/FarHouse{c}" for c in "EHGFDCBA"]
LOW = ["Houses/FarLowHouseA", "Houses/FarLowHouseB", "Houses/FarHouseD"] * 3
THEMES = {   # the theme table of StreetSegmentBuilder.cs, our own models only
    "default": dict(right=[f"Houses/TubeHouse{c}" for c in "ABCDEFGH"], far=FAR, tree="Props/StreetTree"),
    "business": dict(right=["Houses/OfficeBlockA", "Houses/GlassShopFront", "Houses/OfficeBlockB", "Houses/OfficeBlockC"] * 2,
                     far=["Houses/FarOfficeA", "Houses/FarOfficeB", "Houses/FarHouseB", "Houses/FarHouseF"] * 2,
                     tree="Props/StreetTree"),
    "colonial": dict(right=["Houses/ColonialShophouseA", "Houses/ColonialShophouseB", "Houses/ColonialVilla"] * 3, far=LOW,
                     tree="Props/OldStreetTree"),
    "market": dict(right=["Houses/TubeHouseE", "Houses/CafeHouseA", "Houses/HemGateSmall", "Houses/TubeHouseF",
                          "Houses/CafeHouseB", "Houses/TubeHouseG", "Houses/TubeHouseH"], far=FAR, tree="Props/StreetTree"),
    "eatery": dict(right=["Houses/EateryFrontA", "Houses/TubeHouseE", "Houses/EateryFrontB", "Houses/TubeHouseC",
                          "Houses/TubeHouseG"] * 2, far=FAR, tree="Props/StreetTree"),
    "villas": dict(right=["Houses/VillaA", "Houses/VillaB", "Houses/VillaC", "Houses/TubeHouseG"] * 2, far=LOW,
                   tree="Props/StreetTree"),
}


def to_blender(x, y, z):
    return (-x, -z, y)


def palette_material():
    mat = bpy.data.materials.new("Palette")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def place(path, x, y, z, yaw=0.0, material=None):
    full = path if os.path.isabs(path) else os.path.join(MODELS, path + ".fbx")
    if not os.path.exists(full):
        print("PREVIEW missing", full)
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=full, axis_forward="-Z", axis_up="Y")
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.parent is None:
            o.location = to_blender(x, y, z)
            o.rotation_euler[2] -= math.radians(yaw)   # Unity yaw turns the other way in the mirrored Blender space
        if o.type == "MESH" and material is not None:
            o.data.materials.clear()
            o.data.materials.append(material)
    return objs


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else "/tmp/street.png"
    theme = THEMES[argv[1] if len(argv) > 1 else "default"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = palette_material()
    water = bpy.data.materials.new("Water")
    water.use_nodes = True
    water.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.16, 0.17, 1)
    walk = bpy.data.materials.new("Sidewalk")
    walk.use_nodes = True
    walk.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.41, 0.39, 1)

    for z0 in (0.0, 50.0, 100.0):
        place("Street/RoadSegment", 0, 0, z0, material=mat)
        for z in range(int(z0), int(z0) + 50, 10):
            place(os.path.join(PACK, "Road Sidewalk.fbx"), 6.45, 0.0, z + 5, 0, walk)
            place(os.path.join(PACK, "Road Sidewalk.fbx"), -6.45, 0.0, z + 5, 180, walk)
        for kit in ("RiverBank", "RiverRailing", "RiverWater", "PowerPole", "WireBundle"):
            place("Street/" + kit, 5.2 if kit in ("PowerPole", "WireBundle") else 0, 0, z0,
                  material=water if kit == "RiverWater" else mat)
        place("Street/PowerPole", 5.2, 0, z0 + 25, material=mat)
        place("Street/WireBundle", 5.2, 0, z0 + 25, material=mat)
        cursor = z0
        for i, name in enumerate(theme["right"]):
            objs = place(name, 8.0, 0.0, 0.0, -90.0, mat)
            w = max((o.dimensions.x for o in objs if o.type == "MESH"), default=6.0)   # the house's width, its own X
            for o in objs:
                if o.parent is None:
                    o.location = to_blender(8.0, 0.0, cursor + w / 2)
            if theme is THEMES["default"] and i % 3 == 1:
                place(("Props/AwningTarpBlue", "Props/AwningTarpOrange", "Props/AwningTarpGreen")[(i // 3 + int(z0) // 50) % 3],
                      8.0, 0.15, cursor + w / 2, -90.0, mat)
            cursor += w
            if cursor > z0 + 46:
                break
        for i, name in enumerate(theme["far"]):      # across the canal, fronts facing the road
            place(name, -44.0, 0.0, z0 + 2.5 + i * 5.5, 90.0, mat)
        for z in range(int(z0) + 6, int(z0) + 50, 11):
            place(theme["tree"], -6.9, 0.0, z, 0, mat)     # the promenade trees
            if theme is not THEMES["default"]:
                place(theme["tree"], 5.7, 0.15, z + 5, 0, mat)   # the themed streets line the curb too
        for z in (z0 + 12.5, z0 + 37.5):
            place("Props/StreetLamp", 5.2, 0.15, z, 90.0, mat)   # arm over the road
        if theme is not THEMES["default"]:
            continue
        place("Props/TableLowMetal", 7.0, 0.15, z0 + 21, 0, mat)
        place("Props/StoolPlasticRed", 6.5, 0.15, z0 + 20.5, 0, mat)
        place("Props/StoolPlasticBlue", 7.4, 0.15, z0 + 21.6, 0, mat)

    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    bpy.context.collection.objects.link(cam)
    cam.location = to_blender(-3.0, 1.3, -2.0)
    cam.rotation_euler = (math.radians(87), 0, math.radians(180))   # along Unity +Z, a little down
    cam.data.lens_unit = "FOV"
    cam.data.angle = math.radians(86)
    if "menu" in argv[2:]:   # MenuSceneBuilder.Backdrop's camera: on the outer lane at 2.2 m, turned 12° toward the shops
        cam.location = to_blender(-1.5, 2.2, 0.0)
        cam.rotation_euler = (math.radians(94), 0, math.radians(180 - 12))
        cam.data.sensor_fit = "VERTICAL"
        cam.data.angle_y = math.radians(55)
    bpy.context.scene.camera = cam

    world = bpy.data.worlds.new("Overcast")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.66, 0.7, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.3
    bpy.context.scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 1.5
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(140))
    bpy.context.collection.objects.link(sun)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1024, 572
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("PREVIEW wrote", out)


main()
