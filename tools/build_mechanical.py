# -*- coding: utf-8 -*-
"""
建机械装配体 mechanical_complex（9 个命名零件，尖角为主、遮挡复杂），输出 blend + glb。
运行：blender --background --python tools/build_mechanical.py
"""
import bpy
import os

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT, "models")

MATS = {
    "steel": ((0.52, 0.55, 0.59, 1.0), 0.30, 0.90),
    "dark": ((0.14, 0.15, 0.17, 1.0), 0.38, 0.70),
    "brass": ((0.62, 0.46, 0.20, 1.0), 0.35, 0.80),
    "plate": ((0.36, 0.40, 0.44, 1.0), 0.45, 0.60),
    "orange": ((0.72, 0.34, 0.12, 1.0), 0.45, 0.20),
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


def add_box(name, center, size, mat_key="plate", rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    ob.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(ensure_material(mat_key))
    return ob


def add_cyl(name, center, radius, depth, axis="Z", verts=24, mat_key="steel"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    if axis == "X":
        ob.rotation_euler = (0.0, 1.5708, 0.0)
    elif axis == "Y":
        ob.rotation_euler = (1.5708, 0.0, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    ob.data.materials.append(ensure_material(mat_key))
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = []

    # 底板上表面 z = 0.02
    parts.append(add_box("Base_Plate", (0.0, 0.0, 0.010), (0.300, 0.220, 0.020), "dark"))

    # 左右两块侧板，夹住内部齿轮（遮挡来源）
    parts.append(add_box("Side_Plate_L", (-0.140, 0.0, 0.110), (0.020, 0.200, 0.180), "plate"))
    parts.append(add_box("Side_Plate_R", (0.140, 0.0, 0.110), (0.020, 0.200, 0.180), "plate"))

    # 左端比侧板外表面 x = -0.150 m 伸出 2 mm，消除共面条纹。右端仍在端盖内。
    left, right = -0.152, 0.150
    parts.append(add_cyl("Shaft_Main", ((left + right) / 2, 0.0, 0.110),
                         0.014, right - left, "X", 20, "steel"))

    # 大齿轮：16 边形近似齿形，位于左侧内部
    parts.append(add_cyl("Gear_Large", (-0.045, 0.0, 0.110), 0.072, 0.028, "X", 16, "brass"))
    # 小齿轮：10 边形，与大齿轮啮合，位置偏上偏右
    parts.append(add_cyl("Gear_Small", (0.050, 0.0, 0.158), 0.038, 0.028, "X", 10, "steel"))

    # 右侧外伸的支撑臂：从右侧板外侧水平伸出，末端带竖柱
    parts.append(add_box("Bracket_Arm", (0.205, 0.0, 0.110), (0.110, 0.044, 0.020), "orange"))
    parts.append(add_box("Arm_Post", (0.250, 0.0, 0.055), (0.022, 0.044, 0.090), "orange"))

    # 主轴右端的轴承端盖，贴在右侧板外表面
    parts.append(add_cyl("End_Cap", (0.152, 0.0, 0.110), 0.036, 0.022, "X", 24, "dark"))

    print("MECHANICAL_PARTS:", len(parts))
    for p in parts:
        print("  PART |", p.name, "| dims:", tuple(round(v, 3) for v in p.dimensions))

    blend_path = os.path.join(OUT_DIR, "mechanical_complex.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    glb_path = os.path.join(OUT_DIR, "mechanical_complex.glb")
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
