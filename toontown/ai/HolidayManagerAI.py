from direct.directnotify import DirectNotifyGlobal

from toontown.toonbase import ToontownGlobals

# The holidays that change something in this game: the name, what it does, and other ids for the same thing. The rest
# of the ids in ToontownGlobals only show a message, or need server code that does not exist here.
HOLIDAYS = {
    ToontownGlobals.MORE_XP_HOLIDAY: ('Double gag experience', 'Battles train gags twice as fast.', ()),
    ToontownGlobals.JELLYBEAN_TROLLEY_HOLIDAY: ('Double trolley beans', 'Trolley games pay twice the jellybeans.',
                                                (ToontownGlobals.JELLYBEAN_TROLLEY_HOLIDAY_MONTH,)),
    ToontownGlobals.JELLYBEAN_FISHING_HOLIDAY: ('Double fishing beans', 'Fish sell for twice the jellybeans.',
                                                (ToontownGlobals.JELLYBEAN_FISHING_HOLIDAY_MONTH,)),
    ToontownGlobals.JELLYBEAN_DAY: ('Double party beans', 'Party games pay twice the jellybeans.', ()),
    ToontownGlobals.FISH_BINGO_NIGHT: ('Fish Bingo', 'Bingo at every fishing pond.',
                                       (ToontownGlobals.SILLY_SATURDAY_BINGO,)),
    ToontownGlobals.CIRCUIT_RACING: ('Grand Prix', 'Three races in a row at Toontown Speedway.',
                                     (ToontownGlobals.CIRCUIT_RACING_EVENT, ToontownGlobals.SILLY_SATURDAY_CIRCUIT)),
    ToontownGlobals.SELLBOT_NERF_HOLIDAY: ('Storm Sellbot', 'An easier V.P., and no disguise needed.', ()),
    ToontownGlobals.WINTER_DECORATIONS: ('Winter decorations', 'Snow and lights around town.',
                                         (ToontownGlobals.WACKY_WINTER_DECORATIONS,)),
    ToontownGlobals.WINTER_CAROLING: ('Winter caroling', 'Carols in SpeedChat.', (ToontownGlobals.WACKY_WINTER_CAROLING,)),
    ToontownGlobals.HALLOWEEN_PROPS: ('Halloween decorations', 'Pumpkins and a spooky sky.',
                                      (ToontownGlobals.SPOOKY_PROPS,)),
    ToontownGlobals.VALENTINES_DAY: ("ValenToon's Day", 'Heart treasures and party themes.', ()),
    ToontownGlobals.VICTORY_PARTY_HOLIDAY: ('Victory parties', 'Victory decorations for parties.', ()),
}


class HolidayManagerAI:
    notify = DirectNotifyGlobal.directNotify.newCategory('HolidayManagerAI')

    def __init__(self, air):
        self.air = air
        self.currentHolidays = {}
        # What an admin switched on or off. It wins over the calendar until the server restarts.
        self.chosen = {}

    def setup(self):
        holidays = config.GetString('active-holidays', '')
        if holidays != '':
            for holiday in holidays.split(', '):
                holidayId = int(holiday)
                if holidayId not in self.currentHolidays:
                    self.currentHolidays[holidayId] = True

        if self.currentHolidays:
            self.air.newsManager.d_setHolidayIdList(list(self.currentHolidays.keys()))

        #This is just temporary until a proper holidaymgr is implemented, I may do this soon.
        #FIXME once a holidaymgr is done
        self.startHoliday(ToontownGlobals.HYDRANTS_BUFF_BATTLES)
        self.startHoliday(ToontownGlobals.MAILBOXES_BUFF_BATTLES)
        self.startHoliday(ToontownGlobals.TRASHCANS_BUFF_BATTLES)
        self.startHoliday(ToontownGlobals.SILLYMETER_HOLIDAY)

    def isHolidayRunning(self, holidayId):
        return holidayId in self.currentHolidays

    def isOn(self, holidayId):
        """Whether one of HOLIDAYS is running, under any of its ids."""
        return any(map(self.isHolidayRunning, (holidayId,) + HOLIDAYS[holidayId][2]))

    def choose(self, holidayId, on):
        """An admin switches one of HOLIDAYS on or off."""
        holidayIds = (holidayId,) + HOLIDAYS[holidayId][2]
        for each in holidayIds:
            self.chosen[each] = on
        if not on:
            for each in holidayIds:
                self.endHoliday(each)
        elif not self.isOn(holidayId):
            self.startHoliday(holidayId)

    def isMoreXpHolidayRunning(self):
        if ToontownGlobals.MORE_XP_HOLIDAY in self.currentHolidays:
            return True

        return False

    def getCurPhase(self, holidayId):
        # TODO: Figure out how this works.
        return 1

    def startHoliday(self, holidayId, task=None):
        if holidayId not in self.currentHolidays and self.chosen.get(holidayId, True):
            self.currentHolidays[holidayId] = True
            self.air.newsManager.d_setHolidayIdList(list(self.currentHolidays.keys()))
            if holidayId in (ToontownGlobals.FISH_BINGO_NIGHT, ToontownGlobals.SILLY_SATURDAY_BINGO):
                self.air.newsManager.d_setBingoStart()
                self.air.fishManager.updateBingo()
            elif holidayId in (ToontownGlobals.CIRCUIT_RACING, ToontownGlobals.SILLY_SATURDAY_CIRCUIT):
                self.air.newsManager.d_setCircuitRaceStart()

        if task:
            return task.done

    def endHoliday(self, holidayId):
        if holidayId in self.currentHolidays and not self.chosen.get(holidayId, False):
            del self.currentHolidays[holidayId]
            self.air.newsManager.d_setHolidayIdList(list(self.currentHolidays.keys()))
            if holidayId in (ToontownGlobals.FISH_BINGO_NIGHT, ToontownGlobals.SILLY_SATURDAY_BINGO):
                self.air.newsManager.d_setBingoEnd()
                self.air.fishManager.updateBingo()
            elif holidayId in (ToontownGlobals.CIRCUIT_RACING, ToontownGlobals.SILLY_SATURDAY_CIRCUIT):
                self.air.newsManager.d_setCircuitRaceEnd()
