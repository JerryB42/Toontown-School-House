from panda3d.core import *
from direct.directnotify import DirectNotifyGlobal
from direct.gui.DirectGui import *

from toontown.toonbase import Controls
from toontown.toonbase import TTLocalizer

SECTIONS = (
    ('moving', ('forward', 'back', 'turn-left', 'turn-right', 'step-left', 'step-right', 'jump', 'sprint', 'auto-run')),
    ('camera', ('camera-view', 'look-up', 'look-down', 'camera-lock')),
    ('other', ('book', 'map', 'gags', 'tasks', 'friends', 'chat', 'pie', 'screenshot')),
    ('pages', Controls.PAGE_ACTIONS),
)


class ControlsTabPage(DirectFrame):
    """The Controls tab of the options page: every key, and the mouse camera."""
    notify = DirectNotifyGlobal.directNotify.newCategory('ControlsTabPage')

    Ink = (0.2, 0.1, 0, 1)
    Faded = (0.45, 0.38, 0.3, 1)
    KeyColor = (1, 1, 1, 1)
    WaitColor = (1, 0.85, 0.25, 1)
    LeftMargin = -0.74
    FirstRow = 0.33
    RowHeight = 0.094
    KeyX = (0.2, 0.555)
    LastRow = -0.335
    # The pages have one key each, in two columns: where the words and the key are.
    PageColumns = ((-0.76, -0.175), (0.05, 0.62))

    def __init__(self, parent=aspect2d):
        self._parent = parent
        DirectFrame.__init__(self, parent=parent, relief=None, pos=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0))
        self.section = 'moving'
        self.waiting = None
        self.sectionButtons = {}
        self.frames = {}
        self.keyButtons = {}
        self.load()

    def load(self):
        gui = loader.loadModel('phase_3/models/gui/quit_button')
        arrows = loader.loadModel('phase_3.5/models/gui/friendslist_gui')
        self.buttonImage = (gui.find('**/QuitBtn_UP'), gui.find('**/QuitBtn_DN'), gui.find('**/QuitBtn_RLVR'), gui.find('**/QuitBtn_UP'))
        self.arrowImage = (arrows.find('**/Horiz_Arrow_UP'), arrows.find('**/Horiz_Arrow_DN'), arrows.find('**/Horiz_Arrow_Rllvr'), arrows.find('**/Horiz_Arrow_UP'))
        for i, (section, actions) in enumerate(SECTIONS):
            self.sectionButtons[section] = self.makeButton(self, (-0.585 + 0.39 * i, 0, 0.455), 0.78, TTLocalizer.ControlsSections[section], self.setSection, [section], 0.052)
            self.sectionButtons[section]['image3_color'] = (0.55, 1, 0.45, 1)
            frame = self.frames[section] = DirectFrame(parent=self, relief=None)
            if section == 'pages':
                self.loadPages(frame, actions)
                continue
            height = min(self.RowHeight, (self.FirstRow - self.LastRow) / max(1, len(actions) - 1))
            for row, action in enumerate(actions):
                z = self.FirstRow - row * height
                self.makeLabel(frame, TTLocalizer.ControlsActions[action], z)
                for slot in range(2):
                    self.keyButtons[(action, slot)] = self.makeButton(frame, (self.KeyX[slot], 0, z), 0.72, '', self.askKey, [action, slot], 0.045)
        self.loadCamera(self.frames['camera'], len(SECTIONS[1][1]))
        self.message = DirectLabel(parent=self, relief=None, text='', text_scale=0.044, text_fg=self.Ink, text_wordwrap=33, text_align=TextNode.ACenter, textMayChange=1, pos=(0, 0, -0.45))
        self.classicButton = self.makeButton(self, (-0.42, 0, -0.62), 0.95, TTLocalizer.ControlsClassic, self.useSet, [Controls.CLASSIC, TTLocalizer.ControlsClassicDone], 0.05)
        self.wasdButton = self.makeButton(self, (0.1, 0, -0.62), 0.95, TTLocalizer.ControlsWASD, self.useSet, [Controls.WASD, TTLocalizer.ControlsWASDDone], 0.05)
        gui.removeNode()
        arrows.removeNode()

    def loadPages(self, frame, actions):
        half = (len(actions) + 1) // 2
        for i, action in enumerate(actions):
            wordsX, keyX = self.PageColumns[i // half]
            z = self.FirstRow - (i % half) * self.RowHeight
            self.makeLabel(frame, TTLocalizer.ControlsActions[action], z).setX(wordsX)
            self.keyButtons[(action, 0)] = self.makeButton(frame, (keyX, 0, z), 0.62, '', self.askKey, [action, 0], 0.045)

    def loadCamera(self, frame, row):
        z = self.FirstRow - row * self.RowHeight - 0.02
        self.makeLabel(frame, TTLocalizer.ControlsMouseCamera, z)
        self.mouseButton = self.makeButton(frame, (self.KeyX[0], 0, z), 0.72, '', self.toggleMouse, [], 0.045)
        z -= self.RowHeight
        self.speedLabel = self.makeLabel(frame, TTLocalizer.ControlsMouseSpeed, z)
        self.slower = DirectButton(parent=frame, relief=None, image=self.arrowImage, image3_color=Vec4(1, 1, 1, 0.4), scale=(-0.8, 0.8, 0.8), pos=(self.KeyX[0] - 0.11, 0, z + 0.012), command=self.changeSpeed, extraArgs=[-1])
        self.faster = DirectButton(parent=frame, relief=None, image=self.arrowImage, image3_color=Vec4(1, 1, 1, 0.4), scale=0.8, pos=(self.KeyX[0] + 0.11, 0, z + 0.012), command=self.changeSpeed, extraArgs=[1])
        self.speedText = DirectLabel(parent=frame, relief=None, text='', text_scale=0.055, text_fg=self.Ink, textMayChange=1, pos=(self.KeyX[0], 0, z - 0.004))
        z -= self.RowHeight
        self.flipLabel = self.makeLabel(frame, TTLocalizer.ControlsMouseFlip, z)
        self.flipButton = self.makeButton(frame, (self.KeyX[0], 0, z), 0.72, '', self.toggleFlip, [], 0.045)

    def makeLabel(self, parent, text, z):
        return DirectLabel(parent=parent, relief=None, text=text, text_scale=0.052, text_fg=self.Ink, text_align=TextNode.ALeft, pos=(self.LeftMargin, 0, z - 0.014))

    def makeButton(self, parent, pos, width, text, command, extraArgs, textScale):
        return DirectButton(parent=parent, relief=None, image=self.buttonImage, image_scale=(width, 1, 0.82), image3_color=Vec4(0.5, 0.5, 0.5, 0.5),
                            text=text, text_scale=textScale, text_pos=(0, -0.016), textMayChange=1, pos=pos, command=command, extraArgs=extraArgs)

    def enter(self):
        # Keys pressed here are answers, not chat.
        localAvatar.chatMgr.fsm.request('otherDialog')
        self.show()
        self.setSection(self.section)

    def exit(self):
        if self.isHidden():
            return
        self.stopAsking()
        self.hide()
        localAvatar.chatMgr.fsm.request('mainMenu')

    def unload(self):
        self.stopAsking()
        self.sectionButtons = {}
        self.frames = {}
        self.keyButtons = {}
        self._parent = None
        self.destroy()

    def setSection(self, section):
        messenger.send('wakeup')
        self.stopAsking()
        self.section = section
        for name, frame in self.frames.items():
            if name == section:
                frame.show()
                self.sectionButtons[name]['state'] = DGG.DISABLED
            else:
                frame.hide()
                self.sectionButtons[name]['state'] = DGG.NORMAL
        self.say()
        self.refresh()

    def say(self, text=None):
        if text is None:
            if self.section == 'camera':
                text = TTLocalizer.ControlsMouseHelp if base.controls.mouseCamera else TTLocalizer.ControlsMouseOffHelp
            elif self.section == 'pages':
                text = TTLocalizer.ControlsPagesHelp
            elif not base.controls.typeToChat():
                if any(base.controls.keys['chat']):
                    text = TTLocalizer.ControlsLettersUsed % base.controls.getActionKeyName('chat')
                else:
                    text = TTLocalizer.ControlsNoChatKey
            else:
                text = TTLocalizer.ControlsHelp
        self.message['text'] = text

    def refresh(self):
        controls = base.controls
        for (action, slot), button in self.keyButtons.items():
            key = controls.keys[action][slot]
            waiting = self.waiting == (action, slot)
            button['text'] = TTLocalizer.ControlsPressKey if waiting else controls.getKeyName(key)
            button['text_fg'] = self.Ink if key or waiting else self.Faded
            button['image_color'] = self.WaitColor if waiting else self.KeyColor
        self.classicButton['state'] = DGG.DISABLED if controls.isSet(Controls.CLASSIC) else DGG.NORMAL
        self.wasdButton['state'] = DGG.DISABLED if controls.isSet(Controls.WASD) else DGG.NORMAL
        self.mouseButton['text'] = TTLocalizer.ControlsOn if controls.mouseCamera else TTLocalizer.ControlsOff
        self.flipButton['text'] = TTLocalizer.ControlsOn if controls.mouseFlip else TTLocalizer.ControlsOff
        self.speedText['text'] = str(controls.mouseSpeed)
        on = controls.mouseCamera
        self.slower['state'] = DGG.NORMAL if on and controls.mouseSpeed > 1 else DGG.DISABLED
        self.faster['state'] = DGG.NORMAL if on and controls.mouseSpeed < controls.MaxMouseSpeed else DGG.DISABLED
        self.flipButton['state'] = DGG.NORMAL if on else DGG.DISABLED
        for widget in (self.speedLabel, self.speedText, self.flipLabel):
            widget.setAlphaScale(1.0 if on else 0.5)
            widget.setTransparency(TransparencyAttrib.MAlpha)

    # Keys

    def askKey(self, action, slot):
        messenger.send('wakeup')
        self.stopAsking()
        self.waiting = (action, slot)
        base.controls.catchKey(self.gotKey)
        self.say(TTLocalizer.ControlsAsk % TTLocalizer.ControlsActions[action])
        self.refresh()

    def stopAsking(self):
        if self.waiting:
            self.waiting = None
            base.controls.stopCatching()

    def gotKey(self, key):
        waiting, self.waiting = self.waiting, None
        if waiting is None:
            return
        action, slot = waiting
        controls = base.controls
        if key is None:
            self.say()
        elif key == 'backspace':
            controls.setKey(action, slot, '')
            self.say(TTLocalizer.ControlsCleared % TTLocalizer.ControlsActions[action])
        elif not controls.allowed(key):
            self.say(TTLocalizer.ControlsNotAllowed % controls.getKeyName(key))
        else:
            loser = controls.setKey(action, slot, key)
            if loser:
                self.say(TTLocalizer.ControlsTaken % (controls.getKeyName(key), TTLocalizer.ControlsActions[loser], TTLocalizer.ControlsActions[action]))
            else:
                self.say()
        self.refresh()

    def useSet(self, keys, text):
        messenger.send('wakeup')
        self.stopAsking()
        base.controls.useSet(keys)
        self.say(text)
        self.refresh()

    # The mouse

    def toggleMouse(self):
        base.controls.mouseCamera = not base.controls.mouseCamera
        self.mouseChanged()

    def toggleFlip(self):
        base.controls.mouseFlip = not base.controls.mouseFlip
        self.mouseChanged()

    def changeSpeed(self, step):
        base.controls.mouseSpeed = max(1, min(base.controls.MaxMouseSpeed, base.controls.mouseSpeed + step))
        self.mouseChanged()

    def mouseChanged(self):
        messenger.send('wakeup')
        self.stopAsking()
        base.controls.saveMouse()
        self.say()
        self.refresh()
