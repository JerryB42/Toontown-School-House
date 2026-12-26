from toonlab import *

C = 400
st = Studio(C, C)
big = PNMImage(C * 4, C * 5)
T = 'tt_m_chr_avt_acc_sho_raccoonSlippers_'


def put(im, i, j):
    big.copySubImage(im, i * C, j * C)


m = load_new(T + 'm_1000')
m.reparentTo(st.root)
for i, (h, p) in enumerate(((0, -25), (35, -25), (90, -5), (160, -20))):
    st.frame(m, h=h, p=p)
    put(st.grab(), i, 0)
m.removeNode()
rows = [('dls', 'ms', 'm', 'm', 5), ('css', 'ss', 's', 'm', 17), ('fls', 'ld', 'l', 'f', 9)]
for j, (hd, t, l, g, c) in enumerate(rows):
    toon = make_toon(hd, t, l, g, c)
    hide_extras(toon)
    toon.reparentTo(st.root)
    wear_slippers(toon)
    legs = toon.getPart('legs', '1000')
    for i, (anim, fr, h) in enumerate((('neutral', 1, 30), ('run', 4, 60), ('run', 10, 120), ('neutral', 1, 160))):
        toon.pose(anim, fr)
        toon.update()
        c0 = legs.getPos(st.root) + Point3(0, 0, .55)
        st.frame(toon, h=h, p=-12, center=c0, size=2.4)
        put(st.grab(), i, j + 1)
    toon.detachNode()
for i, (l, z) in enumerate((('1000', 'm'), ('500', 'm'), ('250', 'm'), ('1000', 's'))):
    m = load_new(T + z + '_' + l)
    m.reparentTo(st.root)
    st.frame(m, h=0, p=-60)
    put(st.grab(), i, 4)
    m.removeNode()
big.write(Filename.fromOsSpecific(HERE + '\\renders\\look_shoes.png'))
