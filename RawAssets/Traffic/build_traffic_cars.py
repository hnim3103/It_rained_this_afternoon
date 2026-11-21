"""Builds the traffic cars, taxis and bus in the reference view's look (designer, 2026-11-22): rounded low-poly bodies,
flat palette colours, dark glass, chunky wheels; the taxis one colour each with a yellow roof sign.

Run headless from the repository root, after build_traffic_bikes.py (whose kit it reuses):
    blender --background --factory-startup --python RawAssets/Traffic/build_traffic_cars.py [-- --preview <png dir>]

Writes Assets/Art/Models/Traffic/<Name>.fbx: TrafficTaxi (green), TrafficTaxiPink, TrafficCar (blue), TrafficCarWhite
and TrafficBus. Same conventions as the bikes: Unity coordinates (metres, Y up, travelling toward +Z), pivot at the
centre of the footprint on the road, no materials, each face's UVs on one swatch of Assets/Art/Textures/Palette.png.
Footprints stay inside the VehicleType sizes: cars 4.5 m × 0.6 lane (1.8 m), the bus 10 m × 0.8 lane (2.4 m).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import build_traffic_bikes as kit   # noqa: E402  (the shared primitives and Model)
from build_traffic_bikes import Model, box, cylinder_x, profile   # noqa: E402

PINK, GREEN, BLUE, WHITE, RED, YELLOW, CREAM = 3, 11, 10, 18, 8, 9, 0
GLASS, METAL, DARK, TYRE = 6, 7, 16, 23
CLEAR, BUMPER = 4, 25   # the reference's light blue-grey glass, grey bumpers


def wheels(m, xs, zs, radius, width):
    for x in xs:
        for z in zs:
            m.add(cylinder_x((x, radius, z), radius, width, 12, chamfer=0.04), TYRE)
            m.add(cylinder_x((x + math.copysign(0.02, x), radius, z), radius * 0.5, width, 8), METAL)


def car(name, body, taxi=False):
    """A rounded little car as in the reference view, 4.4 × 1.76 m: short nose, tall rounded cabin of light glass,
    body-coloured roof; the taxis are sedans with a trunk and a yellow roof sign, the others hatchbacks."""
    m = Model(name)
    hw = 0.86
    tail = -2.1 if taxi else -2.0
    deck = -1.25 if taxi else -1.8           # where the cabin meets the trunk / the tailgate
    lower = [(tail, 0.32), (2.12, 0.32), (2.2, 0.45), (2.18, 0.62), (2.02, 0.76), (1.5, 0.84), (0.95, 0.88),
             (deck, 0.9), (tail + 0.12, 0.86), (tail - 0.05, 0.72), (tail - 0.07, 0.5)]
    m.add(profile(lower, lambda z, y: hw - 0.12 * max(0.0, y - 0.6), 0.09), body)

    def cabin_w(z, y):                       # the cabin leans in toward the roof
        return 0.8 - 0.3 * (y - 0.86)
    back = (-0.75, -0.95) if taxi else (-1.2, -1.45)
    cabin = [(1.0, 0.86), (deck - 0.1, 0.86), (deck + 0.02, 0.95), (back[1], 1.4), (back[0], 1.47), (0.15, 1.47),
             (0.35, 1.4)]
    m.add(profile(cabin, cabin_w, 0.05), CLEAR)
    m.add(profile([(0.32, 1.38), (back[1] - 0.02, 1.38), (back[0], 1.49), (0.15, 1.49)],
                  lambda z, y: cabin_w(z, y) + 0.012, 0.03), body)                          # the roof
    m.add(profile([(-0.2, 0.86), (-0.32, 0.86), (-0.32, 1.42), (-0.2, 1.42)],
                  lambda z, y: cabin_w(z, y) + 0.01), body)                                 # the B pillar
    for x in (-hw, hw - 0.04):                                                              # door mirrors
        m.add(box((x, 0.9, 0.75), (x + 0.08, 1.0, 0.88), 0.015), body)

    m.add(box((-hw - 0.01, 0.3, 2.06), (hw + 0.01, 0.48, 2.24), 0.06), BUMPER)
    m.add(box((-hw - 0.01, 0.3, tail - 0.12), (hw + 0.01, 0.48, tail + 0.06), 0.06), BUMPER)
    m.add(box((-0.2, 0.34, 2.2), (0.2, 0.46, 2.26)), WHITE)                                # number plates
    m.add(box((-0.2, 0.52, tail - 0.1), (0.2, 0.64, tail - 0.04)), WHITE)
    for sign in (-1, 1):
        m.add(box((sign * 0.45, 0.56, 2.1), (sign * 0.74, 0.68, 2.21), 0.025), CREAM)      # headlights
        m.add(box((sign * 0.5, 0.62, tail - 0.1), (sign * 0.76, 0.76, tail), 0.02), RED)   # tail lights
    wheels(m, (-0.74, 0.74), (-1.35, 1.35), 0.34, 0.24)
    if taxi:
        m.add(box((-0.25, 1.49, -0.45), (0.25, 1.66, -0.15), 0.04), YELLOW)               # the roof sign
    return m.build()


def bus():
    """A Saigon city bus, 9.6 × 2.3 m: green body, cream roof band, a dark band of windows and a tall windscreen."""
    m = Model("TrafficBus")
    hw = 1.15
    shell = [(-4.8, 0.35), (4.8, 0.35), (4.88, 0.6), (4.8, 2.85), (4.55, 3.05), (-4.6, 3.05), (-4.8, 2.85),
             (-4.88, 0.6)]
    m.add(profile(shell, lambda z, y: hw, 0.1), GREEN)
    m.add(profile([(4.6, 2.62), (-4.62, 2.62), (-4.6, 3.07), (4.5, 3.07)], lambda z, y: hw + 0.012, 0.05), CREAM)
    m.add(profile([(4.83, 1.55), (-4.85, 1.55), (-4.83, 2.55), (4.81, 2.55)], lambda z, y: hw + 0.015), CLEAR)
    m.add(box((-1.0, 1.0, 4.86), (1.0, 2.7, 4.9)), CLEAR)                                 # windscreen
    m.add(box((hw, 0.45, 3.1), (hw + 0.02, 2.55, 4.0)), CLEAR)                            # front door, curb side
    m.add(box((hw, 0.45, -0.6), (hw + 0.02, 2.55, 0.3)), CLEAR)                           # middle door
    for z in (-2.6, -0.9, 0.9, 2.6):                                                      # pillars between windows
        m.add(box((-hw - 0.03, 1.55, z - 0.06), (hw + 0.03, 2.55, z + 0.06)), GREEN)
    m.add(box((-hw - 0.02, 0.3, 4.82), (hw + 0.02, 0.55, 4.95), 0.05), DARK)              # bumpers
    m.add(box((-hw - 0.02, 0.3, -4.95), (hw + 0.02, 0.55, -4.82), 0.05), DARK)
    for sign in (-1, 1):
        m.add(box((sign * 0.7, 0.7, 4.86), (sign * 1.0, 0.86, 4.93), 0.02), CREAM)
        m.add(box((sign * 0.72, 0.7, -4.93), (sign * 1.02, 0.9, -4.86), 0.02), RED)
    wheels(m, (-1.0, 1.0), (-2.9, 3.2), 0.5, 0.34)
    return m.build()


def models():
    return [car("TrafficTaxi", GREEN, taxi=True), car("TrafficTaxiPink", PINK, taxi=True), car("TrafficCar", BLUE),
            car("TrafficCarWhite", WHITE), bus()]


def preview(objs, out_dir):
    """The reference's view: from a rider's eye (1.3 m), behind and a little left, traffic ahead on a wet grey road."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(kit.PALETTE)
    tex.interpolation = "Closest"
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.6
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    for obj in objs.values():
        obj.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=200)
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("Road")
    gmat.use_nodes = True
    gb = gmat.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.11, 0.115, 0.13, 1)
    gb.inputs["Roughness"].default_value = 0.25
    ground.data.materials.append(gmat)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.0
    sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(30))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.66, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 22
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "Standard"
    # the reference shot: the rider in the second lane, a taxi ahead to the left, bikes and cars further up the road
    blue, yellow = (kit.COAT_BLUE, kit.BLUE), (kit.COAT_YELLOW, kit.RED)
    riders = {(0.7, 7.5): (kit.wave, blue), (3.9, 11.0): (kit.dream, None), (6.3, 7.5): (kit.cub, blue),
              (5.0, 18.0): (kit.vision, yellow)}
    extras = []
    for (x, z), (make_bike, coat) in riders.items():
        person = kit.rider() if coat is None else kit.raincoat_rider(f"Coat{x}", *coat)
        for obj in (make_bike(), person):
            obj.data.materials.append(mat)
            obj.location = kit.to_blender((x, 0, z))
            extras.append(obj)
    placed = {"TrafficTaxi": (1.9, 9.5), "TrafficTaxiPink": (2.0, 27.0), "TrafficCar": (4.3, 25.0),
              "TrafficCarWhite": (5.6, 33.0), "TrafficBus": (-0.6, 60.0)}
    for name, (x, z) in placed.items():
        objs[name].location = kit.to_blender((x, 0, z))
    for z in range(2, 60, 6):                                                    # lane dashes, for scale
        for x in (3.1, 6.1):
            dash = kit.Model(f"Dash{x}_{z}")
            dash.add(box((x - 0.06, 0.0, z), (x + 0.06, 0.01, z + 2.5)), WHITE)
            d = dash.build()
            d.data.materials.append(mat)
    # the reference's framing: eye 1.35 m up in the second lane, the horizon at 43 % of the height, ~78° across
    cam.data.lens = 22
    cam.location = kit.to_blender((4.7, 1.35, 0.0))
    aim = Vector(kit.to_blender((4.5, 1.35 - 20.0 * math.tan(math.radians(4.5)), 20.0)))
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(out_dir, "traffic_rider_view.png")
    bpy.ops.render.render(write_still=True)
    for obj in extras:
        obj.hide_render = True
    # each model alone, 3/4 front and 3/4 rear
    for name in placed:
        for other in placed:
            objs[other].hide_render = other != name
        objs[name].location = (0, 0, 0)
        size = 12.0 if name == "TrafficBus" else 6.0
        for view, eye in (("front34", (size * 0.7, size * 0.35, size * 0.8)), ("rear34", (-size * 0.6, size * 0.4, -size * 0.8))):
            cam.data.lens = 35
            cam.location = kit.to_blender(eye)
            aim = Vector(kit.to_blender((0, 1.0, 0)))
            cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = os.path.join(out_dir, f"{name}_{view}.png")
            bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(kit.FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = {}
    for obj in models():
        kit.export(obj)
        objs[obj.name] = obj
        print(f"CARS {obj.name}: {len(obj.data.polygons)} tris, "
              f"{obj.dimensions.x:.2f} × {obj.dimensions.y:.2f} × {obj.dimensions.z:.2f} m")
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


if __name__ == "__main__":
    main()
