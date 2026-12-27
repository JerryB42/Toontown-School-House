"""How a bot Toon joins the Boarding Group of a player at a Cog HQ, and goes along when the player boards or presses Go."""
import random

from toontown.building.DistributedBossElevatorAI import DistributedBossElevatorAI
from toontown.toon import BotBossAI, BotBuildingAI, BotHeadquartersAI
from toontown.toon.BotTimeAI import now, wait

OKAY = (1000, 1402, 1406, 508)
PATIENCE = 600  # So many seconds a bot stays in a group that goes nowhere.


def invited(mind, party, leaderId, inviterId):
    """A player asks this bot to come along."""
    if mind.isBusy() or mind.riding or mind.boarding or mind.toon.getBattleId() > 0 or mind.toon.goneAt is not None \
            or mind.bots.isLeftAlone(inviterId):
        taskMgr.doMethodLater(random.uniform(1.5, 3.5), __refuse, 'bot-refuses-%d' % mind.toon.doId,
                              extraArgs=[mind.toon, party, leaderId, inviterId])
    else:
        mind.change(__join(mind, party, leaderId, inviterId))


def __isAsked(toon, party, leaderId):
    return not party.isDeleted() and party.avIdDict.get(toon.doId) == leaderId \
        and toon.doId in party.getGroupInviteList(leaderId)


def __refuse(toon, party, leaderId, inviterId):
    if not toon.isDeleted() and __isAsked(toon, party, leaderId):
        with toon.air.actingAs(toon.doId):
            party.requestRejectInvite(leaderId, inviterId)


def __isMember(toon, party, leaderId):
    return not party.isDeleted() and party.avIdDict.get(toon.doId) == leaderId \
        and toon.doId in party.getGroupMemberList(leaderId)


def __join(mind, party, leaderId, inviterId):
    toon, bots = mind.toon, mind.bots
    mind.doing = 'in a Boarding Group'
    try:
        yield from wait(random.uniform(1.2, 3.5))
        if not __isAsked(toon, party, leaderId):
            return
        with toon.air.actingAs(toon.doId):
            party.requestAcceptInvite(leaderId, inviterId)
        if not __isMember(toon, party, leaderId):
            return
        mind.group, mind.sentTo = party, None
        if random.random() < 0.3 + 0.5 * mind.who.chatty:
            toon.say(OKAY, random.uniform(0.3, 1.5))
        end, spot, nextSpot, nextFun = now() + PATIENCE, None, 0, now() + random.uniform(3, 8)
        while mind.sentTo or __isMember(toon, party, leaderId):
            elevator = mind.sentTo or next((elevator for elevator in map(toon.air.doId2do.get, party.elevatorIdList)
                                            if elevator and elevator.findAvatar(toon.doId) is not None), None)
            if elevator:
                yield from __goWith(mind, party, elevator, leaderId)
                return
            leader = toon.air.doId2do.get(leaderId)
            if leader is None or now() > end:
                return
            if now() > nextSpot and toon.distanceTo(leader) > 17:
                nextSpot = now() + random.uniform(0.6, 1.4)
                spot = bots.beside(toon.street, leader.getPos(), random.uniform(6, 13))
                if spot:
                    toon.go(spot)
            elif not toon.path and not toon.isInAir() and now() > nextFun:
                nextFun = now() + random.uniform(2, 9)
                if random.random() < 0.5 * mind.who.jumpy:
                    toon.jump()
                else:
                    toon.turnTo = toon.getH() + random.uniform(-110, 110)
            yield
    finally:
        mind.group = mind.sentTo = None
        __leave(toon, party, leaderId)
        mind.doing = 'running around'


def __leave(toon, party, leaderId):
    if __isMember(toon, party, leaderId):
        with toon.air.actingAs(toon.doId):
            party.requestLeave(leaderId)
    elif __isAsked(toon, party, leaderId):
        with toon.air.actingAs(toon.doId):
            party.requestRejectInvite(leaderId, leaderId)


def goesNow(bots, botIds):
    """The player pressed Go: everybody in the group teleports."""
    for botId in botIds:
        toon = bots.air.doId2do.get(botId)
        if toon and getattr(toon, 'isBot', False):
            toon.stop()
            toon.mind.locked = True
            toon.b_setAnimState('TeleportOut', 1)


def sentAway(bots, elevator, botIds):
    """The three seconds after Go are over, and the group is on its way."""
    for botId in botIds:
        toon = bots.air.doId2do.get(botId)
        if toon and getattr(toon, 'isBot', False):
            toon.mind.sentTo = elevator


def __goWith(mind, party, elevator, leaderId):
    toon, bots = mind.toon, mind.bots
    door = bots.elevatorDoor(toon.street, elevator)
    mind.boarding = elevator.doId
    mind.locked = True
    try:
        if not mind.sentTo:
            toon.stopMoving()
            yield from BotBuildingAI.rideInHeadquarters(toon, bots, elevator, door)
        else:
            mind.sentTo = mind.boarding = None
            toon.stopMoving()
            if isinstance(elevator, DistributedBossElevatorAI):
                yield from BotBossAI.goAlong(toon, bots, door)
            else:
                yield from BotHeadquartersAI.goAlong(toon, bots, [leaderId], door)
    finally:
        mind.boarding = None
        mind.locked = False
