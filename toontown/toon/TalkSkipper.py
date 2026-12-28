"""Holding the jump key turns the pages of what somebody says to the player, so that a talk is over quickly."""
from direct.gui.DirectGui import DirectLabel
from direct.showbase.DirectObject import DirectObject
from direct.task import Task

from toontown.toonbase import TTLocalizer

HOLD_SECONDS = 0.35  # A short press does nothing, so nobody skips by accident.
PAGE_SECONDS = 0.22
HINT_SECONDS = 0.6  # A talk of one short page does not need a hint.


class TalkSkipper(DirectObject):
    def __init__(self):
        self.talker = None
        self.hint = None
        self.since = 0
        self.held = 0
        self.nextPage = 0

    def start(self, talker):
        """Somebody starts to say something with pages to the player."""
        self.talker = talker
        self.since = globalClock.getFrameTime()
        self.removeTask('talk-skipper')
        self.addTask(self.__watch, 'talk-skipper')

    def stop(self):
        self.talker = None
        self.removeTask('talk-skipper')
        if self.hint:
            self.hint.destroy()
            self.hint = None

    def __watch(self, task):
        if self.talker is None or not self.talker.isTalkingToPlayer():
            self.stop()
            return Task.done
        now = globalClock.getFrameTime()
        if self.hint is None and now > self.since + HINT_SECONDS:
            self.hint = DirectLabel(parent=base.a2dBottomCenter, relief=None, pos=(0, 0, 0.06), text=TTLocalizer.TalkSkipHint % base.controls.getActionKeyName('jump'),
                                    text_scale=0.05, text_fg=(1, 1, 1, 1), text_shadow=(0, 0, 0, 1))
            self.hint.setBin('gui-popup', 0)
        if not base.controls.isDown('jump'):
            self.held = 0
        elif not self.held:
            self.held = now
            self.nextPage = now + HOLD_SECONDS
        elif now >= self.nextPage:
            self.nextPage = now + PAGE_SECONDS
            self.talker.advancePageNumber()
        return Task.cont
