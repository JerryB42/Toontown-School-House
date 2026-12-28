"""The player's ToonTasks on the screen: the pinned task on a scroll in the corner, an arrow that shows the way, and a message when a task is done."""
import math

from direct.directnotify import DirectNotifyGlobal
from direct.gui.DirectGui import DGG, DirectFrame, DirectLabel, DirectWaitBar
from direct.interval.IntervalGlobal import Func, LerpColorScaleInterval, LerpPosInterval, Parallel, Sequence, Wait
from direct.showbase.DirectObject import DirectObject
from panda3d.core import TextNode, TransparencyAttrib, Vec4

from toontown.hood import ZoneUtil
from toontown.quest import TaskGuide
from toontown.quest.TaskArrow import TaskArrow
from toontown.toonbase import TTLocalizer, ToontownGlobals


class TaskHelper(DirectObject):
    notify = DirectNotifyGlobal.directNotify.newCategory('TaskHelper')

    LookSeconds = 0.25
    WordSize, WhereSize = 0.042, 0.034
    White = Vec4(1, 1, 1, 1)
    Gold = Vec4(1, 0.9, 0.25, 1)
    # The same ink as on the ToonTasks in the book.
    Ink = Vec4(0.3, 0.25, 0.2, 1)
    Done = Vec4(0.08, 0.45, 0.1, 1)
    Shadow = (0, 0, 0, 1)

    def __init__(self, av):
        DirectObject.__init__(self)
        self.av = av
        self.finder = TaskGuide.Finder()
        # The task on the screen, as [its id, its reward]. The reward stays the same when a task goes on with its next part.
        self.pinned = self.__savedPin()
        self.wasDone = None
        self.messages = []
        self.messageTrack = None
        self.spot = None
        self.nextLook = 0
        book = loader.loadModel('phase_3.5/models/gui/stickerbook_gui')
        self.frame = DirectFrame(parent=base.a2dTopLeft, relief=None, pos=(0.03, 0, -0.14))
        self.paper = DirectFrame(parent=self.frame, relief=None, image=book.find('**/questCard'))
        book.removeNode()
        self.words = DirectLabel(parent=self.frame, relief=None, text='', text_align=TextNode.ALeft, text_scale=self.WordSize, text_fg=self.Ink,
                                 text_font=ToontownGlobals.getInterfaceFont(), text_wordwrap=14, textMayChange=1, pos=(0.065, 0, -0.1))
        self.where = DirectLabel(parent=self.frame, relief=None, text='', text_align=TextNode.ALeft, text_scale=self.WhereSize, text_fg=self.Ink,
                                 text_wordwrap=17, textMayChange=1)
        self.bar = DirectWaitBar(parent=self.frame, relief=DGG.SUNKEN, frameSize=(0, 1.9, -0.1, 0.1), borderWidth=(0.025, 0.025), scale=0.2,
                                 frameColor=(0.945, 0.875, 0.706, 1), barColor=(0.5, 0.7, 0.5, 1), text='', text_scale=0.16, text_pos=(0.95, -0.045),
                                 text_fg=(0.05, 0.14, 0.4, 1), text_align=TextNode.ACenter)
        self.arrow = TaskArrow()
        self.message = DirectFrame(parent=base.a2dTopCenter, relief=None, pos=(0, 0, -0.32))
        self.messageTitle = DirectLabel(parent=self.message, relief=None, text=TTLocalizer.TaskHelperDone, text_scale=0.1, text_fg=self.Gold,
                                        text_shadow=self.Shadow, text_font=ToontownGlobals.getSignFont())
        self.messageText = DirectLabel(parent=self.message, relief=None, text='', text_scale=0.055, text_fg=self.White, text_shadow=self.Shadow,
                                       text_wordwrap=24, textMayChange=1, pos=(0, 0, -0.09))
        self.message.setTransparency(TransparencyAttrib.MAlpha)
        self.doneSound = loader.loadSfx('phase_3.5/audio/sfx/tt_s_gui_sbk_cdrSuccess.ogg')
        self.frame.hide()
        self.message.hide()
        self.accept('questsChanged', self.tasksChanged)
        self.accept('comfort-changed', self.__lookNow)
        self.tasksChanged()
        taskMgr.add(self.__step, 'task-helper', sort=45)

    def destroy(self):
        self.ignoreAll()
        taskMgr.remove('task-helper')
        if self.messageTrack:
            self.messageTrack.pause()
            self.messageTrack = None
        self.arrow.giveBackPlace()
        for widget in (self.frame, self.arrow, self.message):
            widget.destroy()
        self.finder = self.av = self.spot = None

    def __write(self, task):
        """Writes this task on the paper, and makes the paper as big as that needs."""
        words, count, where = TaskGuide.describe(self.av, task)
        self.words['text'] = words
        self.words['text_fg'] = self.Done if TaskGuide.isDone(self.av, task) else self.Ink
        node = self.words.component('text0').textNode
        width, z = node.getWidth() * self.WordSize, -0.1 - node.getNumRows() * 0.044
        if where:
            self.where['text'] = where
            self.where.setPos(0.065, 0, z)
            self.where.show()
            node = self.where.component('text0').textNode
            width, z = max(width, node.getWidth() * self.WhereSize), z - node.getNumRows() * 0.036
        else:
            self.where.hide()
        amount = TaskGuide.progress(self.av, task)
        if amount:
            self.bar['range'], self.bar['value'] = amount[1], amount[0]
            self.bar['text'] = TTLocalizer.TaskHelperCount % amount
            self.bar.setPos(0.065, 0, z - 0.012)
            self.bar.show()
            z -= 0.055
        else:
            self.bar.hide()
        width, height = max(width, 0.4) + 0.13, -z + 0.045
        self.paper['image_scale'] = (width, 1, height)
        self.paper.setPos(width / 2, 0, -height / 2)

    # ---- the tasks

    def tasks(self):
        """In the order they came, so that a task keeps its row while it goes on."""
        return [list(task) for task in self.av.quests if TaskGuide.Quests.getQuest(task[0])]

    def tasksChanged(self):
        tasks = self.tasks()
        done = {task[0]: TaskGuide.isDone(self.av, task) for task in tasks}
        if self.wasDone is not None:
            for task in tasks:
                if done[task[0]] and self.wasDone.get(task[0]) is False:
                    self.messages.append(task)
        self.wasDone = done
        pinned = self.pinnedTask()
        if pinned:
            self.__write(pinned)
        messenger.send('task-pinned')
        self.__lookNow()

    def pinnedTask(self):
        """What the player pinned, or else a task that can be handed in, or the first one with a place."""
        tasks = self.tasks()
        if self.pinned:
            for same in (0, 3):
                for task in tasks:
                    if task[same] and task[same] == self.pinned[same // 3]:
                        return task
        withPlace = [task for task in tasks if TaskGuide.goalOf(self.av, task)]
        ready = [task for task in withPlace if TaskGuide.isDone(self.av, task)]
        return next(iter(ready or withPlace or tasks), None)

    def pin(self, task):
        """Puts this task on the screen, with the arrow to it."""
        messenger.send('wakeup')
        self.pinned = [task[0], task[3]]
        if base.settings:
            base.settings.updateSetting('pinned-tasks', str(self.av.doId), self.pinned)
        self.tasksChanged()

    def __savedPin(self):
        saved = base.settings.getOption('pinned-tasks', str(self.av.doId), None) if base.settings else None
        return saved if isinstance(saved, list) and len(saved) == 2 and all(isinstance(number, int) for number in saved) else None

    # ---- every frame

    def __lookNow(self, *args):
        self.nextLook = 0

    def __place(self):
        """The place, if the player walks around there and nothing else is on the screen."""
        playGame = getattr(base.cr, 'playGame', None)
        place = playGame.getPlace() if playGame else None
        if not place or not hasattr(place, 'fsm') or place.getState() != 'walk' or not self.av.tutorialAck or ZoneUtil.tutorialDict:
            return None
        chat = self.av.chatMgr.fsm.getCurrentState().getName()
        return place if chat in ('off', 'mainMenu') else None

    def __step(self, task):
        now = globalClock.getFrameTime()
        if now >= self.nextLook:
            self.nextLook = now + self.LookSeconds
            self.__look()
        if self.spot is not None:
            self.__turnArrow()
        return task.cont

    def __look(self):
        place, tasks, comfort = self.__place(), self.tasks(), base.comfort
        atHome = place is not None and place.__class__.__name__ in ('Estate', 'House', 'Party')
        if place and not atHome and tasks and comfort.isOn('task-tracker'):
            self.frame.show()
        else:
            self.frame.hide()
        self.spot = None
        if place and not atHome and tasks and comfort.isOn('task-arrow'):
            self.spot = self.finder.find(TaskGuide.goalOf(self.av, self.pinnedTask()))
        if self.spot is not None and (self.spot[0] - self.av.getPos(render)).length() > 7:
            self.arrow.appear(self.spot[1])
        else:
            self.spot = None
            if place and not self.arrow.isHidden():
                self.arrow.giveBackPlace()
            self.arrow.hide()
        if self.messageTrack:
            # Not over an open book.
            if place:
                self.message.show()
            else:
                self.message.hide()
        if self.messages and place and self.messageTrack is None:
            task = self.messages.pop(0)
            if comfort.isOn('task-done') and any(task[0] == other[0] for other in tasks):
                self.__showMessage(task)

    def __turnArrow(self):
        there = base.camera.getRelativePoint(render, self.spot[0]) - base.camera.getRelativePoint(render, self.av.getPos(render))
        self.arrow.turnTo(math.degrees(math.atan2(there[0], there[1])))

    # ---- done

    def __showMessage(self, task):
        words, count, where = TaskGuide.describe(self.av, task)
        self.messageText['text'] = '%s\n%s' % (words, where) if where else words
        base.playSfx(self.doneSound)
        self.message.show()
        self.messageTrack = Sequence(
            Parallel(LerpColorScaleInterval(self.message, 0.3, Vec4(1, 1, 1, 1), startColorScale=Vec4(1, 1, 1, 0)),
                     LerpPosInterval(self.message, 0.3, (0, 0, -0.32), startPos=(0, 0, -0.22), blendType='easeOut')),
            Wait(5),
            LerpColorScaleInterval(self.message, 0.6, Vec4(1, 1, 1, 0)),
            Func(self.__messageOver))
        self.messageTrack.start()

    def __messageOver(self):
        self.message.hide()
        self.messageTrack = None
