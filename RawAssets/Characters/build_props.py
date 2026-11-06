"""Builds four small hand props for the arrival scenes: Towel, Phone, BeerGlass and Ladle.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Characters/build_props.py [-- --preview <png dir>]

Writes Assets/Art/Models/Characters/<Name>.fbx. Same conventions as the Cigarette in build_cast_level1.py: authored in
Unity coordinates (metres, Y up), no materials, palette swatch UVs, origin at the point where the hand holds the prop,
which the game parents to the forearm part at the hand end.
  Towel     — draped over the hand: the fold runs along +Z through the origin, the halves hang down on -X and +X.
  Phone     — upright (long side along +Y), screen facing the holder (-Z), camera on the back (+Z); origin in the middle
              of the body a third of the way up.
  BeerGlass — upright, origin at the base centre.
  Ladle     — handle along +Z from the origin (its end), bowl at the far end opening up (+Y).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character_kit import (BLACK, BLUE_GREY, CREAM, DARK, GLASS, GOLD, METAL, PALETTE, TARP_BLUE, WHITE, Model,  # noqa: E402
                           box, export, loft, to_blender)

BUDGET = {"Towel": 120, "Phone": 60, "BeerGlass": 80, "Ladle": 80}


def add_by(m, part, colour_of):
    """Model.add with a colour per face: colour_of(face) -> swatch index."""
    vmap = {v: m.bm.verts.new(v.co.copy()) for v in part.verts}
    for f in part.faces:
        m.bm.faces.new([vmap[v] for v in f.verts])[m.col] = colour_of(f)
    part.free()


def sheet(rows):
    """A quad grid through rows of points (each row a list of the same length)."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(vs, vs[1:]):
        for k in range(len(a) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    return bm


def two_sided(m, bm, colour):
    """Adds an open sheet facing both ways (Unity culls back faces)."""
    back = bm.copy()
    bmesh.ops.reverse_faces(back, faces=back.faces)
    m.add(bm, colour)
    m.add(back, colour)


def towel():
    """A hand towel folded over the hand: cream, a blue stripe near each hem, soft wavy folds; 96 triangles."""
    m = Model("Towel")
    r = 0.032   # the fold's radius around the hand
    # Cross-section path (x, y, how much it may sway), from the left hem over the fold to the right hem.
    path = [(-0.040, -0.215, 1.0), (-0.038, -0.185, 0.9), (-0.036, -0.160, 0.8), (-0.034, -0.100, 0.5),
            (-r, -0.020, 0.1)]
    path += [(r * math.cos(a), r * math.sin(a) - 0.002, 0.0) for a in (math.radians(140), math.radians(90),
                                                                       math.radians(40))]
    path += [(r, -0.020, 0.1), (0.035, -0.090, 0.5), (0.038, -0.140, 0.8), (0.041, -0.165, 0.9),
             (0.044, -0.195, 1.0)]
    stripe = {1, 10}   # the bands between path points 1-2 and 10-11
    zs = (-0.075, -0.012, 0.075)
    rows = []
    for i, (x, y, sway) in enumerate(path):
        side = -1 if i < 6 else 1
        row = []
        for j, z in enumerate(zs):
            fold = 0.014 * sway * math.sin(2.4 * j + 0.8 * side)   # soft vertical folds, out of step on each half
            row.append((x + side * fold, y - 0.008 * sway * (j == 1), z))
        rows.append(row)
    for i in range(len(rows) - 1):
        two_sided(m, sheet(rows[i:i + 2]), TARP_BLUE if i in stripe else CREAM)
    return m.build()


def phone():
    """15 x 7.5 x 0.9 cm smartphone: chamfered black body, lighter front frame, dark screen, camera bump; 56 tris."""
    m = Model("Phone")
    w, h, d = 0.075, 0.15, 0.009
    y0 = -h / 3   # origin a third of the way up
    body = box((-w / 2, y0, -d / 2), (w / 2, y0 + h, d / 2), bevel_w=0.0022)
    add_by(m, body, lambda f: DARK if f.normal.z < -0.9 else BLACK)
    inset = 0.0035
    screen = bmesh.new()
    zs = -d / 2 - 0.0003
    vs = [screen.verts.new(p) for p in ((-w / 2 + inset, y0 + 0.008, zs), (w / 2 - inset, y0 + 0.008, zs),
                                        (w / 2 - inset, y0 + h - 0.008, zs), (-w / 2 + inset, y0 + h - 0.008, zs))]
    screen.faces.new(list(reversed(vs)))   # facing -Z
    m.add(screen, GLASS)
    bump = box((-w / 2 + 0.007, y0 + h - 0.032, d / 2 - 0.0005), (-w / 2 + 0.027, y0 + h - 0.008, d / 2 + 0.0022))
    bmesh.ops.delete(bump, geom=[f for f in bump.faces if f.normal.z < -0.9], context="FACES")
    add_by(m, bump, lambda f: METAL if f.normal.z > 0.9 else DARK)
    return m.build()


def beer_glass():
    """13 cm beer glass, tapered, half full of amber beer under a white head, pale blue-grey glass; 76 triangles."""
    m = Model("BeerGlass")
    n, ph = 8, math.pi / 8
    beer = loft([((0, 0, 0), 0.029, 0.029), ((0, 0.062, 0), 0.0325, 0.0325)], n, ref=(1, 0, 0), phase=ph)
    bmesh.ops.delete(beer, geom=[f for f in beer.faces if f.normal.y > 0.9], context="FACES")
    m.add(beer, GOLD)
    foam = loft([((0, 0.062, 0), 0.0325, 0.0325), ((0, 0.078, 0), 0.0335, 0.0335)], n, ref=(1, 0, 0), phase=ph)
    bmesh.ops.delete(foam, geom=[f for f in foam.faces if f.normal.y < -0.9], context="FACES")
    m.add(foam, WHITE)
    glass = loft([((0, 0.078, 0), 0.0335, 0.0335), ((0, 0.13, 0), 0.0365, 0.0365)], n, ref=(1, 0, 0), phase=ph,
                 caps=False)
    two_sided(m, glass, BLUE_GREY)   # the dark window swatch read as a black cup
    return m.build()


def ladle():
    """Soup ladle: a 30 cm flat metal handle bending down into an 8 cm bowl; 72 triangles."""
    m = Model("Ladle")
    rim_y, cz, rb = -0.035, 0.34, 0.04
    handle = loft([((0, 0, 0), 0.007, 0.0025), ((0, -0.002, 0.15), 0.0055, 0.0025),
                   ((0, -0.012, 0.27), 0.005, 0.0025), ((0, rim_y + 0.002, cz - rb + 0.004), 0.005, 0.0025)],
                  4, ref=(1, 0, 0), phase=math.pi / 4)
    m.add(handle, METAL)
    bowl = loft([((0, rim_y, cz), rb, rb), ((0, rim_y - 0.03, cz), rb * 0.66, rb * 0.66)], 8, ref=(1, 0, 0),
                phase=math.pi / 8)
    bmesh.ops.delete(bowl, geom=[f for f in bowl.faces if f.normal.y > 0.9], context="FACES")   # open at the rim
    two_sided(m, bowl, METAL)
    return m.build()


def check(obj):
    tris = len(obj.data.polygons)
    assert tris <= BUDGET[obj.name], f"{obj.name}: {tris} triangles > {BUDGET[obj.name]}"
    assert all(len(p.vertices) == 3 for p in obj.data.polygons), f"{obj.name}: a face is not a triangle"
    uv = obj.data.uv_layers[0].data
    assert all(Vector(uv[i].uv).length > 1e-4 for p in obj.data.polygons for i in p.loop_indices), \
        f"{obj.name}: a face sits at UV 0,0"
    return tris


# ---------------------------------------------------------------- preview

def preview(props, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    mat = bpy.data.materials.new("PalettePreview")
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(PALETTE)
    tex.interpolation = "Closest"
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    mat.node_tree.links.new(tex.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    spots = {"Towel": (-0.33, 0.24, 0), "Phone": (-0.13, 0.055, 0), "BeerGlass": (0.04, 0, 0),
             "Ladle": (0.2, 0.075, -0.16)}
    for o in props:
        o.data.materials.append(mat)
        o.location = to_blender(spots[o.name])
    # 10 cm cube for scale on a 10 cm checker floor
    bpy.ops.mesh.primitive_cube_add(size=0.1, location=to_blender((0.42, 0.05, 0.1)))
    bpy.ops.mesh.primitive_plane_add(size=3)
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("Checker")
    fn = fmat.node_tree.nodes
    chk = fn.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 15   # 3 m / 15 = 0.2 m per checker pair -> 0.1 m squares
    chk.inputs["Color1"].default_value = (0.35, 0.32, 0.28, 1)
    chk.inputs["Color2"].default_value = (0.28, 0.26, 0.23, 1)
    fmat.node_tree.links.new(chk.outputs["Color"], fn["Principled BSDF"].inputs["Base Color"])
    floor.data.materials.append(fmat)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.65, 1)
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"

    def shot(name, eye, target, lens, res=(1400, 800)):
        scene.render.resolution_x, scene.render.resolution_y = res
        cam.data.lens = lens
        cam.location = to_blender(eye)
        cam.rotation_euler = (Vector(to_blender(target)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, name)
        bpy.ops.render.render(write_still=True)

    shot("props.png", (0.25, 0.45, 1.05), (0.02, 0.07, 0), 45)
    shot("props_back.png", (-0.35, 0.4, -0.9), (0.02, 0.07, 0), 45)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    props = [towel(), phone(), beer_glass(), ladle()]
    for o in props:
        tris = check(o)
        export(o)
        print(f"{o.name}: {tris}")
    if "--preview" in argv:
        preview(props, argv[argv.index("--preview") + 1])


main()
