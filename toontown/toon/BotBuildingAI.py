"""How a bot Toon goes along with players into a Cog building: the elevator, the floors, and the way out.

This is one long plan of BotMindAI. It waits while the Toon fights, because fights are played by BotFighterAI.
"""
import math
import random

from panda3d.core import Point3

from toontown.building.DistributedBossElevatorAI import DistributedBossElevatorAI
from toontown.building.ElevatorConstants import (ElevatorOutPoints, ElevatorOutPointsFar, JumpOutOffsets,
                                                 TOON_EXIT_ELEVATOR_TIME)
from toontown.building.SuitBuildingGlobals import VICTORY_RUN_TIME
from toontown.toon import BotBossAI, BotHeadquartersAI
from toontown.toon.BotTimeAI import now, wait
from toontown.toonbase import ToontownGlobals

LETS_GO = (508, 1416, 1406, 1000, 1402)
WE_DID_IT = (301, 302, 304, 505, 506, 1405, 1408)
BUILDING_SECONDS = 60


class Floor:
    """A floor of a Cog building. Nothing stands between the place of the fight and the next elevator."""

    def __init__(self, zoneId):
        self.zoneId = zoneId

    def isOpen(self, pos):
        return abs(pos[0]) < 16 and -20 < pos[1] < 27

    def heightAt(self, pos):
        return 0

    def zoneAt(self, pos):
        return self.zoneId

    def route(self, start, end, taste=None):
        return [end]

    def index(self, pos):
        return pos

    nearest = pos = index


def goInto(toon, bots, elevator):
    """Runs to an elevator with a player in it, rides along and comes out again when the building is won."""
    mind, door = toon.mind, bots.elevatorDoor(toon.street, elevator)
    mind.boarding, mind.doing = elevator.doId, 'running to an elevator'
    try:
        toon.go(door.out(11, random.uniform(-3, 3)))
        while bots.wantsRiders(elevator, toon):
            if toon.distanceTo(door.out(9)) < 9 and not toon.isInAir():
                mind.locked = True
                toon.stopMoving()
                with toon.air.actingAs(toon.doId):
                    elevator.requestBoard()
                if elevator.findAvatar(toon.doId) is None:
                    toon.startMoving()
                    return
                if random.random() < 0.3 + 0.5 * mind.who.chatty:
                    toon.say(LETS_GO, random.uniform(0.5, 2))
                yield from (rideInHeadquarters if toon.street.isHeadquarters else __ride)(toon, bots, elevator, door)
                return
            if not toon.path:
                toon.go(door.out(9))
            yield
    finally:
        mind.boarding = None
        mind.locked = False


def __place(toon, door, spot):
    """Puts the Toon where the players' games just moved it, given as a spot in front of the elevator."""
    pos = door.out(-spot[1], spot[0])
    toon.setPosHpr(pos[0], pos[1], toon.ground.heightAt(pos) or pos[2], door.heading, 0, 0)
    toon.sendCurrentPosition()


def __hopOff(toon, elevator, door):
    """The player hopped off, so this Toon does too. Returns whether it is out."""
    yield from wait(random.uniform(0.3, 1))
    seat = elevator.findAvatar(toon.doId)
    if not elevator.accepting or seat is None:
        return False
    with toon.air.actingAs(toon.doId):
        elevator.requestExit()
    yield from wait(TOON_EXIT_ELEVATOR_TIME)
    __place(toon, door, JumpOutOffsets[seat])
    toon.b_setAnimState('Happy', 1)
    toon.startMoving()
    return True


def rideInHeadquarters(toon, bots, elevator, door):
    toon.mind.doing = 'in an elevator'
    playerIds = []
    while elevator.findAvatar(toon.doId) is not None and not elevator.isDeleted():
        aboard = [toonId for toonId in elevator.seats if toonId and bots.isPlayer(toonId)]
        playerIds = aboard or playerIds
        if elevator.accepting and not aboard and (yield from __hopOff(toon, elevator, door)):
            return
        yield
    toon.mind.boarding = None
    if isinstance(elevator, DistributedBossElevatorAI):
        yield from BotBossAI.goAlong(toon, bots, door)
    else:
        yield from BotHeadquartersAI.goAlong(toon, bots, playerIds, door)


def __ride(toon, bots, elevator, door):
    mind, building = toon.mind, elevator.bldg
    mind.doing = 'in an elevator'
    while True:
        seat = elevator.findAvatar(toon.doId)
        interior = getattr(building, 'interior', None)
        if interior and toon.doId in interior.toons:
            break
        if seat is None or elevator.isDeleted():
            toon.goneAt = now()
            return
        if elevator.accepting and not any(bots.isPlayer(toonId) for toonId in elevator.seats):
            if (yield from __hopOff(toon, elevator, door)):
                return
            continue
        yield
    toon.inside = interior
    try:
        yield from __floors(toon, bots, interior)
        if toon.goneAt is None:
            yield from __comeOut(toon, bots, building, door)
    finally:
        toon.inside = None
        toon.ground = toon.street.newGround()


def __floors(toon, bots, interior):
    """Returns when the last floor is won, or when this Toon is not part of it any more."""
    toon.ground = Floor(interior.zoneId)
    toon.mind.doing = 'in a Cog building'
    toon.inventory.maxOutInv(1, 0)
    toon.b_setLocation(toon.air.districtId, interior.zoneId)
    toon.b_setParent(ToontownGlobals.SPHidden)
    toon.b_setAnimState('neutral', 1)
    while True:
        if interior.isDeleted() or toon.doId not in interior.toons \
                or not any(bots.isPlayer(toonId) for toonId in interior.toons):
            toon.goneAt = now()
            return
        state = interior.fsm.getCurrentState().getName()
        if state == 'Reward':
            return
        if state == 'Resting' and interior.intElevator.findAvatar(toon.doId) is None:
            yield from __nextFloor(toon, bots, interior)
        yield


def __nextFloor(toon, bots, interior):
    mind, elevator = toon.mind, interior.intElevator
    seat = interior.toonIds.index(toon.doId)
    waits = lambda: not interior.isDeleted() and interior.fsm.getCurrentState().getName() == 'Resting' \
        and any(bots.isPlayer(toonId) for toonId in interior.toons)
    toon.b_setAnimState('Happy', 1)
    toon.startMoving()
    yield from wait(random.uniform(0.3, 2.5))
    # Nobody gets in before the players do, unless they take their time.
    mind.locked, patience = False, now() + random.uniform(5, 14)
    toon.go(Point3((-5, 5, -9, 9)[seat % 4] + random.uniform(-1, 1), random.uniform(18, 22), 0))
    try:
        while waits() and (toon.path or toon.isInAir() or not elevator.accepting or now() < patience
                           and not any(bots.isPlayer(toonId) for toonId in elevator.seats if toonId)):
            if not toon.path and not toon.isInAir() and random.random() < 0.03 * mind.who.jumpy:
                toon.jump()
            yield
        yield from wait(random.uniform(0, 1))
    finally:
        mind.locked = True
        toon.stopMoving()
    if waits() and elevator.accepting:
        with toon.air.actingAs(toon.doId):
            elevator.requestBoard()
    yield from wait(0.5)


def __comeOut(toon, bots, building, door):
    """The building is won: everybody runs out of the elevator while it turns back into a shop."""
    toon.b_setParent(ToontownGlobals.SPHidden)
    toon.b_setLocation(toon.air.districtId, building.getExteriorAndInteriorZoneId()[0])
    seat = building.findVictorIndex(toon.doId)
    if seat is None:
        toon.goneAt = now()
        return
    with toon.air.actingAs(toon.doId):
        building.setVictorReady()
    end = now() + BUILDING_SECONDS
    while building.victorResponses is not None:
        if now() > end:
            toon.goneAt = now()
            return
        yield
    toon.inside, toon.ground = None, toon.street.newGround()
    yield from wait(VICTORY_RUN_TIME + 0.3)
    __place(toon, door, (ElevatorOutPointsFar if door.pos[2] > 1 else ElevatorOutPoints)[seat])
    toon.b_setParent(ToontownGlobals.SPRender)
    toon.b_setAnimState('Happy', 1)
    toon.startMoving()
    if random.random() < 0.4 + 0.5 * toon.mind.who.chatty:
        toon.say(WE_DID_IT, random.uniform(0.3, 2))
    toon.mind.stayUntil = max(toon.mind.stayUntil, now() + random.uniform(20, 90))
