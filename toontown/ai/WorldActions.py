"""
What an admin can do to the whole town: invasions, holidays, fireworks and Cog buildings. Each function that changes
something returns a sentence that says what happened.
"""
from otp.ai.AdminLink import AdminError

from toontown.ai.BotToonsAI import LEVELS
from toontown.ai.HolidayManagerAI import HOLIDAYS
from toontown.battle import SuitBattleGlobals
from toontown.building import SuitBuildingGlobals
from toontown.building.DistributedBuildingAI import DistributedBuildingAI
from toontown.parties import PartyGlobals
from toontown.suit import SuitDNA
from toontown.toon import NPCToons
from toontown.toonbase import GameBalance, ToontownGlobals, TTLocalizer

FEWEST_COGS, MOST_COGS = 10, 25000
SHOWS = {
    'New Year': ToontownGlobals.NEWYEARS_FIREWORKS,
    '4th of July': ToontownGlobals.JULY4_FIREWORKS,
    'Summer': PartyGlobals.FireworkShows.Summer,
}
PLAYGROUNDS = (ToontownGlobals.ToontownCentral, ToontownGlobals.MoonlightDock, ToontownGlobals.BlossomGardens,
               ToontownGlobals.Melodyland, ToontownGlobals.TheBrrrgh, ToontownGlobals.Dreamland,
               ToontownGlobals.ToontownSpeedway, ToontownGlobals.OutdoorZone)
COG_STATES = ('suit', 'cogdo')


def plain(name):
    """Without the marks that tell the game where a long word can be split."""
    return name.replace(chr(3), '')


def cogName(cog):
    return plain(SuitBattleGlobals.SuitAttributes[cog]['name'])


def hoodName(zoneId):
    return ToontownGlobals.hoodNameMap[zoneId][-1]


def world(air):
    """Everything the panel shows about the town right now, apart from its buildings."""
    invasions = air.suitInvasionManager
    invasion = None
    if invasions.getInvading():
        cog, skelecog = invasions.invadingCog
        invasion = {'cog': cogName(cog), 'skelecog': bool(skelecog), 'total': invasions.numSuits,
                    'left': max(invasions.numSuits - invasions.suits, 0)}
    return {
        'invasion': invasion,
        'holidays': [{'id': holidayId, 'name': name, 'about': about, 'on': air.holidayManager.isOn(holidayId)}
                     for holidayId, (name, about, _) in HOLIDAYS.items()],
        'fireworks': [zoneId for zoneId in PLAYGROUNDS if air.fireworkManager.isShowRunning(zoneId)],
    }


def choices(air):
    """What the panel can offer. This never changes while the server runs."""
    return {
        'cogs': [[cog, cogName(cog), SuitDNA.getSuitDept(cog)] for cog in SuitDNA.suitHeadTypes],
        'playgrounds': [[zoneId, hoodName(zoneId)] for zoneId in PLAYGROUNDS],
        'shows': list(SHOWS),
        'streets': [[streetId, TTLocalizer.GlobalStreetNames[streetId][-1], hoodName(streetId - streetId % 1000)]
                    for streetId in sorted(air.suitPlanners)
                    if streetId < 10000 and air.suitPlanners[streetId].buildingMgr],
    }


def startInvasion(air, cog, amount, skelecog):
    if cog not in SuitDNA.suitHeadTypes:
        raise AdminError('Pick a Cog first.')
    if not FEWEST_COGS <= amount <= MOST_COGS:
        raise AdminError('An invasion can have {:,} to {:,} Cogs.'.format(FEWEST_COGS, MOST_COGS))
    if not air.suitInvasionManager.startInvasion(cog, amount, int(bool(skelecog))):
        raise AdminError('There is already an invasion. Stop it first.')
    return 'Started an invasion: {:,} {} {}.'.format(amount, cogName(cog), 'Skelecogs' if skelecog else 'Cogs')


def stopInvasion(air):
    if not air.suitInvasionManager.getInvading():
        raise AdminError('There is no invasion to stop.')
    air.suitInvasionManager.stopInvasion()
    return 'Stopped the invasion.'


def setHoliday(air, holidayId, on):
    if holidayId not in HOLIDAYS:
        raise AdminError('There is no holiday %s.' % holidayId)
    air.holidayManager.choose(holidayId, on)
    return '%s is %s.' % (HOLIDAYS[holidayId][0], 'on' if on else 'off')


def startFireworks(air, zoneId, show):
    if zoneId not in PLAYGROUNDS or show not in SHOWS:
        raise AdminError('Pick a playground and a show first.')
    if not air.fireworkManager.startShow(zoneId, SHOWS[show]):
        raise AdminError('There are already fireworks in %s.' % hoodName(zoneId))
    return 'Started the %s fireworks in %s.' % (show, hoodName(zoneId))


def stopFireworks(air, zoneId):
    if not air.fireworkManager.stopShow(zoneId):
        raise AdminError('There are no fireworks in %s.' % hoodName(zoneId))
    return 'Stopped the fireworks in %s.' % hoodName(zoneId)


def bots(air):
    """The bot Toons that are out right now, and how many there may be."""
    return dict(air.botToons.describe(), levels=[[level, GameBalance.BOT_TOONS[level]] for level in LEVELS])


def setBots(air, level):
    if level not in LEVELS:
        raise AdminError('Pick Off, Few, Normal or Many.')
    air.botToons.setLevel(level)
    return 'Bot Toons: %s.' % level


# ---- Cog buildings

def buildingName(building):
    return plain(TTLocalizer.zone2TitleDict.get(building.getBlock()[1], ('',))[0]) or 'Building %d' % building.block


def isBusy(building):
    """Toons are in the elevator or fighting inside."""
    return building.fsm.getCurrentState().getName() in COG_STATES and building.elevator.getState() != 'waitEmpty'


def buildings(air, streetId):
    """Every building on a street that the Cogs can take."""
    planner = air.suitPlanners.get(streetId)
    if not planner or not planner.buildingMgr:
        raise AdminError('That street does not have any buildings.')
    found = []
    for building in planner.buildingMgr.getBuildings():
        if not isinstance(building, DistributedBuildingAI) or NPCToons.isZoneProtected(building.getBlock()[1]):
            continue
        state = building.fsm.getCurrentState().getName()
        kind = 'toon' if state == 'toon' else 'office' if state == 'cogdo' else 'cogs' if state == 'suit' else 'changing'
        found.append({
            'block': building.block, 'name': buildingName(building), 'kind': kind, 'busy': isBusy(building),
            'corp': SuitDNA.suitDeptFullnames[building.track] if kind in ('office', 'cogs') else '',
            'floors': building.numFloors if kind in ('office', 'cogs') else 0,
        })
    return sorted(found, key=lambda building: building['name'])


def findBuilding(air, streetId, block):
    if block not in [building['block'] for building in buildings(air, streetId)]:
        raise AdminError('The Cogs cannot take that building.')
    return air.suitPlanners[streetId], air.suitPlanners[streetId].buildingMgr.getBuilding(block)


def takeBuilding(air, streetId, block, corp, office=False):
    planner, building = findBuilding(air, streetId, block)
    if corp not in SuitDNA.suitDepts or office and corp not in ('s', 'l'):
        raise AdminError('Field Offices are only for Sellbots and Lawbots.' if office else 'Pick a kind of Cog first.')
    if office and not air.wantCogdominiums:
        raise AdminError('Field Offices are turned off on this server.')
    if building.fsm.getCurrentState().getName() != 'toon':
        raise AdminError('%s is not a toon building right now.' % buildingName(building))
    difficulty = min(planner.pickLevelTypeAndTrack(None, None, corp)[0], len(SuitBuildingGlobals.SuitBuildingInfo)) - 1
    if office:
        building.cogdoTakeOver(corp, difficulty, None)
        return 'A %s Field Office is moving into %s.' % (SuitDNA.suitDeptFullnames[corp], buildingName(building))
    building.suitTakeOver(corp, difficulty, None)
    return '%s are moving into %s.' % (SuitDNA.suitDeptFullnamesP[corp], buildingName(building))


def freeBuilding(air, streetId, block):
    building = findBuilding(air, streetId, block)[1]
    name = buildingName(building)
    if building.fsm.getCurrentState().getName() not in COG_STATES:
        raise AdminError('%s is not a Cog building right now.' % name)
    if isBusy(building):
        raise AdminError('There are toons in %s, so it cannot be freed right now.' % name)
    building.buildingDefeated = 1
    building.toonTakeOver()
    return 'Freed %s.' % name
