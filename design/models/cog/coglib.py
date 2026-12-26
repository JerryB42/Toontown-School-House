import sys, os
from panda3d.core import *
RES = 'C:/OtherProjects/ToonTownTesting/resources'
HERE = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
loadPrcFileData('', 'window-type offscreen\naudio-library-name null\nwin-size 64 64\nmodel-path %s\nmodel-path %s\ntextures-power-2 none\nmodel-cache-dir\nnotify-level-loader error\nsync-video 0\ndefault-model-extension .bam' % (Filename.fromOsSpecific(HERE), Filename.fromOsSpecific(RES)))
from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
base = ShowBase()
loader = base.loader
aSize, bSize, cSize = 6.06, 5.29, 4.14
POLY = {'c': (.95, .75, .75, 1), 'l': (.75, .75, .95, 1), 'm': (.65, .95, .85, 1), 's': (.95, .75, .95, 1)}
MED = {'c': (0.863, 0.776, 0.769, 1.0), 's': (0.843, 0.745, 0.745, 1.0), 'l': (0.749, 0.776, 0.824, 1.0), 'm': (0.749, 0.769, 0.749, 1.0)}
ICON = {'c': 'CorpIcon', 's': 'SalesIcon', 'l': 'LegalIcon', 'm': 'MoneyIcon'}
COGS = {
 'yesman': ('a', 'c', 4.125, ['yesman'], None, None),
 'headhunter': ('a', 'c', 6.5, ['headhunter'], None, None),
 'bigcheese': ('a', 'c', 7.0, ['bigcheese'], None, (.75, .95, .75, 1)),
 'pennypincher': ('a', 'm', 3.55, ['pennypincher'], None, (1, .5, .6, 1)),
 'numbercruncher': ('a', 'm', 5.25, ['numbercruncher'], None, None),
 'twoface': ('a', 's', 5.25, ['twoface'], None, None),
 'legaleagle': ('a', 'l', 7.125, ['legaleagle'], None, (.25, .25, .5, 1)),
 'bigwig': ('a', 'l', 7.0, ['bigwig'], None, None),
 'backstabber': ('a', 'l', 4.5, ['backstabber'], None, None),
 'pencilpusher': ('b', 'c', 3.35, ['pencilpusher'], None, None),
 'downsizer': ('b', 'c', 4.5, ['beancounter'], None, None),
 'flunky': ('c', 'c', 4.0, ['flunky', 'glasses'], None, None),
 'corporateraider': ('c', 'c', 6.75, ['flunky'], 'corporate-raider.jpg', (.85, .55, .55, 1)),
}
def body(bt, dept, scale, hand, clothes=None):
    p = 4 if bt != 'c' else 3.5
    U = bt.upper()
    a = Actor('phase_3.5/models/char/suit%s-mod' % U, {'walk': 'phase_%s/models/char/suit%s-walk' % (p, U), 'neutral': 'phase_%s/models/char/suit%s-neutral' % (p, U),
        'smile': 'phase_5/models/char/suit%s-smile' % U, 'victory': 'phase_4/models/char/suit%s-victory' % U, 'glower': 'phase_5/models/char/suit%s-glower' % U})
    c = clothes or {k: 'phase_3.5/maps/%s_%s.jpg' % (dept, k) for k in ('blazer', 'leg', 'sleeve')}
    for node, k in (('torso', 'blazer'), ('arms', 'sleeve'), ('legs', 'leg')):
        t = loader.loadTexture(c[k]); t.setMinfilter(Texture.FTLinearMipmapLinear); t.setMagfilter(Texture.FTLinear)
        a.find('**/' + node).setTexture(t, 1)
    a.find('**/hands').setColor(*hand)
    a.getGeomNode().setScale(scale / {'a': aSize, 'b': bSize, 'c': cSize}[bt])
    ic = loader.loadModel('phase_3/models/gui/cog_icons').find('**/' + ICON[dept]).copyTo(a.find('**/joint_attachMeter'))
    ic.setPosHprScale(.02, .05, .04, 180, 0, 0, .51, .51, .51); ic.setColor(*MED[dept])
    return a
def cog(name):
    bt, dept, sc, heads, tex, hand = COGS[name]
    a = body(bt, dept, sc, hand or POLY[dept])
    hm = loader.loadModel('phase_%s/models/char/suit%s-heads' % (4 if bt != 'c' else 3.5, bt.upper()))
    a.heads = []
    for h in heads:
        for n in hm.findAllMatches('**/' + h):
            i = a.instance(n, 'modelRoot', 'joint_head')
            if tex: i.setTexture(loader.loadTexture('phase_3.5/maps/' + tex), 1)
            a.heads.append(i)
    return a
class Shot:
    def __init__(s, w, h, bg=(.55, .68, .62, 1), ss=2):
        s.w, s.h, s.ss = w, h, ss
        fb = FrameBufferProperties(); fb.setRgbaBits(8, 8, 8, 8); fb.setDepthBits(24); fb.setMultisamples(4)
        s.buf = base.graphicsEngine.makeOutput(base.pipe, 'shot', 0, fb, WindowProperties.size(w * ss, h * ss), GraphicsPipe.BFRefuseWindow, base.win.getGsg(), base.win)
        s.buf.setClearColor(bg)
        s.root = NodePath('root')
        s.lens = PerspectiveLens(); s.lens.setAspectRatio(w / h); s.lens.setFov(20)
        s.cam = s.root.attachNewNode(Camera('c', s.lens))
        s.dr = s.buf.makeDisplayRegion(); s.dr.setCamera(s.cam)
        s.tex = Texture(); s.buf.addRenderTexture(s.tex, GraphicsOutput.RTMCopyRam)
        s.root.setAntialias(AntialiasAttrib.MAuto)
        s.root.setShaderOff()
    def look(s, pos, at, fov=20):
        s.lens.setMinFov(fov); s.lens.setNearFar(.1, 500); s.cam.setPos(*pos); s.cam.lookAt(*at)
    def save(s, path=None):
        base.graphicsEngine.renderFrame(); base.graphicsEngine.renderFrame()
        im = PNMImage(); s.tex.store(im)
        out = PNMImage(s.w, s.h); out.boxFilterFrom(s.ss / 2 * .5, im) if s.ss > 1 else out.copyFrom(im)
        if path: out.write(Filename.fromOsSpecific(path))
        return out
    def clear(s):
        for c in s.root.getChildren():
            if c != s.cam: c.removeNode()
    def close(s):
        base.graphicsEngine.removeWindow(s.buf)
