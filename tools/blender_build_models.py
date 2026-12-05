# -*- coding: utf-8 -*-
"""
在 Blender 内部运行的脚本，一键生成两个演示模型并导出 GLB。

用法：
1. 打开 Blender，切到顶部 Scripting 页签
2. 点 Open 打开本文件，或者把内容整体粘贴到文本编辑器里
3. 按 Alt+P（或点 Run Script 按钮）运行
4. 运行后 models 目录下会出现 furniture.glb 和 appliance.glb

坐标系说明：Blender 是 Z 轴向上，脚本按 Z 轴建立高度，导出时勾选 +Y Up 自动转换为网页的 Y 轴向上。
"""

import bpy
import math
import os

OUT_DIR = r"C:\Users\wyx04\Doubao\chats\2026-11-24\new-chat\models"


def clean_scene():
    """清空场景中所有物体，避免旧模型混进导出结果。"""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.materials):
        for block in list(collection):
            if block.users == 0:
                collection.remove(block)


def add_box(name, location, size):
    """添加一个长方体零件。size 依次为 X 长、Y 宽、Z 高。"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    return obj


def add_sphere(name, location, radius_scale, segments=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=1, segments=segments, ring_count=rings, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = radius_scale
    return obj


def add_cylinder(name, location, radius, depth, rotation=(0, 0, 0), vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth, vertices=vertices, location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


def build_furniture():
    """尖角家具，共 8 个独立零件，适合测试硬边轮廓。"""
    clean_scene()
    add_box("TableTop", (0.0, 0.0, 0.72), (0.90, 0.55, 0.05))
    add_box("Leg_FR", (0.40, 0.22, 0.36), (0.06, 0.06, 0.72))
    add_box("Leg_FL", (-0.40, 0.22, 0.36), (0.06, 0.06, 0.72))
    add_box("Leg_BR", (0.40, -0.22, 0.36), (0.06, 0.06, 0.72))
    add_box("Leg_BL", (-0.40, -0.22, 0.36), (0.06, 0.06, 0.72))
    add_box("Bracket_01", (0.0, -0.22, 0.25), (0.80, 0.04, 0.04))
    add_box("Bracket_02", (0.0, 0.22, 0.25), (0.80, 0.04, 0.04))
    add_box("Label_01", (0.30, 0.24, 0.755), (0.12, 0.08, 0.02))


def build_appliance():
    """圆角家电，共 4 个独立零件，机身加倒角修改器，适合测试平滑面。"""
    clean_scene()
    body = add_sphere("Body", (0.0, 0.0, 0.22), (0.30, 0.30, 0.22))
    bevel = body.modifiers.new(name="Bevel", type="BEVEL")
    bevel.width = 0.02
    bevel.segments = 2

    add_sphere("Lid_01", (0.0, 0.0, 0.445), (0.10, 0.10, 0.07), segments=24, rings=14)
    add_cylinder(
        "Knob_01", (0.295, 0.0, 0.22), 0.07, 0.06, rotation=(0, math.pi / 2, 0), vertices=24
    )
    add_cylinder("Base_01", (0.0, 0.0, 0.02), 0.26, 0.04, vertices=32)


def export_glb(filepath):
    """只导出所有网格物体，并应用修改器。"""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
    )
    print("exported:", filepath)


if __name__ == "__main__":
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)

    build_furniture()
    export_glb(os.path.join(OUT_DIR, "furniture.glb"))

    build_appliance()
    export_glb(os.path.join(OUT_DIR, "appliance.glb"))

    print("done. 共导出 2 个 GLB 文件到", OUT_DIR)
