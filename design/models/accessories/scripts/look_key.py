"""Back of the clock hat: close, three-quarter, worn, and at normal game distance (toon about 1/4 of the screen height)."""
from toonlab import *
from fit import FIT
C = 400
H = 'tt_m_chr_avt_acc_hat_alarmClock'
st = Studio(C, C)
big = PNMImage(C * 4, C * 2)
m = load_new(H)
m.reparentTo(st.root)
for i, (h, p) in enumerate(((0, -5), (35, -12), (320, -12), (90, -5))):
    st.frame(m, h=h, p=p)
    big.copySubImage(st.grab(), i * C, 0)
m.removeNode()
for i, (hd, t, l, g, c, size) in enumerate((('dls', 'ms', 'm', 'm', 5, None), ('css', 'ss', 's', 'm', 17, None), ('dls', 'ms', 'm', 'm', 5, 13), ('rls', 'ld', 'l', 'f', 3, 13))):
    toon = make_toon(hd, t, l, g, c)
    hide_extras(toon)
    toon.pose('neutral', 1)
    wear_new(toon, 'hat', load_new(H), FIT['hat'])
    toon.reparentTo(st.root)
    if size:
        st.frame(toon, h=185, p=-10, size=size)
    else:
        st.frame(toon.getPart('head', '1000'), h=190, p=-8)
    big.copySubImage(st.grab(), i * C, C)
    toon.detachNode()
big.write(Filename.fromOsSpecific(HERE + '\\renders\\look_key.png'))
