# -*- coding: utf-8 -*-
"""
统计每个 GLB 的零件名、三角面数、包围盒尺寸，输出到 stdout。
用法：blender --background --python tools/dump_parts.py
"""
import bpy
import os

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(PROJECT, "models")

for fname in ("desk_complex.glb", "appliance_complex.glb", "mechanical_complex.glb"):
    path = os.path.join(MODELS, fname)
    if not os.path.exists(path):
        print("MISSING:", fname)
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    rows = []
    total = 0
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        o.data.calc_loop_triangles()
        tris = len(o.data.loop_triangles)
        total += tris
        d = o.dimensions
        rows.append((o.name, tris, round(d.x, 3), round(d.y, 3), round(d.z, 3)))
    print("=== MODEL:", fname, "| parts:", len(rows), "| triangles:", total, "| bytes:", os.path.getsize(path))
    for r in sorted(rows):
        print("   ", r)
