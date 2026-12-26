"""Renders every cell of the preview with Panda3D (one camera setup, no lights: same as the game), then compose.py lays them out."""
from toonlab import *
from fit import FIT
import json
H, G, B, S = 'tt_m_chr_avt_acc_hat_alarmClock', 'tt_m_chr_avt_acc_msk_nightOwl', 'tt_m_chr_avt_acc_pac_sleeperSheep', 'tt_m_chr_avt_acc_sho_raccoonSlippers_m_1000'
OUT = HERE + '\\renders\\cells\\'
os.makedirs(OUT, exist_ok=True)
A = '/phase_4/models/accessories/tt_m_chr_avt_acc_'
studios = {}


def stu(w, h):
    if (w, h) not in studios:
        studios[w, h] = Studio(w, h)
    return studios[w, h]


def snap(name, np, w, w2, **k):
    st = stu(w, w2)
    np.reparentTo(st.root)
    st.frame(np, **k)
    st.grab(OUT + name + '.png')
    np.detachNode()


def toon_(h, t, l, g, c, top=0, wear='hgbs', anim='neutral', fr=1):
    toon = make_toon(h, t, l, g, c, top=top)
    hide_extras(toon)
    if 'h' in wear: wear_new(toon, 'hat', load_new(H), FIT['hat'])
    if 'g' in wear: wear_new(toon, 'glasses', load_new(G), FIT['glasses'])
    if 'b' in wear: wear_new(toon, 'backpack', load_new(B), FIT['backpack'])
    if 's' in wear: wear_slippers(toon)
    toon.pose(anim, fr)
    toon.update()
    return toon


def pair(new, old, gap, h=0):
    r = NodePath('pair')
    a, b = load_new(new), loader.loadModel(A + old)
    for n, x in ((a, -gap), (b, gap)):
        p = r.attachNewNode('p'); n.reparentTo(p); p.setH(h); p.setX(x)
    return r


snap('hat_a', load_new(H), 320, 320, h=205, p=-8)
snap('hat_b', load_new(H), 320, 320, h=35, p=-18)
snap('hat_c', pair(H, 'hat_flowerPot', -2.2, 20), 320, 320, h=180, p=-8)
snap('msk_a', load_new(G), 320, 320, h=205, p=-8)
snap('msk_b', load_new(G), 320, 320, h=125, p=-14)
snap('msk_c', pair(G, 'msk_insectEyeGlasses', -2.35, 15), 320, 320, h=180, p=-8)
snap('pac_a', load_new(B), 320, 320, h=25, p=-10)
snap('pac_b', load_new(B), 320, 320, h=300, p=-14)
snap('pac_c', pair(B, 'pac_flunky', 2.2, 0), 320, 320, h=0, p=-8)
snap('sho_a', load_new(S), 320, 320, h=25, p=-24)
snap('sho_b', load_new(S), 320, 320, h=130, p=-20)


def legs(tex=None):
    m = loader.loadModel('/phase_3/models/char/tt_a_chr_dgm_shorts_legs_1000')
    for k in ('feet', 'boots_long', 'boots_short', 'slippers' if tex else 'shoes'):
        m.findAllMatches('**/' + k).stash()
    m.find('**/legs').setColor(.93, .62, .30, 1)
    m.find('**/' + ('shoes' if tex else 'slippers')).setTexture(loader.loadTexture(tex or local('tt_t_chr_avt_acc_sho_raccoonSlippers.jpg')), 1)
    return m


r = NodePath('r')
a, b = legs(), legs('/phase_4/maps/tt_t_chr_avt_acc_sho_athleticRed.jpg')
a.reparentTo(r); b.reparentTo(r); a.setPos(.85, 0, 0); b.setPos(-.85, 0, 0); a.setH(-20); b.setH(-20)
snap('sho_c', r, 320, 320, h=0, p=-22, center=Point3(0, .2, .45), size=3.3)

t = toon_('dls', 'ms', 'm', 'm', 5, wear='h')
hd = t.getPart('head', '1000')
def worn(name, toon, node, views):
    st = stu(320, 320)
    toon.reparentTo(st.root)
    for k, (h, p, c, z) in enumerate(views):
        n = toon.find(node)
        st.frame(toon, h=h, p=p, center=n.getPos(st.root) + Vec3(*c), size=z)
        st.grab(OUT + name + '_' + 'de'[k] + '.png')
    toon.detachNode()
worn('hat', t, '**/__Actor_head', [(25, -4, (0, 0, .65), 3.3), (110, -6, (0, 0, .65), 3.3)])
worn('msk', toon_('css', 'ms', 'm', 'm', 17, wear='g'), '**/__Actor_head', [(25, -4, (0, 0, .05), 2.4), (100, -6, (0, 0, .05), 2.4)])
worn('pac', toon_('pls', 'ms', 'm', 'm', 2, wear='b'), '**/def_joint_attachFlower', [(200, -10, (0, 0, .1), 3.0), (100, -6, (0, 0, .1), 3.0)])
worn('sho', toon_('rls', 'ms', 'm', 'm', 15, wear='s'), '**/__Actor_legs', [(35, -14, (0, .1, .55), 1.9), (140, -14, (0, 0, .55), 1.9)])

ALL = [('dls', 'ms', 'm', 'm', 5), ('fls', 'ld', 'l', 'f', 9), ('css', 'ss', 's', 'm', 17), ('rls', 'md', 'm', 'f', 3)]
for i, c in enumerate(ALL):
    t = toon_(*c)
    st = stu(200, 400)
    t.reparentTo(st.root)
    for k, h in (('f', 28), ('b', 205)):
        st.frame(t, h=h, p=-7, pad=1.03)
        st.grab(OUT + 'all%d%s.png' % (i, k))
    t.detachNode()

HEADS = [('dls', 5), ('dss', 26), ('css', 17), ('hls', 12), ('rsl', 4), ('mss', 20), ('fls', 9), ('pls', 2), ('bss', 15), ('sls', 7)]
for i, (h, c) in enumerate(HEADS):
    t = toon_(h, 'ms', 'm', 'm', c, wear='hg')
    st = stu(160, 240)
    t.reparentTo(st.root)
    for k, a in (('f', 22), ('s', 95)):
        st.frame(t.getPart('head', '1000'), h=a, p=-5, pad=.92)
        st.grab(OUT + 'head%d%s.png' % (i, k))
    t.detachNode()

for i, c in enumerate([('css', 'ss', 's', 'm', 17), ('mss', 'sd', 's', 'f', 20), ('dls', 'ms', 'm', 'm', 5), ('pls', 'md', 'm', 'f', 2), ('rls', 'ls', 'l', 'm', 3), ('fls', 'ld', 'l', 'f', 9)]):
    t = toon_(*c, wear='b')
    st = stu(133, 240)
    t.reparentTo(st.root)
    for k, a in (('b', 190), ('s', 95)):
        st.frame(t, h=a, p=-8, center=t.find('**/def_joint_attachFlower').getPos(st.root) + Vec3(0, -.75, -.15), size=3.7)
        st.grab(OUT + 'back%d%s.png' % (i, k))
    t.detachNode()

for i, (c, an, fr, h) in enumerate([(('css', 'ss', 's', 'm', 17), 'neutral', 1, 30), (('css', 'ss', 's', 'm', 17), 'run', 10, 75), (('dls', 'ms', 'm', 'm', 5), 'neutral', 1, 30), (('dls', 'ms', 'm', 'm', 5), 'run', 4, 75),
                                   (('fls', 'ld', 'l', 'f', 9), 'neutral', 1, 30), (('fls', 'ld', 'l', 'f', 9), 'run', 10, 75), (('dls', 'ms', 'm', 'm', 5), 'run', 14, 200), (('fls', 'ld', 'l', 'f', 9), 'neutral', 1, 200)]):
    t = toon_(*c, wear='s', anim=an, fr=fr)
    st = stu(200, 200)
    t.reparentTo(st.root)
    st.frame(t, h=h, p=-14, center=Point3(0, .05, .65), size=2.3)
    st.grab(OUT + 'foot%d.png' % i)
    t.detachNode()
json.dump({n: tris(load_new(n)) for n in (H, G, B, S)}, open(OUT + 'tris.json', 'w'))
print('CELLS DONE')
