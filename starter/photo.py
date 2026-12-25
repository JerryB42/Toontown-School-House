"""Takes the toon pictures for the launcher and the admin panel. toons.py runs this as its own program."""
import builtins
import json
import math
import os
import sys
import traceback
from pathlib import Path

from panda3d.core import (AntialiasAttrib, Camera, ConfigVariableList, Filename, FrameBufferProperties,
                          GraphicsOutput, GraphicsPipe, NodePath, PerspectiveLens, PNMImage, Point3, Texture,
                          VirtualFileSystem, WindowProperties, loadPrcFile, loadPrcFileData)

FACE, INK = (0x6f, 0x92, 0xd8), (0x12, 0x18, 0x42)
CARD, SHOWN, STAGE, HEAD = (178, 252), 180, (260, 236), 48  # A time card shows only the top of the toon.
POSES = (('bored', 40, 14), ('think', 25, 10), ('neutral', 0, 16), ('teleport', 5, 8), ('think', 25, -8))
SHARPER = 4  # Pictures are taken this many times bigger, then shrunk.


def startEngine():
    loadPrcFile('config/general.prc')
    loadPrcFile('config/dev.prc')
    loadPrcFileData('', 'window-type offscreen\naudio-library-name null\nmultisamples 4\n'
                        'framebuffer-multisample 1\ntexture-anisotropic-degree 16\nnotify-level error')
    for mount in ConfigVariableList('vfs-mount'):
        source, point = mount.split(' ')[:2]
        VirtualFileSystem.getGlobalPtr().mount(Filename(source), Filename(point), 0)
    from direct.showbase.ShowBase import ShowBase
    ShowBase()
    builtins.game = type('game', (), {'name': 'toontown', 'process': 'client'})()
    base.localAvatar = base.cr = None


class Studio:
    def __init__(self, percent):
        self.percent = percent
        self.lens = PerspectiveLens()
        self.lens.setNearFar(0.05, 1000)
        self.stage = NodePath('stage')
        self.stage.setAntialias(AntialiasAttrib.MMultisample)
        self.camera = self.stage.attachNewNode(Camera('studio', self.lens))
        self.views = {}

    def view(self, width, height):
        if (width, height) not in self.views:
            wanted = FrameBufferProperties()
            wanted.setRgbaBits(8, 8, 8, 0)
            wanted.setDepthBits(24)
            wanted.setMultisamples(4)
            buffer = base.graphicsEngine.makeOutput(
                base.pipe, 'studio', -100, wanted, WindowProperties.size(width, height),
                GraphicsPipe.BFRefuseWindow, base.win.getGsg(), base.win)
            texture = Texture()
            buffer.addRenderTexture(texture, GraphicsOutput.RTMCopyRam)
            buffer.makeDisplayRegion().setCamera(self.camera)
            self.views[width, height] = buffer, texture
        return self.views[width, height]

    def take(self, width, height, background, center, distance, fov):
        """A picture of what is on the stage, width by height in the window's own pixels."""
        big = width * SHARPER, height * SHARPER
        buffer, texture = self.view(*big)
        for other, _ in self.views.values():
            other.setActive(other is buffer)
        self.lens.setAspectRatio(width / height)
        self.lens.setMinFov(fov)
        self.camera.setPos(center[0], center[1] - distance, center[2] + distance * 0.06)
        self.camera.lookAt(center)
        buffer.setClearColor((*[part / 255 for part in background], 1))
        base.graphicsEngine.renderFrame()
        base.graphicsEngine.renderFrame()
        full = PNMImage()
        texture.store(full)
        small = PNMImage(width, height, 3)
        small.boxFilterFrom(0.5, full)
        return small

    def size(self, length):
        return round(length * self.percent / 100)

    def makeToon(self, look, pose, frame, turn):
        from toontown.toon import Toon
        dna, hat, glasses, backpack, shoes = look
        toon = Toon.Toon()
        toon.setDNAString(bytes.fromhex(dna))
        for wear, item in ((toon.setHat, hat), (toon.setGlasses, glasses), (toon.setBackpack, backpack),
                           (toon.setShoes, shoes)):
            if any(item):
                wear(*item)
        toon.useLOD(1000)
        toon.stopBlink()
        toon.stopLookAroundNow()
        toon.pose(pose, frame)
        toon.hideName()
        toon.nametag3d.detachNode()
        for shadow in toon.findAllMatches('**/*hadow*'):
            shadow.hide()
        toon.reparentTo(self.stage)
        toon.setPosHpr(0, 0, 0, 180 + turn, 0, 0)
        base.graphicsEngine.renderFrame()
        return toon

    def toon(self, look, card, stage):
        """The whole toon without a background, tired after a long night."""
        toon = self.makeToon(look, *POSES[int(card.name[:4], 16) % len(POSES)])
        low, high = toon.getTightBounds()
        center = Point3((low + high) * 0.5)
        for size, target in ((CARD, card), (STAGE, stage)):
            width, height = (self.size(length) for length in size)
            half = max((high[2] - low[2]) / 2, (high[0] - low[0]) / 2 * height / width) * 1.06
            distance = half / math.tan(math.radians(9)) + (high[1] - low[1]) / 2
            # The field of view belongs to the picture's short side.
            fov = 2 * math.degrees(math.atan(math.tan(math.radians(9)) * min(width / height, 1)))
            picture = self.cutOut(*[self.take(width, height, color, center, distance, fov)
                                    for color in ((0, 0, 0), (255, 255, 255))])
            if target is card:
                top = PNMImage(width, self.size(SHOWN), 4)
                top.copySubImage(picture, 0, 0, 0, 0)
                picture = top
            save(picture, target)
        toon.delete()

    def cutOut(self, black, white):
        """What looks the same on black and on white is solid. Everything else lets the background through."""
        width, height = black.getXSize(), black.getYSize()
        solid = [[1 - white.getGreen(x, y) + black.getGreen(x, y) for x in range(width)] for y in range(height)]
        shadow = PNMImage(width, height, 1)
        side, down = self.size(3), self.size(5)
        for y in range(down, height):
            for x in range(side, width):
                shadow.setGray(x, y, min(max(solid[y - down][x - side], 0), 1))
        shadow.gaussianFilter(self.size(3))
        picture = PNMImage(width, height, 4)
        for y in range(height):
            for x in range(width):
                part = min(max(solid[y][x], 0), 1)
                full = part + shadow.getGray(x, y) * 0.45 * (1 - part)
                if full > 0.004:
                    picture.setXel(x, y, *[min(value / full, 1) for value in black.getXel(x, y)])
                    picture.setAlpha(x, y, full)
        return picture

    def face(self, look, target):
        toon = self.makeToon(look, 'neutral', 0, 16)
        head = toon.find('**/__Actor_head')
        low, high = head.getTightBounds(self.stage)
        across = min(high[0] - low[0], (high[2] - low[2]) * 1.15)
        center = Point3((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2] + across * 0.47)
        size = self.size(HEAD)
        distance = across * 0.6 / math.tan(math.radians(9)) + (high[1] - low[1]) / 2
        picture = self.take(size, size, FACE, center, distance, 18)
        picture.addAlpha()
        middle, ring = (size - 1) / 2, 3 * self.percent / 100
        edge = size / 2 - 0.5
        for x in range(size):
            for y in range(size):
                away = math.hypot(x - middle, y - middle)
                ink = min(max(away - (edge - ring) + 0.5, 0), 1)
                picture.setAlpha(x, y, min(max(edge - away + 0.5, 0), 1))
                if ink:
                    old = picture.getXel(x, y)
                    picture.setXel(x, y, *[old[i] * (1 - ink) + INK[i] / 255 * ink for i in range(3)])
        save(picture, target)
        toon.delete()


def save(picture, target):
    unfinished = target.with_name('unfinished-' + target.name)
    picture.write(Filename.fromOsSpecific(str(unfinished)))
    os.replace(unfinished, target)


def main(jobs):
    jobs = json.loads(Path(jobs).read_text('utf-8'))
    startEngine()
    studio = Studio(jobs['percent'])
    for job in jobs['pictures']:
        try:
            studio.toon(job['look'], Path(job['card']), Path(job['stage']))
            studio.face(job['look'], Path(job['face']))
        except Exception:
            print('This toon could not be photographed: %s' % job, flush=True)
            traceback.print_exc()
    sys.stdout.flush()
    os._exit(0)


if __name__ == '__main__':
    main(sys.argv[1])
