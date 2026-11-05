"""Builds Minh's family, Tuấn and his friends, Lan's father and the family dog with character_kit.py.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Characters/build_cast_family.py [-- --preview <png dir>] [--only Dad,Dog]

Writes Assets/Art/Models/Characters/<Name><Part>.fbx (eleven poseable parts each, like Lan; the dog has seven) and
RawAssets/Characters/<name>_joints.json for Grandma, Dad, Brother, Tuan, Friend1, Friend2, LanFather and Dog.

Options the kit lacks are implemented here in Person (a Character subclass), to merge into the kit later:
stoop (a forward curve baked into the torso; head and arms follow), top_as (borrow another top's sleeves, hem or
torso per part), overshirt (an open short-sleeved shirt over the top), checks, stripes, scarf, hood, print_mult,
arm_len, face options (mouth style, stern brows, moustache, glasses pushed up, party hat), the hair styles
"receding", "spiky" and "ponytail", and the held props fan, newspaper and phone.
"""
import json
import math
import os
import sys
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character_kit as kit  # noqa: E402
from character_kit import (BLACK, BLUE_GREY, BROWN, CHAR_DIR, CREAM, DARK, FBX_DIR, GLASS, GOLD, GREEN,  # noqa: E402
                           HEAD_F, HEAD_M, MAX_TRIS, METAL, MINT, NAVY, ORANGE, PALETTE, PINK, RED, SKIN,
                           STOOL_RED, TARP_BLUE, TILE, WHITE, Character, Model, apply_pose, assemble, box, ellipsoid,
                           export, front_z, lerp, loft, move, profile, rings_of, rotate, to_blender)

kit.BUILDS.setdefault("sturdy", 1.06)   # between average and stout
DOG_MAX_TRIS = 1200


# ---------------------------------------------------------------- helpers

def ring_at(rings, y, scale=1.0):
    """The (centre, ru, rw) of a vertical loft at height y, interpolated between its rings."""
    y = min(max(y, rings[0][0][1]), rings[-1][0][1])
    for (c0, u0, w0), (c1, u1, w1) in zip(rings, rings[1:]):
        if c0[1] <= y <= c1[1]:
            f = 0.0 if c1[1] == c0[1] else (y - c0[1]) / (c1[1] - c0[1])
            return (0, y, c0[2] + (c1[2] - c0[2]) * f), (u0 + (u1 - u0) * f) * scale, (w0 + (w1 - w0) * f) * scale


def open_front(bm, half_angle=0.45):
    """Deletes the faces of a vertical tube that face straight forward (+Z): an open shirt front."""
    doomed = [f for f in bm.faces if abs(math.atan2(f.calc_center_median().x, f.calc_center_median().z)) < half_angle]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    return bm


def band(rings, y0, y1, scale, sides=10, open_=False):
    bm = loft([ring_at(rings, y0, scale), ring_at(rings, y1, scale)], sides, phase=math.pi / sides, caps=False)
    return open_front(bm) if open_ else bm


def double(bm):
    """Adds a reversed copy so a thin sheet shows from both sides (Unity culls back faces)."""
    back = bm.copy()
    bmesh.ops.reverse_faces(back, faces=back.faces)
    return back


# ---------------------------------------------------------------- the person

class Person(Character):
    """Character with the extra options listed in the module docstring.

    mouth_style: "smile" | "small" (female default: a small rosy mouth) | "flat" (stern) | "grin" (open, teeth)
    brows: "normal" | "stern"; moustache, glasses_up, party_hat: a colour or None
    stoop: degrees of forward bend at the top of the torso; arm_len: arm length factor (children)
    top_as: {"torso"|"hips"|"upper"|"fore": top} borrows another top's shape for that part
    overshirt: colour of an open short-sleeved shirt worn over the top; checks: its check-line colour
    stripes: colour of horizontal stripes on a T-shirt; scarf: a knotted neck scarf (school uniform)
    hood: a hood bunched behind the neck, a front pocket and drawstrings; print_mult: more prints
    held: {"fan"|"newspaper"|"phone": colour}; the fan and phone in the right hand, the newspaper in the left
    """

    def __init__(self, name, mouth_style=None, brows="normal", moustache=None, glasses_up=None, party_hat=None,
                 stoop=0.0, arm_len=1.0, top_as=None, overshirt=None, checks=None, stripes=None, scarf=None,
                 hood=False, print_mult=1.0, held=None, **kw):
        if kw.get("sex") == "female":
            kw.setdefault("mouth", PINK)
        kw.setdefault("chin", 1.0)   # a forward-facing chin: the lower face stays lit instead of reading as stubble
        super().__init__(name, **kw)
        self.mouth_style = mouth_style or ("small" if self.female else "smile")
        self.brows, self.moustache, self.glasses_up, self.party_hat = brows, moustache, glasses_up, party_hat
        self.stoop, self.top_as, self.overshirt, self.checks = stoop, top_as or {}, overshirt, checks
        self.stripes, self.scarf, self.hood, self.print_mult = stripes, scarf, hood, print_mult
        self.held = held or {}
        if arm_len != 1.0:
            for d in self.side.values():
                el = d["shoulder"] + (d["elbow"] - d["shoulder"]) * arm_len
                d["wrist"] = el + (d["wrist"] - d["elbow"]) * arm_len
                d["elbow"] = el

    # ------------------------------------------------------------ stoop and per-part tops

    def bend(self, p):
        """A forward curve: a point above the waist turns about it by stoop * its height fraction."""
        y0 = self.waist[1]
        if not self.stoop or p.y <= y0:
            return Vector(p)
        a = math.radians(self.stoop) * min((p.y - y0) / (1.47 - y0), 1.0)
        dy = p.y - y0
        return Vector((p.x, y0 + dy * math.cos(a) - p.z * math.sin(a), p.z * math.cos(a) + dy * math.sin(a)))

    def shift(self, part):
        if not self.stoop:
            return Vector()
        if part == "Head":
            p = Vector(self.neck)
        elif part.startswith(("UpperArm", "Forearm")):
            p = self.side[-1 if part.endswith("L") else 1]["shoulder"]
        else:
            return Vector()
        return self.bend(p) - p

    def joints(self):
        return {n: (tuple(Vector(pos) + self.shift(n[len(self.name):]) * self.k), par)
                for n, (pos, par) in super().joints().items()}

    def finish(self, m, joint):
        part = m.name[len(self.name):]
        extra = getattr(self, "extra_" + part.rstrip("LR"), None)
        if extra:
            extra(m, -1 if part.endswith("L") else 1)
        if part == "Torso" and self.stoop:
            for v in m.bm.verts:
                v.co = self.bend(v.co)
        d = self.shift(part)
        for v in m.bm.verts:
            v.co += d
        return super().finish(m, Vector(joint) + d)

    @contextmanager
    def as_top(self, key):
        real = self.top
        self.top = self.top_as.get(key, real)
        try:
            yield
        finally:
            self.top = real

    def hips(self):
        with self.as_top("hips"):
            return super().hips()

    def torso(self):
        with self.as_top("torso"):
            return super().torso()

    def upper_arm(self, side, s):
        with self.as_top("upper"):
            return super().upper_arm(side, s)

    def forearm(self, side, s):
        with self.as_top("fore"):
            return super().forearm(side, s)

    def prints(self, m, part, count, base):
        super().prints(m, part, int(count * self.print_mult), base)

    # ------------------------------------------------------------ extras added to each part before it is built

    def shirt_rings(self):
        r = self.torso_rings
        return [(c, ru * 1.07, rw * 1.08) for c, ru, rw in r if 1.0 <= c[1] <= 1.41] + \
            [((0, 1.45, -0.01), 0.125 * self.g, 0.095 * self.g), ((0, 1.475, -0.012), 0.085, 0.07)]

    def extra_Torso(self, m, _):
        fz = self.torso_front
        if self.overshirt is not None:
            c, rings = self.overshirt, self.shirt_rings()
            m.add(open_front(loft(rings, 10, phase=math.pi / 10, caps=False)), c)
            for s in (-1, 1):   # lapels lying open either side of the gap
                z = fz(s * 0.07, 1.36) + 0.02
                lapel = profile([(z - 0.03, 1.475), (z + 0.004, 1.43), (z, 1.30), (z - 0.012, 1.30)],
                                lambda z_, y: 0.026)
                m.add(rotate(move(lapel, (s * 0.075, 0, 0)), (s * 0.075, 1.4, z), "Y", s * 18), c)
            if self.checks is not None:
                for y in (1.10, 1.21, 1.32):
                    m.add(band(rings, y, y + 0.022, 1.012, open_=True), self.checks)
                for x in (-0.17, 0.17):   # not at the open edges, where lines read as drawstrings
                    pts = [(x, y, front_z(rings, 10, math.pi / 10, x, y) + 0.003) for y in (1.03, 1.2, 1.37)]
                    m.add(loft([(p, 0.009, 0.003) for p in pts], 4), self.checks)
        if self.top == "singlet":   # áo ba lỗ: a deep scoop front and back and wide armholes show skin
            r = self.torso_rings
            m.add(ellipsoid((0, 1.445, fz(0, 1.40) - 0.035), (0.085, 0.07, 0.045), 8, 4), self.skin)
            for s in (-1, 1) if self.overshirt is None else ():   # hidden under an overshirt
                if s < 0:
                    m.add(ellipsoid((0, 1.45, r[5][0][2] - r[5][2] + 0.035), (0.08, 0.06, 0.045), 8, 4), self.skin)
                ru = ring_at(r, 1.33)[1]
                m.add(ellipsoid((s * (ru - 0.012), 1.35, -0.01), (0.035, 0.085, 0.08), 6, 4), self.skin)
        if self.top == "baba":   # áo bà ba: a plain round neckband and buttons down the front
            m.add(loft([((0, 1.445, -0.01), 0.086, 0.07), ((0, 1.47, -0.01), 0.07, 0.058)], 10,
                       phase=math.pi / 10), self.top_colour)
            for y in (1.38, 1.27, 1.16, 1.05):
                z = fz(0, y)
                m.add(box((-0.009, y - 0.009, z - 0.004), (0.009, y + 0.009, z + 0.006)), CREAM)
        if self.stripes is not None:
            for y in (1.09, 1.17, 1.25, 1.33):
                m.add(band(self.torso_rings, y, y + 0.032, 1.015), self.stripes)
        if self.scarf is not None:   # khăn quàng đỏ: a band round the collar, a knot and two tails
            c = self.scarf
            m.add(loft([((0, 1.425, -0.01), 0.098, 0.084), ((0, 1.455, -0.01), 0.088, 0.076)], 8), c)
            z = fz(0, 1.40)
            m.add(ellipsoid((0, 1.405, z + 0.012), (0.024, 0.02, 0.016), 6, 4), c)
            for s in (-1, 1):
                tail = box((-0.016, 1.27, -0.004), (0.016, 1.40, 0.006))
                m.add(move(rotate(tail, (0, 1.40, 0), "Z", -s * 14), (s * 0.006, 0, fz(s * 0.02, 1.33) + 0.004)), c)
        if self.hood:
            c = self.top_colour
            m.add(ellipsoid((0, 1.47, -0.095), (0.13 * self.g, 0.08, 0.07), 8, 5), c)
            m.add(loft([((0, 1.43, -0.012), 0.1, 0.088), ((0, 1.49, -0.025), 0.092, 0.08)], 8), c)
            z = fz(0, 1.1)
            m.add(box((-0.1, 1.03, z - 0.01), (0.1, 1.15, z + 0.014), 0.005), c)   # kangaroo pocket
            for s in (-1, 1):
                z = fz(s * 0.035, 1.38)
                m.add(box((s * 0.035 - 0.004, 1.3, z), (s * 0.035 + 0.004, 1.44, z + 0.008)), WHITE)

    def extra_Hips(self, m, _):
        r = self.hips_rings
        if self.overshirt is not None:   # the open shirt hangs loose over the waist
            hem = loft([((0, 0.85, r[2][0][2]), r[2][1] * 1.16, r[2][2] * 1.2),
                        ((0, 1.0, r[-1][0][2]), r[-1][1] * 1.14, r[-1][2] * 1.18)], 10, phase=math.pi / 10,
                       caps=False)
            m.add(open_front(hem), self.overshirt)
        if self.top == "baba":   # two patch pockets low on the front of the tunic
            z = r[2][0][2] + r[2][2] * 1.12
            for s in (-1, 1):
                m.add(box((s * 0.1 - 0.045, 0.88, z - 0.006), (s * 0.1 + 0.045, 0.95, z + 0.006)), self.top_colour)
        if self.stripes is not None:
            m.add(loft([((0, 0.9, r[2][0][2]), r[2][1] * 1.1, r[2][2] * 1.12),
                        ((0, 0.935, r[2][0][2]), r[2][1] * 1.1, r[2][2] * 1.12)], 10, phase=math.pi / 10,
                       caps=False), self.stripes)

    def extra_UpperArm(self, m, s):
        d = self.side[s]
        sh, el = d["shoulder"], d["elbow"]
        sr = 0.066 * (0.82 if self.female else 1.0) * self.g ** 0.5
        if self.overshirt is not None:   # the loose sleeve over the singlet's bare shoulder
            m.add(loft([(sh + Vector((0, 0.05, 0)), 0.0, 0.0), (sh + Vector((0, 0.04, 0)), sr * 0.75, sr * 0.8),
                        (sh + Vector((0, 0.01, 0)), sr * 1.12, sr * 1.15),
                        (Vector(lerp(sh, el, 0.55)), sr * 1.12, sr * 1.08)], 8, phase=math.pi / 8), self.overshirt)
            if self.checks is not None:
                m.add(loft([(Vector(lerp(sh, el, 0.3)), sr * 1.15, sr * 1.15),
                            (Vector(lerp(sh, el, 0.37)), sr * 1.15, sr * 1.15)], 8, phase=math.pi / 8, caps=False),
                      self.checks)
        if self.stripes is not None:
            m.add(loft([(Vector(lerp(sh, el, 0.18)), sr * 1.05, sr * 1.05),
                        (Vector(lerp(sh, el, 0.28)), sr * 1.05, sr * 1.05)], 8, phase=math.pi / 8, caps=False),
                  self.stripes)

    def extra_Forearm(self, m, s):
        wr = self.side[s]["wrist"]
        hf = 0.85 if self.female else 1.0

        def h(dx, dy, dz):
            return wr + Vector((dx, dy * hf, dz * hf))

        if s > 0 and "fan" in self.held:   # an open paper fan, pleated, its handle in the fist
            c, piv = self.held["fan"], h(0, -0.07, 0.035)
            sheet = bmesh.new()
            centre = sheet.verts.new(piv)
            arc = []
            for i in range(13):
                a = math.radians(-160 + 120 * i / 12)   # spread down and forward of the hand
                r = 0.21 if i % 2 == 0 else 0.2
                arc.append(sheet.verts.new(piv + Vector((s * (0.006 if i % 2 else -0.006), r * math.sin(a),
                                                         r * math.cos(a)))))
            for a_, b_ in zip(arc, arc[1:]):
                sheet.faces.new((centre, a_, b_))
            m.add(double(sheet), c)
            m.add(sheet, c)
            m.add(loft([(piv + Vector((0, 0.04, -0.01)), 0.008, 0.008), (piv + Vector((0, -0.06, 0.04)), 0.008,
                                                                         0.008)], 4), BROWN)
        if s < 0 and "newspaper" in self.held:   # folded once, gripped at the fold, sticking forward
            c = self.held["newspaper"]
            x, top, z0 = h(0, 0, 0).x, h(0, -0.03, 0).y, wr.z - 0.03
            m.add(box((x - 0.012, top - 0.3, z0), (x + 0.012, top, z0 + 0.22)), c)
            for xs in (-1, 1):   # headline, photo and text lines on both faces
                xf = x + xs * 0.0125
                m.add(box((xf - 0.002, top - 0.06, z0 + 0.02), (xf + 0.002, top - 0.03, z0 + 0.2)), DARK)
                m.add(box((xf - 0.002, top - 0.16, z0 + 0.12), (xf + 0.002, top - 0.08, z0 + 0.2)), BLUE_GREY)
                for i in range(4):
                    y = top - 0.09 - i * 0.045
                    m.add(box((xf - 0.002, y - 0.008, z0 + 0.02), (xf + 0.002, y, z0 + 0.1)), METAL)
        if s > 0 and "phone" in self.held:   # held flat, screen up, pointing forward from the fist
            c = self.held["phone"]
            p = h(0, -0.06, 0.0)
            m.add(box((p.x - 0.036, p.y - 0.006, p.z - 0.02), (p.x + 0.036, p.y + 0.006, p.z + 0.13), 0.003), c)
            m.add(box((p.x - 0.03, p.y + 0.004, p.z - 0.01), (p.x + 0.03, p.y + 0.008, p.z + 0.12)), GLASS)
            m.add(box((p.x - 0.02, p.y - 0.009, p.z + 0.09), (p.x - 0.005, p.y - 0.004, p.z + 0.115)), BLACK)

    # ------------------------------------------------------------ head (the kit's, with face options)

    def head(self):
        m = self.model("Head", self.neck)
        f = self.female
        rings = rings_of(HEAD_F if f else HEAD_M)
        if self.chin:   # as in the kit
            (c, ru, rw), (_, ru1, rw1) = rings[0], rings[1]
            rings[0] = ((0, c[1] - 0.022 * self.chin, c[2]), ru + (0.75 * ru1 - ru) * self.chin,
                        rw + (0.8 * rw1 - rw) * self.chin)
        hz = lambda x, y: front_z(rings, 10, math.pi / 10, x, y)   # noqa: E731
        m.add(loft(rings, 10, phase=math.pi / 10), self.skin)
        for s in (-1, 1):
            m.add(ellipsoid((s * (0.105 if f else 0.112), 1.60, -0.005), (0.016 if f else 0.018, 0.03, 0.022), 6, 4),
                  self.skin)
        nz = hz(0, 1.58)
        nose = profile([(nz - 0.012, 1.605), (nz + 0.012, 1.574), (nz + 0.009, 1.564), (nz - 0.012, 1.562)],
                       lambda z, y: 0.008 + 0.007 * (1.605 - y) / 0.045) if f else \
            profile([(0.11, 1.615), (0.148, 1.575), (0.142, 1.56), (0.11, 1.555)],
                    lambda z, y: 0.012 + 0.012 * (1.61 - y) / 0.055)
        m.add(nose, self.skin)
        ex = 0.045 if f else 0.047
        brow_c = self.hair_colour if self.hair_colour != METAL else DARK
        for s in (-1, 1):
            cx = s * ex
            z = hz(cx, 1.615)
            if f:
                m.add(box((cx - 0.011, 1.598, z - 0.012), (cx + 0.011, 1.632, z + 0.004)), BLACK)
                m.add(box((cx + s * 0.002 - 0.004, 1.620, z + 0.003), (cx + s * 0.002 + 0.004, 1.628, z + 0.006)),
                      WHITE)
            else:
                m.add(box((cx - 0.008, 1.604, z - 0.01), (cx + 0.008, 1.626, z + 0.004)), BLACK)
            if self.brows == "stern":   # thick, low, the inner ends pulled down
                bz = hz(cx, 1.65)
                m.add(rotate(box((cx - 0.032, 1.643, bz - 0.012), (cx + 0.030, 1.659, bz + 0.007)), (cx, 1.65, 0.1),
                             "Z", s * 16), brow_c)
            elif f:
                m.add(rotate(box((cx - 0.026, 1.656, hz(cx, 1.66) - 0.012), (cx + 0.022, 1.664, hz(cx, 1.66) + 0.004)),
                             (cx, 1.66, 0.1), "Z", -s * 8), brow_c)
            else:
                m.add(box((cx - 0.034, 1.652, hz(cx, 1.657) - 0.012), (cx + 0.030, 1.662, hz(cx, 1.657) + 0.005)),
                      brow_c)
            if self.blush:
                bz = hz(s * 0.068, 1.565)
                m.add(rotate(ellipsoid((s * 0.068, 1.565, bz - 0.004), (0.018, 0.011, 0.008), 6, 3),
                             (s * 0.068, 1.565, bz), "Y", s * 35), PINK)
        self.add_mouth(m, hz)
        if self.moustache is not None:   # a thick moustache drooping at the ends
            mz = hz(0, 1.548)
            m.add(box((-0.036, 1.540, mz - 0.012), (0.036, 1.556, mz + 0.01), 0.004), self.moustache)
            for s in (-1, 1):
                m.add(rotate(box((s * 0.026, 1.528, hz(s * 0.04, 1.54) - 0.014), (s * 0.048, 1.548,
                                                                                  hz(s * 0.04, 1.54) + 0.006)),
                             (s * 0.036, 1.545, 0.1), "Z", s * 30), self.moustache)
        self.add_hair(m, f)
        if "glasses" in self.acc:
            c = self.acc["glasses"]
            for s in (-1, 1):
                cx = s * ex
                z = hz(cx, 1.615) + 0.012
                m.add(box((cx - 0.036, 1.592, z - 0.004), (cx + 0.036, 1.640, z + 0.004)), c)
                m.add(box((cx - 0.029, 1.598, z - 0.002), (cx + 0.029, 1.634, z + 0.006)), BLUE_GREY)
                m.add(box((cx - 0.008, 1.606, z - 0.016), (cx + 0.008, 1.626, z - 0.012)), BLACK)
                w = 0.106 if f else 0.112
                m.add(box((s * w - 0.004, 1.626, 0.015), (s * w + 0.004, 1.636, z)), c)
            z = hz(0, 1.62) + 0.01
            m.add(box((-0.01, 1.624, z - 0.004), (0.01, 1.632, z + 0.004)), c)
        if self.glasses_up is not None:   # reading glasses pushed up onto the hair, tilted back
            c = self.glasses_up
            for s in (-1, 1):
                for part, col in ((box((s * 0.045 - 0.032, -0.02, -0.004), (s * 0.045 + 0.032, 0.02, 0.004)), c),
                                  (box((s * 0.045 - 0.025, -0.014, 0.002), (s * 0.045 + 0.025, 0.014, 0.006)), BLUE_GREY)):
                    m.add(move(rotate(part, (0, 0, 0), "X", -60), (0, 1.742, 0.07)), col)
                m.add(box((s * 0.124 - 0.004, 1.70, -0.06), (s * 0.124 + 0.004, 1.708, 0.06)), c)
            m.add(move(rotate(box((-0.013, -0.004, -0.004), (0.013, 0.004, 0.004)), (0, 0, 0), "X", -60),
                       (0, 1.742, 0.07)), c)
        if self.party_hat is not None:   # a striped cone, worn at an angle, with a pom-pom
            c, stripe = self.party_hat
            base, tip = Vector((0.02, 1.735, -0.01)), Vector((0.02, 1.95, -0.01))
            hat = loft([(base, 0.068, 0.068), (lerp(base, tip, 0.33), 0.046, 0.046), (lerp(base, tip, 0.66), 0.023,
                                                                                    0.023), (tip, 0.0, 0.0)], 8)
            ring = lambda t, r: loft([(Vector(lerp(base, tip, t)), r * 1.06, r * 1.06),   # noqa: E731
                                      (Vector(lerp(base, tip, t + 0.07)), r * 0.98, r * 0.98)], 8, caps=False)
            parts = [(hat, c), (ring(0.2, 0.055), stripe), (ring(0.55, 0.031), stripe),
                     (ellipsoid(tip, (0.024, 0.024, 0.024), 6, 4), stripe)]
            for p, col in parts:
                m.add(rotate(p, base, "Z", -16), col)
        sc = 1.08 * self.hs / self.k
        piv = Vector((0, self.neck[1] + 0.025, 0))
        base = Vector((0, self.neck[1], 0))
        for v in m.bm.verts:
            v.co = base + (v.co - piv) * sc
        top = base + (Vector((0, 1.52, 0)) - piv) * sc
        nr = (0.046 if f else 0.058) * min(1.0, sc / 1.08)
        m.add(loft([((0, 1.42, -0.01), nr, nr * 0.97), (top + Vector((0, 0, -0.005)), nr * 0.93, nr * 0.9)], 7),
              self.skin)
        return self.finish(m, self.neck)

    def add_mouth(self, m, hz):
        st, c = self.mouth_style, self.mouth
        if st == "small":   # the kit's small rosy lips, never a dark line
            m.add(ellipsoid((0, 1.531, hz(0, 1.532) - 0.001), (0.0135, 0.0055, 0.006), 6, 3), c)
        elif st == "grin":   # wide open: dark mouth, a strip of teeth
            mz = hz(0, 1.53)
            m.add(box((-0.03, 1.515, mz - 0.012), (0.03, 1.541, mz + 0.003)), STOOL_RED)
            m.add(box((-0.025, 1.531, mz - 0.01), (0.025, 1.539, mz + 0.005)), WHITE)
            for s in (-1, 1):
                m.add(rotate(box((s * 0.026, 1.534, hz(s * 0.034, 1.538) - 0.012), (s * 0.042, 1.541,
                                                                                    hz(s * 0.034, 1.538) + 0.003)),
                             (s * 0.03, 1.536, 0.1), "Z", s * 28), STOOL_RED)
        elif st == "flat":   # a straight, slightly downturned line
            mz = hz(0, 1.532)
            m.add(box((-0.022, 1.528, mz - 0.012), (0.022, 1.535, mz + 0.004)), c)
            for s in (-1, 1):
                m.add(rotate(box((s * 0.018, 1.527, hz(s * 0.026, 1.53) - 0.012), (s * 0.032, 1.534,
                                                                                   hz(s * 0.026, 1.53) + 0.003)),
                             (s * 0.022, 1.531, 0.1), "Z", -s * 18), c)
        else:
            mz = hz(0, 1.532)
            m.add(box((-0.02, 1.527, mz - 0.012), (0.02, 1.535, mz + 0.004)), c)
            for s in (-1, 1):
                m.add(rotate(box((s * 0.016, 1.529, hz(s * 0.026, 1.533) - 0.012),
                                 (s * 0.034, 1.537, hz(s * 0.026, 1.533) + 0.003)), (s * 0.02, 1.531, 0.1), "Z",
                             s * 28), c)

    def add_hair(self, m, f):
        style = self.hair
        if style not in ("receding", "spiky", "ponytail"):
            return super().add_hair(m, f)
        n0 = len(m.bm.verts)
        self.hair = {"receding": "grey_short", "spiky": "buzz", "ponytail": "bun"}[style]
        try:
            super().add_hair(m, f)
        finally:
            self.hair = style
        m.bm.verts.ensure_lookup_table()
        new = list(m.bm.verts[n0:])
        c = self.hair_colour
        if style == "receding":   # the front hairline pulled back, most at the temples
            head = rings_of(HEAD_M)
            for v in new:
                x, y, z = v.co
                if z > 0.02 and y < 1.72:
                    t = min(1.0, (z - 0.02) / 0.07)
                    target = 1.69 + 0.022 * min(1.0, abs(x) / 0.07)
                    if target > y:
                        v.co.y = y + (target - y) * t
                        v.co.z = min(z, front_z(head, 10, math.pi / 10, x, v.co.y) + 0.012)
        elif style == "spiky":
            centre = Vector((0, 1.6, -0.01))
            for i, (a, ring) in enumerate([(a, 0) for a in range(0, 360, 45)] + [(a, 1) for a in range(22, 360, 72)]):
                r = 0.1 if ring == 0 else 0.05
                p = Vector((r * math.sin(math.radians(a)), 1.715 + 0.03 * ring, -0.01 + r * math.cos(math.radians(a))))
                if ring == 0 and p.z > 0.05:   # a fringe of spikes over the forehead
                    p.y -= 0.025
                d = (p - centre).normalized() + Vector((0, 0.5, 0.15))
                m.add(loft([(p, 0.034, 0.034), (p + d.normalized() * 0.075, 0.0, 0.0)], 4, phase=i), c)
        elif style == "ponytail":
            bun = new[-23:]   # the kit's bun (a 7 x 4 UV sphere, added last): smaller, as the tie
            mid = sum((v.co for v in bun), Vector()) / len(bun)
            for v in bun:
                v.co = mid + (v.co - mid) * 0.55
            pts = [(0, 1.70, -0.13), (0, 1.66, -0.175), (0, 1.56, -0.19), (0, 1.45, -0.175), (0, 1.38, -0.16)]
            radii = [0.036, 0.04, 0.034, 0.024, 0.006]
            m.add(loft([(p, r, r * 0.85) for p, r in zip(pts, radii)], 6), c)
            m.add(loft([((0, 1.705, -0.115), 0.03, 0.026), ((0, 1.69, -0.14), 0.03, 0.026)], 6), RED)


# ---------------------------------------------------------------- the cast

def grandma():
    """Minh's grandmother, ~78: small and slightly stooped, grey bun, áo bà ba (faded purple wanted; the palette has
    no purple, so blue grey), loose black trousers, slippers, a red paper fan in her right hand."""
    return Person("Grandma", height=1.48, build="average", sex="female", hair="bun", hair_colour=METAL,
                  top="baba", top_colour=BLUE_GREY, bottom="dobo", bottom_colour=BLACK, feet="slippers",
                  feet_colour=BROWN, top_as={"hips": "dobo", "upper": "aodai", "fore": "aodai"}, stoop=24,
                  belly=0.4, held={"fan": RED}, seed=11)


def dad():
    """Minh's father, ~55: sturdy, 1.68 m, receding short hair, white singlet under an open checked short-sleeved
    shirt, khaki shorts, plastic sandals, a newspaper in his left hand."""
    return Person("Dad", height=1.68, build="sturdy", hair="receding", hair_colour=DARK, top="singlet",
                  top_colour=WHITE, bottom="shorts", bottom_colour=TILE, feet="sandals", feet_colour=DARK,
                  overshirt=TARP_BLUE, checks=NAVY, belly=0.8, held={"newspaper": WHITE}, seed=12)


def brother():
    """Minh's little brother, ~10, 1.35 m: big head, short arms, messy hair, school uniform (white shirt, navy shorts,
    red scarf), a phone in his right hand."""
    return Person("Brother", height=1.35, build="slim", hair="spiky", hair_colour=BLACK, top="shirt",
                  top_colour=WHITE, bottom="shorts", bottom_colour=NAVY, feet="shoes", feet_colour=BLACK,
                  head_scale=1.12, arm_len=0.95, scarf=RED, held={"phone": MINT}, seed=13)


def tuan():
    """Tuấn, the birthday boy, ~25: 1.72 m, spiky hair, a party hat, a loud printed shirt, jeans, white sneakers."""
    return Person("Tuan", height=1.72, build="average", hair="spiky", hair_colour=BLACK, top="dobo",
                  top_colour=ORANGE, pattern=[GOLD, GREEN, WHITE], print_mult=2.0, bottom="trousers",
                  bottom_colour=TARP_BLUE, feet="shoes", feet_colour=WHITE, party_hat=(TARP_BLUE, GOLD),
                  accessories={"collar": ORANGE}, mouth_style="grin", seed=14)


def friend1():
    """Tall slim friend, ~25: 1.80 m, glasses, green hoodie, navy jeans, white sneakers."""
    return Person("Friend1", height=1.80, build="slim", hair="short_side", hair_colour=BLACK, top="tshirt",
                  top_colour=GREEN, bottom="trousers", bottom_colour=NAVY, feet="shoes", feet_colour=WHITE,
                  top_as={"upper": "aodai", "fore": "aodai"}, hood=True, accessories={"glasses": BLACK}, seed=15)


def friend2():
    """The girl of the group, ~25: 1.60 m, ponytail, white T-shirt with navy stripes, denim shorts, white sneakers."""
    return Person("Friend2", height=1.60, build="slim", sex="female", hair="ponytail", hair_colour=BLACK,
                  top="tshirt", top_colour=WHITE, stripes=NAVY, bottom="shorts", bottom_colour=TARP_BLUE,
                  feet="shoes", feet_colour=WHITE, blush=True, seed=16)


def lan_father():
    """Lan's strict father, ~58: 1.70 m, neat short hair, thick moustache, stern brows, white singlet, dark trousers
    with a belt, reading glasses pushed up on his head, sandals."""
    return Person("LanFather", height=1.70, build="average", hair="short_side", hair_colour=BLACK, top="singlet",
                  top_colour=WHITE, bottom="trousers", bottom_colour=DARK, feet="sandals", feet_colour=BROWN,
                  accessories={"belt": BROWN}, moustache=BLACK, brows="stern", mouth_style="flat", glasses_up=BLACK,
                  belly=0.4, seed=17)


CAST = [grandma, dad, brother, tuan, friend1, friend2, lan_father]

POSES = {
    "Grandma": {"fan": {"Head": (-4, 0, 6), "UpperArmR": (-25, 0, 22), "ForearmR": (-115, -35, 0),
                        "UpperArmL": (-8, 0, -4), "ForearmL": (-40, 30, 0)}},
    "Dad": {"read": {"Head": (14, 0, 0), "UpperArmL": (-50, 0, -10), "ForearmL": (-40, 88, 0),
                     "UpperArmR": (-50, 0, 10), "ForearmR": (-40, -75, 0)}},
    "Brother": {"photo": {"Head": (-6, 0, 0), "UpperArmR": (-75, 0, -8), "ForearmR": (-35, -10, 0),
                          "UpperArmL": (-70, 0, 12), "ForearmL": (-40, 25, 0)}},
    "Tuan": {"cheer": {"Head": (-12, 0, 0), "Torso": (-4, 0, 0), "UpperArmR": (0, 0, 155), "ForearmR": (0, 0, 15),
                       "UpperArmL": (0, 0, -155), "ForearmL": (0, 0, -15)}},
    "Friend1": {"wave": {"Torso": (0, 0, -3), "Head": (-4, 0, -8), "UpperArmR": (0, -10, 125),
                         "ForearmR": (0, 0, 35)}},
    "Friend2": {"wave": {"Torso": (0, 0, 3), "Head": (-4, 0, 8), "UpperArmL": (0, 10, -125),
                         "ForearmL": (0, 0, -35)}},
    "LanFather": {"cross": {"Head": (-4, 0, 0), "UpperArmR": (-50, 0, -8), "ForearmR": (-45, -95, 0),
                            "UpperArmL": (-48, 0, 8), "ForearmL": (-38, 95, 0)}},
    "Dog": {"sit": {"Body": (-48, 0, 0), "Head": (40, 0, 0), "LegFL": (48, 0, 0), "LegFR": (48, 0, 0),
                    "LegBL": (-35, 0, 0), "LegBR": (-35, 0, 0), "Tail": (80, 0, 0)}},
}
DOG_SIT_ROOT = (0, -0.2, 0)


# ---------------------------------------------------------------- the dog

DOG_PARTS = ["Body", "Head", "Tail", "LegFL", "LegFR", "LegBL", "LegBR"]
DOG_JOINTS = {"Body": ((0, 0.38, -0.22), None), "Head": ((0, 0.45, 0.22), "Body"),
              "Tail": ((0, 0.44, -0.31), "Body"),
              "LegFL": ((-0.06, 0.34, 0.14), "Body"), "LegFR": ((0.06, 0.34, 0.14), "Body"),
              "LegBL": ((-0.07, 0.36, -0.22), "Body"), "LegBR": ((0.07, 0.36, -0.22), "Body")}
COAT, PALE, DARK_COAT = SKIN, CREAM, BROWN   # a tan chó cỏ with a cream muzzle and chest


def dog():
    """A medium Vietnamese street dog: tan short coat, cream muzzle and chest, pointy ears, a tail curled over its
    back. Faces +Z, stands on y 0; each part's origin is its joint."""
    parts = {p: Model("Dog" + p, DOG_JOINTS[p][0]) for p in DOG_PARTS}
    body = parts["Body"]
    rings = [(-0.33, 0.04, 0.04), (-0.29, 0.085, 0.085), (-0.18, 0.095, 0.085), (-0.04, 0.088, 0.07),
             (0.08, 0.1, 0.11), (0.18, 0.095, 0.1), (0.25, 0.065, 0.07)]   # (z, half-width, half-depth); flat back
    body.add(loft([((0, 0.455 - rw, z), ru, rw) for z, ru, rw in rings], 8, phase=math.pi / 8), COAT)
    body.add(ellipsoid((0, 0.33, 0.19), (0.065, 0.08, 0.06), 6, 4), PALE)   # chest blaze
    head = parts["Head"]
    head.add(loft([((0, 0.39, 0.17), 0.068, 0.075), ((0, 0.48, 0.25), 0.06, 0.06), ((0, 0.54, 0.29), 0.055,
                                                                                    0.055)], 7), COAT)
    head.add(ellipsoid((0, 0.575, 0.31), (0.075, 0.068, 0.08), 8, 5), COAT)
    head.add(loft([((0, 0.56, 0.35), 0.048, 0.042), ((0, 0.54, 0.42), 0.036, 0.032), ((0, 0.535, 0.455), 0.028,
                                                                                      0.024)], 6), PALE)
    head.add(ellipsoid((0, 0.547, 0.46), (0.02, 0.015, 0.012), 5, 3), BLACK)   # nose
    head.add(box((-0.022, 0.511, 0.42), (0.022, 0.518, 0.445)), DARK_COAT)   # mouth line under the muzzle
    for s in (-1, 1):
        head.add(box((s * 0.034 - 0.009, 0.587, 0.355), (s * 0.034 + 0.009, 0.605, 0.37)), BLACK)   # eyes
        head.add(box((s * 0.036 - 0.003, 0.597, 0.368), (s * 0.036 + 0.003, 0.603, 0.371)), WHITE)
        ear = loft([((s * 0.05, 0.625, 0.30), 0.03, 0.016), ((s * 0.063, 0.69, 0.295), 0.016, 0.009),
                    ((s * 0.072, 0.73, 0.29), 0.0, 0.0)], 4, phase=math.pi / 4)
        head.add(ear, COAT)
        head.add(rotate(box((s * 0.058 - 0.011, 0.635, 0.308), (s * 0.058 + 0.011, 0.68, 0.314)),
                        (s * 0.058, 0.655, 0.31), "Z", -s * 10), PINK)
    tail = parts["Tail"]
    pts = [(0, 0.44, -0.31), (0, 0.52, -0.37), (0, 0.61, -0.365), (0.01, 0.655, -0.3), (0.03, 0.625, -0.24)]
    tail.add(loft([(p, r, r) for p, r in zip(pts, (0.028, 0.034, 0.03, 0.022, 0.008))], 5), COAT)
    for key, x, z in (("LegFL", -0.06, 0.14), ("LegFR", 0.06, 0.14)):
        leg = parts[key]
        leg.add(loft([((x, 0.38, z - 0.01), 0.045, 0.055), ((x, 0.22, z + 0.005), 0.032, 0.034),
                      ((x, 0.09, z + 0.01), 0.025, 0.027), ((x, 0.035, z + 0.02), 0.024, 0.026)], 6), COAT)
        leg.add(ellipsoid((x, 0.022, z + 0.035), (0.03, 0.022, 0.042), 6, 3), PALE)
    for key, x, z in (("LegBL", -0.07, -0.22), ("LegBR", 0.07, -0.22)):
        leg = parts[key]
        leg.add(loft([((x, 0.41, z + 0.01), 0.055, 0.08), ((x, 0.23, z + 0.04), 0.042, 0.048),
                      ((x, 0.11, z - 0.04), 0.026, 0.028), ((x, 0.035, z - 0.025), 0.024, 0.026)], 6), COAT)
        leg.add(ellipsoid((x, 0.022, z - 0.005), (0.03, 0.022, 0.042), 6, 3), COAT)
    objs = {"Dog" + p: parts[p].build() for p in DOG_PARTS}
    joints = {"Dog" + p: (DOG_JOINTS[p][0], "Dog" + DOG_JOINTS[p][1] if DOG_JOINTS[p][1] else None)
              for p in DOG_PARTS}
    return objs, joints


def write_joints(joints, order, path):
    """The kit's joints file schema, for any part list."""
    out = []
    for name in order:
        joint, parent = joints[name]
        local = Vector(joint) - (Vector(joints[parent][0]) if parent else Vector())
        out.append({"name": name, "parent": parent, "joint": [round(c, 4) for c in joint],
                    "localPosition": [round(c, 4) for c in local]})
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"comment": "Unity coordinates (metres, Y up, facing +Z), rest pose. joint = world position of "
                              "the part's origin; localPosition = joint relative to the parent's joint.",
                   "parts": out}, f, indent=2)
        f.write("\n")


# ---------------------------------------------------------------- preview (as in build_cast.py)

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


def import_character(name, mat):
    """Imports an exported character's FBX parts and stands them at their joints (rest pose)."""
    with open(os.path.join(CHAR_DIR, name.lower() + "_joints.json"), encoding="utf-8") as f:
        parts = json.load(f)["parts"]
    objs = []
    for p in parts:
        bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_DIR, p["name"] + ".fbx"))
        for o in bpy.context.selected_objects:
            o.matrix_world = Matrix.Translation(Vector(to_blender(p["joint"]))) @ o.matrix_world
            o.data.materials.clear()
            o.data.materials.append(mat)
            objs.append(o)
    return objs


def preview(cast, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    mat = preview_scene()
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.materials:
            o.data.materials.append(mat)
    every = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"]

    def show(objs):
        for o in every:
            o.hide_render = o not in objs

    for name, (objs, joints) in cast.items():
        show(objs.values())
        dog_ = name == "Dog"
        c = (0, 0.4, 0) if dog_ else (0, 0.8, 0)
        d = 0.55 if dog_ else 1.0
        apply_pose(objs, joints, name, {})
        shot(os.path.join(out_dir, f"{name}_rest_front.png"), (0.6 * d, 1.3 * d, 3.0 * d), c, 50)
        shot(os.path.join(out_dir, f"{name}_rest_side.png"), (3.0 * d, 1.2 * d, 0.3 * d), c, 50)
        if not dog_:
            shot(os.path.join(out_dir, f"{name}_face.png"), (0.35, 1.45, 1.1), (0, 1.38, 0), 70)
        for pose, rot in POSES[name].items():
            apply_pose(objs, joints, name, rot, root=DOG_SIT_ROOT if dog_ else (0, 0, 0))
            shot(os.path.join(out_dir, f"{name}_{pose}_front.png"), (0.8 * d, 1.3 * d, 2.8 * d), c, 50)
            shot(os.path.join(out_dir, f"{name}_{pose}_34.png"), (2.2 * d, 1.4 * d, 1.9 * d), c, 50)
            if dog_:
                shot(os.path.join(out_dir, f"{name}_{pose}_side.png"), (1.6, 0.6, 0.0), c, 50)
    lineups = {"family_lineup": ["Grandma", "Mum", "Dad", "Brother", "Dog"],
               "friends_lineup": ["Tuan", "Friend1", "Friend2", "Lan", "LanFather"]}
    imported = {}
    for title, names in lineups.items():
        if not all(n in cast or n in ("Mum", "Lan") for n in names) or not any(n in cast for n in names):
            continue
        shown = []
        for i, n in enumerate(names):
            x = (i - (len(names) - 1) / 2) * 0.62
            if n in cast:
                objs, joints = cast[n]
                apply_pose(objs, joints, n, {}, root=(x, 0, 0))
                shown += objs.values()
            else:
                if n not in imported:
                    imported[n] = import_character(n, mat)
                    every.extend(imported[n])
                for o in imported[n]:
                    o["x"] = o.get("x", 0.0)
                    o.matrix_world = Matrix.Translation(Vector(to_blender((x - o["x"], 0, 0)))) @ o.matrix_world
                    o["x"] = x
                shown += imported[n]
        show(shown)
        shot(os.path.join(out_dir, f"{title}.png"), (0.3, 1.2, 4.6), (0, 0.8, 0), 40, (1200, 800))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    os.makedirs(FBX_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cast, report = {}, []
    for make in CAST:
        ch = make()
        if only and ch.name not in only:
            continue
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
    if not only or "Dog" in only:
        objs, joints = dog()
        tris = sum(len(o.data.polygons) for o in objs.values())
        assert tris <= DOG_MAX_TRIS, f"Dog: {tris} triangles > {DOG_MAX_TRIS}"
        for o in objs.values():
            export(o)
        write_joints(joints, ["Dog" + p for p in DOG_PARTS], os.path.join(CHAR_DIR, "dog_joints.json"))
        assemble(objs, joints)
        cast["Dog"] = (objs, joints)
        report.append(f"Dog: {tris} tris")
    print("CAST " + " | ".join(report))
    if "--preview" in argv:
        preview(cast, argv[argv.index("--preview") + 1])


main()
