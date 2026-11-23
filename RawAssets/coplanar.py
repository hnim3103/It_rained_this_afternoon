"""Takes the z-fighting out of a builder's bmesh before it is triangulated.

Where two faces of different colours lie in one plane, face the same way and overlap, the overlap is cut out of the
larger face, so the smaller one (the detail laid on it: a band's end, a pane, a stripe) is the only surface left there.
The hole stays INSET inside the smaller face's edge, so the two never part along a seam: the 0.5 mm rim they still
share is far below a pixel. Faces of one colour are left alone: they look the same whichever wins.

The builders call resolve(bm, col, up) with their per-face colour layer and the index of their up axis at that point
(1: still in Unity's Y-up coordinates, 2: already in Blender's Z-up ones), just before they triangulate. Faces no game
camera sees are left as they are: every camera stands well between EYE_LOW and EYE_HIGH (the rider's eye 1.3 m, the menu's
1.28 m, the cutscenes' 1.2-1.42 m), so it never sees a top above that or a bottom under it; a builder can pass
unseen(face) for more (the houses' backs).
Self-check: blender --background --factory-startup --python RawAssets/coplanar.py
"""
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

TOL = 5e-5        # faces nearer than this to each other's plane share it (the builders' doubled faces are exact)
INSET = 5e-4      # the hole stays this far inside the smaller face's edge
MIN_AREA = 1e-6   # overlaps under 1 mm² are left
EYE_LOW, EYE_HIGH = 0.5, 2.0   # metres: below and above every game camera (all stand 1.2-1.42 m high)


def resolve(bm, col, up, unseen=None):
    """Cuts every doubled, differently coloured area out of the larger face; returns how many cuts it made."""
    size = bm.faces.layers.float.new("coplanar_size")   # each face's area before any cut: its pieces keep it
    uid = bm.faces.layers.int.new("coplanar_uid")       # pairs once found apart stay apart: faces only shrink
    for k, f in enumerate(bm.faces):
        f[size], f[uid] = f.calc_area(), k
    state = {"next": len(bm.faces), "seen": set()}
    # the builder's own normals, stale after a rotate: triangulate splits n-gons by them, so uncut faces get them back
    normals = [(f, f.normal.copy()) for f in bm.faces]
    cuts = 0
    def hidden(f):
        n, h = f.normal[up], f.calc_center_median()[up]
        return (n > 0.99 and h > EYE_HIGH) or (n < -0.99 and h < EYE_LOW) or (unseen is not None and unseen(f))

    state["hidden"] = hidden
    while _one_cut(bm, col, size, uid, state):
        cuts += 1
        assert cuts < 20000, "coplanar: the cuts do not settle"
    for f, n in normals:
        if f.is_valid and f[uid] < len(normals):   # cut pieces (fresh uids) keep their true normal: they can be concave
            f.normal = n
    bm.faces.layers.float.remove(size)
    bm.faces.layers.int.remove(uid)
    return cuts


def _one_cut(bm, col, size, uid, state):
    bm.normal_update()
    planes = {}
    for f in bm.faces:
        n = f.normal
        if n.length > 0.5 and f.calc_area() > MIN_AREA and not state["hidden"](f):   # slivers have no colour to show
            planes.setdefault((round(n.x, 4), round(n.y, 4), round(n.z, 4)), []).append((n.dot(f.verts[0].co), f))
    seen = state["seen"]
    for faces in planes.values():
        faces.sort(key=lambda t: t[0])
        for i, (d, f) in enumerate(faces):
            for d2, g in faces[i + 1:]:
                if d2 - d > TOL:
                    break
                key = (f[uid], g[uid]) if f[uid] < g[uid] else (g[uid], f[uid])
                if f[col] == g[col] or key in seen:
                    continue
                seen.add(key)
                big, small = (f, g) if f[size] >= g[size] else (g, f)
                if _overlaps(big, small):
                    for piece in _cut(bm, big, small):   # new faces: test them afresh
                        piece[uid] = state["next"]
                        state["next"] += 1
                    return True   # the faces changed: group them again
    return False


def _basis(n):
    u = n.cross(Vector((1.0, 0.0, 0.0)) if abs(n.x) < 0.9 else Vector((0.0, 1.0, 0.0))).normalized()
    return u, n.cross(u)


def _flat(face, u, v):
    return [(p.co.dot(u), p.co.dot(v)) for p in face.verts]


def _area(poly):
    return sum(poly[k - 1][0] * poly[k][1] - poly[k][0] * poly[k - 1][1] for k in range(len(poly))) / 2.0


def _triangles(poly):
    tris = tessellate_polygon([[Vector((x, y, 0.0)) for x, y in poly]])
    return [t if _area(t) > 0 else t[::-1] for t in ([poly[i] for i in idx] for idx in tris)]


def _clip(poly, tri):
    """poly (convex) cut to the inside of the counter-clockwise triangle tri."""
    for k in range(3):
        (ax, ay), (bx, by) = tri[k], tri[(k + 1) % 3]
        side = [(bx - ax) * (y - ay) - (by - ay) * (x - ax) for x, y in poly]
        out = []
        for j in range(len(poly)):
            s, e, ds, de = poly[j], poly[(j + 1) % len(poly)], side[j], side[(j + 1) % len(poly)]
            if ds >= 0:
                out.append(s)
            if (ds >= 0) != (de >= 0):
                t = ds / (ds - de)
                out.append((s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def _edge_distance(p, poly):
    best = float("inf")
    for k in range(len(poly)):
        (ax, ay), (bx, by) = poly[k - 1], poly[k]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / max(dx * dx + dy * dy, 1e-18)))
        best = min(best, ((p[0] - ax - t * dx) ** 2 + (p[1] - ay - t * dy) ** 2) ** 0.5)
    return best


def _inside(p, poly):
    hit = False
    for k in range(len(poly)):
        (ax, ay), (bx, by) = poly[k - 1], poly[k]
        if (ay > p[1]) != (by > p[1]) and p[0] < ax + (p[1] - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def _overlaps(big, small):
    """Whether the two share more than the thin rim a cut leaves under the smaller face's edge."""
    u, v = _basis(small.normal)
    a, b = _flat(big, u, v), _flat(small, u, v)
    for ta in _triangles(a):
        for tb in _triangles(b):
            piece = _clip(ta, tb)
            if len(piece) < 3 or abs(_area(piece)) < MIN_AREA:
                continue
            centre = (sum(x for x, _ in piece) / len(piece), sum(y for _, y in piece) / len(piece))
            if _edge_distance(centre, b) > INSET * 1.5:   # deeper than the rim a cut leaves (INSET wide)
                return True
    return False


def _interior(face, u, v):
    """A point surely inside the face (its largest triangle's centre), in the (u, v) plane."""
    tris = _triangles(_flat(face, u, v))
    if not tris:
        return None   # a sliver with no area: nothing to keep or cut
    tri = max(tris, key=lambda t: abs(_area(t)))
    return sum(x for x, _ in tri) / 3.0, sum(y for _, y in tri) / 3.0


def _cut(bm, big, small):
    """Cuts small's footprint (inset) out of big; returns what is left of big, merged back into few faces."""
    for vert in list(big.verts):   # big torn loose: edges a neighbour still holds let the merge grow back over the cut
        if len(vert.link_faces) > 1:
            bmesh.utils.face_vert_separate(big, vert)
    n = small.normal.copy()
    u, v = _basis(n)
    poly = _flat(small, u, v)
    lo = (min(x for x, _ in poly) - 0.01, min(y for _, y in poly) - 0.01)
    hi = (max(x for x, _ in poly) + 0.01, max(y for _, y in poly) + 0.01)
    lines = []
    for loop in small.loops:   # loops wind counter-clockwise round the normal: inside is on the left of each edge
        a, b = loop.vert.co.copy(), loop.link_loop_next.vert.co.copy()
        inward = n.cross(b - a)
        if inward.length > 1e-9:
            inward.normalize()
            lines.append((a + inward * INSET, inward))
    ring = _inset_ring(lines, u, v)
    outline = _flat(big, u, v)
    if ring and all(_inside(q, outline) and _edge_distance(q, outline) > 1e-4 for q in ring) \
            and not any(_inside(q, ring) for q in outline):
        return _hole(bm, big, [u * x + v * y + n * n.dot(big.verts[0].co) for x, y in ring])
    pieces = [big]
    for co, no in lines:
        near = [f for f in pieces if _near(f, u, v, lo, hi)]
        if near:
            rest = [f for f in pieces if f not in set(near)]
            geom = near + list({e for f in near for e in f.edges}) + list({p for f in near for p in f.verts})
            res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=co, plane_no=no)
            pieces = rest + [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
    keep, gone = [], []
    for f in pieces:
        p = _interior(f, u, v)
        (gone if p is not None and _inside(p, poly) and _edge_distance(p, poly) > INSET else keep).append(f)   # rims sit INSET / 2 in
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    # merge the pieces back across the cut lines, and drop the points the cuts left on straight edges
    kept = set(keep)
    inner = [e for e in {e for f in keep for e in f.edges} if len(e.link_faces) == 2 and all(x in kept for x in e.link_faces)]
    verts = {p for f in keep for p in f.verts}   # big is an island now: its pieces are the faces round these
    bmesh.ops.dissolve_edges(bm, edges=inner, use_verts=False)   # one plane, one colour: merge them all
    # only points on a straight edge go: use_verts would also drop a notch's corner (two edges, but not in line)
    for p in verts:
        if p.is_valid and len(p.link_edges) == 2:
            a, b = (e.other_vert(p).co - p.co for e in p.link_edges)
            if a.length > 1e-9 and b.length > 1e-9 and a.normalized().dot(b.normalized()) < -0.99999:
                bmesh.utils.vert_dissolve(p)
    return list({f for p in verts if p.is_valid for f in p.link_faces})


def _inset_ring(lines, u, v):
    """The smaller face's outline moved INSET inward: where each inset edge line meets the next, in (u, v)."""
    flat = [((no.dot(u), no.dot(v)), no.dot(co)) for co, no in lines]
    ring = []
    for k in range(len(flat)):
        (a1, b1), c1 = flat[k - 1]
        (a2, b2), c2 = flat[k]
        det = a1 * b2 - a2 * b1
        if abs(det) > 1e-9:   # a straight run of edges has no corner
            ring.append(((c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det))
    return ring if len(ring) >= 3 else None


def _hole(bm, big, ring):
    """big rebuilt round a hole the shape of ring (inside it): the fewest triangles a face with a hole can have."""
    outer = list(big.verts)
    inner = [bm.verts.new(p) for p in ring]
    every = outer + inner
    normal = big.normal.copy()
    faces = []
    for tri in tessellate_polygon([[p.co.copy() for p in outer], [p.co.copy() for p in inner]]):
        f = bm.faces.new([every[i] for i in tri], big)   # big as the example: its colour and layers carry over
        f.normal_update()
        if f.normal.dot(normal) < 0:
            f.normal_flip()
        faces.append(f)
    bmesh.ops.delete(bm, geom=[big], context="FACES_ONLY")
    return faces


def _near(face, u, v, lo, hi):
    pts = _flat(face, u, v)
    return (min(x for x, _ in pts) < hi[0] and max(x for x, _ in pts) > lo[0]
            and min(y for _, y in pts) < hi[1] and max(y for _, y in pts) > lo[1])


def _selftest():
    """A 2 x 2 wall with a 1 x 1 pane flush on it, and a 1 x 1 band end flush with the wall's edge: both overlaps go,
    the wall keeps only the rims under them, the pane and band stay whole."""
    bm = bmesh.new()
    col = bm.faces.layers.int.new("col")

    def quad(x0, y0, x1, y1, c):
        f = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
        f[col] = c
        return f

    quad(0, 0, 2, 2, 1)
    quad(0.5, 0.5, 1.5, 1.5, 2)    # inside the wall
    quad(1.5, 1.5, 2.5, 2.5, 3)    # over its corner, half outside
    quad(0.2, 0.2, 0.4, 0.4, 1).normal = (0.0, 0.0, 0.0)    # the wall's own colour: left alone, its stale normal too
    assert resolve(bm, col, 1) >= 2   # the band cuts each of the wall's faces under it
    assert [f.normal.length for f in bm.faces if abs(f.calc_area() - 0.04) < 1e-6] == [0.0]   # (layers renew refs)
    area = {c: sum(f.calc_area() for f in bm.faces if f[col] == c) for c in (1, 2, 3)}
    rim = 4 * 1.0 * INSET + 2 * 0.5 * INSET   # the pane's whole edge, the band's two edges over the wall
    assert abs(area[1] - (4.0 - 1.0 - 0.25 + rim + 0.04)) < 1e-5, area
    assert abs(area[2] - 1.0) < 1e-9 and abs(area[3] - 1.0) < 1e-9, area
    assert resolve(bm, col, 1) == 0   # nothing left to cut
    bm.free()

    # the wall welded to a face round its edge, a band end over that edge: the notch must stay cut
    bm = bmesh.new()
    col = bm.faces.layers.int.new("col")
    v = [bm.verts.new(p) for p in ((0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (2, 0, -1), (0, 0, -1))]
    bm.faces.new(v[:4])[col] = 1
    bm.faces.new((v[1], v[0], v[5], v[4]))[col] = 4
    quad(0.5, -0.5, 1.0, 0.5, 3)
    assert resolve(bm, col, 1) == 1
    wall = sum(f.calc_area() for f in bm.faces if f[col] == 1)
    assert abs(wall - (4.0 - 0.25)) < 2e-3, wall
    bm.free()
    print("coplanar self-check passed")


if __name__ == "__main__":
    _selftest()
