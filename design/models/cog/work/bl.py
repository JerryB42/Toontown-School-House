import bpy, os
for i in bpy.data.images: print('IMG', i.filepath, i.size[:], os.path.exists(bpy.path.abspath(i.filepath)))
print('OBJ', [(o.name, len(o.data.polygons)) for o in bpy.data.objects])
