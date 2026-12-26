"""Close views of the key joint, and the hat's front."""
from toonlab import *
C = 500
st = Studio(C, C)
big = PNMImage(C * 3, C * 2)
m = load_new('tt_m_chr_avt_acc_hat_alarmClock')
m.reparentTo(st.root)
a, b = m.getTightBounds()
print('BOUNDS', a, b)
for i, (h, p, s) in enumerate(((0, -5, 2.4), (50, -20, 2.4), (300, -10, 2.4), (20, 25, 2.4), (180, -5, None), (215, -10, None))):
    if s:
        st.frame(m, h=h, p=p, size=s)
    else:
        st.frame(m, h=h, p=p)
    big.copySubImage(st.grab(), i % 3 * C, i // 3 * C)
big.write(Filename.fromOsSpecific(HERE + '\\renders\\look_key2.png'))
