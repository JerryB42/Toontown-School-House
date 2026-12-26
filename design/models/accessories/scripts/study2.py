from toonlab import *

R = HERE + '\\renders\\'


def verts(gn, i=0):
    vd = gn.node().getGeom(i).getVertexData()
    r = GeomVertexReader(vd, 'vertex')
    o = set()
    while not r.isAtEnd():
        q = r.getData3()
        o.add(tuple(round(x, 2) for x in q))
    return sorted(o)


for n in ('msk_insectEyeGlasses', 'msk_starGlasses'):
    m = loader.loadModel('/phase_4/models/accessories/tt_m_chr_avt_acc_' + n)
    print(n, [v for g in m.findAllMatches('**/+GeomNode') for v in verts(g) if v[0] >= 0])
for s in 'sml':
    m = loader.loadModel('/phase_3/models/char/tt_a_chr_dg%s_shorts_legs_1000' % s)
    v = [q for q in verts(m.find('**/shoes')) if q[0] > 0]
    v.sort(key=lambda q: (q[1], q[0]))
    print('shoes', s, len(v), v)
    v = [q for q in verts(m.find('**/legs')) if q[0] > 0 and q[2] < 0.7]
    print('legs', s, v)

st = Studio(400, 400)
big = PNMImage(1600, 1200)
for i, s in enumerate('sml'):
    m = loader.loadModel('/phase_3/models/char/tt_a_chr_dg%s_shorts_legs_1000' % s)
    for k in ('boots_long', 'boots_short', 'feet'):
        m.findAllMatches('**/' + k).stash()
    m.find('**/shoes').setTexture(loader.loadTexture('/phase_4/maps/tt_t_chr_avt_acc_sho_athleticRed.jpg'), 1)
    m.reparentTo(st.root)
    sh = m.find('**/shoes')
    for j, (h, p) in enumerate(((0, -5), (40, -25), (90, -5), (0, -89))):
        st.frame(sh, h=h, p=p, pad=1.2)
        big.copySubImage(st.grab(), j * 400, i * 400)
    m.removeNode()
big.write(Filename.fromOsSpecific(R + 'ref_shoes.png'))
for k, t in (('hat', AccessoryGlobals.ExtendedHatTransTable), ('msk', AccessoryGlobals.ExtendedGlassesTransTable), ('pac', AccessoryGlobals.ExtendedBackpackTransTable)):
    for i in ({'hat': (7, 6, 10, 56), 'msk': (14, 21, 1), 'pac': (11, 13, 8, 24)}[k]):
        print(k, i, t.get(i))
