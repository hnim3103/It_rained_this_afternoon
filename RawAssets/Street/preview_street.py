"""Renders a street from the rider's eye (curb lane, 1.3 m) with the exported FBXs, to compare with the art references.

    OCIO=<config> blender --background --factory-startup --python RawAssets/Street/preview_street.py -- <out.png> [theme] [menu]

A stand-in for the segment StreetSegmentBuilder.cs bakes, for looking only: the houses' facades on x 8 turned to face
the road, trees, lamps and poles on the curb side, the canal and the far bank on the left. The ride is lit like the
reference frame (overcast, soft shadows, AO, fog fading to blue grey, AgX); "menu" switches to the menu camera under a
low golden sun with storm clouds. AgX needs an OCIO config this Blender's library can load (Blender 5.2's ships as
version 2.5: a copy with "ocio_profile_version: 2.4" works); without one the render falls back to Standard.
"""
import math
import os
import sys

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODELS = os.path.join(ROOT, "Assets", "Art", "Models")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

FAR = [f"Houses/TubeHouse{c}" for c in "EHGFDCBA"]
LOW = ["Houses/FarLowHouseA", "Houses/FarLowHouseB", "Houses/FarHouseD"] * 3
THEMES = {   # the theme table of StreetSegmentBuilder.cs, our own models only
    "default": dict(right=[f"Houses/TubeHouse{c}" for c in "ACBDHEFG"], far=FAR, tree="Props/StreetTree"),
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


def palette_material(image=PALETTE, roughness=0.8):
    mat = bpy.data.materials.new(os.path.basename(image))
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def add_fog(mat, colour, density):
    """Mixes the surface toward colour by 1 - exp(-density * distance from the camera)."""
    nt = mat.node_tree
    out = nt.nodes["Material Output"]
    surface = out.inputs["Surface"].links[0].from_socket
    cam = nt.nodes.new("ShaderNodeCameraData")
    k = nt.nodes.new("ShaderNodeMath")
    k.operation, k.inputs[1].default_value = "MULTIPLY", -density
    e = nt.nodes.new("ShaderNodeMath")
    e.operation = "EXPONENT"
    f = nt.nodes.new("ShaderNodeMath")
    f.operation, f.inputs[0].default_value = "SUBTRACT", 1.0
    glow = nt.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = tuple(colour) + (1,)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cam.outputs["View Distance"], k.inputs[0])
    nt.links.new(k.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], f.inputs[1])
    nt.links.new(f.outputs[0], mix.inputs["Fac"])
    nt.links.new(surface, mix.inputs[1])
    nt.links.new(glow.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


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
    wet = palette_material(roughness=float(os.environ.get("WET", "0.3")))   # the road and sidewalk shine in the rain (the game's wet-road shader)
    atlas = palette_material(os.path.join(ROOT, "Assets", "Art", "Textures", "SignAtlas.png"))

    tarps = ("Props/AwningTarpBlue", "Props/AwningTarpOrange", "Props/AwningTarpGreen")
    own_awning = {"Houses/TubeHouse" + c for c in "ACFH"}
    signs = {"Houses/TubeHouseE": ("SignPhoHaNoi", 3.10, 1.0), "Houses/TubeHouseF": ("SignNhaThuoc", 3.19, 1.0),
             "Houses/TubeHouseG": ("SignTapHoa", 3.00, 0.85), "Houses/TubeHouseH": ("SignTiemVang", 3.05, 1.0)}
    for z0 in (-50.0, 0.0, 50.0, 100.0, 150.0):
        place("Street/RoadSegment", 0, 0, z0, material=wet if not os.environ.get("DRY") else mat)
        for kit in ("RiverBank", "RiverRailing"):
            place("Street/" + kit, 0, 0, z0, material=mat)
        place("Street/RiverWater", 0, 0, z0, material=water)
        for z in (z0, z0 + 25):
            place("Street/PowerPole", 5.2, 0, z, material=mat)
            place("Street/WireBundle", 5.2, 0, z, material=mat)
        cursor, k = z0, int(z0) // 50
        for i, name in enumerate(theme["right"][k % 2 * 3:] + theme["right"][:k % 2 * 3]):
            objs = place(name, 8.0, 0.0, 0.0, -90.0, mat)
            w = max((o.dimensions.x for o in objs if o.type == "MESH"), default=6.0)   # the house's width, its own X
            for o in objs:
                if o.parent is None:
                    o.location = to_blender(8.0, 0.0, cursor + w / 2)
            if name in signs:
                sign, y, scale = signs[name]
                for o in place("Street/Signs/" + sign, 8.0 - 0.18, y, cursor + w / 2, -90.0, atlas):
                    o.scale = (scale,) * 3
            if theme is THEMES["default"] and name not in own_awning:   # every open shop front has its tarp
                place(tarps[(i + k) % 3], 8.0, 0.15, cursor + w / 2, -90.0, mat)
            if theme is THEMES["default"] and (i + k) % 3 == 0:
                place("Props/TableLowMetal", 6.7, 0.15, cursor + w / 2, 0, mat)
                for dz, stool in ((-0.6, "Props/StoolPlasticRed"), (0.6, "Props/StoolPlasticBlue"), (0.0, "Props/StoolPlasticRed")):
                    place(stool, 6.1 if dz == 0 else 6.7, 0.15, cursor + w / 2 + dz, 0, mat)
            cursor += w
            if cursor > z0 + 46:
                break
        far = 0.0
        for name in theme["far"]:      # across the canal, fronts to the road
            objs = place(name, -44.0, 0.0, 0.0, 90.0, mat)
            w = max((o.dimensions.x for o in objs if o.type == "MESH"), default=6.0)
            for o in objs:
                if o.parent is None:
                    o.location = to_blender(-44.0, 0.0, z0 + far + w / 2)
            far += w
        for z in range(int(z0) + 6, int(z0) + 50, 11):
            place(theme["tree"], -6.9, 0.15, z, 0, mat)     # the promenade trees
        for z in (6.25, 18.75, 31.25, 43.75):
            place(theme["tree"], 5.75, 0.15, z0 + z, 90 * (int(z) % 4), mat)   # the curb trees
        for z in (z0 + 12.5, z0 + 37.5):
            place("Props/StreetLamp", 5.2, 0.15, z, 90.0, mat)   # arm over the road
    menu = "menu" in argv[2:]
    if menu:
        print("PREVIEW cub", len(place("Traffic/TrafficCub", 7.1, 0.15, 28.0, 75.0, mat)))   # the parked Cub in the menu reference

    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    bpy.context.collection.objects.link(cam)
    cam.data.sensor_fit = "VERTICAL"
    if menu:   # the menu reference's camera, fitted on reference_menu.jpg (2026-11-22): a low wide shot from the kerb,
        # 0.6 m over the sidewalk, level (its verticals stay vertical) with the lens shifted up so the horizon sits at row
        # 407 of 572, turned 40 deg toward the shops so the street's vanishing point lands at x 880 of 1024, 67 deg tall
        cam.location = to_blender(4.9, 0.75, 30.75)   # just past a curb tree, out of the shot
        cam.rotation_euler = (math.radians(90), 0, math.radians(float(os.environ.get("YAW", "40.4"))))
        cam.data.angle_y = math.radians(67)
        cam.data.shift_y = 121 / 572   # in units of the fitted (vertical) side
    else:      # the reference frame's camera (the cockpit fit): the rider's eye 1.37 m up, 12 deg down, 70 deg tall;
        # 1.6 m out, its kerb (2.5-3 m to the right in the reference) and house fronts (6.8 m) land where the reference has them
        cam.location = to_blender(1.6, 1.37, -6.0)
        cam.rotation_euler = (math.radians(78), 0, math.radians(180))
        cam.data.angle_y = math.radians(70)
    cam.data.clip_end = 600
    bpy.context.scene.camera = cam

    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    nt = world.node_tree
    sky = (0.92, 0.76, 0.48) if menu else tuple(float(v) for v in os.environ.get("SKY", "0.37,0.48,0.60").split(","))
    nt.nodes["Background"].inputs["Color"].default_value = sky + (1,)
    nt.nodes["Background"].inputs["Strength"].default_value = 1.0
    for m in bpy.data.materials:   # distance fog fading to the sky's colour (a world volume renders black headless)
        add_fog(m, sky, 0.002 if menu else 0.0045)
    bpy.context.scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    if menu:   # low golden sun from down the street, long shadows across the road
        sun.data.energy, sun.data.color, sun.data.angle = 6.0, (1.0, 0.74, 0.45), math.radians(2)
        sun.rotation_euler = (math.radians(76), 0, math.radians(142))   # low, from across the canal and down the street
        cloud = bpy.data.materials.new("Cloud")
        cloud.use_nodes = True
        cloud.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.065, 0.1, 1)
        cloud.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.09, 0.11, 0.16, 1)
        cloud.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0
        for (x, y, z), r in (((-30, 70, -160), 22), ((-8, 78, -175), 26), ((-52, 74, -185), 24), ((-20, 92, -200), 28),
                             ((10, 84, -210), 22), ((-70, 86, -205), 20), ((-38, 100, -230), 30)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=to_blender(x, y, z))
            c = bpy.context.object
            c.scale = (1.3, 1.0, 0.75)
            c.data.materials.append(cloud)
    else:      # overcast: a weak, very soft sun
        sun.data.energy, sun.data.angle = 1.4, math.radians(40)
        sun.rotation_euler = (math.radians(35), math.radians(10), math.radians(150))
    bpy.context.collection.objects.link(sun)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.use_shadows = True
    scene.eevee.use_fast_gi = True          # ambient occlusion and bounce
    scene.eevee.fast_gi_distance = 3.5
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x, scene.render.resolution_y = 1024, 572
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = float(os.environ.get("EXPOSURE", "0" if menu else "-0.35"))   # matched to the reference's tones
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("PREVIEW wrote", out)


main()
