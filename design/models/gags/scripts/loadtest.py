import sys
from panda3d.core import loadPrcFileData
loadPrcFileData('','window-type none\naudio-library-name null\nmodel-cache-dir\n')
from panda3d.core import *
import glob,os
L=Loader.getGlobalPtr()
for f in sorted(glob.glob(sys.argv[1]+'/*.bam')):
    n=NodePath(L.loadSync(Filename.fromOsSpecific(os.path.abspath(f))))
    b=n.getTightBounds(); g=[t for t in n.findAllTextures()]
    c=n.copyTo(NodePath()); c.flattenStrong(); gm=sum(x.node().getNumGeoms() for x in c.findAllMatches('**/+GeomNode'))
    tr=0;deg=0
    for x in n.findAllMatches('**/+GeomNode'):
        for i in range(x.node().getNumGeoms()):
            ge=x.node().getGeom(i).decompose(); r=GeomVertexReader(ge.getVertexData(),'vertex')
            for p in ge.getPrimitives():
                for k in range(p.getNumPrimitives()):
                    s=p.getPrimitiveStart(k); q=[]
                    for j in range(3): r.setRow(p.getVertex(s+j)); q.append(Point3(r.getData3()))
                    tr+=1; deg+=(q[1]-q[0]).cross(q[2]-q[0]).length()<1e-7
    print(os.path.basename(f),'tris',tr,'degenerate',deg,'geoms flat',gm,'size',[round(v,2) for v in b[1]-b[0]],'min z',round(b[0][2],2),[(str(t.getFilename())[-40:],t.hasRamImage() or t.getXSize()) for t in g])
