"""Offscreen Panda3D render helpers. Reads game resources, writes only to this folder."""
import os, sys, math
from panda3d.core import (loadPrcFileData, Filename, NodePath, AmbientLight, DirectionalLight, Vec3, Vec4,
                          Point3, TextNode, PNMImage, AntialiasAttrib, GeomNode, CardMaker,
                          TransparencyAttrib, Texture)
RES = 'C:/OtherProjects/ToonTownTesting/resources'
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
loadPrcFileData('', f'''
window-type offscreen
audio-library-name null
model-cache-dir
model-path {RES}
model-path {Filename.fromOsSpecific(OUT)}
win-size 1600 1200
framebuffer-multisample 1
multisamples 8
notify-level-loader error
notify-level-warning error
textures-power-2 none
default-model-extension .bam
''')
from direct.showbase.ShowBase import ShowBase


def start(w=1600, h=1200, bg=(0.56, 0.62, 0.72)):
    loadPrcFileData('', f'win-size {w} {h}')
    base = ShowBase(windowType='offscreen')
    base.setBackgroundColor(*bg)
    base.render.setAntialias(AntialiasAttrib.MAuto)
    return base


def tris(np):
    n = 0
    for g in np.findAllMatches('**/+GeomNode'):
        for i in range(g.node().getNumGeoms()):
            for p in g.node().getGeom(i).decompose().getPrimitives():
                n += p.getNumPrimitives()
    return n


def lens_cam(base, fov=30):
    base.camLens.setFov(fov)
    base.camLens.setNearFar(0.05, 5000)


def shot(base, path):
    base.graphicsEngine.renderFrame()
    base.graphicsEngine.renderFrame()
    img = PNMImage()
    base.win.getScreenshot(img)
    img.write(Filename.fromOsSpecific(path))


def fit(np, size=1.0, hpr=(0, 0, 0)):
    """wrap a model so its bounds are centred and its largest side is `size`"""
    holder = NodePath('h')
    np.reparentTo(holder)
    np.setHpr(*hpr)
    b = np.getTightBounds(holder)
    if not b:
        return holder
    lo, hi = b
    c = (lo + hi) / 2
    s = size / max(max(hi - lo), 1e-6)
    out = NodePath('o')
    holder.reparentTo(out)
    holder.setScale(s)
    holder.setPos(-c * s)
    return out


def label(parent, text, pos, scale=0.1, color=(0.1, 0.1, 0.15, 1)):
    t = TextNode('t')
    t.setText(text)
    t.setAlign(TextNode.ACenter)
    t.setTextColor(*color)
    np = parent.attachNewNode(t)
    np.setScale(scale)
    np.setPos(*pos)
    np.setLightOff(10)
    np.setDepthTest(False); np.setDepthWrite(False); np.setBin('fixed', 50)
    return np


def grid(base, items, cols, cell=1.45, path=None, views=((35, 15),), size=1.1):
    """items: (label, NodePath)"""
    root = base.render.attachNewNode('grid')
    base.camLens.setFov(12)
    n = 0
    for name, np in items:
        for v in views:
            o = fit(np.copyTo(NodePath('x')), size, (0, 0, 0))
            spin = root.attachNewNode('s')
            o.reparentTo(spin)
            pitch = spin.attachNewNode('p')
            o.reparentTo(pitch)
            o.setH(v[0]); pitch.setP(v[1])
            cx, cz = n % cols, n // cols
            spin.setPos(cx * cell, 0, -cz * cell)
            if v == views[0]:
                label(root, name, (cx * cell, -1, -cz * cell - cell * .47), 0.075)
            n += 1
    rows = (n + cols - 1) // cols
    w, h = cols * cell, rows * cell
    asp = base.win.getXSize() / base.win.getYSize()
    H = max(h, w / asp)
    d = H / 2 / math.tan(math.radians(base.camLens.getVfov() / 2))
    base.camera.setPos((cols - 1) * cell / 2, -d, -(rows - 1) * cell / 2)
    base.camera.lookAt((cols - 1) * cell / 2, 0, -(rows - 1) * cell / 2)
    if path:
        shot(base, path)
    return root


def info(np):
    out = []
    for t in np.findAllTextures():
        out.append(f'{t.getFilename().getBasename()} {t.getXSize()}x{t.getYSize()}')
    lo, hi = np.getTightBounds()
    st = np.ls if False else None
    return tris(np), [round(x, 3) for x in lo], [round(x, 3) for x in hi], out
