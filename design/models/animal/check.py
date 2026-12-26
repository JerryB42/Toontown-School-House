from owlgame import *
import subprocess
bad = 0
for lod in ('1000', '500', '250'):
    m = NodePath(Loader.getGlobalPtr().loadSync(Filename(P + '/owl-heads-%s.bam' % lod), LoaderOptions(LoaderOptions.LF_no_cache)))
    for t in m.findAllTextures(): print('CHECK tex', lod, t.getName(), t.getXSize(), t.getYSize(), t.getFullpath())
    for k in ('short', 'long'):
        # head + head-front must be one closed shell, every edge used once in each direction
        E = {}
        for n in ('head-' + k, 'head-front-' + k):
            g = m.find('**/' + n).node()
            for i in range(g.getNumGeoms()):
                ge = g.getGeom(i).decompose(); r = GeomVertexReader(ge.getVertexData(), 'vertex'); v = []
                while not r.isAtEnd(): q = r.getData3(); v.append(tuple(round(c, 4) for c in q))
                p = ge.getPrimitive(0)
                for q in range(p.getNumPrimitives()):
                    s = p.getPrimitiveStart(q); a = [v[p.getVertex(s + j)] for j in range(3)]
                    for j in range(3): E[(a[j], a[(j + 1) % 3])] = E.get((a[j], a[(j + 1) % 3]), 0) + 1
        openE = [e for e in E if E.get((e[1], e[0]), 0) != E[e]]
        print('CHECK shell', lod, k, 'edges', len(E) // 2, 'open or flipped', len(openE), openE[:4])
# anything seen from behind turns magenta
ortho(3.2); base.setBackgroundColor(0, 0, 0); worst = 0
for hs in ('oss', 'osl', 'ols', 'oll'):
    for e in ('neutral', 'smile', 'laugh', 'angry', 'sad', 'surprise'):
        t = toon(hs, 17, 'm'); expr(t, e); hd = t.find('**/1000/**/__Actor_head')
        t2 = hd.copyTo(base.render); t.detachNode(); t2.setPosHprScale(0, 0, 0, 0, 0, 0, 1, 1, 1)
        for n in t2.findAllMatches('**/eyes*') + t2.findAllMatches('**/*pupil*') + t2.findAllMatches('**/*open*') + t2.findAllMatches('**/*closed*'): n.hide()
        t3 = t2.copyTo(base.render); t3.setTextureOff(10); t3.setColor(1, 0, 1, 1, 10); t3.setAttrib(CullFaceAttrib.make(CullFaceAttrib.MCullCounterClockwise), 10)
        for hh in range(0, 360, 45):
            for pp in (-30, 0, 30):
                for x in (t2, t3): x.setHpr(hh, pp, 0)
                base.graphicsEngine.renderFrame(); base.graphicsEngine.renderFrame()
                im = PNMImage(); base.win.getScreenshot(im); im.removeAlpha(); s = PNMImage(400, 225); s.quickFilterFrom(im)
                c = sum(1 for yy in range(225) for xx in range(400) if s.getRed(xx, yy) > .8 and s.getGreen(xx, yy) < .15 and s.getBlue(xx, yy) > .8)
                if c > 3: print('CHECK backface', hs, e, hh, pp, c)
                worst = max(worst, c)
        t2.removeNode(); t3.removeNode()
print('CHECK worst backface pixels', worst)
