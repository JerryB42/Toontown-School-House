from assemble import *
def tris(np):
    return sum(q.decompose().getNumPrimitives() for gn in ([np] if np.node().isGeomNode() else []) + list(np.findAllMatches('**/+GeomNode')) for g in gn.node().getGeoms() for q in g.getPrimitives())
def mk(fn, s, x, h, an, f, y=0):
    a = fn(); a.reparentTo(s.root); a.setPos(x, y, 0); a.setH(180 + h); a.pose(an, f); a.update(); KEEP.append(a); return a
KEEP = []; BG = (.55, .68, .62, 1)
W = 1600
s1 = Shot(W, 640, BG)
for x, h in ((-7.2, 0), (-2.6, 35), (1.6, 90), (5.4, 180)): mk(burnout, s1, x, h, 'neutral', 10)
s1.look((-.6, -60, 4.6), (-.6, 0, 3.85), 7.7); A = s1.save(); s1.clear()
B = PNMImage(1000, 640)
for i, hh in enumerate((0, 38)):
    s2 = Shot(500, 640, BG); b = mk(burnout, s2, 0, hh, 'neutral', 10); p = b.find('**/joint_head').getPos(s2.root)
    s2.look((p[0] - .1, -40, p[2] + 2.0), (p[0] - .1, 0, p[2] + .98), 3.9); B.copySubImage(s2.save(), i * 500, 0); s2.clear()
s3 = Shot(600, 640, BG)
mk(burnout, s3, 0, 32, 'walk', 8); s3.look((0, -60, 4.6), (0, 0, 3.85), 7.7); C = s3.save(); s3.clear()
s4 = Shot(W, 720, BG)
for n, x in (('yesman', -8.4), ('downsizer', -4.4), (None, .2), ('headhunter', 4.6), ('bigcheese', 9.2)): 
    a = mk((lambda n=n: cog(n)) if n else burnout, s4, x, 12, 'neutral', 10)
    if n: a.setPlayRate(1, 'neutral')
s4.look((.4, -70, 6), (.4, 0, 4.7), 8.6); D = s4.save()
out = PNMImage(W, 640 + 640 + 720 + 16); out.fill(.16, .2, .19)
out.copySubImage(A, 0, 0); out.copySubImage(B, 0, 648); out.copySubImage(C, 1000, 648); out.copySubImage(D, 0, 1296)
out.write(Filename.fromOsSpecific(HERE + '/preview.png'))
a = burnout(); a.pose('neutral', 10); a.update(); print('height with flame', a.getTightBounds()[1][2], 'head joint z', a.find('**/joint_head').getPos(a)[2])
print('tris head', tris(loader.loadModel('burnout-head.bam')), 'mug', tris(loader.loadModel('burnout-mug.bam')), 'whole', tris(loader.loadModel('burnout.bam')))
