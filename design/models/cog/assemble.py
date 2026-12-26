import json, shutil
from coglib import *
R = 'C:/OtherProjects/ToonTownTesting/resources/'
HAND = (.94, .87, .68, 1); SCALE = 5.0
SUIT = {'blazer': 'maps/burnout_blazer.jpg', 'sleeve': 'maps/burnout_sleeve.jpg', 'leg': 'maps/burnout_leg.jpg'}
def mug_place():
    a = Actor('phase_3.5/models/char/suitA-mod', {'neutral': 'phase_4/models/char/suitA-neutral'}); a.pose('neutral', 10); a.update()
    j = a.find('**/joint_Rhold'); up = Vec3(.10, .05, 1); up.normalize()
    op = Vec3(.62, .75, -.12); op = op - up * op.dot(up); op.normalize(); side = op.cross(up)
    m = Mat4(up[0], up[1], up[2], 0, side[0], side[1], side[2], 0, op[0], op[1], op[2], 0, 0, 0, 0, 1)
    s = 1.35; m = Mat4.scaleMat(s) * m; c = j.getPos(a) + Vec3(.0, .0, .02) - up * .42 * s; m.setRow(3, c)
    t = TransformState.makeMat(m * a.getMat(j)); a.cleanup(); return t
MUG = mug_place()
def load(f): return loader.loadModel(f, noCache=True)
def dress(a, suit=True, mug=True):
    a.find('**/hands').setColor(*HAND)
    if suit:
        for node, k in (('torso', 'blazer'), ('arms', 'sleeve'), ('legs', 'leg')):
            t = loader.loadTexture(SUIT[k]); t.setMinfilter(Texture.FTLinearMipmapLinear); t.setMagfilter(Texture.FTLinear); a.find('**/' + node).setTexture(t, 1)
    h = load('burnout-head.egg').find('**/burnout'); h.reparentTo(a.find('**/joint_head'))
    if mug:
        g = load('burnout-mug.egg').find('**/burnout_mug'); g.reparentTo(a.find('**/joint_Rhold')); g.setTransform(MUG)
def assemble():
    m = load('phase_3.5/models/char/suitA-mod'); dress(m)
    for t in m.findAllTextures():
        fn = t.getFullpath(); b = fn.getBasename(); dst = Filename(Filename.fromOsSpecific(HERE), 'maps/' + b)
        if not dst.exists(): shutil.copyfile(fn.toOsSpecific(), dst.toOsSpecific())
        t.setFilename('maps/' + b); t.setFullpath(dst)
        if t.hasAlphaFilename(): print('ALPHA', t)
    loadPrcFileData('', 'bam-texture-mode relative')
    m.writeBamFile(Filename(Filename.fromOsSpecific(HERE), 'burnout.bam'))
    for n in ('head', 'mug'):
        x = load('burnout-%s.egg' % n)
        x.writeBamFile(Filename(Filename.fromOsSpecific(HERE), 'burnout-%s.bam' % n))
def burnout(suit=True, mug=True):
    a = Actor('burnout.bam', {'walk': 'phase_4/models/char/suitA-walk', 'neutral': 'phase_4/models/char/suitA-neutral'})
    a.getGeomNode().setScale(SCALE / aSize)
    ic = loader.loadModel('phase_3/models/gui/cog_icons').find('**/CorpIcon').copyTo(a.find('**/joint_attachMeter'))
    ic.setPosHprScale(.02, .05, .04, 180, 0, 0, .51, .51, .51); ic.setColor(*MED['c']); return a
def dump():
    a = Actor('phase_3.5/models/char/suitA-mod', {'neutral': 'phase_4/models/char/suitA-neutral'})
    out = {'parts': []}; bind = {}
    def geo(gnp, anim):
        V, U, T = [], [], []
        for g in gnp.node().getGeoms():
            vd = g.getVertexData().animateVertices(True, Thread.getCurrentThread()) if anim else g.getVertexData()
            rv, ru = GeomVertexReader(vd, 'vertex'), (GeomVertexReader(vd, 'texcoord') if vd.hasColumn('texcoord') else None); o = len(V)
            mat = gnp.getMat(a)
            while not rv.isAtEnd(): V.append(list(mat.xformPoint(rv.getData3()))); U.append(list(ru.getData2()) if ru else [.5, .5])
            for p in g.getPrimitives():
                p = p.decompose()
                for i in range(p.getNumPrimitives()): s = p.getPrimitiveStart(i); T.append([o + p.getVertex(s + k) for k in range(3)])
        return V, U, T
    for n in ('torso', 'arms', 'legs'): bind[n] = [geo(x, False) for x in ([a.find('**/' + n)] if a.find('**/' + n).node().isGeomNode() else a.find('**/' + n).findAllMatches('**/+GeomNode'))]
    a.pose('neutral', 1); a.update()
    for gn in a.findAllMatches('**/+GeomNode'):
        V, U, T = geo(gn, True); st = gn.getNetState(); ta = st.getAttrib(TextureAttrib); 
        tn = {'torso': 'burnout_blazer.jpg', 'arms': 'burnout_sleeve.jpg', 'legs': 'burnout_leg.jpg'}.get(gn.getName(), 'hand.jpg')
        out['parts'].append(dict(name='suitA_' + gn.getName(), v=V, uv=U, t=T, tex=tn)); print(gn.getName(), gn.getParent().getName(), len(T))
    def rows(np): m = np.getMat(a); return [[m.getCell(i, j) for j in range(4)] for i in range(4)]
    out['head_mat'] = rows(a.find('**/joint_head'))
    q = a.find('**/joint_Rhold').attachNewNode('q'); q.setTransform(MUG); out['mug_mat'] = rows(q)
    json.dump(out, open(HERE + '/work/body.json', 'w')); json.dump(bind, open(HERE + '/work/bind.json', 'w'))
if __name__ == '__main__':
    dump(); assemble()

