from direct.gui.DirectGui import *
from direct.interval.IntervalGlobal import LerpPosHprScaleInterval
from panda3d.core import *
from toontown.toonbase import ToontownTimer
from toontown.toonbase import ToontownGlobals
from toontown.toonbase import ToontownBattleGlobals
from toontown.toonbase import TTLocalizer

class TrackPoster(DirectFrame):
    """A scroll about one gag track. It comes a bit closer when the mouse is on it."""
    normalTextColor = (0.3, 0.25, 0.2, 1)
    starColor = (1, 0.66, 0.1, 1)
    noStarColor = (0.8, 0.73, 0.58, 1)
    # Out of five: how strong it is (Lure does no damage), and its accuracy, from AvPropAccuracy.
    marks = {ToontownBattleGlobals.HEAL_TRACK: (3, 4),
     ToontownBattleGlobals.TRAP_TRACK: (4, 5),
     ToontownBattleGlobals.LURE_TRACK: (0, 3),
     ToontownBattleGlobals.SOUND_TRACK: (2, 5),
     ToontownBattleGlobals.THROW_TRACK: (3, 4),
     ToontownBattleGlobals.SQUIRT_TRACK: (2, 5),
     ToontownBattleGlobals.DROP_TRACK: (5, 2)}

    def __init__(self, trackId, callback):
        DirectFrame.__init__(self, relief=None)
        self.initialiseoptions(TrackPoster)
        self.moving = None
        self.place = Point3(0, 0, 0)
        font = ToontownGlobals.getInterfaceFont()
        bookModel = loader.loadModel('phase_3.5/models/gui/stickerbook_gui')
        icons = loader.loadModel('phase_3.5/models/gui/inventory_icons')
        buttons = loader.loadModel('phase_3.5/models/gui/inventory_gui')
        guiButton = loader.loadModel('phase_3/models/gui/quit_button')
        gags = [icons.find('**/' + name) for name in ToontownBattleGlobals.AvPropsNew[trackId]]
        self.poster = DirectFrame(parent=self, relief=None, state=DGG.NORMAL, image=bookModel.find('**/questCard'), image_scale=(0.62, 1, 1.22))
        self.poster.bind(DGG.WITHIN, self.comeCloser)
        self.poster.bind(DGG.WITHOUT, self.goBack)
        color = ToontownBattleGlobals.TrackColors[trackId]
        dark = trackId == ToontownBattleGlobals.SOUND_TRACK
        self.nameLabel = DirectFrame(parent=self.poster, relief=None, image=buttons.find('**/InventoryButtonUp'), image_scale=(2.75, 1, 1.05), image_color=(color[0], color[1], color[2], 1), text=ToontownBattleGlobals.Tracks[trackId].title(), text_font=font, text_fg=(1, 1, 1, 1) if dark else (0.12, 0.1, 0.1, 1), text_scale=0.075, text_pos=(0, -0.023), textMayChange=0, pos=(0, 0, 0.41))
        self.pictureFrame = DirectFrame(parent=self.poster, relief=None, image=bookModel.find('**/questPictureFrame'), image_scale=0.3, image_color=(0.45, 0.8, 0.45, 1), geom=gags[0], geom_scale=1.4, pos=(0, 0, 0.202))
        self.otherGags = [DirectFrame(parent=self.poster, relief=None, geom=gag, geom_scale=0.5, pos=(-0.2125 + i * 0.085, 0, 0.012)) for i, gag in enumerate(gags[1:7])]
        help = (TTLocalizer.TrackChoiceGuiHEAL, TTLocalizer.TrackChoiceGuiTRAP, TTLocalizer.TrackChoiceGuiLURE, TTLocalizer.TrackChoiceGuiSOUND, '', '', TTLocalizer.TrackChoiceGuiDROP)[trackId]
        self.helpText = DirectFrame(parent=self.poster, relief=None, text=help, text_font=font, text_fg=self.normalTextColor, text_scale=0.044, text_align=TextNode.ACenter, text_wordwrap=11.2, textMayChange=0, pos=(0, 0, -0.077))
        strong = TTLocalizer.TrackChoiceGuiHeals if trackId == ToontownBattleGlobals.HEAL_TRACK else TTLocalizer.TrackChoiceGuiDamage
        self.markLabels = [self.__mark(font, *line) for line in zip((strong, TTLocalizer.TrackChoiceGuiAccuracy), self.marks[trackId], (-0.262, -0.315))]
        self.chooseButton = DirectButton(parent=self.poster, relief=None, image=(guiButton.find('**/QuitBtn_UP'), guiButton.find('**/QuitBtn_DN'), guiButton.find('**/QuitBtn_RLVR')), image_scale=(0.62, 1, 1), text=TTLocalizer.TrackChoiceGuiChoose, text_font=font, text_scale=0.055, text_pos=(0, -0.017), command=callback, extraArgs=[trackId], pos=(0, 0, -0.405))
        for model in (bookModel, icons, buttons, guiButton):
            model.removeNode()

    def __mark(self, font, name, count, z):
        label = DirectFrame(parent=self.poster, relief=None, text=name, text_font=font, text_fg=self.normalTextColor, text_scale=0.041, text_align=TextNode.ALeft, textMayChange=0, pos=(-0.212, 0, z))
        texture = loader.loadTexture('phase_3.5/maps/track_star.png')
        texture.setMinfilter(SamplerState.FTLinearMipmapLinear)
        for i in range(5):
            card = CardMaker('star')
            card.setFrame(-0.0215, 0.0215, -0.0215, 0.0215)
            star = label.attachNewNode(card.generate())
            star.setPos(0.228 + i * 0.043, 0, 0.012)
            star.setTexture(texture)
            star.setTransparency(TransparencyAttrib.MAlpha)
            star.setColor(*(self.starColor if i < count else self.noStarColor))
        return label

    def setPlace(self, x, z):
        self.place = Point3(x, 0, z)
        self.setPos(self.place)

    def __move(self, up, scale):
        if self.moving:
            self.moving.pause()
        self.moving = LerpPosHprScaleInterval(self, 0.12, self.place + Vec3(0, 0, up), Vec3(0, 0, 0), scale, blendType='easeOut')
        self.moving.start()

    def comeCloser(self, event = None):
        self.reparentTo(self.getParent())
        self.__move(0.05, 1.08)

    def goBack(self, event = None):
        self.__move(0, 1)

    def destroy(self):
        if self.moving:
            self.moving.pause()
            self.moving = None
        DirectFrame.destroy(self)


class TrackChoiceGui(DirectFrame):
    """A row of scrolls, one for each gag track that the Toon can still get."""
    between = 0.66

    def __init__(self, tracks, timeout):
        DirectFrame.__init__(self, relief=None)
        self.initialiseoptions(TrackChoiceGui)
        # The shop behind the scrolls gets a little darker, so they are easy to read.
        self.shade = DirectFrame(parent=self, relief=DGG.FLAT, frameSize=(-9, 9, -9, 9), frameColor=(0, 0, 0, 0.35))
        self.title = DirectLabel(parent=self, relief=None, text=TTLocalizer.TrackChoiceGuiTitle, text_font=ToontownGlobals.getSignFont(), text_fg=(1, 0.85, 0.2, 1), text_shadow=(0, 0, 0, 1), text_scale=0.14, textMayChange=0, pos=(0, 0, 0.74))
        guiButton = loader.loadModel('phase_3/models/gui/quit_button')
        self.cancelButton = DirectButton(parent=self, relief=None, image=(guiButton.find('**/QuitBtn_UP'), guiButton.find('**/QuitBtn_DN'), guiButton.find('**/QuitBtn_RLVR')), image_scale=(0.8, 1, 1.15), text=TTLocalizer.TrackChoiceGuiCancel, text_font=ToontownGlobals.getInterfaceFont(), pos=(0.22, 0, -0.8), text_scale=0.065, text_pos=(0, -0.021), command=self.chooseTrack, extraArgs=[-1])
        guiButton.removeNode()
        self.timer = ToontownTimer.ToontownTimer()
        self.timer.reparentTo(self)
        self.timer.setScale(0.36)
        self.timer.setPos(-0.2, 0, -0.8)
        # More to read, more time. The shopkeeper waits for a minute.
        self.timer.countdown(timeout * 2 if len(tracks) > 2 else timeout, self.timeout)
        self.trackChoicePosters = []
        self.row = self.attachNewNode('row')
        for i, trackId in enumerate(tracks):
            tp = TrackPoster(trackId, self.chooseTrack)
            tp.reparentTo(self.row)
            tp.setPlace((i - (len(tracks) - 1) / 2.0) * self.between, -0.02)
            self.trackChoicePosters.append(tp)

        self.accept('aspectRatioChanged', self.fitScreen)
        self.fitScreen()

    def fitScreen(self):
        """Narrow windows get smaller scrolls, so all of them are on the screen."""
        wide = len(self.trackChoicePosters) * self.between + 0.06
        self.row.setScale(min(1, 2 * min(base.getAspectRatio(), 1.9) / wide))

    def chooseTrack(self, trackId):
        self.timer.stop()
        messenger.send('chooseTrack', [trackId])

    def timeout(self):
        messenger.send('chooseTrack', [-1])

    def destroy(self):
        self.ignore('aspectRatioChanged')
        for poster in self.trackChoicePosters:
            poster.destroy()
        self.trackChoicePosters = []
        DirectFrame.destroy(self)
