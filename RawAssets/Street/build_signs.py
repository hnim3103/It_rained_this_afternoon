"""Renders the Vietnamese shop-sign atlas and builds one sign-board mesh per name.

Run headless from the repository root:
    "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup \
        --python RawAssets/Street/build_signs.py

Writes Assets/Art/Textures/SignAtlas.png (1024 x 1024, 2 columns x 8 rows of 512 x 128 cells, row 0 at the top) and
Assets/Art/Models/Street/Signs/<Name>.fbx. Each board is 4 m x 1 m, pivot at the bottom centre of its back, facing
Unity +Z. Two material slots, in this order: 0 "Palette" (dark bevelled frame, palette-swatch UVs), 1 "SignAtlas" (the
face, UVs on its atlas cell); frame faces come first in the mesh too. A cell covers the whole 4 x 1 board, so the
frame hides its outer rim. Text uses Arial Bold, which carries every Vietnamese diacritic (Blender's own font does not);
where Arial is missing (Linux), Liberation Sans Bold, which has Arial's metrics and the same diacritics.
"""
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FBX_DIR = os.path.join(ROOT, "Assets", "Art", "Models", "Street", "Signs")
ATLAS = os.path.join(ROOT, "Assets", "Art", "Textures", "SignAtlas.png")
FONTS = ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
ROWS = 8                       # atlas rows of two cells
BLACK = 23                     # palette swatch for the frame (Docs/art_direction.md §4)
W, H, FRAME = 4.0, 1.0, 0.09   # board size and frame width, metres

# (mesh name, shop name, small line, board hex, text hex, column, row)
SIGNS = [
    ("SignPhoHaNoi", "PHỞ HÀ NỘI", "Phở bò - Phở gà  •  ĐT: 0909 123 456", "D1392B", "FFFFFF", 0, 0),
    ("SignNhaThuoc", "NHÀ THUỐC TÂY", "Mở cửa 24/24  •  ĐT: 0283 845 678", "2E9E5B", "FFFFFF", 1, 0),
    ("SignTapHoa", "TẠP HÓA CÔ BA", "Bia - Nước ngọt - Gạo  •  ĐT: 0912 345 678", "2F6DB5", "FFFFFF", 0, 1),
    ("SignCaPheVot", "CÀ PHÊ VỢT", "Cà phê sữa đá  •  ĐT: 0938 456 789", "7A5233", "F5D76E", 1, 1),
    ("SignSuaXe", "SỬA XE MÁY", "Vá xe - Thay nhớt  •  ĐT: 0903 111 222", "F2C230", "D1392B", 0, 2),
    ("SignBanhMi", "BÁNH MÌ 24H", "Bánh mì thịt - Ốp la  •  ĐT: 0987 654 321", "E07A2F", "FFFFFF", 1, 2),
    ("SignTiemVang", "TIỆM VÀNG KIM HOA", "Mua bán vàng bạc đá quý  •  ĐT: 0283 999 888", "C42A22", "F7D154", 0, 3),
    ("SignComTam", "CƠM TẤM SÀI GÒN", "Sườn - Bì - Chả  •  ĐT: 0918 777 666", "1E2A44", "FFFFFF", 1, 3),
    # The level streets (Docs/plans/2026-11-12-level-streets.md): theme 2's offices, theme 3's cafés, theme 5's quán ốc.
    ("SignNganHang", "NGÂN HÀNG SÔNG XANH", "Giờ mở cửa 7:30 - 16:30  •  ĐT: 1900 6868", "D1392B", "FFFFFF", 0, 4),
    ("SignDienThoai", "ĐIỆN THOẠI MINH KHANG", "Điện thoại - Laptop - Phụ kiện  •  ĐT: 0909 868 686", "F2C230", "1C1C1E",
     1, 4),
    ("SignNhaThuocAnTam", "NHÀ THUỐC AN TÂM", "Chuỗi nhà thuốc  •  ĐT: 1800 6999", "2F6DB5", "FFFFFF", 0, 5),
    ("SignBaoHiem", "BẢO HIỂM AN PHÚ", "Văn phòng tầng 2 - 7  •  ĐT: 0283 777 999", "2E9E5B", "FFFFFF", 1, 5),
    ("SignQuanOc", "QUÁN ỐC BÉ BA", "Ốc - Nghêu - Bia lạnh  •  ĐT: 0938 222 333", "1F8A47", "F5D76E", 0, 6),
    ("SignCaPheMoc", "CÀ PHÊ MỘC", "Cà phê - Trà - Bánh ngọt  •  ĐT: 0907 456 123", "2F5B2A", "F5D76E", 1, 6),
    ("SignTraSen", "TRÀ SEN", "Trà sen - Trà đào - Bánh  •  ĐT: 0918 345 678", "E8DCC4", "2F5B2A", 0, 7),
    ("SignThoiTrang", "THỜI TRANG LINH", "Đầm - Áo - Phụ kiện  •  ĐT: 0903 678 912", "E4A9A0", "1E2A44", 1, 7),
]


def linear(hex_colour):
    """sRGB hex to the linear RGBA Blender stores (the Standard view transform converts it back on output)."""
    out = []
    for i in (0, 2, 4):
        c = int(hex_colour[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def material(name, hex_colour):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = linear(hex_colour)
    return mat


# ---------------------------------------------------------------------------------------------------------- atlas

def rect(name, x0, y0, x1, y1, z, mat):
    """Flat rectangle in the atlas plane (Blender XY, camera looks down -Z)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def text(name, body, cx, cy, size, max_w, mat, font):
    """Bold text centred at (cx, cy), shrunk to max_w wide when it would be wider."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = font
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    obj = bpy.data.objects.new(name, cu)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.update()
    if obj.dimensions.x > max_w:
        obj.scale.x = max_w / obj.dimensions.x
    obj.location = (cx, cy, 0.02)
    return obj


def render_atlas():
    font = bpy.data.fonts.load(next(f for f in FONTS if os.path.exists(f)))
    for name, title, small, board, ink, col, row in SIGNS:
        x0, y1 = col * W, (ROWS - row) * H           # cell = whole 4 x 1 board; atlas spans 8 x ROWS units
        cx, cy = x0 + W / 2, y1 - H / 2
        bmat, imat = material("b" + board, board), material("t" + ink, ink)
        rect(name + "_board", x0, y1 - H, x0 + W, y1, 0.0, bmat)
        # thin inner rule in the text colour, inside the part the frame leaves visible
        m, t = FRAME + 0.06, 0.025
        for a, b, c, d in ((x0 + m, y1 - m - t, x0 + W - m, y1 - m), (x0 + m, y1 - H + m, x0 + W - m, y1 - H + m + t),
                           (x0 + m, y1 - H + m, x0 + m + t, y1 - m), (x0 + W - m - t, y1 - H + m, x0 + W - m, y1 - m)):
            rect(name + "_rule", a, b, c, d, 0.01, imat)
        left = cx
        if name == "SignNhaThuoc":                   # green cross on a white square, left of the name
            gx, gy, s = x0 + 0.5, cy, 0.16
            rect(name + "_crossbg", gx - 0.25, gy - 0.25, gx + 0.25, gy + 0.25, 0.01, material("tFFFFFF", "FFFFFF"))
            cross = material("cross", "1F8A47")
            rect(name + "_c1", gx - s * 1.2, gy - s * 0.4, gx + s * 1.2, gy + s * 0.4, 0.02, cross)
            rect(name + "_c2", gx - s * 0.4, gy - s * 1.2, gx + s * 0.4, gy + s * 1.2, 0.02, cross)
            left = cx + 0.35
        max_w = W - 2 * m - 0.2 - (0.7 if left != cx else 0.0)
        text(name + "_title", title, left, cy + 0.1, 0.56, max_w, imat, font)
        text(name + "_small", small, left, cy - 0.245, 0.16, max_w, imat, font)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.render_aa = "32"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.resolution_x, scene.render.resolution_y = 1024, 128 * ROWS
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    cam = bpy.data.objects.new("AtlasCam", bpy.data.cameras.new("AtlasCam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(2 * W, ROWS * H)
    cam.location = (W, ROWS * H / 2, 5.0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = ATLAS
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------------------------------------- meshes

def to_blender(p):
    x, y, z = p
    return (-x, -z, y)


def swatch_uv(index):
    return ((index % 8) + 0.5) / 32.0, 1.0 - ((index // 8) + 0.5) / 32.0


def board(name, col, row, palette, atlas):
    """Picture-frame ring (outer back -> outer front -> chamfer -> inner lip -> recessed face) plus a back plate,
    then the recessed face quad last (material 1)."""
    hw = W / 2
    rings = [(0.0, 0.0), (0.0, 0.11), (0.03, 0.14), (FRAME, 0.14), (FRAME, 0.09)]   # (inset, z)
    bm = bmesh.new()
    loops = []
    for inset, z in rings:
        pts = [(-hw + inset, inset, z), (hw - inset, inset, z), (hw - inset, H - inset, z), (-hw + inset, H - inset, z)]
        loops.append([bm.verts.new(to_blender(p)) for p in pts])
    frame = []
    for a, b in zip(loops, loops[1:]):
        for t in range(4):
            u = (t + 1) % 4
            frame.append(bm.faces.new((a[t], a[u], b[u], b[t])))
    frame.append(bm.faces.new(loops[0][::-1]))                                       # back plate
    face = bm.faces.new(loops[-1])
    # frame faces point away from the board's middle, except the inner lip (faces 12..15), which faces inward
    centre = Vector(to_blender((0.0, H / 2, 0.07)))
    for i, f in enumerate(frame + [face]):
        f.normal_update()
        outward = f.normal.dot(f.calc_center_median() - centre) > 0
        if outward == (12 <= i < 16):
            f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    uv = bm.loops.layers.uv.new("UVMap")
    u0, v1, dv = col * 0.5, 1.0 - row / ROWS, 1.0 / ROWS
    for f in bm.faces:
        f.smooth = False
        if f.normal.y < -0.99 and abs(-f.calc_center_median().y - 0.09) < 1e-4:     # the recessed face
            f.material_index = 1
            for lp in f.loops:
                x, y = -lp.vert.co.x, lp.vert.co.z
                # u runs toward Unity -X: the viewer's right when facing the board, since Unity's import flips X
                lp[uv].uv = (u0 + (hw - x) / W * 0.5, v1 - dv + y / H * dv)
        else:
            f.material_index = 0
            for lp in f.loops:
                lp[uv].uv = swatch_uv(BLACK)
    bm.faces.sort(key=lambda f: f.material_index)   # deterministic: frame first, face last
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(palette)
    me.materials.append(atlas)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def export(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, obj.name + ".fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                             path_mode="STRIP", embed_textures=False)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    render_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(FBX_DIR, exist_ok=True)
    palette, atlas = bpy.data.materials.new("Palette"), bpy.data.materials.new("SignAtlas")
    report = []
    for name, _, _, _, _, col, row in SIGNS:
        obj = board(name, col, row, palette, atlas)
        mats = [p.material_index for p in obj.data.polygons]
        assert mats == sorted(mats) and set(mats) == {0, 1}, name
        assert all(len(p.vertices) == 3 for p in obj.data.polygons)
        export(obj)
        report.append(f"{name}: {len(obj.data.polygons)} tris")
    print("SIGNS " + " | ".join(report))


if __name__ == "__main__":   # build_tube_houses.py imports board() for its previews
    main()
