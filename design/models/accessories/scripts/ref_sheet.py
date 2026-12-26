from toonlab import *

R = HERE + '\\renders\\'
base.win.setActive(0)


def alone(names, out, cols, cell=260):
    st = Studio(cell, cell)
    rows = (len(names) + cols - 1) // cols
    big = PNMImage(cols * cell, rows * cell)
    for i, n in enumerate(names):
        m = loader.loadModel('/phase_4/models/accessories/tt_m_chr_avt_acc_' + n)
        m.reparentTo(st.root)
        st.frame(m, h=215, p=-15)
        big.copySubImage(st.grab(), (i % cols) * cell, (i // cols) * cell)
        m.removeNode()
    big.write(Filename.fromOsSpecific(R + out))


alone(['hat_fez', 'hat_minersHardhatWithLight', 'hat_flowerPot', 'hat_chefsHat', 'hat_propellerHat', 'hat_anvil',
       'hat_winter', 'hat_bobbyHat', 'hat_birdNest', 'hat_witch',
       'msk_starGlasses', 'msk_insectEyeGlasses', 'msk_alienGlasses', 'msk_goggles', 'msk_heartGlasses',
       'pac_jetPack', 'pac_scubaTank', 'pac_backpackWithToys', 'pac_flunky', 'pac_stuffedAnimalBackpackCat'],
      'ref_alone.png', 5)

st = Studio(330, 440)
big = PNMImage(5 * 330, 2 * 440)
toons = [('dls', 'ms', 'm', 'm', 6, (43, 0, 0), (14, 0, 0), (11, 0, 0), (1, 0, 0)),
         ('css', 'ss', 's', 'm', 17, (10, 0, 0), (4, 0, 0), (5, 0, 0), (2, 3, 0)),
         ('fls', 'ld', 'l', 'f', 9, (7, 0, 0), (21, 0, 0), (15, 0, 0), (3, 45, 0)),
         ('rls', 'ls', 's', 'm', 3, (52, 0, 0), (11, 0, 0), (24, 0, 0), (3, 11, 0)),
         ('mss', 'sd', 's', 'f', 20, (17, 0, 0), (13, 0, 0), (8, 0, 0), (2, 5, 0))]
for i, (hd, t, l, g, c, hat, gl, bp, sh) in enumerate(toons):
    toon = make_toon(hd, t, l, g, c)
    toon.setHat(*hat); toon.setGlasses(*gl); toon.setBackpack(*bp); toon.setShoes(*sh)
    toon.reparentTo(st.root)
    toon.pose('neutral', 1)
    hide_extras(toon)
    for j, h in enumerate((30, 150)):
        st.frame(toon, h=h, p=-6)
        big.copySubImage(st.grab(), i * 330, j * 440)
    toon.detachNode()
big.write(Filename.fromOsSpecific(R + 'ref_worn.png'))
