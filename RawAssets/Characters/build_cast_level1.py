"""Builds Level 1's arrival-scene cast with character_kit.py: Minh (the player, helmet on, visor down), MinhPoncho
(the same Minh in a blue bat-wing raincoat), two office coworkers, and the boss's cigarette.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Characters/build_cast_level1.py [-- --preview <png dir>]

Writes Assets/Art/Models/Characters/<Name><Part>.fbx (eleven poseable parts each), Cigarette.fbx (pivot at the filter
end, length along +Z), RawAssets/Characters/<name>_joints.json and RawAssets/Characters/Level1Cast.blend.

Options the kit lacks live in Rider (a Character subclass): a 3/4 commuter helmet with the visor down instead of a
face, long sleeves, a backpack, and the áo mưa cánh dơi poncho (cape, wide sleeves, hood over the helmet).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from character_kit import (BLACK, BLUE_GREY, CHAR_DIR, COAT_BLUE, CONCRETE, CREAM, DARK, FBX_DIR, GLASS, GOLD,  # noqa: E402
                           MAX_TRIS, NAVY, ORANGE, PALETTE, PINK, RED, SKY, STOOL_RED, TARP_BLUE, WHITE, Character,
                           Model, apply_pose, assemble, box, ellipsoid, export, lerp, loft, profile, to_blender)

BLEND_PATH = os.path.join(CHAR_DIR, "Level1Cast.blend")
HELMET_C = (0, 1.635, -0.012)   # helmet centre, boss frame


def keep_faces(bm, test):
    """Deletes the faces whose centre fails test(centre)."""
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not test(f.calc_center_median())], context="FACES")
    return bm


def double(bm):
    """A reversed, very slightly shrunk copy, so an open sheet shows from inside too (Unity culls back faces)."""
    back = bm.copy()
    bmesh.ops.reverse_faces(back, faces=back.faces)
    return back


def facing(c, centre, limit):
    """True when centre point c lies within `limit` radians of +Z, seen from the vertical axis through `centre`."""
    return abs(math.atan2(c.x, c.z - centre[2])) < limit


class Rider(Character):
    """helmet: shell colour of a 3/4 helmet with a tinted visor down (replaces the face); long_sleeves;
    backpack: colour; poncho: colour of a bat-wing raincoat over everything."""

    def __init__(self, name, helmet=None, long_sleeves=False, backpack=None, poncho=None, **kw):
        super().__init__(name, **kw)
        self.helmet, self.long_sleeves, self.backpack, self.poncho = helmet, long_sleeves, backpack, poncho

    # ------------------------------------------------------------ sleeves

    def _sleeved(self, fn, *a):
        real = self.top
        if self.long_sleeves:
            self.top = "aodai"   # the kit's ao dai sleeve runs to the wrist in the top colour
        try:
            return fn(*a)
        finally:
            self.top = real

    def upper_arm(self, side, s):
        return self._sleeved(super().upper_arm, side, s)

    def forearm(self, side, s):
        return self._sleeved(super().forearm, side, s)

    # ------------------------------------------------------------ extras added before each part is built

    def finish(self, m, joint):
        part = m.name[len(self.name):]
        extra = getattr(self, "extra_" + part.rstrip("LR"), None)
        if extra:
            extra(m, -1 if part.endswith("L") else 1)
        return super().finish(m, joint)

    def extra_Torso(self, m, _):
        fz = self.torso_front
        if self.backpack is not None and not self.poncho:
            c = self.backpack
            m.add(box((-0.13, 1.04, -0.25), (0.13, 1.38, -0.105), 0.03), c)
            m.add(box((-0.1, 1.08, -0.275), (0.1, 1.2, -0.24), 0.012), c)                 # front pocket
            m.add(box((-0.03, 1.38, -0.19), (0.03, 1.40, -0.16)), BLACK)                  # grab handle
            for s in (-1, 1):   # shoulder straps over the collarbones, down the chest, back under the arms
                pts = [(s * 0.09, 1.40, -0.12), (s * 0.095, 1.455, -0.04), (s * 0.1, 1.40, fz(s * 0.1, 1.40) + 0.012),
                       (s * 0.115, 1.22, fz(s * 0.115, 1.22) + 0.012), (s * 0.15, 1.10, fz(s * 0.15, 1.10) + 0.004),
                       (s * 0.17, 1.06, -0.06)]
                m.add(loft([(p, 0.02, 0.006) for p in pts], 4, phase=math.pi / 4), BLACK)
        if self.poncho is not None:
            c = self.poncho
            rings = [((0, 0.98, 0.03), 0.32, 0.235), ((0, 1.12, 0.035), 0.31, 0.225), ((0, 1.27, 0.01), 0.295, 0.205),
                     ((0, 1.37, -0.015), 0.26, 0.175), ((0, 1.43, -0.015), 0.17, 0.125),
                     ((0, 1.475, -0.012), 0.092, 0.08)]
            cape = loft(rings, 12, phase=math.pi / 12, caps=False)
            for v in cape.verts:   # the backpack underneath pushes the back out into a hump
                if v.co.z < -0.02:
                    v.co.z -= 0.1 * max(0.0, 1.0 - abs(v.co.y - 1.2) / 0.2) * min(1.0, -v.co.z / 0.15)
            m.add(double(cape), c)
            m.add(cape, c)

    def extra_Hips(self, m, _):
        if self.poncho is not None:   # the cape falls to the knees
            c = self.poncho
            skirt = loft([((0, 1.0, 0.03), 0.32, 0.235), ((0, 0.8, 0.03), 0.35, 0.255),
                          ((0, 0.58, 0.035), 0.38, 0.275)], 12, phase=math.pi / 12, caps=False)
            for v in skirt.verts:   # a few soft folds
                a = math.atan2(v.co.x, v.co.z)
                f = 1 + 0.05 * math.cos(6 * a) * (1.0 - v.co.y) / 0.4
                v.co.x *= f
                v.co.z = 0.03 + (v.co.z - 0.03) * f
            m.add(double(skirt), c)
            m.add(skirt, c)

    def extra_UpperArm(self, m, s):
        if self.poncho is not None:   # cánh dơi: wide wing sleeves
            d = self.side[s]
            sh, el = d["shoulder"], d["elbow"]
            sleeve = loft([(sh + Vector((0, 0.06, 0)), 0.05, 0.05), (sh, 0.09, 0.095),
                           (el, 0.125, 0.115)], 8, phase=math.pi / 8, caps=False)
            m.add(double(sleeve), self.poncho)
            m.add(sleeve, self.poncho)

    def extra_Forearm(self, m, s):
        if self.poncho is not None:
            d = self.side[s]
            el, wr = d["elbow"], d["wrist"]
            sleeve = loft([(el, 0.125, 0.115), (Vector(lerp(el, wr, 0.92)), 0.105, 0.1)], 8,
                          phase=math.pi / 8, caps=False)
            m.add(double(sleeve), self.poncho)
            m.add(sleeve, self.poncho)

    # ------------------------------------------------------------ head: helmet instead of a face

    def head(self):
        if self.helmet is None:
            return super().head()
        m = self.model("Head", self.neck)
        c, cx, cy, cz = self.helmet, *HELMET_C
        shell = loft([((0, 1.50, cz - 0.03), 0.128, 0.138), ((0, 1.56, cz - 0.01), 0.15, 0.16),
                      ((0, 1.65, cz), 0.154, 0.164), ((0, 1.73, cz), 0.134, 0.146), ((0, 1.785, cz), 0.08, 0.09),
                      ((0, 1.802, cz), 0.0, 0.0)], 12, phase=math.pi / 12, caps=False)
        m.add(shell, c)
        m.add(loft([((0, 1.505, cz - 0.03), 0.128, 0.138), ((0, 1.52, cz - 0.03), 0.0, 0.0)], 12,
                   phase=math.pi / 12, caps=False), BLACK)                                  # dark inside
        m.add(loft([((0, 1.495, cz - 0.03), 0.133, 0.143), ((0, 1.522, cz - 0.022), 0.141, 0.151)], 12,
                   phase=math.pi / 12, caps=False), BLACK)                                  # rubber rim
        vr = [((0, 1.505, cz), 0.15, 0.165), ((0, 1.56, cz), 0.158, 0.174), ((0, 1.655, cz), 0.16, 0.177),
              ((0, 1.712, cz), 0.15, 0.168)]
        visor = keep_faces(loft(vr, 16, phase=math.pi / 16, caps=False), lambda p: facing(p, HELMET_C, 0.92))
        m.add(double(visor), GLASS)
        m.add(visor, GLASS)
        streak = loft([((0, y, cz), 0.163, 0.18) for y in (1.655, 1.672)], 16, phase=math.pi / 16, caps=False)
        m.add(keep_faces(streak, lambda p: -0.75 < math.atan2(p.x, p.z - cz) < -0.2), BLUE_GREY)
        m.add(profile([(0.11, 1.735), (0.172, 1.722), (0.178, 1.711), (0.11, 1.708)],
                      lambda z, y: 0.105 - 0.5 * max(0.0, z - 0.13)), c)                      # peak over the visor
        for s in (-1, 1):   # visor hinges
            m.add(ellipsoid((s * 0.156, 1.66, cz + 0.035), (0.01, 0.022, 0.022), 6, 3), BLACK)
        if self.poncho is not None:   # the hood pulled up over the helmet, open at the front
            hood = loft([((0, 1.46, cz - 0.05), 0.135, 0.14), ((0, 1.56, cz - 0.02), 0.168, 0.178),
                         ((0, 1.66, cz - 0.01), 0.172, 0.182), ((0, 1.75, cz - 0.01), 0.146, 0.158),
                         ((0, 1.812, cz - 0.01), 0.085, 0.095), ((0, 1.83, cz - 0.01), 0.0, 0.0)], 12,
                        phase=math.pi / 12, caps=False)
            keep_faces(hood, lambda p: not (facing(p, HELMET_C, 1.15) and p.y < 1.79))
            m.add(double(hood), self.poncho)
            m.add(hood, self.poncho)
        # Scaled about the neck exactly like the kit's head, then the kit's neck.
        sc = 1.08 * self.hs / self.k
        piv = Vector((0, self.neck[1] + 0.025, 0))
        base = Vector((0, self.neck[1], 0))
        for v in m.bm.verts:
            v.co = base + (v.co - piv) * sc
        top = base + (Vector((0, 1.52, 0)) - piv) * sc
        nr = 0.058 * min(1.0, sc / 1.08)
        m.add(loft([((0, 1.42, -0.01), nr, nr * 0.97), (top + Vector((0, 0, -0.005)), nr * 0.93, nr * 0.9)], 7),
              self.skin)
        return self.finish(m, self.neck)


# ---------------------------------------------------------------- the cast

MINH = dict(height=1.70, build="slim", hair=None, top="shirt", top_colour=SKY, bottom="trousers", bottom_colour=DARK,
            feet="shoes", feet_colour=BLACK, helmet=STOOL_RED, long_sleeves=True, backpack=NAVY,
            accessories={"belt": BLACK, "watch": BLACK}, seed=21)


def minh():
    """Minh, 25, the player: slim, 1.70 m, light blue long-sleeved office shirt, dark trousers, black shoes, a navy
    backpack; a red 3/4 helmet with the dark visor down, so his face is never seen."""
    return Rider("Minh", **MINH)


def minh_poncho():
    """The same Minh under a blue bat-wing raincoat (áo mưa cánh dơi), hood up over the helmet."""
    return Rider("MinhPoncho", poncho=COAT_BLUE, **MINH)


def coworker1():
    """A coworker in his 30s: 1.72 m, buzz cut, broad face, white short-sleeved shirt, grey trousers, glasses, a lanyard."""
    return Rider("Coworker1", height=1.72, build="average", hair="buzz", hair_colour=BLACK, top="shirt",
                 top_colour=WHITE, bottom="trousers", bottom_colour=CONCRETE, feet="shoes", feet_colour=BLACK,
                 accessories={"glasses": BLACK, "lanyard": TARP_BLUE, "watch": DARK}, belly=0.3, face_width=1.1,
                 nose=1.1, brow_tilt=4, chin=1.0, seed=22)


def coworker2():
    """A coworker in her 20s: 1.58 m, cream blouse, black skirt, hair in a bun, black shoes."""
    return Rider("Coworker2", height=1.58, build="slim", sex="female", hair="bun", hair_colour=BLACK, top="blouse",
                 top_colour=CREAM, bottom="skirt", bottom_colour=BLACK, feet="shoes", feet_colour=BLACK,
                 mouth=PINK, blush=True, face_width=0.96, nose=0.9, brow_tilt=10, chin=1.0, seed=23)


CAST = [minh, minh_poncho, coworker1, coworker2]

POSES = {
    "Minh": {"Head": (-4, 0, 0), "UpperArmR": (-50, 0, -8), "ForearmR": (-45, -95, 0),
             "UpperArmL": (-48, 0, 8), "ForearmL": (-38, 95, 0)},                       # arms crossed
    "Coworker1": {"Torso": (-6, 10, 0), "Head": (-16, 0, 6), "UpperArmR": (-82, 0, -4), "ForearmR": (-6, 0, 0),
                  "UpperArmL": (-28, 0, -6), "ForearmL": (-70, 70, 0)},                  # points and laughs
}


def cigarette():
    """8 cm cigarette along +Z, pivot at the filter end: orange filter, white body, glowing end; 22 triangles."""
    m = Model("Cigarette")
    r = 0.004
    m.add(loft([((0, 0, 0), r, r), ((0, 0, 0.022), r, r)], 4, ref=(1, 0, 0), phase=math.pi / 4), ORANGE)
    body = loft([((0, 0, 0.022), r, r), ((0, 0, 0.08), r * 0.96, r * 0.96)], 4, ref=(1, 0, 0), phase=math.pi / 4,
                caps=False)
    m.add(body, WHITE)
    tip = bmesh.new()   # the lit end: a cap a hair beyond the paper
    vs = [tip.verts.new((r * 0.96 * math.cos(math.pi / 4 + k * math.pi / 2), r * 0.96 * math.sin(math.pi / 4 + k * math.pi / 2),
                         0.0801)) for k in range(4)]
    tip.faces.new(vs)
    m.add(tip, RED)
    return m.build()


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
    ground.name = "Ground"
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
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.materials:
            o.data.materials.append(mat)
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


def import_boss(mat):
    """The boss's exported FBX parts, as a cast entry (objects parented at their joints)."""
    import json
    with open(os.path.join(CHAR_DIR, "boss_joints.json"), encoding="utf-8") as f:
        parts = json.load(f)["parts"]
    objs, joints = {}, {}
    for p in parts:
        bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_DIR, p["name"] + ".fbx"))
        o = bpy.context.selected_objects[0]
        o.name = p["name"]
        o.data.transform(o.matrix_world)   # bake the import's axis/scale so the origin is the joint, unrotated
        o.matrix_world = Matrix.Identity(4)
        o.data.materials.clear()
        o.data.materials.append(mat)
        objs[p["name"]] = o
        joints[p["name"]] = (tuple(p["joint"]), p["parent"])
    assemble(objs, joints)
    return objs, joints


def pose(objs, joints, prefix, rot=None, root=(0, 0, 0)):
    apply_pose(objs, joints, prefix, rot or {}, root)


def preview(cast, cig, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    mat = preview_scene()
    cast = {"Boss": import_boss(mat), **cast}
    every = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Ground"]

    def show(objs):
        for o in every:
            o.hide_render = o not in objs

    names = ["Boss", "Minh", "MinhPoncho", "Coworker1", "Coworker2"]
    shown = []
    for i, n in enumerate(names):
        objs, joints = cast[n]
        pose(objs, joints, n, root=((2 - i) * 0.75, 0, 0))   # Boss on the left of the picture
        shown += objs.values()
    show(shown)
    shot(os.path.join(out_dir, "lineup.png"), (1.6, 1.35, 4.6), (0, 0.85, 0), 35, (1400, 800))
    objs, joints = cast["Minh"]
    pose(objs, joints, "Minh")
    show(objs.values())
    shot(os.path.join(out_dir, "minh_close.png"), (0.45, 1.5, 1.25), (0, 1.38, 0), 60)
    shot(os.path.join(out_dir, "minh_back.png"), (-0.8, 1.4, -2.2), (0, 0.95, 0), 45)
    objs, joints = cast["MinhPoncho"]
    pose(objs, joints, "MinhPoncho")
    show(objs.values())
    shot(os.path.join(out_dir, "poncho_close.png"), (0.45, 1.5, 1.25), (0, 1.38, 0), 60)
    shot(os.path.join(out_dir, "poncho_side.png"), (2.6, 1.3, -0.6), (0, 0.95, 0), 45)
    shown = []
    for n, x in (("Minh", -0.45), ("Coworker1", 0.45)):
        objs, joints = cast[n]
        pose(objs, joints, n, POSES[n], root=(x, 0, 0))
        shown += objs.values()
    show(shown)
    shot(os.path.join(out_dir, "pose_check.png"), (1.5, 1.4, 3.2), (0, 1.0, 0), 40, (1000, 800))
    objs, joints = cast["Coworker1"]
    pose(objs, joints, "Coworker1", POSES["Coworker1"], root=(0, 0, 0))
    show(objs.values())
    shot(os.path.join(out_dir, "coworker1_laugh_face.png"), (0.5, 1.6, 1.2), (0, 1.5, 0), 60)
    objs, joints = cast["Coworker2"]
    pose(objs, joints, "Coworker2", root=(0, 0, 0))
    show(objs.values())
    shot(os.path.join(out_dir, "coworker2_face.png"), (0.35, 1.45, 1.1), (0, 1.36, 0), 70)
    cig.location = (0, 0, 1)
    cig.hide_render = False
    show([cig])
    shot(os.path.join(out_dir, "cigarette.png"), (0.07, 1.05, 0.16), (0, 1.0, 0.04), 50, (600, 400))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cast, report = {}, []
    for make in CAST:
        ch = make()
        objs = ch.build()
        tris = sum(len(o.data.polygons) for o in objs.values())
        assert tris <= MAX_TRIS, f"{ch.name}: {tris} triangles > {MAX_TRIS}"
        for o in objs.values():
            export(o)   # exported at the world origin, so the FBX origin is the joint
        ch.write_joints()
        joints = ch.joints()
        assemble(objs, joints)
        cast[ch.name] = (objs, joints)
        report.append(f"{ch.name}: {tris} tris")
    cig = cigarette()
    tris = len(cig.data.polygons)
    assert tris <= 24, f"Cigarette: {tris} triangles > 24"
    export(cig)
    report.append(f"Cigarette: {tris} tris")
    print("CAST " + " | ".join(report))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    if "--preview" in argv:
        preview(cast, cig, argv[argv.index("--preview") + 1])


main()
