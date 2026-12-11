"""Takes the z-fighting out of a builder's bmesh before it is triangulated.

Where two faces of different colours lie in one plane, face the same way and overlap, the overlap is cut out of the
larger face, so the smaller one (the detail laid on it: a band's end, a pane, a stripe) is the only surface left there.
The cut runs exactly along the smaller face's edge, and every point on that seam ends up a vertex of both faces at
bit-identical coordinates (no T-junctions): the GPU rasterises a shared edge watertight, so the seam can neither flicker
nor open. A rim of constant width cannot do both (2026-11-24): to stay shut it must cover float32 rounding 2 km down
the longest level (2 ulp = 0.24 mm) plus the rasteriser's 1/256 px snap, 0.24 mm + d / 240 000, so 0.5 mm only holds
to 61 m; yet 0.24 mm already flickers 0.56 px wide seen head-on from the cutscenes' 0.5 m facade gap at 50°.
Faces of one colour are left alone: they look the same whichever wins.

The builders call resolve(bm, col, up, eye, unseen) with their per-face colour layer and the index of their up axis at
that point (1: still in Unity's Y-up coordinates, 2: already in Blender's Z-up ones), just before they triangulate.
Faces no game camera sees are left as they are: eye is the cameras' height range in the mesh's own frame (eye() turns
where the mesh stands into it; None for parts posed at run time), so a top above it or a bottom under it is never seen;
unseen(face) adds more (backs(): the faces turned into a house or set).
Self-check: blender --background --factory-startup --python RawAssets/coplanar.py
"""
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

# Coplanar: 26 float32 ulps of a 16 m coordinate (the builders' doubled faces are exact up to rounding), and the gap
# cutting two faces this far apart leaves stays under 0.19 px at the finest footprint any camera gets (0.27 mm/px).
TOL = 5e-5
# Half a pixel at that finest footprint: the two-shot's 32° lens at the 0.5 m facade gap, 1080 rows (0.27 mm)² / 2.
MIN_AREA = 3.5e-8
# Every camera's height above the road (y 0), from the game's data (2026-11-24):
#   rider's eye   CameraTuning _eyeHeight 1.42 ± _shakeOffset 0.06                            1.36-1.48
#   side mirrors  Main.unity MirrorCamera, 1.3 up on the bike                                  1.30
#   menu          MenuSceneBuilder camera, 1.28 up                                             1.28
#   arrival       the waiter's feet (set on the 0.15 sidewalk, cast y 0-0.3) + _arrivalFrom.y 0.7,
#                 pushed in toward a subject above it, so only upward                          0.85-1.19
#   close-up      Minh's feet (road 0 to sidewalk 0.15) + CutsceneDirector _headHeight 1.5     1.50-1.65
#   two-shot      Minh's feet (0-0.15) + _twoShotFrom.y 1.6                                    1.60-1.75
CAM_LOW, CAM_HIGH = 0.85, 1.75
# No camera comes nearer the facade line than this: CameraTuning _facadeGap 0.5 (close-ups and two-shots are pushed out
# of the set's front to it); the rider stays 3.74 m off (lane 4.26, facade 8), the arrival 3.9, the menu 6.21.
FACADE_GAP = 0.5


def eye(lo, hi=None):
    """The cameras' height range in the frame of a mesh whose origin stands from lo to hi metres above the road."""
    return CAM_LOW - (lo if hi is None else hi), CAM_HIGH - lo


def backs(axis=1, gap=FACADE_GAP):
    """unseen() for a house or set whose facade is the plane axis = 0 with its inside toward +axis: a face turned inward
    is back-facing (culled) for every camera, all at least gap in front, unless it stands farther out than that."""
    return lambda f: f.normal[axis] > 0.99 and f.verts[0].co[axis] > -gap


def resolve(bm, col, up, eye=(CAM_LOW, CAM_HIGH), unseen=None):
    """Cuts every doubled, differently coloured area out of the larger face; returns how many cuts it made."""
    size = bm.faces.layers.float.new("coplanar_size")   # each face's area before any cut: its pieces keep it
    uid = bm.faces.layers.int.new("coplanar_uid")       # pairs once found apart stay apart: faces only shrink
    for k, f in enumerate(bm.faces):
        f[size], f[uid] = f.calc_area(), k
    state = {"next": len(bm.faces), "seen": set(), "touched": set()}
    # the builder's own normals, stale after a rotate: triangulate splits n-gons by them, so uncut faces get them back
    normals = [(f, f.normal.copy()) for f in bm.faces]
    cuts = 0

    def hidden(f):
        if eye is not None:
            n, h = f.normal[up], f.calc_center_median()[up]
            if (n > 0.99 and h > eye[1]) or (n < -0.99 and h < eye[0]):
                return True
        return unseen is not None and unseen(f)

    state["hidden"] = hidden
    while _one_cut(bm, col, size, uid, state):
        cuts += 1
        assert cuts < 20000, "coplanar: the cuts do not settle"
    touched = [f for f in bm.faces if f[uid] in state["touched"]]
    _weld(bm, touched)
    bent = [f for f in touched if f.is_valid and _bend(f) > 1e-3]
    assert not bent, f"coplanar: {len(bent)} cut faces bent out of their plane, e.g. {[tuple(p.co) for p in bent[0].verts]}"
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
                    state["touched"].add(small[uid])
                    for piece in _cut(bm, big, small, uid):   # new faces: test them afresh
                        piece[uid] = state["next"]
                        state["touched"].add(state["next"])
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
    """Whether the two share an area, not just the seam a cut leaves along the smaller face's edge."""
    u, v = _basis(small.normal)
    a, b = _flat(big, u, v), _flat(small, u, v)
    for ta in _triangles(a):
        for tb in _triangles(b):
            piece = _clip(ta, tb)
            if len(piece) < 3 or abs(_area(piece)) < MIN_AREA:
                continue
            centre = (sum(x for x, _ in piece) / len(piece), sum(y for _, y in piece) / len(piece))
            if _edge_distance(centre, b) > TOL:   # a rounding sliver along the seam is no overlap
                return True
    return False


def _interior(face, u, v):
    """A point surely inside the face (its largest triangle's centre), in the (u, v) plane."""
    tris = _triangles(_flat(face, u, v))
    if not tris:
        return None   # a sliver with no area: nothing to keep or cut
    tri = max(tris, key=lambda t: abs(_area(t)))
    return sum(x for x, _ in tri) / 3.0, sum(y for _, y in tri) / 3.0


def _cut(bm, big, small, uid):
    """Cuts small's footprint out of big along small's own edges; returns what is left of big, merged into few faces.
    big stays welded to its neighbours, so the cuts split the edges they share for both."""
    n = small.normal.copy()
    u, v = _basis(n)
    poly = _flat(small, u, v)
    outline = _flat(big, u, v)
    if all(_inside(q, outline) and _edge_distance(q, outline) > TOL for q in poly) \
            and not any(_inside(q, poly) for q in outline):
        return _hole(bm, big, [p.co.copy() for p in small.verts])
    mine = big[uid]   # big's pieces inherit its uid; a neighbour whose shared edge a cut splits does not
    lo = (min(x for x, _ in poly) - 0.01, min(y for _, y in poly) - 0.01)
    hi = (max(x for x, _ in poly) + 0.01, max(y for _, y in poly) + 0.01)
    pieces = [big]
    for loop in small.loops:   # loops wind counter-clockwise round the normal: inside is on the left of each edge
        a, b = loop.vert.co.copy(), loop.link_loop_next.vert.co.copy()
        inward = n.cross(b - a)
        if inward.length < 1e-9:
            continue
        near = [f for f in pieces if _near(f, u, v, lo, hi)]
        if near:
            rest = [f for f in pieces if f not in set(near)]
            geom = near + list({e for f in near for e in f.edges}) + list({p for f in near for p in f.verts})
            res = bmesh.ops.bisect_plane(bm, geom=geom, dist=TOL, plane_co=a, plane_no=inward.normalized())
            pieces = rest + [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace) and g[uid] == mine]
    keep, gone = [], []
    for f in pieces:
        p = _interior(f, u, v)
        (gone if p is not None and _inside(p, poly) and _edge_distance(p, poly) > TOL else keep).append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    # merge the pieces back across the cut lines, and drop the points the cuts left on straight edges
    kept = set(keep)
    inner = [e for e in {e for f in keep for e in f.edges} if len(e.link_faces) == 2 and all(x in kept for x in e.link_faces)]
    verts = {p for f in keep for p in f.verts}
    bmesh.ops.dissolve_edges(bm, edges=inner, use_verts=False)   # one plane, one colour: merge them all
    # only points on a straight edge go: use_verts would also drop a notch's corner (two edges, but not in line); the
    # two edges join for big and the neighbour alike (vert_dissolve would merge the two faces)
    for p in verts:
        if p.is_valid and len(p.link_edges) == 2:
            a, b = (e.other_vert(p).co - p.co for e in p.link_edges)
            if a.length > 1e-9 and b.length > 1e-9 and a.normalized().dot(b.normalized()) < -0.99999:
                bmesh.utils.vert_collapse_edge(p, p.link_edges[0])
    return list({f for p in verts if p.is_valid for f in p.link_faces if f[uid] == mine})


def _hole(bm, big, ring):
    """big rebuilt round a hole the shape of ring (small's own corners): the fewest triangles a face with a hole has."""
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


def _bend(face):
    """How far the face's farthest point is off its (Newell) plane."""
    pts = [p.co for p in face.verts]
    n = Vector()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.length < 1e-12:
        return 0.0
    n.normalize()
    c = sum(pts, Vector()) / len(pts)
    return max(abs((p - c).dot(n)) for p in pts)


CELL = 0.5   # m: the weld's lookup grid


def _cells(co):
    return int(co.x // CELL), int(co.y // CELL), int(co.z // CELL)


def _weld(bm, faces):
    """Where the cut faces meet, makes each point a vertex of every face whose edge it lies on, at the same coordinates:
    points nearer than TOL take one point's coordinates, and a point inside another face's edge splits that edge."""
    bm.verts.index_update()   # a fixed order, so a rebuild writes the same mesh
    verts = sorted({p for f in faces for p in f.verts}, key=lambda p: p.index)
    grid = {}
    for p in verts:
        grid.setdefault(_cells(p.co), []).append(p)

    def around(co):
        x, y, z = _cells(co)
        return [q for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) for q in grid.get((x + i, y + j, z + k), ())]

    moved = set()
    for p in verts:   # one coordinate per point (bisect's corners sit a rounding off the small face's own)
        if p not in moved:
            for q in around(p.co):
                if q is not p and q not in moved and (q.co - p.co).length < TOL:
                    q.co = p.co.copy()
                    moved.add(q)
    while True:
        splits = {}
        bm.edges.index_update()
        for e in sorted({e for f in faces if f.is_valid for e in f.edges}, key=lambda e: e.index):
            a, b = e.verts
            d = b.co - a.co
            length = d.length
            if length < 2 * TOL:
                continue
            near = set()
            for s in range(int(length / (CELL / 2)) + 2):
                near.update(around(a.co + d * min(1.0, s * (CELL / 2) / length)))
            linked = set(e.link_faces)
            for q in near:
                if q is a or q is b or not q.is_valid or linked & set(q.link_faces):
                    continue
                t = (q.co - a.co).dot(d) / (length * length)
                if TOL / length < t < 1 - TOL / length and (a.co + d * t - q.co).length < TOL:
                    if e not in splits or t < splits[e][0]:
                        splits[e] = (t, q)
        if not splits:
            return
        for e, (t, q) in splits.items():   # the nearest point on each edge; the rest wait for the next pass
            _, new = bmesh.utils.edge_split(e, e.verts[0], t)
            new.co = q.co.copy()
            grid.setdefault(_cells(new.co), []).append(new)


def _seams(bm):
    """(points within TOL of another point but not on it, points strictly inside an edge of a face they are not on)."""
    verts = list(bm.verts)
    loose = sum(1 for i, p in enumerate(verts) for q in verts[i + 1:] if 0 < (p.co - q.co).length < TOL)
    tees = 0
    for e in bm.edges:
        a, b = e.verts
        d = b.co - a.co
        for q in verts:
            if q in (a, b) or set(q.link_faces) & set(e.link_faces):
                continue
            t = (q.co - a.co).dot(d) / d.length_squared
            if TOL / d.length < t < 1 - TOL / d.length and (a.co + d * t - q.co).length < TOL:
                tees += 1
    return loose, tees


def _selftest():
    """A 2 x 2 wall with a 1 x 1 pane flush on it, and a 1 x 1 band end flush with the wall's edge: both overlaps go,
    the pane and band stay whole, and every seam is shared point for point."""
    bm = bmesh.new()
    col = bm.faces.layers.int.new("col")

    def quad(x0, y0, x1, y1, c):
        f = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
        f[col] = c
        return f

    quad(0, 0, 2, 2, 1)
    quad(0.5, 0.5, 1.5, 1.5, 2)    # inside the wall
    quad(1.5, 1.5, 2.5, 2.5, 3)    # over its corner, half outside
    quad(0.05, 0.6, 0.25, 0.8, 1).normal = (0.0, 0.0, 0.0)    # the wall's own colour: left alone, its stale normal too
    assert resolve(bm, col, 1) >= 2   # the band cuts each of the wall's faces under it
    assert [f.normal.length for f in bm.faces if abs(f.calc_area() - 0.04) < 1e-6] == [0.0]   # (layers renew refs)
    area = {c: sum(f.calc_area() for f in bm.faces if f[col] == c) for c in (1, 2, 3)}
    assert abs(area[1] - (4.0 - 1.0 - 0.25 + 0.04)) < 1e-6, area
    assert abs(area[2] - 1.0) < 1e-9 and abs(area[3] - 1.0) < 1e-9, area
    assert _seams(bm) == (0, 0), _seams(bm)
    assert resolve(bm, col, 1) == 0   # nothing left to cut
    bm.free()

    # the wall welded to a face round its edge, a band end over that edge: the notch stays cut, the edge they share is
    # split for both, and the band takes the points where the notch meets its sides
    bm = bmesh.new()
    col = bm.faces.layers.int.new("col")
    v = [bm.verts.new(p) for p in ((0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (2, 0, -1), (0, 0, -1), (2, 2, -1))]
    bm.faces.new(v[:4])[col] = 1
    bm.faces.new((v[1], v[0], v[5], v[4]))[col] = 4
    bm.faces.new((v[2], v[1], v[4], v[6]))[col] = 5   # a side the band's top line crosses the shared edge of
    quad(0.5, -0.5, 1.0, 0.5, 3)
    assert resolve(bm, col, 1) == 1
    wall = sum(f.calc_area() for f in bm.faces if f[col] == 1)
    assert abs(wall - (4.0 - 0.25)) < 1e-6, wall
    assert _seams(bm) == (0, 0), _seams(bm)
    assert [len(f.verts) for f in bm.faces if f[col] == 3] == [6]   # its two sides split where the wall's edge crosses
    assert [len(f.verts) for f in bm.faces if f[col] == 5] == [4]   # the cut's point on their shared edge is gone again
    assert all(abs(p.co.z) < 1e-9 for f in bm.faces if f[col] == 1 for p in f.verts)   # the wall merged with no side
    bm.free()

    # eye and backs: a top above every camera and a face turned into the house are never cut
    bm = bmesh.new()
    col = bm.faces.layers.int.new("col")
    for z, c in ((3.0, 1), (3.0, 2)):
        f = bm.faces.new([bm.verts.new(p) for p in ((0, 0, z), (1, 0, z), (1, 1, z), (0, 1, z))])
        f[col] = c
    assert resolve(bm, col, 2, eye(0.15)) == 0 and resolve(bm, col, 2, None) == 1
    bm.free()
    assert backs()(type("F", (), {"normal": Vector((0, 1, 0)), "verts": [type("V", (), {"co": Vector((0, -0.4, 0))})]})())
    assert not backs()(type("F", (), {"normal": Vector((0, 1, 0)), "verts": [type("V", (), {"co": Vector((0, -0.6, 0))})]})())
    print("coplanar self-check passed")


if __name__ == "__main__":
    _selftest()
