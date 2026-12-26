"""Fresh check, no project code: load every .bam from this folder only, find textures, look for holes / flipped faces.
Method: from 26 directions draw the model once normally (back faces hidden) and once with back faces painted magenta;
magenta that reaches the camera is a place where you would look through the surface."""
import glob, math, os, sys
sys.dont_write_bytecode = True
from panda3d.core import *
loadPrcFileData('', 'window-type offscreen\naudio-library-name null\nwin-size 256 256\nmodel-cache-dir\nnotify-level error')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from direct.showbase.ShowBase import ShowBase
b = ShowBase(windowType='offscreen')
b.setBackgroundColor(0, 0, 0, 1)
OLD = [r'C:\OtherProjects\ToonTownTesting\resources\phase_4\models\accessories\tt_m_chr_avt_acc_' + n + '.bam' for n in ('hat_flowerPot', 'msk_insectEyeGlasses', 'msk_alienGlasses', 'pac_flunky', 'pac_jetPack', 'pac_airplane')]
VirtualFileSystem.getGlobalPtr().mount(Filename.fromOsSpecific(r'C:\OtherProjects\ToonTownTesting\resources\phase_4'), Filename('/phase_4'), 0)
getModelPath().appendDirectory('/')


def count(np, two):
    b.graphicsEngine.renderFrame(); b.graphicsEngine.renderFrame()
    img = PNMImage(); b.win.getScreenshot(img)
    solid = back = 0
    for y in range(0, 256, 2):
        for x in range(0, 256, 2):
            r, g, bl = img.getXel(x, y)
            if r > .9 and g < .1 and bl > .9: back += 1
            elif g > .5: solid += 1
    return solid, back


for f in sorted(glob.glob(HERE + '/tt_m*.bam')) + OLD:
    m = b.loader.loadModel(Filename.fromOsSpecific(f), noCache=True)
    tx = [(t.getFilename().getBasename(), t.getXSize(), t.getYSize()) for t in m.findAllTextures()]
    n = sum(p.decompose().getNumFaces() for gn in m.findAllMatches('**/+GeomNode') for g in gn.node().getGeoms() for p in g.getPrimitives())
    root = b.render.attachNewNode('r')
    front, back = m.copyTo(root), m.copyTo(root)
    front.setTextureOff(100); front.setColor(0, 1, 0, 1, 100); front.setColorScaleOff(100)
    front.setDepthOffset(2)                       # paired front/back sheets are not holes
    back.setTextureOff(100); back.setColor(1, 0, 1, 1, 100); back.setAttrib(CullFaceAttrib.make(CullFaceAttrib.MCullCounterClockwise), 100)
    c = root.getBounds().getCenter(); r = root.getBounds().getRadius()
    worst, tot = (0, None), 0
    for h in range(0, 360, 45):
        for p in (-35, 0, 35):
            q = NodePath('q'); q.reparentTo(b.render); q.setPos(c); q.setHpr(h, p, 0)
            b.camera.setPos(b.render.getRelativePoint(q, (0, -r * 4.2, 0))); b.camera.lookAt(c); b.camLens.setFov(28); b.camLens.setNearFar(.05, 200)
            s_, k = count(root, 1); q.removeNode()
            pc = 100 * k / max(1, s_ + k); tot += pc / 24
            if pc > worst[0]: worst = (pc, (h, p))
    if worst[1] and worst[0] > 2:
        q = NodePath('q'); q.reparentTo(b.render); q.setPos(c); q.setHpr(worst[1][0], worst[1][1], 0); b.camera.setPos(b.render.getRelativePoint(q, (0, -r * 4.2, 0))); b.camera.lookAt(c); count(root, 1); im = PNMImage(); b.win.getScreenshot(im); im.write(Filename.fromOsSpecific(HERE + '/renders/hole_' + os.path.basename(f)[17:-4] + '.png'))
    root.removeNode()
    print(s_, '%-52s tris %3d geoms %d tex %s  see-through avg %.1f%% worst %.1f%% at %s' % (os.path.basename(f), n, len(m.findAllMatches('**/+GeomNode')), tx, tot, worst[0], worst[1]))
