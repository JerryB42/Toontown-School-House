"""Offscreen Panda3D helper: real game Toons, real accessory placement, no sound.

Reads the project, never writes to it.
"""
import os
import sys

sys.dont_write_bytecode = True
PROJECT = r'C:\OtherProjects\ToonTownTesting'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT)

from panda3d.core import *

loadPrcFile(Filename.fromOsSpecific(PROJECT + r'\config\general.prc'))
loadPrcFileData('', '''
window-type offscreen
audio-library-name null
win-size 800 800
model-cache-dir
framebuffer-multisample 1
multisamples 4
notify-level warning
default-directnotify-level warning
texture-anisotropic-degree 4
want-new-anims 1
''')
_vfs = VirtualFileSystem.getGlobalPtr()
for _p in ['3', '3.5', '4', '5', '5.5', '6']:
    _vfs.mount(Filename.fromOsSpecific(PROJECT + r'\resources\phase_' + _p), Filename('/phase_' + _p), 0)

# our nine legs models shadow the stock ones, exactly as if they had been copied into phase_3
if os.path.isdir(HERE + '\\legs') and 'make_legs' not in sys.argv[0]:
    _vfs.mount(Filename.fromOsSpecific(HERE + '\\legs'), Filename('/phase_3/models/char'), 0)

import builtins


class _Game:
    name = 'toontown'
    process = 'client'


builtins.game = _Game()
from direct.showbase.ShowBase import ShowBase

base = ShowBase(windowType='offscreen')
base.setBackgroundColor(0.55, 0.62, 0.72, 1)

from toontown.toon import Toon, ToonDNA, AccessoryGlobals

Toon.loadModels = lambda *a, **k: None

LEFTHANDERS = None


def local(path):
    return Filename.fromOsSpecific(os.path.join(HERE, path))


def load_new(name):
    return loader.loadModel(local(name + '.bam'), noCache=True)


def make_toon(head='dls', torso='ms', legs='m', gender='m', color=None, bottom=None, top=0, topc=0):
    dna = ToonDNA.ToonDNA()
    c = color if color is not None else 11
    dna.newToonFromProperties(head, torso, legs, gender, c, 0, c, c, top, topc, 0, topc, bottom or 0, 2)
    toon = Toon.Toon()
    toon.setDNA(dna)
    toon.useLOD(1000)
    toon.findAllMatches('**/slippers;+s').stash()
    return toon


def _table(kind, idx, key):
    base_t, ext = {
        'hat': (AccessoryGlobals.HatTransTable, AccessoryGlobals.ExtendedHatTransTable),
        'glasses': (AccessoryGlobals.GlassesTransTable, AccessoryGlobals.ExtendedGlassesTransTable),
        'backpack': (AccessoryGlobals.BackpackTransTable, AccessoryGlobals.ExtendedBackpackTransTable),
    }[kind]
    t = ext.get(idx, {}).get(key) if idx else None
    return t or base_t[key]


def wear_new(toon, kind, geom, override=None):
    """Same steps as Toon.generateHat / generateGlasses / generateBackpack."""
    key = toon.style.torso[:1] if kind == 'backpack' else toon.style.head[:2]
    pos, hpr, scale = (override or {}).get(key) or _table(kind, None, key)
    geom.setPos(*pos)
    geom.setHpr(*hpr)
    geom.setScale(*scale)
    where = '**/def_joint_attachFlower' if kind == 'backpack' else '**/__Actor_head'
    for n in toon.findAllMatches(where):
        geom.instanceTo(n.attachNewNode(kind + 'Node'))


def wear_shoes_tex(toon, shape, texpath):
    for s in ('feet', 'boots_short', 'boots_long', 'shoes', 'slippers'):
        toon.findAllMatches('**/%s;+s' % s).stash()
    geoms = toon.findAllMatches('**/%s;+s' % shape)
    for g in geoms:
        g.unstash()
        tex = loader.loadTexture(texpath)
        tex.setMinfilter(Texture.FTLinearMipmapLinear)
        tex.setMagfilter(Texture.FTLinear)
        g.setTexture(tex, 1)


def wear_slippers(toon):
    wear_shoes_tex(toon, 'slippers', local('tt_t_chr_avt_acc_sho_raccoonSlippers.jpg'))


def shot(path, w, h):
    base.graphicsEngine.renderFrame()
    base.graphicsEngine.renderFrame()
    img = PNMImage()
    base.win.getScreenshot(img)
    img.write(Filename.fromOsSpecific(path))


class Studio:
    """Own offscreen buffer of any size with a fixed camera setup."""

    def __init__(self, w, h, bg=(0.60, 0.67, 0.76, 1), fov=22):
        self.w, self.h = w, h
        fb = FrameBufferProperties()
        fb.setRgbaBits(8, 8, 8, 8)
        fb.setDepthBits(24)
        fb.setMultisamples(4)
        self.buf = base.graphicsEngine.makeOutput(
            base.pipe, 'studio', -50, fb, WindowProperties.size(w, h),
            GraphicsPipe.BFRefuseWindow, base.win.getGsg(), base.win)
        self.buf.setClearColor(VBase4(*bg))
        self.tex = Texture()
        self.buf.addRenderTexture(self.tex, GraphicsOutput.RTMCopyRam)
        self.root = NodePath('studio')
        self.lens = PerspectiveLens()
        self.lens.setAspectRatio(w / h)
        self.lens.setFov(fov)
        self.lens.setNearFar(0.1, 500)
        self.cam = self.root.attachNewNode(Camera('c', self.lens))
        self.buf.makeDisplayRegion().setCamera(self.cam)

    def frame(self, np, h=0, p=-8, pad=1.12, center=None, size=None):
        """Look at np from heading h (0 = from +Y, i.e. a toon's face)."""
        import math
        a, b = np.getTightBounds(self.root)
        c = center or (a + b) / 2
        corners = [Point3(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]
        piv = NodePath('p')
        piv.reparentTo(self.root)
        piv.setPos(c)
        piv.setHpr(180 + h, p, 0)
        if size is None:
            rel = [piv.getRelativePoint(self.root, q) for q in corners]
            hw = max(abs(q[0]) for q in rel)
            hh = max(abs(q[2]) for q in rel)
            size = max(hh, hw / (self.w / self.h)) * 2 * pad
            depth = max(abs(q[1]) for q in rel)
        else:
            depth = 0
        dist = size / 2 / math.tan(math.radians(self.lens.getFov()[1] / 2)) + depth * 0.5
        self.cam.setPos(self.root.getRelativePoint(piv, (0, -dist, 0)))
        self.cam.setHpr(piv.getHpr(self.root))
        piv.removeNode()

    def grab(self, path=None):
        base.graphicsEngine.renderFrame()
        base.graphicsEngine.renderFrame()
        img = PNMImage()
        self.tex.store(img)
        if path:
            img.write(Filename.fromOsSpecific(path))
        return img


def hide_extras(toon):
    for pat in ('**/nametag*', '**/*shadow*', '**/drop*'):
        for n in toon.findAllMatches(pat):
            n.hide()


def tris(np):
    total = 0
    for gn in np.findAllMatches('**/+GeomNode'):
        for g in gn.node().getGeoms():
            for pr in g.getPrimitives():
                total += pr.decompose().getNumFaces()
    return total
