"""blender --background --factory-startup --python build_owl.py
Builds the owl parts as meshes, saves owl-toon.blend, writes the .egg files."""
import bpy, sys, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); sys.dont_write_bytecode = True
import owlgeo

TEX = {'head': 'owl_head.jpg', 'ears': 'owl_ears.jpg', 'disc': 'owl_disc.jpg', 'eyes': 'eyes.jpg', 'pupils': 'pupils.jpg', 'lashes': 'owl_lashes.png'}
for e in owlgeo.EXPR: TEX['muzzle_' + e] = 'owl_muzzle_%s.jpg' % e
ALPHA = {'eyes': 'eyes_a.rgb', 'pupils': 'pupils_a.rgb', 'lashes': None}

bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}
for k, f in TEX.items():
    m = bpy.data.materials.new('owl_' + k); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + '/maps/' + f)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 1
    if k in ALPHA:
        a = t
        if ALPHA[k]:
            a = nt.nodes.new('ShaderNodeTexImage'); a.image = bpy.data.images.load(D + '/maps/' + ALPHA[k]); a.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(a.outputs['Color' if ALPHA[k] else 'Alpha'], b.inputs['Alpha'])
    mats[k] = m


def merge(parts):
    out = []; by = {}
    for p in parts:
        p.fm = [p.mat] * len(p.f)
        if p.name in by:
            q = by[p.name]; k = len(q.v); q.v += p.v; q.uv += p.uv; q.f += [[i + k for i in f] for f in p.f]; q.fm += p.fm
        else: by[p.name] = p; out.append(p)
    return out


def to_blender(part, coll):
    me = bpy.data.meshes.new(part.name); me.from_pydata(part.v, [], part.f)
    uv = me.uv_layers.new(name='UVMap')
    for l in me.loops: uv.data[l.index].uv = part.uv[l.vertex_index]
    ms = sorted(set(part.fm), key=part.fm.index)
    for k in ms: me.materials.append(mats[k])
    for p, k in zip(me.polygons, part.fm): p.material_index = ms.index(k)
    me.update()
    o = bpy.data.objects.new(part.name, me); coll.objects.link(o); return o


def egg(objs, parents, names, path, root):
    out = ['<CoordinateSystem> { Z-Up }', '']
    used = []
    for o in objs:
        for mt in o.data.materials:
            if mt.name[4:] not in used: used.append(mt.name[4:])
    for k in used:
        s = '<Texture> %s {\n  "maps/%s"\n  <Scalar> wrapu { clamp }\n  <Scalar> wrapv { clamp }\n  <Scalar> minfilter { linear }\n  <Scalar> magfilter { linear }\n' % (k, TEX[k])
        if k in ALPHA:
            if ALPHA[k]: s += '  <Scalar> alpha-file { "maps/%s" }\n' % ALPHA[k]
            s += '  <Scalar> alpha { dual }\n'
        out.append(s + '}')
    kids = {}
    for o in objs: kids.setdefault(parents.get(o.name), []).append(o)

    def grp(o, ind):
        pad = '  ' * ind; me = o.data; uv = me.uv_layers[0].data
        verts = {}; polys = []
        for p in me.polygons:
            idx = []; k = me.materials[p.material_index].name[4:]
            for li in p.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co; t = uv[li].uv
                key = tuple(round(x, 5) for x in (*v, *t)); idx.append(verts.setdefault(key, len(verts)))
            if len(idx) == 4:
                cx = p.center.x
                polys += [(k, idx[0], idx[1], idx[2]), (k, idx[0], idx[2], idx[3])] if cx >= 0 else [(k, idx[0], idx[1], idx[3]), (k, idx[1], idx[2], idx[3])]
            else: polys.append((k, *idx))
        out.append('%s<Group> %s {' % (pad, names[o.name]))
        out.append('%s  <VertexPool> %s.v {' % (pad, o.name))
        for (x, y, z, u, v), i in verts.items(): out.append('%s    <Vertex> %d { %g %g %g <UV> { %g %g } }' % (pad, i, x, y, z, u, v))
        out.append(pad + '  }')
        for k, *p in polys:
            if len(set(p)) < 3: continue
            out.append('%s  <Polygon> { <TRef> { %s }%s%s <VertexRef> { %d %d %d <Ref> { %s.v } } }' % (pad, k, ' <BFace> { 1 }' if k == 'lashes' else '', ' <RGBA> { 0.925 0.825 0.650 1 }' if k == 'disc' else '', *p, o.name))
        for c in kids.get(names[o.name], []): grp(c, ind + 1)
        out.append(pad + '}')
    out.append('<Group> %s {\n  <Dart> { structured }' % root)
    for o in kids[None]: grp(o, 1)
    out.append('}')
    open(path, 'w').write('\n'.join(out) + '\n')


heads, lashes = owlgeo.build_all()
sc = bpy.context.scene
JOBS = [(heads, 'owl-heads-1000', 'owl-heads-1000'), (lashes, 'owl-lashes', 'lashes')]
JOBS += [(owlgeo.build_all(l)[0], 'owl-heads-' + l, 'owl-heads-' + l) for l in ('500', '250')]
for parts, name, root in JOBS:
    parts = merge(parts)
    c = bpy.data.collections.new(name); sc.collection.children.link(c)
    objs = [to_blender(p, c) for p in parts]; c.hide_render = name[-3:] in ('500', '250')
    by = dict(zip([p.name for p in parts], objs)); names = {o.name: p.name for p, o in zip(parts, objs)}
    egg(objs, {o.name: p.parent for p, o in zip(parts, objs)}, names, D + '/' + name + '.egg', root)
    for p, o in zip(parts, objs):
        if p.parent:
            o.parent = by[p.parent]
        if ('long' in p.name) or (p.name.startswith('muzzle') and 'neutral' not in p.name) or p.name.startswith('closed') or name[-3:] in ('500', '250'):
            o.hide_set(True); o.hide_render = True
    print(name, sum(len(f) - 2 for p in parts for f in p.f), {p.name: sum(len(f) - 2 for f in p.f) for p in parts if 'long' not in p.name})
for im in bpy.data.images:
    if im.filepath: im.filepath = '//maps/' + os.path.basename(im.filepath)
bpy.ops.wm.save_as_mainfile(filepath=D + '/owl-toon.blend')
