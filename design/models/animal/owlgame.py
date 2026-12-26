# renders the owl in the game's own ToonHead/Toon classes by patching the lookup tables in memory only
from common import *
from toontown.toon import Toon, ToonDNA, ToonHead
from toontown.toonbase import ToontownGlobals
from otp.otpbase import OTPGlobals
Toon.loadModels()
D = os.path.dirname(os.path.abspath(sys.argv[0]))
P = '/' + D.replace('\\', '/').replace(':', '')
P = '/' + P[1].lower() + P[2:]
vfs = VirtualFileSystem.getGlobalPtr()
vfs.mount(Filename(P), '/owlroot/phase_3/OWLDIR', 0)
getModelPath().appendDirectory('/owlroot')
ToonHead.HeadDict['o'] = '/OWLDIR/owl-heads-'
ToonHead.EyelashDict['o'] = '/OWLDIR/owl-lashes'
for t in ('ols', 'oss', 'osl', 'oll'):
    ToonDNA.toonHeadTypes.append(t)
    OTPGlobals.headHeightDict[t] = ToontownGlobals.headHeightDict[t] = 0.75 if t[1] == 'l' else 0.5
ToonDNA.toonSpeciesTypes.append('o')
for m in (OTPGlobals, ToontownGlobals):
    m.toonBodyScales['owl'] = 0.72; m.toonHeadScales['owl'] = Point3(1.0)
_ga = ToonDNA.ToonDNA.getAnimal
ToonDNA.ToonDNA.getAnimal = lambda self: 'owl' if self.head[0] == 'o' else _ga(self)
_gh = ToonHead.ToonHead.generateToonHead
FIX = {'ls': 'LongShort', 'ss': 'ShortShort', 'sl': 'ShortLong', 'll': 'LongLong'}
_gc = ToonHead.ToonHead.generateToonColor
def genColor(self, style):
    _gc(self, style)
    if style.head[0] == 'o': self.findAllMatches('**/ear?-*').setColor(style.getHeadColor())
ToonHead.ToonHead.generateToonColor = genColor
def genHead(self, copy, style, lods, forGui=0):
    if style.head[0] != 'o': return _gh(self, copy, style, lods, forGui)
    # run the bear branch with the owl file: same node layout, same variant rules
    real = style.head; keep = ToonHead.HeadDict['b'], ToonHead.EyelashDict['b']
    ToonHead.HeadDict['b'] = ToonHead.HeadDict['o']; ToonHead.EyelashDict['b'] = ToonHead.EyelashDict['o']
    style.head = 'b' + real[1:]
    try: return _gh(self, copy, style, ('1000',) if len(lods) == 1 else lods, forGui)
    finally:
        style.head = real; ToonHead.HeadDict['b'], ToonHead.EyelashDict['b'] = keep
ToonHead.ToonHead.generateToonHead = genHead

def head(h, color=17, g='m', gui=0):
    dna = ToonDNA.ToonDNA(); dna.newToonFromProperties(h, 'ms', 'm', g, color, 0, color, color, 1, 4, 1, 4, 2, 7)
    t = ToonHead.ToonHead(); t.setupHead(dna, 1); t.reparentTo(base.render); t.getGeomNode().setScale(1); return t
def expr(t, e):
    if e != 'neutral': getattr(t, 'show%sMuzzle' % e.capitalize())()
    if e == 'angry': t.angryEyes(); t.closeEyes(); t.openEyes()
    if e == 'sad': t.sadEyes(); t.closeEyes(); t.openEyes()
    if e == 'surprise': t.surpriseEyes()
def toon(h, color=17, g='m', torso=None, legs='m', top=(1, 4, 1, 4), bot=(2, 7)):
    dna = ToonDNA.ToonDNA(); dna.newToonFromProperties(h, torso or ('ms' if g == 'm' else 'md'), legs, g, color, 0, color, color, *top, *bot)
    t = Toon.Toon(); t.setDNA(dna); t.reparentTo(base.render); t.find('**/nametag3d').hide() if not t.find('**/nametag3d').isEmpty() else None
    t.pose('neutral', 1); return t
def ortho(w, h=None):
    lens = OrthographicLens(); lens.setFilmSize(w, h or w * 9 / 16.); lens.setNearFar(2, 40); base.cam.node().setLens(lens); base.camera.setPos(0, -15, 0)
