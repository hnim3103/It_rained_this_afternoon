"""Builds the traffic cars, taxis and bus in the reference view's look (designer, 2026-11-22): rounded low-poly bodies,
flat palette colours, dark glass, chunky wheels; the taxis with a yellow roof sign.

Run headless from the repository root, after build_traffic_bikes.py (whose kit it reuses):
    blender --background --factory-startup --python RawAssets/Traffic/build_traffic_cars.py [-- --preview <png dir>]

Writes Assets/Art/Models/Traffic/<Name>.fbx: TrafficTaxi (rainbow patchwork, brick-red nose), TrafficTaxiPink, TrafficCar (blue), TrafficCarWhite
and TrafficBus. Same conventions as the bikes: Unity coordinates (metres, Y up, travelling toward +Z), pivot at the
centre of the footprint on the road, no materials, each face's UVs on one swatch of Assets/Art/Textures/Palette.png.
Footprints stay inside the VehicleType sizes: cars 4.5 m × 0.6 lane (1.8 m), the bus 10 m × 0.8 lane (2.4 m).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(__file__))
import build_traffic_bikes as kit   # noqa: E402  (the shared primitives and Model)
from build_traffic_bikes import Model, box, cylinder_x, profile   # noqa: E402

PINK, GREEN, BLUE, WHITE, RED, YELLOW, CREAM = 3, 11, 10, 18, 8, 9, 0
GLASS, METAL, DARK, TYRE = 6, 7, 16, 23
CLEAR, BUMPER = 4, 25   # the bus's light blue-grey glass, grey bumpers
# the reference taxi's own colours (sampled from reference_hud.jpg): hood blue, pink, yellow, green, brick-red nose,
# the cars' dark blue-grey glass; and the grille, plate and headlights
TAXI_BLUE, TAXI_PINK, TAXI_YELLOW, TAXI_GREEN, TAXI_NOSE, CAR_GLASS = 44, 45, 46, 47, 60, 61
GRILLE, PLATE, HEADLIGHT, ORANGE = 17, 19, 0, 13   # the headlights cream like the reference's


def cut(bm, values, axis):
    """Slices a shell across one axis (0 X, 1 Y, 2 Z), so a painter can give each panel its own colour."""
    no = Vector([1.0 if i == axis else 0.0 for i in range(3)])
    for v in values:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=no * v, plane_no=no)
    return bm


def headlights(m, shell, zf):
    """Cream lamps swept round the nose corners as on the reference: a teardrop of rings, each laid on the rounded
    body where a ray toward the corner meets it, thin at the grille and widest where it wraps onto the side."""
    tree = BVHTree.FromBMesh(shell)
    for s in (-1, 1):
        rays = [(Vector((s * 0.34, 0.77, zf + 1.0)), Vector((0, 0, -1)))]
        for k in range(7):
            a = math.radians(80 * k / 6)
            d = Vector((s * math.sin(a), 0, math.cos(a)))
            rays.append((Vector((s * 0.42, 0.77 + 0.05 * k / 6, zf - 0.30)) + d * 2, -d))
        rings = []
        for i, (origin, d) in enumerate(rays):
            hit, normal, _, _ = tree.ray_cast(origin, d)
            t = i / (len(rays) - 1)
            rings.append((tuple(hit + normal * 0.015), 0.05 + 0.06 * t ** 0.6, 0.03))
        m.add(kit.loft(rings, 8, ref=(0, 1, 0)), HEADLIGHT)


def wheels(m, xs, zs, radius, width):
    for x in xs:
        for z in zs:
            m.add(cylinder_x((x, radius, z), radius, width, 12, chamfer=0.04), TYRE)
            m.add(cylinder_x((x + math.copysign(0.02, x), radius, z), radius * 0.5, width, 8), METAL)


def car(name, body, taxi=False, fascia=None, panels=None):
    """The reference view's little car (measured on Docs/references/reference_hud.jpg, 2026-11-22): a chunky hatchback
    as tall as it is wide, 3.6 × 1.5 m, its tall nose up to 0.95 m, a short hood sloping up to a big dark windscreen
    framed by thick pillars, a rounded roof. `fascia` paints the nose, a colour or a painter (the rainbow taxi's is brick red), `panels`(z, y,
    normal) the rainbow taxi's patchwork; the taxis carry a yellow roof sign."""
    m = Model(name)
    zf, zr, hw = 1.8, -1.8, 0.75
    lower = [(zr + 0.05, 0.30), (zf - 0.05, 0.30), (zf, 0.40), (zf + 0.02, 0.62), (zf - 0.02, 0.80), (zf - 0.15, 0.92),
             (zf - 0.55, 1.01), (zf - 0.85, 1.08), (zr + 0.25, 1.06), (zr + 0.05, 0.95), (zr - 0.02, 0.75),
             (zr, 0.45), (zr + 0.03, 0.33)]
    nose = fascia if fascia is not None else body

    def paint(c, n):
        # the nose: its upright face, and round the corners below the lamps (its sloping top belongs to the hood)
        if c.z > zf - 0.32 and n.y < 0.55 and (n.z > 0.8 or c.y < 0.74):
            return nose(c, n) if callable(nose) else nose
        return panels(c, n) if panels else body
    # narrower at the very front, then rounded like the reference: soft hood edges, nose corners and bumper
    shell = profile(lower, lambda z, y: hw - 0.3 * max(0.0, y - 0.85) - 0.1 * max(0.0, z - (zf - 0.25)) / 0.25)
    kit.bevel(shell, 0.12, segments=3)
    headlights(m, shell, zf)
    m.add(cut(cut(shell, PANEL_CUTS + (zf - 0.32,), 2), (0.74,), 1), paint)

    def cabin_w(z, y):                       # the cabin leans in toward the roof
        return 0.70 - 0.28 * max(0.0, y - 1.0)
    cabin = profile([(zf - 0.88, 1.0), (zr + 0.15, 1.0), (zr + 0.45, 1.53), (zf - 1.55, 1.55)], cabin_w)
    m.add(kit.bevel(cabin, 0.10, segments=3), body)                          # a rounded roof
    # glass, a few mm proud of the cabin: windscreen between thick pillars, side windows, rear window
    ws = [(zf - 1.0, 1.11), (zf - 0.94, 1.09), (zf - 1.41, 1.49), (zf - 1.47, 1.50)]
    m.add(profile(ws, lambda z, y: cabin_w(z, y) - 0.12, 0.0), CAR_GLASS)
    # side windows: the front one leaves a thick A-pillar behind the windscreen; a black B-pillar between them
    for z0, z1 in ((zf - 1.14, -0.05), (-0.17, zr + 0.55)):
        side = [(z0, 1.11), (z1, 1.11), (z1 + (0.18 if z1 < 0 else 0.0), 1.45), (z0 - (0.41 if z0 > 0 else 0.0), 1.45)]
        m.add(profile(side, lambda z, y: cabin_w(z, y) + 0.008), CAR_GLASS)
    m.add(profile([(-0.03, 1.09), (-0.19, 1.09), (-0.19, 1.47), (-0.03, 1.47)], lambda z, y: cabin_w(z, y) + 0.004),
          DARK)
    m.add(profile([(zr + 0.19, 1.12), (zr + 0.14, 1.10), (zr + 0.40, 1.47), (zr + 0.45, 1.48)],
                  lambda z, y: cabin_w(z, y) - 0.12), CAR_GLASS)
    for s in (-1, 1):                                                            # door mirrors, black
        m.add(box((s * 0.70, 1.07, zf - 1.04), (s * 0.86, 1.18, zf - 0.94), 0.02), DARK)

    # the nose: dark grille between the headlights, plate, dark intake under it (the rainbow taxi's), bumper lip
    m.add(box((-0.30, 0.70, zf - 0.04), (0.30, 0.83, zf + 0.03), 0.02), GRILLE)
    m.add(box((-0.52, 0.42, zf - 0.04), (0.52, 0.54, zf + 0.04), 0.02), GRILLE)
    m.add(box((-0.20, 0.55, zf), (0.20, 0.65, zf + 0.045)), PLATE)
    m.add(box((0.46, 0.45, zf), (0.56, 0.50, zf + 0.045)), ORANGE)              # a reflector by the intake
    # the back: tail lights high on the corners, plate, bumper
    for s in (-1, 1):
        m.add(box((s * 0.48, 0.74, zr - 0.04), (s * 0.72, 0.92, zr + 0.05), 0.02), RED)
    m.add(box((-0.2, 0.55, zr - 0.05), (0.2, 0.65, zr)), PLATE)
    m.add(box((-hw, 0.30, zr - 0.06), (hw, 0.46, zr + 0.1), 0.05), GRILLE)
    wheels(m, (-0.63, 0.63), (zr + 0.62, zf - 0.62), 0.32, 0.22)
    if taxi:   # the roof sign: a yellow wedge, narrower on top
        m.add(profile([(-0.15, 1.54), (0.15, 1.54), (0.10, 1.69), (-0.10, 1.69)], lambda z, y: 0.21 - 0.4 * (y - 1.54)),
              TAXI_YELLOW)
    return m.build()


PANEL_CUTS = (0.85, -0.1, -1.0)   # where rainbow() changes colour along the body


def rainbow(c, n):
    """The reference taxi's patchwork: blue hood, pink fenders, a yellow front door, green rear door and roof."""
    if n.y > 0.6 and c.z > 0.85:
        return TAXI_BLUE
    if c.z > 0.85:
        return TAXI_PINK
    if c.z > -0.1:
        return TAXI_YELLOW
    if c.z > -1.0:
        return TAXI_GREEN
    return TAXI_PINK


def pink_nose(c, n):
    """The pink taxi's nose: pink up to the headlights, a dark grey bumper below them."""
    return TAXI_PINK if c.y > 0.62 else GRILLE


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
    return [car("TrafficTaxi", TAXI_GREEN, taxi=True, fascia=TAXI_NOSE, panels=rainbow),
            car("TrafficTaxiPink", TAXI_PINK, taxi=True, fascia=pink_nose), car("TrafficCar", BLUE),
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
