from toonlab import *
from fit import FIT
C=400
st = Studio(C, C); big = PNMImage(C*4, C*2)
k = 0
for h in ('fls','fsl'):
    t = make_toon(h,'ms','m','m',9); hide_extras(t); wear_new(t,'hat',load_new('tt_m_chr_avt_acc_hat_alarmClock'),FIT['hat']); t.pose('neutral',1); t.reparentTo(st.root)
    for a in (10, 95):
        st.frame(t.getPart('head','1000'), h=a, p=-5); big.copySubImage(st.grab(), k*C, 0); k += 1
    t.detachNode()
m = load_new('tt_m_chr_avt_acc_pac_sleeperSheep'); m.reparentTo(st.root)
for i,(a,z) in enumerate(((15,2.6),(330,2.6),(0,5.6),(180,5.8))):
    st.frame(m, h=a, p=-10, center=Point3(0,0,.8 if z<3 else .2), size=z); big.copySubImage(st.grab(), i*C, C)
big.write(Filename.fromOsSpecific(HERE+'\\renders\\zoom.png'))
