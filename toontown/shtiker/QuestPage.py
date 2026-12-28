from panda3d.core import *
from . import ShtikerPage
from direct.gui.DirectGui import *
from toontown.quest import Quests
from toontown.quest import TaskGuide
from toontown.toontowngui import TTDialog
from toontown.toon import NPCToons
from toontown.hood import ZoneUtil
from toontown.toonbase import ToontownGlobals
from toontown.toonbase import TTLocalizer
from toontown.quest import QuestBookPoster
from direct.directnotify import DirectNotifyGlobal

class QuestPage(ShtikerPage.ShtikerPage):
    notify = DirectNotifyGlobal.directNotify.newCategory('QuestPage')

    def __init__(self):
        ShtikerPage.ShtikerPage.__init__(self)
        self.quests = {0: None,
         1: None,
         2: None,
         3: None}
        self.textRolloverColor = Vec4(1, 1, 0, 1)
        self.textDownColor = Vec4(0.5, 0.9, 1, 1)
        self.textDisabledColor = Vec4(0.4, 0.8, 0.4, 1)
        self.onscreen = 0
        self.lastQuestTime = globalClock.getRealTime()
        return

    def load(self):
        self.title = DirectLabel(parent=self, relief=None, text=TTLocalizer.QuestPageToonTasks, text_scale=0.12, textMayChange=0, pos=(0, 0, 0.6))
        questFramePlaceList = ((-0.45,
          0,
          0.25,
          0,
          0,
          0),
         (-0.45,
          0,
          -0.35,
          0,
          0,
          0),
         (0.45, 0, 0.25, 0, 0, 0),
         (0.45,
          0,
          -0.35,
          0,
          0,
          0))
        self.questFrames = []
        self.pinButtons = []
        gui = loader.loadModel('phase_3/models/gui/quit_button')
        for i in range(ToontownGlobals.MaxQuestCarryLimit):
            frame = QuestBookPoster.QuestBookPoster(reverse=i > 1, mapIndex=i + 1)
            frame.reparentTo(self)
            frame.setPosHpr(*questFramePlaceList[i])
            frame.setScale(1.06)
            frame.bind(DGG.B1CLICK, self.__clickedTask, [i])
            self.questFrames.append(frame)
            pin = DirectButton(parent=frame.questFrame, relief=None, image=(gui.find('**/QuitBtn_UP'), gui.find('**/QuitBtn_DN'), gui.find('**/QuitBtn_RLVR')), image_scale=(0.33, 1, 0.62), text=TTLocalizer.TaskPin, text_scale=0.032, text_pos=(0, -0.009), textMayChange=1, pos=(0.292, 0, -0.195), command=self.__pinTask, extraArgs=[i])
            pin.hide()
            self.pinButtons.append(pin)

        gui.removeNode()
        self.hint = DirectLabel(parent=self, relief=None, text=TTLocalizer.TaskTeleportHint, text_scale=0.045, text_fg=(0.3, 0.25, 0.2, 1), textMayChange=0, pos=(0, 0, -0.695))
        self.dialog = None
        self.accept('questsChanged', self.updatePage)
        self.accept('task-pinned', self.__showPins)
        return

    def acceptOnscreenHooks(self):
        self.accept(ToontownGlobals.QuestsHotkeyOn, self.showQuestsOnscreen)
        self.accept(ToontownGlobals.QuestsHotkeyOff, self.hideQuestsOnscreen)

    def ignoreOnscreenHooks(self):
        self.ignore(ToontownGlobals.QuestsHotkeyOn)
        self.ignore(ToontownGlobals.QuestsHotkeyOff)

    def unload(self):
        self.ignore('questsChanged')
        self.ignore('task-pinned')
        self.closeDialog()
        del self.title
        del self.hint
        del self.quests
        del self.questFrames
        del self.pinButtons
        loader.unloadModel('phase_3.5/models/gui/stickerbook_gui')
        ShtikerPage.ShtikerPage.unload(self)

    def clearQuestFrame(self, index):
        self.questFrames[index].clear()
        self.quests[index] = None
        return

    def fillQuestFrame(self, questDesc, index):
        self.questFrames[index].update(questDesc)
        self.quests[index] = questDesc

    def getLowestUnusedIndex(self):
        for i in range(ToontownGlobals.MaxQuestCarryLimit):
            if self.quests[i] == None:
                return i

        return -1

    def updatePage(self):
        self.notify.debug('updatePage()')
        newQuests = base.localAvatar.quests
        carryLimit = base.localAvatar.getQuestCarryLimit()
        for i in range(ToontownGlobals.MaxQuestCarryLimit):
            if i < carryLimit:
                self.questFrames[i].show()
            else:
                self.questFrames[i].hide()

        for index, questDesc in list(self.quests.items()):
            if questDesc is not None and list(questDesc) not in newQuests:
                self.clearQuestFrame(index)

        for questDesc in newQuests:
            newQuestDesc = tuple(questDesc)
            if newQuestDesc not in list(self.quests.values()):
                index = self.getLowestUnusedIndex()
                self.fillQuestFrame(newQuestDesc, index)

        for i, questDesc in self.quests.items():
            if questDesc:
                if self.canDeleteQuest(questDesc):
                    self.questFrames[i].setDeleteCallback(self.__deleteQuest)
                else:
                    self.questFrames[i].setDeleteCallback(None)
                self.questFrames[i].update(questDesc)
            else:
                self.questFrames[i].unbindMouseEnter()

        self.__showPins()
        messenger.send('questPageUpdated')
        return

    def enter(self):
        self.updatePage()
        ShtikerPage.ShtikerPage.enter(self)

    def exit(self):
        self.closeDialog()
        ShtikerPage.ShtikerPage.exit(self)

    # ---- the tasks that stay on the screen

    def __pinTask(self, index):
        questDesc = self.quests[index]
        if questDesc and base.localAvatar.taskHelper:
            base.localAvatar.taskHelper.togglePin(questDesc)

    def __showPins(self):
        helper = base.localAvatar.taskHelper
        pinned = [task[0] for task in helper.pinnedTasks()] if helper else []
        for i, button in enumerate(self.pinButtons):
            questDesc = self.quests[i]
            if not helper or not questDesc or self.onscreen or self.book.safeMode:
                button.hide()
                continue
            isPinned = questDesc[0] in pinned
            button['text'] = (TTLocalizer.TaskPinned, TTLocalizer.TaskUnpin, TTLocalizer.TaskUnpin) if isPinned else TTLocalizer.TaskPin
            button['image_color'] = (0.55, 1, 0.5, 1) if isPinned else (1, 1, 1, 1)
            button.show()

    # ---- clicking a task in the book

    def __clickedTask(self, index, event=None):
        questDesc = self.quests[index]
        if self.onscreen or self.dialog or not questDesc or self.book.safeMode or not self.book.entered:
            return
        av = base.localAvatar
        hood = TaskGuide.teleportHood(av, questDesc)
        if hood is None:
            self.__tell(TTLocalizer.TaskTeleportAnywhere)
            return
        name = TaskGuide.placeName(hood)
        here = TaskGuide.hereZone()
        if here - here % 100 == hood:
            self.__tell(TTLocalizer.TaskTeleportHere)
        elif hood not in av.getTeleportAccess() or hood not in base.cr.hoodMgr.getAvailableZones():
            self.__tell(TTLocalizer.TaskTeleportNotYet % name)
        else:
            self.__ask(TTLocalizer.TaskTeleportAsk % name, hood)

    def __tell(self, text):
        self.__open(text, TTDialog.Acknowledge, lambda answer: None)

    def __ask(self, text, hood):
        def answered(answer):
            if answer == 'ok':
                base.localAvatar.sendUpdate('checkTeleportAccess', [hood])
                self.doneStatus = {'mode': 'teleport', 'hood': hood}
                messenger.send(self.doneEvent)

        self.__open(text, TTDialog.TwoChoice, answered)

    def __open(self, text, style, callback):
        messenger.send('wakeup')

        def closed():
            answer = self.dialog.doneStatus
            self.closeDialog()
            callback(answer)

        self.acceptOnce('task-teleport-done', closed)
        self.dialog = TTDialog.TTGlobalDialog(doneEvent='task-teleport-done', message=text, style=style)
        self.dialog.show()

    def closeDialog(self):
        self.ignore('task-teleport-done')
        if self.dialog:
            self.dialog.cleanup()
            self.dialog = None

    def showQuestsOnscreenTutorial(self):
        self.setPos(0, 0, -0.2)
        self.showQuestsOnscreen()

    def showQuestsOnscreen(self):
        messenger.send('wakeup')
        timedif = globalClock.getRealTime() - self.lastQuestTime
        if timedif < 0.7:
            return
        self.lastQuestTime = globalClock.getRealTime()
        if self.onscreen or base.localAvatar.invPage.onscreen:
            return
        self.onscreen = 1
        for i in range(ToontownGlobals.MaxQuestCarryLimit):
            if hasattr(self.questFrames[i], 'mapIndex'):
                self.questFrames[i].mapIndex.show()

        self.updatePage()
        self.reparentTo(aspect2d)
        self.title.hide()
        self.hint.hide()
        self.show()

    def hideQuestsOnscreenTutorial(self):
        self.setPos(0, 0, 0)
        self.hideQuestsOnscreen()

    def hideQuestsOnscreen(self):
        if not self.onscreen:
            return
        self.onscreen = 0
        for i in range(ToontownGlobals.MaxQuestCarryLimit):
            if hasattr(self.questFrames[i], 'mapIndex'):
                self.questFrames[i].mapIndex.hide()

        self.reparentTo(self.book)
        self.title.show()
        self.hint.show()
        self.__showPins()
        self.hide()

    def canDeleteQuest(self, questDesc):
        return Quests.isQuestJustForFun(questDesc[0], questDesc[3]) and self.onscreen == 0

    def __deleteQuest(self, questDesc):
        base.localAvatar.d_requestDeleteQuest(questDesc)
