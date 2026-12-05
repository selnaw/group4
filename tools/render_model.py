# -*- coding: utf-8 -*-
"""
通用预览渲染 + GLB 节点名校验。
用法：blender --background --python tools/render_model.py -- <blend> <glb> <png>
"""
import bpy
import sys
import os
import math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
BLEND, GLB, OUT_PNG = argv[0], argv[1], argv[2]

bpy.ops.wm.open_mainfile(filepath=BLEND)

# 自动取场景包围盒
lo = Vector((1e9, 1e9, 1e9))
hi = Vector((-1e9, -1e9, -1e9))
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    for corner in ob.bound_box:
        p = ob.matrix_world @ Vector(corner)
        lo = Vector((min(lo[i], p[i]) for i in range(3)))
        hi = Vector((max(hi[i], p[i]) for i in range(3)))
center = (lo + hi) / 2.0
size = hi - lo
maxdim = max(size.x, size.y, size.z) or 1.0
print("BBOX_CENTER:", tuple(round(v, 3) for v in center), "MAXDIM:", round(maxdim, 3))

cam_data = bpy.data.cameras.new("PreviewCam")
cam = bpy.data.objects.new("PreviewCam", cam_data)
bpy.context.collection.objects.link(cam)
direction = Vector((0.78, 0.86, 0.46)).normalized()
cam.location = center + direction * (maxdim * 2.9)
look = center - cam.location
cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
cam_data.lens = 55
bpy.context.scene.camera = cam

sun_data = bpy.data.lights.new("Sun", type='SUN')
sun_data.energy = 2.4
sun = bpy.data.objects.new("Sun", sun_data)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(52), math.radians(0), math.radians(-120))

area_data = bpy.data.lights.new("Fill", type='AREA')
area_data.energy = 160
area_data.size = 6
fill = bpy.data.objects.new("Fill", area_data)
bpy.context.collection.objects.link(fill)
fill.location = center + Vector((1.2, 2.4, 1.8))
d = center - fill.location
fill.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

world = bpy.data.worlds.new("W")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.92, 0.91, 0.89, 1.0)
    bg.inputs[1].default_value = 1.0

bpy.ops.mesh.primitive_plane_add(size=maxdim * 14, location=(center.x, center.y, lo.z - 0.001))
floor = bpy.context.active_object
floor.name = "PreviewFloor"
mat = bpy.data.materials.new("FloorMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.86, 0.85, 0.83, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
floor.data.materials.append(mat)

scene = bpy.context.scene
for engine in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        scene.render.engine = engine
        break
    except Exception:
        continue
print("ENGINE_USED:", scene.render.engine)

try:
    scene.view_settings.view_transform = 'Standard'
except Exception:
    pass

scene.render.resolution_x = 1200
scene.render.resolution_y = 850
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED:", OUT_PNG, os.path.getsize(OUT_PNG) if os.path.exists(OUT_PNG) else 0, "bytes")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
names = sorted(o.name for o in bpy.data.objects if o.type == 'MESH')
tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
print("GLB_NODE_COUNT:", len(names))
print("GLB_NODE_NAMES:", names)
print("GLB_TRIANGLES:", tris)
