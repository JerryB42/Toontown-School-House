from coglib import *
import sys
s = Shot(1600, 800)
h = loader.loadModel('burnout-head.egg'); g = loader.loadModel('burnout-mug.egg')
for i, a in enumerate((0, 35, -40, 90, 180)):
    x = h.copyTo(s.root); x.setPos((i - 2) * 2.9, 0, 0); x.setH(180 + a)
x = g.copyTo(s.root); x.setPos(4.35, -3, -.2); x.setH(160)
s.look((0, -60, 4.5), (0, 0, 1.4), 7)
s.save(HERE + '/work/head.png')
s.clear(); x = h.copyTo(s.root); x.setH(180 + 0); x.setPos(-1.5, 0, 0); x = h.copyTo(s.root); x.setH(180 + 40); x.setPos(1.5, 0, 0)
s.look((0, -60, 3), (0, 0, 1.4), 3.4)
s.save(HERE + '/work/head_close.png')

