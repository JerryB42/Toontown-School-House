# hat and glasses on nine head shapes, new above, existing below
from toonlab import *
HEADS = [('dls',5),('dss',26),('css',17),('hls',12),('rls',3),('rsl',4),('mss',20),('fls',9),('pls',2),('bss',15),('sls',7)]
C = 300
kind, new, old, oi = sys.argv[1:5]
st = Studio(C, C)
big = PNMImage(C * len(HEADS), C * 4)
over = None
if len(sys.argv) > 5:
    from fit import FIT
    over = FIT[kind]
for i, (h, c) in enumerate(HEADS):
    for j in range(2):
        toon = make_toon(h, 'ms', 'm', 'm', c)
        hide_extras(toon)
        toon.pose('neutral', 1)
        if j == 0:
            wear_new(toon, kind, load_new(new), over)
        elif kind == 'hat':
            toon.setHat(int(oi), 0, 0)
        else:
            toon.setGlasses(int(oi), 0, 0)
        toon.reparentTo(st.root)
        hd = toon.getPart('head', '1000')
        for k, a in enumerate((25, 100)):
            st.frame(hd, h=a, p=-5, pad=1.1)
            big.copySubImage(st.grab(), i * C, (j * 2 + k) * C)
        toon.detachNode()
big.write(Filename.fromOsSpecific(HERE + '\\renders\\heads_' + kind + '.png'))
