"""Fresh check of legs/*.bam: stock shapes and joints identical to the originals, slippers present, texture found from the folder."""
import os, sys
sys.dont_write_bytecode = True
from panda3d.core import *
loadPrcFileData('', 'window-type none\naudio-library-name null\nmodel-cache-dir\nmodel-path /')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = r'C:\OtherProjects\ToonTownTesting\resources'
VirtualFileSystem.getGlobalPtr().mount(Filename.fromOsSpecific(P + r'\phase_3'), Filename('/phase_3'), 0)
L = Loader.getGlobalPtr()


def info(path):
    np = NodePath(L.loadSync(Filename.fromOsSpecific(path), LoaderOptions(LoaderOptions.LFNoCache)))
    d = {}
    for gn in np.findAllMatches('**/+GeomNode'):
        pts = []
        for g in gn.node().getGeoms():
            for col in ('vertex', 'texcoord'):
                r = GeomVertexReader(g.getVertexData(), col)
                while not r.isAtEnd():
                    pts.append(tuple(round(c, 4) for c in r.getData3()))
            pts.append(sum(p.decompose().getNumFaces() for p in g.getPrimitives()))
        d[gn.getName()] = pts
    joints = []

    def walk(p):
        for c in p.getChildren():
            joints.append(c.getName()); walk(c)
    walk(np.find('**/+Character').node().getBundle(0))
    return np, d, joints


for s in 'sml':
    for lod in ('1000', '500', '250'):
        n = 'tt_a_chr_dg%s_shorts_legs_%s.bam' % (s, lod)
        a, da, ja = info(P + '\\phase_3\\models\\char\\' + n)
        b, db, jb = info(HERE + '\\legs\\' + n)
        sl = db.pop('slippers')
        t = [(x.getName(), x.getXSize()) for x in b.find('**/slippers').findAllTextures()]
        print(n, 'stock shapes same:', da == db, 'joints same:', ja == jb, 'slippers tris', sl[-1], t)
