from owlgame import *
nodes = []
def clear():
    for n in nodes: n.hide(); n.detachNode()
    nodes.clear()
def grab(h):
    """film is 1600 x h output pixels, taken from the middle of the 2x window"""
    base.graphicsEngine.renderFrame(); base.graphicsEngine.renderFrame()
    img = PNMImage(); base.win.getScreenshot(img); img.removeAlpha()
    p = D + '/_row%d_%d.png' % (len(rows), h); img.write(Filename.fromOsSpecific(p)); clear(); return h
def full(items, width, h, gap):
    ortho(width); base.camera.setZ(h / 1600. * width / 2 - 0.25)
    for i, it in enumerate(items):
        hs, c, g, a = it[:4]; kw = it[4] if len(it) > 4 else {}
        blink = kw.pop('blink', 0); t = toon(hs, c, g, **kw); t.setPos((i - (len(items) - 1) / 2.) * gap, 0, 0); t.setH(a); nodes.append(t)
        if blink: t.closeEyes()
    return grab(h)
def heads(items, width, h, gap, dz=0.35):
    ortho(width); base.camera.setZ(dz * .72)
    for i, (hs, c, g, a, e) in enumerate(items):
        t = toon(hs, c, g); hd = t.find('**/1000/**/__Actor_head'); z = hd.getZ(base.render); x = hd.getX(base.render)
        t.setPos((i - (len(items) - 1) / 2.) * gap, 0, -z); t.setH(a); expr(t, e); nodes.append(t)
    return grab(h)
rows = []
S2 = dict(top=(0, 6, 0, 6), bot=(0, 18)); S3 = dict(top=(5, 12, 5, 12), bot=(4, 5))
rows.append(('Owl: front, three-quarter, side, back  |  skirt version with lashes (open and blinking)', full([('oss', 17, 'm', 180), ('oss', 17, 'm', 140), ('oss', 17, 'm', 270), ('oss', 17, 'm', 0), ('oss', 24, 'f', 180), ('oss', 24, 'f', 215, dict(blink=1))], 14.6, 440, 2.4)))
rows.append(('Head variants: short/short, short/long, long/short, long/long', heads([(h, 14, 'm', a, 'neutral') for h in ('oss', 'osl', 'ols', 'oll') for a in (180, 220)], 14.6, 250, 1.8)))
E = ('neutral', 'smile', 'laugh', 'angry', 'sad', 'surprise')
rows.append(('Expressions, short beak: neutral, smile, laugh, angry, sad, surprise', heads([('oss', 21, 'm', 190, e) for e in E], 12, 270, 1.95)))
rows.append(('Expressions, long beak', heads([('oll', 8, 'm', 218, e) for e in E], 12, 300, 1.95, 0.45)))
rows.append(('Three toon colours  |  line-up at true scale: cat, owl, duck, owl, bear (existing game models: cat, duck, bear)', full([('osl', 9, 'm', 200, dict(S2)), ('ols', 13, 'f', 180), ('oll', 5, 'm', 160, dict(S3)), ('css', 17, 'm', 180), ('oss', 21, 'm', 180), ('fss', 10, 'm', 180), ('ols', 4, 'm', 180), ('bss', 8, 'm', 180)], 18.0, 400, 2.2)))
import json
json.dump([r[0] for r in rows], open(D + '/_rows.json', 'w'))
