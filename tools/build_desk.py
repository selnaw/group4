# -*- coding: utf-8 -*-
"""
重建书桌模型（尖角硬边，20 个命名零件），输出 blend + glb。
运行：blender --background --python tools/build_desk.py
"""
import bpy
import os
from itertools import combinations

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT, "models")

MATS = {
    "wood":  ((0.42, 0.24, 0.12, 1.0), 0.55, 0.0),
    "dark":  ((0.10, 0.11, 0.13, 1.0), 0.40, 0.70),
    "steel": ((0.48, 0.52, 0.57, 1.0), 0.30, 0.90),
    "white": ((0.80, 0.79, 0.76, 1.0), 0.60, 0.0),
}


def ensure_material(key):
    name = "MAT_" + key
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    color, rough, metal = MATS[key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = None
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bsdf = n
            break
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
    mat.diffuse_color = color
    return mat


def add_box(name, center, size, mat_key="wood"):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    ob.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(ensure_material(mat_key))
    return ob


def check_box_faces(parts):
    """检查书桌的轴对齐盒子。同向面不能重叠，反向面允许贴合。"""
    eps = 1e-6
    bounds = {
        ob.name: [(c - d / 2, c + d / 2) for c, d in zip(ob.location, ob.dimensions)]
        for ob in parts
    }
    for a, b in combinations(bounds, 2):
        axes = list(zip(bounds[a], bounds[b]))
        overlap = [min(u[1], v[1]) - max(u[0], v[0]) for u, v in axes]
        for i, (u, v) in enumerate(axes):
            if min(overlap[j] for j in range(3) if j != i) <= eps:
                continue
            if any(abs(u[k] - v[k]) <= eps for k in (0, 1)):
                raise ValueError(f"共面重叠 {a} / {b}，轴 {'XYZ'[i]}")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = []

    # 桌面与压边
    desk_z, desk_thickness = 0.740, 0.045
    parts.append(add_box("DeskTop", (0.0, 0.0, desk_z), (1.20, 0.60, desk_thickness), "wood"))
    parts.append(add_box("DeskEdge", (0.0, 0.0, 0.706), (1.21, 0.61, 0.016), "wood"))

    # 四条腿
    lx, ly, leg_width = 0.56, 0.26, 0.05
    for tag, sx, sy in (("FR", 1, 1), ("FL", -1, 1), ("BR", 1, -1), ("BL", -1, -1)):
        parts.append(add_box("Leg_" + tag, (lx * sx, ly * sy, 0.360),
                             (leg_width, leg_width, 0.72), "dark"))

    # 横撑止于腿内侧，移走桌腿后两个横撑的端部也不会重叠。
    span_x, span_y = 2 * lx - leg_width, 2 * ly - leg_width
    parts.append(add_box("Rail_Front", (0.0, ly, 0.260), (span_x, 0.03, 0.03), "wood"))
    parts.append(add_box("Rail_Back", (0.0, -ly, 0.260), (span_x, 0.03, 0.03), "wood"))
    parts.append(add_box("Rail_Left", (-lx, 0.0, 0.260), (0.03, span_y, 0.03), "wood"))
    parts.append(add_box("Rail_Right", (lx, 0.0, 0.260), (0.03, span_y, 0.03), "wood"))

    # 盒体从后板内侧延伸至原前沿，避免底面和侧面出现 13 mm 重合带。
    back_y, thickness = -0.272, 0.020
    back_inner = back_y + thickness / 2
    drawer_end = 0.275
    parts.append(add_box("Drawer_Box", (0.24, (back_inner + drawer_end) / 2, 0.645),
                         (0.46, drawer_end - back_inner, 0.145), "wood"))
    parts.append(add_box("Drawer_Back", (0.24, back_y, 0.645), (0.46, thickness, 0.145), "wood"))
    parts.append(add_box("Drawer_Front", (0.24, 0.290, 0.645), (0.48, 0.022, 0.150), "white"))
    parts.append(add_box("Drawer_Handle", (0.24, 0.313, 0.660), (0.16, 0.024, 0.024), "steel"))

    # 桌面上方的小书架，窄一点、靠后
    sx0, sy0 = -0.14, -0.15
    # 立板限于桌面上表面与顶板底面之间，侧板和中隔板止于背板内侧。
    board_z, depth = 0.980, 0.26
    bottom, top = desk_z + desk_thickness / 2, board_z - thickness / 2
    mid_z, height = (bottom + top) / 2, top - bottom
    front = sy0 + depth / 2
    parts.append(add_box("Shelf_Board", (sx0, sy0, board_z), (0.62, depth, thickness), "wood"))
    for name, x in (("Shelf_Side_L", -0.44), ("Shelf_Side_R", 0.16), ("Shelf_Mid", sx0)):
        parts.append(add_box(name, (x, (back_inner + front) / 2, mid_z),
                             (thickness, front - back_inner, height), "wood"))
    parts.append(add_box("Shelf_Back", (sx0, back_y, mid_z), (0.62, thickness, height), "wood"))

    # 抽屉面板上的小铭牌
    parts.append(add_box("Label_01", (0.24, 0.302, 0.682), (0.12, 0.010, 0.026), "steel"))

    bpy.context.view_layer.update()
    check_box_faces(parts)
    print("DESK_PARTS:", len(parts))
    for p in parts:
        print("  PART |", p.name, "| dims:", tuple(round(v, 3) for v in p.dimensions))

    blend_path = os.path.join(OUT_DIR, "desk_complex.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    glb_path = os.path.join(OUT_DIR, "desk_complex.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=False,
        export_apply=True,
        export_yup=True,
    )
    print("SAVED_BLEND:", blend_path)
    print("SAVED_GLB:", glb_path, os.path.getsize(glb_path), "bytes")


main()
