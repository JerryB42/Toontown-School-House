import bpy, glob, os, sys
d = sys.argv[-1]
for f in sorted(glob.glob(d + '/*.blend')):
    bpy.ops.wm.open_mainfile(filepath=f)
    for i in bpy.data.images:
        if i.source == 'FILE': print('BLEND', os.path.basename(f), len(bpy.data.objects), i.filepath, os.path.exists(bpy.path.abspath(i.filepath)))
