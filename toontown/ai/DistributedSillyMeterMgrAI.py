from direct.directnotify import DirectNotifyGlobal

from toontown.ai.DistributedPhaseEventMgrAI import DistributedPhaseEventMgrAI
from toontown.toonbase import GameBalance, ToontownGlobals

# The meter in Toon Hall has these steps: it climbs to TOP, stays there for the reward, and winds down after it.
TOP = 12
COOLING = 13
NUM_PHASES = 16
COOLING_SECONDS = 180
REST_SECONDS = 60


class DistributedSillyMeterMgrAI(DistributedPhaseEventMgrAI):
    """Every Cog that Toons defeat pushes the Silly Meter up. At the top, gags teach twice as much for a while."""
    notify = DirectNotifyGlobal.directNotify.newCategory('DistributedSillyMeterMgrAI')

    def __init__(self, air):
        DistributedPhaseEventMgrAI.__init__(self, air)
        self.numPhases = NUM_PHASES
        self.isRunning = True
        self.cogs = 0
        self.gaveReward = False

    def delete(self):
        taskMgr.remove(self.uniqueName('silly-meter'))
        DistributedPhaseEventMgrAI.delete(self)

    def cogsDefeated(self, amount):
        if not self.isRunning or self.curPhase >= TOP:
            return
        self.cogs += amount
        # The meter in the hall can only climb one step at a time.
        while self.cogs >= GameBalance.SILLY_COGS_PER_STEP and self.curPhase < TOP:
            self.cogs -= GameBalance.SILLY_COGS_PER_STEP
            self.__setPhase(self.curPhase + 1)
        if self.curPhase == TOP:
            self.__startReward()

    def __setPhase(self, phase):
        self.b_setCurPhase(phase)
        messenger.send('SillyMeterPhase', [phase])

    def __wait(self, seconds, then):
        taskMgr.doMethodLater(seconds, then, self.uniqueName('silly-meter'))

    def __startReward(self):
        self.cogs = 0
        holidays = self.air.holidayManager
        self.gaveReward = not holidays.isHolidayRunning(ToontownGlobals.MORE_XP_HOLIDAY)
        if self.gaveReward:
            holidays.startHoliday(ToontownGlobals.MORE_XP_HOLIDAY)
        self.__wait(60 * GameBalance.SILLY_REWARD_MINUTES, self.__endReward)

    def __endReward(self, task):
        if self.gaveReward:
            self.air.holidayManager.endHoliday(ToontownGlobals.MORE_XP_HOLIDAY)
        self.__setPhase(COOLING)
        self.__wait(COOLING_SECONDS, self.__rest)
        return task.done

    def __rest(self, task):
        self.b_setIsRunning(False)
        messenger.send('SillyMeterPhase', [NUM_PHASES])
        self.__wait(REST_SECONDS, self.__restart)
        return task.done

    def __restart(self, task):
        self.b_setCurPhase(0)
        self.b_setIsRunning(True)
        messenger.send('SillyMeterPhase', [0])
        return task.done
