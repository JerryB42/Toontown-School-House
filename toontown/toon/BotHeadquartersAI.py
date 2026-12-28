"""What bot Toons do in the Cog HQs: they hang around at the elevators, and go along with players into the factories,
mints, offices and golf courses.

In there they do what a friend does who has never been there: they run after a player, on the same way that the player
took, and join every fight. The server has no floors or walls of these places, so nobody could walk them alone.
"""
import math
import random

from panda3d.core import NodePath, Point3

from otp.otpbase import OTPGlobals
from toontown.toon import BotPlaygroundAI
from toontown.toon.BotTimeAI import now, wait
from toontown.toon.BotTrolleyAI import Stage
from toontown.toonbase import ToontownGlobals

RUN_SPEED = OTPGlobals.ToonForwardSpeed
HURRY = 0.05  # So much faster for each foot too far behind: players cut corners, and they can sprint.
FASTEST = 1.6
SEND_SECONDS = 0.1
ARRIVE_SECONDS = 60  # So long players may take from the elevator to the first room, or to the next floor.
LEAP = 28  # Nobody runs that far between two looks, so the player went somewhere else.
FAR_BEHIND = 120
IN_THE_AIR = ('jumpSquat', 'jump', 'jumpAirborne')
SHALL_WE = (1000, 1402, 1416, 508, 1003, 1005)
WE_DID_IT = (301, 302, 304, 505, 506, 1405, 1408)
TELEPORT_IN = 2.8


def choose(mind):
    toon, bots, who = mind.toon, mind.bots, mind.who
    if now() > mind.stayUntil or toon.getHp() < toon.getMaxHp() * 0.4 or mind.gags() < 5:
        return mind.goHome()
    plans = [(mind.roam(), 1.6), (BotPlaygroundAI.hangOut(mind), 0.8 + 1.2 * who.lazy)]
    elevators = bots.elevatorsOn(toon.street)
    if elevators:
        plans.append((waitAtElevator(mind, random.choice(elevators)), 3.2))
    other = bots.friendFor(toon)
    if other:
        plans += [(BotPlaygroundAI.talkWith(mind, other), 0.6 + 2 * who.sociable if BotPlaygroundAI.mayTalk(mind, other) else 0),
                  (mind.goAlong(other, random.uniform(10, 30)), 0.7 * who.sociable)]
    return random.choices([plan for plan, _ in plans], [weight for _, weight in plans])[0]


def waitAtElevator(mind, elevator):
    """Most Toons in a Cog HQ stand around at an elevator until enough others are there."""
    toon, bots = mind.toon, mind.bots
    mind.doing = 'waiting for others'
    spot = bots.beside(toon.street, bots.elevatorDoor(toon.street, elevator).out(13), 9)
    if not spot:
        return
    toon.go(spot)
    while toon.path:
        yield
    if random.random() < 0.3 + 0.4 * mind.who.chatty:
        toon.say(SHALL_WE, random.uniform(0.5, 3))
    for _ in range(random.randint(1, 4)):
        yield from mind.fidget(random.uniform(4, 12))


class Trail:
    """The way that a player goes, as the server hears of it: a list of spots, each on the ground or on a platform."""

    def __init__(self, player):
        self.player = player
        self.spots = []
        self.length = 0.0  # From the start to the last spot.
        self.broken = False  # The player went where nobody can run after them.

    def ground(self):
        """What the player stands on: the world, or a platform that only the players' games know."""
        token = self.player.getParentMgr().pendingChild2parentToken.get(self.player, 0)
        return token if token >= ToontownGlobals.SPDynamic else ToontownGlobals.SPRender

    def look(self):
        spot, ground = Point3(self.player.getPos()), self.ground()
        if self.spots:
            _, last, lastGround, _ = self.spots[-1]
            far = (spot - last).length() if ground == lastGround else 4.0
            if ground == lastGround and far < 0.4:
                return
            if far > LEAP:
                self.broken = True
                return
            self.length += far
        self.spots.append((self.length, spot, ground, self.player.animName in IN_THE_AIR))

    def at(self, far):
        """The place, what it stands on, and whether it is in the air, that many feet from the start."""
        for i in range(len(self.spots) - 1):
            before, after = self.spots[i], self.spots[i + 1]
            if far < after[0]:
                if before[2] != after[2]:
                    return after[1], after[2], False
                share = (far - before[0]) / (after[0] - before[0])
                return before[1] + (after[1] - before[1]) * share, before[2], before[3] or after[3]
        _, spot, ground, _ = self.spots[-1]
        return spot, ground, False

    def forget(self, far):
        """Drops everything before that point."""
        while len(self.spots) > 2 and self.spots[1][0] < far:
            self.spots.pop(0)


class Follower:
    """One bot in one of these places."""

    def __init__(self, toon, bots, playerIds):
        self.toon, self.bots, self.playerIds = toon, bots, playerIds
        self.player = None  # The one that it runs after.
        self.trail = None
        self.at = 0.0  # How far it is on the trail.
        self.gap = random.uniform(7, 19)
        self.side = random.uniform(-1.3, 1.3)
        self.running = self.isShown = self.isJumping = False
        self.nextSend = 0
        self.last = now()
        self.joinAt = None

    def players(self):
        found = [self.bots.air.doId2do.get(playerId) for playerId in self.playerIds]
        return [player for player in found if player is not None and not player.isDeleted()]

    def playersIn(self):
        return [player for player in self.players() if player.zoneId >= ToontownGlobals.DynamicZonesBegin]

    def hide(self):
        if self.isShown or self.toon.standsOn != ToontownGlobals.SPHidden:
            self.toon.stopMoving()
            self.toon.b_setParent(ToontownGlobals.SPHidden)
        self.isShown = self.running = self.isJumping = False

    def follow(self, player):
        """Starts to run after this player, from where they are now."""
        self.player = player
        self.toon.mind.leader = player.doId
        self.trail, self.at = Trail(player), 0.0
        self.hide()
        if player.zoneId != self.toon.zoneId:
            self.toon.inside = Stage(player.zoneId)
            self.toon.b_setLocation(self.toon.air.districtId, player.zoneId)

    def show(self, spot, ground, heading):
        toon = self.toon
        toon.setPosHpr(spot[0], spot[1], spot[2], heading, 0, 0)
        toon.b_setParent(ground)
        toon.b_setAnimState('Happy', 1)
        toon.startMoving()
        toon.sendCurrentPosition()
        self.isShown = True

    def step(self):
        """Runs on, or stands behind the player."""
        toon, trail, time = self.toon, self.trail, now()
        dt, self.last = min(0.25, time - self.last), time
        trail.look()
        if trail.broken or trail.length - self.at > FAR_BEHIND:
            self.follow(self.player)
            trail = self.trail
            trail.look()
        if not trail.spots:
            return
        if not self.isShown:
            # The players just came out of an elevator, and this one comes after them.
            if trail.length > self.gap + 6:
                spot, ground, _ = trail.at(0)
                self.show(spot, ground, self.__heading(0, toon.getH()))
            return
        # On a lift there is not much room.
        gap = min(self.gap, 2.5) if trail.spots[-1][2] != ToontownGlobals.SPRender else self.gap
        behind = trail.length - self.at - gap
        self.running = behind > (0 if self.running else 3.5)
        if self.running:
            self.at += min(behind, RUN_SPEED * dt * min(FASTEST, 1 + HURRY * max(0, behind - 8)))
            trail.forget(self.at - 4)
        spot, ground, inAir = trail.at(self.at)
        if ground != toon.standsOn:
            toon.b_setParent(ground)
            self.nextSend = 0
        if inAir != self.isJumping:
            self.isJumping = inAir
            toon.b_setAnimState('jumpAirborne' if inAir else 'Happy', 1)
        heading = toon.getH()
        if self.running:
            turn = (self.__heading(self.at, heading) - heading + 180) % 360 - 180
            heading += max(-300 * dt, min(300 * dt, turn))
        elif toon.turnTo is not None:
            turn = (toon.turnTo - heading + 180) % 360 - 180
            heading += max(-120 * dt, min(120 * dt, turn))
        angle = math.radians(heading)
        if ground == ToontownGlobals.SPRender:
            spot = Point3(spot[0] + math.cos(angle) * self.side, spot[1] + math.sin(angle) * self.side, spot[2]) \
                if self.running else Point3(toon.getX(), toon.getY(), spot[2]) if behind > -6 and self.__isNear(spot) else spot
        toon.setPosHpr(spot[0], spot[1], spot[2], heading, 0, 0)
        if time >= self.nextSend:
            self.nextSend = time + SEND_SECONDS - 0.02
            toon.d_broadcastPosHpr()

    def __isNear(self, spot):
        return math.hypot(spot[0] - self.toon.getX(), spot[1] - self.toon.getY()) < 3

    def __heading(self, far, old):
        here, ground, _ = self.trail.at(far)
        there, other, _ = self.trail.at(far + 3)
        if ground != other or math.hypot(there[0] - here[0], there[1] - here[1]) < 0.3:
            return old
        return math.degrees(math.atan2(-(there[0] - here[0]), there[1] - here[1]))

    def fight(self):
        """Joins the fight of a player. Everybody in the elevator had a place in it."""
        battle = next((battle for battle in (self.bots.air.doId2do.get(player.getBattleId()) for player in self.playersIn()
                                             if player.zoneId == self.toon.zoneId and player.getBattleId() > 0) if battle), None)
        if battle is None or battle.isDeleted() or not battle.isJoinable() or len(battle.toons) >= 4:
            self.joinAt = None
            return
        if self.joinAt is None:
            self.joinAt = now() + random.uniform(0.8, 3.5)
        elif now() >= self.joinAt:
            self.joinAt = None
            if not self.isShown and self.trail.spots:
                self.show(*self.trail.at(0)[:2], self.toon.getH())
            if self.isShown:
                self.toon.stopMoving()
                self.toon.b_setAnimState('neutral', 1)
                self.toon.join(battle)
                if self.toon.getBattleId() <= 0:
                    self.toon.b_setAnimState('Happy', 1)
                    self.toon.startMoving()

    def comeOutOfFight(self):
        """The players' games put this Toon next to the players, and only they know where in the world that is."""
        toon, player = self.toon, self.player
        spots, toon.besideOther = toon.besideOther, None
        # The player says where they are as soon as they can move again.
        before, end = Point3(player.getPos()), now() + 6
        while now() < end and not player.isDeleted() and player.zoneId == toon.zoneId and player.getBattleId() <= 0 \
                and (player.getPos() - before).length() < 0.05:
            yield
        if player.isDeleted() or player.zoneId != toon.zoneId or player.getBattleId() > 0 or toon.getBattleId() > 0:
            return
        world = NodePath('world')
        other = world.attachNewNode('player')
        other.setPosHpr(player.getPos(), (player.getH(), 0, 0))
        spot, heading = Point3(0, -5, 0), 0
        if spots:
            (mine, myHeading), (theirs, theirHeading) = spots
            turned = NodePath('theirs')
            turned.setPosHpr(theirs, (theirHeading, 0, 0))
            spot, heading = turned.getRelativePoint(NodePath('fight'), mine), myHeading - theirHeading
        spot = world.getRelativePoint(other, spot)
        self.trail, self.at = Trail(player), 0.0
        self.trail.spots.append((0.0, Point3(spot), self.trail.ground(), False))
        self.trail.look()
        self.isShown = False
        self.isJumping = self.running = False
        self.show(spot, self.trail.ground(), other.getH() + heading)


def goAlong(toon, bots, playerIds, door):
    """From the elevator until the players are out again."""
    mind = toon.mind
    mind.locked = mind.riding = True
    mind.doing = 'in a Cog HQ'
    toon.inside, toon.besideOther = Stage(toon.zoneId), None
    toon.inventory.maxOutInv(1, 0)
    toon.b_setAnimState('neutral', 1)
    me = Follower(toon, bots, playerIds)
    me.hide()
    wasIn, seen, nextFun = False, now(), now() + random.uniform(5, 15)
    try:
        while True:
            players = me.playersIn()
            if not players:
                outside = [player for player in me.players() if player.zoneId // 1000 == toon.street.zoneId // 1000]
                if outside and (wasIn or now() > seen + 20):
                    if wasIn:
                        yield from __comeBack(toon, bots, door, random.choice(outside))
                        return
                    toon.goneAt = now()
                    return
                if not me.players() or now() > seen + ARRIVE_SECONDS:
                    toon.goneAt = now()
                    return
                yield
                continue
            wasIn, seen = True, now()
            if me.player not in players or me.player.zoneId != toon.zoneId:
                friend = next((player for player in players if player.doId == mind.companion), None)
                me.follow(friend or random.choice(players))
            if toon.foughtInside:
                toon.foughtInside = False
                yield from me.comeOutOfFight()
                if toon.goneAt is not None:
                    return
                me.last = now()
                continue
            me.step()
            me.fight()
            if toon.getBattleId() <= 0 and me.isShown and not me.running and not me.isJumping and now() > nextFun:
                nextFun = now() + random.uniform(4, 16)
                toon.turnTo = toon.getH() + random.uniform(-100, 100)
            yield
    finally:
        mind.riding = mind.locked = False
        mind.leader = None
        toon.inside = toon.besideOther = None
        toon.foughtInside = False


def __comeBack(toon, bots, door, player):
    """The players are outside again, so this Toon teleports there, too."""
    yield from wait(random.uniform(1, 4))
    street = toon.street
    if player.isDeleted() or player.zoneId // 1000 != street.zoneId // 1000 or bots.streetOf(player.zoneId) == street.zoneId:
        spot = bots.beside(street, door.out(22), 12) or door.out(12)
    else:
        # They came out somewhere else than where they went in.
        street = toon.street = bots.streetFor(bots.streetOf(player.zoneId))
        spot = bots.beside(street, player.getPos(), 16) or street.map.randomSpot(lambda pos: True)
    toon.ground = street.newGround()
    toon.setPosHpr(spot[0], spot[1], spot[2], random.uniform(0, 360), 0, 0)
    toon.b_setAnimState('TeleportIn', 1)
    toon.b_setLocation(toon.air.districtId, street.zoneId)
    toon.sendCurrentPosition()
    toon.b_setParent(ToontownGlobals.SPRender)
    yield from wait(TELEPORT_IN)
    toon.b_setAnimState('Happy', 1)
    toon.startMoving()
    toon.inside = None
    toon.say(WE_DID_IT, random.uniform(0.3, 2))
    toon.mind.stayUntil = max(toon.mind.stayUntil, now() + random.uniform(20, 90))
