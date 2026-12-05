import bpy
import sys

print("BLEND_CHECK_START")
print("FILE:", bpy.data.filepath)
print("VERSION:", bpy.app.version_string)
print("OBJECTS:")
for o in bpy.data.objects:
    if o.type == 'MESH':
        print("  MESH |", o.name, "| polys:", len(o.data.polygons), "| loc:", tuple(round(v, 3) for v in o.location), "| dims:", tuple(round(v, 3) for v in o.dimensions))
    else:
        print("  " + o.type + " |", o.name)
print("MATERIALS:", [m.name for m in bpy.data.materials])
print("BLEND_CHECK_END")
