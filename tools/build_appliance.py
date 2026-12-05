# -*- coding: utf-8 -*-
"""
建圆角家电模型 appliance_complex（7 个命名零件，圆角为主），输出 blend + glb。
运行：blender --background --python tools/build_appliance.py
"""
import bpy
import os

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT, "models")

MATS = {
    "shell": ((0.86, 0.87, 0.88, 1.0), 0.45, 0.0),
    "accent": ((0.20, 0.42, 0.62, 1.0), 0.40, 0.0),
    "steel": ((0.50, 0.53, 0.57, 1.0), 0.28, 0.85),
    "dark": ((0.12, 0.13, 0.15, 1.0), 0.35, 0.65),
    "rubber": ((0.16, 0.17, 0.18, 1.0), 0.80, 0.0),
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


def bevel(ob, width, segments=4):
    """给物体加倒角修改器并应用，圆角段数越多折痕角越小"""
    mod = ob.modifiers.new("Bevel", 'BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = 0.5236  # 30 度
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)


def add_box(name, center, size, mat_key="shell", radius=0.012, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    ob.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if radius > 0:
        bevel(ob, radius, segments)
    ob.data.materials.append(ensure_material(mat_key))
    return ob


def add_cyl(name, center, radius, depth, axis="Z", verts=24, mat_key="shell", chamfer=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    if axis == "X":
        ob.rotation_euler = (0.0, 1.5708, 0.0)
    elif axis == "Y":
        ob.rotation_euler = (1.5708, 0.0, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if chamfer > 0:
        bevel(ob, chamfer, 3)
    ob.data.materials.append(ensure_material(mat_key))
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = []
    cz = 0.030  # 底座上表面高度

    # 机身：竖直圆角箱体
    parts.append(add_box("Body", (0.0, 0.0, cz + 0.115), (0.240, 0.190, 0.230), "shell", 0.022, 5))

    # 分模线：一圈略外扩的薄带，形成 90 度折痕
    parts.append(add_box("Seam_Band", (0.0, 0.0, cz + 0.075), (0.246, 0.196, 0.014), "accent", 0.004, 2))

    # 上盖：薄圆角板，略大于机身
    parts.append(add_box("Lid_01", (0.0, 0.0, cz + 0.238), (0.252, 0.202, 0.020), "shell", 0.009, 4))

    # 顶部旋钮：圆柱加倒角
    parts.append(add_cyl("Knob_01", (0.0, 0.0, cz + 0.258), 0.030, 0.026, "Z", 32, "dark", 0.003))

    # 底座：圆角扁箱
    parts.append(add_box("Base_01", (0.0, 0.0, 0.015), (0.236, 0.186, 0.030), "rubber", 0.010, 3))

    # 侧面把手：竖条圆角
    parts.append(add_box("Handle_Bar", (0.135, 0.0, cz + 0.120), (0.030, 0.040, 0.150), "steel", 0.010, 4))

    # 正面按钮（朝 +Y，正面可见）
    parts.append(add_box("Button_01", (0.0, 0.098, cz + 0.160), (0.052, 0.014, 0.028), "accent", 0.006, 4))

    print("APPLIANCE_PARTS:", len(parts))
    for p in parts:
        print("  PART |", p.name, "| dims:", tuple(round(v, 3) for v in p.dimensions))

    blend_path = os.path.join(OUT_DIR, "appliance_complex.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    glb_path = os.path.join(OUT_DIR, "appliance_complex.glb")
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
