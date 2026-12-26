from toonlab import *
from fit import FIT
C = 330
st = Studio(C, C)
combos = [('css','ss','s','m',17),('mss','sd','s','f',20),('dls','ms','m','m',5),('pls','md','m','f',2),('rls','ls','l','m',3),('fls','ld','l','f',9)]
big = PNMImage(C * 6, C * 4)
for i, (h, t, l, g, c) in enumerate(combos):
    toon = make_toon(h, t, l, g, c); hide_extras(toon); toon.reparentTo(st.root)
    wear_new(toon, 'backpack', load_new('tt_m_chr_avt_acc_pac_sleeperSheep'), FIT['backpack'])
    for k, (a, p, an, fr) in enumerate(((180, -10, 'neutral', 1), (205, -12, 'neutral', 1), (90, -4, 'neutral', 1), (110, -4, 'run', 6))):
        toon.pose(an, fr); toon.update()
        n = toon.find('**/backpackNode')
        st.frame(toon, h=a, p=p, center=n.getPos(st.root) + (0, 0, 0) , size=3.4) if 0 else st.frame(toon, h=a, p=p, pad=.72, center=toon.find('**/def_joint_attachFlower').getPos(st.root), size=3.0)
        big.copySubImage(st.grab(), i * C, k * C)
    toon.detachNode()
big.write(Filename.fromOsSpecific(HERE + '\\renders\\backs.png'))
