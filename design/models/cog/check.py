from assemble import *
S = 'phase_4/models/char/suitA-'; S5 = 'phase_5/models/char/suitA-'
s = Shot(1600, 1000); K = []
an = {'walk': S + 'walk', 'neutral': S + 'neutral', 'victory': S + 'victory', 'magic1': S5 + 'magic1', 'slip-forward': S + 'slip-forward', 'finger': S5 + 'fingerwag', 'throw': S5 + 'throw-paper', 'pie': S + 'pie-small'}
lst = [('walk', f, 40 if i % 2 else -40) for i, f in enumerate((0, 6, 12, 18, 24, 30))] + [('neutral', 40, 200), ('victory', 60, 0), ('victory', 120, 30), ('magic1', 30, 30), ('finger', 30, 0), ('pie', 20, 40)]
for i, (n, f, h) in enumerate(lst):
    a = burnout(); a.loadAnims({n: an[n]}); a.reparentTo(s.root); a.setPos((i % 6 - 2.5) * 4.6, 0, 9.5 if i < 6 else 0); a.setH(180 + h); a.pose(n, f); a.update(); K.append(a)
s.look((0, -70, 11), (0, 0, 9.2), 15.2); s.save(HERE + '/work/anims.png'); s.clear()
s.buf.setClearColor((1, 0, 1, 1))
bad = []
h = loader.loadModel('burnout-head.bam')
x = h.copyTo(s.root)
def arr(): 
    im = s.save(); return [im.getGreen(i, j) for i in range(300, 1300, 3) for j in range(0, 1000, 3)]
m = s.root.attachNewNode('m')
for hh, zc in ((0, 3), (60, 3), (120, 3), (180, 3), (240, 3), (300, 3), (30, 22), (200, 22)):
    x.setH(hh); s.look((0, -40, zc), (0, 0, 1.4), 6)
    x.setTwoSided(False); a = arr(); x.setTwoSided(True, 1); b = arr(); bad.append(sum(abs(p - q) > .1 for p, q in zip(a, b))); x.clearTwoSided()
print('hole pixels one-sided vs two-sided per view', bad)
