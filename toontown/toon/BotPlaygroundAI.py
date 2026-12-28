"""What bot Toons do in the playgrounds: fishing, healing up, getting gags, and standing around with others.

These are plans of BotMindAI, which picks one of them each time that it has nothing else to do.
"""
import math
import random

from panda3d.core import Point3

from toontown.toon import BotTrolleyAI
from toontown.toon.BotTimeAI import now, wait

REEL_SECONDS = 4.5
STAND_UP_SECONDS = 1.9
EMOTE_SECONDS = 4.5
FISHING_AGAIN = 120
CHAT_AGAIN = (20, 50)
CATCHES = (303, 308, 309, 304, 310)
NO_LUCK = (403, 404, 409)
GOT_GAGS = (1600, 305, 309)

WAVE, HAPPY, SHRUG, DANCE, THINK, BORED, APPLAUSE = 0, 1, 5, 6, 7, 8, 9
CONFUSED, BELLY_FLOP, BOW, BANANA_PEEL, YES, SURPRISE, DELIGHTED = 11, 12, 13, 14, 17, 20, 22
SHOWING_OFF = (DANCE, DANCE, HAPPY, BOW, BELLY_FLOP, BANANA_PEEL, THINK, BORED, DELIGHTED, WAVE)
# What two Toons say to each other: who speaks, one of these SpeedChat lines, and an emote that may go with it.
TALKS = (
    ((0, (100, 101, 103, 104), WAVE), (1, (100, 102, 104, 101), WAVE)),
    ((0, (107, 108), None), (1, (303, 309, 315, 300), HAPPY)),
    ((0, (1200,), None), (1, (1205, 1203, 1202), SHRUG), (0, (205, 303), None)),
    ((0, (700, 701, 600), None), (1, (500,), BOW)),
    ((0, (510, 515), None), (1, (1, 2), None), (0, (106, 303, 204), None)),
    ((0, (705,), DANCE), (1, (1602, 305), DANCE)),
    ((0, (306, 307), None), (1, (306, 307), None)),
    ((0, (1003,), THINK), (1, (1100, 1117, 1102, 1103), None), (0, (3, 1000, 305), YES)),
    ((0, (1413, 1601), None), (1, (1602, 1, 205), None)),
    ((0, (511,), None), (1, (1, 1405, 1408), DELIGHTED), (0, (302, 309, 308), APPLAUSE)),
    ((0, (1206, 1207, 1210), None), (1, (1602, 205, 1201), None)),
    ((0, (409,), CONFUSED), (1, (306, 801), None)),
)


def choose(mind):
    toon, bots, who = mind.toon, mind.bots, mind.who
    if now() > mind.stayUntil:
        return mind.goHome()
    lonely = any(not bots.hasCompany(player, toon) for player in bots.playersOn(toon.street.zoneId))
    plans = [(mind.roam(), 3 if lonely else 2), (hangOut(mind), 0.7 + 1.6 * who.lazy),
             (mind.visitShop(), 0 if now() < mind.shopAgain else 0.2 if lonely else 0.8)]
    if toon.getHp() < toon.getMaxHp() and bots.treasureFor(toon):
        plans.append((eatTreasures(mind), 5))
    if now() > mind.shopAgain and mind.gags() < toon.getMaxCarry() * 0.6 and bots.gagShopFor(toon):
        plans.append((goToGagShop(mind), 4))
    if now() > mind.fishAgain and bots.fishingSpotFor(toon):
        plans.append((goFishing(mind), 2.2 + 1.5 * who.lazy))
    trolley, spots = toon.street.trolley, toon.street.map.trolley
    if trolley and spots:
        if bots.playersNear(toon.street, spots[0], BotTrolleyAI.NEAR):
            plans.append((BotTrolleyAI.waitForTrolley(mind), 4))
        elif sum(other.mind.waitingForTrolley for other in bots.toons if other.street is toon.street) < 2:
            plans.append((BotTrolleyAI.waitForTrolley(mind), 1.1))
    other = bots.friendFor(toon)
    if other:
        plans += [(talkWith(mind, other), 0.6 + 2.6 * who.sociable if mayTalk(mind, other) else 0),
                  (mind.goAlong(other, random.uniform(10, 30)), 0.8 * who.sociable)]
    return random.choices([plan for plan, _ in plans], [weight for _, weight in plans])[0]


def emote(toon, number):
    if not toon.isInAir() and not toon.path:
        toon.sendEmote(number)


# ---- fishing

def goFishing(mind):
    toon, bots = mind.toon, mind.bots
    spot = bots.fishingSpotFor(toon)
    if not spot:
        return
    mind.doing, mind.fishingAt = 'going fishing', spot.doId
    mind.fishAgain = now() + FISHING_AGAIN * random.uniform(0.7, 2)
    x, y, z, heading = spot.getPosHpr()[:4]
    angle = math.radians(heading)
    behind = Point3(x + math.sin(angle) * 5, y - math.cos(angle) * 5, z)
    try:
        toon.go(behind)
        while toon.path or toon.isInAir():
            if spot.avId:
                return
            yield
        if spot.avId or toon.distanceTo(behind) > 14:
            return
        with toon.air.actingAs(toon.doId):
            spot.requestEnter()
        if spot.avId != toon.doId:
            return
        mind.locked, mind.doing = True, 'fishing'
        toon.stopMoving()
        # The players' games put it on the pier themselves.
        toon.setPosHpr(x, y, z, heading, 0, 0)
        yield from __fish(mind, spot)
        if spot.avId == toon.doId:
            with toon.air.actingAs(toon.doId):
                spot.requestExit()
        yield from wait(STAND_UP_SECONDS)
        toon.b_setAnimState('Happy', 1)
        toon.startMoving()
        mind.locked = False
        toon.go(behind)
        while toon.path:
            yield
    finally:
        mind.locked, mind.fishingAt = False, None


def __fish(mind, spot):
    toon = mind.toon
    pond = toon.air.doId2do.get(spot.pondDoId)
    yield from wait(random.uniform(2.4, 4))
    for _ in range(random.randint(3, 9)):
        if spot.isDeleted() or spot.avId != toon.doId or not pond or not pond.targets or mind.order:
            return
        toon.setMoney(1000)
        if len(toon.fishTank) >= toon.getMaxFishTank() - 1:
            toon.b_setFishTank([], [], [])
        with toon.air.actingAs(toon.doId):
            spot.doCast(random.uniform(0.25, 0.95), random.uniform(-24, 24))
        end = now() + random.uniform(4, 14)
        while now() < end and not mind.order:
            yield
        # A player told it something: it puts the rod away.
        if spot.isDeleted() or spot.avId != toon.doId or mind.order:
            return
        if random.random() < 0.75:
            with toon.air.actingAs(toon.doId):
                pond.hitTarget(random.choice(list(pond.targets)))
            if random.random() < 0.12 + 0.2 * mind.who.chatty:
                toon.say(CATCHES if random.random() < 0.8 else NO_LUCK, random.uniform(1.5, 3))
            yield from wait(REEL_SECONDS + random.uniform(0.3, 3))


# ---- laff and gags

def eatTreasures(mind):
    toon, bots = mind.toon, mind.bots
    mind.doing = 'healing up'
    for _ in range(6):
        treasure = bots.treasureFor(toon)
        if not treasure or toon.getHp() >= toon.getMaxHp():
            return
        pos = Point3(*treasure.getPosition())
        toon.go(pos)
        while toon.path and bots.isThere(treasure, toon):
            yield
        toon.stop()
        if bots.isThere(treasure, toon) and toon.distanceTo(pos) < 6:
            with toon.air.actingAs(toon.doId):
                treasure.requestGrab()
        yield from wait(random.uniform(0.1, 0.8))


def goToGagShop(mind):
    toon = mind.toon
    yield from mind.visitShop(mind.bots.gagShopFor(toon), 'at the Gag Shop')
    if toon.goneAt is None and random.random() < 0.3 * mind.who.chatty:
        toon.say(GOT_GAGS, random.uniform(0.3, 1.5))


# ---- standing around

def hangOut(mind):
    """Dances, jumps, reads, or does nothing at all."""
    toon = mind.toon
    mind.doing = 'hanging out'
    if random.random() < 0.3:
        yield from mind.readBook(random.uniform(2, 9))
        return
    for _ in range(random.choice((1, 2, 2, 3, 4))):
        if random.random() < 0.4:
            while toon.isInAir():
                yield
            emote(toon, random.choice(SHOWING_OFF))
            yield from wait(EMOTE_SECONDS + random.uniform(0, 1.5))
        else:
            yield from mind.fidget(random.uniform(1, 5))


def mayTalk(mind, other):
    """Not one chat right after the other. They would stand on the same spot for minutes."""
    return now() > max(mind.chatAgain, other.mind.chatAgain)


def talkWith(mind, other, most=4):
    """Goes to another bot and has a chat with it, about so many things at most."""
    toon, bots = mind.toon, mind.bots
    spot = bots.beside(toon.street, other.getPos(), 7)
    if not spot or other.mind.isBusy():
        return
    mind.doing = 'with a friend'
    other.mind.change(__waitFor(other.mind, mind))
    other.mind.talkingTo = toon.doId
    try:
        toon.go(spot)
        end = now() + 20
        while toon.path and now() < end:
            if other.mind.talkingTo != toon.doId:
                return
            yield
        __face(toon, other)
        __face(other, toon)
        yield from wait(random.uniform(0.3, 1.2))
        for talk in random.sample(TALKS, random.randint(1, most)):
            for speaker, lines, move in talk:
                if other.mind.talkingTo != toon.doId or other.goneAt is not None:
                    return
                speaker = (toon, other)[speaker]
                speaker.lastWords = 0
                speaker.say(lines)
                if move is not None and random.random() < 0.6:
                    emote(speaker, move)
                    yield from wait(random.uniform(1.5, 3.5))
                yield from wait(random.uniform(1.6, 3.4))
            yield from wait(random.uniform(0.3, 2))
        if random.random() < 0.5:
            for friend in (toon, other):
                friend.lastWords = 0
                friend.say((200, 201, 202, 204), random.uniform(0, 1.2))
                emote(friend, WAVE)
            yield from wait(2.5)
    finally:
        if other.mind.talkingTo == toon.doId:
            other.mind.talkingTo = None
        for friend in (mind, other.mind):
            friend.chatAgain = now() + random.uniform(*CHAT_AGAIN)


def __waitFor(mind, friend):
    """The other half of a chat: stands still until the friend is done."""
    mind.doing = 'with a friend'
    try:
        yield from wait(0.5)
        while mind.talkingTo is not None and friend.toon.goneAt is None:
            yield
        yield from wait(random.uniform(0.2, 2))
    finally:
        mind.talkingTo = None


def __face(toon, other):
    toon.turnTo = math.degrees(math.atan2(-(other.getX() - toon.getX()), other.getY() - toon.getY()))
