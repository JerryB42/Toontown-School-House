"""Things that happen in town without an admin: Cog invasions, the yearly holidays and their fireworks."""
import random

from direct.directnotify import DirectNotifyGlobal
from direct.task import Task

from toontown.ai import WorldActions
from toontown.suit import SuitDNA
from toontown.toonbase import GameBalance, ToontownGlobals

CHECK_SECONDS = 60
# The yearly holidays that do something here, and the fireworks that go with two others.
YEARLY = (ToontownGlobals.VALENTINES_DAY, ToontownGlobals.HALLOWEEN_PROPS, ToontownGlobals.WINTER_DECORATIONS,
          ToontownGlobals.WINTER_CAROLING)
FIREWORKS = (ToontownGlobals.JULY4_FIREWORKS, ToontownGlobals.NEWYEARS_FIREWORKS)


def isDuring(start, end, now):
    """Whether now is between two [month, day, hour, minute] dates, also when that runs past New Year."""
    now = [now.month, now.day, now.hour, now.minute]
    if start <= end:
        return start <= now <= end
    return now >= start or now <= end


class TownEventsAI:
    notify = DirectNotifyGlobal.directNotify.newCategory('TownEventsAI')

    def __init__(self, air):
        self.air = air
        self.started = set()
        self.lastFireworksHour = None

    def start(self):
        taskMgr.add(self.__checkCalendar, 'town-events-calendar')
        self.__planInvasion()

    def stop(self):
        taskMgr.remove('town-events-calendar')
        taskMgr.remove('town-events-invasion')

    def __planInvasion(self):
        if GameBalance.RANDOM_INVASIONS:
            taskMgr.doMethodLater(60 * random.uniform(*GameBalance.INVASION_PEACE), self.__invade, 'town-events-invasion')

    def __invade(self, task):
        # Nobody there to see it, or one is already on: try again later.
        if self.air.getNumPlayers() and not self.air.suitInvasionManager.getInvading():
            cog = random.choice(SuitDNA.suitHeadTypes)
            amount = random.randint(*GameBalance.INVASION_COGS)
            skelecog = random.randrange(100) < GameBalance.SKELECOG_INVASIONS
            self.air.suitInvasionManager.startInvasion(cog, amount, int(skelecog))
            self.notify.info('invasion: %d %s skelecog=%s' % (amount, cog, skelecog))
        self.__planInvasion()
        return Task.done

    def getNow(self):
        timeManager = self.air.toontownTimeManager
        return timeManager.getCurServerDateTime().now(tz=timeManager.serverTimeZone)

    def __checkCalendar(self, task):
        now = self.getNow()
        for holidayId, start, end in self.air.newsManager.getYearlyCalendarHolidays():
            during = isDuring(list(start), list(end), now)
            if holidayId in YEARLY:
                self.__setHoliday(holidayId, during)
            elif holidayId in FIREWORKS and during:
                self.__shootFireworks(holidayId, now)
        task.delayTime = CHECK_SECONDS
        return Task.again

    def __setHoliday(self, holidayId, on):
        manager = self.air.holidayManager
        if on and holidayId not in self.started:
            self.started.add(holidayId)
            manager.startHoliday(holidayId)
        elif not on and holidayId in self.started:
            self.started.discard(holidayId)
            manager.endHoliday(holidayId)

    def __shootFireworks(self, holidayId, now):
        """A show over every playground at the start of each hour."""
        if now.minute > 2 or self.lastFireworksHour == now.hour or not self.air.getNumPlayers():
            return
        self.lastFireworksHour = now.hour
        for zoneId in WorldActions.PLAYGROUNDS:
            try:
                self.air.fireworkManager.startShow(zoneId, holidayId)
            except Exception as error:
                self.notify.warning('no fireworks in %s: %s' % (zoneId, error))
