from assemble import *
s = Shot(1600, 760); keep = []
def put(a, x, h, anim, f):
    keep.append(a); a.reparentTo(s.root); a.setPos(x, 0, 0); a.setH(180 + h); a.pose(anim, f); a.update()
for x, h, an, f in ((-9, 0, 'neutral', 10), (-5, 35, 'neutral', 10), (-1, 90, 'neutral', 10), (2.6, 180, 'neutral', 10), (6.5, 35, 'walk', 8), (10, -30, 'walk', 22)): put(burnout(), x, h, an, f)
s.look((0, -60, 4.6), (0, 0, 4.0), 9.6); s.save(HERE + '/work/pose.png')
s.look((-7, -30, 6.5), (-7, 0, 5.6), 6.6); s.save(HERE + '/work/neck.png')
s.look((-9, -30, 2.5), (-9, 0, 3), 5); s.save(HERE + '/work/hands.png')
