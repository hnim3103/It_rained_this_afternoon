"""Builds the traffic motorbikes (a step-through scooter and its riders) and exports one FBX per mesh.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Traffic/build_traffic_bikes.py [-- --preview <png dir>]

Writes RawAssets/Traffic/TrafficBikes.blend and Assets/Art/Models/Traffic/<Name>.fbx: the bikes TrafficDream,
TrafficWave, TrafficVision and TrafficCub (Vietnam's everyday Hondas, one seat height), and the riders TrafficRider,
TrafficRiderRaincoatBlue, TrafficRiderRaincoatYellow and TrafficRiderRaincoatGreen (a ride-hailing driver's uniform: a generic
green, no company's name or logo) that sit on any of them. All share one pivot: the centre of the bike's footprint at
road level, the bike travelling toward Unity +Z. Same conventions as RawAssets/Street/build_street_kit.py: coordinates
are Unity's (metres, Y up) converted by to_blender(); no materials, each face's UVs point at one swatch of
Assets/Art/Textures/Palette.png. With --preview, also renders previews with a preview-only palette material.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Traffic")
BLEND_PATH = os.path.join(ROOT, "RawAssets", "Traffic", "TrafficBikes.blend")
PALETTE = os.path.join(ROOT, "Assets", "Art", "Textures", "Palette.png")

# Palette swatch indices (Docs/art_direction.md §4).
CREAM, GLASS, METAL, RED, YELLOW, BLUE, ORANGE, BROWN, DARK, WHITE, TYRE, NAVY = 0, 6, 7, 8, 9, 10, 13, 15, 16, 18, 23, 28
GREEN = 11
COAT_BLUE, COAT_YELLOW, SKIN = 29, 30, 31


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


# ---------------------------------------------------------------- primitives (temporary bmeshes, Unity coordinates)

def bevel(bm, width, min_angle=35.0):
    """Chamfers the hard edges (faces meeting at more than min_angle degrees) with one segment."""
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0)) > min_angle]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return bm


def box(lo, hi, bevel_w=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    size = Vector(hi) - Vector(lo)
    centre = (Vector(hi) + Vector(lo)) / 2
    for v in bm.verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + centre
    return bevel(bm, bevel_w) if bevel_w else bm


def profile(poly_zy, halfw, bevel_w=0.0):
    """A side profile (Z, Y points, counter-clockwise seen from +X) extruded across X; halfw(z, y) gives the
    half-width at each point, so shapes can taper."""
    bm = bmesh.new()
    right = [bm.verts.new((halfw(z, y), y, z)) for z, y in poly_zy]
    left = [bm.verts.new((-halfw(z, y), y, z)) for z, y in poly_zy]
    n = len(poly_zy)
    bm.faces.new(right)
    bm.faces.new(list(reversed(left)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((right[i], left[i], left[j], right[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bevel_w) if bevel_w else bm


def slab_y(poly_xz, y0, y1, bevel_w=0.0):
    """A flat plate: an (X, Z) outline extruded from y0 to y1."""
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y0, z)) for x, z in poly_xz]
    top = [bm.verts.new((x, y1, z)) for x, z in poly_xz]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bottom)))
    n = len(poly_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bevel_w) if bevel_w else bm


def loft(rings, sides, ref=(1, 0, 0), phase=0.0, caps=True):
    """A tube through rings of (centre, radius_u, radius_w): tapered limbs, torsos, tyres and domes. Each ring lies
    across the local direction of the path; u follows `ref` (world X by default), w completes the frame."""
    bm = bmesh.new()
    centres = [Vector(c) for c, _, _ in rings]
    loops = []
    for i, (c, ru, rw) in enumerate(rings):
        a = centres[max(i - 1, 0)]
        b = centres[min(i + 1, len(rings) - 1)]
        t = (b - a).normalized()
        u = Vector(ref) - t * Vector(ref).dot(t)
        if u.length < 1e-4:
            u = Vector((0, 1, 0)) - t * t.y
        u.normalize()
        w = t.cross(u)
        loops.append([bm.verts.new(centres[i] + u * (ru * math.cos(phase + 2 * math.pi * k / sides))
                                   + w * (rw * math.sin(phase + 2 * math.pi * k / sides))) for k in range(sides)])
    for r0, r1 in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    if caps:
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)   # rings of radius 0 collapse into a tip
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cylinder_x(centre, radius, width, sides, chamfer=0.0):
    """A wheel-like cylinder across X; chamfer rounds both rims."""
    x, y, z = centre
    h = width / 2
    if chamfer:
        rings = [((x - h, y, z), radius - chamfer, radius - chamfer), ((x - h + chamfer, y, z), radius, radius),
                 ((x + h - chamfer, y, z), radius, radius), ((x + h, y, z), radius - chamfer, radius - chamfer)]
    else:
        rings = [((x - h, y, z), radius, radius), ((x + h, y, z), radius, radius)]
    return loft(rings, sides, ref=(0, 1, 0), phase=math.pi / sides)


def ellipsoid(centre, radii, segments, rings):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    for v in bm.verts:   # sphere poles along Blender-local Z; map them to Unity Y
        v.co = Vector((v.co.x * radii[0], v.co.z * radii[1], v.co.y * radii[2])) + Vector(centre)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rotate(bm, pivot, axis, degrees):
    bmesh.ops.rotate(bm, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, axis), verts=bm.verts)
    return bm


def arc_zy(centre_zy, r_in, r_out, a0, a1, steps):
    """Points of a curved strip (fenders) around centre, angles in degrees from +Z toward +Y."""
    zc, yc = centre_zy
    angles = [math.radians(a0 + (a1 - a0) * i / steps) for i in range(steps + 1)]
    outer = [(zc + r_out * math.cos(a), yc + r_out * math.sin(a)) for a in angles]
    inner = [(zc + r_in * math.cos(a), yc + r_in * math.sin(a)) for a in reversed(angles)]
    return outer + inner


# ---------------------------------------------------------------- mesh assembly

class Model:
    """Collects single-colour parts into one mesh; each face remembers its swatch until the UVs are written."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.faces.layers.int.new("swatch")

    def add(self, part, colour, mirror_x=False):
        for copy in ((False, True) if mirror_x else (False,)):
            vmap = {}
            for v in part.verts:
                co = v.co.copy()
                if copy:
                    co.x = -co.x
                vmap[v] = self.bm.verts.new(co)
            for f in part.faces:
                verts = [vmap[v] for v in f.verts]
                nf = self.bm.faces.new(list(reversed(verts)) if copy else verts)
                nf[self.col] = colour
        part.free()

    def build(self):
        bm = self.bm
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        for v in bm.verts:
            v.co = to_blender(v.co)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)   # to_blender() mirrors, which turns faces inside out
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = False
            uv = swatch_uv(f[self.col])
            for loop in f.loops:
                loop[uv_layer].uv = uv
        bm.faces.layers.int.remove(self.col)
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------- the bikes: Honda Dream, Wave, Vision and Super Cub

REAR_Z, FRONT_Z = -0.62, 0.66
SEAT_TOP = 0.885   # every bike seats the shared riders at this height
MINT = 2
PLASTIC_RED = 14


def chassis(m, wheel_r=0.28, floorboard=False, tunnel_colour=TYRE):
    """What the four bikes share: wheels, fork, handlebar and mirrors, engine and exhaust, rear suspension, the
    tail light and number plate, and where the rider's feet rest (pegs, or a scooter floorboard)."""
    for z in (REAR_Z, FRONT_Z):
        m.add(cylinder_x((0, wheel_r, z), wheel_r, 0.10, 12, chamfer=0.03), TYRE)
        m.add(cylinder_x((0, wheel_r, z), wheel_r * 0.6, 0.106, 8), DARK)
    for x in (-0.075, 0.075):
        m.add(loft([((x, wheel_r, FRONT_Z), 0.03, 0.03), ((x, 0.85, 0.40), 0.026, 0.026)], 5), METAL)
    m.add(loft([((-0.30, 1.07, 0.36), 0.016, 0.016), ((0.30, 1.07, 0.36), 0.016, 0.016)], 6, ref=(0, 1, 0)), METAL)
    m.add(loft([((0.24, 1.07, 0.36), 0.025, 0.025), ((0.36, 1.07, 0.36), 0.025, 0.025)], 5, ref=(0, 1, 0)),
          TYRE, mirror_x=True)
    m.add(loft([((0.20, 1.10, 0.37), 0.011, 0.011), ((0.28, 1.31, 0.33), 0.011, 0.011)], 4), METAL, mirror_x=True)
    m.add(loft([((0.29, 1.33, 0.345), 0.07, 0.05), ((0.29, 1.33, 0.32), 0.07, 0.05)], 6, ref=(1, 0, 0)), TYRE,
          mirror_x=True)
    if floorboard:
        m.add(box((-0.18, 0.30, -0.16), (0.18, 0.35, 0.26)), DARK)
    else:   # footpegs under the riders' feet and the underbone tunnel between the legs
        m.add(loft([((0.10, 0.31, 0.15), 0.022, 0.022), ((0.25, 0.31, 0.15), 0.028, 0.028)], 4, ref=(0, 1, 0)),
              TYRE, mirror_x=True)
        m.add(profile([(0.22, 0.30), (0.22, 0.52), (-0.16, 0.56), (-0.16, 0.30)], lambda z, y: 0.075, 0.015),
              tunnel_colour)
    # Engine with a metal side cover, exhaust and muffler on the right, swingarm and shocks.
    m.add(box((-0.13, 0.15, -0.44), (0.13, 0.42, -0.04), 0.03), DARK)
    m.add(cylinder_x((-0.155, 0.27, -0.24), 0.11, 0.05, 7), METAL)
    m.add(loft([((0.06, 0.16, -0.06), 0.025, 0.025),
                ((0.18, 0.25, -0.42), 0.035, 0.035), ((0.19, 0.28, -0.50), 0.065, 0.06),
                ((0.20, 0.34, -0.86), 0.06, 0.055), ((0.20, 0.35, -0.92), 0.035, 0.03)], 6), METAL)
    m.add(loft([((0.09, 0.28, -0.36), 0.03, 0.04), ((0.09, wheel_r, REAR_Z), 0.025, 0.03)], 4), DARK, mirror_x=True)
    m.add(loft([((0.11, wheel_r + 0.02, REAR_Z), 0.025, 0.025), ((0.12, 0.66, -0.72), 0.03, 0.03)], 5), DARK,
          mirror_x=True)
    # Tail: dark housing, red lens, amber indicators, mudguard with the number plate.
    m.add(box((-0.11, 0.63, -1.005), (0.11, 0.73, -0.94), 0.015), GLASS)
    m.add(box((-0.08, 0.65, -1.015), (0.08, 0.71, -1.0)), RED)
    m.add(box((0.12, 0.64, -0.99), (0.18, 0.68, -0.95)), YELLOW, mirror_x=True)
    m.add(profile([(-0.90, 0.36), (-0.97, 0.36), (-0.99, 0.62), (-0.92, 0.62)], lambda z, y: 0.07), DARK)
    m.add(box((-0.10, 0.39, -1.0), (0.10, 0.53, -0.985)), WHITE)
    m.add(profile(arc_zy((REAR_Z, wheel_r), wheel_r + 0.03, wheel_r + 0.055, 95, 165, 4), lambda z, y: 0.06),
          DARK)   # rear hugger


def seat(m, flat=False):
    pts = ([(-0.13, 0.78), (-0.18, SEAT_TOP - 0.01), (-0.88, SEAT_TOP), (-0.93, 0.80)] if flat else
           [(-0.13, 0.78), (-0.19, 0.86), (-0.30, SEAT_TOP), (-0.58, SEAT_TOP - 0.01), (-0.70, SEAT_TOP + 0.015),
            (-0.86, SEAT_TOP), (-0.91, 0.80)])
    m.add(profile(pts, lambda z, y: 0.155 - 0.04 * max(0.0, (-z - 0.6) / 0.3), 0.025), TYRE)


def front_fender(m, colour, wheel_r, a0, a1, half_w=0.065):
    m.add(profile(arc_zy((FRONT_Z, wheel_r), wheel_r + 0.025, wheel_r + 0.06, a0, a1, 6), lambda z, y: half_w),
          colour)


def rear_taper(width, tail):
    return lambda z, y: width - (width - tail) * max(0.0, (-z - 0.5) / 0.48)


def spoked_rims(m, wheel_r=0.28):
    """Chrome rims over the chassis' dark hub disc, eight spokes and a chrome hub (as on the Cub)."""
    for z in (REAR_Z, FRONT_Z):
        m.add(cylinder_x((0, wheel_r, z), wheel_r - 0.08, 0.104, 12), METAL)
        for a in (0, 45, 90, 135):
            r = wheel_r - 0.115
            m.add(rotate(box((-0.054, wheel_r - 0.004, z - r), (0.054, wheel_r + 0.004, z + r)), (0, wheel_r, z), "X",
                         a), METAL)
        m.add(cylinder_x((0, wheel_r, z), 0.05, 0.11, 8), METAL)


def cast_rims(m, wheel_r, colour, spokes):
    """Cast wheels: a rim over the dark hub disc and `spokes` wide flat spokes to a hub."""
    for z in (REAR_Z, FRONT_Z):
        m.add(cylinder_x((0, wheel_r, z), wheel_r - 0.07, 0.104, 12), colour)
        r = wheel_r - 0.09
        for k in range(spokes):
            m.add(rotate(box((-0.054, wheel_r - 0.018, z), (0.054, wheel_r + 0.018, z + r)), (0, wheel_r, z), "X",
                         360 * k / spokes + 10), colour)
        m.add(cylinder_x((0, wheel_r, z), 0.045, 0.11, 8), colour)


def front_disc(m, wheel_r):
    """A front disc brake and its caliper on the left, as on the Wave and the Vision."""
    m.add(cylinder_x((-0.062, wheel_r, FRONT_Z), wheel_r * 0.55, 0.008, 10), METAL)
    m.add(box((-0.085, wheel_r + 0.04, FRONT_Z - 0.16), (-0.05, wheel_r + 0.14, FRONT_Z - 0.09), 0.01), DARK)


def dream():
    """Honda Dream II: a boxy brown underbone. Tall square leg shield with a chrome strip, a square headlight with a
    chrome rim in a brown cowl under a black top, square amber signals on its sides; chrome spoked rims, a deep
    brown front fender and fork covers; the long flat seat over a straight-topped rear body with black side covers
    and a chrome badge; a square tail lamp, a big chrome rack and grab rail."""
    m = Model("TrafficDream")
    chassis(m, tunnel_colour=BROWN)
    spoked_rims(m)
    front_fender(m, BROWN, 0.28, -5, 150, 0.075)
    for x in (-0.075, 0.075):     # brown covers over the top of the fork
        m.add(loft([((x, 0.62, 0.47), 0.034, 0.03), ((x, 0.86, 0.40), 0.036, 0.032)], 6), BROWN)
    shield = [(0.16, 0.30), (0.42, 0.38), (0.46, 0.60), (0.46, 0.90), (0.42, 0.97), (0.26, 0.97), (0.24, 0.70),
              (0.15, 0.44)]
    m.add(profile(shield, lambda z, y: 0.23, 0.02), BROWN)
    m.add(box((-0.235, 0.84, 0.455), (0.235, 0.86, 0.468)), METAL)             # chrome strip across the shield
    m.add(box((-0.06, 0.70, 0.458), (0.06, 0.74, 0.468)), METAL)               # the badge
    m.add(box((-0.20, 0.30, 0.43), (0.20, 0.36, 0.47), 0.01), DARK)            # the shield's lower lip
    # the cowl: brown below, a black top where the speedometer sits, the square headlight in a chrome frame
    cowl = [(0.26, 0.98), (0.50, 0.98), (0.53, 1.04), (0.51, 1.10), (0.30, 1.10), (0.24, 1.05)]
    m.add(profile(cowl, lambda z, y: 0.15, 0.015), BROWN)
    m.add(profile([(0.28, 1.095), (0.50, 1.095), (0.49, 1.125), (0.31, 1.13)], lambda z, y: 0.13, 0.01), TYRE)
    m.add(box((-0.10, 0.995, 0.525), (0.10, 1.085, 0.545), 0.008), METAL)
    m.add(box((-0.085, 1.005, 0.54), (0.085, 1.075, 0.552)), CREAM)
    m.add(box((0.15, 1.02, 0.44), (0.20, 1.07, 0.50), 0.008), METAL, mirror_x=True)
    m.add(box((0.16, 1.03, 0.495), (0.20, 1.06, 0.51)), YELLOW, mirror_x=True)
    rear = [(-0.10, 0.50), (-0.30, 0.44), (-0.42, 0.46), (-0.80, 0.55), (-0.97, 0.60), (-0.97, 0.77),
            (-0.20, 0.79), (-0.12, 0.66)]
    m.add(profile(rear, rear_taper(0.18, 0.13), 0.012), BROWN)
    side = [(-0.24, 0.54), (-0.50, 0.57), (-0.50, 0.74), (-0.24, 0.74)]
    m.add(profile(side, lambda z, y: rear_taper(0.18, 0.13)(z, y) + 0.008), DARK)   # black side covers
    m.add(profile([(-0.30, 0.64), (-0.44, 0.645), (-0.44, 0.665), (-0.30, 0.66)],
                  lambda z, y: rear_taper(0.18, 0.13)(z, y) + 0.014), METAL)          # chrome badge on them
    m.add(profile([(-0.52, 0.60), (-0.94, 0.66), (-0.94, 0.675), (-0.52, 0.615)],
                  lambda z, y: rear_taper(0.18, 0.13)(z, y) + 0.004), CREAM)          # pin stripe
    seat(m, flat=True)
    m.add(box((-0.17, 0.80, -1.0), (0.17, 0.83, -0.78)), METAL)                                # chrome rack
    m.add(box((0.15, 0.62, -0.99), (0.17, 0.82, -0.95)), METAL, mirror_x=True)
    m.add(loft([((0.165, 0.84, -0.80), 0.012, 0.012), ((0.165, 0.86, -0.55), 0.012, 0.012),
                ((0.13, 0.80, -0.48), 0.012, 0.012)], 4), METAL, mirror_x=True)               # grab rail
    m.add(box((-0.07, 0.62, -0.985), (0.07, 0.66, -0.94)), METAL)                             # square tail lamp rim
    return m.build()


def wave():
    """Honda Wave (Alpha / RSX): a slim, sharp red underbone. An angular black handlebar cowl with a pointed nose,
    the headlight in it and the signals in its front corners; a separate red front cowl under it; a narrow leg
    shield; black cast wheels and a front disc; a short sporty fender; a rear body kicked up into a pointed tail
    with white and black sticker stripes and a black grab rail."""
    m = Model("TrafficWave")
    chassis(m)
    cast_rims(m, 0.28, TYRE, 5)
    front_disc(m, 0.28)
    front_fender(m, PLASTIC_RED, 0.28, 25, 125, 0.06)
    shield = [(0.17, 0.30), (0.40, 0.40), (0.50, 0.60), (0.49, 0.85), (0.40, 0.95), (0.27, 0.94), (0.22, 0.72),
              (0.15, 0.44)]
    shield_w = lambda z, y: max(0.11, 0.22 - 0.30 * (z - 0.17))
    m.add(profile(shield, shield_w, 0.02), PLASTIC_RED)
    # the front cowl: a pointed red mask over the top of the shield, a white stripe down each side
    mask = [(0.36, 0.86), (0.53, 0.90), (0.56, 0.97), (0.44, 0.995), (0.30, 0.98)]
    m.add(profile(mask, lambda z, y: 0.10 + 0.25 * max(0.0, 0.5 - z), 0.012), PLASTIC_RED)
    m.add(profile([(0.25, 0.62), (0.47, 0.72), (0.48, 0.78), (0.24, 0.68)], lambda z, y: shield_w(z, y) + 0.006),
          WHITE)                                                                          # sticker down the shield
    # the handlebar cowl: angular, its nose a point, the headlight a trapezium in the nose
    cowl = [(0.24, 1.0), (0.42, 0.99), (0.58, 1.03), (0.55, 1.08), (0.36, 1.125), (0.24, 1.08)]
    m.add(profile(cowl, lambda z, y: max(0.04, 0.17 - 0.42 * max(0.0, z - 0.32)), 0.01), TYRE)
    m.add(profile([(0.25, 1.06), (0.40, 1.10), (0.40, 1.115), (0.25, 1.075)], lambda z, y: 0.172), PLASTIC_RED)
    lamp = rotate(box((-0.075, 1.025, 0.47), (0.075, 1.07, 0.54)), (0, 1.045, 0.5), "X", -18)
    m.add(lamp, CREAM)
    for s in (1, -1):
        m.add(rotate(box((s * 0.105 - 0.02, 1.02, 0.43), (s * 0.105 + 0.02, 1.05, 0.48)), (s * 0.105, 1.035, 0.45),
                     "Y", s * 40), ORANGE)
    rear = [(-0.10, 0.50), (-0.25, 0.42), (-0.42, 0.44), (-0.56, 0.52), (-0.80, 0.60), (-1.0, 0.70), (-1.03, 0.78),
            (-0.88, 0.80), (-0.20, 0.79), (-0.12, 0.66)]
    m.add(profile(rear, rear_taper(0.18, 0.08), 0.02), PLASTIC_RED)
    side = [(-0.20, 0.52), (-0.40, 0.48), (-0.40, 0.64), (-0.22, 0.70)]
    m.add(profile(side, lambda z, y: rear_taper(0.18, 0.08)(z, y) + 0.006), TYRE)     # black side panel
    for (y0, y1), colour in (((0.54, 0.61), WHITE), ((0.625, 0.655), TYRE)):         # the sticker stripes
        stripe = [(-0.22, y0), (-0.97, y0 + 0.13), (-0.97, y1 + 0.13), (-0.22, y1)]
        m.add(profile(stripe, lambda z, y: rear_taper(0.18, 0.08)(z, y) + 0.008), colour)
    m.add(box((-0.06, 0.70, -1.035), (0.06, 0.75, -1.0)), RED)                         # tail lamp in the tip
    seat(m)
    m.add(loft([((0.15, 0.82, -0.86), 0.012, 0.012), ((0.16, 0.84, -0.62), 0.012, 0.012),
                ((0.14, 0.80, -0.52), 0.012, 0.012)], 4), TYRE, mirror_x=True)               # black grab rail
    m.add(box((0.15, 0.32, -0.62), (0.215, 0.38, -0.30), 0.01), TYRE)                    # heat shield on the pipe
    return m.build()


def vision():
    """Honda Vision: a step-through scooter in two tones (pastel body, white lower panels). A big smooth front apron
    with a white V down its face and amber signals at its top corners; a rounded handlebar cover with a wide
    headlight; a flat floorboard with white skirts; small silver cast wheels and a front disc; the engine and
    belt case hidden under a high rounded rear body; a stepped seat and a silver grab rail."""
    m = Model("TrafficVision")
    wheel_r = 0.25
    chassis(m, wheel_r, floorboard=True)
    cast_rims(m, wheel_r, METAL, 6)
    front_disc(m, wheel_r)
    front_fender(m, MINT, wheel_r, 15, 135, 0.07)
    apron = [(0.18, 0.32), (0.40, 0.36), (0.53, 0.56), (0.55, 0.80), (0.46, 0.99), (0.28, 0.98), (0.23, 0.70),
             (0.19, 0.42)]
    m.add(profile(apron, lambda z, y: max(0.11, 0.26 - 0.34 * (z - 0.18)), 0.04), MINT)
    m.add(profile([(0.40, 0.40), (0.545, 0.60), (0.56, 0.80), (0.48, 0.96), (0.47, 0.80), (0.45, 0.60)],
                  lambda z, y: 0.045 + 0.05 * max(0.0, y - 0.6)), WHITE)            # the white V down the face
    m.add(box((0.15, 0.86, 0.40), (0.20, 0.90, 0.46), 0.01), ORANGE, mirror_x=True)   # signals in the apron
    # handlebar cover: rounded, the wide headlight in its front, dark at the back
    m.add(loft([((0, 1.06, 0.24), 0.12, 0.06), ((0, 1.07, 0.32), 0.18, 0.075), ((0, 1.07, 0.44), 0.17, 0.07),
                ((0, 1.05, 0.54), 0.11, 0.05), ((0, 1.04, 0.58), 0.0, 0.0)], 10, ref=(1, 0, 0)), MINT)
    m.add(loft([((0, 1.035, 0.50), 0.10, 0.025), ((0, 1.035, 0.565), 0.05, 0.02)], 8, ref=(1, 0, 0)), CREAM)
    m.add(loft([((0, 1.05, 0.22), 0.11, 0.05), ((0, 1.06, 0.26), 0.15, 0.06)], 8, ref=(1, 0, 0)), DARK)
    # floorboard skirts and the rear body over the engine
    m.add(profile([(-0.18, 0.22), (0.24, 0.24), (0.26, 0.34), (-0.18, 0.34)], lambda z, y: 0.185, 0.015), WHITE)
    body = [(-0.14, 0.34), (-0.40, 0.32), (-0.62, 0.40), (-0.88, 0.52), (-1.02, 0.66), (-1.0, 0.76), (-0.88, 0.80),
            (-0.20, 0.79), (-0.15, 0.62)]
    m.add(profile(body, rear_taper(0.21, 0.11), 0.045), MINT)
    lower = [(-0.16, 0.36), (-0.40, 0.34), (-0.62, 0.42), (-0.86, 0.53), (-0.86, 0.58), (-0.60, 0.50), (-0.40, 0.46),
             (-0.17, 0.50)]
    m.add(profile(lower, lambda z, y: rear_taper(0.21, 0.11)(z, y) + 0.006), WHITE)   # the white lower panel
    m.add(box((-0.07, 0.68, -1.035), (0.07, 0.74, -1.0)), RED)                        # tail lamp
    m.add(box((-0.17, 0.18, -0.62), (-0.10, 0.36, -0.06), 0.02), DARK)                # belt case on the left
    seat(m)
    m.add(loft([((0.16, 0.83, -0.92), 0.013, 0.013), ((0.17, 0.85, -0.66), 0.013, 0.013),
                ((0.14, 0.81, -0.56), 0.013, 0.013)], 4), METAL, mirror_x=True)              # grab rail
    return m.build()


def cub():
    """Honda Super Cub as it runs in Vietnam (the designer's side photo, 2026-11-13): navy pressed-steel frame, rear
    body, handlebar cover, leading-link fork and deep front fender; a big cream leg shield wrapping the front; a
    round headlight in the cover with orange indicators on chrome stalks; a long black bench seat over a chrome
    rack; chrome spoked rims and rear shocks; the small engine bare under the step-through, a black chain cover."""
    m = Model("TrafficCub")
    chassis(m, tunnel_colour=NAVY)
    for z in (REAR_Z, FRONT_Z):   # chrome rims round the dark hub disc, eight spokes and a chrome hub
        m.add(cylinder_x((0, 0.28, z), 0.20, 0.104, 12), METAL)
        for a in (0, 45, 90, 135):
            m.add(rotate(box((-0.054, 0.28 - 0.004, z - 0.165), (0.054, 0.28 + 0.004, z + 0.165)), (0, 0.28, z),
                         "X", a), METAL)
        m.add(cylinder_x((0, 0.28, z), 0.05, 0.11, 8), METAL)
    front_fender(m, NAVY, 0.28, 0, 160, 0.08)
    for x in (-0.075, 0.075):     # leading-link fork: pressed-steel legs, the links reaching forward to the axle
        m.add(loft([((x, 0.40, 0.55), 0.032, 0.022), ((x, 0.95, 0.42), 0.036, 0.024)], 6), NAVY)
        m.add(loft([((x * 1.1, 0.36, 0.56), 0.022, 0.018), ((x * 1.1, 0.28, FRONT_Z), 0.02, 0.016)], 5), DARK)
    shield = profile([(0.24, 0.36), (0.30, 0.36), (0.34, 0.70), (0.30, 0.96), (0.25, 0.96), (0.28, 0.70)],
                     lambda z, y: 0.27 if y < 0.9 else 0.21, 0.012)
    for v in shield.verts:   # curve the shield back around the knees
        v.co.z -= 2.2 * v.co.x * v.co.x
    m.add(shield, CREAM)
    spine = [(0.30, 0.86), (0.40, 0.95), (0.40, 0.80), (0.20, 0.52), (-0.12, 0.44), (-0.14, 0.62), (0.10, 0.62)]
    m.add(profile(spine, lambda z, y: 0.07), NAVY)
    # the engine bare under the step-through: a cylinder pointing forward with a few fins
    m.add(loft([((0, 0.26, -0.02), 0.07, 0.065), ((0, 0.25, 0.20), 0.06, 0.055)], 8), METAL)
    for k in range(3):
        m.add(loft([((0, 0.255, 0.06 + 0.05 * k), 0.08, 0.075), ((0, 0.255, 0.075 + 0.05 * k), 0.08, 0.075)], 8),
              DARK)
    m.add(box((-0.13, 0.22, -0.62), (-0.085, 0.34, -0.12), 0.012), TYRE)          # chain cover, left
    m.add(loft([((-0.10, 0.16, -0.10), 0.012, 0.012), ((-0.12, 0.14, -0.40), 0.01, 0.01)], 4), METAL)   # stand, up
    nacelle = [(0.28, 0.99), (0.45, 0.98), (0.50, 1.04), (0.46, 1.11), (0.32, 1.12), (0.26, 1.06)]
    m.add(profile(nacelle, lambda z, y: 0.12, 0.02), NAVY)
    m.add(loft([((0, 1.04, 0.47), 0.085, 0.085), ((0, 1.04, 0.53), 0.085, 0.085)], 8, ref=(1, 0, 0)), METAL)
    m.add(loft([((0, 1.04, 0.53), 0.07, 0.07), ((0, 1.04, 0.54), 0.07, 0.07)], 8, ref=(1, 0, 0)), CREAM)
    m.add(loft([((0.10, 1.05, 0.44), 0.008, 0.008), ((0.19, 1.06, 0.48), 0.008, 0.008)], 4), METAL, mirror_x=True)
    m.add(ellipsoid((0.20, 1.06, 0.49), (0.03, 0.03, 0.035), 6, 4), ORANGE, mirror_x=True)
    rear = [(-0.12, 0.52), (-0.30, 0.46), (-0.56, 0.52), (-0.80, 0.57), (-0.97, 0.62), (-0.99, 0.72),
            (-0.88, 0.80), (-0.20, 0.79), (-0.13, 0.66)]
    m.add(profile(rear, rear_taper(0.17, 0.11), 0.03), NAVY)
    for x in (-0.115, 0.115):     # chrome shocks over the chassis' dark ones
        m.add(loft([((x, 0.32, REAR_Z), 0.03, 0.03), ((x * 1.05, 0.66, -0.72), 0.034, 0.034)], 6), METAL)
    seat(m, flat=True)
    m.add(box((-0.16, 0.80, -1.0), (0.16, 0.83, -0.78)), METAL)
    return m.build()


# ---------------------------------------------------------------- the rider

SHOULDER, ELBOW, WRIST = (0.20, 1.36, -0.25), (0.27, 1.17, -0.03), (0.30, 1.08, 0.28)
HIP, KNEE, ANKLE = (0.10, 0.93, -0.36), (0.165, 0.87, 0.09), (0.15, 0.43, 0.14)
HEAD = (0.0, 1.56, -0.12)


def add_legs_head_hands(m, helmet):
    m.add(loft([(HIP, 0.09, 0.085), (KNEE, 0.065, 0.065), (ANKLE, 0.048, 0.048)], 6), DARK, mirror_x=True)
    m.add(rotate(box((0.11, 0.35, 0.06), (0.19, 0.42, 0.27), 0.015), (0.15, 0.38, 0.16), "Y", 6), BROWN,
          mirror_x=True)
    m.add(rotate(box((0.27, 1.04, 0.29), (0.34, 1.11, 0.39), 0.015), (0.3, 1.07, 0.34), "Y", -8), SKIN,
          mirror_x=True)
    m.add(loft([((0, 1.41, -0.22), 0.055, 0.05), ((0, 1.50, -0.16), 0.05, 0.045)], 6), SKIN)       # neck
    m.add(ellipsoid(HEAD, (0.105, 0.12, 0.115), 8, 5), SKIN)
    if helmet is not None:
        add_helmet(m, helmet)


def add_helmet(m, colour):
    """Half-face Vietnamese helmet: a dome and a short visor brim at the front."""
    x, y, z = HEAD
    m.add(loft([((x, y + 0.03, z), 0.135, 0.15), ((x, y + 0.10, z), 0.13, 0.145), ((x, y + 0.155, z), 0.10, 0.11),
                ((x, y + 0.19, z), 0.05, 0.055), ((x, y + 0.20, z), 0.0, 0.0)], 10, ref=(1, 0, 0)), colour)
    brim = [(-0.11, z + 0.09), (-0.06, z + 0.17), (0.0, z + 0.19), (0.06, z + 0.17), (0.11, z + 0.09),
            (0.0, z + 0.10)]
    m.add(rotate(slab_y(brim, y + 0.06, y + 0.075, 0.004), (0, y + 0.07, z + 0.1), "X", 12), colour)
    m.add(loft([((0, y + 0.035, z), 0.137, 0.152), ((0, y + 0.055, z), 0.137, 0.152)], 10, ref=(1, 0, 0)), DARK)


def rider(helmet=BLUE, shirt=NAVY):
    m = Model("TrafficRider")
    # Torso leaning forward, wider at the chest, flat front to back.
    m.add(loft([((0, 0.87, -0.42), 0.16, 0.12), ((0, 1.04, -0.38), 0.15, 0.115), ((0, 1.26, -0.31), 0.20, 0.13),
                ((0, 1.38, -0.27), 0.20, 0.12), ((0, 1.45, -0.24), 0.11, 0.075)], 8, ref=(1, 0, 0),
               phase=math.pi / 8), shirt)
    m.add(loft([(SHOULDER, 0.07, 0.07), (ELBOW, 0.056, 0.056), (WRIST, 0.045, 0.045)], 6), shirt, mirror_x=True)
    add_legs_head_hands(m, helmet)
    return m.build()


# ---------------------------------------------------------------- the poncho (áo mưa cánh dơi)

# Centre line of the poncho seen from the side, (z, y, half-width, droop): from over the tail, up the rider's back,
# over the shoulders, along the arms to the handlebar and a short drop in front of the cowl.
PONCHO_SPINE = [(-0.95, 0.90, 0.40, 0.26), (-0.74, 1.00, 0.48, 0.36), (-0.58, 1.14, 0.50, 0.36),
                (-0.46, 1.34, 0.43, 0.24), (-0.32, 1.50, 0.44, 0.16), (-0.16, 1.49, 0.46, 0.20),
                (0.02, 1.38, 0.47, 0.27), (0.20, 1.28, 0.50, 0.26), (0.38, 1.22, 0.50, 0.24),
                (0.52, 1.19, 0.46, 0.21), (0.62, 1.06, 0.40, 0.16)]


def poncho(colour, seed):
    rng = random.Random(seed)
    cols, rows = 8, 12
    # Resample the spine at even arc length so the facets are even.
    pts = PONCHO_SPINE
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    spine = []
    for r in range(rows + 1):
        d, i = total * r / rows, 0
        while i < len(seg) - 1 and d > seg[i]:
            d -= seg[i]
            i += 1
        f = d / seg[i]
        spine.append([a + (b - a) * f for a, b in zip(pts[i], pts[i + 1])])
    bm = bmesh.new()
    grid = []
    for r, (z, y, hw, droop) in enumerate(spine):
        row = []
        edge_row = r in (0, rows)
        for c in range(cols + 1):
            s = -1 + 2 * c / cols
            pleat = 0.025 * math.sin(3.2 * math.pi * s + r * 0.9) * abs(s)       # folds hanging off the arms
            x = s * hw * (1.08 if abs(s) == 1 else 1.0)
            yy = y - droop * s * s + pleat + rng.uniform(-0.012, 0.012)
            zz = z + rng.uniform(-0.015, 0.015) + (0.03 * abs(s) * (1 if r == rows else -1 if r == 0 else 0))
            if edge_row or abs(s) == 1:
                yy -= 0.025                                                       # hems hang a bit lower
            row.append(bm.verts.new((x, yy, zz)))
        grid.append(row)
    for r in range(rows):
        for c in range(cols):
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces[0].normal.y < 0:   # make the sheet face up/out before giving it thickness
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def hood(colour):
    """Hood over the helmet: a dome that reaches down the back of the neck, open face at the front."""
    x, y, z = HEAD
    bm = loft([((x, y - 0.03, z - 0.02), 0.165, 0.175), ((x, y + 0.08, z - 0.01), 0.15, 0.165),
               ((x, y + 0.155, z - 0.01), 0.115, 0.125), ((x, y + 0.20, z - 0.01), 0.055, 0.06),
               ((x, y + 0.21, z - 0.01), 0.0, 0.0)], 10, ref=(1, 0, 0))
    for v in bm.verts:   # pull the lower ring down at the back onto the shoulders, up at the front to open the face
        if v.co.y < y:
            back = (z - v.co.z) / 0.17
            if back > 0:
                v.co.y -= 0.2 * back
                v.co.z -= 0.04 * back
            elif back < -0.3:
                v.co.y = y + 0.06
                v.co.z -= 0.03
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def raincoat_rider(name, colour, seed, helmet=BLUE):
    m = Model(name)
    # Body under the poncho: only what can show (legs, hands, face); the brim peeks out of the hood.
    m.add(loft([(ELBOW, 0.048, 0.048), (WRIST, 0.04, 0.04)], 6), NAVY, mirror_x=True)
    add_legs_head_hands(m, helmet=None)
    x, y, z = HEAD
    brim = [(-0.10, z + 0.11), (-0.05, z + 0.19), (0.0, z + 0.21), (0.05, z + 0.19), (0.10, z + 0.11),
            (0.0, z + 0.12)]
    m.add(rotate(slab_y(brim, y + 0.06, y + 0.075, 0.004), (0, y + 0.07, z + 0.1), "X", 12), helmet)
    m.add(hood(colour), colour)
    m.add(poncho(colour, seed), colour)
    return m.build()


BIKES = ["TrafficDream", "TrafficWave", "TrafficVision", "TrafficCub"]


def models():
    return [dream(), wave(), vision(), cub(), rider(), raincoat_rider("TrafficRiderRaincoatBlue", COAT_BLUE, 7),
            raincoat_rider("TrafficRiderRaincoatYellow", COAT_YELLOW, 11),
            raincoat_rider("TrafficRiderRaincoatGreen", GREEN, 13, helmet=GREEN)]   # the uniform's helmet matches


# ---------------------------------------------------------------- export and preview

def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def preview(objs, out_dir):
    """Preview only (after export and save): palette material, ground, sun, three views per rider."""
    os.makedirs(out_dir, exist_ok=True)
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
    for obj in objs.values():
        obj.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=30)
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("Ground")
    gmat.diffuse_color = (0.08, 0.08, 0.09, 1)
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.08, 0.09, 1)
    ground.data.materials.append(gmat)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 45
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 700
    scene.view_settings.view_transform = "Standard"
    target = Vector(to_blender((0, 0.75, 0)))
    views = {"rear34": (2.2, 1.8, -3.6), "side": (4.3, 1.0, 0.0), "front34": (-2.4, 1.7, 3.3),
             "side34": (3.4, 1.2, 2.0)}
    riders = ["TrafficRider", "TrafficRiderRaincoatBlue", "TrafficRiderRaincoatYellow", "TrafficRiderRaincoatGreen"]
    shots = []
    for i, bike in enumerate(BIKES):
        coat = riders[1 + i % 3]
        shots += [(bike, riders[0], v) for v in ("rear34", "side", "front34")]
        shots += [(bike, coat, v) for v in ("rear34", "front34")]
        shots.append((bike, None, "side34"))   # the bike alone, from the exhaust side
    for bike, rider_name, view in shots:
        for name in BIKES + riders:
            objs[name].hide_render = name not in (bike, rider_name)
        cam.location = to_blender(views[view])
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{bike}_{rider_name}_{view}.png")
        bpy.ops.render.render(write_still=True)
    # the four side by side, near and from 30 m behind-left (at the game's 70 deg view, as traffic is seen)
    for i, name in enumerate(BIKES):
        objs[name].location = to_blender(((i - 1.5) * 1.3, 0, (i - 1.5) * 0.5))
    for name in BIKES + riders:
        objs[name].hide_render = name not in BIKES
    for shot, eye, look_at, lens in (("lineup", (5.2, 2.0, 4.4), (0, 0.55, 0), 30),
                                     ("lineup30m", (8.0, 1.3, -29.0), (0, 0.6, 0), 24)):
        cam.data.lens = lens
        cam.location = to_blender(eye)
        aim = Vector(to_blender(look_at))
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{shot}.png")
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = {}
    report = []
    for obj in models():
        export(obj)
        objs[obj.name] = obj
        report.append(f"{obj.name}: {len(obj.data.polygons)} tris")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("TRAFFIC " + " | ".join(report))
    if "--preview" in argv:
        preview(objs, argv[argv.index("--preview") + 1])


main()
