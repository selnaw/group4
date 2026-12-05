# -*- coding: utf-8 -*-
"""渲染 desk_complex.blend 的预览图，并验证 desk_complex.glb 里的节点名称。"""
import bpy
import os
import math
from mathutils import Vector

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(PROJECT, "models")
BLEND = os.path.join(MODELS, "desk_complex.blend")
GLB = os.path.join(MODELS, "desk_complex.glb")
OUT_PNG = os.path.join(MODELS, "desk_preview.png")

bpy.ops.wm.open_mainfile(filepath=BLEND)

# 相机
cam_data = bpy.data.cameras.new("PreviewCam")
cam = bpy.data.objects.new("PreviewCam", cam_data)
bpy.context.collection.objects.link(cam)
target = Vector((0.0, 0.0, 0.48))
cam.location = Vector((1.95, 2.25, 1.20))
direction = target - cam.location
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
cam_data.lens = 50
bpy.context.scene.camera = cam

# 灯光（避免过曝）
sun_data = bpy.data.lights.new("Sun", type='SUN')
sun_data.energy = 2.2
sun = bpy.data.objects.new("Sun", sun_data)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(55), math.radians(0), math.radians(-125))

area_data = bpy.data.lights.new("Fill", type='AREA')
area_data.energy = 120
area_data.size = 5
fill = bpy.data.objects.new("Fill", area_data)
bpy.context.collection.objects.link(fill)
fill.location = (1.2, 2.6, 1.6)
direction_f = target - fill.location
fill.rotation_euler = direction_f.to_track_quat('-Z', 'Y').to_euler()

# 世界背景
world = bpy.data.worlds.new("W")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.92, 0.91, 0.89, 1.0)
    bg.inputs[1].default_value = 1.0

# 地面
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
floor = bpy.context.active_object
floor.name = "PreviewFloor"
mat = bpy.data.materials.new("FloorMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.85, 0.84, 0.82, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
floor.data.materials.append(mat)

# 渲染设置
scene = bpy.context.scene
engine_used = None
for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
    try:
        scene.render.engine = engine
        if scene.render.engine == engine:
            engine_used = engine
            break
    except Exception:
        continue
print("ENGINE_USED:", engine_used, "| ACTUAL:", scene.render.engine)

# 色彩管理，避免 AgX 让木色褪成灰白
try:
    scene.view_settings.view_transform = 'Standard'
except Exception:
    pass

scene.render.resolution_x = 1100
scene.render.resolution_y = 800
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED:", OUT_PNG, os.path.exists(OUT_PNG))

# 验证 GLB 节点名
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
names = []
for o in bpy.data.objects:
    if o.type == 'MESH':
        names.append(o.name)
print("GLB_NODE_COUNT:", len(names))
print("GLB_NODE_NAMES:", sorted(names))
