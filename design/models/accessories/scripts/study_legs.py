from toonlab import *

for s in 'sml':
    for l in ('1000', '500', '250'):
        m = loader.loadModel('/phase_3/models/char/tt_a_chr_dg%s_shorts_legs_%s' % (s, l))
        ch = m.find('**/+Character').node()
        b = ch.getBundle(0)
        print('=====', s, l)
        if l == '1000':
            def walk(p, d):
                for i in range(p.getNumChildren()):
                    c = p.getChild(i)
                    if isinstance(c, CharacterJoint):
                        t = LMatrix4(); c.getNetTransform(t)
                        print('  ' * d, c.getName(), [round(x, 2) for x in t.getRow3(3)], 'yaxis', [round(x, 2) for x in t.getRow3(1)])
                    walk(c, d + 1)
            walk(b, 0)
        for gn in m.findAllMatches('**/+GeomNode'):
            for i in range(gn.node().getNumGeoms()):
                g = gn.node().getGeom(i)
                vd = g.getVertexData()
                r = GeomVertexReader(vd.animateVertices(True, Thread.getCurrentThread()), 'vertex')
                pts = []
                while not r.isAtEnd():
                    pts.append(Point3(r.getData3()))
                tb = vd.getTransformBlendTable()
                js = set()
                if tb:
                    for k in range(tb.getNumBlends()):
                        bl = tb.getBlend(k)
                        js.add('+'.join('%s:%.1f' % (bl.getTransform(q).getJoint().getName(), bl.getWeight(q)) for q in range(bl.getNumTransforms())))
                st = gn.node().getGeomState(i)
                ta = st.getAttrib(TextureAttrib)
                print('  geom', gn.getName(), 'tris', sum(p.decompose().getNumFaces() for p in g.getPrimitives()), 'nv', len(pts),
                      [round(min(q[k] for q in pts), 2) for k in range(3)], [round(max(q[k] for q in pts), 2) for k in range(3)],
                      ta.getTexture().getName() if ta and ta.getTexture() else None, sorted(js)[:14],
                      [str(c) for c in vd.getFormat().getColumns()] if 0 else vd.getFormat().getNumColumns(), st.getAttrib(CullFaceAttrib))
