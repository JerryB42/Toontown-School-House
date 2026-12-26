"""Adds the skinned 'slippers' shape beside feet / shoes / boots_short / boots_long in copies of the nine legs models.
Everything already in the legs models is kept as it is. Output: legs/<same file name>.bam"""
import json
from toonlab import *

os.makedirs(HERE + '\\legs', exist_ok=True)
for s in 'sml':
    for lod in ('1000', '500', '250'):
        n = 'tt_a_chr_dg%s_shorts_legs_%s' % (s, lod)
        m = loader.loadModel('/phase_3/models/char/' + n, noCache=True)
        char = m.find('**/+Character')
        d = json.load(open(HERE + '\\build\\tt_m_chr_avt_acc_sho_raccoonSlippers_%s_%s.skin.json' % (s, lod)))
        ref = m.find('**/shoes')
        rvd = ref.node().getGeom(0).getVertexData()
        rt = rvd.getTransformBlendTable()
        jt = {}
        for i in range(rt.getNumBlends()):
            b = rt.getBlend(i)
            for k in range(b.getNumTransforms()):
                jt[b.getTransform(k).getJoint().getName()] = b.getTransform(k)
        bundle = char.node().getBundle(0)
        for g in {g for v in d['verts'] for g, w in v[5]} - set(jt):
            jt[g] = JointVertexTransform(bundle.findChild(g))
        af = GeomVertexArrayFormat()
        af.addColumn(InternalName.getVertex(), 3, Geom.NTStdfloat, Geom.CPoint)
        af.addColumn(InternalName.getTexcoord(), 2, Geom.NTStdfloat, Geom.CTexcoord)
        bf = GeomVertexArrayFormat()
        bf.addColumn(InternalName.getTransformBlend(), 1, Geom.NTUint16, Geom.CIndex)
        fmt = GeomVertexFormat()
        fmt.addArray(af)
        fmt.addArray(bf)
        sp = GeomVertexAnimationSpec()
        sp.setPanda()
        fmt.setAnimation(sp)
        fmt = GeomVertexFormat.registerFormat(fmt)
        vd = GeomVertexData('slippers', fmt, Geom.UHStatic)
        table = TransformBlendTable()
        vw, tw, bw = (GeomVertexWriter(vd, c) for c in ('vertex', 'texcoord', 'transform_blend'))
        rows = SparseArray()
        for x, y, z, u, v, w in d['verts']:
            vw.addData3(x, y, z)
            tw.addData2(u, v)
            b = TransformBlend()
            for g, k in w:
                b.addTransform(jt[g], k)
            b.normalizeWeights()
            bw.addData1i(table.addBlend(b))
        rows.setRange(0, len(d['verts']))
        table.setRows(rows)
        vd.setTransformBlendTable(table)
        tr = GeomTriangles(Geom.UHStatic)
        for t in d['tris']:
            tr.addVertices(*t)
        geom = Geom(vd)
        geom.addPrimitive(tr)
        gn = GeomNode('slippers')
        tex = loader.loadTexture(local(d['texture']))
        tex.setMinfilter(Texture.FTLinearMipmapLinear)
        tex.setMagfilter(Texture.FTLinear)
        gn.addGeom(geom, RenderState.make(TextureAttrib.make(tex)))
        ref.getParent().attachNewNode(gn)
        out = Filename.fromOsSpecific(HERE + '\\legs\\' + n + '.bam')
        # store the slipper texture relative to the legs folder; stock textures keep their phase paths
        for t in m.findAllTextures():
            if t.getName().startswith('tt_t_chr_avt_acc_sho_raccoon'):
                t.setFilename(Filename('../' + d['texture']))
                t.setFullpath(Filename('../' + d['texture']))
        m.writeBamFile(out)
        print(n, 'slippers', len(d['tris']), 'shoes', tris(ref))
