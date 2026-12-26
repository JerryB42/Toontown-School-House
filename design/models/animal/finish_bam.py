"""usage: finish_bam.py in.bam out.bam
Drops the skinning column (nothing is skinned), and gives the pale face disc a colour that the
toon colour cannot overwrite (priority 2; ToonHead tints every head* node at priority 1)."""
import sys, os
from panda3d.core import *
loadPrcFileData('', 'window-type none\nbam-texture-mode relative\nmodel-path .')
os.chdir(os.path.dirname(os.path.abspath(sys.argv[0])))
src, dst = sys.argv[1:3]
node = Loader.getGlobalPtr().loadSync(Filename(src), LoaderOptions(LoaderOptions.LF_no_cache))
np = NodePath(node)
fmt = GeomVertexFormat.getV3t2()
for g in np.findAllMatches('**/+GeomNode'):
    n = g.node()
    for i in range(n.getNumGeoms()):
        geom = n.modifyGeom(i)
        vd = GeomVertexData(geom.getVertexData().animateVertices(True, Thread.getCurrentThread()))
        new = GeomVertexData(vd.getName(), fmt, Geom.UHStatic); new.setNumRows(vd.getNumRows())
        for col in ('vertex', 'texcoord'):
            r = GeomVertexReader(vd, col); w = GeomVertexWriter(new, col)
            while not r.isAtEnd(): w.setData3(r.getData3()) if col == 'vertex' else w.setData2(r.getData2())
        geom.setVertexData(new)
        st = n.getGeomState(i); c = st.getAttrib(ColorAttrib)
        if c and c.getColorType() == ColorAttrib.TFlat:
            n.setGeomState(i, st.removeAttrib(ColorAttrib).addAttrib(c, 2))
np.writeBamFile(Filename(dst))
