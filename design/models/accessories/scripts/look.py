"""look.py <kind> <new model> <old model> : quick contact sheet, new one beside an old one, alone and worn."""
from toonlab import *

kind, new, old = sys.argv[1:4]
CELL = 400
st = Studio(CELL, CELL)
rows = []


def cell(np, **k):
    np.reparentTo(st.root)
    st.frame(np, **k)
    im = st.grab()
    np.detachNode()
    return im


views = [(25, -10), (90, -5), (205, -15), (0, 0)] if kind != 'pac' else [(205, -10), (90, -5), (150, -20), (180, 0)]
flip = lambda h: h + 180
r1 = [cell(load_new(new), h=flip(h), p=p) for h, p in views]
r2 = [cell(loader.loadModel('/phase_4/models/accessories/tt_m_chr_avt_acc_' + old), h=flip(h), p=p) for h, p in views]
rows = [r1, r2]
if len(sys.argv) > 4:
    for spec in sys.argv[4].split(','):
        head, torso, legs, g = spec.split('/')
        row = []
        toon = make_toon(head, torso, legs, g, {'d': 5, 'c': 17, 'f': 9, 'r': 3, 'm': 20, 'h': 12, 'p': 2, 's': 7, 'b': 15}[head[0]])
        toon.pose('neutral', 1)
        hide_extras(toon)
        wear_new(toon, {'hat': 'hat', 'msk': 'glasses', 'pac': 'backpack'}[kind], load_new(new))
        toon.reparentTo(st.root)
        for h, p in ([(20, -4), (90, -4), (200, -8)] if kind != 'pac' else [(200, -8), (90, -4), (150, -8)]):
            if kind == 'pac':
                st.frame(toon, h=h, p=p)
            else:
                hd = toon.getPart('head', '1000')
                st.frame(hd, h=h, p=p, pad=1.25)
            row.append(st.grab())
        st.frame(toon, h=30, p=-6)
        row.append(st.grab())
        toon.detachNode()
        rows.append(row)
big = PNMImage(CELL * 4, CELL * len(rows))
for j, r in enumerate(rows):
    for i, im in enumerate(r):
        big.copySubImage(im, i * CELL, j * CELL)
big.write(Filename.fromOsSpecific(HERE + '\\renders\\look_' + kind + '.png'))
