from toonlab import *
import glob

out = []
for f in sorted(glob.glob(PROJECT + r'\resources\phase_4\models\accessories\tt_m*.bam')):
    n = os.path.basename(f)[:-4]
    m = loader.loadModel('/phase_4/models/accessories/' + n)
    a, b = m.getTightBounds()
    texs = {t.getName() + ' %dx%d f%d' % (t.getXSize(), t.getYSize(), t.getFormat()) for t in m.findAllTextures()}
    cols = set()
    attrs = set()
    for gn in m.findAllMatches('**/+GeomNode'):
        for i in range(gn.node().getNumGeoms()):
            g = gn.node().getGeom(i)
            attrs.add(str(g.getVertexData().getFormat().getColumns()) if 0 else ','.join(str(g.getVertexData().getFormat().getColumn(j).getName()) for j in range(g.getVertexData().getFormat().getNumColumns())))
            cols.add(str(gn.node().getGeomState(i)))
    print('%-52s tris %4d  %s %s  %s' % (n[17:], tris(m), tuple(round(x, 2) for x in a), tuple(round(x, 2) for x in b), sorted(texs)))
    if 'fez' in n or 'jetPack' in n or 'starGl' in n:
        m.ls()
        print(attrs, cols)
