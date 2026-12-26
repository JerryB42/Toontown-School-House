"""Blender, hidden:  blender.exe --background --factory-startup --python blender_build.py -- <name> [<name>...]
build/<name>.json -> <name>.blend, then exports the objects of that .blend to <name>.egg (relative texture)."""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(name):
    data = json.load(open(os.path.join(HERE, 'build', name + '.json')))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    img = bpy.data.images.load(os.path.join(HERE, data['texture']))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = img
    nt.links.new(tx.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    mat.use_backface_culling = True
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    for p in data['parts']:
        me = bpy.data.meshes.new(p['name'])
        me.from_pydata(p['V'], [], p['F'])
        uvl = me.uv_layers.new(name='UVMap')
        for poly, uv in zip(me.polygons, p['UV']):
            for li, u in zip(poly.loop_indices, uv):
                uvl.data[li].uv = u
        me.materials.append(mat)
        ob = bpy.data.objects.new(p['name'], me)
        col.objects.link(ob)
        if p.get('W'):
            for g in sorted({k for w in p['W'] for k in w}):
                ob.vertex_groups.new(name=g)
            for i, w in enumerate(p['W']):
                for g, x in w.items():
                    ob.vertex_groups[g].add([i], x, 'REPLACE')
    path = os.path.join(HERE, name + '.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bak = path + '1'
    if os.path.exists(bak):
        os.remove(bak)


def export(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, name + '.blend'))
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    nodes = obs[0].data.materials[0].node_tree.nodes
    img = next(n for n in nodes if n.type == 'TEX_IMAGE').image
    tex = os.path.basename(bpy.path.abspath(img.filepath).replace('\\', '/'))
    L = ['<CoordinateSystem> { Z-up }', '<Texture> tex {', '  "%s"' % tex, '  <Scalar> format { rgb }',
         '  <Scalar> wrapu { clamp }', '  <Scalar> wrapv { clamp }',
         '  <Scalar> minfilter { linear_mipmap_linear }', '  <Scalar> magfilter { linear }', '}',
         '<Group> %s {' % name, '  <VertexPool> v {']
    verts, polys, skin = {}, [], []
    for ob in obs:
        me = ob.data
        me.calc_loop_triangles()
        uv = me.uv_layers[0].data
        gn = [g.name for g in ob.vertex_groups]
        for t in me.loop_triangles:
            ids = []
            for li in t.loops:
                vi = me.loops[li].vertex_index
                p = ob.matrix_world @ me.vertices[vi].co
                w = tuple(sorted((gn[g.group], round(g.weight, 3)) for g in me.vertices[vi].groups))
                k = (round(p.x, 5), round(p.y, 5), round(p.z, 5), round(uv[li].uv.x, 5), round(uv[li].uv.y, 5), w)
                if k not in verts:
                    verts[k] = len(verts)
                    L.append('    <Vertex> %d { %g %g %g <UV> { %g %g } }' % ((verts[k],) + k[:5]))
                    skin.append(k)
                ids.append(verts[k])
            polys.append(ids)
    L.append('  }')
    for i in polys:
        L.append('  <Polygon> { <TRef> { tex } <VertexRef> { %d %d %d <Ref> { v } } }' % tuple(i))
    L.append('}')
    open(os.path.join(HERE, name + '.egg'), 'w').write('\n'.join(L) + '\n')
    if any(k[5] for k in skin):
        json.dump(dict(verts=skin, tris=polys, texture=tex), open(os.path.join(HERE, 'build', name + '.skin.json'), 'w'))
    print('EXPORTED', name, len(verts), 'verts', len(polys), 'tris')


for n in sys.argv[sys.argv.index('--') + 1:]:
    build(n)
    export(n)
