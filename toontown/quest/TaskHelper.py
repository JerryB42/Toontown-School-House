"""The player's ToonTasks on the screen: the pinned tasks on scrolls in the corner, an arrow that shows the way, and a message when a task is done."""
import math
import traceback

from direct.directnotify import DirectNotifyGlobal
from direct.gui.DirectGui import DGG, DirectFrame, DirectLabel, DirectWaitBar
from direct.interval.IntervalGlobal import Func, LerpColorScaleInterval, LerpPosInterval, Parallel, Sequence, Wait
from direct.showbase.DirectObject import DirectObject
from panda3d.core import TextNode, TransparencyAttrib, Vec4

from toontown.hood import ZoneUtil
from toontown.quest import TaskGuide
from toontown.quest.TaskArrow import TaskArrow, makeMark
from toontown.toonbase import TTLocalizer, ToontownGlobals


class TaskScroll(DirectFrame):
    """One pinned task on a piece of paper."""

    WordSize, WhereSize = 0.042, 0.034
    # The same ink as on the ToonTasks in the book.
    Ink = Vec4(0.3, 0.25, 0.2, 1)
    Done = Vec4(0.08, 0.45, 0.1, 1)

    def __init__(self, parent, card, clicked):
        DirectFrame.__init__(self, parent=parent, relief=None)
        self.task = None
        self.paper = DirectFrame(parent=self, relief=None, image=card)
        self.paper.bind(DGG.B1PRESS, lambda event: clicked(self.task))
        self.paper.bind(DGG.ENTER, self.__pointedAt, [True])
        self.paper.bind(DGG.EXIT, self.__pointedAt, [False])
        self.words = DirectLabel(parent=self, relief=None, text='', text_align=TextNode.ALeft, text_scale=self.WordSize, text_fg=self.Ink,
                                 text_font=ToontownGlobals.getInterfaceFont(), text_wordwrap=14, textMayChange=1, pos=(0.065, 0, -0.1))
        self.where = DirectLabel(parent=self, relief=None, text='', text_align=TextNode.ALeft, text_scale=self.WhereSize, text_fg=self.Ink,
                                 text_wordwrap=17, textMayChange=1)
        self.bar = DirectWaitBar(parent=self, relief=DGG.SUNKEN, frameSize=(0, 1.9, -0.1, 0.1), borderWidth=(0.025, 0.025), scale=0.2,
                                 frameColor=(0.945, 0.875, 0.706, 1), barColor=(0.5, 0.7, 0.5, 1), text='', text_scale=0.16, text_pos=(0.95, -0.045),
                                 text_fg=(0.05, 0.14, 0.4, 1), text_align=TextNode.ACenter)
        # On the one that the arrow leads to, when there are more.
        self.mark = makeMark()
        self.mark.reparentTo(self)
        self.hint = DirectLabel(parent=self, relief=None, text=TTLocalizer.TaskHelperPoint, text_align=TextNode.ALeft, text_scale=0.038,
                                text_fg=(1, 1, 1, 1), text_shadow=(0, 0, 0, 1))
        self.hint.hide()

    def write(self, av, task, marked, clickable):
        """Writes this task on the paper, and makes the paper as big as that needs. Returns its height."""
        self.task = task
        words, count, where = TaskGuide.describe(av, task)
        self.words['text'] = words
        self.words['text_fg'] = self.Done if TaskGuide.isDone(av, task) else self.Ink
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
        amount = TaskGuide.progress(av, task)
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
        self.paper['frameSize'] = (-width / 2, width / 2, -height / 2, height / 2)
        self.paper.setPos(width / 2, 0, -height / 2)
        self.paper['state'] = DGG.NORMAL if clickable else DGG.DISABLED
        self.hint.setPos(width + 0.03, 0, -height / 2 - 0.01)
        self.mark.setPos(width + 0.045, 0, -height / 2)
        if marked:
            self.mark.show()
        else:
            self.mark.hide()
        if marked or not clickable:
            self.hint.hide()
        return height

    def __pointedAt(self, isIt, event=None):
        if isIt and self.mark.isHidden():
            self.hint.show()
        else:
            self.hint.hide()


class TaskHelper(DirectObject):
    notify = DirectNotifyGlobal.directNotify.newCategory('TaskHelper')

    LookSeconds = 0.25
    White = Vec4(1, 1, 1, 1)
    Gold = Vec4(1, 0.9, 0.25, 1)
    Shadow = (0, 0, 0, 1)

    def __init__(self, av):
        DirectObject.__init__(self)
        self.av = av
        self.finder = TaskGuide.Finder()
        self.lost = set()  # The tasks whose place could not be found.
        # The tasks on the screen, each as [its id, its reward], or None if the player never chose. The reward stays the same when
        # a task goes on with its next part. The arrow leads to the first one.
        self.pinned = self.__savedPins()
        self.wasDone = None
        self.bottom = 0
        self.cellsTaken = []
        self.messages = []
        self.messageTrack = None
        self.spot = None
        self.nextLook = 0
        book = loader.loadModel('phase_3.5/models/gui/stickerbook_gui')
        self.frame = DirectFrame(parent=base.a2dTopLeft, relief=None, pos=(0.03, 0, -0.14))
        self.scrolls = [TaskScroll(self.frame, book.find('**/questCard'), self.pointTo) for _ in range(ToontownGlobals.MaxQuestCarryLimit)]
        book.removeNode()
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
        self.__giveBackCells()
        for widget in (self.frame, self.arrow, self.message):
            widget.destroy()
        self.finder = self.av = self.spot = None

    def __writeScrolls(self):
        pinned, first = self.pinnedTasks(), self.arrowTask()
        z = 0
        for i, scroll in enumerate(self.scrolls):
            if i < len(pinned):
                scroll.setPos(0, 0, z)
                z -= scroll.write(self.av, pinned[i], len(pinned) > 1 and pinned[i] == first, len(pinned) > 1) + 0.008
                scroll.show()
            else:
                scroll.hide()
        # They must not reach the Laff Meter.
        scale = min(1, 1.38 / max(0.01, -z))
        self.frame.setScale(scale)
        self.bottom = 0.14 - z * scale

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
        self.__writeScrolls()
        messenger.send('task-pinned')
        self.__lookNow()

    def __matches(self):
        """The pinned tasks that the player still has, with the one for the arrow first."""
        tasks, found = self.tasks(), []
        for pin in self.pinned or ():
            task = next((task for same in (0, 3) for task in tasks if task[same] and task[same] == pin[same // 3] and task not in found), None)
            if task:
                found.append(task)
        return found

    def __choice(self):
        """For a player who never pinned anything, or whose pinned tasks are all over: one that can be handed in, or the first with a place."""
        if self.pinned == []:
            return []  # The player wants none.
        tasks = self.tasks()
        withPlace = [task for task in tasks if TaskGuide.goalOf(self.av, task)]
        ready = [task for task in withPlace if TaskGuide.isDone(self.av, task)]
        return (ready or withPlace or tasks)[:1]

    def pinnedTasks(self):
        """In the same order as all tasks. There can be none."""
        found = self.__matches() or self.__choice()
        return [task for task in self.tasks() if task in found]

    def arrowTask(self):
        """The task that the arrow leads to, or None."""
        return next(iter(self.__matches() or self.__choice()), None)

    def togglePin(self, task):
        """Puts this task on the screen, with the arrow to it, or takes it off."""
        task, pinned = list(task), self.__matches() or self.__choice()
        same = [other for other in pinned if other[0] == task[0]]
        self.__savePins([other for other in pinned if other not in same] if same else [task] + pinned)

    def pointTo(self, task):
        """Of the pinned tasks, the arrow leads to this one now."""
        pinned = self.__matches()
        if task in pinned:
            self.__savePins([task] + [other for other in pinned if other != task])

    def __savePins(self, tasks):
        messenger.send('wakeup')
        self.pinned = [[task[0], task[3]] for task in tasks]
        if base.settings:
            base.settings.updateSetting('pinned-tasks', str(self.av.doId), self.pinned)
        self.tasksChanged()

    def __savedPins(self):
        """None for a player who never pinned anything."""
        def isPin(pin):
            return isinstance(pin, list) and len(pin) == 2 and all(isinstance(number, int) for number in pin)

        saved = base.settings.getOption('pinned-tasks', str(self.av.doId), None) if base.settings else None
        if isPin(saved):
            return [saved]  # From when there could only be one.
        return saved if isinstance(saved, list) and all(isPin(pin) for pin in saved) else None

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
        first = self.arrowTask()
        if place and not atHome and first and comfort.isOn('task-tracker'):
            # Names at the edge of the screen keep off the paper.
            taken = [cell for cell, reach in zip(reversed(base.leftCells), (0.65, 0.98, 1.32)) if self.bottom > reach]
            if self.frame.isHidden() or taken != self.cellsTaken:
                self.__giveBackCells()
                self.cellsTaken = taken
                base.setCellsAvailable(taken, 0)
            self.frame.show()
        else:
            if place:
                self.__giveBackCells()
            self.frame.hide()
        self.spot = None
        if place and not atHome and first and comfort.isOn('task-arrow'):
            self.spot = self.__findSpot(first)
        distance = (self.spot[0] - self.av.getPos(render)).length() if self.spot is not None else 0
        if distance > 7:
            self.arrow.appear(self.spot[1])
            self.arrow.setDistance(distance)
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

    def __findSpot(self, task):
        """A task whose place can not be found only has no arrow. It must never stop the game."""
        try:
            return self.finder.find(TaskGuide.goalOf(self.av, task))
        except Exception:
            if task[0] not in self.lost:
                self.lost.add(task[0])
                self.notify.warning('No arrow for task %s in zone %s:' % (task, self.av.zoneId))
                traceback.print_exc()
            return None

    def __giveBackCells(self):
        if self.cellsTaken:
            base.setCellsAvailable(self.cellsTaken, 1)
            self.cellsTaken = []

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
