"""What a bot Toon wants: it hunts Cogs, runs errands, goes into shops, hangs around, and joins fights that it sees.

Every plan is a generator that runs a little each tick. A plan ends by itself, or something more interesting ends it.
Nothing here is about the players, except that a bot helps one that it sees in a fight.
"""
import math
import random

from panda3d.core import Point3

from otp.otpbase.OTPGlobals import QuietZone
from toontown.toon import BotBuildingAI, BotHeadquartersAI, BotPlaygroundAI, BotTrolleyAI
from toontown.toon.BotTimeAI import now, wait
from toontown.toonbase import GameBalance, ToontownGlobals

LOOK_SECONDS = 0.4
DOOR_IN_SECONDS = 3.4
DOOR_OUT_SECONDS = 2.8
BUMP = 5.0
HUNT_SECONDS = 25
SEES_FIGHTS = 110
HEARS_CALLS = 160
SMALL_TALK = (107, 303, 315, 705, 1102, 1200, 1203, 1204, 1205, 300, 310, 313, 314)
FRIEND_TALK = (1000, 1002, 1005, 1007, 1009, 1102, 505, 600, 602, 1003)
PASSING_HELLO = (101, 102, 103, 104)
ON_MY_WAY = (508, 1416, 1406, 1000)


class BotMindAI:
    def __init__(self, toon, bots):
        self.toon = toon
        self.bots = bots
        self.who = toon.character
        self.plan = None
        self.arrival = None
        self.doing = 'arriving'
        self.locked = False  # An animation moves the Toon right now; it can do nothing else.
        self.stayUntil = 0
        self.companion = None  # The player it goes along with.
        self.helping = None  # The fight it runs to.
        self.leader = None  # The player it runs after in a Cog HQ.
        self.boarding = None  # The elevator it runs to or stands in.
        self.group = None  # The Boarding Group of a player that it belongs to.
        self.sentTo = None  # The elevator where that group goes right now.
        self.waitingAt = None  # The elevator where it waits for a player to go in.
        self.askedAt = {}  # Elevators with a player in front, and when it thinks about them again.
        self.hunting = None  # The Cog it chases.
        self.noticed = {}  # Fights it saw, and when it makes up its mind about each.
        self.nextLook = 0
        self.nextHunt = now() + random.uniform(5, 45) * (1.4 - self.who.fighter)
        self.greeted = set()
        self.fishingAt = None  # The fishing spot it goes to or stands on.
        self.fishAgain = 0
        self.shopAgain = 0
        self.talkingTo = None  # The bot that came over for a chat.
        self.riding = False  # From its run to the trolley until it is back.
        self.waitingForTrolley = False
        self.askedToRide = None  # The ride that it made up its mind about.
        self.game = None  # The trolley game that it is about to play.
        self.gamesPlayed = 0
        self.fresh = True

    def isBusy(self):
        """Whether it is somewhere else: in a door, a shop or a Cog building."""
        return self.locked or self.toon.inside is not None

    # ---- every tick

    def step(self, time):
        if self.plan is None:
            self.plan = self.arrival or self.__choose()
            self.arrival = None
        if not self.isBusy() and time >= self.nextLook:
            self.nextLook = time + LOOK_SECONDS
            self.__lookAround(time)
            if self.toon.goneAt is not None or self.toon.getBattleId() > 0:
                return
        try:
            next(self.plan)
        except StopIteration:
            self.plan = None

    def change(self, plan):
        """Drops everything for this."""
        if self.isBusy():
            return
        if self.plan:
            self.plan.close()
        self.toon.stop()
        self.plan = plan

    def cancel(self):
        self.locked = False
        if self.plan:
            self.plan.close()
        self.plan = None

    def fightBegins(self):
        self.cancel()
        self.doing = 'fighting Cogs'

    def fightEnds(self, withPlayer):
        self.noticed.clear()
        self.nextLook = now() + 1
        self.nextHunt = now() + random.uniform(12, 60) * (1.5 - self.who.fighter) * (0.3 if self.bots.isInvaded() else 1)
        self.plan = self.__catchBreath()

    # ---- noticing things

    def __lookAround(self, time):
        toon = self.toon
        if self.helping or self.boarding or self.riding or self.group:
            return
        if BotTrolleyAI.wantsToRide(self):
            self.change(BotTrolleyAI.ride(self))
            return
        for elevator in self.bots.elevatorsOn(toon.street):
            if elevator.doId not in self.noticed and self.bots.wantsRiders(elevator, toon) and self.__noticesRide(elevator):
                self.noticed[elevator.doId] = time + random.uniform(0.2, 0.9)
            elif time >= self.noticed.get(elevator.doId, math.inf):
                del self.noticed[elevator.doId]
                if self.bots.wantsRiders(elevator, toon):
                    self.change(BotBuildingAI.goInto(toon, self.bots, elevator))
                    return
        if not self.waitingAt and not self.companion and not self.hunting and self.isFit() and not toon.isInAir():
            for elevator in self.bots.gatheringsOn(toon):
                if time >= self.askedAt.get(elevator.doId, 0):
                    self.askedAt[elevator.doId] = time + random.uniform(20, 60)
                    if random.random() < 0.45 + 0.5 * self.who.sociable:
                        self.change(self.__waitAt(elevator))
                        return
        for battle in self.bots.fightsOn(toon.street):
            if battle.doId not in self.noticed:
                if not self.__notices(battle):
                    continue
                self.noticed[battle.doId] = time + random.uniform(0.5, 2.5)
            if time >= self.noticed[battle.doId]:
                if self.bots.wantsHelp(battle, toon):
                    self.change(self.__help(battle))
                    return
                self.noticed[battle.doId] = time + random.uniform(2, 5)
        if self.hunting or self.companion or time < self.nextHunt or toon.isInAir():
            return
        self.nextHunt = time + random.uniform(4, 14) * (1.5 - self.who.fighter)
        if self.isFit():
            cog = self.bots.cogFor(toon, 60 + 150 * self.who.fighter)
            if cog:
                self.change(self.__hunt(cog))

    def __notices(self, battle):
        toon, street = self.toon, self.toon.street
        far = toon.distanceTo(battle.pos)
        if self.bots.isCalledTo(battle) or self.companion in battle.toons:
            return far < HEARS_CALLS
        if self.companion:
            return False  # It stays with the player that it goes along with.
        if far > SEES_FIGHTS or battle.zoneId not in street.seenFrom.get(toon.zoneId, ()):
            return False
        return far < 30 or street.map.canSee(toon.getPos(), battle.pos)

    def __noticesRide(self, elevator):
        toon, door = self.toon, self.bots.elevatorDoor(self.toon.street, elevator)
        far = toon.distanceTo(door.pos)
        if self.companion:
            return self.companion in elevator.seats and far < HEARS_CALLS
        return self.isFit() and (far < 40 or far < SEES_FIGHTS and toon.street.map.canSee(toon.getPos(), door.out(6)))

    def isFit(self):
        return self.toon.getHp() >= self.toon.getMaxHp() * 0.55 and self.gags() > 6

    def gags(self):
        return sum(sum(track) for track in self.toon.inventory.inventory)

    # ---- choosing what to do

    def __choose(self):
        toon, who = self.toon, self.who
        if self.companion:
            return self.goAlong(self.bots.air.doId2do.get(self.companion), self.companionUntil - now())
        if toon.street.isHeadquarters:
            return BotHeadquartersAI.choose(self)
        if toon.street.isPlayground:
            return BotPlaygroundAI.choose(self)
        if now() > self.stayUntil or toon.getHp() < toon.getMaxHp() * 0.4 or self.gags() < 5:
            return self.goHome()
        lonely = any(not self.bots.hasCompany(player, toon) for player in self.bots.playersOn(toon.street.zoneId))
        if self.fresh:
            # Nobody comes to a street to stand around.
            self.fresh = False
            return self.roam()
        plans = [(self.roam(), 5), (self.__hangOut(), 0.3 + 1.2 * who.lazy), (self.visitShop(), 0.3 if lonely else 1.3)]
        friend = None if lonely else self.bots.friendFor(toon)
        if friend:
            plans.append((self.goAlong(friend, random.uniform(15, 50)), 2.2 * who.sociable))
        return random.choices([plan for plan, _ in plans], [weight for _, weight in plans])[0]

    def follow(self, player, seconds):
        self.companion = player.doId
        self.companionUntil = now() + seconds
        self.change(self.goAlong(player, seconds))

    def roam(self):
        """Runs somewhere, like somebody with a ToonTask."""
        toon = self.toon
        self.doing = 'running around'
        for _ in range(random.choice((1, 1, 2, 3))):
            spot = self.bots.errandFor(toon)
            if not spot:
                return
            toon.go(spot)
            hesitate = now() + random.uniform(4, 30)
            while toon.path:
                if now() > hesitate:
                    # Stops for a moment in the middle of the street, as people do when they look at the map or type.
                    hesitate = now() + random.uniform(8, 40)
                    if random.random() < 0.35:
                        path, toon.path = toon.path, []
                        yield from wait(random.uniform(0.3, 1.8))
                        toon.path = path
                self.__passBy()
                yield
            if random.random() < 0.6:
                yield from self.fidget(random.uniform(0.2, 3.5))

    def __passBy(self):
        """Now and then says hello to somebody it runs past, without slowing down."""
        for player in self.bots.playersOn(self.toon.street.zoneId):
            if player.doId not in self.greeted and self.toon.distanceTo(player) < 22:
                self.greeted.add(player.doId)
                if random.random() < 0.05 + 0.25 * self.who.chatty:
                    self.toon.say(PASSING_HELLO, random.uniform(0, 0.8))

    def fidget(self, seconds):
        """Stands around, but nobody stands completely still."""
        toon, end = self.toon, now() + seconds
        while now() < end:
            what = random.random()
            if what < 0.3 * self.who.jumpy:
                for _ in range(random.choice((1, 1, 2, 3, 5))):
                    toon.jump()
                    while toon.isInAir():
                        yield
                    yield from wait(random.uniform(0, 0.25))
            elif what < 0.5:
                toon.turnTo = toon.getH() + random.uniform(-110, 110)
            yield from wait(min(random.uniform(0.5, 3), max(0, end - now())))

    def __hangOut(self):
        toon = self.toon
        self.doing = 'hanging out'
        if random.random() < 0.45:
            yield from self.readBook(random.uniform(2, 9))
            return
        if random.random() < 0.3 + 0.4 * self.who.chatty:
            toon.say(SMALL_TALK, random.uniform(0.5, 4))
        yield from self.fidget(random.uniform(2, 10))

    def readBook(self, seconds):
        toon = self.toon
        while toon.isInAir():
            yield
        yield from wait(0.4)
        self.doing = 'reading the Shticker Book'
        toon.b_setAnimState('OpenBook', 1)
        try:
            yield from wait(0.7)
            toon.b_setAnimState('ReadBook', 1)
            yield from wait(seconds)
            toon.b_setAnimState('CloseBook', 1)
            yield from wait(1.8)
        finally:
            if toon.goneAt is None and toon.getBattleId() <= 0:
                toon.b_setAnimState('Happy', 1)

    def __catchBreath(self):
        self.doing = 'resting after a fight'
        yield from self.fidget(random.uniform(0.5, 4))

    def goAlong(self, other, seconds):
        """Runs with somebody, sometimes ahead, sometimes behind."""
        toon, end = self.toon, now() + seconds
        try:
            if other is None or other is toon:
                return
            isPlayer = other.doId == self.companion
            self.doing = 'with a player' if isPlayer else 'with a friend'
            if not isPlayer and toon.distanceTo(other) < 60:
                toon.say(FRIEND_TALK, random.uniform(0.3, 3))
            gap, nextTurn, lost = random.uniform(8, 15), 0, None
            while now() < end:
                if other.isDeleted() or self.bots.streetOf(other.zoneId) != toon.street.zoneId \
                        or not isPlayer and (other.goneAt is not None or other.mind.isBusy()):
                    # In a shop, or home. Waits a little for a player, not for another bot.
                    lost = lost or now()
                    if not isPlayer or now() > lost + 12:
                        return
                else:
                    lost = None
                    if now() > nextTurn and toon.distanceTo(other) > gap + 5:
                        nextTurn = now() + random.uniform(0.6, 1.3)
                        gap = random.uniform(6, 16)
                        spot = self.bots.beside(toon.street, other.getPos(), gap)
                        if spot:
                            toon.go(spot)
                    elif not toon.path and random.random() < 0.03 * self.who.jumpy:
                        toon.jump()
                yield
        finally:
            if other is not None and other.doId == self.companion and (now() >= end or other.isDeleted()):
                self.companion = None
            self.doing = 'running around'

    # ---- fights

    def __hunt(self, cog):
        """Chases a Cog and runs into it."""
        toon, bots = self.toon, self.bots
        self.hunting, self.doing = cog.doId, 'chasing a Cog'
        try:
            yield from wait(random.uniform(0, 0.6))
            end, again = now() + HUNT_SECONDS, 0
            while now() < end and bots.isFree(cog, toon):
                pos = bots.cogPos(cog)
                if toon.distanceTo(pos) < BUMP:
                    if not toon.isInAir():
                        toon.meet(cog)
                        return
                elif now() > again or not toon.path:
                    # Runs to where the Cog will be, not to where it is.
                    seconds = min(4, toon.distanceTo(pos) / 16)
                    toon.go(bots.cogPos(cog, seconds))
                    again = now() + max(0.5, seconds * 0.6)
                yield
        finally:
            self.hunting = None
            self.nextHunt = now() + random.uniform(6, 20)

    def __waitAt(self, elevator):
        """Somebody stands in front of a Cog building: goes there too and waits until they go in."""
        toon, bots = self.toon, self.bots
        self.waitingAt, self.doing = elevator.doId, 'waiting at a Cog building'
        try:
            yield from wait(random.uniform(0.2, 1.5))
            spot = bots.beside(toon.street, bots.elevatorDoor(toon.street, elevator).out(12), 8)
            if not spot:
                return
            toon.go(spot)
            while toon.path:
                yield
            if random.random() < 0.2 + 0.4 * self.who.chatty:
                toon.say(BotBuildingAI.LETS_GO, random.uniform(0.3, 2))
            end = now() + random.uniform(20, 50)
            while now() < end and bots.hasPlayersAt(elevator, toon.street):
                yield from self.fidget(random.uniform(1, 4))
        finally:
            self.waitingAt = None

    def __help(self, battle):
        """Runs to a fight and joins it."""
        toon = self.toon
        self.helping, self.doing = battle.doId, 'running to a fight'
        try:
            if random.random() < 0.15 + 0.35 * self.who.chatty:
                toon.say(ON_MY_WAY, random.uniform(0, 1))
            toon.go(self.bots.beside(toon.street, battle.pos, 14) or battle.pos)
            end = now() + 20
            while now() < end and self.bots.wantsHelp(battle, toon):
                if toon.distanceTo(battle.pos) < 19 and not toon.isInAir():
                    toon.join(battle)
                    return
                if not toon.path:
                    toon.go(battle.pos)
                yield
        finally:
            self.helping = None

    # ---- shops

    def __useDoor(self, door):
        """Goes in through this door. Returns whether it is inside."""
        toon = self.toon
        toon.go(door.out(8, random.uniform(-2, 2)))
        while toon.path:
            yield
        while toon.isInAir():
            yield
        real = self.bots.shopDoor(toon.street, door)
        if not real or toon.distanceTo(door.out(8)) > 8:
            return False
        self.locked = True
        toon.stopMoving()
        with toon.air.actingAs(toon.doId):
            real.requestEnter()
        yield from wait(DOOR_IN_SECONDS)
        return True

    def visitShop(self, door=None, what='in a shop'):
        toon = self.toon
        door = door or self.bots.doorFor(toon)
        if not door:
            return
        self.doing = 'going to a shop'
        try:
            if not (yield from self.__useDoor(door)):
                return
            self.doing = what
            self.shopAgain = now() + random.uniform(90, 240)
            zoneId = toon.zoneId
            toon.b_setParent(ToontownGlobals.SPHidden)
            toon.b_setLocation(toon.air.districtId, QuietZone)
            yield from wait(random.uniform(7, 35))
            if what == 'at the Gag Shop':
                toon.inventory.maxOutInv(1, 0)
            yield from self.comeOut(door, zoneId)
        finally:
            self.locked = False

    def comeOut(self, door, zoneId):
        toon = self.toon
        self.locked = True
        real = self.bots.shopDoor(toon.street, door)
        if not real:
            # Cogs took the building. It is gone the way it came: nobody sees it.
            toon.goneAt = now()
            return
        pos = door.out(3)
        toon.setPosHpr(pos[0], pos[1], pos[2], door.heading + 180, 0, 0)
        toon.b_setAnimState('neutral', 1)
        toon.b_setLocation(toon.air.districtId, zoneId)
        toon.sendCurrentPosition()
        with toon.air.actingAs(toon.doId):
            real.requestExit()
        yield from wait(DOOR_OUT_SECONDS)
        toon.b_setParent(ToontownGlobals.SPRender)
        toon.b_setAnimState('Happy', 1)
        toon.startMoving()
        self.locked = False
        toon.go(door.out(12, random.uniform(-6, 6)))
        while toon.path:
            yield

    # ---- coming and going

    def arrive(self, how, place):
        """Enters the street: 'tunnel', 'door', 'teleport' or 'around the corner'."""
        toon, street = self.toon, self.toon.street
        self.arrival = self.__arriving(how, place)
        if how == 'tunnel':
            toon.appear(place[1], place[2], street.zoneAt(street.map.pos(street.map.nearest(place[1]))),
                        ToontownGlobals.SPHidden)
        elif how == 'door':
            self.locked = True
            toon.appear(place.out(3), place.heading + 180, QuietZone, ToontownGlobals.SPHidden)
        else:
            toon.appear(place, random.uniform(0, 360), street.zoneAt(place))
        self.locked = True

    def __arriving(self, how, place):
        toon, street = self.toon, self.toon.street
        self.doing = 'arriving'
        try:
            if how == 'tunnel':
                end = toon.tunnelIn(place)
                yield from wait(3.0)
                toon.setPosHpr(end[0], end[1], end[2], place[2], 0, 0)
                toon.sendCurrentPosition()
                yield from wait(1.0)
                toon.b_setParent(ToontownGlobals.SPRender)
            elif how == 'door':
                yield from self.comeOut(place, street.zoneAt(place.out(6)))
                return
            elif how == 'teleport':
                toon.b_setAnimState('TeleportIn', 1)
                yield from wait(2.8)
            toon.b_setAnimState('Happy', 1)
            toon.startMoving()
        finally:
            self.locked = False

    def goHome(self, how=None):
        toon = self.toon
        self.doing = 'going home'
        tunnel = self.bots.tunnelFor(toon)
        door = self.bots.doorFor(toon)
        # Nobody teleports in a Cog disguise.
        ways = [] if toon.street.isLobby and door else [('teleport', 3)]
        if toon.getHp() >= toon.getMaxHp() * 0.4 or not ways:
            ways += [('tunnel', 4)] * bool(tunnel) + [('door', 2)] * bool(door)
        how = how or random.choices([way for way, _ in ways], [weight for _, weight in ways])[0]
        if random.random() < 0.2 + 0.3 * self.who.chatty:
            toon.say((200, 201, 202, 207, 1101))
        if how == 'tunnel':
            _, pos, heading = tunnel
            angle = math.radians(heading)
            toon.go(Point3(pos[0] - math.sin(angle) * 16, pos[1] + math.cos(angle) * 16, pos[2]))
            while toon.path or toon.isInAir():
                yield
            if toon.distanceTo(pos) < 26:
                toon.tunnelOut(tunnel)
                return
        elif how == 'door':
            try:
                if (yield from self.__useDoor(door)):
                    toon.goneAt = now()
                    return
            finally:
                self.locked = False
        yield from wait(random.uniform(0.4, 2))
        while toon.isInAir():
            yield
        toon.leave()
