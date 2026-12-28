from panda3d.core import *
from direct.gui.DirectGui import *

from toontown.toonbase import Comfort
from toontown.toonbase import TTLocalizer


class ComfortTabPage(DirectFrame):
    """The Extras tab of the options page: how loud the game is, and the small helpers."""
    Ink = (0.2, 0.1, 0, 1)
    LeftMargin = -0.72
    FirstRow = 0.43
    RowHeight = 0.115
    ButtonX = 0.35

    def __init__(self, parent=aspect2d):
        DirectFrame.__init__(self, parent=parent, relief=None)
        self.switches = {}
        self.load()

    def load(self):
        gui = loader.loadModel('phase_3/models/gui/quit_button')
        image = (gui.find('**/QuitBtn_UP'), gui.find('**/QuitBtn_DN'), gui.find('**/QuitBtn_RLVR'))
        self.musicSlider, self.musicText = self.makeSlider(0, TTLocalizer.ExtrasMusic, image, self.musicMoved)
        self.soundSlider, self.soundText = self.makeSlider(1, TTLocalizer.ExtrasSounds, image, self.soundMoved)
        self.sprintButton = self.makeButton(TTLocalizer.ExtrasSprint, 2, image, self.nextSprintWay)
        for row, (name, usual) in enumerate(Comfort.SWITCHES, 3):
            self.switches[name] = self.makeButton(TTLocalizer.ExtrasSwitches[name], row, image, self.toggle, [name])
        self.hint = DirectLabel(parent=self, relief=None, text='', text_scale=0.044, text_fg=self.Ink, textMayChange=1, pos=(0, 0, -0.62))
        gui.removeNode()

    def makeLabel(self, text, row):
        return DirectLabel(parent=self, relief=None, text=text, text_scale=0.052, text_align=TextNode.ALeft, pos=(self.LeftMargin, 0, self.FirstRow - row * self.RowHeight - 0.014))

    def makeButton(self, text, row, image, command, extraArgs=[]):
        self.makeLabel(text, row)
        return DirectButton(parent=self, relief=None, image=image, image_scale=(0.7, 1, 0.95), text='', text_scale=0.052, text_pos=(0, -0.02), textMayChange=1,
                            pos=(self.ButtonX, 0, self.FirstRow - row * self.RowHeight), command=command, extraArgs=extraArgs)

    def makeSlider(self, row, text, image, command):
        self.makeLabel(text, row)
        z = self.FirstRow - row * self.RowHeight
        slider = DirectSlider(parent=self, range=(0, 100), value=100, pageSize=10, pos=(self.ButtonX, 0, z), scale=0.29, relief=DGG.SUNKEN, frameSize=(-1, 1, -0.08, 0.08), frameColor=(0.62, 0.45, 0.27, 1), borderWidth=(0.025, 0.025),
                              thumb_relief=None, thumb_image=image, thumb_image_scale=(0.85, 1, 3), command=command)
        words = DirectLabel(parent=self, relief=None, text='', text_scale=0.048, text_align=TextNode.ACenter, textMayChange=1, pos=(self.ButtonX + 0.4, 0, z - 0.014))
        return slider, words

    def enter(self):
        self.musicSlider['value'] = round(base.comfort.musicVolume * 100)
        self.soundSlider['value'] = round(base.comfort.soundVolume * 100)
        self.show()
        self.refresh()

    def exit(self):
        if self.isHidden():
            return
        # Written down once, and not for every step of the sliders.
        base.comfort.setMusicVolume(self.musicSlider['value'] / 100)
        base.comfort.setSoundVolume(self.soundSlider['value'] / 100)
        self.hide()

    def unload(self):
        self.switches = {}
        self.destroy()

    def musicMoved(self):
        base.comfort.setMusicVolume(self.musicSlider['value'] / 100, save=False)
        self.musicText['text'] = '%d%%' % round(self.musicSlider['value'])

    def soundMoved(self):
        base.comfort.setSoundVolume(self.soundSlider['value'] / 100, save=False)
        self.soundText['text'] = '%d%%' % round(self.soundSlider['value'])

    def toggle(self, name):
        messenger.send('wakeup')
        base.comfort.turn(name, not base.comfort.isOn(name))
        self.refresh()

    def nextSprintWay(self):
        messenger.send('wakeup')
        base.comfort.nextSprintWay()
        self.refresh()

    def refresh(self):
        way = base.comfort.sprintWay
        self.sprintButton['text'] = TTLocalizer.ExtrasSprintWays[way]
        keys = {'sprint': base.controls.getActionKeyName('sprint'), 'jump': base.controls.getActionKeyName('jump')}
        self.hint['text'] = '%s %s' % (TTLocalizer.ExtrasSprintHints[way] % keys, TTLocalizer.ExtrasHint % keys)
        for name, button in self.switches.items():
            button['text'] = TTLocalizer.ControlsOn if base.comfort.isOn(name) else TTLocalizer.ControlsOff
