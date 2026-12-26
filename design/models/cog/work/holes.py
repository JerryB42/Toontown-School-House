from assemble import *
s = Shot(800, 800, (1, 0, 1, 1), 1); h = loader.loadModel('burnout-head.bam'); x = h.copyTo(s.root)
out = PNMImage(1600, 1600)
for k, (hh, zc) in enumerate(((180, 3), (30, 22), (200, 22), (180, -14))):
    x.setH(hh); s.look((0, -40, zc), (0, 0, 1.4), 6 if k == 0 else 6)
    out.copySubImage(s.save(), (k % 2) * 800, (k // 2) * 800)
out.write(Filename.fromOsSpecific(HERE + '/work/holes.png'))
