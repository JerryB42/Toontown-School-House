import sys, os, builtins
os.chdir('C:/OtherProjects/ToonTownTesting')
sys.path.insert(0, 'C:/OtherProjects/ToonTownTesting')
sys.dont_write_bytecode = True
from panda3d.core import *
loadPrcFile('config/general.prc')
loadPrcFileData('', '''window-type offscreen
audio-library-name null
win-size 3200 1800
framebuffer-multisample 0
multisamples 0
framebuffer-srgb 0
want-pumpkin-heads 0
model-path /c/OtherProjects/ToonTownTesting/resources
default-model-extension .bam
notify-level warning
want-new-anims 1
sync-video 0
textures-power-2 none
''')
class game:
    name = 'toontown'
    process = 'client'
builtins.game = game()
from direct.showbase.ShowBase import ShowBase
base = ShowBase()
builtins.base = base
base.disableMouse()
base.setBackgroundColor(0.62, 0.74, 0.86)
from direct.interval.IntervalGlobal import *

def shot(path, scale=2):
    base.graphicsEngine.renderFrame()
    base.graphicsEngine.renderFrame()
    img = PNMImage()
    base.win.getScreenshot(img)
    img.removeAlpha()
    out = PNMImage(img.getXSize()//scale, img.getYSize()//scale)
    out.boxFilterFrom(0.5*1.0, img) if scale > 1 else None
    (out if scale > 1 else img).write(Filename.fromOsSpecific(path))

def lights():
    al = AmbientLight('al'); al.setColor((1, 1, 1, 1))
    n = base.render.attachNewNode(al); base.render.setLight(n)

