"""Where a ToonTask wants the player to go, and which way that is from here.

A goal is found from the task alone. A spot is a point in the world to walk to now: the shop, a Cog, or the tunnel
that leads on. Nothing here changes the task.
"""
import sys
from collections import deque

from panda3d.core import Point3

from toontown.hood import ZoneUtil
from toontown.quest import QuestMapGlobals, Quests
from toontown.toon import NPCToons
from toontown.toonbase import TTLocalizer, ToontownGlobals
from toontown.toonbase.ToontownGlobals import (BossbotHQ, CashbotHQ, DynamicZonesBegin, GolfZone, LawbotHQ, OutdoorZone,
                                               SellbotHQ, ToontownSpeedway)

# Which streets and playgrounds have a tunnel between them.
TUNNELS = (
    (2000, 2100), (2000, 2200), (2000, 2300), (2000, 8000), (2100, 5100), (2200, 4100), (2300, 1100),
    (1000, 1100), (1000, 1200), (1000, 1300), (1000, 6000), (1200, 5200), (1300, 3100),
    (3000, 3100), (3000, 3200), (3000, 3300), (3200, 4200), (3300, 13000),
    (4000, 4100), (4000, 4200), (4000, 4300), (4300, 9100),
    (5000, 5100), (5000, 5200), (5000, 5300), (5300, 11000),
    (9000, 9100), (9000, 9200), (9200, 12000), (6000, 17000), (17000, 10000),
)
NEXT_TO = {}
for one, other in TUNNELS:
    NEXT_TO.setdefault(one, []).append(other)
    NEXT_TO.setdefault(other, []).append(one)
COG_HQS = (SellbotHQ, CashbotHQ, LawbotHQ, BossbotHQ)
STREETS = tuple(sorted(zone for zone in NEXT_TO if zone % 1000))

NPC, HQ, TAILOR, COG, BUILDING, FISH, TROLLEY, AREA = range(8)


class Goal:
    def __init__(self, kind, zone=None, npcId=None, quest=None):
        self.kind, self.zone, self.npcId, self.quest = kind, zone, npcId, quest


def isDone(av, questDesc):
    return Quests.getQuest(questDesc[0]).getCompletionStatus(av, questDesc) == Quests.COMPLETE


def goalOf(av, questDesc):
    """What the player has to go to next for this task, or None when there is no place for it."""
    quest = Quests.getQuest(questDesc[0])
    if quest is None:
        return None
    toNpcId = questDesc[2]
    if isDone(av, questDesc) or isinstance(quest, (Quests.VisitQuest, Quests.DeliverItemQuest, Quests.DeliverGagQuest,
                                                   Quests.TrackChoiceQuest)):
        if toNpcId in (Quests.ToonHQ, Quests.Any):
            return Goal(HQ)
        if toNpcId == Quests.ToonTailor:
            return Goal(TAILOR)
        zone = NPCToons.getNPCZone(toNpcId)
        return Goal(NPC, zone, toNpcId) if zone else None
    location = quest.getLocation() if isinstance(quest, Quests.LocationBasedQuest) else Quests.Anywhere
    location = None if location == Quests.Anywhere else location
    if isinstance(quest, Quests.RecoverItemQuest) and quest.getHolder() == Quests.AnyFish:
        return Goal(FISH, location)
    if isinstance(quest, Quests.BuildingQuest):
        return Goal(BUILDING, location, quest=quest)
    for kinds, zone in (((Quests.CJQuest,), LawbotHQ), ((Quests.CEOQuest,), BossbotHQ),
                        ((Quests.MintQuest, Quests.SupervisorQuest, Quests.CFOQuest), CashbotHQ),
                        ((Quests.FactoryQuest, Quests.ForemanQuest, Quests.VPQuest, Quests.CogPartQuest, Quests.SkelecogQBase), SellbotHQ)):
        if isinstance(quest, kinds):
            return Goal(AREA, location or zone)
    if location and ZoneUtil.getHoodId(location) in COG_HQS:
        return Goal(AREA, location)
    if isinstance(quest, (Quests.CogQuest, Quests.RecoverItemQuest)):
        return Goal(COG, location, quest=quest)
    if isinstance(quest, (Quests.TrolleyQuest, Quests.MinigameNewbieQuest)):
        return Goal(TROLLEY)
    return None


def placeName(zone):
    """'Silly Street', or 'Toontown Central' for a playground."""
    branch = ZoneUtil.getBranchZone(zone)
    if branch % 1000 == 0 or ZoneUtil.isCogHQZone(zone):
        names = ToontownGlobals.hoodNameMap.get(ZoneUtil.getHoodId(zone))
    else:
        names = ToontownGlobals.StreetNames.get(branch)
    return names[-1] if names else ''


def progress(av, questDesc):
    """(how many so far, how many are needed), or None when there is nothing to count."""
    needed = Quests.getQuest(questDesc[0]).getNumQuestItems()
    if needed <= 1 or isDone(av, questDesc):
        return None
    return min(questDesc[4] & 0xFFFF, needed), needed


def describe(av, questDesc):
    """(what to do, how far it is, where) in short words."""
    quest = Quests.getQuest(questDesc[0])
    goal, done = goalOf(av, questDesc), isDone(av, questDesc)
    words, count, where = quest.getString(), '', ''
    needed = quest.getNumQuestItems()
    if goal:
        if goal.kind == NPC:
            who, where = NPCToons.getNPCName(goal.npcId), ', '.join(
                part for part in (NPCToons.getBuildingTitle(goal.zone) if goal.zone % 1000 >= 500 else '', placeName(goal.zone)) if part)
        elif goal.kind == HQ:
            who, where = TTLocalizer.TaskHelperHQOfficer, TTLocalizer.QuestPosterHQBuildingName
        elif goal.kind == TAILOR:
            who, where = TTLocalizer.QuestPosterTailor, TTLocalizer.QuestPosterTailorBuildingName
        else:
            who, where = None, placeName(goal.zone) if goal.zone else TTLocalizer.TaskHelperAnywhere
        if who:
            if done:
                words = TTLocalizer.TaskHelperGoBack % who
            elif isinstance(quest, Quests.VisitQuest):
                words = TTLocalizer.TaskHelperVisit % who
            elif isinstance(quest, Quests.TrackChoiceQuest):
                where = ', '.join(part for part in (who, where) if part)
            else:
                words = TTLocalizer.TaskHelperBring % (words, who)
        elif goal.kind == TROLLEY and needed <= 1:
            words, where = TTLocalizer.TaskHelperRide, ''
    if needed > 1 and not done:
        have = questDesc[4] & 0xFFFF
        count = TTLocalizer.TaskHelperCount % (min(have, needed), needed)
    return words, count, where


# ---- the way there

def hereZone():
    return ZoneUtil.getCanonicalZoneId(base.localAvatar.zoneId)


def branchOf(zone):
    """The playground, street or Cog HQ that this zone belongs to."""
    if ZoneUtil.isCogHQZone(zone):
        return ZoneUtil.getHoodId(zone)
    return ZoneUtil.getBranchZone(zone)


def wayTo(here, isThere):
    """The streets to go through from here, the last one is the first that fits. None if there is no way."""
    waiting, seen = deque([(here,)]), {here}
    while waiting:
        way = waiting.popleft()
        if isThere(way[-1]):
            return way[1:]
        for branch in NEXT_TO.get(way[-1], ()):
            if branch not in seen:
                seen.add(branch)
                waiting.append(way + (branch,))
    return None


def shopZones(kind):
    return [entry[0] for entry in NPCToons.NPCToonDict.values() if entry[0] > 0 and entry[5] == kind]


class Finder:
    """Finds the spot to go to. It looks again a few times a second, so slow answers are kept for the place."""

    def __init__(self):
        self.geom = None
        self.tunnels = {}
        self.hqZones = {branchOf(zone) for zone in shopZones(NPCToons.NPC_HQ)}
        self.tailorZones = sorted(set(shopZones(NPCToons.NPC_TAILOR)))

    def find(self, goal):
        """(spot, name of the place it leads to), or None."""
        zone = base.localAvatar.zoneId
        if goal is None or zone >= DynamicZonesBegin and not ZoneUtil.isWelcomeValley(zone):
            return None
        zone = hereZone()
        if zone % 1000 >= 500 and not ZoneUtil.isCogHQZone(zone):
            return self.__fromInside(goal, zone)
        here = branchOf(zone)
        if goal.kind in (NPC, HQ, TAILOR):
            return self.__toShop(goal, here)
        if goal.kind in (COG, BUILDING):
            return self.__toCogs(goal, here)
        if goal.kind == AREA:
            return None if here == branchOf(goal.zone) else self.__through(here, lambda branch: branch == branchOf(goal.zone))
        if goal.kind == FISH:
            return self.__toFish(goal, here)
        if here % 1000 == 0 and here not in COG_HQS and here not in (OutdoorZone, GolfZone, ToontownSpeedway):
            station = self.__geom().find('**/*trolley_station*')
            return (station.getBounds().getCenter() + station.getParent().getPos(render), TTLocalizer.TaskHelperTrolley) if station else None
        return self.__through(here, lambda branch: branch % 1000 == 0 and branch < OutdoorZone or branch == 9000)

    def __geom(self):
        geom = base.cr.playGame.hood.loader.geom
        if geom != self.geom:
            self.geom, self.tunnels = geom, {}
        return geom

    def __fromInside(self, goal, zone):
        toons = [do for do in base.cr.doId2do.values() if getattr(do, 'dclass', None) and do.dclass.getName().startswith('DistributedNPC')
                 and do.zoneId == base.localAvatar.zoneId]
        if goal.kind == NPC and goal.zone == zone:
            for toon in toons:
                if toon.getName() == NPCToons.getNPCName(goal.npcId):
                    return toon.getPos(render), toon.getName()
            return None
        inHQ = zone in shopZones(NPCToons.NPC_HQ)
        if goal.kind == HQ and inHQ or goal.kind == TAILOR and zone in self.tailorZones:
            if toons:
                nearest = min(toons, key=lambda toon: toon.getDistance(base.localAvatar))
                return nearest.getPos(render), nearest.getName()
            return None
        doors = [do for do in base.cr.doId2do.values() if hasattr(do, 'getDoorNodePath') and hasattr(do, 'doorType')]
        spots = [node.getPos(render) for node in (door.getDoorNodePath() for door in doors) if node and not node.isEmpty()]
        if not spots:
            return None
        return min(spots, key=self.__far), TTLocalizer.TaskHelperOutside

    @staticmethod
    def __far(spot):
        return (spot - base.localAvatar.getPos(render)).length()

    def __door(self, zone):
        """Where the door of this shop is, on the street the player is on."""
        block = zone - branchOf(zone) - 500
        building = self.__geom().find('**/??%d:*_landmark_*_DNARoot;+s' % block)
        if building.isEmpty():
            building = self.__geom().find('**/??%d:animated_building_*_DNARoot;+s' % block)
        if building.isEmpty():
            return None
        if zone in shopZones(NPCToons.NPC_HQ):
            origins = [node.getPos(render) for node in building.findAllMatches('**/door_origin_*')]
            return min(origins, key=self.__far) if origins else building.getPos(render)
        return Point3(base.cr.playGame.dnaStore.getDoorPosHprFromBlockNumber(block).getPos())

    def __toShop(self, goal, here):
        if goal.kind == NPC:
            zones, name = [goal.zone], NPCToons.getBuildingTitle(goal.zone)
        elif goal.kind == HQ:
            zones, name = shopZones(NPCToons.NPC_HQ), TTLocalizer.QuestPosterHQBuildingName
        else:
            zones, name = self.tailorZones, TTLocalizer.QuestPosterTailorBuildingName
        for zone in zones:
            if branchOf(zone) == here:
                if zone % 1000 >= 500:
                    door = self.__door(zone)
                    return (door, name) if door is not None else None
                for do in base.cr.doId2do.values():
                    if goal.npcId and hasattr(do, 'getName') and hasattr(do, 'getStyle') and do.getName() == NPCToons.getNPCName(goal.npcId):
                        return do.getPos(render), do.getName()
                return None
        branches = {branchOf(zone) for zone in zones}
        return self.__through(here, lambda branch: branch in branches)

    def __toCogs(self, goal, here):
        def fits(branch):
            if branch not in STREETS:
                return False
            return goal.zone is None or branch == goal.zone or goal.zone % 1000 == 0 and ZoneUtil.getHoodId(branch) == goal.zone

        if not fits(here):
            return self.__through(here, fits)
        found = self.__buildings(goal.quest) if goal.kind == BUILDING else self.__cogs(goal.quest)
        return min(found, key=lambda entry: self.__far(entry[0])) if found else None

    def __cogs(self, quest):
        found = []
        for do in base.cr.doId2do.values():
            if do.__class__.__name__ == 'DistributedSuit' and getattr(do, 'dna', None) and not do.isHidden() \
                    and not getattr(do, 'dead', False) and self.cogFits(quest, do):
                found.append((do.getPos(render), do._name))
        return found

    @staticmethod
    def cogFits(quest, cog):
        name, dept, level = cog.dna.name, cog.dna.dept, cog.getActualLevel()
        if isinstance(quest, Quests.RecoverItemQuest):
            holder, kind = quest.getHolder(), quest.getHolderType()
            return holder == Quests.Any or {'type': name, 'track': dept}.get(kind) == holder or kind == 'level' and level >= holder
        about = {'type': sys.intern(str(name)), 'track': sys.intern(str(dept)), 'level': level, 'activeToons': [base.localAvatar.doId],
                 'isSkelecog': cog.getSkelecog(), 'hasRevives': cog.getSkeleRevives(), 'isForeman': 0, 'isVP': 0, 'isCFO': 0,
                 'isSupervisor': 0, 'isVirtual': 0}
        if isinstance(quest, Quests.NewbieQuest):
            return False
        return bool(quest.doesCogCount(base.localAvatar.doId, about, hereZone(), []))

    def __buildings(self, quest):
        found = []
        for do in base.cr.doId2do.values():
            if do.__class__.__name__ in ('DistributedBuilding', 'DistributedAnimBuilding') and do.mode == 'suit':
                track = quest.getBuildingTrack()
                if (track == Quests.Any or track == chr(do.track)) and do.numFloors >= quest.getNumFloors():
                    door = do.getSuitDoorOrigin()
                    if door and not door.isEmpty():
                        found.append((door.getPos(render), TTLocalizer.TaskHelperCogBuilding))
        return found

    def __toFish(self, goal, here):
        def fits(branch):
            return branch not in COG_HQS and branch not in (OutdoorZone, GolfZone, ToontownSpeedway) \
                and (goal.zone is None or branch == goal.zone or goal.zone % 1000 == 0 and ZoneUtil.getHoodId(branch) == goal.zone)

        if not fits(here):
            return self.__through(here, fits)
        # A fishing spot is not a node itself, it only has one.
        spots = [do.nodePath.getPos(render) for do in base.cr.doId2do.values() if do.__class__.__name__ == 'DistributedFishingSpot' and do.nodePath]
        if not spots:
            mapped = QuestMapGlobals.FishingSpotPosTable.get('%s_%s_english' % (ToontownGlobals.dnaMap.get(ZoneUtil.getHoodId(here)), here))
            spots = [mapped] if mapped else []
        return (min(spots, key=self.__far), TTLocalizer.TaskHelperFishing) if spots else None

    def __through(self, here, isThere):
        """The tunnel that leads towards the first street that fits."""
        way = wayTo(here, isThere)
        if not way:
            return None
        spot = self.__tunnel(way[0])
        return (spot, placeName(way[0])) if spot is not None else None

    def __tunnel(self, branch):
        geom = self.__geom()
        if branch not in self.tunnels:
            self.tunnels[branch] = None
            for tunnel in geom.findAllMatches('**/linktunnel*'):
                parts = tunnel.getName().split('_')
                if len(parts) > 2 and parts[2].isdigit() and branchOf(int(parts[2])) == branch:
                    origin = tunnel.find('**/tunnel_origin')
                    self.tunnels[branch] = (origin if not origin.isEmpty() else tunnel).getPos(render)
                    break
        return self.tunnels[branch]


def teleportHood(av, questDesc):
    """The playground that is closest to where this task goes on, or None if it can be done anywhere."""
    goal = goalOf(av, questDesc)
    if goal is None:
        return None
    if goal.zone:
        return ZoneUtil.getHoodId(goal.zone)
    if goal.kind in (HQ, TAILOR, TROLLEY):
        return av.lastHood if av.lastHood % 1000 == 0 and av.lastHood not in COG_HQS else av.defaultZone
    return None
